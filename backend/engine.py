import os, re, json, time
from google import genai
from google.genai import types
from normalize import normalize_ar

MODEL = "gemini-3.5-flash-lite"   # do not change after Day 2
_client = genai.Client(api_key=os.environ["LLM_API_KEY"].strip())

# Clarify options come ONLY from this fixed menu (the model picks, it never invents).
ALLOWED_CLARIFY = [
    "أحتاج شيئًا",
    "أشعر بألم",
    "أريد الذهاب إلى مكان",
    "أريد الاتصال بشخص",
    "أريد المساعدة",
    "أريد أن أقول شيئًا",
]
DEFAULT_CLARIFY = ALLOWED_CLARIFY[:2]
_CLARIFY_MAP = {normalize_ar(c): c for c in ALLOWED_CLARIFY}

SYSTEM_PROMPT = """You help an Arabic-speaking adult with expressive aphasia say what they mean.
They know exactly what they want to say but cannot find the words.
You receive fragments or symbol labels, plus optional profile details.

RULES
1. Output ONLY one JSON object. No markdown, no code fences, no explanation.
2. Schema: {"status": "ok" or "unclear", "suggestions": [...], "clarify_options": [...]}
3. Write simple Modern Standard Arabic in the first person, as if the user is speaking.
4. Give 1 to 3 suggestions, each at most 10 words, each different in wording, each directly completing what the user meant. One short sentence each. No extra sentences.
5. Use ONLY the meaning in the input. Do NOT add: objects, places, people, reasons, times, amounts, degree words, diagnoses, medicines, extra requests, or claims about what is happening (for example do not say "it is time to pray").
6. Direction of action: a verb plus a person (for example "call" + "my son") means the USER wants to do that action to that person, as a request or wish. Never turn it into "that person did it to me".
7. Use "من فضلك" ONLY when the user asks another person to give or do something (give me, bring me, call, help). Never use it with statements about feelings, pain, or states, and never with "I want to <do it myself>". If politeness is "casual", it may be omitted.
8. If the input is too vague, or could mean very different things, return status "unclear", suggestions [], and exactly 2 clarify_options chosen EXACTLY, word for word, from this menu, picking the two most relevant:
   - أحتاج شيئًا
   - أشعر بألم
   - أريد الذهاب إلى مكان
   - أريد الاتصال بشخص
   - أريد المساعدة
   - أريد أن أقول شيئًا
   Never write any other clarify option. Do not guess.
9. Use a profile name only if the fragments clearly refer to that person.
10. Arabic letters only. No digits, Latin letters, or emoji.

EXAMPLES
Input: كتاب + أعطني
Output: {"status":"ok","suggestions":["أعطني الكتاب من فضلك","هل يمكنك إعطائي الكتاب؟"],"clarify_options":[]}

Input: عطش
Output: {"status":"ok","suggestions":["أنا عطشان","أشعر بالعطش"],"clarify_options":[]}

Input: ألم + يد
Output: {"status":"ok","suggestions":["يدي تؤلمني","أشعر بألم في يدي"],"clarify_options":[]}

Input: صديق + اتصل
Output: {"status":"ok","suggestions":["اتصل بصديقي من فضلك","أريد الاتصال بصديقي"],"clarify_options":[]}

Input: هذا
Output: {"status":"unclear","suggestions":[],"clarify_options":["أحتاج شيئًا","أريد المساعدة"]}
"""

MAX_WORDS = 10
_AR_ONLY = re.compile(r"^[\u0621-\u064A\u064B-\u0652\s؟،.!]+$")
BANNED = ["تشخيص", "سرطان", "جلطة", "سكتة", "نوبة قلبية", "جرعة", "ملغ", "ملجم"]

LOG = []   # every request is saved here for your evidence table


def _parse(raw: str) -> dict:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    return json.loads(raw[start:end + 1])


def _valid(s, max_words) -> bool:
    if not isinstance(s, str):
        return False
    s = s.strip()
    if not s or len(s.split()) > max_words:
        return False
    if not _AR_ONLY.match(s):          # blocks digits, Latin letters, URLs, emoji
        return False
    return not any(b in s for b in BANNED)


def _clean_list(items, max_words, limit):
    out = []
    for s in items or []:
        if _valid(s, max_words) and s.strip() not in out:
            out.append(s.strip())
    return out[:limit]


def _clean_clarify(items):
    """Keep only options from the fixed menu; fill up to 2 from the defaults."""
    out = []
    for s in items or []:
        if isinstance(s, str):
            menu_item = _CLARIFY_MAP.get(normalize_ar(s))
            if menu_item and menu_item not in out:
                out.append(menu_item)
    for d in DEFAULT_CLARIFY:
        if len(out) >= 2:
            break
        if d not in out:
            out.append(d)
    return out[:2]


def _call_llm(user_msg: str) -> dict:
    last_err = None
    for attempt in range(3):           # retry with a growing pause (helps with rate limits)
        try:
            r = _client.models.generate_content(
                model=MODEL,
                contents=user_msg,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.3,
                ),
            )
            return _parse(r.text)
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise last_err


def suggest_logic(text: str, symbols: list, profile: dict) -> dict:
    t0 = time.time()
    clean = normalize_ar(" ".join([text, *symbols]))
    debug = ""

    if not clean:
        result = {"status": "unclear", "suggestions": [], "clarify_options": DEFAULT_CLARIFY}
    else:
        names = ", ".join(profile.get("names", [])) or "none"
        user_msg = (f"Fragments: {clean}\n"
                    f"Profile names: {names}\n"
                    f"Politeness: {profile.get('politeness', 'polite')}")
        try:
            data = _call_llm(user_msg)
            sugg = _clean_list(data.get("suggestions"), MAX_WORDS, 3)
            if data.get("status") == "ok" and sugg:
                result = {"status": "ok", "suggestions": sugg, "clarify_options": []}
            else:
                if data.get("status") == "ok":
                    debug = "all suggestions failed verifier"
                result = {"status": "unclear", "suggestions": [],
                          "clarify_options": _clean_clarify(data.get("clarify_options"))}
        except Exception as e:
            debug = f"llm error: {type(e).__name__}: {str(e)[:100]}"
            result = {"status": "unclear", "suggestions": [], "clarify_options": DEFAULT_CLARIFY}

    result["latency_ms"] = int((time.time() - t0) * 1000)
    result["debug"] = debug
    LOG.append({"input": clean, **result})
    return result