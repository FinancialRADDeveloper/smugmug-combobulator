"""Paths and credentials.

State (OAuth token, SmugMug inventory, local hash cache, reports) lives in a data
directory outside the repo, so secrets and personal file lists never end up in git.
Default is ~/.photo-offload; override with PHOTO_OFFLOAD_HOME or --data-dir.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Paths:
    root: Path

    @classmethod
    def resolve(cls, override: str | None = None) -> Paths:
        base = override or os.environ.get("PHOTO_OFFLOAD_HOME") or Path.home() / ".photo-offload"
        root = Path(base).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        return cls(root)

    @property
    def token(self) -> Path:
        return self.root / "smugmug_token.json"

    @property
    def inventory(self) -> Path:
        return self.root / "smugmug_inventory.json"

    @property
    def hash_cache(self) -> Path:
        return self.root / "local_hash_cache.json"

    @property
    def reports(self) -> Path:
        p = self.root / "reports"
        p.mkdir(exist_ok=True)
        return p


def api_credentials() -> tuple[str, str]:
    key = os.environ.get("SMUGMUG_API_KEY")
    secret = os.environ.get("SMUGMUG_API_SECRET")
    if not key or not secret:
        raise ConfigError("Set SMUGMUG_API_KEY and SMUGMUG_API_SECRET environment variables.")
    return key, secret
