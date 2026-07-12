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
