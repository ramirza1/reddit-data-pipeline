"""Can we read the text of comments that moderators removed? Checks two routes, by year.

    python scripts/09_check_removed_comments.py changemyview
    python scripts/09_check_removed_comments.py changemyview --rule "rule 2"

Route 1, Arctic Shift's _meta flags (2023-11 onward): comments whose _meta.removal_type
says they were removed later, and whether their body text is still readable.

Route 2, moderator removal notices (any year): comments by moderators (distinguished =
"moderator") that mention the rule, e.g. "your comment has been removed for breaking
Rule 2". Their parent_id points at the removed comment; we look that comment up and
check whether its text survived in the archive.

Runs on the Parquet output of 05_convert_to_parquet.py. Reads the body column, so it
takes a few minutes for a large subreddit.
Writes <raw_root>/logs/checks/<subreddit>_removed_comments.csv.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

from reddit_io import load_paths, norm_sub

GONE = {"[removed]", "[deleted]", ""}


def year_of(ts) -> int | None:
    return datetime.fromtimestamp(ts, tz=timezone.utc).year if ts is not None else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit")
    ap.add_argument("--rule", default="rule 2", help='text to look for in moderator notices (default "rule 2")')
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    d = ds.dataset(cfg["derived_root"] / norm_sub(args.subreddit) / "comments", format="parquet", partitioning="hive")

    stats: dict[int, dict] = defaultdict(lambda: defaultdict(int))

    # ---- totals and route 1, read in batches so memory stays small
    gone = pa.array(sorted(GONE))
    n_rows = d.count_rows()
    done = 0
    for batch in d.to_batches(columns=["created_utc", "meta_removal_type", "body"], batch_size=250_000):
        years = [year_of(x) for x in batch.column("created_utc").to_pylist()]
        rtypes = batch.column("meta_removal_type").to_pylist()
        readable = pc.invert(pc.is_in(pc.fill_null(batch.column("body"), ""), value_set=gone)).to_pylist()
        for y, rt, ok in zip(years, rtypes, readable):
            s = stats[y]
            s["comments"] += 1
            if rt:
                s[f"meta_{rt}"] += 1
                if ok:
                    s[f"meta_{rt}_text_readable"] += 1
            if not ok:
                s["body_marker_removed_or_deleted"] += 1
        done += batch.num_rows
        print(f"\r  scanned {done / 1e6:6.2f}M of {n_rows / 1e6:.2f}M comments", end="", flush=True)
    print()

    # ---- route 2: moderator notices that mention the rule
    mods = d.to_table(columns=["id", "parent_id", "created_utc", "body"],
                      filter=ds.field("distinguished") == "moderator")
    hit = pc.match_substring(pc.utf8_lower(pc.fill_null(mods["body"], "")), args.rule.lower())
    notices = mods.filter(hit)
    parents = [p[3:] for p in notices["parent_id"].to_pylist() if p and p.startswith("t1_")]
    notice_years = {}
    for p, ts in zip(notices["parent_id"].to_pylist(), notices["created_utc"].to_pylist()):
        if p and p.startswith("t1_"):
            notice_years[p[3:]] = year_of(ts)
    for y in [year_of(ts) for ts in notices["created_utc"].to_pylist()]:
        stats[y]["mod_notices"] += 1

    if parents:
        found = d.to_table(columns=["id", "body"], filter=ds.field("id").isin(pa.array(sorted(set(parents)), pa.string())))
        pairs = zip(found["id"].to_pylist(), found["body"].to_pylist())
    else:
        pairs = []
        print(f"No moderator comments mention '{args.rule}'.")
    for cid, body in pairs:
        y = notice_years.get(cid)
        stats[y]["notice_parent_in_archive"] += 1
        if (body or "") not in GONE:
            stats[y]["notice_parent_text_readable"] += 1

    cols = ["year", "comments", "body_marker_removed_or_deleted",
            "meta_removed", "meta_removed_text_readable", "meta_deleted", "meta_deleted_text_readable",
            "meta_removed by reddit", "meta_removed by reddit_text_readable",
            "mod_notices", "notice_parent_in_archive", "notice_parent_text_readable"]
    out = cfg["raw_root"] / "logs" / "checks" / f"{args.subreddit}_removed_comments.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for y in sorted(k for k in stats if k is not None):
            w.writerow([y] + [stats[y].get(c, 0) for c in cols[1:]])

    def pct(a, b):
        return f"{a / b:6.1%}" if b else "     -"

    print(f"\nRoute 1: _meta removal flags (exist from 2023-11)")
    print(f"{'year':6}{'comments':>12}{'mod-removed':>13}{'text readable':>15}{'deleted':>10}{'text readable':>15}")
    for y in sorted(k for k in stats if k is not None):
        s = stats[y]
        print(f"{y:<6}{s['comments']:12,}{s['meta_removed']:13,}{pct(s['meta_removed_text_readable'], s['meta_removed']):>15}"
              f"{s['meta_deleted']:10,}{pct(s['meta_deleted_text_readable'], s['meta_deleted']):>15}")
    print(f"\nRoute 2: moderator notices mentioning '{args.rule}', and the comment each one replies to")
    print(f"{'year':6}{'notices':>10}{'parent in archive':>19}{'parent text readable':>22}")
    for y in sorted(k for k in stats if k is not None):
        s = stats[y]
        print(f"{y:<6}{s['mod_notices']:10,}{pct(s['notice_parent_in_archive'], s['mod_notices']):>19}"
              f"{pct(s['notice_parent_text_readable'], s['notice_parent_in_archive']):>22}")
    print(f"\nTable: {out}")


if __name__ == "__main__":
    main()
