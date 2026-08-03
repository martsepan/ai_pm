---
type: plan
title: MVP Milestone 1 — Capture Core (ручний ланцюг «міт → мої задачі»)
description: TDD-план першого наскрізного слайсу — Fireflies-транскрипт → grounded-пропозиція (мозок через гейтвей) → апрув → запис у памʼять/беклог LEAF. Тільки локальні записи.
tags: [plan, mvp, milestone-1]
timestamp: 2026-07-10T00:00:00Z
---

# MVP Milestone 1 — Capture Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Довести наскрізний ланцюг для LEAF — за id мітингу дістати транскрипт із Fireflies, отримати grounded-пропозицію (мої задачі ПМа + оновлення памʼяті), показати її, і **лише на апрув** записати у локальні файли `context/`.

**Architecture:** Python-харнес (V2). Детермінований плумбінг (config, моделі, читання/запис памʼяті, Fireflies-fetch, CLI) — звичайний Python, покритий тестами. Єдиний AI-крок — «мозок» (`brain.ClaudeBrain`): транскрипт+контекст → `Proposal`, викликається через **гейтвей** `claude.eventyr.cloud` (той самий корпоративний токен, що в Claude Code — D16). Мозок захований за інтерфейсом `Brain`, тож пайплайн тестується з `FakeBrain`.

**Tech Stack:** Python ≥ 3.11 · `pyyaml` · `requests` · `anthropic` · `pytest`. Джерело моделі — Anthropic Messages через гейтвей (env `ANTHROPIC_BASE_URL`, ключ через наявний `claude-gw-key` helper / `ANTHROPIC_API_KEY`). Fireflies — GraphQL API (`FIREFLIES_API_KEY`).

## Global Constraints

Кожна задача неявно включає ці правила:

- **Grounding (cite-or-abstain):** кожна задача/нотатка памʼяті МАЄ поле `source` з тайм-кодом транскрипту; без джерела — не вигадувати, пропускати. Порожній/обірваний транскрипт → `coverage_flag`, порожні списки.
- **Propose, don't execute:** запис у файли відбувається ТІЛЬКИ після явного апруву. **M1 пише лише в локальні `context/` файли** — жодних Jira/Telegram/календаря.
- **Матриця пріоритетів (enum, точні значення):** `urgent-important` | `important` | `urgent-delegate` | `later`.
- **AI-доступ:** мозок ходить через гейтвей (env вище), **не через підписку**. Ключ оновлюється тим самим helper-ом, що й Claude Code.
- **Мова:** наратив/повідомлення — українською; код, ідентифікатори, назви файлів — англійською.
- **Ізоляція:** M1 працює лише з namespace `context/leaf/`.
- Один коміт на задачу.

## File Structure

```
assistant/
├── __init__.py
├── config.py        # шляхи + завантаження context/projects.yaml
├── models.py        # dataclasses: Sentence, Transcript, Task, MemoryNote, Proposal; enum PRIORITIES
├── memory.py        # читання/запис context/: backlog, processed-ledger, knowledge, load_context
├── fireflies.py     # fetch_transcript(meeting_id) через Fireflies GraphQL
├── brain.py         # Brain (Protocol), FakeBrain, ClaudeBrain (через гейтвей)
├── pipeline.py      # run() = fetch+brain; apply() = записати пропозицію
└── cli.py           # entrypoint `process_meeting`
tests/
├── conftest.py      # фікстура tmp context dir
├── test_config.py
├── test_models.py
├── test_memory.py
├── test_fireflies.py
├── test_brain.py
├── test_pipeline.py
└── test_cli.py
context/
├── projects.yaml    # реєстр проєктів (LEAF)
└── leaf/{index.md, knowledge/{index.md, decisions.md, business-logic.md, events.md, entities.md}, backlog.md}
```

---

### Task 1: Project scaffolding + config loader

