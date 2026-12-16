"""
Step 1 of the pipeline: download the HowTheyVote data.

What it does:
    1. Ask GitHub which files the latest HowTheyVote release contains.
    2. Download every table (.csv.gz) into data/raw/. Files are kept compressed:
       pandas reads .csv.gz directly.
    3. Print the number of rows of each table.
    4. Write the release name and download date to data/raw/DOWNLOADED.txt.
    5. Download the country shapes used by the maps (Natural Earth, ~0.8 MB).

Run from the repo root:
    python -m src.download
"""

import json
import urllib.request
from datetime import date

import pandas as pd

from src.config import RAW_DIR, RELEASE_API, SHAPES_FILE, SHAPES_URL

# GitHub refuses requests without a User-Agent header.
HEADERS = {"User-Agent": "TermProject2026-download-script"}


def get_release() -> dict:
    """Return the description of the latest release (name + list of files)."""
    request = urllib.request.Request(RELEASE_API, headers=HEADERS)
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def download_file(url: str, target, expected_size: int) -> None:
    """Download one file, unless an identical copy (same size) is already there."""
    if target.exists() and target.stat().st_size == expected_size:
        print(f"  already here   {target.name}")
        return
    print(f"  downloading    {target.name} ({expected_size / 1e6:.1f} MB)")
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request) as response, open(target, "wb") as out:
        # Copy in 1 MB pieces so big files never sit fully in memory.
        while chunk := response.read(1_000_000):
            out.write(chunk)


def count_rows(path) -> int:
    """Count data rows (header excluded). A real CSV parser is used because some
    text fields contain line breaks, so counting lines would be wrong.
    The file is read in chunks of one column to keep memory low."""
    total = 0
    for chunk in pd.read_csv(path, usecols=[0], chunksize=2_000_000):
        total += len(chunk)
    return total


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    release = get_release()
    tables = [a for a in release["assets"] if a["name"].endswith(".csv.gz")]
    print(f"Release {release['tag_name']}: {len(tables)} tables")

    for asset in tables:
        download_file(asset["browser_download_url"], RAW_DIR / asset["name"], asset["size"])

    print("\nRows per table:")
    for asset in sorted(tables, key=lambda a: a["name"]):
        name = asset["name"].removesuffix(".csv.gz")
        print(f"  {name:<30} {count_rows(RAW_DIR / asset['name']):>12,}")

    (RAW_DIR / "DOWNLOADED.txt").write_text(
        f"release: {release['tag_name']}\ndownloaded: {date.today().isoformat()}\n"
    )
    print(f"\nWrote {RAW_DIR / 'DOWNLOADED.txt'}")

    # Country shapes for the maps (downloaded once)
    if SHAPES_FILE.exists():
        print(f"  already here   {SHAPES_FILE.name}")
    else:
        print(f"  downloading    {SHAPES_FILE.name}")
        urllib.request.urlretrieve(SHAPES_URL, SHAPES_FILE)


if __name__ == "__main__":
    main()
