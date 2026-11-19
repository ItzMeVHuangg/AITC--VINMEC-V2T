import pytest

from src.v2t.app.review_ui import decisions_from_rows, result_rows, transcript_markdown
from src.v2t.container import Settings, build_service

TEXT = "Lý do khám: đau thắt lưng. VAS sáu. Không sốt. Phản xạ chưa khám."


@pytest.fixture
def result():
    return build_service(Settings()).run_text(TEXT, "MOCK_UI")


def test_rows_and_transcript(result):
    rows = result_rows(result)
    assert len(rows) == len(result.draft.fields) and all(r[8] == "" for r in rows)
    md = transcript_markdown(result)
    assert "VAS 6" in md and "gốc ASR: VAS sáu." in md


def test_decisions_need_explicit_marks(result):
    rows = result_rows(result)
    by_label = {r[2]: r for r in rows}
    by_label["Lý do khám"][8] = "ok"
    by_label["Sốt"][8] = "x"
    by_label["Mức độ đau (VAS 0–10)"][4] = "7"  # edited value
    ds = {d.index: d for d in decisions_from_rows(result, rows)}
    assert ds[by_label["Lý do khám"][0]].action.value == "accept"
    assert ds[by_label["Sốt"][0]].action.value == "reject"
    vas = ds[by_label["Mức độ đau (VAS 0–10)"][0]]
    assert vas.action.value == "edit" and vas.value == 7.0
    assert by_label["Phản xạ"][0] not in ds  # untouched row → no decision → stays unverified


def test_gradio_ui_builds(result):
    pytest.importorskip("gradio")
    from src.v2t.app.review_ui import build_ui

    ui = build_ui(build_service(Settings()), Settings())
    assert ui is not None
