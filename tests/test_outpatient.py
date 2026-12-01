import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src.v2t.api.app import create_app
from src.v2t.container import Settings, build_service
from src.v2t.extract.llm import OpenAICompatibleChat
from src.v2t.outpatient import DEMO, Reference, ReviewedVisit, SpokenExtractor, TreatmentService, reviewed_record
from src.v2t.treatment_rag import Passage, PassageStore, TreatmentRag

PREFIX = "/v2t/v2/outpatient"
VITALS = "Điều dưỡng vừa đo cho anh: mạch 74, huyết áp 120/78, nhiệt độ 36,7 độ, nhịp thở 16, SpO2 98%."


def legacy_accept(payload: dict, *names: str) -> list[dict]:
    """Review decisions accepting the specialty draft entries with these names (VAS is a specialty entry)."""
    return [{"index": i, "action": "accept"} for i, f in enumerate(payload["draft"]["fields"]) if f["name"] in names]


class SpokenChat:
    """Stands in for the chat model of the supplemental pass on the L4-L5 demo: ticks and numbers from sentences."""

    def complete_json(self, _system, user, _schema):
        segments = json.loads(user)["segments"]

        def item(name, sentence, value=None):
            segment = next(s["segment_id"] for s in segments if sentence in s["text"])
            return {"name": name, "segment_id": segment, "quote": sentence, "value": value}

        return json.dumps({"fields": [
            item("allergy_status", "Không, tôi không dị ứng gì.", "Không"),
            item("home_medication_status", "Không, tôi không uống thuốc gì cả.", "Không"),
            item("pulse_bpm", VITALS, "74"), item("blood_pressure", VITALS, "120/78"),
            item("temperature_c", VITALS, "36,7"), item("weight_kg", "Tôi cao 1m70, nặng 68 cân.", "68"),
            item("travel_14d", "Không, tôi chỉ đi làm rồi về nhà.", "Không"),
            item("oxygen_saturation", VITALS, "99"),  # not what was said: dropped
            item("height_cm", "Anh cao, nặng bao nhiêu?", "170"),  # a question: dropped
        ]})


def test_supabase_retrieval_reads_and_ranks_passages_without_approval_filter(monkeypatch):
    def get(client, url, *, params):
        assert url == "https://example.test/rest/v1/kb_staging_chunks"
        assert params["text_tsv"] == "fts(simple).chân | đau"
        assert "review_state" not in params
        assert client.headers["apikey"] == "test-key"
        row = {"document_id": "test", "version": "1", "section": "Mục mẫu", "source_url": None}
        pages = {
            None: [row | {"chunk_id": "first", "text": "Đau."}],
            "gt.first": [row | {"chunk_id": "second", "text": "Đau chân. Theo dõi phục hồi.",
                                 "category": "rehabilitation_follow_up", "document_id": "another"}],
            "gt.second": [],
        }
        return httpx.Response(200, request=httpx.Request("GET", url), json=pages[params.get("chunk_id")])

    monkeypatch.setattr(httpx.Client, "get", get)
    store = PassageStore("https://example.test", "test-key")
    count, grouped = store.group_sources("Đau chân", baseline=False)
    assert count == 2
    assert [item.chunk_id for _, item in grouped["follow_up"]] == ["second"]
    count, baseline = store.group_sources("Đau chân", baseline=True)
    assert count == 1
    assert [item.chunk_id for _, item in baseline["follow_up"]] == ["first"]


