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
