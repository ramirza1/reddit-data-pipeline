"""End-to-end test of the pipeline on synthetic data (no internet needed).

    python tests/run_tests.py

Builds fake monthly dumps, a fake Watchful1 file, a fake .torrent and a fake
Arctic Shift API server, then runs every script against them and checks the output.
"""
from __future__ import annotations
import csv

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from reddit_io import ZstLineWriter, iter_records  # noqa: E402

random.seed(1)
T_2025_06 = 1748736000  # 2025-06-01 UTC
T_2026_01 = 1767225600  # 2026-01-01 UTC
T_2026_02 = 1769904000  # 2026-02-01 UTC


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        raise SystemExit(f"FAILED: {args}")
    return r.stdout


def make_comment(i, sub, ts, link):
    return {"id": f"c{i}", "subreddit": sub, "author": random.choice(["a", "b", "DeltaBot", "[deleted]"]),
            "body": random.choice(["text", "[removed]", "[deleted]"]), "created_utc": ts,
            "link_id": f"t3_{link}", "parent_id": f"t3_{link}", "score": 3, "edited": False,
            "_meta": {"removal_type": "removed", "was_deleted_later": True}}


def make_post(i, sub, ts, crosspost_from=None):
    p = {"id": f"p{i}", "subreddit": sub, "author": "op", "title": "CMV: x", "selftext": "because",
         "created_utc": ts, "num_comments": 10, "score": 10, "edited": 1767300000, "retrieved_on": ts + 5,
         "_meta": {"retrieved_2nd_on": ts + 36 * 3600}}
    if crosspost_from:
        p["crosspost_parent_list"] = [{"subreddit": crosspost_from, "id": "zz"}]
    return p