**Files:**
- Create: `pyproject.toml`, `assistant/__init__.py`, `assistant/config.py`, `context/projects.yaml`, `tests/conftest.py`, `tests/test_config.py`

**Interfaces:**
- Produces: `config.REPO_ROOT`, `config.CONTEXT_DIR`, `config.PROJECTS_FILE`, `config.project_dir(key: str) -> Path`, `config.load_projects(path: Path = PROJECTS_FILE) -> dict[str, ProjectConfig]`; `ProjectConfig(key, google_calendar_id, fireflies_title_contains, aliases)`.

- [ ] **Step 1: Create packaging + deps**

`pyproject.toml`:
```toml
[project]
name = "assistant"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["pyyaml>=6", "requests>=2.31", "anthropic>=0.40"]

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.scripts]
process_meeting = "assistant.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`assistant/__init__.py`:
```python
```
(порожній файл)

- [ ] **Step 2: Seed the LEAF registry**

`context/projects.yaml`:
```yaml
projects:
  leaf:
    google_calendar_id: "REPLACE_WITH_LEAF_CALENDAR_ID"
    fireflies_match:
      title_contains: ["LEAF", "Leafio"]
      participants: ["@leafio"]
    aliases: ["Leafio", "LEAF"]
```

- [ ] **Step 3: Write the failing test**

`tests/conftest.py`:
```python
import pytest
from assistant import config

@pytest.fixture
def ctx(tmp_path, monkeypatch):
    """Ізольований context/ у tmp; повертає корінь."""
    monkeypatch.setattr(config, "CONTEXT_DIR", tmp_path)
    monkeypatch.setattr(config, "PROJECTS_FILE", tmp_path / "projects.yaml")
    return tmp_path
```

`tests/test_config.py`:
```python
from assistant import config

def test_load_projects_parses_leaf(ctx):
    (ctx / "projects.yaml").write_text(
        "projects:\n"
        "  leaf:\n"
        "    google_calendar_id: cal-123\n"
        "    fireflies_match:\n"
        "      title_contains: [LEAF, Leafio]\n"
        "    aliases: [Leafio]\n",
        encoding="utf-8",
    )
    projects = config.load_projects(config.PROJECTS_FILE)
    assert set(projects) == {"leaf"}
    leaf = projects["leaf"]
    assert leaf.google_calendar_id == "cal-123"
    assert leaf.fireflies_title_contains == ["LEAF", "Leafio"]

def test_project_dir(ctx):
    assert config.project_dir("leaf") == ctx / "leaf"
```

- [ ] **Step 4: Run test to verify it fails**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL (`ModuleNotFoundError: assistant.config` / attribute errors).

- [ ] **Step 5: Implement `assistant/config.py`**

```python
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CONTEXT_DIR = REPO_ROOT / "context"
PROJECTS_FILE = CONTEXT_DIR / "projects.yaml"


@dataclass(frozen=True)
class ProjectConfig:
    key: str
    google_calendar_id: str
    fireflies_title_contains: list[str]
    aliases: list[str]


def load_projects(path: Path = PROJECTS_FILE) -> dict[str, "ProjectConfig"]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    result: dict[str, ProjectConfig] = {}
    for key, cfg in (data.get("projects") or {}).items():
        fm = cfg.get("fireflies_match") or {}
        result[key] = ProjectConfig(
            key=key,
            google_calendar_id=cfg.get("google_calendar_id", ""),
            fireflies_title_contains=list(fm.get("title_contains", [])),
            aliases=list(cfg.get("aliases", [])),
        )
    return result


def project_dir(key: str) -> Path:
    return CONTEXT_DIR / key
```

- [ ] **Step 6: Run test to verify it passes**

Run: `python -m pytest tests/test_config.py -v` → Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml assistant/__init__.py assistant/config.py context/projects.yaml tests/conftest.py tests/test_config.py
git commit -m "feat(assistant): project scaffolding + config loader"
```

---

### Task 2: Domain models + priorities

