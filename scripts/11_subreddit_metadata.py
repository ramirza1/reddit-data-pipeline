"""Current size of every subreddit in config/subreddits.csv: subscribers, creation date, and the number
of posts and comments Arctic Shift holds, from Arctic Shift's subreddit endpoint (no Reddit login needed).

    python scripts/11_subreddit_metadata.py --subreddits antiai Teachers isthisAI     # small test first
    python scripts/11_subreddit_metadata.py                                            # every row (~3 min)
    python scripts/11_subreddit_metadata.py --projects AI-new                         # only the new ones

Writes config/subreddit_metadata.csv (public subreddit facts only: no posts, no users), one row per
subreddit, with:
    found          yes / no (no = the name does not exist on Arctic Shift: check the spelling)
    subscribers    member count, as of Arctic Shift's last fetch of the subreddit (see as_of)
    created        when the subreddit was created (a subreddit created after Dec 2025 is not in the
                   per-subreddit torrent: take it from the monthly dumps)
    meta_*         every count Arctic Shift reports for the subreddit (e.g. number of posts and comments,
                   earliest post), whatever fields its API returns
    raw_keys       the fields the API returned, to check the columns above

Reddit's "weekly visitors" figure is shown only on the website, not in any API used here: copy it by
hand from the subreddit's page if needed (config column weekly_visitors_23nov2026 in the analysis repo).
"""
from __future__ import annotations

import argparse
import csv
import importlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from reddit_io import CONFIG_DIR, load_subreddits, norm_sub  # noqa: E402

api = importlib.import_module("02_download_arcticshift_api")
PATH = "/api/subreddits/search"


def as_date(v) -> str:
    """Epoch seconds or milliseconds (or an ISO string) to YYYY-MM-DD."""
    if v in (None, ""):
        return ""
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.replace(".", "", 1).isdigit()):
        x = float(v)
        x = x / 1000 if x > 1e11 else x
        return datetime.fromtimestamp(x, tz=timezone.utc).strftime("%Y-%m-%d")
    return str(v)[:10]


def pick(body, sub: str) -> dict | None:
    """The API answers with {"data": [...]} (or a single object): take the exact name match."""
    data = body.get("data", body) if isinstance(body, dict) else body
    items = data if isinstance(data, list) else [data]
    for it in items:
        if isinstance(it, dict) and norm_sub(str(it.get("display_name") or it.get("subreddit") or "")) == norm_sub(sub):
            return it
    return None


def flatten_meta(item: dict) -> dict:
    meta = item.get("_meta") or {}
    out = {}
    for k, v in meta.items():
        if isinstance(v, (dict, list)):
            continue
        out[f"meta_{k}"] = as_date(v) if any(t in k for t in ("_at", "_utc", "date", "retrieved")) else v
    return out


def row_for(client, sub: str) -> dict:
    try:
        body = client.get(PATH, {"subreddit": sub})
    except Exception as e:                       # one bad name should not stop the run
        return {"subreddit": sub, "found": "error", "error": str(e)[:200]}
    it = pick(body, sub)
    if it is None:
        return {"subreddit": sub, "found": "no"}
    out = {"subreddit": it.get("display_name", sub), "found": "yes",
           "subscribers": it.get("subscribers", ""),
           "created": as_date(it.get("created_utc")),
           "type": it.get("subreddit_type", ""),
           "over18": it.get("over18", ""),
           "as_of": as_date(it.get("retrieved_on") or (it.get("_meta") or {}).get("retrieved_on")),
           "description": " ".join(str(it.get("public_description") or "").split())[:200]}
    out.update(flatten_meta(it))
    out["raw_keys"] = " ".join(sorted(k for k in it if not k.startswith("_")))[:500]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subreddits", nargs="+", help="only these names")
    ap.add_argument("--projects", nargs="+", help="only plan rows tagged with these projects, e.g. AI-new AI-review")
    ap.add_argument("--out", type=Path, default=CONFIG_DIR / "subreddit_metadata.csv")
    ap.add_argument("--contact", default="", help="optional contact for the User-Agent")
    ap.add_argument("--base", default=api.BASE)
    args = ap.parse_args()

    if args.subreddits:
        subs = args.subreddits
    else:
        rows = load_subreddits()
        if args.projects:
            want = {p.lower() for p in args.projects}
            rows = [r for r in rows if want & {p.strip().lower() for p in r.get("projects", "").split(";")}]
        subs = [r["subreddit"] for r in rows]

    client = api.Client(args.base, args.contact)
    out, t0 = [], time.time()
    for i, sub in enumerate(subs, 1):
        r = row_for(client, sub)
        out.append(r)
        print(f"[{i}/{len(subs)}] r/{sub}: {r.get('found')}"
              + (f", {r.get('subscribers')} subscribers, created {r.get('created')}" if r.get("found") == "yes" else ""))
        time.sleep(api.PAUSE)

    # keep earlier results for names not looked up this time
    if args.out.exists():
        with open(args.out, encoding="utf-8-sig", newline="") as fh:
            old = {norm_sub(r["subreddit"]): r for r in csv.DictReader(fh)}
        for r in out:
            old[norm_sub(r["subreddit"])] = r
        out = list(old.values())
    cols = ["subreddit", "found", "subscribers", "created", "type", "over18", "as_of"]
    cols += sorted({k for r in out for k in r if k.startswith("meta_")}) + ["description", "raw_keys", "error"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: norm_sub(r["subreddit"])))
    missing = [r["subreddit"] for r in out if r.get("found") != "yes"]
    print(f"\n{len(out)} subreddits -> {args.out} ({(time.time() - t0) / 60:.1f} min)")
    if missing:
        print("Not found or errors (check the names): " + ", ".join(missing))


if __name__ == "__main__":
    main()
