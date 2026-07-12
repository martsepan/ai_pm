from __future__ import annotations
import json
from typing import Protocol
from .models import Transcript, Proposal, Task, MemoryNote

SYSTEM_PROMPT = """Ти — асистент проєктного менеджера. На вході — транскрипт зустрічі та наявний контекст проєкту.
Поверни СТРОГО один JSON-обʼєкт (без тексту навколо) за схемою:
{
 "memory_notes": [{"kind": "decision|business-logic|event|entity", "text": "...", "source": "fireflies/<id>@MM:SS"}],
 "tasks": [{"text": "...", "priority": "urgent-important|important|urgent-delegate|later", "source": "fireflies/<id>@MM:SS", "due": null}],
 "optional_actions": ["..."],
 "coverage_flag": null
}
Правила:
- Задачі — ТІЛЬКИ для ПМа (напр. «уточнити в клієнта X», «поставити міт», «перечитати доку»), НЕ для команди.
- Кожен пункт МАЄ мати source із тайм-кодом; якщо джерела нема — НЕ вигадуй, пропусти пункт.
- priority — квадрант Ейзенхауера з переліку вище.
- Порожній/обірваний транскрипт → постав coverage_flag (текст) і поверни порожні списки.
- Жодного тексту поза JSON."""


def _extract_json(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        if t.lower().startswith("json"):
            t = t[4:]
        t = t.strip()
    start, end = t.find("{"), t.rfind("}")
    return t[start:end + 1] if start != -1 and end > start else t


class Brain(Protocol):
    def propose(self, transcript: Transcript, context: str, project: str) -> Proposal: ...


class FakeBrain:
    def __init__(self, proposal: Proposal) -> None:
        self._proposal = proposal

    def propose(self, transcript: Transcript, context: str, project: str) -> Proposal:
        return self._proposal


def _transcript_to_text(t: Transcript) -> str:
    out = []
    for s in t.sentences:
        mm, ss = int(s.start // 60), int(s.start % 60)
        out.append(f"[{mm:02d}:{ss:02d}] {s.speaker}: {s.text}")
    return "\n".join(out)


class ClaudeBrain:
    def __init__(self, client=None, model: str = "claude-opus-4-8") -> None:
        if client is None:
            from anthropic import Anthropic  # reads ANTHROPIC_BASE_URL (gateway) + key from env
            client = Anthropic()
        self._client = client
        self._model = model

    def propose(self, transcript: Transcript, context: str, project: str) -> Proposal:
        user = (
            f"КОНТЕКСТ ПРОЄКТУ {project}:\n{context or '(порожньо)'}\n\n"
            f"ТРАНСКРИПТ (id={transcript.meeting_id}):\n{_transcript_to_text(transcript)}"
        )
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user}],
        )
        data = json.loads(_extract_json(msg.content[0].text))
        return Proposal(
            project=project,
            meeting_id=transcript.meeting_id,
            memory_notes=[MemoryNote(kind=n["kind"], text=n["text"], source=n["source"])
                          for n in data.get("memory_notes", []) if n.get("source")],
            tasks=[Task(text=t["text"], priority=t["priority"], project=project,
                        source=t["source"], due=t.get("due"))
                   for t in data.get("tasks", []) if t.get("source")],
            optional_actions=list(data.get("optional_actions", [])),
            coverage_flag=data.get("coverage_flag"),
        )
