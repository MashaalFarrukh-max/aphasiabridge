"""Offline tests for speech-to-text (no network, no real API key)."""
import os
os.environ.setdefault("LLM_API_KEY", "dummy-key-for-tests")

from fastapi.testclient import TestClient

import engine
import main
import stt


class _R:
    def __init__(self, t): self.text = t


def fake_client(monkeypatch, text=None, exc=None):
    class M:
        @staticmethod
        def generate_content(**k):
            if exc: raise exc
            return _R(text)
    class C: models = M()
    monkeypatch.setattr(engine, "_client", C())
    monkeypatch.setattr(stt.time, "sleep", lambda s: None)


def test_transcribe_returns_clean_text(monkeypatch):
    fake_client(monkeypatch, "  ماء \n  من فضلك ")
    r = stt.transcribe(b"RIFFxxxx", "audio/wav")
    assert r["text"] == "ماء من فضلك" and r["debug"] == ""

def test_transcribe_failure_sets_debug(monkeypatch):
    fake_client(monkeypatch, exc=RuntimeError("429"))
    r = stt.transcribe(b"x", "audio/wav")
    assert r["text"] == "" and r["debug"].startswith("stt error")

def test_endpoint_ok(monkeypatch):
    fake_client(monkeypatch, "ألم رأس")
    r = TestClient(main.app).post("/transcribe", content=b"RIFFxxxx", headers={"Content-Type": "audio/wav"})
    assert r.status_code == 200 and r.json()["text"] == "ألم رأس"

def test_endpoint_accepts_mime_parameters(monkeypatch):
    fake_client(monkeypatch, "ماء")
    r = TestClient(main.app).post("/transcribe", content=b"x", headers={"Content-Type": "audio/wav; codecs=1"})
    assert r.status_code == 200

def test_endpoint_rejects_non_audio():
    r = TestClient(main.app).post("/transcribe", content=b"x", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415

def test_endpoint_rejects_too_large(monkeypatch):
    monkeypatch.setattr(stt, "MAX_BYTES", 10)
    r = TestClient(main.app).post("/transcribe", content=b"x" * 11, headers={"Content-Type": "audio/wav"})
    assert r.status_code == 413

def test_endpoint_empty_body_never_calls_llm(monkeypatch):
    fake_client(monkeypatch, exc=AssertionError("must not be called"))
    r = TestClient(main.app).post("/transcribe", content=b"", headers={"Content-Type": "audio/wav"})
    assert r.status_code == 200 and r.json()["debug"] == "empty audio"

def test_demo_page_has_mic():
    t = TestClient(main.app).get("/demo").text
    assert 'id="mic"' in t and "/transcribe" in t and "speechSynthesis" in t