**Files:**
- Create: `assistant/models.py`, `tests/test_models.py`

**Interfaces:**
- Produces: `PRIORITIES: tuple[str, ...]`; `Sentence(speaker, text, start)`; `Transcript(meeting_id, title, date, sentences)`; `Task(text, priority, project, source, due=None)` (raises `ValueError` on bad priority); `MemoryNote(kind, text, source)`; `Proposal(project, meeting_id, memory_notes=[], tasks=[], optional_actions=[], coverage_flag=None)`.

- [ ] **Step 1: Write the failing test**

`tests/test_models.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_models.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/models.py`**

```python
from __future__ import annotations
from dataclasses import dataclass, field

PRIORITIES = ("urgent-important", "important", "urgent-delegate", "later")


@dataclass
class Sentence:
    speaker: str
    text: str
    start: float  # seconds from meeting start


@dataclass
class Transcript:
    meeting_id: str
    title: str
    date: str  # ISO 8601
    sentences: list[Sentence]


@dataclass
class Task:
    text: str
    priority: str
    project: str
    source: str
    due: str | None = None

    def __post_init__(self) -> None:
        if self.priority not in PRIORITIES:
            raise ValueError(f"invalid priority: {self.priority!r} (allowed: {PRIORITIES})")


@dataclass
class MemoryNote:
    kind: str  # 'decision' | 'business-logic' | 'event' | 'entity'
    text: str
    source: str


@dataclass
class Proposal:
    project: str
    meeting_id: str
    memory_notes: list[MemoryNote] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    optional_actions: list[str] = field(default_factory=list)
    coverage_flag: str | None = None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_models.py -v` → Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add assistant/models.py tests/test_models.py
git commit -m "feat(assistant): domain models + Eisenhower priorities"
```

---

### Task 3: Memory store (backlog, processed-ledger, knowledge, load_context)

**Files:**
- Create: `assistant/memory.py`, `tests/test_memory.py`

**Interfaces:**
- Consumes: `models.Task`, `models.MemoryNote`; `config.project_dir`, `config.CONTEXT_DIR`.
- Produces: `task_to_line(task) -> str`; `append_tasks(project, tasks)`; `is_processed(meeting_id) -> bool`; `mark_processed(meeting_id, summary)`; `append_memory_notes(project, notes)`; `load_context(project) -> str`. Processed-ledger path = `config.CONTEXT_DIR / ".processed.md"` (computed at call-time).

- [ ] **Step 1: Write the failing test**

`tests/test_memory.py`:
```python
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

def test_append_memory_notes_by_kind(ctx):
    memory.append_memory_notes("leaf", [MemoryNote(kind="decision", text="Відклали X", source="fireflies/1@00:03")])
    body = (config.project_dir("leaf") / "knowledge" / "decisions.md").read_text(encoding="utf-8")
    assert "Відклали X" in body

def test_load_context_concatenates_knowledge(ctx):
    memory.append_memory_notes("leaf", [MemoryNote(kind="event", text="Реліз у Q3", source="fireflies/1@00:05")])
    assert "Реліз у Q3" in memory.load_context("leaf")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_memory.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/memory.py`**

```python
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
    return path.exists() and f"fireflies/{meeting_id}" in path.read_text(encoding="utf-8")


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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_memory.py -v` → Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add assistant/memory.py tests/test_memory.py
git commit -m "feat(assistant): file-based memory store (backlog, ledger, knowledge)"
```

---

### Task 4: Fireflies transcript fetch

**Files:**
- Create: `assistant/fireflies.py`, `tests/test_fireflies.py`

**Interfaces:**
- Consumes: `models.Transcript`, `models.Sentence`.
- Produces: `fetch_transcript(meeting_id, *, api_key=None, session=None) -> Transcript`; `TranscriptNotReady(Exception)`.

