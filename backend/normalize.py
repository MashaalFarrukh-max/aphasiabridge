import re

_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
_ALEF_VARIANTS = re.compile(r"[إأآٱ]")
_JUNK = re.compile(r"[^\u0600-\u06FFa-zA-Z0-9\s؟?!.,،]")
_SPACES = re.compile(r"\s+")

def normalize_ar(text: str) -> str:
    if not text:
        return ""
    text = _DIACRITICS.sub("", text)
    text = _ALEF_VARIANTS.sub("ا", text)
    text = text.replace("ى", "ي")
    text = _JUNK.sub(" ", text)
    return _SPACES.sub(" ", text).strip()