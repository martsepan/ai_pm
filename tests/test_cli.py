import builtins
from assistant import cli, memory, config
from assistant.brain import FakeBrain
from assistant.models import Transcript, Sentence, Proposal, Task

def _proposal():
    return Proposal(project="leaf", meeting_id="m1",
                    tasks=[Task("Уточнити X", "urgent-important", "leaf", "fireflies/m1@00:14")])

def _patch_run(monkeypatch, proposal):
    monkeypatch.setattr(cli.pipeline, "run", lambda *a, **k: proposal)

def test_format_proposal_lists_tasks():
    out = cli.format_proposal(_proposal())
    assert "Задачі ПМа" in out and "Уточнити X" in out

def test_main_applies_on_yes(ctx, monkeypatch, capsys):
    _patch_run(monkeypatch, _proposal())
    monkeypatch.setattr(builtins, "input", lambda *_: "y")
    cli.main(["m1", "--project", "leaf"], brain_factory=lambda: FakeBrain(_proposal()))
    assert memory.is_processed("m1") is True
    assert "Уточнити X" in (config.project_dir("leaf") / "backlog.md").read_text(encoding="utf-8")

def test_main_skips_write_on_no(ctx, monkeypatch):
    _patch_run(monkeypatch, _proposal())
    monkeypatch.setattr(builtins, "input", lambda *_: "n")
    cli.main(["m1", "--project", "leaf"], brain_factory=lambda: FakeBrain(_proposal()))
    assert memory.is_processed("m1") is False

def test_main_applies_on_yes_flag_without_prompt(ctx, monkeypatch):
    _patch_run(monkeypatch, _proposal())
    cli.main(["m1", "--project", "leaf", "--yes"], brain_factory=lambda: FakeBrain(_proposal()))
    assert memory.is_processed("m1") is True

def test_main_skips_already_processed(ctx, monkeypatch, capsys):
    memory.mark_processed("m1", "prior")
    called = {"run": False}
    monkeypatch.setattr(cli.pipeline, "run", lambda *a, **k: called.__setitem__("run", True))
    cli.main(["m1"], brain_factory=lambda: FakeBrain(_proposal()))
    assert called["run"] is False
