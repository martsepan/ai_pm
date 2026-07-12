import json
from assistant.brain import FakeBrain, ClaudeBrain
from assistant.models import Transcript, Sentence, Proposal, Task

def _tr():
    return Transcript("m1", "LEAF", "2026-07-11", [Sentence("Kate", "Відкладаємо X", 14.0)])

def test_fake_brain_returns_given_proposal():
    p = Proposal(project="leaf", meeting_id="m1", tasks=[Task("Уточнити X", "urgent-important", "leaf", "fireflies/m1@00:14")])
    assert FakeBrain(p).propose(_tr(), "ctx", "leaf") is p

class _Msg:
    def __init__(self, text): self.content = [type("B", (), {"text": text})]

class _Client:
    def __init__(self, text): self._text = text; self.messages = self
    def create(self, **kw): self.kw = kw; return _Msg(self._text)

def test_claude_brain_parses_json_into_proposal():
    raw = json.dumps({
        "memory_notes": [{"kind": "decision", "text": "Відклали X до Q3", "source": "fireflies/m1@00:14"}],
        "tasks": [{"text": "Уточнити бізнес-логіку Y", "priority": "urgent-important",
                   "source": "fireflies/m1@00:14", "due": None}],
        "optional_actions": ["нарізати 3 тіки"],
        "coverage_flag": None,
    })
    brain = ClaudeBrain(client=_Client(raw))
    p = brain.propose(_tr(), "ctx", "leaf")
    assert p.tasks[0].priority == "urgent-important"
    assert p.tasks[0].project == "leaf"
    assert p.memory_notes[0].kind == "decision"
    assert p.optional_actions == ["нарізати 3 тіки"]

def test_claude_brain_parses_fenced_json_into_same_proposal():
    payload = {
        "memory_notes": [{"kind": "decision", "text": "Відклали X до Q3", "source": "fireflies/m1@00:14"}],
        "tasks": [{"text": "Уточнити бізнес-логіку Y", "priority": "urgent-important",
                   "source": "fireflies/m1@00:14", "due": None}],
        "optional_actions": ["нарізати 3 тіки"],
        "coverage_flag": None,
    }
    fenced = "```json\n" + json.dumps(payload) + "\n```"
    brain = ClaudeBrain(client=_Client(fenced))
    p = brain.propose(_tr(), "ctx", "leaf")
    assert p.tasks[0].priority == "urgent-important"
    assert p.tasks[0].project == "leaf"
    assert p.memory_notes[0].kind == "decision"
    assert p.optional_actions == ["нарізати 3 тіки"]

def test_claude_brain_drops_tasks_and_notes_without_source():
    raw = json.dumps({
        "memory_notes": [
            {"kind": "decision", "text": "Без джерела", "source": ""},
            {"kind": "decision", "text": "З джерелом", "source": "fireflies/m1@00:14"},
        ],
        "tasks": [
            {"text": "Без джерела", "priority": "urgent-important", "source": "", "due": None},
            {"text": "Без ключа source", "priority": "urgent-important", "due": None},
            {"text": "З джерелом", "priority": "urgent-important",
             "source": "fireflies/m1@00:14", "due": None},
        ],
        "optional_actions": [],
        "coverage_flag": None,
    })
    brain = ClaudeBrain(client=_Client(raw))
    p = brain.propose(_tr(), "ctx", "leaf")
    assert len(p.tasks) == 1
    assert p.tasks[0].text == "З джерелом"
    assert len(p.memory_notes) == 1
    assert p.memory_notes[0].text == "З джерелом"
