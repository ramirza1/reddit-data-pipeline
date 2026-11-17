"""Cut the subreddits you want out of whole-Reddit monthly dumps (RC_/RS_YYYY-MM.zst
from Arctic Shift on Academic Torrents).

Typical use (each 2026 month is ~70-80 GB):
  1. Download RC_2026-01.zst and RS_2026-01.zst into <raw_root>/staging_monthly_dumps/
     (subfolders made by the torrent client are fine)
  2. python scripts/03_extract_monthly_dumps.py --month 2026-01
     python scripts/03_extract_monthly_dumps.py --months 2026-01 2026-02 2026-03
     python scripts/03_extract_monthly_dumps.py --all-months     # every month after 2025-12 found in staging
     (2005-2025 months are skipped by --all-months: the per-subreddit torrent already covers
     them. Their whole-Reddit dumps are kept for user histories. Use --months to force one.)
     Months already extracted (they have a _summary.csv) are skipped unless --redo,
     so a stopped run can simply be started again.
  3. Check the summary. Keep the dumps (they are needed for user histories).

Every subreddit in config/subreddits.csv is extracted unless you pass --subreddits
or --max-priority. One pass over each file serves all subreddits at once.

Output: <raw_root>/arcticshift_monthly_extracts/<YYYY-MM>/<subreddit>_<kind>.zst
plus _summary.csv with row counts per subreddit.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
from pathlib import Path

from reddit_io import ZstLineWriter, iter_raw_lines, kind_from_name, load_paths, load_subreddits, norm_sub

# Finds every "subreddit":"name" in a raw line. Submissions can contain crossposted
# parents (with their own "subreddit" key), so a regex hit is confirmed with json.
COVERED_UNTIL = "2025-12"  # the per-subreddit torrent ends here

SUB_RE = re.compile(rb'"subreddit"\s*:\s*"([^"]+)"')


def extract_file(path: Path, targets: dict[str, str], out_dir: Path) -> dict[str, int]:
    kind = kind_from_name(path)
    writers: dict[str, ZstLineWriter] = {}
    counts = {t: 0 for t in targets}
    want = {t.encode() for t in targets}
    t0, n_lines, bad = time.time(), 0, 0
    try:
        for line in iter_raw_lines(path):
            n_lines += 1
            if not any(m.lower() in want for m in SUB_RE.findall(line)):
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            sub = norm_sub(rec.get("subreddit") or "")
            if sub not in targets:
                continue
            if sub not in writers:
                writers[sub] = ZstLineWriter(out_dir / f"{targets[sub]}_{kind}.zst")
            writers[sub].write_raw(line)  # keep the original line exactly
            counts[sub] += 1
    except BaseException:
        for w in writers.values():
            w.close(keep=False)
        raise
    for w in writers.values():
        w.close()
    print(f"  {path.name}: {n_lines:,} lines read, {sum(counts.values()):,} kept, "
          f"{bad} unreadable, {time.time()-t0:,.0f}s")
    return counts


def find_month_files(stage: Path, month: str) -> list[Path]:
    """RS_ and RC_<month>.zst anywhere under stage (torrents save into their own subfolders)."""
    files = []
    for name in (f"RS_{month}.zst", f"RC_{month}.zst"):
        found = sorted(stage.rglob(name))
        if len(found) > 1:
            raise SystemExit(f"{name} found more than once; keep one copy:\n  " + "\n  ".join(map(str, found)))
        files += found
    return files


def read_summary(out_dir: Path) -> dict[str, dict]:
    """Rows of an existing _summary.csv, keyed by lower-case subreddit."""
    path = out_dir / "_summary.csv"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8", newline="") as fh:
        return {norm_sub(r["subreddit"]): r for r in csv.DictReader(fh)}


def extract_month(files: list[Path], month: str, targets: dict[str, str], out_dir: Path,
                  keep_rows: dict[str, dict] | None = None) -> None:
    """keep_rows: summary rows from an earlier run to carry over (used by --add-new)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {len(targets)} subreddits from {len(files)} file(s) -> {out_dir}")
    summary = dict(keep_rows or {})
    summary.update({t: {"subreddit": name} for t, name in targets.items()})
    for f in files:
        kind = kind_from_name(f)
        counts = extract_file(f, targets, out_dir)
        for t, n in counts.items():
            summary[t][kind] = n
    # _summary.csv is written last: its presence marks the month as done
    with open(out_dir / "_summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["subreddit", "submissions", "comments"])
        w.writeheader()
        for row in sorted(summary.values(), key=lambda r: r["subreddit"].lower()):
            w.writerow({k: row.get(k, "") for k in ("subreddit", "submissions", "comments")})
    empty = [summary[t]["subreddit"] for t in targets
             if not any(summary[t].get(k) for k in ("submissions", "comments"))]
    if empty:
        print("No rows found for (check spelling / subreddit went private):", ", ".join(empty))
    print(f"Summary written to {out_dir / '_summary.csv'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--month", help="YYYY-MM; looks for RC_/RS_<month>.zst anywhere under staging_monthly_dumps")
    ap.add_argument("--months", nargs="+", help="several months, done one after another")
    ap.add_argument("--all-months", action="store_true",
                    help=f"every month after {COVERED_UNTIL} found in staging_monthly_dumps")
    ap.add_argument("--redo", action="store_true", help="extract again even if the month has a _summary.csv")
    ap.add_argument("--add-new", action="store_true",
                    help="for months already extracted, extract only the subreddits missing from their "
                         "_summary.csv (e.g. after adding subreddits to the CSV); existing files are untouched")
    ap.add_argument("--files", nargs="+", type=Path, help="explicit dump files instead of --month")
    ap.add_argument("--subreddits", nargs="+", help="only these (default: all in subreddits.csv)")
    ap.add_argument("--max-priority", type=int, help="only subreddits with priority <= this")
    ap.add_argument("--out-root", type=Path, help="default: <raw_root>/arcticshift_monthly_extracts")
    ap.add_argument("--subreddit-csv", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--config")
    args = ap.parse_args()

    cfg = load_paths(args.config) if (args.out_root is None or args.files is None) else {}
    if args.subreddits:
        targets = {norm_sub(s): s.strip() for s in args.subreddits}
    else:
        rows = load_subreddits(args.subreddit_csv, max_priority=args.max_priority)
        targets = {norm_sub(r["subreddit"]): r["subreddit"].strip() for r in rows}
    out_root = args.out_root or cfg["raw_root"] / "arcticshift_monthly_extracts"

    if args.files:
        month = re.search(r"\d{4}-\d{2}", args.files[0].name).group(0)
        extract_month(args.files, month, targets, out_root / month)
        return

    stage = cfg["raw_root"] / "staging_monthly_dumps"
    if args.all_months:
        found = sorted({m.group(1) for p in stage.rglob("R[CS]_*.zst")
                        if (m := re.match(r"R[CS]_(\d{4}-\d{2})\.zst$", p.name))})
        months = [m for m in found if m > COVERED_UNTIL]
        if len(months) < len(found):
            print(f"Skipping {len(found) - len(months)} month(s) up to {COVERED_UNTIL}: "
                  "the per-subreddit torrent covers them (use --months to extract one anyway)")
    elif args.months or args.month:
        months = args.months or [args.month]
    else:
        raise SystemExit("Give --month, --months, --all-months or --files")
    if not months:
        raise SystemExit(f"No RC_/RS_ files found under {stage}")

    t_all = time.time()
    for k, month in enumerate(months, 1):
        out_dir = out_root / month
        print(f"\n=== {month} ({k}/{len(months)}) ===")
        month_targets, keep_rows = targets, None
        if (out_dir / "_summary.csv").exists() and not args.redo:
            if not args.add_new:
                print("Already extracted (has _summary.csv); skipping. Use --add-new for newly added "
                      "subreddits, or --redo to extract everything again.")
                continue
            keep_rows = read_summary(out_dir)
            month_targets = {t: n for t, n in targets.items() if t not in keep_rows}
            if not month_targets:
                print("All subreddits already extracted for this month; skipping.")
                continue
            print(f"Adding {len(month_targets)} new subreddit(s): {', '.join(sorted(month_targets.values(), key=str.lower))}")
        files = find_month_files(stage, month)
        if not files:
            print(f"No RC_/RS_{month}.zst found in {stage} or its subfolders; skipping")
            continue
        if len(files) < 2:
            print(f"Only {files[0].name} found for {month}; extracting it, but the other file is missing")
        extract_month(files, month, month_targets, out_dir, keep_rows)
    print(f"\nAll done in {(time.time() - t_all) / 3600:.1f} h")


if __name__ == "__main__":
    main()
