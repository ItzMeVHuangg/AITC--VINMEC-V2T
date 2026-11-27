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
