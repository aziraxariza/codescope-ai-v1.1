"""Focused unit tests for the parser's language routing and call extraction helpers."""

from app.parser.repo_parser import _EXT_TO_LANG, _strip_qualifier


def test_supported_extensions_map_to_languages():
    assert _EXT_TO_LANG[".py"]["ts_lang"] == "python"
    assert _EXT_TO_LANG[".tsx"]["ts_lang"] == "tsx"
    assert _EXT_TO_LANG[".go"]["ts_lang"] == "go"


def test_unsupported_extension_is_not_routed():
    assert ".pdf" not in _EXT_TO_LANG


def test_strip_qualifier_keeps_final_callee_name():
    assert _strip_qualifier("self.validate") == "validate"
    assert _strip_qualifier("Service::run") == "run"
    assert _strip_qualifier("client->send") == "send"
