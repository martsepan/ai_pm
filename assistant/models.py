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
