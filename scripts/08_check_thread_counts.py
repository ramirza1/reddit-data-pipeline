"""Compare the comments we archived for each post with Reddit's own comment count
(num_comments), month by month. Tells apart "people commented less" from "comments
existed but never reached the archive" (collection gaps, or instant removals/filters).

Runs on the Parquet output of 05_convert_to_parquet.py, so it is quick (a minute or two).

    python scripts/08_check_thread_counts.py changemyview
    python scripts/08_check_thread_counts.py changemyview --start-year 2024

How it is fair to Reddit's number: num_comments is a snapshot taken when the archive
fetched the post (from 2023-11, a second fetch ~36 hours after posting; earlier, a single
fetch at a varying delay). So for each post we count only archived comments posted
before that snapshot, and divide by num_comments. Comments after the snapshot are
reported separately.

Reading the result:
  * coverage stable over time and only the volumes fall -> participation really fell;
  * coverage falls in 2026 -> comments are posted but not archived (collection gap,
    or more comments removed before the archive sees them).
Compare 2026 against the 2024-2025 baseline rather than against 100%: Reddit's count
can include comments that were removed instantly and never visible to archives.

Writes <raw_root>/logs/checks/<subreddit>_thread_counts.csv.
"""
from __future__ import annotations

import argparse
import csv
import statistics
from collections import defaultdict
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

from reddit_io import load_paths, norm_sub


def load(path, columns, start_year):
    d = ds.dataset(path, format="parquet", partitioning="hive")
    return d.to_table(columns=columns, filter=ds.field("year") >= start_year)


def counts_by_post(t: pa.Table) -> dict:
    g = t.group_by("link_id").aggregate([("link_id", "count")])
    return dict(zip(g["link_id"].to_pylist(), g["link_id_count"].to_pylist()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit")
    ap.add_argument("--start-year", type=int, default=2022)
    ap.add_argument("--min-snapshot-hours", type=float, default=1.0,
                    help="skip posts whose snapshot was taken less than this long after posting")
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    root = cfg["derived_root"] / norm_sub(args.subreddit)

    subs = load(root / "submissions",
                ["id", "created_utc", "num_comments", "retrieved_on", "meta_retrieved_2nd_on", "source"],
                args.start_year)
    cutoff = pc.coalesce(subs["meta_retrieved_2nd_on"], subs["retrieved_on"])
    subs = subs.append_column("link_id", pc.binary_join_element_wise(pa.scalar("t3_"), subs["id"], ""))
    subs = subs.append_column("cutoff", cutoff)
    print(f"{subs.num_rows:,} posts since {args.start_year}")

    com = load(root / "comments", ["link_id", "created_utc"], args.start_year)
    print(f"{com.num_rows:,} comments since {args.start_year}")
    joined = com.join(subs.select(["link_id", "cutoff"]), keys="link_id", join_type="inner")
    before = joined.filter(pc.less_equal(joined["created_utc"], joined["cutoff"]))
    n_before = counts_by_post(before)
    n_all = counts_by_post(joined)

    months: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    ratios: dict[str, list] = defaultdict(list)
    sources: dict[str, set] = defaultdict(set)
    for lid, created, nc, cut, src in zip(subs["link_id"].to_pylist(), subs["created_utc"].to_pylist(),
                                          subs["num_comments"].to_pylist(), subs["cutoff"].to_pylist(),
                                          subs["source"].to_pylist()):
        if created is None:
            continue
        m = datetime.fromtimestamp(created, tz=timezone.utc).strftime("%Y-%m")
        s = months[m]
        s["posts"] += 1
        sources[m].add(src)
        if nc is None or cut is None or (cut - created) < args.min_snapshot_hours * 3600:
            s["posts_no_usable_count"] += 1
            continue
        a_before, a_all = n_before.get(lid, 0), n_all.get(lid, 0)
        s["posts_used"] += 1
        s["reddit_num_comments"] += nc
        s["archived_before_snapshot"] += a_before
        s["archived_all"] += a_all
        s["snapshot_hours"] += (cut - created) / 3600
        if nc > 0:
            ratios[m].append(a_before / nc)

    cols = ["month", "source", "posts", "posts_used", "posts_no_usable_count", "reddit_num_comments",
            "archived_before_snapshot", "archived_all", "coverage", "median_post_coverage",
            "mean_snapshot_hours"]
    out = cfg["raw_root"] / "logs" / "checks" / f"{args.subreddit}_thread_counts.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table = []
    for m in sorted(months):
        s = months[m]
        used = s["posts_used"] or 1
        row = {
            "month": m, "source": "+".join(sorted(x for x in sources[m] if x)), "posts": int(s["posts"]),
            "posts_used": int(s["posts_used"]), "posts_no_usable_count": int(s["posts_no_usable_count"]),
            "reddit_num_comments": int(s["reddit_num_comments"]),
            "archived_before_snapshot": int(s["archived_before_snapshot"]), "archived_all": int(s["archived_all"]),
            "coverage": round(s["archived_before_snapshot"] / s["reddit_num_comments"], 3) if s["reddit_num_comments"] else "",
            "median_post_coverage": round(statistics.median(ratios[m]), 3) if ratios[m] else "",
            "mean_snapshot_hours": round(s["snapshot_hours"] / used, 1),
        }
        table.append(row)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(table)

    print(f"\n{'month':8} {'source':16} {'posts':>6} {'Reddit count':>12} {'archived':>10} {'coverage':>9} "
          f"{'median':>7} {'snap h':>7}")
    for r in table:
        print(f"{r['month']:8} {r['source'][:16]:16} {r['posts']:6} {r['reddit_num_comments']:12,} "
              f"{r['archived_before_snapshot']:10,} {str(r['coverage']):>9} {str(r['median_post_coverage']):>7} "
              f"{r['mean_snapshot_hours']:7}")
    print(f"\ncoverage = archived comments posted before Reddit's snapshot / Reddit's num_comments.\n"
          f"The last month or two can look low if their comments run into months not yet downloaded.\n"
          f"Table: {out}")


if __name__ == "__main__":
    main()
