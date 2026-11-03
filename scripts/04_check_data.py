"""Check a subreddit's files before using them: rows per month, gaps, deleted and
removed shares, and (for comments) how many threads have their submission.

    python scripts/04_check_data.py changemyview
    python scripts/04_check_data.py changemyview --start 2019-01-01

Looks in all three raw sources on the drive (Watchful1 full history, monthly
extracts, API downloads) and reports each source separately, so you can see
where one ends and the next begins and whether they agree where they overlap.

Writes <raw_root>/logs/checks/<subreddit>_monthly.csv and prints a short report.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from reddit_io import iter_records, load_paths, norm_sub, parse_date, to_int, utc_month

DELETED = {"[deleted]", "[removed]"}


def find_files(raw: Path, sub: str) -> dict[str, list[Path]]:
    """Return {source: [files]} for one subreddit across the three raw folders."""
    s = norm_sub(sub)
    out: dict[str, list[Path]] = defaultdict(list)
    for p in (raw / "watchful1_subreddits_2005-06_to_2025-12").rglob("*.zst"):
        if p.name.lower() in (f"{s}_comments.zst", f"{s}_submissions.zst"):
            out["watchful1"].append(p)
    for p in (raw / "arcticshift_monthly_extracts").glob("*/*.zst"):
        if p.name.lower() in (f"{s}_comments.zst", f"{s}_submissions.zst"):
            out["monthly_extract"].append(p)
    api_dir = raw / "arcticshift_api"
    if api_dir.exists():
        for p in api_dir.rglob("*.zst"):
            if p.name.lower().startswith(f"{s}_"):
                out["api"].append(p)
    return out


def kind_of(p: Path) -> str:
    return "comments" if "_comments" in p.name.lower() else "submissions"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit")
    ap.add_argument("--start", help="ignore rows before this date (YYYY-MM-DD)")
    ap.add_argument("--files", nargs="+", type=Path, help="check these files instead of searching the drive")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--config")
    args = ap.parse_args()
    start_ts = parse_date(args.start) if args.start else None

    cfg = load_paths(args.config) if not (args.files and args.out) else {}
    sources = {"given": args.files} if args.files else find_files(cfg["raw_root"], args.subreddit)
    if not any(sources.values()):
        raise SystemExit(f"No files found for {args.subreddit}")

    # stats[(source, kind, month)] -> counters
    stats: dict[tuple, dict] = defaultdict(lambda: defaultdict(int))
    sub_ids: dict[str, set] = defaultdict(set)
    link_ids: dict[str, set] = defaultdict(set)
    fields_seen: dict[str, set] = defaultdict(set)

    for source, files in sources.items():
        for f in sorted(files):
            kind = kind_of(f)
            print(f"Reading {source}: {f.name}")
            for rec in iter_records(f):
                ts = to_int(rec.get("created_utc"))
                if ts is None:
                    stats[(source, kind, "unknown")]["rows"] += 1
                    continue
                if start_ts and ts < start_ts:
                    continue
                st = stats[(source, kind, utc_month(ts))]
                st["rows"] += 1
                if rec.get("author") in DELETED:
                    st["author_deleted"] += 1
                text = rec.get("body") if kind == "comments" else rec.get("selftext")
                if text == "[deleted]":
                    st["text_deleted"] += 1
                elif text == "[removed]":
                    st["text_removed"] += 1
                meta = rec.get("_meta") or {}
                if meta.get("was_deleted_later"):
                    st["meta_deleted_later"] += 1
                if meta.get("removal_type"):
                    st["meta_has_removal_type"] += 1
                if rec.get("author") in ("DeltaBot", "AutoModerator"):
                    st["bot_" + rec["author"]] += 1
                if kind == "submissions":
                    sub_ids[source].add(rec.get("id"))
                else:
                    lid = rec.get("link_id") or ""
                    link_ids[source].add(lid[3:] if lid.startswith("t3_") else lid)
                if len(fields_seen[kind]) < 400:
                    fields_seen[kind].update(rec.keys())

    cols = ["source", "kind", "month", "rows", "author_deleted", "text_deleted", "text_removed",
            "meta_deleted_later", "meta_has_removal_type", "bot_DeltaBot", "bot_AutoModerator"]
    out = args.out or cfg["raw_root"] / "logs" / "checks" / f"{args.subreddit}_monthly.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for (source, kind, month), st in sorted(stats.items()):
            w.writerow([source, kind, month] + [st.get(c, 0) for c in cols[3:]])

    print("\n=== Summary ===")
    for source in sources:
        for kind in ("submissions", "comments"):
            months = sorted(m for (s, k, m) in stats if s == source and k == kind and m != "unknown")
            if not months:
                continue
            total = sum(stats[(source, kind, m)]["rows"] for m in months)
            gaps = missing_months(months)
            removed = sum(stats[(source, kind, m)]["text_removed"] for m in months)
            print(f"{source:16} {kind:12} {months[0]} to {months[-1]}  {total:>12,} rows  "
                  f"removed text {removed/total:6.1%}  "
                  f"{'gaps: ' + ', '.join(gaps) if gaps else 'no empty months'}")
        if link_ids[source] and sub_ids[source]:
            covered = len(link_ids[source] & sub_ids[source]) / len(link_ids[source])
            print(f"{source:16} threads with comments whose submission is present: {covered:.1%}")
    print(f"\nMonthly table: {out}")


def missing_months(months: list[str]) -> list[str]:
    y, m = map(int, months[0].split("-"))
    have, gaps = set(months), []
    while f"{y:04d}-{m:02d}" <= months[-1]:
        if f"{y:04d}-{m:02d}" not in have:
            gaps.append(f"{y:04d}-{m:02d}")
        y, m = y + (m == 12), m % 12 + 1
    return gaps


if __name__ == "__main__":
    main()
