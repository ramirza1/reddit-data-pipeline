"""Cut the subreddits you want out of whole-Reddit monthly dumps (RC_/RS_YYYY-MM.zst
from Arctic Shift on Academic Torrents).

Typical cycle for one month (each month is ~70-80 GB in 2026):
  1. Download RC_2026-01.zst and RS_2026-01.zst into <raw_root>/staging_monthly_dumps/
     (subfolders made by the torrent client are fine)
  2. python scripts/03_extract_monthly_dumps.py --month 2026-01
  3. Check the summary, then delete the two big files (or hand them to CIND first).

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

from reddit_io import ZstLineWriter, iter_lines, kind_from_name, load_paths, load_subreddits, norm_sub

# Finds every "subreddit":"name" in a raw line. Submissions can contain crossposted
# parents (with their own "subreddit" key), so a regex hit is confirmed with json.
SUB_RE = re.compile(r'"subreddit"\s*:\s*"([^"]+)"')


def extract_file(path: Path, targets: dict[str, str], out_dir: Path) -> dict[str, int]:
    kind = kind_from_name(path)
    writers: dict[str, ZstLineWriter] = {}
    counts = {t: 0 for t in targets}
    t0, n_lines, bad = time.time(), 0, 0
    try:
        for line in iter_lines(path):
            n_lines += 1
            hits = {m.lower() for m in SUB_RE.findall(line)}
            if not hits & targets.keys():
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
            writers[sub].write_line(line)  # keep the original line exactly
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--month", help="YYYY-MM; looks for RC_/RS_<month>.zst anywhere under staging_monthly_dumps")
    ap.add_argument("--files", nargs="+", type=Path, help="explicit dump files instead of --month")
    ap.add_argument("--subreddits", nargs="+", help="only these (default: all in subreddits.csv)")
    ap.add_argument("--max-priority", type=int, help="only subreddits with priority <= this")
    ap.add_argument("--out-root", type=Path, help="default: <raw_root>/arcticshift_monthly_extracts")
    ap.add_argument("--subreddit-csv", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--config")
    args = ap.parse_args()

    cfg = load_paths(args.config) if (args.out_root is None or args.files is None) else {}
    if args.files:
        files = args.files
    elif args.month:
        stage = cfg["raw_root"] / "staging_monthly_dumps"
        # Torrents save into their own subfolders (e.g. reddit/comments/), so search below stage.
        files = []
        for name in (f"RS_{args.month}.zst", f"RC_{args.month}.zst"):
            found = sorted(stage.rglob(name))
            if len(found) > 1:
                raise SystemExit(f"{name} found more than once; keep one copy:\n  " + "\n  ".join(map(str, found)))
            files += found
        if not files:
            raise SystemExit(f"No RC_/RS_{args.month}.zst found in {stage} or its subfolders")
    else:
        raise SystemExit("Give --month or --files")

    if args.subreddits:
        targets = {norm_sub(s): s.strip() for s in args.subreddits}
    else:
        rows = load_subreddits(args.subreddit_csv, max_priority=args.max_priority)
        targets = {norm_sub(r["subreddit"]): r["subreddit"].strip() for r in rows}

    month = args.month or re.search(r"\d{4}-\d{2}", files[0].name).group(0)
    out_dir = (args.out_root or cfg["raw_root"] / "arcticshift_monthly_extracts") / month
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {len(targets)} subreddits from {len(files)} file(s) -> {out_dir}")

    summary = {t: {"subreddit": name} for t, name in targets.items()}
    for f in files:
        kind = kind_from_name(f)
        counts = extract_file(f, targets, out_dir)
        for t, n in counts.items():
            summary[t][kind] = n

    with open(out_dir / "_summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["subreddit", "submissions", "comments"])
        w.writeheader()
        for row in sorted(summary.values(), key=lambda r: r["subreddit"].lower()):
            w.writerow({k: row.get(k, "") for k in ("subreddit", "submissions", "comments")})
    empty = [r["subreddit"] for r in summary.values() if not any(r.get(k) for k in ("submissions", "comments"))]
    if empty:
        print("No rows found for (check spelling / subreddit went private):", ", ".join(empty))
    print(f"Summary written to {out_dir / '_summary.csv'}")


if __name__ == "__main__":
    main()
