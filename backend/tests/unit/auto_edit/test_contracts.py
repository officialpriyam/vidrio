"""Auto Edit contract: strict request parsing, lenient stored reads, forward-compatible keys."""

from __future__ import annotations

import pytest

from src.auto_edit.contracts import AutoEditError, AutoEditSettings, parse_auto_edit, read_auto_edit


def test_off_is_the_default_and_stores_nothing():
    assert parse_auto_edit(None).to_json() == {}
    assert parse_auto_edit({}).to_json() == {}
    assert AutoEditSettings().to_json() == {}


def test_music_on_stores_the_track():
    assert parse_auto_edit({"music": True}).to_json() == {"music": True, "music_track": "auto"}
    assert parse_auto_edit({"music": True, "music_track": "lofi-1"}).to_json() == {
        "music": True, "music_track": "lofi-1",
    }


@pytest.mark.parametrize("raw", [{"music": 1}, {"music_track": 5}, {"mucis": True}, {"music": "yes"}, "on", [True]])
def test_bad_requests_are_rejected(raw):
    with pytest.raises(AutoEditError):
        parse_auto_edit(raw)


def test_stored_reads_never_raise_and_drop_unknown_keys():
    assert read_auto_edit(None).to_json() == {}
    assert read_auto_edit("not json").to_json() == {}
    assert read_auto_edit({"music": True, "future_toggle": True}).to_json() == {"music": True, "music_track": "auto"}
    assert read_auto_edit('{"music": true, "music_track": "lofi-1"}').to_json() == {
        "music": True, "music_track": "lofi-1",
    }
    # A stored value of the wrong type falls back to that key's default, not to "the whole thing is off".
    assert read_auto_edit({"music": "yes", "music_track": "lofi-1"}).to_json() == {}
