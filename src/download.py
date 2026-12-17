"""
Step 1 of the pipeline: download the HowTheyVote data.

What it does:
    1. Ask GitHub which files the release named in src/config.py contains.
    2. Download every table (.csv.gz) into data/raw/ and check its fingerprint (SHA-256),
       so a broken or different file is never used. Files stay compressed: pandas reads them directly.
    3. Print the number of rows of each table.
    4. Download the country shapes used by the maps (Natural Earth, ~0.8 MB).
    5. Write the release name and the download date to data/raw/DOWNLOADED.txt.

Files already there with the right fingerprint are not downloaded again.

Run from the repo root:
    python -m src.download
"""

import hashlib
import json
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

from src.config import RAW_DIR, RELEASE, RELEASE_API, SHAPES_FILE, SHAPES_URL

# GitHub refuses requests without a User-Agent header.
HEADERS = {"User-Agent": "TermProject2026-download-script"}
TIMEOUT = 60   # seconds without any answer before we give up


def open_url(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=TIMEOUT)


def fingerprint(path: Path) -> str:
    """SHA-256 of a file, written like GitHub does: "sha256:..."."""
    with open(path, "rb") as file:
        return "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()


def download_file(url: str, target: Path, expected: str | None = None) -> None:
    """Download one file, unless the right one is already there.
    `expected` is its fingerprint (None when the source does not give one)."""
    if target.exists() and (expected is None or fingerprint(target) == expected):
        print(f"  already here   {target.name}")
        return
    print(f"  downloading    {target.name}")
    # Write to a temporary name first: an interrupted download never looks like a complete file.
    partial = target.with_name(target.name + ".part")
    with open_url(url) as response, open(partial, "wb") as out:
        while chunk := response.read(1_000_000):      # 1 MB at a time, to keep memory low
            out.write(chunk)
    if expected is not None and fingerprint(partial) != expected:
        partial.unlink()
        raise RuntimeError(f"{target.name} arrived damaged. Run the command again.")
    partial.replace(target)


def count_rows(path: Path) -> int:
    """Count data rows (header excluded). A real CSV parser is used because some
    text fields contain line breaks, so counting lines would be wrong.
    The file is read in chunks of one column to keep memory low."""
    return sum(len(chunk) for chunk in pd.read_csv(path, usecols=[0], chunksize=2_000_000))


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    with open_url(RELEASE_API) as response:
        release = json.load(response)
    tables = sorted((a for a in release["assets"] if a["name"].endswith(".csv.gz")), key=lambda a: a["name"])
    print(f"HowTheyVote release {RELEASE}: {len(tables)} tables")
    for asset in tables:
        download_file(asset["browser_download_url"], RAW_DIR / asset["name"], asset.get("digest"))
    download_file(SHAPES_URL, SHAPES_FILE)

    print("\nRows per table:")
    for asset in tables:
        print(f"  {asset['name'].removesuffix('.csv.gz'):<30} {count_rows(RAW_DIR / asset['name']):>12,}")

    (RAW_DIR / "DOWNLOADED.txt").write_text(f"release: {RELEASE}\ndownloaded: {date.today().isoformat()}\n")


if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, TimeoutError, RuntimeError) as problem:
        sys.exit(f"\nDownload failed: {problem}\nCheck the internet connection and run the command again. "
                 "(GitHub also refuses more than 60 requests per hour from one address.)")
