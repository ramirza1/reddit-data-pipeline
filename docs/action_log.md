# Action log

What was run, when, and what came out of it. Newest entries at the bottom of each day.
Times are US Eastern. Add a line whenever you download, extract, convert or check data,
so anyone (including future you) can tell how each file came to be.

| Date | Time | Action | Command / details | Result |
|---|---|---|---|---|
| 2026-11-03 | evening | Created the pipeline repo, plan spreadsheet and plan doc | scripts 00-06, `config/subreddits.csv` | Tests pass on synthetic data |
| 2026-11-03 | 21:55 | Tried to open the Watchful1 per-subreddit torrent pages | academictorrents.com/details/3e3f64de... and /1614740a... | Both pages error; `.torrent` download link returns 404 |
| 2026-11-03 | 22:13 | Added the torrents by magnet link in qBittorrent | infohash `3e3f64dee22dc304cdd2546254ca1f8e8ae542b4` (2005-06 to 2025-12) | File list retrieved from peers: 79,955 files, 3.97 TB. 2024-12 version removed |
| 2026-11-03 | 22:19 | Downloaded r/changemyview 2005-2025 | `changemyview_comments.zst` (3.89 GiB), `changemyview_submissions.zst` (136.8 MiB) | Complete (100%) |
| 2026-11-03 | 22:20 | Torrent sizes for the plan | `01_torrent_file_sizes.py CMV.torrent` | All 48 planned subreddits present; 190.8 GB in total |
| 2026-11-03 | 22:36 | Checked r/CMV | `04_check_data.py changemyview` | 345,098 posts, 18,644,355 comments, 2013-01 to 2025-12, no gaps; collection break 2023-06 (see `data_checks/changemyview.md`) |
| 2026-11-03 | 22:39-23:37 | API pull, r/CMV 2026-09 | `02_download_arcticshift_api.py changemyview --start 2026-09 --end 2026-09` | 1,659 posts, 114,371 comments; ~1 hour; frequent HTTP 422 retries |
| 2026-11-03 | 23:09-23:40 | Downloaded the other planned subreddits from the torrent | qBittorrent, all except r/AskReddit, plus extras | 89.75 GiB in total |
| 2026-11-03 | 23:42 | Ordered external drive | Seagate Expansion Desktop 8TB (STNP8000400), $279.99 | For the whole-Reddit archive |
| 2026-11-03 | 23:51 | Checked API completeness and the 2026 decline | Arctic Shift `time_series` counts, r/CMV and comparison subreddits | 2026-09 API pull = 99.8% of Arctic Shift's count. Political and debate forums down 21-75% Sep 2025 to Sep 2026; non-political controls flat; r/AskReddit +60% |
| 2026-11-04 | 00:05 | Inventory of torrent downloads | `07_inventory_raw.py CMV.torrent` | All planned subreddits complete and readable except r/AskReddit (skipped). Extras ticked on purpose: AskALiberal, CapitalismVSocialism, AskConservatives, TexasPolitics, philly, askaconservative (added to plan). ~30 other names are torrent fragments (no usable data), incl. r/Portland |
| 2026-11-04 | 00:05-00:24 | Convert r/CMV to Parquet | `05_convert_to_parquet.py changemyview` | 346,757 posts (345,098 torrent + 1,659 API 2026-09); 18,758,726 comments (18,644,355 + 114,371); comments took 19 min. Output in `RedditArchive/derived/changemyview/` |
| 2026-11-04 | 00:26 | Thread-count check (archived vs Reddit's num_comments) | `08_check_thread_counts.py changemyview` | Coverage 1.02-1.04 (2023-11 to 2025-12) and 1.02 for 2026-09 API: archive complete; 2026 decline confirmed by Reddit's own counts |
| 2026-11-04 | 00:40 | Pushed repo to private GitHub | `git push -u origin main` | ramirza1/reddit-data-pipeline (private); reviewed: 20 files, no data, tests pass |
| 2026-11-04 | 01:04 | Removed-comments check | `09_check_removed_comments.py changemyview` | From 2023-11, ~2/3 of Rule 2-removed comments have readable text (all `_meta`-flagged ones do); before 2023 under 7%. See `data_checks/changemyview.md` |
| 2026-11-04 | 00:42-~10:00 | API pull, r/CMV 2026-01 to 2026-10 | `02_download_arcticshift_api.py changemyview --start 2026-01 --end 2026-10` | Complete: 21,859 posts, 1,379,849 comments (2026-01 to 2026-10) |
| 2026-11-04 | evening | Parquet rebuild, r/CMV | `05_convert_to_parquet.py changemyview` | 20.02M comments in total (2013-01 to 2026-10). PC ran hot and slow afterwards |
| 2026-11-04 | 21:30 | Checks on the full r/CMV dataset | `08_check_thread_counts.py changemyview --start-year 2025`; `09_check_removed_comments.py changemyview` | 2026 coverage 1.03 a month (complete); 2026 removed comments readable as in 2024-25 |
| 2026-11-08 | 19:45 | 8 TB external drive (Seagate Expansion Desktop) connected | - | Recognised after switching USB port. Next: copy RedditArchive across, point `raw_root` at it, start whole-Reddit downloads (2026 months first) |
| 2026-11-08 | 19:48-19:49 | qBittorrent restarted and restored the old per-subreddit torrent, which was then removed (files kept) | qBittorrent | On restore it moved every downloaded file into a hidden `.unwanted` folder and left 79,794 empty placeholders. Looked lost at first; nothing was deleted |
| 2026-11-08 | 19:57-20:10 | Whole-Reddit 2026-01 to 2026-09 torrents added | qBittorrent, saving to `E:\RedditArchive\staging_monthly_dumps` | In progress |
| 2026-11-08 | 20:40 | Copied useful folders to the drive; backed up r/CMV Parquet | `robocopy` (API data, logs, metadata, torrents); `derived` to `E:\RedditArchive\derived_backup` | |
| 2026-11-08 | 21:05 | Found the downloads in the hidden `.unwanted` folder | `Get-ChildItem ... -Force` | C: free space (102 GB) had shown the files still existed |
| 2026-11-08 to 11-09 | 21:41-01:27 | Copied the per-subreddit files to the drive | `robocopy <...>\.unwanted E:\...\subreddits25 *.zst /MIN:1 /A-:H` | 106 files, 86.07 GB, 0 failed: all 53 planned subreddits except r/AskReddit. C: copy kept until the downloads finish |
| 2026-11-08 | | Safeguards | qBittorrent: removing mode = move to trash; finished torrents are stopped, never removed; finished files locked with `attrib +R` | |
| | | Inventory and lock the copied files | `07_inventory_raw.py CMV.torrent`; `attrib +R` | |
| 2026-11-12 | 00:12 | Status check before the full run | `10_status.py` | 53 of 54 subreddits on E: (no r/AskReddit); 2026-01 to 2026-09 dumps complete (sizes match Academic Torrents) |
| 2026-11-12 | 00:12-00:30 | First attempt at the overnight run | `05 --plan --projects AI` and `03 --all-months` | Stopped: drive disconnected when the laptop was tilted. Half-built `derived\politics` and `arcticshift_monthly_extracts\2026-01` deleted |
| 2026-11-12 | overnight | Extracted the 54 planned subreddits from every 2026 month | `03_extract_monthly_dumps.py --all-months` | 2026-01 to 2026-09 done |
| 2026-11-12 | overnight | Parquet for the 46 AI subreddits, 2021-11 to 2025-12 | `05_convert_to_parquet.py --plan --projects AI` | All 46 ok. 180.7M rows; r/politics 48.8M (65 min), antiwork 23.1M, technology 14.6M |
| 2026-11-12 | morning | Added 2026 (Jan-Sep) to the AI subreddits | `05_convert_to_parquet.py --plan --projects AI --years 2026` | All 46 ok. 28.1M rows; r/politics 7.2M |
| 2026-11-13 to 11-14 | | Whole-Reddit 2025 monthly dumps (for user histories) | 12 Arctic Shift monthly torrents into `staging_monthly_dumps` | All 12 complete; sizes match Academic Torrents. 2025-12 needed a recheck after a USB timeout (laptop power saving). Not extracted: the per-subreddit torrent covers 2025 |
| 2026-11-14 | | October 2026 released and downloaded | Arctic Shift monthly torrent | RC 59.6 GB, RS 19.7 GB |
| 2026-11-14 to 11-15 | ~22:10-01:30 | Added October 2026 to the AI subreddits; locked the monthly dumps | `03_extract_monthly_dumps.py --all-months`; `05_convert_to_parquet.py --plan --projects AI --years 2026`; `attrib +R ...\staging_monthly_dumps\*.zst /S` | AI Parquet now runs 2021-11 to 2026-10 |
| | | November 2026 (midterms), expected ~10-16 Dec | download, then the same three commands | |
| | | Parquet for the rest of the plan | `05_convert_to_parquet.py --plan` | |
| | | Download r/AskReddit | per-subreddit torrent, steps in `docs/redownload_list.md` | |
| | | (Optional) API pull, r/CMV 2026-11 (after the month ends) | `02_download_arcticshift_api.py changemyview --start 2026-11 --end 2026-11` | |
| | | Rebuild 2026 Parquet | `05_convert_to_parquet.py changemyview --years 2026` | |
