"""OpenAI provider (ADR 05) — full web/API flow against a mocked OpenAI (no network, no key)."""

import json
import re

import httpx
import pytest
from fastapi.testclient import TestClient

from src.v2t.api.app import create_app
from src.v2t.asr.openai_stt import OpenAiStt
from src.v2t.container import ConfigError, Settings, build_service
from src.v2t.extract.llm import OpenAICompatibleChat
from src.v2t.normalize.lexicon import load_lexicon

WHISPER_SEGMENTS = [
    {"id": 0, "start": 0.0, "end": 4.0, "text": " Bệnh nhân nam bốn mươi lăm tuổi, đau thắt lưng lan xuống chân trái.",
     "avg_logprob": -0.15, "no_speech_prob": 0.01},
    {"id": 1, "start": 4.0, "end": 7.5, "text": " VAS sáu, lát xếch dương tính bên trái.", "avg_logprob": -0.2,
     "no_speech_prob": 0.02},
    {"id": 2, "start": 7.5, "end": 10.0, "text": " Không rối loạn cơ tròn, có sốt nhẹ.", "avg_logprob": -1.3,
     "no_speech_prob": 0.1},
]


def chat_items(user: str) -> list[dict]:
    """A plausible model answer, grounded in the transcript block it was sent — plus one invented negative."""
    segs = dict(re.findall(r"^\[(s\d+)\] (.*)$", user, re.M))
    items = []
    for sid, text in segs.items():
        if "45 tuổi" in text:
            items.append({"name": "age_years", "status": "present", "value": 45,
                          "evidence": [{"segment_id": sid, "quote": "45 tuổi"}]})
            items.append({"name": "chief_complaint", "status": "present", "value": "đau thắt lưng lan xuống chân trái",
                          "evidence": [{"segment_id": sid, "quote": "đau thắt lưng lan xuống chân trái"}]})
        if "VAS 6" in text:
            items.append({"name": "pain_vas", "status": "present", "value": "6",
                          "evidence": [{"segment_id": sid, "quote": "VAS 6"}]})
            items.append({"name": "straight_leg_raise", "status": "positive", "value": "dương tính bên trái",
                          "evidence": [{"segment_id": sid, "quote": "Lasègue dương tính bên trái"}]})
        if "rối loạn cơ tròn" in text:
            items.append({"name": "bowel_bladder_symptoms", "status": "negative", "value": None,
                          "evidence": [{"segment_id": sid, "quote": "Không rối loạn cơ tròn"}]})
            # invented: "có sốt" quoted as negative → must be dropped by the negation validator
            items.append({"name": "fever", "status": "negative", "value": None,
                          "evidence": [{"segment_id": sid, "quote": "có sốt nhẹ"}]})
    return items


class FakeOpenAI:
    def __init__(self, fail_asr: int | None = None):
        self.requests: list[httpx.Request] = []
        self.fail_asr = fail_asr

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.headers["authorization"] == "Bearer sk-test"
        if request.url.path.endswith("/audio/transcriptions"):
            if self.fail_asr:
                return httpx.Response(self.fail_asr, json={"error": {"message": "nope"}})
            return httpx.Response(200, json={"text": "…", "duration": 10.0, "segments": WHISPER_SEGMENTS})
        if request.url.path.endswith("/chat/completions"):
            body = json.loads(request.content)
            user = body["messages"][1]["content"]
            content = json.dumps({"fields": chat_items(user)}, ensure_ascii=False)
            return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": content}}]})
        return httpx.Response(404)


def openai_settings(**kw) -> Settings:
    return Settings(provider="openai", extractor_mode="llm", openai_api_key="sk-test", **kw)


@pytest.fixture
def fake():
    return FakeOpenAI()


@pytest.fixture
def web_dir(tmp_path):
    """Stands in for `frontend/dist` (the Vite build is not part of the Python test run)."""
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>Voice-to-Form</title>", encoding="utf-8")
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    return tmp_path


@pytest.fixture
def client(fake, web_dir):
    settings = openai_settings()
    return TestClient(create_app(build_service(settings, transport=httpx.MockTransport(fake)), settings, web_dir))


def test_missing_frontend_build_is_explained(fake, tmp_path):
    settings = openai_settings()
    c = TestClient(create_app(build_service(settings, transport=httpx.MockTransport(fake)), settings, tmp_path))
    r = c.get("/")
    assert r.status_code == 503 and "npm run build" in r.text
    assert c.get("/health/ready").status_code == 200


def test_openai_requires_synthetic_only():
    with pytest.raises(ConfigError):
        build_service(openai_settings(synthetic_only=False))


def test_openai_without_key_falls_back_to_rules_and_no_asr():
    svc = build_service(Settings(provider="openai", extractor_mode="llm"))
    assert not svc.asr_ready and svc.extractor.name == "rules.v1"


def test_whisper_request_and_segments(tmp_path, fake):
    audio = tmp_path / "a.webm"
    audio.write_bytes(b"\x1aE\xdf\xa3fake")
    stt = OpenAiStt("sk-test", lexicon=load_lexicon(), transport=httpx.MockTransport(fake))
    t = stt.transcribe(audio, "dict_x")
    body = fake.requests[0].content.decode("utf-8", "replace")
    assert 'name="language"' in body and "\r\n\r\nvi\r\n" in body and "verbose_json" in body
    assert "Lasègue" in body  # lexicon prompt
    assert [s.segment_id for s in t.segments] == ["s1", "s2", "s3"] and t.asr_model == "openai:whisper-1"
    assert t.segments[2].confidence < 0.6 and stt.last_audio_duration_s == 10.0