def test_rag_clone_retrieves_before_generation_and_exports_the_same_run(monkeypatch):
    calls = []

    def complete_json(self, _system, user, _schema):
        payload = json.loads(user)
        calls.append(payload)
        assert "nhs-sciatica:follow-up" in payload["passages"]
        assert "fixture:contact-details" not in payload["passages"]
        assert "working_diagnosis" in payload["fields"]
        assert "medical_history" not in payload["fields"]
        item = {"section": "follow_up", "target": "follow_up", "text": "Gợi ý theo dõi từ mô hình.",
                "rationale": "Dựa vào chẩn đoán đã xác nhận.", "field_ids": ["working_diagnosis"],
                "chunk_id": "nhs-sciatica:follow-up",
                "source_quote": "NHS khuyên liên hệ cơ sở chăm sóc ban đầu"}
        return json.dumps({"items": [
            item | {"target": "special_care", "chunk_id": "invented"},
            item | {"target": "special_care", "field_ids": ["medical_history"]},
            item | {"target": "special_care", "source_quote": "Câu trích do mô hình tự tạo ra"},
            item,
        ]})

    monkeypatch.setattr(OpenAICompatibleChat, "complete_json", complete_json)
    settings = Settings(provider="openai", extractor_mode="rules", openai_api_key="test-key")
    client = TestClient(create_app(build_service(settings), settings))
    samples = {row["id"]: row for row in client.get("/v2t/v1/samples").json()}
    clone = samples["demo_l4l5_rag"]
    original = samples["demo_l4l5_plan"]
    assert clone["turns"] == original["turns"]
    transcript = {"dictation_id": "rag-test", "asr_model": "synthetic",
                  "segments": [{k: v for k, v in t.items() if k != "speaker"} for t in clone["turns"]]}
    replay = client.post("/v2t/v1/dictations/transcript", json={"case_id": clone["case_id"], "transcript": transcript})
    review = {key: replay.json()[key] for key in ("draft", "transcript")}
    review.update(review={"verified_by": "dr_mock", "decisions": legacy_accept(review, "pain_vas")},
                  accepted=["working_diagnosis"])
    run = client.post(f"{PREFIX}/suggestions", json=review).json()
    items = {item["target"]: item for section in run["sections"] for item in section["items"]}
    item = items["follow_up"]
    diagnosis = items["plan_diagnosis"]
    assert item["citation"]["chunk_id"] == "nhs-sciatica:follow-up"
    assert diagnosis["citation"]["document_id"] == "reviewed-record"
    assert diagnosis["text"] == "đau rễ L5 trái do thoát vị đĩa đệm L4-L5"
    assert run["trace"]["metrics"]["accepted_count"] == 1
    assert len(run["trace"]["metrics"]["rejected"]) == 3
    assert run["trace"]["target_outcomes"] == {
        "treatment_goals:treatment_goals": "omitted", "non_pharmacological:plan_methods": "omitted",
        "follow_up:follow_up": "accepted", "follow_up:special_care": "rejected",
        "patient_instructions:health_education": "omitted", "medication:treatment_direction": "no_source",
        "procedure_indication:plan_methods": "no_source", "investigations:planned_investigations": "no_source",
    }
    plan = {key: run[key] for key in ("run_id", "revision")}
    plan["decisions"] = [{"suggestion_id": accepted["id"], "action": "accept"} for accepted in (item, diagnosis)]
    exported = client.post(f"{PREFIX}/exports", json={**review, "plan": plan})
    assert exported.status_code == 200
    exported_fields = exported.json()["form"]["outpatient"]["fields"]
    assert exported_fields["follow_up"][0]["value"] == item["text"]
    assert exported_fields["plan_diagnosis"][0]["value"] == diagnosis["text"]
    changed = {**review, "review": {"verified_by": "dr_mock"}}
    assert client.post(f"{PREFIX}/exports", json={**changed, "plan": plan}).status_code == 422
    original_review = {**review, "draft": review["draft"] | {"case_id": original["case_id"]}}
    original_run = client.post(f"{PREFIX}/suggestions", json=original_review).json()
    assert any(i["citation"]["document_id"] == "vm21-demo" for s in original_run["sections"] for i in s["items"])
    assert len(calls) == 1
    numbered_review = {**review, "draft": review["draft"] | {"case_id": samples["case_001"]["case_id"]}}
    numbered_run = client.post(f"{PREFIX}/suggestions", json=numbered_review).json()
    assert numbered_run["trace"]["metrics"]["accepted_count"] == 1
    numbered_plan = {key: numbered_run[key] for key in ("run_id", "revision")}
    numbered_plan["decisions"] = []
    assert client.post(f"{PREFIX}/exports", json={**numbered_review, "plan": numbered_plan}).status_code == 200


