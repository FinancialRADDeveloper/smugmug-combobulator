"""Scan a local folder and hash media files, with a resumable cache."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator
from pathlib import Path

from .models import LocalFile

MEDIA_EXTENSIONS = frozenset({
    # images
    ".jpg", ".jpeg", ".png", ".gif", ".heic", ".heif", ".tif", ".tiff", ".webp",
    # raw
    ".cr2", ".cr3", ".nef", ".arw", ".dng", ".raf", ".orf", ".rw2",
    # video
    ".mp4", ".mov", ".m4v", ".avi", ".mts", ".m2ts", ".3gp", ".mpg", ".mpeg", ".wmv",
})  # fmt: skip

CHUNK = 1 << 20


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        while chunk := fh.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def iter_media(root: Path) -> Iterator[Path]:
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in MEDIA_EXTENSIONS:
            yield p


class HashCache:
    """Path -> (size, mtime, md5). Unchanged files are not re-hashed on later runs."""

    def __init__(self, path: Path):
        self.path = path
        self._data: dict[str, dict] = json.loads(path.read_text()) if path.exists() else {}

    def get(self, p: Path, size: int, mtime: float) -> str | None:
        entry = self._data.get(str(p))
        if entry and entry["size"] == size and entry["mtime"] == mtime:
            return entry["md5"]
        return None

    def put(self, p: Path, size: int, mtime: float, md5: str) -> None:
        self._data[str(p)] = {"size": size, "mtime": mtime, "md5": md5}

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data))
        tmp.replace(self.path)


def scan(
    root: Path,
    cache: HashCache,
    progress: Callable[[int, int], None] | None = None,
    save_every: int = 500,
) -> list[LocalFile]:
    files = sorted(iter_media(root))
    out: list[LocalFile] = []
    for n, p in enumerate(files, 1):
        st = p.stat()
        digest = cache.get(p, st.st_size, st.st_mtime)
        if digest is None:
            digest = md5_file(p)
            cache.put(p, st.st_size, st.st_mtime, digest)
        out.append(LocalFile(str(p), st.st_size, digest))
        if n % save_every == 0:
            cache.save()
            if progress:
                progress(n, len(files))
    cache.save()
    return out
