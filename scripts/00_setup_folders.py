"""Create the standard folder layout on the external drive, and (optionally) a
project folder skeleton in OneDrive.

    python scripts/00_setup_folders.py
    python scripts/00_setup_folders.py --project "CMV Persuasion"

Safe to re-run: it only creates folders and files that don't exist yet.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from reddit_io import load_paths

RAW_LAYOUT = {
    "torrents": ".torrent files you downloaded, kept as a record of exactly what was fetched",
    "watchful1_subreddits_2005-06_to_2025-12": "Per-subreddit full-history files from the Watchful1 torrent (as downloaded, never edited)",
    "arcticshift_monthly_extracts": "Per-subreddit files cut from Arctic Shift monthly dumps, one folder per month (2026-01 onward)",
    "arcticshift_api": "Per-subreddit files pulled through the Arctic Shift API (pilot / fallback)",
    "staging_monthly_dumps": "Whole-Reddit monthly dumps (RC_/RS_YYYY-MM.zst), saved here by the torrent client (subfolders are fine). Kept: needed for user histories",
    "subreddit_metadata": "Subreddit rules, wikis and descriptions",
    "derived": "Large files made from raw data (Parquet). Can always be rebuilt from raw",
    "logs": "Download and extraction logs",
}

PROJECT_LAYOUT = {
    "code": "Analysis scripts (numbered in run order)",
    "data/processed": "Analysis-ready samples (small Parquet/CSV). Not in Git",
    "data/hand_coded": "Human coding files. Back these up: they can't be rebuilt",
    "docs": "Codebooks, data dictionary, decisions log",
    "output/figures": "Figures",
    "output/tables": "Tables",
    "paper": "Writing",
}

PROJECT_GITIGNORE = """# Data never goes to GitHub
data/processed/
*.zst
*.parquet
*.feather
*.torrent
# Keep hand-coded files out of Git too if they contain Reddit text; they are on OneDrive
data/hand_coded/*.csv
data/hand_coded/*.xlsx
# OS / editor
.DS_Store
Thumbs.db
desktop.ini
~$*
.Rhistory
.RData
.RDataTmp*
.ipynb_checkpoints/
__pycache__/
"""


def write_if_missing(path: Path, text: str) -> None:
    if not path.exists():
        path.write_text(text, encoding="utf-8")
        print(f"  wrote {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="Also create a OneDrive project folder with this name")
    ap.add_argument("--config", help="Path to paths.yaml (default: config/paths.yaml)")
    args = ap.parse_args()
    cfg = load_paths(args.config)

    raw = cfg["raw_root"]
    print(f"External drive layout under {raw}")
    for sub, purpose in RAW_LAYOUT.items():
        (raw / sub).mkdir(parents=True, exist_ok=True)
    readme = "Reddit raw data archive\n=======================\n\n" + "\n".join(
        f"{k}/\n    {v}\n" for k, v in RAW_LAYOUT.items()
    ) + (
        "\nRules\n-----\n"
        "* Files under the source folders are never edited or renamed.\n"
        "* MANIFEST.csv lists every file with its size, source and SHA-256\n"
        "  (rebuild it with scripts/06_build_manifest.py).\n"
        "* Code that reads these files lives in the reddit-data-pipeline GitHub repo.\n"
    )
    write_if_missing(raw / "README.txt", readme)

    if args.project:
        proj = cfg["projects_root"] / args.project
        print(f"Project skeleton under {proj}")
        for sub in PROJECT_LAYOUT:
            (proj / sub).mkdir(parents=True, exist_ok=True)
        write_if_missing(proj / ".gitignore", PROJECT_GITIGNORE)
        write_if_missing(
            proj / "README.md",
            f"# {args.project}\n\n"
            "Raw Reddit data is on the external drive (see reddit-data-pipeline). "
            "This folder holds code, docs, outputs and small processed samples.\n\n"
            "## Layout\n\n" + "\n".join(f"- `{k}/`: {v}" for k, v in PROJECT_LAYOUT.items()) + "\n",
        )
    print("Done.")


if __name__ == "__main__":
    main()
