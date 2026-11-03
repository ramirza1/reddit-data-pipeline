"""Shared helpers for reading/writing Reddit dump files and loading config.

Every dump file used in this pipeline (Watchful1 per-subreddit files, Arctic Shift
monthly dumps, and files written by our own scripts) has the same format:
newline-delimited JSON (one post or comment per line), compressed with zstandard.
"""
from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import zstandard

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"

# The dumps are compressed with a long window; the decompressor must allow it.
MAX_WINDOW = 2**31
READ_CHUNK = 2**24


# --------------------------------------------------------------------------- config

def load_paths(config_path: str | os.PathLike | None = None) -> dict:
    """Load config/paths.yaml (machine-specific, not in git)."""
    import yaml

    path = Path(config_path) if config_path else CONFIG_DIR / "paths.yaml"
    if not path.exists():
        raise SystemExit(
            f"Missing {path}. Copy config/paths.example.yaml to config/paths.yaml "
            "and set the drive letters / folders for this computer."
        )
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}
    return {k: Path(v) if isinstance(v, str) and k.endswith(("_root", "_dir")) else v
            for k, v in cfg.items()}


def load_subreddits(csv_path: str | os.PathLike | None = None,
                    max_priority: int | None = None,
                    only: list[str] | None = None) -> list[dict]:
    """Read config/subreddits.csv. Filter by priority (1 = highest) or explicit names."""
    path = Path(csv_path) if csv_path else CONFIG_DIR / "subreddits.csv"
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if only:
        wanted = {norm_sub(s) for s in only}
        rows = [r for r in rows if norm_sub(r["subreddit"]) in wanted]
    if max_priority is not None:
        rows = [r for r in rows if int(r["priority"]) <= max_priority]
    return rows


def norm_sub(name: str) -> str:
    """Subreddit names are case-insensitive on Reddit; compare in lower case."""
    name = name.strip()
    for prefix in ("/r/", "r/"):
        if name.lower().startswith(prefix):
            name = name[len(prefix):]
    return name.lower()


# --------------------------------------------------------------------------- reading

def iter_lines(path: str | os.PathLike) -> Iterator[str]:
    """Yield decoded lines from a .zst ndjson file (or a plain .ndjson/.jsonl file)."""
    path = Path(path)
    if path.suffix in (".ndjson", ".jsonl", ".json"):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.rstrip("\n")
                if line:
                    yield line
        return
    with open(path, "rb") as fh:
        dctx = zstandard.ZstdDecompressor(max_window_size=MAX_WINDOW)
        with dctx.stream_reader(fh) as reader:
            text = io.TextIOWrapper(reader, encoding="utf-8", errors="replace", newline="\n")
            for line in text:
                line = line.rstrip("\n")
                if line:
                    yield line


def iter_records(path: str | os.PathLike, on_error: str = "skip") -> Iterator[dict]:
    """Yield parsed JSON objects. Bad lines are skipped (counted by callers if needed)."""
    for line in iter_lines(path):
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            if on_error == "raise":
                raise


# --------------------------------------------------------------------------- writing

class ZstLineWriter:
    """Append ndjson lines to a .zst file. Writes to <name>.partial, renames on close,
    so a crashed run never leaves a file that looks complete."""

    def __init__(self, path: str | os.PathLike, level: int = 10):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.tmp = self.path.with_name(self.path.name + ".partial")
        self._fh = open(self.tmp, "wb")
        cctx = zstandard.ZstdCompressor(level=level, threads=-1)
        self._w = cctx.stream_writer(self._fh)
        self.count = 0

    def write_line(self, line: str) -> None:
        self._w.write(line.encode("utf-8"))
        self._w.write(b"\n")
        self.count += 1

    def write_record(self, rec: dict) -> None:
        self.write_line(json.dumps(rec, ensure_ascii=False, sort_keys=True))

    def close(self, keep: bool = True) -> None:
        self._w.close()  # also closes underlying file handle
        if keep:
            os.replace(self.tmp, self.path)
        else:
            self.tmp.unlink(missing_ok=True)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_):
        self.close(keep=exc_type is None)


# --------------------------------------------------------------------------- misc

def to_int(x) -> int | None:
    """created_utc etc. are ints in recent dumps but strings/floats in some old ones."""
    if x is None or x is False:
        return None
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def utc_month(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m")


def parse_date(s: str) -> int:
    """'2019-01-01' -> epoch seconds (UTC)."""
    return int(datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def kind_from_name(path: str | os.PathLike) -> str:
    """Infer 'comments' or 'submissions' from a dump file name."""
    name = Path(path).name.lower()
    if name.startswith("rc_") or "_comments" in name:
        return "comments"
    if name.startswith("rs_") or "_submissions" in name or "_posts" in name:
        return "submissions"
    raise ValueError(f"Can't tell if {name} holds comments or submissions")