def test_rag_grouped_finds_english_source_from_vietnamese_diagnosis(monkeypatch):
    scope = {"version": "1", "document_id": "english", "category": "treatment_indications"}
    follow_up = Passage(**scope, chunk_id="follow-up", title="Sciatica · When to seek help",
                        text="For sciatica, see a GP if your symptoms get worse or affect daily activities.")
    cervical = Passage(**scope, chunk_id="cervical", title="Cervical radiculopathy",
                       text="Reassessment following cervical radiculopathy.")
    monkeypatch.setattr(PassageStore, "candidates", lambda *_args, **_kwargs: [follow_up, cervical])
    store = PassageStore()
    query = "Đau rễ L5 trái do thoát vị đĩa đệm L4-L5"
    assert [row.chunk_id for _, row in store.group_sources(query, baseline=False)[1]["follow_up"]] == ["follow-up"]
    assert not store.group_sources(query, baseline=True)[1]["follow_up"]


def test_rag_supported_targets_and_no_source_are_reported(monkeypatch):
    study_passages = [
        Passage(chunk_id="mock:medication", document_id="mock", version="1", title="Đau rễ L5 › Thuốc",
                category="treatment_indications", text="Tài liệu mô phỏng nêu điều kiện cân nhắc thuốc giảm đau cho đau rễ L5."),
        Passage(chunk_id="mock:procedure", document_id="mock", version="1", title="Đau rễ L5 › Can thiệp",
                category="surgical_indications", text="Tài liệu mô phỏng nêu điều kiện hội chẩn ngoại khoa cho đau rễ L5."),
        Passage(chunk_id="mock:investigation", document_id="mock", version="1", title="Đau rễ L5 › Xét nghiệm",
                category="diagnostic_criteria", text="Tài liệu mô phỏng nêu điều kiện đánh giá xét nghiệm cho đau rễ L5."),
    ]
    original_candidates = PassageStore.candidates
    monkeypatch.setattr(PassageStore, "candidates", lambda self, query, **kwargs:
                        [*original_candidates(self, query, **kwargs), *study_passages])
    goals = (
        ("treatment_goals", "treatment_goals", "nice-ng59:functional-goals"),
        ("plan_methods", "non_pharmacological", "nhs-sciatica:activity"),
        ("follow_up", "follow_up", "nhs-sciatica:follow-up"),
        ("special_care", "follow_up", "nhs-sciatica:urgent-changes"),
        ("health_education", "patient_instructions", "nhs-sciatica:urgent-changes"),
        ("treatment_direction", "medication", "mock:medication"),
        ("plan_methods", "procedure_indication", "mock:procedure"),
        ("planned_investigations", "investigations", "mock:investigation"),
    )

    def complete(_self, _system, payload, _schema):
        data = json.loads(payload)
        assert "mock:medication" not in data["sources_by_section"]["non_pharmacological"]
        assert "mock:investigation" not in data["sources_by_section"]["follow_up"]
        items = []
        for target, section, chunk_id in goals:
            assert chunk_id in data["sources_by_section"][section]
            items.append({"section": section, "target": target, "chunk_id": chunk_id,
                          "text": f"Nội dung mô phỏng {target}", "rationale": "Dữ kiện đã duyệt",
                          "field_ids": ["working_diagnosis"], "source_quote": data["passages"][chunk_id]})
        return json.dumps({"items": items})

    monkeypatch.setattr(OpenAICompatibleChat, "complete_json", complete)
    chat = OpenAICompatibleChat("https://api.example.test/v1", "test-model", "test-key", allow_cloud=True)
    fields = {"working_diagnosis": [{"id": "working_diagnosis", "value": "Đau rễ L5 trái do thoát vị đĩa đệm L4-L5",
                                    "status": "present"}]}
    rag = TreatmentRag(PassageStore(), chat)
    trace = {}
    sections = rag.sections(fields, trace)
    assert trace["metrics"]["accepted_count"] == trace["metrics"]["target_count"] == 8
    methods = [item for section in sections for item in section["items"] if item["target"] == "plan_methods"]
    assert len(methods) == 2
    assert trace["metrics"]["source_target_count"] == 8
    assert set(trace["target_outcomes"].values()) == {"accepted"}
    monkeypatch.setattr(PassageStore, "candidates", lambda *_args, **_kwargs: [])
    trace = {}
    sections = rag.sections(fields, trace)
    assert trace["metrics"]["source_target_count"] == 0
    assert set(trace["target_outcomes"].values()) == {"no_source"}
    assert "llm_input" not in trace
    assert [item["target"] for section in sections for item in section["items"]] == ["plan_diagnosis"]
    trace = {}
    sections = rag.sections({"plan_diagnosis": fields["working_diagnosis"]}, trace, case_id="MOCK_V2T_008")
    assert set(trace["target_outcomes"].values()) == {"missing_data"}
    assert sections[0]["status"] == "recorded" and not sections[0]["items"]


