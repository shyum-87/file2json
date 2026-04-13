from i18n import TRANSLATIONS, t


def test_key_sets_match():
    assert set(TRANSLATIONS["ko"].keys()) == set(TRANSLATIONS["zh"].keys())


def test_t_returns_language_value():
    assert t("files.status_done", "ko") == "완료"
    assert t("files.status_done", "zh") == "已完成"


def test_t_unknown_lang_falls_back_to_ko():
    assert t("files.status_done", "en") == "완료"


def test_t_unknown_key_returns_key():
    assert t("nonexistent.key", "ko") == "nonexistent.key"


def test_t_format_kwargs():
    msg_ko = t("log.success", "ko", name="a.pdf", n=3)
    msg_zh = t("log.success", "zh", name="a.pdf", n=3)
    assert "a.pdf" in msg_ko and "3" in msg_ko
    assert "a.pdf" in msg_zh and "3" in msg_zh


def test_all_format_keys_accept_same_kwargs():
    cases = [
        ("log.success", {"name": "x", "n": 1}),
        ("log.error", {"name": "x", "error": "boom"}),
        ("log.done_toast", {"n": 2}),
        ("files.unsupported_caption", {"n": 1, "exts": ".foo"}),
    ]
    for key, kwargs in cases:
        for lang in ("ko", "zh"):
            t(key, lang, **kwargs)
