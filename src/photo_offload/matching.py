"""Pure matching logic: no I/O, easy to test."""

from __future__ import annotations

from collections.abc import Iterable

from .models import LocalFile, MatchResult, MatchStatus, RemoteItem

# Allowed relative size difference for a filename-only match. SmugMug can rewrite
# files slightly (rotation, colour space), so exact size is too strict.
SIZE_TOLERANCE = 0.05


class Matcher:
    def __init__(self, remote: Iterable[RemoteItem], size_tolerance: float = SIZE_TOLERANCE):
        self.size_tolerance = size_tolerance
        self.by_md5: dict[str, RemoteItem] = {}
        self.by_name: dict[str, list[RemoteItem]] = {}
        for item in remote:
            if item.md5:
                self.by_md5.setdefault(item.md5.lower(), item)
            self.by_name.setdefault(item.filename.lower(), []).append(item)

    def _size_ok(self, remote_size: int | None, local_size: int) -> bool:
        if not remote_size:
            return True
        return abs(remote_size - local_size) / max(local_size, 1) <= self.size_tolerance

    def match(self, f: LocalFile) -> MatchResult:
        hit = self.by_md5.get(f.md5.lower())
        if hit:
            return MatchResult(f, MatchStatus.MD5, hit)
        for cand in self.by_name.get(f.name.lower(), []):
            if self._size_ok(cand.size, f.size):
                return MatchResult(f, MatchStatus.NAME, cand)
        return MatchResult(f, MatchStatus.MISSING)
