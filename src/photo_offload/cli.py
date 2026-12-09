from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import ConfigError, Paths, api_credentials
from .local import HashCache, scan
from .matching import Matcher
from .report import summarise, write_reports
from .smugmug import SmugMugClient, authorise, load_inventory, save_inventory


def _prompt_for_pin(url: str) -> str:
    print("\nOpen this URL, approve read-only access, then paste the code shown:\n")
    print(url, "\n")
    return input("Code: ")


def cmd_auth(paths: Paths, _args) -> None:
    key, secret = api_credentials()
    authorise(key, secret, paths.token, _prompt_for_pin)
    print(f"Token saved to {paths.token}. Keep it private.")


def cmd_inventory(paths: Paths, _args) -> None:
    key, secret = api_credentials()
    client = SmugMugClient.from_token(key, secret, paths.token)

    def progress(i, total, name, n):
        print(f"  [{i}/{total}] {name}: {n}")

    items = client.inventory(progress)
    save_inventory(items, paths.inventory)
    print(f"\n{len(items)} items saved to {paths.inventory}")


def cmd_check(paths: Paths, args) -> None:
    root = Path(args.folder)
    if not root.is_dir():
        raise ConfigError(f"Not a folder: {root}")
    matcher = Matcher(load_inventory(paths.inventory))
    cache = HashCache(paths.hash_cache)
    print(f"Hashing media under {root} (cached files are skipped)...")
    files = scan(root, cache, progress=lambda n, t: print(f"  {n}/{t}"))
    results = [matcher.match(f) for f in files]
    out = write_reports(results, paths.reports)
    print("\n" + summarise(results))
    print(f"\nReports written to {out[next(iter(out))].parent}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="photo-offload",
        description="Verify local photos are backed up to SmugMug before deleting them.",
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument(
        "--data-dir", help="Where tokens, caches and reports live (default ~/.photo-offload)"
    )
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("auth", help="Sign in to SmugMug (read-only) and save a token").set_defaults(
        func=cmd_auth
    )
    sub.add_parser("inventory", help="Download the SmugMug catalogue").set_defaults(
        func=cmd_inventory
    )
    c = sub.add_parser("check", help="Hash a local folder and compare against the catalogue")
    c.add_argument("folder")
    c.set_defaults(func=cmd_check)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.func(Paths.resolve(args.data_dir), args)
    except (ConfigError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