def test_reviewed_visit_to_plan_and_export(tmp_path):
    approved = Reference(
        document_id="fixture", chunk_id="investigation", version="v1", title="Tài liệu giả lập",
        excerpt="Dữ liệu kiểm thử để kiểm tra đường dẫn đến trường xét nghiệm dự kiến.",
        status="approved", section="investigations", target="planned_investigations",
        requirements=[{"field": "working_diagnosis", "equals": "Chẩn đoán giả lập"}],
        text="Nội dung xét nghiệm mô phỏng", rationale="Ca kiểm thử có chẩn đoán làm việc đã được duyệt.",
    )
    kb = tmp_path / "kb.json"
    kb.write_text(f"[{approved.model_dump_json()}]", encoding="utf-8")
    settings = Settings(extractor_mode="rules", treatment_kb_path=str(kb))
    client = TestClient(create_app(build_service(settings), settings))
    assert len(client.get(f"{PREFIX}/catalog").json()["forms"]) == 3
    text = (
        "Lý do khám: đau lưng.\n"
        "Thuốc tại nhà: Thuốc giả A|một viên x 3 ngày|uống.\n"
        "Thuốc tại nhà: Thuốc giả B.\n"
        "Dự kiến xét nghiệm: Mục chưa duyệt.\n"
        "Chiều cao: 150 cm.\n"
        "Cân nặng: 48 kg."
    )
    visit = client.post("/v2t/v1/dictations/text", json={"case_id": "MOCK_OUTPATIENT", "text": text}).json()
    draft = {key: visit[key] for key in ("draft", "transcript")}
    response = client.post(f"{PREFIX}/drafts", json=draft)
    assert response.status_code == 200
    cells = response.json()["candidates"]
    assert [row["name"] for row in cells["home_medications"]["value"]] == ["Thuốc giả A", "Thuốc giả B"]
    assert cells["planned_investigations"]["evidence"][0]["quote"].startswith("Dự kiến xét nghiệm")
    review = {
        **draft, "accepted": ["weight_kg", "height_cm"], "rejected": ["planned_investigations"],
        "review": {"verified_by": "dr_mock", "decisions": []},
        "values": {
            "working_diagnosis": "Chẩn đoán giả lập",
            "home_medications": [cells["home_medications"]["value"][0] | {"dose_days": "bác sĩ xác nhận"},
                                 cells["home_medications"]["value"][1]],
        },
    }
    run = client.post(f"{PREFIX}/suggestions", json=review).json()
    assert len(run["sections"]) == 8
    item, = [item for section in run["sections"] for item in section["items"]]
    assert item["field_ids"] == ["working_diagnosis"] and item["target"] == "planned_investigations"
    plan = {key: run[key] for key in ("revision", "run_id")}
    plan["decisions"] = [{"suggestion_id": item["id"], "action": "edit", "text": "Bác sĩ sửa mục mô phỏng"}]
    response = client.post(f"{PREFIX}/exports", json={**review, "plan": plan})
    assert response.status_code == 200, response.text
    outpatient = response.json()["form"]["outpatient"]
    fields = outpatient["fields"]
    assert "chief_complaint" not in fields and "completed_investigations" not in fields
    assert "performed_treatment" not in fields and "observed_outcome" not in fields
    assert fields["bmi"][0]["value"] == 21.33
    assert len({entry["id"] for entry in fields["home_medications"]}) == 2
    assert fields["home_medications"][0]["value"]["dose_days"] == "bác sĩ xác nhận"
    assert [entry["value"] for entry in fields["planned_investigations"]] == ["Bác sĩ sửa mục mô phỏng"]
    assert outpatient["plan_review"][0]["text"] == item["text"]
    review["values"]["working_diagnosis"] = "Bác sĩ cập nhật chẩn đoán"
    assert client.post(f"{PREFIX}/exports", json={**review, "plan": plan}).status_code == 422
    assert client.post(f"{PREFIX}/suggestions", json={
        **review, "draft": {**review["draft"], "case_id": "REAL"},
    }).status_code == 403

    on_prem = Settings(provider="local", extractor_mode="rules", synthetic_only=False, treatment_kb_path=str(kb))
    on_prem_client = TestClient(create_app(build_service(on_prem), on_prem))
    review["values"]["working_diagnosis"] = "Chẩn đoán giả lập"
    response = on_prem_client.post(f"{PREFIX}/suggestions", json={
        **review, "draft": {**review["draft"], "case_id": "TEST_ON_PREM"},
    })
    assert response.status_code == 200, response.text
    clinical_item, = [item for section in response.json()["sections"] for item in section["items"]]
    assert not clinical_item["demo"] and clinical_item["citation"]["document_id"] == "fixture"


