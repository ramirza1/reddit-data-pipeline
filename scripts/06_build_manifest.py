"""Write <raw_root>/MANIFEST.csv: every raw file with its size, date and source,
and optionally its SHA-256 (slow for big files, but proves a copy is intact).

    python scripts/06_build_manifest.py            # sizes only, fast
    python scripts/06_build_manifest.py --sha256   # adds checksums; reuses earlier ones

Run it after each download session, and again on any backup copy (CIND server,
second drive) to confirm the two match.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from reddit_io import load_paths

SKIP_DIRS = {"derived", "logs", "staging_monthly_dumps"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(2**24), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sha256", action="store_true")
    ap.add_argument("--root", type=Path, help="default: raw_root from paths.yaml")
    ap.add_argument("--config")
    args = ap.parse_args()
    root = args.root or load_paths(args.config)["raw_root"]
    manifest = root / "MANIFEST.csv"

    old = {}
    if manifest.exists():
        with open(manifest, encoding="utf-8") as fh:
            old = {r["path"]: r for r in csv.DictReader(fh)}

    rows = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or rel.parts[0] in SKIP_DIRS or p.name in ("MANIFEST.csv", "README.txt"):
            continue
        if p.suffix in (".partial",):
            continue
        st = p.stat()
        key = rel.as_posix()
        prev = old.get(key, {})
        digest = prev.get("sha256", "") if prev.get("size_bytes") == str(st.st_size) else ""
        if args.sha256 and not digest and p.suffix in (".zst", ".torrent"):
            print(f"hashing {key}")
            digest = sha256(p)
        rows.append({
            "path": key, "source": rel.parts[0], "size_bytes": st.st_size,
            "size_gb": round(st.st_size / 1e9, 3),
            "modified_utc": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "sha256": digest,
        })
    with open(manifest, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "source", "size_bytes", "size_gb", "modified_utc", "sha256"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files, {sum(r['size_bytes'] for r in rows)/1e9:,.1f} GB -> {manifest}")


if __name__ == "__main__":
    main()
