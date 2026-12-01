"""Composition root — the ONLY place that reads configuration and picks adapters (.env.example).

Providers (ADR 05):
- ``openai`` (default for now): ASR = OpenAI audio API, extraction = OpenAI chat (JSON schema). Allowed ONLY with
  ``V2T_SYNTHETIC_ONLY=true`` — audio/transcripts of synthetic MOCK_ cases only (invariant 3 exception, Owner-approved).
- ``local``: faster-whisper + OpenAI-compatible local LLM (Ollama/vLLM), endpoint must be private.
Extraction mode: ``llm`` (LLM fills every field), ``rules+llm`` (rules first), ``rules`` (no LLM).
Deterministic validators always run, whatever the mode.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from src.v2t.doctors import DEFAULT_DOCTORS, JsonDoctorDirectory
from src.v2t.extract.composite import RulesThenLlmExtractor
from src.v2t.extract.rules import RuleExtractor
from src.v2t.knowledge_import import KnowledgeImport
from src.v2t.normalize.lexicon import DEFAULT_LEXICON, load_lexicon
from src.v2t.normalize.normalizer import RuleNormalizer
from src.v2t.outpatient import SpokenExtractor, TreatmentService, load_references
from src.v2t.patients import DEFAULT_PATIENTS, JsonPatientDirectory
from src.v2t.pipeline import DictationService
from src.v2t.ports import DoctorDirectory, PatientDirectory
from src.v2t.treatment_rag import PassageStore, TreatmentRag
from src.v2t.validate.checks import DEFAULT_LOW_CONFIDENCE

PROVIDERS = ("openai", "local")
EXTRACTOR_MODES = ("llm", "rules+llm", "rules")


class ConfigError(ValueError):
    pass


def _flag(v: str | None, default: bool) -> bool:
    return default if v is None or v == "" else v.strip().lower() in ("1", "true", "yes", "on")


def _temperature(v: str | None) -> float | None:
    return None if v is not None and v.strip() == "" else float(v or "0")


@dataclass(frozen=True)
class Settings:
    provider: str = "local"
    extractor_mode: str = "rules+llm"
    # OpenAI (cloud, synthetic only)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_asr_model: str = "whisper-1"
    openai_llm_model: str = "gpt-4.1"  # best F1 on the 20 conversation cases (specs/metrics.md)
    # local
    asr_model: str = ""
    asr_device: str = "cuda"
    asr_compute_type: str = "int8_float16"
    asr_beam_size: int = 5
    asr_vad_filter: bool = True
    models_dir: str = "models"
    llm_base_url: str = ""
    llm_api_key: str = "local"
    llm_model: str = ""
    llm_allowed_hosts: tuple[str, ...] = ()
    free_asr_before_llm: bool = False  # True on a 6 GB GPU if ASR + LLM do not fit together (reload cost per dictation)
    # common
    llm_timeout_s: float = 60.0
    llm_temperature: float | None = 0.0  # None = do not send (models that reject temperature)
    llm_single_batch: bool | None = None  # None = single batch for openai, group batches for local
    lexicon_path: Path = DEFAULT_LEXICON
    low_confidence: float = DEFAULT_LOW_CONFIDENCE
    synthetic_only: bool = True  # invariant 5: refuse non-MOCK_ case ids until governance approval
    treatment_enabled: bool = True
    treatment_demo: bool = True
    treatment_kb_path: str = ""
    treatment_supabase_url: str = ""
    treatment_supabase_key: str = ""
    knowledge_import_token: str = ""
    patients_path: str = ""  # JSON patient directory; empty = the bundled synthetic patients
    doctors_path: str = ""  # JSON doctor directory; empty = the bundled synthetic doctors

    @classmethod
    def from_env(cls) -> Settings:
        try:
            from dotenv import load_dotenv  # noqa: PLC0415

            load_dotenv()
        except ImportError:  # pragma: no cover
            pass
        e = os.environ.get
        provider = e("V2T_PROVIDER", "openai").strip().lower()
        single = e("LLM_SINGLE_BATCH")
        return cls(
            provider=provider,
            extractor_mode=e("EXTRACTOR_MODE", "llm" if provider == "openai" else "rules+llm").strip().lower(),
            openai_api_key=e("OPENAI_API_KEY", ""),
            openai_base_url=e("OPENAI_BASE_URL", "") or "https://api.openai.com/v1",
            openai_asr_model=e("OPENAI_ASR_MODEL", "") or "whisper-1",
            openai_llm_model=e("OPENAI_LLM_MODEL", "") or "gpt-4.1",
            asr_model=e("ASR_MODEL", ""),
            asr_device=e("ASR_DEVICE", "cuda"),
            asr_compute_type=e("ASR_COMPUTE_TYPE", "int8_float16"),
            asr_beam_size=int(e("ASR_BEAM_SIZE", "5")),
            asr_vad_filter=_flag(e("ASR_VAD_FILTER"), True),
            models_dir=e("MODELS_DIR", "models"),
            llm_base_url=e("LLM_BASE_URL", ""),
            llm_api_key=e("LLM_API_KEY", "local"),
            llm_model=e("LLM_MODEL_EXTRACT", ""),
            llm_allowed_hosts=tuple(h.strip() for h in e("LLM_ALLOWED_HOSTS", "").split(",") if h.strip()),
            free_asr_before_llm=_flag(e("FREE_ASR_BEFORE_LLM"), False),
            llm_timeout_s=float(e("LLM_TIMEOUT_SECONDS", "60")),
            llm_temperature=_temperature(e("LLM_TEMPERATURE")),
            llm_single_batch=None if not single else _flag(single, False),
            lexicon_path=Path(e("ASR_LEXICON_PATH", "") or DEFAULT_LEXICON),
            low_confidence=float(e("LOW_CONFIDENCE_THRESHOLD", str(DEFAULT_LOW_CONFIDENCE))),
            synthetic_only=_flag(e("V2T_SYNTHETIC_ONLY"), True),
            treatment_enabled=_flag(e("V2T_TREATMENT_ENABLED"), True),
            treatment_demo=_flag(e("V2T_TREATMENT_DEMO"), True),
            treatment_kb_path=e("V2T_TREATMENT_KB_PATH", ""),
            treatment_supabase_url=e("SUPABASE_URL", ""),
            treatment_supabase_key=e("SUPABASE_SERVICE_KEY", ""),
            knowledge_import_token=e("V2T_KNOWLEDGE_IMPORT_TOKEN", ""),
            patients_path=e("V2T_PATIENTS_PATH", ""),
            doctors_path=e("V2T_DOCTORS_PATH", ""),
        )

    def describe(self) -> dict:
        """PHI-free, secret-free summary for /health/ready and the web header."""
        if self.provider == "openai":
            asr, llm = f"openai:{self.openai_asr_model}", f"openai:{self.openai_llm_model}"
            configured = bool(self.openai_api_key)
        else:
            asr, llm = (self.asr_model or None), (self.llm_model or None)
            configured = True
        return {"provider": self.provider, "extractor_mode": self.extractor_mode, "asr_model": asr,
                "llm_model": llm if self.extractor_mode != "rules" else None, "credentials": configured,
                "synthetic_only": self.synthetic_only, "cloud": self.provider == "openai"}


def build_service(settings: Settings, transport=None) -> DictationService:
    """``transport``: optional httpx transport for the OpenAI clients (tests use a mock)."""
    if settings.provider not in PROVIDERS:
        raise ConfigError(f"V2T_PROVIDER must be one of {PROVIDERS}")
    if settings.extractor_mode not in EXTRACTOR_MODES:
        raise ConfigError(f"EXTRACTOR_MODE must be one of {EXTRACTOR_MODES}")
    if settings.provider == "openai" and not settings.synthetic_only:
        raise ConfigError("provider=openai sends audio/transcripts to the cloud: only allowed with "
                          "V2T_SYNTHETIC_ONLY=true (AGENT.md invariant 3, ADR 05)")

    lexicon = load_lexicon(settings.lexicon_path)
    normalizer = RuleNormalizer(lexicon=lexicon)
    cloud = settings.provider == "openai"

    llm = None
    chat = None
    if settings.extractor_mode != "rules":
        from src.v2t.extract.llm import DEFAULT_BATCHES, SINGLE_BATCH, LlmExtractor, OpenAICompatibleChat  # noqa: PLC0415

        single = settings.llm_single_batch if settings.llm_single_batch is not None else cloud
        if cloud and settings.openai_api_key:
            chat = OpenAICompatibleChat(settings.openai_base_url, settings.openai_llm_model, settings.openai_api_key,
                                        settings.llm_timeout_s, allow_cloud=True,
                                        temperature=settings.llm_temperature, transport=transport)
        elif not cloud and settings.llm_base_url and settings.llm_model:
            chat = OpenAICompatibleChat(settings.llm_base_url, settings.llm_model, settings.llm_api_key,
                                        settings.llm_timeout_s, settings.llm_allowed_hosts,
                                        temperature=settings.llm_temperature, transport=transport)
        if chat is not None:
            llm = LlmExtractor(chat, batches=SINGLE_BATCH if single else DEFAULT_BATCHES)

    rules = RuleExtractor()
    if settings.extractor_mode == "llm" and llm is not None:
        extractor = llm
    else:  # "rules+llm", "rules", or LLM not configured → rules keep the pipeline usable
        extractor = RulesThenLlmExtractor(rules, llm if settings.extractor_mode != "rules" else None)

    stt = None
    if cloud and settings.openai_api_key:
        from src.v2t.asr.openai_stt import OpenAiStt  # noqa: PLC0415

        stt = OpenAiStt(settings.openai_api_key, settings.openai_asr_model, settings.openai_base_url,
                        lexicon=lexicon, transport=transport)
    elif not cloud and settings.asr_model:
        from src.v2t.asr.faster_whisper import FasterWhisperStt  # noqa: PLC0415

        stt = FasterWhisperStt(
            settings.asr_model, device=settings.asr_device, compute_type=settings.asr_compute_type,
            beam_size=settings.asr_beam_size, vad_filter=settings.asr_vad_filter, lexicon=lexicon,
            download_root=settings.models_dir,
        )
    before = None
    if not cloud and stt is not None and llm is not None and settings.free_asr_before_llm:
        before = stt.close  # type: ignore[union-attr]
    return DictationService(normalizer, extractor, stt=stt, low_confidence=settings.low_confidence,
                            before_extract=before, spoken_extractor=SpokenExtractor(chat) if chat else None)


def service_from_env() -> tuple[DictationService, Settings]:
    settings = Settings.from_env()
    return build_service(settings), settings


def build_treatment_service(settings: Settings) -> TreatmentService:
    demo = settings.synthetic_only and settings.treatment_demo and not settings.treatment_kb_path
    rag = None
    if settings.synthetic_only:
        chat = None
        if settings.provider == "openai" and settings.openai_api_key:
            from src.v2t.extract.llm import OpenAICompatibleChat  # noqa: PLC0415

            chat = OpenAICompatibleChat(
                settings.openai_base_url, settings.openai_llm_model, settings.openai_api_key,
                settings.llm_timeout_s, allow_cloud=True, temperature=settings.llm_temperature,
            )
        rag = TreatmentRag(PassageStore(settings.treatment_supabase_url, settings.treatment_supabase_key), chat)
    try:
        refs = load_references(Path(settings.treatment_kb_path)) if settings.treatment_kb_path else ()
    except (OSError, ValueError):
        return TreatmentService(enabled=settings.treatment_enabled, available=False, rag=rag)
    return TreatmentService(refs, demo=demo, enabled=settings.treatment_enabled, rag=rag)


def build_knowledge_import(settings: Settings) -> KnowledgeImport:
    store = PassageStore(settings.treatment_supabase_url, settings.treatment_supabase_key)
    key = settings.openai_api_key if settings.provider == "openai" and settings.synthetic_only else ""
    return KnowledgeImport(store, settings.openai_base_url, key)


def build_patient_directory(settings: Settings) -> PatientDirectory:
    """Patient directory (ADR 12). In synthetic-only mode every patient id must carry the synthetic prefix."""
    directory = JsonPatientDirectory(Path(settings.patients_path) if settings.patients_path else DEFAULT_PATIENTS)
    if settings.synthetic_only and any(not p.patient_id.startswith("MOCK_") for p in directory.list()):
        raise ConfigError("V2T_SYNTHETIC_ONLY: patient ids must start with MOCK_ (AGENT.md invariant 5)")
    return directory


def build_doctor_directory(settings: Settings) -> DoctorDirectory:
    """Doctor directory (ADR 13). In synthetic-only mode every doctor id must carry the synthetic prefix."""
    directory = JsonDoctorDirectory(Path(settings.doctors_path) if settings.doctors_path else DEFAULT_DOCTORS)
    if settings.synthetic_only and any(not d.doctor_id.startswith("MOCK_") for d in directory.list()):
        raise ConfigError("V2T_SYNTHETIC_ONLY: doctor ids must start with MOCK_ (AGENT.md invariant 5)")
    return directory