def test_demo_and_screening_use_reviewed_inputs_only():
    result = build_service(Settings(extractor_mode="rules")).run_text("VAS 5.", "MOCK_SCREEN")
    case = ReviewedVisit(draft=result.draft, transcript=result.transcript, review={"verified_by": "dr_mock"},
                         values={"age_years": 6, "travel_14d": "Có"})
    reviewed = reviewed_record(case)
    assert reviewed["record"]["fields"]["screening_result"][0]["value"] == "Dương tính"
    assert not any(s["items"] for s in TreatmentService(demo=True).suggest(reviewed)["sections"])

    case = ReviewedVisit(
        draft=result.draft, transcript=result.transcript,
        review={"verified_by": "dr_mock", "decisions": [{"index": 0, "action": "accept"}]},
        values={"age_years": 7, "travel_14d": "Có"},
    )
    reviewed = reviewed_record(case)
    assert "screening_result" not in reviewed["record"]["fields"]
    assert not any(s["items"] for s in TreatmentService((DEMO,)).suggest(reviewed)["sections"])
    demo_items = [i for s in TreatmentService(demo=True).suggest(reviewed)["sections"] for i in s["items"]]
    assert demo_items[0]["demo"]


def test_full_demo_from_replayed_sample_to_reviewed_plan_export():
    settings = Settings(extractor_mode="rules")
    service = build_service(settings)
    service.spoken_extractor = SpokenExtractor(SpokenChat())
    client = TestClient(create_app(service, settings))
    sample = next(row for row in client.get("/v2t/v1/samples").json() if row["id"] == "demo_l4l5_plan")
    transcript = {
        "dictation_id": "demo-plan-test", "asr_model": "synthetic-script",
        "segments": [{k: v for k, v in turn.items() if k != "speaker"} for turn in sample["turns"]],
    }
    replay = client.post("/v2t/v1/dictations/transcript", json={"case_id": sample["case_id"], "transcript": transcript})
    assert replay.status_code == 200
    draft = {key: replay.json()[key] for key in ("draft", "transcript")}
    assert [f["value"] for f in draft["draft"]["fields"] if f["name"] == "pain_vas"] == [6]
    outpatient_draft = client.post(f"{PREFIX}/drafts", json=draft).json()
    candidates = outpatient_draft["candidates"]
    # natural sentences fill ticks and numbers; a value the sentence does not contain, or a question, is dropped
    assert candidates["allergy_status"]["value"] == candidates["home_medication_status"]["value"] == "Không"
    assert (candidates["pulse_bpm"]["value"], candidates["temperature_c"]["value"]) == (74, 36.7)
    assert candidates["blood_pressure"]["value"] == "120/78" and candidates["weight_kg"]["value"] == 68
    assert candidates["pulse_bpm"]["evidence"][0]["quote"] == VITALS
    assert "oxygen_saturation" not in candidates and "height_cm" not in candidates
    assert candidates["working_diagnosis"]["value"] == "đau rễ L5 trái do thoát vị đĩa đệm L4-L5"
    assert candidates["completed_investigations"]["value"].startswith("MRI")
    review = {**draft, "review": {"verified_by": "dr_mock"}, "accepted": [], "spoken": outpatient_draft["spoken"]}
    sections = client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]
    reasons = {section["reason"] for section in sections}
    reason, = reasons
    assert "Chẩn đoán ban đầu" in reason and "Điểm đau" in reason
    for accepted, legacy, missing, already_reviewed in (
        ([], ("pain_vas",), "Chẩn đoán ban đầu", "Điểm đau"),
        (["working_diagnosis"], (), "Điểm đau", "Chẩn đoán ban đầu"),
    ):
        review["accepted"] = accepted
        review["review"] = {"verified_by": "dr_mock", "decisions": legacy_accept(review, *legacy)}
        sections = client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]
        assert not any(section["items"] for section in sections)
        assert all(missing in section["reason"] and already_reviewed not in section["reason"] for section in sections)
    review["accepted"] = ["working_diagnosis"]
    review["review"] = {"verified_by": "dr_mock", "decisions": legacy_accept(review, "pain_vas")}
    sections = {s["section"]: s for s in client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]}
    assert not sections["medication"]["items"] and "Tiền sử dị ứng" in sections["medication"]["reason"]
    assert not sections["investigations"]["items"] and "MRI" in sections["investigations"]["reason"]
    assert sections["follow_up"]["items"]
    review["accepted"] = list(candidates)
    review["values"] = {"care_level": "Bác sĩ ghi cho ca mô phỏng", "plan_author": "dr_mock",
                        "observed_outcome": "Chưa đánh giá lại tại thời điểm kết thúc lượt khám"}
    response = client.post(f"{PREFIX}/suggestions", json=review)
    assert response.status_code == 200, response.text
    run = response.json()
    assert len(run["sections"]) == 8
    assert all(section["status"] == "drafted" for section in run["sections"])
    items = [item for section in run["sections"] for item in section["items"]]
    assert len(items) == 9
    assert all(item["demo"] and {"working_diagnosis", "pain_present"} <= set(item["field_ids"]) for item in items)
    sections = {s["section"]: s for s in run["sections"]}
    medication, = sections["medication"]["items"]
    assert "ibuprofen 200 mg" in medication["text"] and "Chỉ bắt đầu sau khi bác sĩ" in medication["text"]
    assert {"allergy_status", "home_medication_status", "medical_history"} <= set(medication["field_ids"])
    assert "https://www.nhs.uk/medicines/ibuprofen-for-adults/" in medication["citation"]["excerpt"]
    investigation, = sections["investigations"]["items"]
    assert "creatinin huyết thanh" in investigation["text"] and "completed_investigations" in investigation["field_ids"]
    assert any("7 ngày" in item["text"] for item in sections["follow_up"]["items"])
    assert "bí tiểu" in sections["patient_instructions"]["items"][0]["text"]
    plan = {"revision": run["revision"], "run_id": run["run_id"],
            "decisions": [{"suggestion_id": item["id"], "action": "accept"} for item in items]}
    response = client.post(f"{PREFIX}/exports", json={**review, "plan": plan})
    assert response.status_code == 200, response.text
    outpatient = response.json()["form"]["outpatient"]
    assert {item["target"] for item in items} <= outpatient["fields"].keys()
    assert len(outpatient["plan_review"]) == 9
    assert outpatient["fields"]["observed_outcome"][0]["source_type"] == "clinician_entry"
    assert "performed_treatment" not in outpatient["fields"] and "confirmed_appointment" not in outpatient["fields"]
    review["accepted"].remove("allergy_status")
    review["values"]["allergy_status"] = "Có"
    sections = {s["section"]: s for s in client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]}
    assert not sections["medication"]["items"] and sections["follow_up"]["items"]

    reviewed = reviewed_record(ReviewedVisit.model_validate(review))
    assert not any(section["items"] for section in TreatmentService().suggest(reviewed)["sections"])
    reviewed["record"]["case_id"] = "MOCK_UNRELATED_CASE"
    assert all(item["target"] == "follow_up" for section in TreatmentService(demo=True).suggest(reviewed)["sections"]
               for item in section["items"])


