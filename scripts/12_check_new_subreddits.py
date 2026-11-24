"""Check newly planned subreddits before building Parquet: is the per-subreddit torrent file there
(and finished), and did the 2026 monthly extraction find them? Read-only and fast (no decompression).

    python scripts/12_check_new_subreddits.py                     # rows tagged AI-new
    python scripts/12_check_new_subreddits.py --projects AI        # any project tag

For each subreddit it reports:
    torrent       sizes of <sub>_comments.zst / <sub>_submissions.zst under the Watchful1 folder,
                  or "unfinished" if qBittorrent's partial files (.!qB, .parts) are still there
    2026 rows     posts + comments per month in arcticshift_monthly_extracts/<month>/_summary.csv
    status        ok / dumps only (expected) / CHECK (missing torrent file, unfinished download,
                  months with no rows, or not in a month's summary at all)

Writes <raw_root>/logs/checks/new_subreddits_check.csv.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from reddit_io import load_paths, load_subreddits, norm_sub  # noqa: E402

WATCHFUL1 = "watchful1_subreddits_2005-06_to_2025-12"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projects", nargs="+", default=["AI-new"])
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    raw = cfg["raw_root"]

    want = {p.lower() for p in args.projects}
    rows = [r for r in load_subreddits() if want & {p.strip().lower() for p in r.get("projects", "").split(";")}]

    # torrent files, and partial files left by the torrent client
    files, partial = {}, set()
    wdir = raw / WATCHFUL1
    if wdir.exists():
        for p in wdir.rglob("*"):
            name = p.name.lower()
            if name.endswith((".!qb", ".parts")):
                partial.add(name.split("_")[0])
            elif name.endswith("_comments.zst") or name.endswith("_submissions.zst"):
                sub, kind = name[:-4].rsplit("_", 1)
                files[(sub, kind)] = p.stat().st_size

    # 2026 extraction summaries
    ex_root = raw / "arcticshift_monthly_extracts"
    months = sorted(d.name for d in ex_root.glob("20[2-9][0-9]-[01][0-9]") if (d / "_summary.csv").exists()) \
        if ex_root.exists() else []
    summary = {}
    for m in months:
        with open(ex_root / m / "_summary.csv", encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                n = sum(int(r.get(k) or 0) for k in ("submissions", "comments"))
                summary[(norm_sub(r["subreddit"]), m)] = n

    out, problems = [], []
    for r in rows:
        sub = r["subreddit"].strip()
        s = norm_sub(sub)
        dumps_only = r.get("in_torrent", "").startswith("no")
        c, p = files.get((s, "comments")), files.get((s, "submissions"))
        per_month = [summary.get((s, m)) for m in months]
        absent = [m for m, n in zip(months, per_month) if n is None]
        zero = [m for m, n in zip(months, per_month) if n == 0]
        first = next((m for m, n in zip(months, per_month) if n), "")
        issues = []
        if s in partial:
            issues.append("torrent download unfinished")
        if not dumps_only and (c is None or p is None):
            issues.append("no torrent file for " + "/".join(k for k, v in (("comments", c), ("submissions", p)) if v is None))
        if absent:
            issues.append(f"not in {len(absent)} month summaries ({absent[0]}..)")
        # zero rows before the first month with data is expected for subreddits created in 2026
        late_zero = [m for m in zero if first and m > first]
        if late_zero:
            issues.append(f"no rows in {', '.join(late_zero)}")
        if not first and months:
            issues.append("no rows in any 2026 month")
        status = "CHECK: " + "; ".join(issues) if issues else ("dumps only (expected)" if dumps_only else "ok")
        row = {"subreddit": sub, "status": status,
               "torrent_comments_gb": round(c / 1e9, 3) if c else "", "torrent_submissions_gb": round(p / 1e9, 3) if p else "",
               "first_2026_month_with_rows": first, "rows_2026": sum(n or 0 for n in per_month)}
        row.update({m: ("" if n is None else n) for m, n in zip(months, per_month)})
        out.append(row)
        if issues:
            problems.append(f"  r/{sub}: {'; '.join(issues)}")

    log = raw / "logs" / "checks" / "new_subreddits_check.csv"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]) if out else ["subreddit"])
        w.writeheader()
        w.writerows(out)
    ok = sum(1 for o in out if not o["status"].startswith("CHECK"))
    gb_total = sum((o["torrent_comments_gb"] or 0) + (o["torrent_submissions_gb"] or 0) for o in out)
    print(f"{len(out)} subreddits; {ok} ok; torrent files {gb_total:,.1f} GB; 2026 months checked: "
          f"{months[0] if months else '-'} to {months[-1] if months else '-'}")
    print("To check:\n" + "\n".join(problems) if problems else "Nothing to check.")
    print(f"Table: {log}")


if __name__ == "__main__":
    main()
