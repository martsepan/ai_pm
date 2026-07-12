import pytest
from assistant import memory, config
from assistant.models import Task, MemoryNote

def _task(text="Уточнити X", pr="urgent-important"):
    return Task(text=text, priority=pr, project="leaf", source="fireflies/1@00:14:22")

def test_task_to_line_has_priority_and_source():
    line = memory.task_to_line(_task())
    assert "- [ ] Уточнити X" in line
    assert "priority: urgent-important" in line
    assert "source: fireflies/1@00:14:22" in line

def test_append_tasks_writes_backlog(ctx):
    memory.append_tasks("leaf", [_task(), _task("Поставити міт", "important")])
    body = (config.project_dir("leaf") / "backlog.md").read_text(encoding="utf-8")
    assert body.count("- [ ]") == 2

def test_processed_ledger_roundtrip(ctx):
    assert memory.is_processed("abc") is False
    memory.mark_processed("abc", "2 tasks")
    assert memory.is_processed("abc") is True

def test_processed_ledger_no_substring_collision(ctx):
    memory.mark_processed("m10", "x")
    assert memory.is_processed("m1") is False
    assert memory.is_processed("m10") is True

def test_append_memory_notes_by_kind(ctx):
    memory.append_memory_notes("leaf", [MemoryNote(kind="decision", text="Відклали X", source="fireflies/1@00:03")])
    body = (config.project_dir("leaf") / "knowledge" / "decisions.md").read_text(encoding="utf-8")
    assert "Відклали X" in body

def test_load_context_concatenates_knowledge(ctx):
    memory.append_memory_notes("leaf", [MemoryNote(kind="event", text="Реліз у Q3", source="fireflies/1@00:05")])
    assert "Реліз у Q3" in memory.load_context("leaf")

def test_append_memory_notes_rejects_unknown_kind(ctx):
    with pytest.raises(ValueError):
        memory.append_memory_notes("leaf", [MemoryNote(kind="bogus", text="x", source="src")])

def test_load_context_empty_when_no_knowledge_dir(ctx):
    assert memory.load_context("leaf") == ""