def test_non_whisper_model_splits_text(tmp_path):
    def handler(request):
        return httpx.Response(200, json={"text": "Không sốt. VAS 6."})

    audio = tmp_path / "a.wav"
    audio.write_bytes(b"RIFF")
    t = OpenAiStt("k", model="gpt-4o-transcribe", transport=httpx.MockTransport(handler)).transcribe(audio, "d")
    assert [s.text for s in t.segments] == ["Không sốt.", "VAS 6."] and t.asr_model == "openai:gpt-4o-transcribe"


def test_chat_uses_strict_schema_and_reports_refusal():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": None, "refusal": "no"}}]})

    chat = OpenAICompatibleChat("https://api.openai.com/v1", "gpt-4o-mini", "k", allow_cloud=True,
                                transport=httpx.MockTransport(handler))
    with pytest.raises(RuntimeError):
        chat.complete_json("s", "u", {"type": "object"})
    rf = seen["body"]["response_format"]
    assert rf["json_schema"]["strict"] is True and seen["body"]["temperature"] == 0.0


def test_full_web_flow_audio_to_reviewed_export(client, fake):
    # 1) the page and its assets load
    page = client.get("/")
    assert "Voice-to-Form" in page.text and page.headers["cache-control"] == "no-cache"
    js = client.get("/assets/index-abc123.js")
    assert js.status_code == 200 and "immutable" in js.headers["cache-control"]
    health = client.get("/health/ready").json()
    assert health["cloud"] and health["asr"] and health["credentials"] and health["asr_model"] == "openai:whisper-1"
    assert client.get("/v2t/v1/samples").json()[0]["id"] == "demo_l4l5_plan"

    # 2) dictation upload → ASR → normalize → LLM → validators
    r = client.post("/v2t/v1/dictations", data={"case_id": "MOCK_WEB_1"},
                    files={"audio": ("dictation.webm", b"\x1aE\xdf\xa3fake", "audio/webm")})
    assert r.status_code == 200, r.text
    result = r.json()
    by = {f["name"]: f for f in result["draft"]["fields"]}
    assert result["transcript"]["segments"][1]["text"].startswith("VAS 6, Lasègue")  # normalized before the LLM
    assert by["age_years"]["value"] == 45 and by["pain_vas"]["value"] == 6
    assert by["bowel_bladder_symptoms"]["status"] == "negative"
    assert "fever" not in by  # invented negative dropped
    codes = {(w["code"], w["field"]) for w in result["warnings"]}
    assert ("NEGATION_NOT_IN_EVIDENCE", "fever") in codes
    assert ("LOW_ASR_CONFIDENCE", "bowel_bladder_symptoms") in codes
    assert result["trace"]["extractor"] == "llm:gpt-4.1" and "asr" in result["trace"]["durations_ms"]
    chat_calls = [q for q in fake.requests if q.url.path.endswith("/chat/completions")]
    assert len(chat_calls) == 1  # single batch on OpenAI

    # 3) per-field review → export
    idx = {f["name"]: i for i, f in enumerate(result["draft"]["fields"])}
    review = {"verified_by": "dr_mock", "decisions": [
        {"index": idx["chief_complaint"], "action": "accept"},
        {"index": idx["pain_vas"], "action": "edit", "status": "present", "value": 7},
        {"index": idx["straight_leg_raise"], "action": "reject"},
    ]}
    out = client.post("/v2t/v1/exports", json={"draft": result["draft"], "review": review, "elapsed_s": 95})
    assert out.status_code == 200, out.text
    raw = out.json()["form"]["fields"]
    assert raw["chief_complaint"]["verification_status"] == "clinician_verified"
    assert raw["pain_vas"]["value"] == 7 and raw["pain_vas"]["source_type"] == "clinician_entry"
    assert "straight_leg_raise" not in raw
    assert raw["age_years"]["verification_status"] == "unverified"
    assert out.json()["stats"] == {"accepted": 1, "edited": 1, "rejected": 1, "undecided": 2}


def test_asr_provider_error_is_502_without_phi(fake):
    fake.fail_asr = 401
    settings = openai_settings()
    c = TestClient(create_app(build_service(settings, transport=httpx.MockTransport(fake)), settings))
    r = c.post("/v2t/v1/dictations", data={"case_id": "MOCK_E"}, files={"audio": ("a.webm", b"x", "audio/webm")})
    assert r.status_code == 502 and "HTTP 401" in r.json()["detail"]


def test_llm_error_surfaces_as_warning(fake):
    def handler(request):
        if request.url.path.endswith("/chat/completions"):
            return httpx.Response(429, json={"error": {"message": "rate"}})
        return fake(request)

    settings = openai_settings()
    c = TestClient(create_app(build_service(settings, transport=httpx.MockTransport(handler)), settings))
    r = c.post("/v2t/v1/dictations/text", json={"case_id": "MOCK_E", "text": "Không sốt."}).json()
    assert any(w["code"] == "LLM_UNAVAILABLE" and "HTTP 429" in w["detail"] for w in r["warnings"])


def test_bad_inputs(client):
    assert client.post("/v2t/v1/dictations", data={"case_id": "MOCK_E"},
                       files={"audio": ("a.exe", b"x", "application/octet-stream")}).status_code == 415
    assert client.post("/v2t/v1/dictations", data={"case_id": "MOCK_E"},
                       files={"audio": ("a.webm", b"", "audio/webm")}).status_code == 400
    assert client.post("/v2t/v1/dictations", data={"case_id": "REAL"},
                       files={"audio": ("a.webm", b"x", "audio/webm")}).status_code == 403
