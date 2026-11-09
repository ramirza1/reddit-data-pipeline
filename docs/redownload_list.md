# Download list: per-subreddit torrent (r/AskReddit only)

Updated 2026-11-09. The first download (3 Nov) was **not** lost: qBittorrent moved it into a hidden
`.unwanted` folder on 8 Nov, and it has been copied to the drive (see `action_log.md`). All 53 planned
subreddits except r/AskReddit are on `E:` (106 files, 86.07 GB). Only r/AskReddit is still to download.

Torrent: Watchful1 per-subreddit dumps, 2005-06 to 2025-12
`magnet:?xt=urn:btih:3e3f64dee22dc304cdd2546254ca1f8e8ae542b4`
(No longer maintained by Watchful1, so do this before the 2022-2025 months.)

## Why r/AskReddit (101.2 GB)

The CMV-P comparator (2013 onwards), and the forum that grew ~60% in 2026 while debate forums shrank.
Skipped in November only for lack of space on C:. Its 2013-2021 data exists only in this torrent.

## Before adding the torrent

1. qBittorrent **Tools > Options > Advanced**: *Torrent content removing mode* = **Move files to trash (if possible)**.
2. **Tools > Options > Downloads**: tick **Keep unselected files in ".unwanted" folder** (the hidden folder is
   where the first download ended up; with this ticked, unselected placeholders go there instead of mixing in).

## Adding it

1. **File > Add Torrent Link**, paste the magnet, wait for the file list.
2. **Torrent management mode: Manual**. **Save at:** `E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12`.
3. Untick everything (untick the top folder).
4. Type `AskReddit_` in the filter box and tick `AskReddit_comments.zst` and `AskReddit_submissions.zst`
   (the filter matches parts of names: tick only the exact two).
5. The total should read about **101 GB** before you press OK.

qBittorrent will check the 106 files already in that folder against the torrent; they are unticked, so it
leaves them alone. Lock them first anyway (step 2 below) so nothing can move or delete them.

## After it finishes

1. `python scripts\07_inventory_raw.py CMV.torrent` (every planned subreddit complete and readable).
2. Lock the files: `attrib +R "E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12\*.zst" /S`
3. Right-click the torrent > **Stop**. Do **not** remove it.

## If the torrent has no seeders

r/AskReddit from 2022 can be cut out of the whole-Reddit monthly dumps with `03_extract_monthly_dumps.py`;
2013-2021 would have to come from CIND's 2005-2022 copy.