> **Verify at implementation:** підтвердити точні назви полів Fireflies GraphQL (`sentences.speaker_name`, `text`, `start_time`; `title`, `date`) за їхньою схемою. Тест мокає HTTP, тож зміна назв не ламає тест — лише реальний виклик.

- [ ] **Step 1: Write the failing test**

`tests/test_fireflies.py`:
```python
import pytest
from assistant import fireflies

class _Resp:
    def __init__(self, payload): self._p = payload
    def raise_for_status(self): pass
    def json(self): return self._p

class _Session:
    def __init__(self, payload): self._p = payload; self.calls = []
    def post(self, url, json, headers, timeout):
        self.calls.append((url, json, headers)); return _Resp(self._p)

def test_fetch_transcript_maps_sentences():
    payload = {"data": {"transcript": {
        "id": "m1", "title": "LEAF weekly", "date": "2026-07-11",
        "sentences": [{"speaker_name": "Kate", "text": "Відкладаємо X", "start_time": 14.0}],
    }}}
    s = _Session(payload)
    t = fireflies.fetch_transcript("m1", api_key="k", session=s)
    assert t.meeting_id == "m1" and t.title == "LEAF weekly"
    assert t.sentences[0].speaker == "Kate" and t.sentences[0].start == 14.0
    assert "Bearer k" in s.calls[0][2]["Authorization"]

def test_fetch_transcript_not_ready_raises():
    s = _Session({"data": {"transcript": None}})
    with pytest.raises(fireflies.TranscriptNotReady):
        fireflies.fetch_transcript("m1", api_key="k", session=s)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fireflies.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/fireflies.py`**

```python
from __future__ import annotations
import os
import requests
from .models import Transcript, Sentence

FIREFLIES_URL = "https://api.fireflies.ai/graphql"

_QUERY = """
query Transcript($id: String!) {
  transcript(id: $id) {
    id
    title
    date
    sentences { speaker_name text start_time }
  }
}
"""


class TranscriptNotReady(Exception):
    """Транскрипт ще не готовий або мітинг не записаний."""


def fetch_transcript(meeting_id: str, *, api_key: str | None = None, session=None) -> Transcript:
    api_key = api_key or os.environ["FIREFLIES_API_KEY"]
    session = session or requests.Session()
    resp = session.post(
        FIREFLIES_URL,
        json={"query": _QUERY, "variables": {"id": meeting_id}},
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=30,
    )
    resp.raise_for_status()
    data = (resp.json().get("data") or {}).get("transcript")
    if not data or not data.get("sentences"):
        raise TranscriptNotReady(meeting_id)
    sentences = [
        Sentence(
            speaker=s.get("speaker_name", ""),
            text=s.get("text", ""),
            start=float(s.get("start_time", 0)),
        )
        for s in data["sentences"]
    ]
    return Transcript(
        meeting_id=data["id"],
        title=data.get("title", ""),
        date=str(data.get("date", "")),
        sentences=sentences,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fireflies.py -v` → Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add assistant/fireflies.py tests/test_fireflies.py
