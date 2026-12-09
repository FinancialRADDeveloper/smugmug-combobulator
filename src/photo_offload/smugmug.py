"""SmugMug API v2 client: OAuth 1.0a sign-in (PIN flow) and read-only inventory."""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
from pathlib import Path

from requests_oauthlib import OAuth1Session

from .models import RemoteItem

API = "https://api.smugmug.com"
OAUTH = f"{API}/services/oauth/1.0a"
PAGE_SIZE = 100


def authorise(key: str, secret: str, token_path: Path, prompt: Callable[[str], str]) -> None:
    """Interactive PIN-based sign-in. Requests read-only access and saves the token."""
    s = OAuth1Session(key, client_secret=secret, callback_uri="oob")
    req = s.fetch_request_token(f"{OAUTH}/getRequestToken")
    url = s.authorization_url(f"{OAUTH}/authorize", Access="Full", Permissions="Read")
    verifier = prompt(url).strip()
    s = OAuth1Session(
        key,
        client_secret=secret,
        resource_owner_key=req["oauth_token"],
        resource_owner_secret=req["oauth_token_secret"],
        verifier=verifier,
    )
    acc = s.fetch_access_token(f"{OAUTH}/getAccessToken")
    token_path.write_text(json.dumps({k: acc[k] for k in ("oauth_token", "oauth_token_secret")}))


class SmugMugClient:
    def __init__(self, session, sleep: Callable[[float], None] = time.sleep, retries: int = 5):
        self.s = session
        self.sleep = sleep
        self.retries = retries

    @classmethod
    def from_token(cls, key: str, secret: str, token_path: Path) -> SmugMugClient:
        if not token_path.exists():
            raise FileNotFoundError("No saved SmugMug token. Run: photo-offload auth")
        tok = json.loads(token_path.read_text())
        s = OAuth1Session(
            key,
            client_secret=secret,
            resource_owner_key=tok["oauth_token"],
            resource_owner_secret=tok["oauth_token_secret"],
        )
        s.headers["Accept"] = "application/json"
        return cls(s)

    def get(self, path: str, params: dict | None = None) -> dict:
        url = path if path.startswith("http") else f"{API}{path}"
        r = None
        for attempt in range(self.retries):
            r = self.s.get(url, params=params, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                self.sleep(2**attempt)
                continue
            r.raise_for_status()
            return r.json()["Response"]
        r.raise_for_status()
        raise RuntimeError(f"Gave up on {url}")

    def paged(self, path: str, key: str) -> Iterator[dict]:
        params: dict | None = {"count": PAGE_SIZE, "start": 1}
        while True:
            resp = self.get(path, params)
            yield from resp.get(key) or []
            nxt = (resp.get("Pages") or {}).get("NextPage")
            if not nxt:
                return
            path, params = nxt, None

    def nickname(self) -> str:
        return self.get("/api/v2!authuser")["User"]["NickName"]

    def inventory(
        self, progress: Callable[[int, int, str, int], None] | None = None
    ) -> list[RemoteItem]:
        nick = self.nickname()
        albums = list(self.paged(f"/api/v2/user/{nick}!albums", "Album"))
        items: list[RemoteItem] = []
        for i, album in enumerate(albums, 1):
            label = album.get("UrlPath") or album.get("Name", "")
            n = 0
            for img in self.paged(album["Uris"]["AlbumImages"]["Uri"], "AlbumImage"):
                items.append(
                    RemoteItem(
                        album=label,
                        filename=img.get("FileName", ""),
                        md5=(img.get("ArchivedMD5") or "").lower(),
                        size=img.get("ArchivedSize"),
                        is_video=bool(img.get("IsVideo")),
                    )
                )
                n += 1
            if progress:
                progress(i, len(albums), album.get("Name", ""), n)
        return items


def save_inventory(items: list[RemoteItem], path: Path) -> None:
    path.write_text(json.dumps([i.to_dict() for i in items]))


def load_inventory(path: Path) -> list[RemoteItem]:
    if not path.exists():
        raise FileNotFoundError("No SmugMug inventory yet. Run: photo-offload inventory")
    return [RemoteItem.from_dict(d) for d in json.loads(path.read_text())]