def test_supplemental_llm_preserves_the_complete_statement():
    text = "Tôi chưa rõ có ai trong nhà bị bệnh này."
    result = build_service(Settings(extractor_mode="rules")).run_text(text, "MOCK_SPOKEN")

    class FakeChat:
        def complete_json(self, _system, _user, _schema):
            return (
                '{"fields": [{"name": "illness_course", "segment_id": "s1", "quote": "' + text + '"},'
                '{"name": "general_exam", "segment_id": "s1", "quote": "Tỉnh, tiếp xúc tốt"},'
                '{"name": "specialty_exam", "segment_id": "s1", "quote": "có ai trong nhà bị bệnh này"}]}'
            )

    spoken = SpokenExtractor(FakeChat()).extract(result.transcript)
    assert [(x.name, x.quote) for x in spoken] == [("illness_course", text)]
    case = ReviewedVisit(draft=result.draft, transcript=result.transcript, review={"verified_by": "dr_mock"},
                         spoken=spoken, accepted=["illness_course"])
    field = reviewed_record(case)["record"]["fields"]["illness_course"][0]
    assert field["value"] == text and field["evidence"] == [{"segment_id": "s1", "quote": text}]


@pytest.mark.parametrize(("values", "expected"), [
    ({"travel_14d": "Có", "exposure_14d": "Không", "symptoms_14d": ["Sốt", "Ho và khó thở"]}, "Dương tính"),
    ({"travel_14d": "Có", "symptoms_14d": ["Ho và khó thở"]}, "Âm tính"),
    ({"travel_14d": "Không", "exposure_14d": "Không", "symptoms_14d": ["Sốt", "Phát ban"]}, "Âm tính"),
    ({"travel_14d": "Không", "exposure_14d": "Không"}, "Âm tính"),
    ({"exposure_14d": "Có", "symptoms_14d": ["Không"]}, "Âm tính"),
    ({"exposure_14d": "Có"}, None),
    ({"travel_14d": "Không", "symptoms_14d": ["Sốt", "Tiêu chảy"]}, None),
])
def test_screening_over_six_needs_exposure_and_two_symptoms(values, expected):
    result = build_service(Settings(extractor_mode="rules")).run_text("VAS 5.", "MOCK_SCREEN")
    case = ReviewedVisit(draft=result.draft, transcript=result.transcript, review={"verified_by": "dr_mock"},
                         values={"age_years": 30, **values})
    fields = reviewed_record(case)["record"]["fields"]
    if expected is None:
        assert "screening_result" not in fields
    else:
        entry, = fields["screening_result"]
        assert entry["value"] == expected and entry["rule"] == "screening-over-six.v1"


