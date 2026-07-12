from __future__ import annotations
from pathlib import Path
from . import config
from .models import Task, MemoryNote

KNOWLEDGE_FILES = {
    "decision": "decisions.md",
    "business-logic": "business-logic.md",
    "event": "events.md",
    "entity": "entities.md",
}


def task_to_line(task: Task) -> str:
    due = task.due or "—"
    return (
        f"- [ ] {task.text}\n"
        f"      priority: {task.priority} | proj: {task.project} | due: {due}\n"
        f"      source: {task.source} | scheduled: —"
    )


def backlog_path(project: str) -> Path:
    return config.project_dir(project) / "backlog.md"


def append_tasks(project: str, tasks: list[Task]) -> None:
    if not tasks:
        return
    path = backlog_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8") if path.exists() else "# Backlog\n"
    block = "\n".join(task_to_line(t) for t in tasks)
    path.write_text(existing.rstrip() + "\n" + block + "\n", encoding="utf-8")


def _processed_path() -> Path:
    return config.CONTEXT_DIR / ".processed.md"


def is_processed(meeting_id: str) -> bool:
    path = _processed_path()
    return path.exists() and f"fireflies/{meeting_id} |" in path.read_text(encoding="utf-8")


def mark_processed(meeting_id: str, summary: str) -> None:
    path = _processed_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(f"- fireflies/{meeting_id} | {summary}\n")


def append_memory_notes(project: str, notes: list[MemoryNote]) -> None:
    kdir = config.project_dir(project) / "knowledge"
    for note in notes:
        fname = KNOWLEDGE_FILES.get(note.kind)
        if fname is None:
            raise ValueError(f"unknown memory kind: {note.kind!r}")
        path = kdir / fname
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(existing + f"- {note.text} _(джерело: {note.source})_\n", encoding="utf-8")


def load_context(project: str) -> str:
    kdir = config.project_dir(project) / "knowledge"
    if not kdir.exists():
        return ""
    parts = [f"## {p.name}\n{p.read_text(encoding='utf-8')}" for p in sorted(kdir.glob("*.md"))]
    return "\n\n".join(parts)
