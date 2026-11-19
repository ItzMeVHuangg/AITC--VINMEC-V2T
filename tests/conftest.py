import pytest


@pytest.fixture(autouse=True)
def _isolated_data_dir(tmp_path, monkeypatch):
    """Tests never write review-session logs into the repo's data/ folder."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
