"""Auto Edit music library: discovery, ids, limits and uploads, in a temporary folder."""

from __future__ import annotations

import pytest

from src.auto_edit import library


@pytest.fixture
def music_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_EDIT_MUSIC_DIR", str(tmp_path))
    return tmp_path


def test_scan_lists_audio_only_with_path_free_ids(music_dir):
    (music_dir / "Night Drive.mp3").write_bytes(b"x")
    (music_dir / "chill_loop.wav").write_bytes(b"x")
    (music_dir / "notes.txt").write_bytes(b"x")
    (music_dir / ".hidden.mp3").write_bytes(b"x")
    (music_dir / "auto.m4a").write_bytes(b"x")  # reserved: the "auto" request value
    uploads = music_dir / "uploads"
    uploads.mkdir()
    (uploads / "b2f1.ogg").write_bytes(b"x")

    tracks = library.scan()
    assert [(track.id, track.label) for track in tracks] == [
        ("chill_loop", "chill loop"), ("night-drive", "Night Drive"), ("b2f1", "b2f1"),
    ]
    assert all(track.to_json().keys() == {"id", "label"} for track in tracks)


def test_scan_skips_files_over_the_size_limit(music_dir, monkeypatch):
    (music_dir / "big.mp3").write_bytes(b"x" * 32)
    monkeypatch.setenv("AUTO_EDIT_MAX_TRACK_MB", "0.000001")  # ~1 byte
    assert library.scan() == []


def test_find_matches_an_id(music_dir):
    (music_dir / "lofi.mp3").write_bytes(b"x")
    assert library.find("lofi").label == "lofi"
    assert library.find("nope") is None


def test_upload_lands_in_the_uploads_folder(music_dir):
    track = library.save_upload("My Song.mp3", b"abc")
    assert track.path.parent == music_dir / "uploads"
    assert track.path.read_bytes() == b"abc"
    assert track.id in {item.id for item in library.scan()}


def test_upload_rejects_bad_types_and_empty_files(music_dir):
    with pytest.raises(library.MusicLibraryError):
        library.save_upload("clip.mp4", b"abc")
    with pytest.raises(library.MusicLibraryError):
        library.save_upload("song.mp3", b"")
