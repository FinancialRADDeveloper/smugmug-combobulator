from __future__ import annotations

import csv
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from .models import MatchResult, MatchStatus

ADVICE = {
    MatchStatus.MD5: "identical copy on SmugMug, safe to delete locally",
    MatchStatus.NAME: "same name, content differs; spot-check a sample",
    MatchStatus.MISSING: "not on SmugMug; upload before deleting",
}


def write_reports(results: Iterable[MatchResult], out_dir: Path) -> dict[MatchStatus, Path]:
    by_status: dict[MatchStatus, list[MatchResult]] = {s: [] for s in MatchStatus}
    for r in results:
        by_status[r.status].append(r)
    paths = {}
    for status, rows in by_status.items():
        path = out_dir / f"report_{status.value}.csv"
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["path", "size_mb", "smugmug_album", "smugmug_filename"])
            for r in rows:
                w.writerow(
                    [
                        r.local.path,
                        round(r.local.size / 1e6, 2),
                        r.remote.album if r.remote else "",
                        r.remote.filename if r.remote else "",
                    ]
                )
        paths[status] = path
    return paths


def summarise(results: list[MatchResult]) -> str:
    counts = Counter(r.status for r in results)
    sizes = Counter()
    for r in results:
        sizes[r.status] += r.local.size
    lines = []
    for s in MatchStatus:
        lines.append(f"{s.value:<14}{counts[s]:>8} files {sizes[s] / 1e9:>8.1f} GB   {ADVICE[s]}")
    return "\n".join(lines)
