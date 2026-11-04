"""Inventory the per-subreddit torrent download: which subreddits are on disk, whether
each file is complete, and which planned subreddits are missing.

    python scripts/07_inventory_raw.py "C:/Users/rmirza/Documents/RedditArchive/torrents/CMV.torrent"

For every .zst file under watchful1_subreddits_2005-06_to_2025-12 it:
  * compares the size on disk with the exact size listed in the .torrent
    (smaller = still downloading or incomplete);
  * opens the start of the file to confirm it decompresses, and reads the first
    record's subreddit and date.
Then it lists subreddits in config/subreddits.csv that have no files, and files on
disk that aren't in the plan (things you ticked as extras).

Fast: it reads only the first few KB of each file. Writes
<raw_root>/logs/checks/inventory_watchful1.csv.
"""
from __future__ import annotations

import argparse
import csv
import importlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path

import zstandard

from reddit_io import MAX_WINDOW, load_paths, load_subreddits, norm_sub

torrent_mod = importlib.import_module("01_torrent_file_sizes")


def first_record(path: Path) -> dict | None:
    """Decompress just enough of the file to read its first JSON line."""
    with open(path, "rb") as fh:
        reader = zstandard.ZstdDecompressor(max_window_size=MAX_WINDOW).stream_reader(fh)
        buf = b""
        while b"\n" not in buf and len(buf) < 50_000_000:
            chunk = reader.read(2**16)
            if not chunk:
                break
            buf += chunk
    line = buf.split(b"\n", 1)[0]
    return json.loads(line) if line else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("torrent", type=Path, help="the exported Watchful1 .torrent file")
    ap.add_argument("--folder", type=Path, help="default: <raw_root>/watchful1_subreddits_2005-06_to_2025-12")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--config")
    args = ap.parse_args()

    cfg = load_paths(args.config) if not (args.folder and args.out) else {}
    folder = args.folder or cfg["raw_root"] / "watchful1_subreddits_2005-06_to_2025-12"
    out = args.out or cfg["raw_root"] / "logs" / "checks" / "inventory_watchful1.csv"

    expected = {}
    for fp, size in torrent_mod.torrent_files(args.torrent):
        expected[fp.rsplit("/", 1)[-1].lower()] = size

    rows = []
    for p in sorted(folder.rglob("*.zst")):
        parsed = torrent_mod.split_name(p.name)
        if not parsed:
            continue
        sub, kind = parsed
        on_disk = p.stat().st_size
        want = expected.get(p.name.lower())
        if want is None:
            status = "not in this torrent"
        elif on_disk == want:
            status = "complete"
        else:
            status = f"incomplete ({on_disk / want:.0%})"
        first_sub = first_date = ""
        readable = "no"
        try:
            rec = first_record(p)
            if rec:
                readable = "yes"
                first_sub = rec.get("subreddit", "")
                ts = rec.get("created_utc")
                if ts is not None:
                    first_date = datetime.fromtimestamp(int(float(ts)), tz=timezone.utc).strftime("%Y-%m-%d")
        except Exception as e:  # noqa: BLE001 - report any decode problem
            readable = f"error: {type(e).__name__}"
        rows.append({"subreddit": sub, "kind": kind, "file": p.name, "gb_on_disk": round(on_disk / 1e9, 3),
                     "gb_in_torrent": round(want / 1e9, 3) if want else "", "status": status,
                     "readable": readable, "first_record_subreddit": first_sub, "first_record_date": first_date})

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["subreddit"])
        w.writeheader()
        w.writerows(rows)

    by_sub: dict[str, dict] = {}
    for r in rows:
        d = by_sub.setdefault(norm_sub(r["subreddit"]), {"name": r["subreddit"], "kinds": set(), "gb": 0.0, "problems": []})
        d["kinds"].add(r["kind"])
        d["gb"] += r["gb_on_disk"]
        if r["status"] != "complete" or r["readable"] != "yes":
            d["problems"].append(f"{r['kind']}: {r['status']}, readable={r['readable']}")

    planned = {norm_sub(r["subreddit"]): r["subreddit"] for r in load_subreddits()}
    print(f"\n{len(by_sub)} subreddits on disk, {sum(d['gb'] for d in by_sub.values()):,.1f} GB\n")
    print(f"{'subreddit':<26}{'GB':>8}  files   in plan   status")
    for key in sorted(by_sub, key=lambda k: -by_sub[k]["gb"]):
        d = by_sub[key]
        files = "both" if d["kinds"] == {"comments", "submissions"} else "/".join(sorted(d["kinds"])) + " only"
        status = "OK" if not d["problems"] else "; ".join(d["problems"])
        print(f"{d['name']:<26}{d['gb']:8.2f}  {files:<7} {'yes' if key in planned else 'EXTRA':<9} {status}")
    missing = [name for key, name in planned.items() if key not in by_sub]
    print(f"\nIn the plan but not on disk ({len(missing)}): {', '.join(missing) if missing else 'none'}")
    extras = [by_sub[k]["name"] for k in by_sub if k not in planned]
    print(f"On disk but not in the plan ({len(extras)}): {', '.join(extras) if extras else 'none'}")
    print(f"\nFull table: {out}")


if __name__ == "__main__":
    main()
