"""Offline tests: no network, no real API key. Run with:  pytest -q"""
import os
os.environ.setdefault("LLM_API_KEY", "dummy-key-for-tests")

import pytest
import engine
from fastapi.testclient import TestClient


# ---------- verifier ----------
@pytest.mark.parametrize("s", ["أريد كوب ماء من فضلك", "أريد شيئًا", "هل يمكنك إحضار الماء؟"])
def test_valid_accepts_good_arabic(s):
    assert engine._valid(s, 10)

@pytest.mark.parametrize("s", [
    "أريد water", "أريد 3 أكواب", "أريد ٣ أكواب", "http://x.com",
    "أشعر بنوبة قلبية", "عندي سرطان", "", "   ", None, 123,
])
def test_valid_rejects_bad(s):
    assert not engine._valid(s, 10)

def test_valid_word_limit():
    assert engine._valid(" ".join(["كلمة"] * 10), 10)
    assert not engine._valid(" ".join(["كلمة"] * 11), 10)

def test_clean_list_dedupes_and_limits():
    out = engine._clean_list(["أريد ماء", "أريد ماء", "أنا عطشان", "أنا جائع", "أنا تعبان"], 10, 3)
    assert out == ["أريد ماء", "أنا عطشان", "أنا جائع"]

# ---------- parsing ----------
def test_parse_strips_code_fences():
    raw = '```json\n{"status":"ok","suggestions":["أ"],"clarify_options":[]}\n```'
    assert engine._parse(raw)["status"] == "ok"

def test_parse_ignores_preamble():
    assert engine._parse('Sure! {"status":"unclear","suggestions":[],"clarify_options":[]} done')["status"] == "unclear"

def test_parse_bad_json_raises():
    with pytest.raises(Exception):
        engine._parse("no json here")

# ---------- clarify menu ----------
def test_clarify_only_from_menu():
    out = engine._clean_clarify(["هل تقصد شيئًا آخر؟", "أشعر بألم"])
    assert len(out) == 2 and all(o in engine.ALLOWED_CLARIFY for o in out)
    assert "أشعر بألم" in out

def test_clarify_empty_falls_back_to_defaults():
    assert engine._clean_clarify([]) == engine.DEFAULT_CLARIFY

# ---------- suggest_logic with a fake LLM ----------
def fake(monkeypatch, payload=None, exc=None):
    def _f(msg):
        if exc: raise exc
        return payload
    monkeypatch.setattr(engine, "_call_llm", _f)

def test_ok_path(monkeypatch):
    fake(monkeypatch, {"status": "ok", "suggestions": ["رأسي يؤلمني", "أشعر بألم في رأسي"], "clarify_options": []})
    r = engine.suggest_logic("ألم", ["رأس"], {"names": [], "politeness": "polite"})
    assert r["status"] == "ok" and len(r["suggestions"]) == 2 and r["clarify_options"] == []
    assert r["debug"] == "" and isinstance(r["latency_ms"], int)

def test_all_suggestions_fail_verifier_falls_back_to_unclear(monkeypatch):
    fake(monkeypatch, {"status": "ok", "suggestions": ["I want water", "عندي سرطان"], "clarify_options": []})
    r = engine.suggest_logic("ماء", [], {})
    assert r["status"] == "unclear" and r["suggestions"] == []
    assert r["clarify_options"] == engine.DEFAULT_CLARIFY
    assert r["debug"] == "all suggestions failed verifier"

def test_llm_error_falls_back_and_sets_debug(monkeypatch):
    fake(monkeypatch, exc=RuntimeError("429"))
    r = engine.suggest_logic("ماء", [], {})
    assert r["status"] == "unclear" and r["debug"].startswith("llm error")

def test_unclear_from_model_uses_menu(monkeypatch):
    fake(monkeypatch, {"status": "unclear", "suggestions": [], "clarify_options": ["أريد المساعدة", "شيء مخترع"]})
    r = engine.suggest_logic("هذا", [], {})
    assert r["status"] == "unclear"
    assert all(o in engine.ALLOWED_CLARIFY for o in r["clarify_options"]) and len(r["clarify_options"]) == 2

def test_empty_input_never_calls_llm(monkeypatch):
    fake(monkeypatch, exc=AssertionError("LLM must not be called for empty input"))
    r = engine.suggest_logic("", [], {})
    assert r["status"] == "unclear" and r["clarify_options"] == engine.DEFAULT_CLARIFY

def test_profile_is_passed_to_prompt(monkeypatch):
    seen = {}
    def _f(msg):
        seen["msg"] = msg
        return {"status": "ok", "suggestions": ["اتصل بأحمد"], "clarify_options": []}
    monkeypatch.setattr(engine, "_call_llm", _f)
    engine.suggest_logic("اتصل", ["أحمد"], {"names": ["أحمد", "سارة"], "politeness": "casual"})
    assert "أحمد, سارة" in seen["msg"] and "casual" in seen["msg"]

def test_normalization_applied_before_llm(monkeypatch):
    seen = {}
    def _f(msg):
        seen["msg"] = msg
        return {"status": "ok", "suggestions": ["أريد ماء"], "clarify_options": []}
    monkeypatch.setattr(engine, "_call_llm", _f)
    engine.suggest_logic("مَاءٌ", ["إلى"], {})
    assert "ماء الي" in seen["msg"]

# ---------- HTTP contract ----------
def test_api_contract_and_no_log_endpoint(monkeypatch):
    import main
    fake(monkeypatch, {"status": "ok", "suggestions": ["أريد ماء من فضلك"], "clarify_options": []})
    c = TestClient(main.app)
    assert c.get("/health").json() == {"ok": True}
    r = c.post("/suggest", json={"text": "ماء", "symbols": ["من فضلك"],
                                 "profile": {"names": [], "politeness": "polite"}}).json()
    assert set(["status", "suggestions", "clarify_options"]).issubset(r)
    assert r["status"] in ("ok", "unclear")
    assert c.get("/log").status_code == 404          # privacy: inputs are not publicly readable

def test_api_accepts_minimal_body(monkeypatch):
    import main
    fake(monkeypatch, {"status": "unclear", "suggestions": [], "clarify_options": []})
    assert TestClient(main.app).post("/suggest", json={}).status_code == 200
