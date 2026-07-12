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