def test_visit_starts_from_a_registered_patient():
    settings = Settings(extractor_mode="rules")
    client = TestClient(create_app(build_service(settings), settings))
    patients = client.get("/v2t/v2/patients").json()
    assert patients and all(p["patient_id"].startswith("MOCK_") for p in patients)
    patient = next(p for p in patients if p["payer_type"] == "BHYT")
    visit = client.post("/v2t/v1/dictations/text", json={"case_id": patient["patient_id"], "text": "VAS 5."}).json()
    body = {"draft": visit["draft"], "transcript": visit["transcript"], "review": {"verified_by": "dr_mock"},
            "patient_id": patient["patient_id"], "visit_time": "2026-12-01T09:30"}
    response = client.post(f"{PREFIX}/exports", json=body)
    assert response.status_code == 200, response.text
    fields = response.json()["form"]["outpatient"]["fields"]
    assert fields["patient_name"][0]["value"] == patient["patient_name"]
    assert fields["patient_name"][0]["source_type"] == "patient_registry"
    assert fields["insurance_number"][0]["value"] == patient["insurance_number"]
    birth = patient["birth_date"]
    years = 2026 - int(birth[:4]) - ((12, 1) < (int(birth[5:7]), int(birth[8:10])))
    assert fields["age_years"][0]["value"] == years and fields["age_years"][0]["source_type"] == "derived"
    assert fields["examiner"][0]["value"] == "dr_mock"
    # administrative data is never typed over, and an unknown patient is refused
    assert client.post(f"{PREFIX}/exports", json={**body, "values": {"patient_name": "Khác"}}).status_code == 422
    assert client.post(f"{PREFIX}/exports", json={**body, "patient_id": "MOCK_BN-9999"}).status_code == 422
    assert client.post(f"{PREFIX}/exports", json={**body, "patient_id": "BN-0001"}).status_code == 403


