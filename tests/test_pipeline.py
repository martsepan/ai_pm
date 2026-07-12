from assistant import pipeline, memory, config
from assistant.brain import FakeBrain
from assistant.models import Transcript, Sentence, Proposal, Task, MemoryNote

def _fetcher(_id):
    return Transcript(_id, "LEAF", "2026-07-11", [Sentence("Kate", "X", 14.0)])

def test_run_uses_fetcher_and_brain(ctx):
    p = Proposal(project="leaf", meeting_id="m1",
                 tasks=[Task("Уточнити X", "urgent-important", "leaf", "fireflies/m1@00:14")])
    got = pipeline.run("m1", "leaf", FakeBrain(p), context_loader=lambda _p: "", fetcher=_fetcher)
    assert got is p

def test_apply_writes_all_and_marks_processed(ctx):
    p = Proposal(project="leaf", meeting_id="m1",
                 memory_notes=[MemoryNote("decision", "Відклали X", "fireflies/m1@00:14")],
                 tasks=[Task("Уточнити X", "urgent-important", "leaf", "fireflies/m1@00:14")])
    pipeline.apply(p)
    assert memory.is_processed("m1") is True
    assert "Уточнити X" in (config.project_dir("leaf") / "backlog.md").read_text(encoding="utf-8")
    assert "Відклали X" in (config.project_dir("leaf") / "knowledge" / "decisions.md").read_text(encoding="utf-8")

def test_apply_does_nothing_when_coverage_flagged(ctx):
    p = Proposal(project="leaf", meeting_id="m1", coverage_flag="no transcript")
    pipeline.apply(p)
    assert memory.is_processed("m1") is False
    assert not (config.project_dir("leaf") / "backlog.md").exists()
