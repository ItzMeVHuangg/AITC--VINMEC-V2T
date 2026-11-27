from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.v2t.api.app import create_app
from src.v2t.asr.faster_whisper import FasterWhisperStt, logprob_to_confidence
from src.v2t.container import Settings, build_service
from src.v2t.contract.result import DictationResult, Review, apply_review
from src.v2t.normalize.lexicon import load_lexicon

TEXT = "Bệnh nhân nam 45 tuổi. Lý do khám: đau thắt lưng lan xuống chân trái. VAS sáu. Không sốt. Phản xạ chưa khám."


class FakeEngine:
    """Stands in for faster_whisper.WhisperModel."""

    def __init__(self):
        self.kwargs = None

    def transcribe(self, path, **kwargs):
        self.kwargs = kwargs
        segs = [
            SimpleNamespace(start=0.0, end=3.1, text=" Lý do khám đau lưng lờ bốn lờ năm.", avg_logprob=-0.1, no_speech_prob=0.01),
            SimpleNamespace(start=3.1, end=5.0, text="  ", avg_logprob=-2.0, no_speech_prob=0.9),
            SimpleNamespace(start=5.0, end=7.0, text=" Không sốt.", avg_logprob=-1.2, no_speech_prob=0.1),
        ]
        return iter(segs), SimpleNamespace(duration=7.0)


@pytest.fixture
def service():
    return build_service(Settings())


def test_text_pipeline_end_to_end(service):
    r = service.run_text(TEXT, "MOCK_P1")
    by = {f.name: f for f in r.draft.fields}
    assert by["pain_vas"].value == 6 and r.transcript.segments[2].raw_text == "VAS sáu."
    assert by["fever"].status.value == "negative" and by["reflexes"].status.value == "not_assessed"
    assert set(r.trace.durations_ms) == {"normalize", "extract", "validate"}
    assert r.trace.extractor == "rules.v1"
    assert TEXT not in r.trace.model_dump_json()  # trace is PHI-free


def test_audio_pipeline_with_fake_asr():
    engine = FakeEngine()
    stt = FasterWhisperStt("fake-model", lexicon=load_lexicon(), engine=engine)
    svc = build_service(Settings())
    svc.stt = stt
    r = svc.run_audio(Path("x.wav"), "MOCK_P2", "dict_1")
    assert engine.kwargs["language"] == "vi" and "Lasègue" in engine.kwargs["hotwords"]
    assert [s.segment_id for s in r.transcript.segments] == ["s1", "s3"]  # empty segment dropped
    assert "L4-L5" in r.transcript.segments[0].text
    assert r.trace.audio_duration_s == 7.0 and "asr" in r.trace.durations_ms
    assert any(w.code.value == "LOW_ASR_CONFIDENCE" and w.segment_id == "s3" for w in r.warnings)


def test_confidence_mapping():
    assert logprob_to_confidence(None) is None
    assert logprob_to_confidence(0.0) == 1.0
    assert 0 < logprob_to_confidence(-1.0, 0.5) < logprob_to_confidence(-1.0)


@pytest.fixture
def client(service):
    return TestClient(create_app(service, Settings()))


def test_api_text_and_health(client):
    assert client.get("/health/ready").json()["catalog"]["fields"] == 53
    r = client.post("/v2t/v1/dictations/text", json={"case_id": "MOCK_A1", "text": TEXT})
    assert r.status_code == 200
    DictationResult(**r.json())


def test_api_refuses_non_synthetic_case(client):
    r = client.post("/v2t/v1/dictations/text", json={"case_id": "BN_REAL_1", "text": TEXT})
    assert r.status_code == 403


def test_api_audio_needs_asr(client):
    r = client.post("/v2t/v1/dictations", data={"case_id": "MOCK_A1"}, files={"audio": ("a.wav", b"RIFF", "audio/wav")})
    assert r.status_code == 503


def _live_transcript(n_turns: int) -> dict:
    turns = ["Bác bị đau lưng bao lâu rồi?", "Dạ cũng ba tháng rồi.", "Có sốt không bác?", "Không, không sốt.",
             "Đau mấy điểm trên mười?", "Chắc khoảng VAS sáu."]
    return {"dictation_id": "dict_live", "asr_model": "text-input",
            "segments": [{"segment_id": f"t{i + 1}", "start_s": 2.0 * i, "end_s": 2.0 * i + 1.5, "text": t}
                         for i, t in enumerate(turns[:n_turns])]}


