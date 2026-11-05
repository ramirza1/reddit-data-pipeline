"""Combine a subreddit's raw files into one clean Parquet dataset per kind
(submissions, comments), split into one folder per year.

    python scripts/05_convert_to_parquet.py changemyview
    python scripts/05_convert_to_parquet.py changemyview --start 2019-01-01 --end 2026-11-30
    python scripts/05_convert_to_parquet.py changemyview --years 2026   # rebuild only 2026 (fast)

Which raw source is used for each month (no double counting):
  1. Arctic Shift monthly extract for that month, if present
  2. otherwise an Arctic Shift API file for that month, if present
  3. otherwise the Watchful1 full-history file

Output: <derived_root>/<subreddit>/<kind>/year=YYYY/part-NNNNN.parquet
Read it in R with arrow::open_dataset(), or in Python with polars.scan_parquet()
or pandas.read_parquet().
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from reddit_io import iter_records, load_paths, norm_sub, parse_date, to_int, utc_month

COMMON = [
    ("id", pa.string()), ("subreddit", pa.string()), ("author", pa.string()),
    ("author_fullname", pa.string()), ("author_flair_text", pa.string()),
    ("created_utc", pa.int64()), ("score", pa.int64()), ("distinguished", pa.string()),
    ("stickied", pa.bool_()), ("edited_utc", pa.int64()), ("retrieved_on", pa.int64()),
]
META = [
    ("meta_removal_type", pa.string()), ("meta_was_deleted_later", pa.bool_()),
    ("meta_was_initially_deleted", pa.bool_()), ("meta_is_edited", pa.bool_()),
    ("meta_retrieved_2nd_on", pa.int64()),
]
KIND_FIELDS = {
    "comments": [
        ("link_id", pa.string()), ("parent_id", pa.string()), ("body", pa.string()),
        ("is_submitter", pa.bool_()), ("controversiality", pa.int64()),
        ("collapsed_reason_code", pa.string()),
    ],
    "submissions": [
        ("title", pa.string()), ("selftext", pa.string()), ("num_comments", pa.int64()),
        ("upvote_ratio", pa.float64()), ("link_flair_text", pa.string()),
        ("removed_by_category", pa.string()), ("over_18", pa.bool_()), ("is_self", pa.bool_()),
        ("locked", pa.bool_()), ("url", pa.string()), ("domain", pa.string()),
        ("crosspost_parent", pa.string()),
    ],
}
TAIL = [("source", pa.string())]

INT_FIELDS = {"created_utc", "score", "retrieved_on", "num_comments", "controversiality", "meta_retrieved_2nd_on"}
BOOL_FIELDS = {"stickied", "is_submitter", "over_18", "is_self", "locked",
               "meta_was_deleted_later", "meta_was_initially_deleted", "meta_is_edited"}


def schema_for(kind: str) -> pa.Schema:
    return pa.schema(COMMON + KIND_FIELDS[kind] + META + TAIL)


def flatten(rec: dict, kind: str, source: str) -> dict:
    meta = rec.get("_meta") or {}
    edited = rec.get("edited")
    row = {
        "edited_utc": to_int(edited) if edited not in (None, False, True) else None,
        "meta_removal_type": meta.get("removal_type"),
        "meta_was_deleted_later": meta.get("was_deleted_later"),
        "meta_was_initially_deleted": meta.get("was_initially_deleted"),
        "meta_is_edited": meta.get("is_edited"),
        "meta_retrieved_2nd_on": meta.get("retrieved_2nd_on"),
        "source": source,
    }
    for name, _ in COMMON + KIND_FIELDS[kind]:
        if name in row:
            continue
        v = rec.get(name)
        if name in INT_FIELDS:
            v = to_int(v)
        elif name in BOOL_FIELDS:
            v = None if v is None else bool(v)
        elif name == "upvote_ratio":
            v = None if v is None else float(v)
        elif v is not None and not isinstance(v, str):
            v = str(v)
        row[name] = v
    for name in INT_FIELDS & set(row):
        row[name] = to_int(row[name])
    for name in BOOL_FIELDS & set(row):
        if row[name] is not None:
            row[name] = bool(row[name])
    return row


class YearWriter:
    def __init__(self, root: Path, schema: pa.Schema, batch: int = 200_000):
        self.root, self.schema, self.batch = root, schema, batch
        self.buf: dict[int, list[dict]] = defaultdict(list)
        self.parts: dict[int, int] = defaultdict(int)
        self.rows = 0

    def add(self, year: int, row: dict) -> None:
        self.buf[year].append(row)
        self.rows += 1
        if len(self.buf[year]) >= self.batch:
            self.flush(year)

    def flush(self, year: int) -> None:
        rows = self.buf.pop(year, [])
        if not rows:
            return
        d = self.root / f"year={year}"
        d.mkdir(parents=True, exist_ok=True)
        table = pa.Table.from_pylist(rows, schema=self.schema)
        pq.write_table(table, d / f"part-{self.parts[year]:05d}.parquet", compression="zstd")
        self.parts[year] += 1

    def close(self) -> None:
        for y in list(self.buf):
            self.flush(y)


def gather_sources(raw: Path, sub: str, kind: str) -> tuple[dict[str, Path], dict[str, Path], list[Path]]:
    s = norm_sub(sub)
    extracts, api = {}, {}
    for p in (raw / "arcticshift_monthly_extracts").glob(f"*/*_{kind}.zst"):
        if p.name.lower() == f"{s}_{kind}.zst":
            extracts[p.parent.name] = p
    for p in (raw / "arcticshift_api").rglob(f"*_{kind}_*.zst"):
        m = re.match(rf"{re.escape(s)}_{kind}_(\d{{4}}-\d{{2}})\.zst$", p.name.lower())
        if m:
            api[m.group(1)] = p
    full = [p for p in (raw / "watchful1_subreddits_2005-06_to_2025-12").rglob(f"*_{kind}.zst")
            if p.name.lower() == f"{s}_{kind}.zst"]
    return extracts, api, full


WATCHFUL1_LAST_YEAR = 2025  # the per-subreddit torrent ends in 2025-12


def convert(sub: str, kind: str, raw: Path, out_root: Path, lo: int | None, hi: int | None,
            years: set[int] | None = None) -> None:
    """Build the Parquet dataset. With `years`, only those year folders are rebuilt and
    sources that can't contain those years are not read at all."""
    extracts, api, full = gather_sources(raw, sub, kind)
    api = {m: p for m, p in api.items() if m not in extracts}
    covered = set(extracts) | set(api)
    if years:
        extracts = {m: p for m, p in extracts.items() if int(m[:4]) in years}
        api = {m: p for m, p in api.items() if int(m[:4]) in years}
        if min(years) > WATCHFUL1_LAST_YEAR:
            full = []
    plan = [(p, "watchful1", None) for p in full] + \
           [(p, "api", m) for m, p in sorted(api.items())] + \
           [(p, "monthly_extract", m) for m, p in sorted(extracts.items())]
    if not plan:
        print(f"  no {kind} files for {sub}" + (f" in {sorted(years)}" if years else ""))
        return

    dest = out_root / norm_sub(sub) / kind
    if years:
        for y in years:  # rebuild only these years; every other year folder is left alone
            if (dest / f"year={y}").exists():
                shutil.rmtree(dest / f"year={y}")
    elif dest.exists():
        shutil.rmtree(dest)  # full rebuild from scratch so reruns never duplicate rows
    w = YearWriter(dest, schema_for(kind))
    skipped = defaultdict(int)
    for path, source, month in plan:
        n0 = w.rows
        for rec in iter_records(path):
            ts = to_int(rec.get("created_utc"))
            if ts is None:
                skipped["no_timestamp"] += 1
                continue
            if (lo and ts < lo) or (hi and ts >= hi):
                continue
            ym = utc_month(ts)
            if years and int(ym[:4]) not in years:
                continue
            if source == "watchful1" and ym in covered:
                continue  # a newer source covers this month
            if month and ym != month:
                skipped["outside_file_month"] += 1
                continue
            w.add(int(ym[:4]), flatten(rec, kind, source))
        print(f"  {source:16} {path.name:45} {w.rows - n0:>12,} rows")
    w.close()

    info_path = dest / "_build_info.json"
    info = {}
    if years and info_path.exists():
        try:
            info = json.loads(info_path.read_text())
        except json.JSONDecodeError:
            info = {}
    runs = info.get("runs", [])
    runs.append({
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "years": sorted(years) if years else "all", "rows_written": w.rows, "skipped": skipped,
        "sources": [{"file": str(p), "source": s, "month": m} for p, s, m in plan],
    })
    info = {"subreddit": sub, "kind": kind, "runs": runs}
    info_path.write_text(json.dumps(info, indent=2))
    what = f"years {', '.join(map(str, sorted(years)))}" if years else "all years"
    print(f"  {kind}: {w.rows:,} rows written ({what}) -> {dest}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit")
    ap.add_argument("--start", help="keep rows on/after this date, YYYY-MM-DD")
    ap.add_argument("--end", help="keep rows on/before this date, YYYY-MM-DD")
    ap.add_argument("--kinds", nargs="+", default=["submissions", "comments"])
    ap.add_argument("--years", nargs="+", type=int,
                    help="only rebuild these years, e.g. --years 2026 (fast: skips the 2005-2025 torrent file)")
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    lo = parse_date(args.start) if args.start else None
    hi = parse_date(args.end) + 86400 if args.end else None
    for kind in args.kinds:
        print(f"{args.subreddit} {kind}")
        convert(args.subreddit, kind, cfg["raw_root"], cfg["derived_root"], lo, hi,
                set(args.years) if args.years else None)


if __name__ == "__main__":
    main()
