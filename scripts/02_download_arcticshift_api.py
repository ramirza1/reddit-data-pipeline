"""Download a subreddit's posts and comments from the Arctic Shift API, one month
per file, in the same format as the dumps (ndjson + zstandard).

Use this for the r/changemyview pilot and for small or medium subreddits. For big
subreddits (r/politics, r/technology, ...) use the monthly dumps instead
(03_extract_monthly_dumps.py): the API is a free, one-person service, and its own
docs ask heavy users to use the dumps.

    python scripts/02_download_arcticshift_api.py changemyview --start 2026-01 --end 2026-09
    python scripts/02_download_arcticshift_api.py changemyview --start 2026-01 --end 2026-09 --kinds submissions

Re-running skips months that already finished, so it is safe to stop (Ctrl+C) and restart;
a month that was interrupted starts again from its beginning. A progress line appears every minute.
Output: <raw_root>/arcticshift_api/<subreddit>/<subreddit>_<kind>_<YYYY-MM>.zst
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from reddit_io import ZstLineWriter, load_paths

BASE = "https://arctic-shift.photon-reddit.com"
ENDPOINT = {"submissions": "/api/posts/search", "comments": "/api/comments/search"}
PAUSE = 1.0  # seconds between requests; the docs say "a couple per second" is fine
REPORT_EVERY = 60  # seconds between progress lines
TAIL_SECONDS = 3600  # at most this much of a month's end may be skipped if queries keep timing out

log = logging.getLogger("arcticshift")


def month_bounds(ym: str) -> tuple[int, int]:
    y, m = map(int, ym.split("-"))
    start = datetime(y, m, 1, tzinfo=timezone.utc)
    end = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
    return int(start.timestamp()), int(end.timestamp())


def months(start: str, end: str) -> list[str]:
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    out = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}")
        y, m = y + (m == 12), m % 12 + 1
    return out


class Client:
    def __init__(self, base: str, contact: str = ""):
        self.base = base.rstrip("/")
        self.s = requests.Session()
        ua = "reddit-data-pipeline (academic research)"
        if contact:
            ua += f"; contact: {contact}"
        self.s.headers["User-Agent"] = ua

    def get(self, path: str, params: dict, max_tries: int = 8) -> dict:
        wait = 5.0
        if getattr(self, "small_pages", False) and params.get("limit") == "auto":
            params = {**params, "limit": 100}
        for attempt in range(1, max_tries + 1):
            try:
                r = self.s.get(self.base + path, params=params, timeout=120)
            except requests.RequestException as e:
                log.warning("network error (%s), retrying in %.0fs", e, wait)
                time.sleep(wait)
                wait = min(wait * 2, 300)
                continue
            if r.status_code == 429:
                reset = float(r.headers.get("X-RateLimit-Reset", wait))
                log.warning("rate limited; waiting %.0fs", reset + 1)
                time.sleep(reset + 1)
                continue
            if r.status_code == 422:
                # Arctic Shift can reject a query that is too slow (e.g. a month of
                # comments with limit=auto) with 422 rather than a 200 + error body.
                # Retrying the same query never helps, so log why and ask for less.
                msg = r.text[:300].strip()
                if params.get("limit") == "auto":
                    log.warning("HTTP 422 (%s); using limit=100 for the rest of this run", msg)
                    self.small_pages = True
                    params = {**params, "limit": 100}
                    continue
                log.warning("HTTP 422 (%s), retrying in %.0fs", msg, wait)
                time.sleep(wait)
                wait = min(wait * 2, 300)
                continue
            if r.status_code >= 500:
                log.warning("HTTP %s, retrying in %.0fs", r.status_code, wait)
                time.sleep(wait)
                wait = min(wait * 2, 300)
                continue
            r.raise_for_status()
            body = r.json()
            if isinstance(body, dict) and body.get("error"):
                msg = str(body["error"])
                if "timed out" in msg.lower() and params.get("limit") == "auto":
                    log.warning("query timed out; retrying with limit=100")
                    params = {**params, "limit": 100}
                else:
                    log.warning("API error '%s', retrying in %.0fs", msg, wait)
                    time.sleep(wait)
                    wait = min(wait * 2, 300)
                continue
            return body
        raise RuntimeError(f"Gave up after {max_tries} tries: {path} {params}")


def download_month(client: Client, sub: str, kind: str, ym: str, out_dir: Path) -> int:
    out = out_dir / f"{sub}_{kind}_{ym}.zst"
    done_marker = out.with_name(out.name + ".done")
    if done_marker.exists():
        log.info("%s %s %s already done", sub, kind, ym)
        return -1
    lo, hi = month_bounds(ym)
    after = lo - 1  # we de-duplicate, so it doesn't matter whether 'after' is inclusive
    seen_at_edge: set[str] = set()
    n = 0
    tail_skipped_from = None
    t0 = last_report = time.time()
    with ZstLineWriter(out) as w:
        while True:
            now = time.time()
            if now - last_report >= REPORT_EVERY and n:
                last_report = now
                frac = min(max((after - lo) / (hi - lo), 0), 1)
                elapsed = now - t0
                left = elapsed * (1 - frac) / frac if frac > 0.01 else 0
                reached = datetime.fromtimestamp(max(after, lo), tz=timezone.utc).strftime("%d %b %H:%M")
                log.info("  %s %s %s: up to %s UTC, %5.1f%% of month, %s rows, %d min elapsed, ~%d min left",
                         sub, kind, ym, reached, frac * 100, f"{n:,}", elapsed // 60, left // 60)
            params = {"subreddit": sub, "after": after, "before": hi, "sort": "asc", "limit": "auto"}
            if hi - after <= TAIL_SECONDS:
                # Arctic Shift tends to time out on a near-empty window at the very end
                # of a month. Try a few times, then accept the month as complete and
                # record the unchecked stretch in the .done marker.
                try:
                    data = client.get(ENDPOINT[kind], params, max_tries=3).get("data") or []
                except RuntimeError:
                    tail_skipped_from = after
                    log.warning("%s %s %s: last %d min of the month kept timing out; skipped",
                                sub, kind, ym, (hi - after) // 60)
                    break
            else:
                data = client.get(ENDPOINT[kind], params).get("data") or []
            new = [d for d in data if d["id"] not in seen_at_edge and lo <= int(d["created_utc"]) < hi]
            for d in new:
                w.write_record(d)
            n += len(new)
            if not data:
                break
            last_ts = int(data[-1]["created_utc"])
            if not new:
                # The page held only items we already wrote (normal at the end of a
                # month). Step forward, keeping the seen ids, so the loop always ends.
                log.debug("page with no new items at %s; stepping forward", last_ts)
                after = max(after + 1, last_ts)
                if after >= hi:
                    break
                continue
            # Next page starts one second before the last timestamp; ids we already
            # wrote in that final second are skipped above.
            seen_at_edge = {d["id"] for d in data if int(d["created_utc"]) >= last_ts - 1}
            after = last_ts - 1
            time.sleep(PAUSE)
    info = {"rows": n, "finished_utc": datetime.now(timezone.utc).isoformat()}
    if tail_skipped_from is not None:
        info["tail_skipped_from_utc"] = datetime.fromtimestamp(tail_skipped_from, tz=timezone.utc).isoformat()
    done_marker.write_text(json.dumps(info))
    log.info("%s %s %s: %s rows", sub, kind, ym, f"{n:,}")
    return n


def main() -> None:
    global PAUSE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subreddit")
    ap.add_argument("--start", required=True, help="first month, YYYY-MM")
    ap.add_argument("--end", required=True, help="last month, YYYY-MM (inclusive)")
    ap.add_argument("--kinds", nargs="+", default=["submissions", "comments"], choices=["submissions", "comments"])
    ap.add_argument("--out-dir", type=Path, help="default: <raw_root>/arcticshift_api/<subreddit>")
    ap.add_argument("--pause", type=float, default=PAUSE,
                    help="seconds to wait between requests (default 1.0; 0.5 is still polite)")
    ap.add_argument("--base-url", default=BASE, help=argparse.SUPPRESS)
    ap.add_argument("--config")
    args = ap.parse_args()

    cfg: dict = {}
    try:
        cfg = load_paths(args.config)
    except SystemExit:
        if args.out_dir is None:
            raise
    out_dir = args.out_dir or cfg["raw_root"] / "arcticshift_api" / args.subreddit
    contact = cfg.get("api_contact") or ""
    out_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(message)s",
        handlers=[logging.StreamHandler(sys.stdout),
                  logging.FileHandler(out_dir / "download_log.txt", encoding="utf-8")],
    )
    PAUSE = args.pause
    client = Client(args.base_url, contact)
    total = 0
    failed: list[str] = []
    for ym in months(args.start, args.end):
        for kind in args.kinds:
            try:
                total += max(download_month(client, args.subreddit, kind, ym, out_dir), 0)
            except RuntimeError as e:
                # One stuck month shouldn't end the run; it has no .done marker,
                # so the next run retries it.
                log.error("%s %s %s failed (%s); moving on", args.subreddit, kind, ym, e)
                failed.append(f"{kind} {ym}")
    log.info("Finished. %s new rows in %s", f"{total:,}", out_dir)
    if failed:
        log.error("%d month(s) failed and will be retried on the next run: %s", len(failed), ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
