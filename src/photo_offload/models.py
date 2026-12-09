from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum


@dataclass(frozen=True)
class RemoteItem:
    """One image or video as stored on the remote service."""

    album: str
    filename: str
    md5: str
    size: int | None
    is_video: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> RemoteItem:
        return cls(**d)


@dataclass(frozen=True)
class LocalFile:
    path: str
    size: int
    md5: str

    @property
    def name(self) -> str:
        return self.path.replace("\\", "/").rsplit("/", 1)[-1]


class MatchStatus(StrEnum):
    MD5 = "matched_md5"  # byte-identical copy exists remotely
    NAME = "matched_name"  # same filename and similar size, content differs (rotated/edited)
    MISSING = "missing"  # no remote copy found


@dataclass(frozen=True)
class MatchResult:
    local: LocalFile
    status: MatchStatus
    remote: RemoteItem | None = None
