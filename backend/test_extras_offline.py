"""Offline tests for the optional faithfulness check, latency CSV and /demo page."""
import os
os.environ.setdefault("LLM_API_KEY", "dummy-key-for-tests")

import csv
import pytest
from fastapi.testclient import TestClient

import engine
import faithfulness
import main


def ok_result(sugg):
    return {"status": "ok", "suggestions": list(sugg), "clarify_options": [], "latency_ms": 100, "debug": ""}

# ---------- faithfulness.apply ----------
def test_drops_flagged_suggestions(monkeypatch):
    monkeypatch.setattr(faithfulness, "check", lambda c, s: [False, True])
    r = faithfulness.apply(ok_result(["رأسي يؤلمني", "رأسي يؤلمني منذ الصباح"]), "ألم", ["رأس"])
    assert r["status"] == "ok" and r["suggestions"] == ["رأسي يؤلمني"]

def test_all_flagged_becomes_unclear(monkeypatch):
    monkeypatch.setattr(faithfulness, "check", lambda c, s: [True, True])
    r = faithfulness.apply(ok_result(["أ", "ب"]), "x", [])
    assert r["status"] == "unclear" and r["suggestions"] == []
    assert r["clarify_options"] == engine.DEFAULT_CLARIFY
    assert "faithfulness" in r["debug"]

def test_checker_failure_is_fail_open_and_visible(monkeypatch):
    def boom(c, s): raise RuntimeError("down")
    monkeypatch.setattr(faithfulness, "check", boom)
    r = faithfulness.apply(ok_result(["أريد ماء"]), "ماء", [])
    assert r["status"] == "ok" and r["suggestions"] == ["أريد ماء"]
    assert r["debug"].startswith("faithfulness check skipped")

def test_unclear_results_are_not_rechecked(monkeypatch):
    def boom(c, s): raise AssertionError("must not be called")
    monkeypatch.setattr(faithfulness, "check", boom)
    r = {"status": "unclear", "suggestions": [], "clarify_options": ["أ", "ب"], "latency_ms": 5, "debug": ""}
    assert faithfulness.apply(dict(r), "x", []) == r

def test_check_parses_and_validates_model_reply(monkeypatch):
    class R:  text = '```json\n{"results":[{"i":0,"adds_info":false},{"i":1,"adds_info":true}]}\n```'
    class M:  generate_content = staticmethod(lambda **k: R())
    class C:  models = M()
    monkeypatch.setattr(engine, "_client", C())
    assert faithfulness.check("ألم رأس", ["أ", "ب"]) == [False, True]

def test_check_rejects_wrong_count(monkeypatch):
    class R:  text = '{"results":[{"i":0,"adds_info":false}]}'
    class M:  generate_content = staticmethod(lambda **k: R())
    class C:  models = M()
    monkeypatch.setattr(engine, "_client", C())
    monkeypatch.setattr(faithfulness.time, "sleep", lambda s: None)
    with pytest.raises(Exception):
        faithfulness.check("x", ["أ", "ب"])

# ---------- endpoint wiring ----------
def test_endpoint_uses_faithfulness_only_when_enabled(monkeypatch):
    monkeypatch.setattr(engine, "_call_llm", lambda m: {"status": "ok", "suggestions": ["أ ب", "ج د"], "clarify_options": []})
    monkeypatch.setattr(faithfulness, "check", lambda c, s: [False, True])
    c = TestClient(main.app)
    monkeypatch.delenv("FAITHFULNESS_CHECK", raising=False)
    assert len(c.post("/suggest", json={"text": "ك"}).json()["suggestions"]) == 2   # off by default
    monkeypatch.setenv("FAITHFULNESS_CHECK", "1")
    assert len(c.post("/suggest", json={"text": "ك"}).json()["suggestions"]) == 1   # on

def test_latency_csv_has_no_user_text(monkeypatch, tmp_path):
    p = tmp_path / "lat.csv"
    monkeypatch.setenv("LATENCY_CSV", str(p))
    monkeypatch.setattr(engine, "_call_llm", lambda m: {"status": "ok", "suggestions": ["أريد ماء"], "clarify_options": []})
    c = TestClient(main.app)
    c.post("/suggest", json={"text": "كلمة_سرية_ماء"}); c.post("/suggest", json={"text": "ماء"})
    rows = list(csv.reader(open(p, encoding="utf-8")))
    assert rows[0] == ["timestamp", "status", "n_suggestions", "latency_ms", "debug"] and len(rows) == 3
    assert "سرية" not in open(p, encoding="utf-8").read()

def test_demo_page_served():
    r = TestClient(main.app).get("/demo")
    assert r.status_code == 200 and "speechSynthesis" in r.text and 'dir="rtl"' in r.text
