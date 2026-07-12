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
    if proposal.coverage_flag:
        return
    memory.append_memory_notes(proposal.project, proposal.memory_notes)
    memory.append_tasks(proposal.project, proposal.tasks)
    memory.mark_processed(proposal.meeting_id, f"{len(proposal.tasks)} tasks, mem updated")