def main():
    tmp = Path(tempfile.mkdtemp())
    raw, derived = tmp / "raw", tmp / "derived"
    cfg = tmp / "paths.yaml"
    cfg.write_text(f"raw_root: '{raw.as_posix()}'\nderived_root: '{derived.as_posix()}'\n"
                   f"projects_root: '{(tmp / 'proj').as_posix()}'\napi_contact: ''\n")

    # 00 folders
    run("scripts/00_setup_folders.py", "--config", cfg, "--project", "CMV Persuasion")
    assert (raw / "watchful1_subreddits_2005-06_to_2025-12").is_dir()
    assert (tmp / "proj" / "CMV Persuasion" / ".gitignore").exists()
    print("00 setup folders: ok")

    # Fake monthly dump for 2026-01 with three subreddits + a crosspost trap
    stage = raw / "staging_monthly_dumps"
    with ZstLineWriter(stage / "RS_2026-01.zst") as w:
        for i in range(300):
            sub = ["changemyview", "politics", "aww"][i % 3]
            w.write_record(make_post(i, sub, T_2026_01 + i * 60))
        # A post in r/aww that crossposts FROM changemyview must NOT be extracted
        w.write_record(make_post(999, "aww", T_2026_01 + 5, crosspost_from="changemyview"))
    # Comments sit in a torrent-style subfolder: 03 --month must still find them
    with ZstLineWriter(stage / "reddit" / "comments" / "RC_2026-01.zst") as w:
        for i in range(3000):
            sub = ["ChangeMyView", "politics", "aww"][i % 3]  # mixed case on purpose
            w.write_record(make_comment(i, sub, T_2026_01 + i * 10, f"p{i % 300}"))

    # 03 extract
    out = run("scripts/03_extract_monthly_dumps.py", "--month", "2026-01", "--subreddits", "changemyview", "politics",
              "--config", cfg)
    ex = raw / "arcticshift_monthly_extracts" / "2026-01"
    cmv_posts = list(iter_records(ex / "changemyview_submissions.zst"))
    cmv_comments = list(iter_records(ex / "changemyview_comments.zst"))
    assert len(cmv_posts) == 100, len(cmv_posts)
    assert all(p["subreddit"] == "changemyview" for p in cmv_posts), "crosspost leaked in"
    assert len(cmv_comments) == 1000, len(cmv_comments)
    assert not (ex / "aww_comments.zst").exists()
    out = run("scripts/03_extract_monthly_dumps.py", "--months", "2026-01", "2026-05", "--subreddits", "changemyview",
              "--config", cfg)
    assert "Already extracted" in out and "No RC_/RS_2026-05.zst" in out, out
    with ZstLineWriter(stage / "reddit" / "comments" / "RC_2025-03.zst") as w:   # a 2025 dump kept for histories
        w.write_record(make_comment(1, "changemyview", 1741000000, "p1"))
    out = run("scripts/03_extract_monthly_dumps.py", "--all-months", "--subreddits", "changemyview", "--config", cfg)
    assert "Skipping 1 month(s) up to 2025-12" in out and not (raw / "arcticshift_monthly_extracts" / "2025-03").exists(), out
    # --add-new: politics added after 2026-01 was extracted for changemyview only
    out = run("scripts/03_extract_monthly_dumps.py", "--month", "2026-01", "--subreddits", "changemyview",
              "--redo", "--config", cfg)
    cmv_mtime = (ex / "changemyview_comments.zst").stat().st_mtime
    out = run("scripts/03_extract_monthly_dumps.py", "--month", "2026-01", "--subreddits", "changemyview", "politics",
              "--add-new", "--config", cfg)
    assert "Adding 1 new subreddit(s): politics" in out, out
    assert (ex / "changemyview_comments.zst").stat().st_mtime == cmv_mtime, "existing file was rewritten"
    assert len(list(iter_records(ex / "politics_comments.zst"))) == 1000
    with open(ex / "_summary.csv", encoding="utf-8") as fh:
        rows = {r["subreddit"]: r for r in csv.DictReader(fh)}
    assert set(rows) == {"changemyview", "politics"} and rows["changemyview"]["comments"] == "1000", rows
    out = run("scripts/03_extract_monthly_dumps.py", "--month", "2026-01", "--subreddits", "changemyview", "politics",
              "--add-new", "--config", cfg)
    assert "All subreddits already extracted" in out, out
    print("03 extract monthly dumps: ok (case-insensitive match, crosspost trap avoided, skips done months, --add-new)")

    # Fake Watchful1 full-history file (2025-06 .. 2026-01: the Jan-2026 rows must be ignored later)
    wdir = raw / "watchful1_subreddits_2005-06_to_2025-12" / "subreddits25"
    with ZstLineWriter(wdir / "changemyview_submissions.zst") as w:
        for i in range(50):
            w.write_record(make_post(5000 + i, "changemyview", T_2025_06 + i * 86400 * 4))
        w.write_record(make_post(6000, "changemyview", T_2026_01 + 100))  # overlaps extract month
    with ZstLineWriter(wdir / "changemyview_comments.zst") as w:
        for i in range(500):
            rec = make_comment(5000 + i, "changemyview", T_2025_06 + i * 3600, f"p{5000 + i % 50}")
            rec["created_utc"] = str(rec["created_utc"])  # old dumps sometimes store strings
            w.write_record(rec)

    # Fake API server for 2026-02, with a rate-limit hiccup and a timestamp tie at a page edge
    items = [make_comment(9000 + i, "changemyview", T_2026_02 + (i // 3) * 5, "p1") for i in range(2500)]
    state = {"calls": 0, "inclusive": False}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            state["calls"] += 1
            if state["calls"] == 2:
                self.send_response(429)
                self.send_header("X-RateLimit-Reset", "0")
                self.end_headers()
                return
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            src = items if "comments" in self.path else []
            after, before = int(q["after"]), int(q["before"])
            lo_ok = (lambda t: t >= after) if state["inclusive"] else (lambda t: t > after)
            sel = [d for d in src if lo_ok(d["created_utc"]) and d["created_utc"] < before][:1000]
            body = json.dumps({"data": sel}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    api_dir = raw / "arcticshift_api" / "changemyview"
    import importlib
    dl = importlib.import_module("02_download_arcticshift_api")
    dl.PAUSE = 0
    dl.REPORT_EVERY = 0
    import logging
    logging.basicConfig(level=logging.WARNING)
    client = dl.Client(f"http://127.0.0.1:{srv.server_port}")
    n = dl.download_month(client, "changemyview", "comments", "2026-02", api_dir)
    got = list(iter_records(api_dir / "changemyview_comments_2026-02.zst"))
    assert n == 2500 and len({g["id"] for g in got}) == 2500, (n, len(got))
    assert dl.download_month(client, "changemyview", "comments", "2026-02", api_dir) == -1  # resumable
    # Same again if the API treats 'after' as inclusive
    state["inclusive"] = True
    alt = tmp / "api_inclusive"
    n2 = dl.download_month(client, "changemyview", "comments", "2026-02", alt)
    got2 = list(iter_records(alt / "changemyview_comments_2026-02.zst"))
    assert n2 == 2500 and len({g["id"] for g in got2}) == 2500, (n2, len(got2))
    srv.shutdown()
    print("02 API download: ok (pagination with ties, 429 retry, resume)")

    # 01 torrent sizes: build a fake .torrent
    def benc(x):
        if isinstance(x, int):
            return b"i%de" % x
        if isinstance(x, bytes):
            return b"%d:%s" % (len(x), x)
        if isinstance(x, str):
            return benc(x.encode())
        if isinstance(x, list):
            return b"l" + b"".join(benc(i) for i in x) + b"e"
        if isinstance(x, dict):
            return b"d" + b"".join(benc(k) + benc(v) for k, v in sorted(x.items())) + b"e"
    files = [{"path": ["subreddits25", "changemyview_comments.zst"], "length": 1_900_000_000},
             {"path": ["subreddits25", "changemyview_submissions.zst"], "length": 210_000_000},
             {"path": ["subreddits25", "politics_comments.zst"], "length": 48_000_000_000}]
    tor = tmp / "test.torrent"
    tor.write_bytes(benc({"info": {"name": "reddit", "files": files, "piece length": 1, "pieces": b""}}))
    out = run("scripts/01_torrent_file_sizes.py", tor, "--out", tmp / "sizes.csv")
    assert "changemyview" in (tmp / "sizes.csv").read_text() and "Not in this torrent" in out
    print("01 torrent sizes: ok")

    # 04 checks
    out = run("scripts/04_check_data.py", "changemyview", "--config", cfg)
    assert "watchful1" in out and "monthly_extract" in out and "api" in out
    print("04 check data: ok")

    # 05 parquet: watchful1 Jan-2026 row must be dropped in favour of the extract
    run("scripts/05_convert_to_parquet.py", "changemyview", "--config", cfg)
    import pyarrow.dataset as ds
    posts = ds.dataset(derived / "changemyview" / "submissions", format="parquet", partitioning="hive").to_table()
    comments = ds.dataset(derived / "changemyview" / "comments", format="parquet", partitioning="hive").to_table()
    assert posts.num_rows == 150, posts.num_rows             # 50 watchful1 + 100 extract (overlap dropped)
    assert comments.num_rows == 500 + 1000 + 2500, comments.num_rows
    assert "p6000" not in posts.column("id").to_pylist()
    assert comments.schema.field("created_utc").type == "int64"
    print("05 convert to parquet: ok (no double counting, types fixed)")

    # 05 --years: add another API month for 2026, rebuild only 2026; 2025 must be untouched
    y2025 = sorted((derived / "changemyview" / "comments" / "year=2025").glob("*.parquet"))
    stamp = [f.stat().st_mtime_ns for f in y2025]
    with ZstLineWriter(api_dir / "changemyview_comments_2026-03.zst") as w:
        for i in range(7):
            w.write_record(make_comment(20000 + i, "changemyview", 1772323200 + i * 60, "p1"))  # March 2026
    out = run("scripts/05_convert_to_parquet.py", "changemyview", "--config", cfg, "--years", "2026", "--kinds", "comments")
    assert "watchful1" not in out, "torrent file should not be read for --years 2026"
    comments = ds.dataset(derived / "changemyview" / "comments", format="parquet", partitioning="hive").to_table()
    assert comments.num_rows == 500 + 1000 + 2500 + 7, comments.num_rows
    assert [f.stat().st_mtime_ns for f in y2025] == stamp, "2025 files were rewritten"
    print("05 --years: ok (only the named year rebuilt, torrent file skipped)")

    # 05 --plan: per-row dates from the CSV, fast date filter that is safe for crossposts, skip-if-built
    T_2021_10, T_2022_01 = 1633046400, 1640995200
    with ZstLineWriter(wdir / "aitest_submissions.zst") as w:
        for i in range(40):
            w.write_record(make_post(7000 + i, "aitest", T_2021_10 + i * 86400))     # Oct-Nov 2021: 9 in range
        xin = make_post(7100, "aitest", T_2022_01)                                    # in range, parent old
        xin["crosspost_parent_list"] = [{"subreddit": "x", "id": "old", "created_utc": T_2021_10 - 999}]
        xin = {"crosspost_parent_list": xin.pop("crosspost_parent_list"), **xin}     # parent's stamp comes first
        w.write_record(xin)
        xout = make_post(7101, "aitest", T_2021_10 - 5)                               # out of range, parent new
        xout = {"crosspost_parent_list": [{"subreddit": "x", "id": "new", "created_utc": T_2022_01}], **xout}
        w.write_record(xout)
    with ZstLineWriter(wdir / "aitest_comments.zst") as w:
        for i in range(60):
            w.write_record(make_comment(7000 + i, "aitest", T_2021_10 + i * 86400, "p7000"))  # 29 in range
    plan_csv = tmp / "plan.csv"
    plan_csv.write_text("priority,subreddit,community_type,projects,analysis_start,analysis_end,in_torrent,torrent_gb_2005_2025\n"
                        "1,changemyview,x,CMV-P,2013-01-01,2026-11-30,yes,1\n"
                        "2,aitest,x,AI; BA,2021-11-01,2026-11-30,yes,1\n"
                        "2,nofiles,x,AI,2021-11-01,2026-11-30,yes,1\n")
    out = run("scripts/05_convert_to_parquet.py", "--plan", "--projects", "AI", "--subreddit-csv", plan_csv,
              "--config", cfg)
    assert "changemyview" not in out.split("Done:")[0], "project filter ignored"
    ap = ds.dataset(derived / "aitest" / "submissions", format="parquet", partitioning="hive").to_table()
    ids = set(ap.column("id").to_pylist())
    assert "p7100" in ids and "p7101" not in ids, "crosspost date filter wrong"
    assert ap.num_rows == 10, ap.num_rows                      # 9 from Nov 2021 + the in-range crosspost
    ac = ds.dataset(derived / "aitest" / "comments", format="parquet", partitioning="hive").to_table()
    assert ac.num_rows == 29, ac.num_rows
    assert "nofiles: no per-subreddit torrent file" in out, out
    out = run("scripts/05_convert_to_parquet.py", "--plan", "--projects", "AI", "--subreddit-csv", plan_csv,
              "--config", cfg)
    assert "aitest: already built" in out
    logs = sorted((raw / "logs").glob("parquet_plan_*.csv"))
    assert logs and "aitest" in logs[-1].read_text()
    print("05 --plan: ok (CSV dates, crosspost-safe fast filter, skips built subreddits, log written)")

    out = run("scripts/10_status.py", "--subreddit-csv", plan_csv, "--config", cfg)
    assert "2 of 3 planned subreddits have both files" in out and "2026-01" in out and "Missing or empty: nofiles" in out, out
    print("10 status: ok")

    # 07 inventory: torrent lists files; disk has changemyview (sizes differ -> "incomplete")
    tor2 = tmp / "w.torrent"
    wfiles = [{"path": ["subreddits25", p.name], "length": p.stat().st_size} for p in wdir.glob("*.zst")]
    wfiles.append({"path": ["subreddits25", "politics_comments.zst"], "length": 5})
    tor2.write_bytes(benc({"info": {"name": "reddit", "files": wfiles, "piece length": 1, "pieces": b""}}))
    out = run("scripts/07_inventory_raw.py", tor2, "--folder", raw / "watchful1_subreddits_2005-06_to_2025-12",
              "--out", tmp / "inv.csv")
    inv = (tmp / "inv.csv").read_text()
    assert "complete" in inv and "2025-06-01" in inv and "changemyview" in out
    print("07 inventory: ok")

    # 08 thread counts on the Parquet output
    out = run("scripts/08_check_thread_counts.py", "changemyview", "--config", cfg, "--start-year", "2025")
    assert "coverage" in out and (raw / "logs" / "checks" / "changemyview_thread_counts.csv").exists()
    print("08 thread counts: ok")

    # 09 removed comments
    out = run("scripts/09_check_removed_comments.py", "changemyview", "--config", cfg)
    assert "Route 1" in out and "Route 2" in out
    print("09 removed comments: ok")

    # 06 manifest
    out = run("scripts/06_build_manifest.py", "--config", cfg, "--sha256")
    assert (raw / "MANIFEST.csv").read_text().count("\n") >= 6
    print("06 manifest: ok")

    shutil.rmtree(tmp)
    print("\nAll tests passed.")


if __name__ == "__main__":
    main()