def test_previous_visit_doctor_and_sex_personalize_the_record():
    settings = Settings(extractor_mode="rules")
    client = TestClient(create_app(build_service(settings), settings))
    doctor = client.get("/v2t/v2/doctors").json()[0]
    assert doctor["doctor_id"].startswith("MOCK_") and doctor["phrases"]
    patient = next(p for p in client.get("/v2t/v2/patients").json()
                   if p["sex"] == "Nam" and p.get("last_visit", {}).get("home_medications"))
    visit = client.post("/v2t/v1/dictations/text", json={"case_id": patient["patient_id"], "text": "VAS 5."}).json()
    body = {"draft": visit["draft"], "transcript": visit["transcript"], "review": {"verified_by": doctor["name"]},
            "patient_id": patient["patient_id"], "doctor_id": doctor["doctor_id"], "visit_time": "2026-12-01T09:30",
            "carried": ["medical_history", "home_medications"]}
    response = client.post(f"{PREFIX}/exports", json=body)
    assert response.status_code == 200, response.text
    fields = response.json()["form"]["outpatient"]["fields"]
    last = patient["last_visit"]
    assert fields["medical_history"][0]["value"] == last["medical_history"]
    assert fields["medical_history"][0]["source_type"] == "prior_visit"
    assert [e["value"]["name"] for e in fields["home_medications"]] == [m["name"] for m in last["home_medications"]]
    assert fields["examiner"][0]["value"] == doctor["name"]
    assert fields["pregnancy"][0]["value"] == fields["breastfeeding"][0]["value"] == "Không áp dụng"
    # the value comes from the directory only; carrying a field the previous visit lacks, or twice, is refused
    assert client.post(f"{PREFIX}/exports", json={**body, "carried": ["allergens"]}).status_code == 422
    assert client.post(f"{PREFIX}/exports", json={**body, "carried": ["medical_history"],
                                                  "values": {"medical_history": "x"}}).status_code == 422
    assert client.post(f"{PREFIX}/exports", json={**body, "doctor_id": "MOCK_BS-99"}).status_code == 422