def test_api_live_transcript_grows_the_draft(client):
    """Live view: the same growing transcript is re-sent after each turn; fields appear as they are said."""
    names = []
    for n in (2, 4, 6):
        r = client.post("/v2t/v1/dictations/transcript", json={"case_id": "MOCK_L1", "transcript": _live_transcript(n)})
        assert r.status_code == 200
        names.append({f["name"] for f in r.json()["draft"]["fields"]})
    assert "fever" not in names[0] and "fever" in names[1]
    assert "pain_vas" not in names[1] and "pain_vas" in names[2]
    assert names[1] <= names[2]
    assert r.json()["transcript"]["segments"][5]["raw_text"] == "Chắc khoảng VAS sáu."  # normalized server-side


def test_api_live_transcript_guards(client):
    t = _live_transcript(2)
    assert client.post("/v2t/v1/dictations/transcript", json={"case_id": "BN_REAL", "transcript": t}).status_code == 403
    dup = {**t, "segments": [t["segments"][0], t["segments"][0]]}
    assert client.post("/v2t/v1/dictations/transcript", json={"case_id": "MOCK_L1", "transcript": dup}).status_code == 422
    empty = {**t, "segments": []}
    assert client.post("/v2t/v1/dictations/transcript", json={"case_id": "MOCK_L1", "transcript": empty}).status_code == 422


def test_api_transcription_chunk(client, service):
    files = {"audio": ("c.webm", b"\x1aE\xdf\xa3", "audio/webm")}
    assert client.post("/v2t/v1/transcriptions", data={"case_id": "MOCK_L1"}, files=files).status_code == 503
    service.stt = FasterWhisperStt("fake-model", lexicon=load_lexicon(), engine=FakeEngine())
    r = client.post("/v2t/v1/transcriptions", data={"case_id": "MOCK_L1", "dictation_id": "chunk_1"}, files=files)
    assert r.status_code == 200
    body = r.json()
    assert body["dictation_id"] == "chunk_1" and [s["segment_id"] for s in body["segments"]] == ["s1", "s3"]
    assert "raw_text" not in body["segments"][0] or body["segments"][0]["raw_text"] is None  # raw ASR, not normalized


def test_samples_carry_speakers_for_display(client):
    s = client.get("/v2t/v1/samples").json()
    assert len([sample for sample in s if sample["id"].startswith("case_")]) == 20
    speakers = {t["speaker"] for x in s for t in x["turns"]}
    assert {"doctor", "patient"} <= speakers <= {"doctor", "patient", "relative", ""}


def _reviewed(service):
    r = service.run_text(TEXT, "MOCK_R1")
    idx = {f.name: i for i, f in enumerate(r.draft.fields)}
    review = Review(verified_by="dr_mock", decisions=[
        {"index": idx["chief_complaint"], "action": "accept"},
        {"index": idx["pain_vas"], "action": "edit", "value": 7},
        {"index": idx["fever"], "action": "reject"},
    ])
    return r, review


def test_apply_review(service):
    r, review = _reviewed(service)
    raw, stats = apply_review(r.draft, review)
    f = raw["fields"]
    assert f["chief_complaint"]["verification_status"] == "clinician_verified"
    assert f["chief_complaint"]["source_type"] == "ai_inferred" and f["chief_complaint"]["verified_by"] == "dr_mock"
    assert f["pain_vas"]["value"] == 7 and f["pain_vas"]["source_type"] == "clinician_entry"
    assert "fever" not in f
    assert f["reflexes"]["verification_status"] == "unverified"  # undecided stays a draft
    assert (stats.accepted, stats.edited, stats.rejected) == (1, 1, 1)


def test_api_export(client, service):
    r, review = _reviewed(service)
    body = {"draft": r.draft.model_dump(mode="json"), "review": review.model_dump(mode="json")}
    out = client.post("/v2t/v1/exports", json=body)
    assert out.status_code == 200 and out.json()["stats"]["edited"] == 1
    plain = client.post("/v2t/v1/exports", json={"draft": r.draft.model_dump(mode="json")}).json()
    assert all(e["verification_status"] == "unverified" for e in plain["form"]["fields"].values())
