from fastapi.testclient import TestClient

from src.v2t.api.app import create_app
from src.v2t.container import Settings, build_service
from src.v2t.outpatient import DEMO, Reference, ReviewedVisit, SpokenExtractor, TreatmentService, reviewed_record

PREFIX = "/v2t/v2/outpatient"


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
        "Thuốc tại nhà: Thuốc giả A||một viên|3|uống.\n"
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
            "home_medications": [cells["home_medications"]["value"][0] | {"dose": "bác sĩ xác nhận"},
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
    assert fields["home_medications"][0]["value"]["dose"] == "bác sĩ xác nhận"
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
    client = TestClient(create_app(build_service(settings), settings))
    sample = next(row for row in client.get("/v2t/v1/samples").json() if row["id"] == "demo_l4l5_plan")
    transcript = {
        "dictation_id": "demo-plan-test", "asr_model": "synthetic-script",
        "segments": [{k: v for k, v in turn.items() if k != "speaker"} for turn in sample["turns"]],
    }
    replay = client.post("/v2t/v1/dictations/transcript", json={"case_id": sample["case_id"], "transcript": transcript})
    assert replay.status_code == 200
    draft = {key: replay.json()[key] for key in ("draft", "transcript")}
    candidates = client.post(f"{PREFIX}/drafts", json=draft).json()["candidates"]
    assert candidates["pain_vas"]["value"] == 6
    assert candidates["working_diagnosis"]["evidence"][0]["segment_id"] == "s16"
    assert candidates["completed_investigations"]["value"].startswith("MRI")
    review = {**draft, "review": {"verified_by": "dr_mock"}, "accepted": []}
    sections = client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]
    reasons = {section["reason"] for section in sections}
    reason, = reasons
    assert "Chẩn đoán ban đầu" in reason and "Điểm đau" in reason
    for accepted, missing, already_reviewed in (
        ("pain_vas", "Chẩn đoán ban đầu", "Điểm đau"),
        ("working_diagnosis", "Điểm đau", "Chẩn đoán ban đầu"),
    ):
        review["accepted"] = [accepted]
        sections = client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]
        assert not any(section["items"] for section in sections)
        assert all(missing in section["reason"] and already_reviewed not in section["reason"] for section in sections)
    review["accepted"] = ["working_diagnosis", "pain_vas"]
    sections = {s["section"]: s for s in client.post(f"{PREFIX}/suggestions", json=review).json()["sections"]}
    assert not sections["medication"]["items"] and "Dị ứng" in sections["medication"]["reason"]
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
                '{"fields": [{"name": "family_history", "segment_id": "s1", "quote": "' + text + '"},'
                '{"name": "general_exam", "segment_id": "s1", "quote": "Tỉnh, tiếp xúc tốt"},'
                '{"name": "illness_course", "segment_id": "s1", "quote": "có ai trong nhà bị bệnh này"}]}'
            )

    spoken = SpokenExtractor(FakeChat()).extract(result.transcript)
    assert [(x.name, x.quote) for x in spoken] == [("family_history", text)]
    case = ReviewedVisit(draft=result.draft, transcript=result.transcript, review={"verified_by": "dr_mock"},
                         spoken=spoken, accepted=["family_history"])
    field = reviewed_record(case)["record"]["fields"]["family_history"][0]
    assert field["value"] == text and field["evidence"] == [{"segment_id": "s1", "quote": text}]
