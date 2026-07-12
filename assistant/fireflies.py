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
