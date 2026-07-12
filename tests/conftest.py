import pytest
from assistant import config

@pytest.fixture
def ctx(tmp_path, monkeypatch):
    """Ізольований context/ у tmp; повертає корінь."""
    monkeypatch.setattr(config, "CONTEXT_DIR", tmp_path)
    monkeypatch.setattr(config, "PROJECTS_FILE", tmp_path / "projects.yaml")
    return tmp_path
