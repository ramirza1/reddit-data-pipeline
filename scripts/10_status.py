"""Where everything is: a quick, read-only check before a big run. Nothing is decompressed,
so it takes seconds.

    python scripts/10_status.py

Reports, for the paths in config/paths.yaml:
  - free space on the raw and derived drives
  - per-subreddit torrent files for every planned subreddit (missing ones listed)
  - whole-Reddit monthly dumps found under staging_monthly_dumps, and which months are extracted
  - leftovers from the torrent client (.!qB, .parts, .unwanted) that suggest something unfinished
  - which subreddits already have Parquet, and for which years
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

from reddit_io import load_paths, load_subreddits, norm_sub


def gb(n: float) -> str:
    return f"{n / 1e9:,.1f} GB"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subreddit-csv", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_paths(args.config)
    raw, derived = cfg["raw_root"], cfg["derived_root"]
    rows = load_subreddits(args.subreddit_csv)

    print("== Paths")
    for label, p in (("raw_root", raw), ("derived_root", derived)):
        here = p if p.exists() else p.parent
        free = shutil.disk_usage(here).free if here.exists() else 0
        print(f"  {label:<13} {p}  ({'exists' if p.exists() else 'MISSING'}; {gb(free)} free)")

    print("\n== Per-subreddit torrent files (2005-06 to 2025-12)")
    wdir = raw / "watchful1_subreddits_2005-06_to_2025-12"
    files = {p.name.lower(): p for p in wdir.rglob("*.zst")} if wdir.exists() else {}
    have, missing, total = [], [], 0
    for r in rows:
        s = norm_sub(r["subreddit"])
        got = [files.get(f"{s}_{k}.zst") for k in ("comments", "submissions")]
        ok = [g for g in got if g is not None and g.stat().st_size > 0]
        total += sum(g.stat().st_size for g in ok)
        (have if len(ok) == 2 else missing).append(r["subreddit"])
    print(f"  {len(have)} of {len(rows)} planned subreddits have both files ({gb(total)})")
    if missing:
        print(f"  Missing or empty: {', '.join(missing)}")
    if (wdir / "reddit" / "subreddits25" / ".unwanted").exists() or any(wdir.rglob(".unwanted")):
        print("  Note: a .unwanted folder exists here (qBittorrent's hidden folder for unticked files)")

    print("\n== Whole-Reddit monthly dumps (staging_monthly_dumps)")
    stage = raw / "staging_monthly_dumps"
    months: dict[str, dict[str, int]] = {}
    for p in stage.rglob("R[CS]_*.zst") if stage.exists() else []:
        m = re.match(r"(R[CS])_(\d{4}-\d{2})\.zst$", p.name)
        if m:
            months.setdefault(m.group(2), {})[m.group(1)] = p.stat().st_size
    ex_root = raw / "arcticshift_monthly_extracts"
    if months:
        print(f"  {'month':<9} {'RC (comments)':>14} {'RS (posts)':>12}  extracted")
        for mo in sorted(months):
            d = months[mo]
            done = (ex_root / mo / "_summary.csv").exists()
            note = "yes" if done else ("not needed (torrent covers it)" if mo <= "2025-12" else "no")
            rc = gb(d["RC"]) if "RC" in d else "missing"
            rs = gb(d["RS"]) if "RS" in d else "missing"
            print(f"  {mo:<9} {rc:>14} {rs:>12}  {note}")
        all_m = sorted(months)
        y, mth = map(int, all_m[0].split("-"))
        gaps, cur = [], all_m[0]
        while cur < all_m[-1]:
            if cur not in months:
                gaps.append(cur)
            mth += 1
            if mth == 13:
                y, mth = y + 1, 1
            cur = f"{y}-{mth:02d}"
        if gaps:
            print(f"  Gaps between {all_m[0]} and {all_m[-1]}: {', '.join(gaps)}")
    else:
        print("  none found")
    left = [p for pat in ("*.!qB", "*.parts") for p in (stage.rglob(pat) if stage.exists() else [])]
    if left:
        print("  Unfinished torrent files (download may still be running):")
        for p in left[:10]:
            print(f"    {p}")

    print("\n== Parquet (derived_root)")
    built = []
    for r in rows:
        d = derived / norm_sub(r["subreddit"])
        if (d / "comments" / "_build_info.json").exists() or (d / "submissions" / "_build_info.json").exists():
            yrs = sorted({int(x.name[5:]) for x in d.glob("*/year=*")})
            built.append(f"{r['subreddit']} ({yrs[0]}-{yrs[-1]})" if yrs else r["subreddit"])
    print(f"  {len(built)} of {len(rows)} built" + (f": {', '.join(built)}" if built else ""))


if __name__ == "__main__":
    main()
