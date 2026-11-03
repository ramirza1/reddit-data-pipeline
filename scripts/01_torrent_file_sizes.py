"""List the file sizes inside a .torrent for the subreddits in config/subreddits.csv,
without downloading any data.

1. Download the small .torrent file from the Academic Torrents page
   (e.g. the Watchful1 per-subreddit torrent) into <raw_root>/torrents/.
2. Run:
       python scripts/01_torrent_file_sizes.py path/to/file.torrent
   or, to see every subreddit matching some text:
       python scripts/01_torrent_file_sizes.py path/to/file.torrent --search politic

Writes config/torrent_sizes.csv (subreddit, comments_gb, submissions_gb, total_gb,
file names). Copy the numbers into the plan spreadsheet's size columns.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from reddit_io import CONFIG_DIR, load_subreddits, norm_sub


# ---- minimal bencode decoder (torrent files are bencoded) -------------------------

def _bdecode(data: bytes, i: int = 0):
    c = data[i:i + 1]
    if c == b"i":
        end = data.index(b"e", i)
        return int(data[i + 1:end]), end + 1
    if c == b"l":
        i += 1
        out = []
        while data[i:i + 1] != b"e":
            v, i = _bdecode(data, i)
            out.append(v)
        return out, i + 1
    if c == b"d":
        i += 1
        out = {}
        while data[i:i + 1] != b"e":
            k, i = _bdecode(data, i)
            v, i = _bdecode(data, i)
            out[k] = v
        return out, i + 1
    if c.isdigit():
        colon = data.index(b":", i)
        n = int(data[i:colon])
        start = colon + 1
        return data[start:start + n], start + n
    raise ValueError(f"Bad bencode at byte {i}")


def torrent_files(path: Path) -> list[tuple[str, int]]:
    meta, _ = _bdecode(path.read_bytes())
    info = meta[b"info"]
    if b"files" not in info:  # single-file torrent
        return [(info[b"name"].decode("utf-8", "replace"), info[b"length"])]
    root = info[b"name"].decode("utf-8", "replace")
    out = []
    for f in info[b"files"]:
        parts = [p.decode("utf-8", "replace") for p in f[b"path"]]
        out.append(("/".join([root, *parts]), f[b"length"]))
    return out


def split_name(file_path: str) -> tuple[str, str] | None:
    """'reddit/subreddits25/changemyview_comments.zst' -> ('changemyview', 'comments')."""
    name = file_path.rsplit("/", 1)[-1]
    if not name.endswith(".zst"):
        return None
    stem = name[:-4]
    for kind in ("comments", "submissions"):
        if stem.endswith("_" + kind):
            return stem[: -len(kind) - 1], kind
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("torrent", type=Path)
    ap.add_argument("--search", help="Print every subreddit whose name contains this text")
    ap.add_argument("--out", type=Path, default=CONFIG_DIR / "torrent_sizes.csv")
    args = ap.parse_args()

    files = torrent_files(args.torrent)
    total_bytes = sum(n for _, n in files)
    print(f"{args.torrent.name}: {len(files):,} files, {total_bytes / 1e12:.2f} TB in total")

    by_sub: dict[str, dict] = {}
    for fp, size in files:
        parsed = split_name(fp)
        if not parsed:
            continue
        sub, kind = parsed
        d = by_sub.setdefault(norm_sub(sub), {"name": sub, "files": []})
        d[kind] = d.get(kind, 0) + size
        d["files"].append(fp)

    if args.search:
        hits = sorted((k for k in by_sub if args.search.lower() in k))
        for k in hits:
            d = by_sub[k]
            print(f"  {d['name']:<35} comments {d.get('comments', 0)/1e9:8.2f} GB   "
                  f"submissions {d.get('submissions', 0)/1e9:8.2f} GB")
        print(f"{len(hits)} matches")
        return

    rows = []
    missing = []
    for r in load_subreddits():
        key = norm_sub(r["subreddit"])
        d = by_sub.get(key)
        if not d:
            missing.append(r["subreddit"])
            continue
        c, s = d.get("comments", 0), d.get("submissions", 0)
        rows.append({
            "subreddit": r["subreddit"],
            "comments_gb": round(c / 1e9, 3),
            "submissions_gb": round(s / 1e9, 3),
            "total_gb": round((c + s) / 1e9, 3),
            "files_in_torrent": " | ".join(d["files"]),
        })
    rows.sort(key=lambda x: -x["total_gb"])
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["subreddit"])
        w.writeheader()
        w.writerows(rows)

    for x in rows:
        print(f"  {x['subreddit']:<28} {x['total_gb']:9.2f} GB")
    print(f"Selected total: {sum(x['total_gb'] for x in rows):,.1f} GB  -> {args.out}")
    if missing:
        print("Not in this torrent (check spelling, or the subreddit is outside the top 40k):")
        for m in missing:
            print("  ", m)


if __name__ == "__main__":
    main()
