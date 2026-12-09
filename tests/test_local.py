import hashlib

from photo_offload.local import HashCache, scan


def test_scan_hashes_media_only_and_uses_cache(tmp_path, monkeypatch):
    root = tmp_path / "photos"
    (root / "2019").mkdir(parents=True)
    (root / "2019" / "a.JPG").write_bytes(b"hello")
    (root / "b.mp4").write_bytes(b"world")
    (root / "notes.txt").write_text("ignore me")

    cache = HashCache(tmp_path / "cache.json")
    files = scan(root, cache)
    assert {f.name for f in files} == {"a.JPG", "b.mp4"}
    assert next(f for f in files if f.name == "a.JPG").md5 == hashlib.md5(b"hello").hexdigest()
    assert (tmp_path / "cache.json").exists()

    # Second run must not re-hash unchanged files.
    calls = []
    monkeypatch.setattr("photo_offload.local.md5_file", lambda p: calls.append(p) or "x")
    scan(root, HashCache(tmp_path / "cache.json"))
    assert calls == []


def test_cache_invalidated_when_file_changes(tmp_path):
    root = tmp_path / "photos"
    root.mkdir()
    f = root / "a.jpg"
    f.write_bytes(b"one")
    cache_path = tmp_path / "cache.json"
    scan(root, HashCache(cache_path))
    f.write_bytes(b"two-longer")
    files = scan(root, HashCache(cache_path))
    assert files[0].md5 == hashlib.md5(b"two-longer").hexdigest()
