import pytest
from assistant.models import Task, Proposal, PRIORITIES

def test_task_rejects_bad_priority():
    with pytest.raises(ValueError):
        Task(text="x", priority="nope", project="leaf", source="fireflies/1@00:01")

def test_task_accepts_valid_priority():
    t = Task(text="x", priority="urgent-important", project="leaf", source="fireflies/1@00:01")
    assert t.due is None

def test_priorities_are_four_quadrants():
    assert PRIORITIES == ("urgent-important", "important", "urgent-delegate", "later")

def test_proposal_defaults_empty():
    p = Proposal(project="leaf", meeting_id="1")
    assert p.tasks == [] and p.memory_notes == [] and p.coverage_flag is None
