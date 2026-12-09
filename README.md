# photo-offload

Prove your local photo library is safely on SmugMug before you delete it from your laptop.

Cloud photo services make it easy to upload and hard to *verify*. This tool hashes every
photo and video in a local folder, pulls your full SmugMug catalogue through the API, and
tells you exactly which files have a byte-identical copy online, which probably do, and which
are missing.

It never deletes anything, locally or remotely. SmugMug access is read-only.

## How it matches

| Result         | Meaning                                                                 | Action                  |
|----------------|-------------------------------------------------------------------------|-------------------------|
| `matched_md5`  | Local MD5 equals SmugMug's `ArchivedMD5` for the original upload        | Safe to delete locally  |
| `matched_name` | Same filename, size within 5%, content differs (rotated, recompressed)  | Spot-check a sample     |
| `missing`      | No copy found                                                           | Upload first            |

SmugMug stores the MD5 of the file as originally uploaded, so matching works without
downloading anything. Files SmugMug has rewritten (rotation, colour-space conversion) fall
back to filename and size.

## Install

```bash
uv tool install git+https://github.com/FinancialRADDeveloper/smugmug-combobulator
# or, from a clone
uv sync && uv run photo-offload --help
```

## Setup

1. Get an API key and secret from SmugMug: Account Settings > Me > API Keys.
2. Export them (PowerShell shown):

   ```powershell
   $env:SMUGMUG_API_KEY = "..."
   $env:SMUGMUG_API_SECRET = "..."
   ```

## Usage

```bash
photo-offload auth                     # one-off PIN sign-in, read-only
photo-offload inventory                # download the SmugMug catalogue
photo-offload check "D:\Pictures"      # hash locally, compare, write reports
```

Tokens, the catalogue, the hash cache and the CSV reports live in `~/.photo-offload`
(override with `--data-dir` or `PHOTO_OFFLOAD_HOME`), outside the repo, so credentials
and personal file lists never end up in git.

Hashing is cached by path, size and modification time, so re-runs after uploading the
missing files only touch what changed.

## Development

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format .
```

## Roadmap

- Google Drive as a second verified target (Drive API exposes `md5Checksum`)
- Optional upload of `missing` files to a chosen SmugMug album
- A guarded `prune` command that only removes `matched_md5` files, moving them to a
  quarantine folder first
- EXIF date as an extra tie-breaker for `matched_name`

Google Photos is deliberately not supported: since March 2025 its API can only read content
the calling app uploaded, so it cannot be used to verify an existing library.

## Licence

MIT