git commit -m "feat(assistant): Fireflies transcript fetch"
```

---

### Task 5: Brain (interface + FakeBrain + ClaudeBrain via gateway)

**Files:**
- Create: `assistant/brain.py`, `tests/test_brain.py`

**Interfaces:**
- Consumes: `models.Transcript`, `models.Proposal`, `models.Task`, `models.MemoryNote`.
- Produces: `Brain` (Protocol with `propose(transcript, context, project) -> Proposal`); `FakeBrain(proposal)`; `ClaudeBrain(client=None, model="claude-opus-4-8")`. `ClaudeBrain` парсить строгий JSON у `Proposal`.

> **AI-доступ (D16):** `ClaudeBrain` створює `anthropic.Anthropic()`, який читає `ANTHROPIC_BASE_URL` (гейтвей) і ключ із env — той самий транспорт, що Claude Code. У M1 мозок робить один structured-виклик Messages. Апгрейд до повного Claude Agent SDK зі скілом `pm-meeting-capture` + Fireflies MCP (щоб мозок сам ходив по контекст) — коли зʼявиться потреба в tool-use; env і білінг ті самі.

- [ ] **Step 1: Write the failing test**

`tests/test_brain.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_brain.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/brain.py`**

```python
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
        data = json.loads(msg.content[0].text)
        return Proposal(
            project=project,
            meeting_id=transcript.meeting_id,
            memory_notes=[MemoryNote(kind=n["kind"], text=n["text"], source=n["source"])
                          for n in data.get("memory_notes", [])],
            tasks=[Task(text=t["text"], priority=t["priority"], project=project,
                        source=t["source"], due=t.get("due"))
                   for t in data.get("tasks", [])],
            optional_actions=list(data.get("optional_actions", [])),
            coverage_flag=data.get("coverage_flag"),
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_brain.py -v` → Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add assistant/brain.py tests/test_brain.py
git commit -m "feat(assistant): brain interface + FakeBrain + ClaudeBrain via gateway"
```

---

### Task 6: Pipeline (run + apply)

**Files:**
- Create: `assistant/pipeline.py`, `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `brain.Brain`, `memory` (append/mark/load), `fireflies.fetch_transcript`.
- Produces: `run(meeting_id, project, brain, *, context_loader=memory.load_context, fetcher=fireflies.fetch_transcript) -> Proposal`; `apply(proposal) -> None` (пише notes → tasks → mark_processed).

- [ ] **Step 1: Write the failing test**

`tests/test_pipeline.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_pipeline.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/pipeline.py`**

```python
from __future__ import annotations
from .models import Proposal
from .brain import Brain
from . import memory
from . import fireflies


def run(meeting_id: str, project: str, brain: Brain, *,
        context_loader=memory.load_context,
        fetcher=fireflies.fetch_transcript) -> Proposal:
    transcript = fetcher(meeting_id)
    context = context_loader(project)
    return brain.propose(transcript, context, project)


def apply(proposal: Proposal) -> None:
    memory.append_memory_notes(proposal.project, proposal.memory_notes)
    memory.append_tasks(proposal.project, proposal.tasks)
    memory.mark_processed(proposal.meeting_id, f"{len(proposal.tasks)} tasks, mem updated")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_pipeline.py -v` → Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add assistant/pipeline.py tests/test_pipeline.py
git commit -m "feat(assistant): pipeline run + apply"
```

---

### Task 7: CLI `process_meeting` + full-suite green

**Files:**
- Create: `assistant/cli.py`, `tests/test_cli.py`

**Interfaces:**
- Consumes: `pipeline.run`, `pipeline.apply`, `memory.is_processed`, `brain.ClaudeBrain`.
- Produces: `format_proposal(proposal) -> str`; `main(argv=None, *, brain_factory=ClaudeBrain) -> None`. Аргументи CLI: `meeting_id`, `--project leaf`, `--yes`.

- [ ] **Step 1: Write the failing test**

`tests/test_cli.py`:
```python
import builtins
from assistant import cli, memory, config
from assistant.brain import FakeBrain
from assistant.models import Transcript, Sentence, Proposal, Task

def _proposal():
    return Proposal(project="leaf", meeting_id="m1",
                    tasks=[Task("Уточнити X", "urgent-important", "leaf", "fireflies/m1@00:14")])

def _patch_run(monkeypatch, proposal):
    monkeypatch.setattr(cli.pipeline, "run", lambda *a, **k: proposal)
    monkeypatch.setattr(cli.pipeline, "fireflies", cli.pipeline.fireflies, raising=False)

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

def test_main_skips_already_processed(ctx, monkeypatch, capsys):
    memory.mark_processed("m1", "prior")
    called = {"run": False}
    monkeypatch.setattr(cli.pipeline, "run", lambda *a, **k: called.__setitem__("run", True))
    cli.main(["m1"], brain_factory=lambda: FakeBrain(_proposal()))
    assert called["run"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py -v` → Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `assistant/cli.py`**

```python
from __future__ import annotations
import argparse
from . import memory, pipeline
from .brain import ClaudeBrain
from .models import Proposal


def format_proposal(p: Proposal) -> str:
    lines = [f"# Пропозиція по міту {p.meeting_id} (проєкт {p.project})"]
    if p.coverage_flag:
        lines.append(f"\n⚠️ COVERAGE: {p.coverage_flag}")
    lines.append("\n## 🧠 У памʼять:")
    lines += [f"- [{n.kind}] {n.text}  ({n.source})" for n in p.memory_notes] or ["- (нічого)"]
    lines.append("\n## ✅ Задачі ПМа:")
    lines += [f"- ({t.priority}) {t.text}  [{t.source}]" for t in p.tasks] or ["- (нічого)"]
    if p.optional_actions:
        lines.append("\n## 🤖 Можу зробити сам:")
        lines += [f"- {a}" for a in p.optional_actions]
    return "\n".join(lines)


def main(argv=None, *, brain_factory=ClaudeBrain) -> None:
    ap = argparse.ArgumentParser(prog="process_meeting")
    ap.add_argument("meeting_id")
    ap.add_argument("--project", default="leaf")
    ap.add_argument("--yes", action="store_true", help="застосувати без запиту")
    args = ap.parse_args(argv)

    if memory.is_processed(args.meeting_id):
        print(f"Міт {args.meeting_id} вже оброблено — пропускаю.")
        return

    proposal = pipeline.run(args.meeting_id, args.project, brain_factory())
    print(format_proposal(proposal))
    if proposal.coverage_flag:
        return
    if not args.yes and input("\nЗастосувати? (y/n) ").strip().lower() not in ("y", "yes", "так"):
        print("Скасовано — нічого не записано.")
        return
    pipeline.apply(proposal)
    print("Записано у беклог/памʼять.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the full suite**

Run: `python -m pytest -v`
Expected: усі тести PASS (config, models, memory, fireflies, brain, pipeline, cli).

- [ ] **Step 5: Manual smoke (реальний виклик через гейтвей)**

Передумови: env `ANTHROPIC_BASE_URL=https://claude.eventyr.cloud` + ключ (helper `claude-gw-key`/`ANTHROPIC_API_KEY`), `FIREFLIES_API_KEY`, заповнений `context/leaf/knowledge/*`.
Run: `python -m assistant.cli <реальний_fireflies_meeting_id> --project leaf`
Expected: друкується пропозиція (задачі з тайм-кодами); на `y` → задачі зʼявляються в `context/leaf/backlog.md`, памʼять оновлюється, міт у `.processed.md`; повторний запуск каже «вже оброблено».

- [ ] **Step 6: Commit**

```bash
git add assistant/cli.py tests/test_cli.py
git commit -m "feat(assistant): process_meeting CLI (walking skeleton complete)"
```

---

## Acceptance (M1 done)

- `python -m pytest` — усе зелене.
- `python -m assistant.cli <id> --project leaf` дає grounded-пропозицію (задачі ПМа з квадрантом + `source`, памʼять-нотатки з джерелом); на апрув пише **лише** в `context/leaf/*` та `.processed.md`; повтор не дублює; порожній транскрипт → `coverage_flag` і нуль записів.
- Жодних зовнішніх записів (Jira/Telegram/календар) — за Global Constraints.

## Наступні Milestones (окремі плани після M1)

- **M2 — Calendar trigger:** `calendar_sync` (pull-sync → `context/leaf/calendar.md`) + `trigger` (детекція «міт завершився» за часом) + дедуп із `.processed.md`.
- **M3 — Telegram channel:** доставка пропозиції + апрув реплаєм замість CLI.
- **M4 — Scheduler:** cron/launchd (або Claude Code scheduled task), retry на неготовий транскрипт, coverage-флаги в Telegram.
