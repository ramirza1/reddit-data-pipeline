"""Combine a subreddit's raw files into one clean Parquet dataset per kind
(submissions, comments), split into one folder per year.

    python scripts/05_convert_to_parquet.py changemyview
    python scripts/05_convert_to_parquet.py changemyview --start 2019-01-01 --end 2026-11-30
    python scripts/05_convert_to_parquet.py changemyview --years 2026   # rebuild only 2026 (fast)

Every subreddit in config/subreddits.csv, each from its own analysis_start to analysis_end:

    python scripts/05_convert_to_parquet.py --plan                  # skips ones already built
    python scripts/05_convert_to_parquet.py --plan --projects AI    # only rows tagged AI
    python scripts/05_convert_to_parquet.py --plan --years 2026     # add 2026 to every subreddit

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
import csv
import json
import re
import shutil
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from reddit_io import iter_lines, load_paths, load_subreddits, norm_sub, parse_date, to_int, utc_month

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
TS_RE = re.compile(r'"created_utc":\s*"?(\d+)')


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
        return None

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
        for line in iter_lines(path):
            if lo or hi:
                # Skip lines outside the date range without parsing the JSON (much faster for
                # long histories). Only skip if EVERY created_utc in the line is out of range:
                # crossposts carry their parent's created_utc too.
                stamps = [int(x) for x in TS_RE.findall(line)]
                if stamps and all((lo and t < lo) or (hi and t >= hi) for t in stamps):
                    continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                skipped["bad_json"] += 1
                continue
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
        label = f"{month} {path.name}" if month else path.name
        print(f"  {source:16} {label:53} {w.rows - n0:>12,} rows", flush=True)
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
    return w.rows


def run_plan(args, cfg) -> None:
    rows = load_subreddits(args.subreddit_csv)
    if args.projects:
        want = {p.lower() for p in args.projects}
        rows = [r for r in rows if want & {p.strip().lower() for p in r.get("projects", "").split(";")}]
    if args.only:
        only = {norm_sub(s) for s in args.only}
        rows = [r for r in rows if norm_sub(r["subreddit"]) in only]
    out_root = cfg["derived_root"]
    log_dir = cfg["raw_root"] / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"parquet_plan_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    years = set(args.years) if args.years else None
    print(f"{len(rows)} subreddits -> {out_root}\nLog: {log_path}\n")
    results = []
    for i, r in enumerate(rows, 1):
        sub = r["subreddit"].strip()
        dest = out_root / norm_sub(sub)
        built = all((dest / k / "_build_info.json").exists() for k in args.kinds)
        res = {"subreddit": sub, "start": "", "end": "", "status": "", "minutes": "", "rows": "", "gb_free_after": ""}
        if built and not years and not args.rebuild:
            res["status"] = "skipped (already built; --rebuild to redo)"
            print(f"[{i}/{len(rows)}] {sub}: already built, skipping")
            results.append(res)
            continue
        start = args.start or r.get("analysis_start") or None
        end = args.end or r.get("analysis_end") or None
        res.update(start=start or "", end=end or "")
        # Don't build half a subreddit: if its range starts before 2026 the torrent file must be here.
        needs_torrent = (not years or min(years) <= WATCHFUL1_LAST_YEAR) and \
            (not start or int(start[:4]) <= WATCHFUL1_LAST_YEAR)
        missing = [k for k in args.kinds if not gather_sources(cfg["raw_root"], sub, k)[2]]
        if needs_torrent and missing and not args.allow_partial:
            res["status"] = "skipped: no torrent file (" + ", ".join(missing) + ")"
            print(f"[{i}/{len(rows)}] {sub}: no per-subreddit torrent file for {', '.join(missing)}; skipping "
                  "(download it first, or --allow-partial)")
            results.append(res)
            continue
        lo = parse_date(start) if start else None
        hi = parse_date(end) + 86400 if end else None
        print(f"[{i}/{len(rows)}] {sub}  ({start or 'start'} to {end or 'end'})")
        t0 = time.time()
        try:
            n = [convert(sub, kind, cfg["raw_root"], out_root, lo, hi, years) for kind in args.kinds]
            res["status"] = "no raw files" if all(x is None for x in n) else "ok"
            res["rows"] = sum(x or 0 for x in n)
        except Exception as e:  # noqa: BLE001 - keep going with the next subreddit
            res["status"] = f"error: {type(e).__name__}: {e}"
            print(f"  ERROR: {e}")
        res["minutes"] = round((time.time() - t0) / 60, 1)
        res["gb_free_after"] = round(shutil.disk_usage(out_root).free / 1e9, 1) if out_root.exists() else ""
        results.append(res)
        with open(log_path, "w", newline="", encoding="utf-8") as fh:  # rewrite each time: safe to stop
            w = csv.DictWriter(fh, fieldnames=list(results[0]))
            w.writeheader()
            w.writerows(results)
    with open(log_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results[0]) if results else ["subreddit"])
        w.writeheader()
        w.writerows(results)
    print("\nDone:")
    for res in results:
        rows = f"{res['rows']:,}" if res["rows"] != "" else ""
        mins = f"{res['minutes']:.1f}" if res["minutes"] != "" else ""
        print(f"  {res['subreddit']:<24} {res['status']:<12} {rows:>14} {mins:>6} min")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit", nargs="?", help="one subreddit (or use --plan)")
    ap.add_argument("--plan", action="store_true", help="every subreddit in config/subreddits.csv")
    ap.add_argument("--projects", nargs="+", help="with --plan: only rows tagged with these projects, e.g. AI")
    ap.add_argument("--only", nargs="+", help="with --plan: only these subreddits")
    ap.add_argument("--rebuild", action="store_true", help="with --plan: redo subreddits already built")
    ap.add_argument("--allow-partial", action="store_true",
                    help="with --plan: build even if the 2005-2025 torrent file is missing")
    ap.add_argument("--start", help="keep rows on/after this date, YYYY-MM-DD (with --plan: overrides the CSV)")
    ap.add_argument("--end", help="keep rows on/before this date, YYYY-MM-DD (with --plan: overrides the CSV)")
    ap.add_argument("--kinds", nargs="+", default=["submissions", "comments"])
    ap.add_argument("--years", nargs="+", type=int,
                    help="only rebuild these years, e.g. --years 2026 (fast: skips the 2005-2025 torrent file)")
    ap.add_argument("--subreddit-csv", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    if args.plan:
        run_plan(args, cfg)
        return
    if not args.subreddit:
        ap.error("give a subreddit, or --plan")
    lo = parse_date(args.start) if args.start else None
    hi = parse_date(args.end) + 86400 if args.end else None
    for kind in args.kinds:
        print(f"{args.subreddit} {kind}")
        convert(args.subreddit, kind, cfg["raw_root"], cfg["derived_root"], lo, hi,
                set(args.years) if args.years else None)


if __name__ == "__main__":
    main()
