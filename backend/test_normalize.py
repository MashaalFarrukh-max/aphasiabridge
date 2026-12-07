from normalize import normalize_ar

def test_diacritics_removed():
    assert normalize_ar("مَاءٌ") == "ماء"

def test_alef_variants():
    assert normalize_ar("أريد إحضار آلة") == "اريد احضار الة"

def test_tatweel():
    assert normalize_ar("مـــاء") == "ماء"

def test_spaces_and_junk():
    # '@' is junk and removed; '!' is allowed punctuation and kept
    assert normalize_ar("  ماء   !!!@@  من فضلك ") == "ماء !!! من فضلك"

def test_empty():
    assert normalize_ar("") == ""