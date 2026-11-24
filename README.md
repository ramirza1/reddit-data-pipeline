# Reddit data pipeline

Downloads, checks and converts the Reddit data used by four projects (CMV persuasion,
CMV moderation, the AI backlash, borrowed animus). The plan (which subreddits, which dates,
how much space) is in `Reddit_Data_Download_Plan.xlsx`, kept in this folder on OneDrive but not on
GitHub; the scripts read the same list from `config/subreddits.csv`.

## Where things live

| Place | Holds | In Git? |
|---|---|---|
| External drive (`raw_root`) | Raw `.zst` files exactly as downloaded, plus large Parquet files in `derived/` | No |
| OneDrive (`projects_root`) | This repo, and one folder/repo per study with code, docs, outputs and small processed samples | Code and docs only |
| GitHub | Everything in the OneDrive folders except data | Yes |

Raw data never goes on GitHub: it's too large, and redistributing Reddit content raises
terms-of-use issues. `.gitignore` blocks `.zst`, `.parquet` and `config/paths.yaml`.

Drive layout (created by `00_setup_folders.py`):

```
RedditArchive/
  torrents/                                   .torrent files (what was fetched)
  watchful1_subreddits_2005-06_to_2025-12/    per-subreddit full history, untouched
  arcticshift_monthly_extracts/2026-01/       per-subreddit files cut from monthly dumps
  arcticshift_api/<subreddit>/                API pulls (pilot, fallback)
  staging_monthly_dumps/                      whole-Reddit RC_/RS_ files while extracting
  subreddit_metadata/                         rules, wikis
  derived/<subreddit>/<kind>/year=YYYY/       Parquet (rebuildable)
  logs/
  MANIFEST.csv                                every file, size, SHA-256
```

## Setup (Windows, PowerShell)

The virtual environment is `.venv` in this folder (ignored by Git). VS Code activates it
automatically when you open the folder and a terminal. OneDrive will sync it too; if that ever
slows things down, recreate it outside OneDrive (e.g. `C:\Users\rmirza\venvs\reddit-data-pipeline`).

```powershell
cd "C:\Users\rmirza\Documents\OneDrive\Documents\Work, Research, Articles and Blog Posts\PhD\reddit-data-pipeline"
py -m venv .venv
.venv\Scripts\Activate.ps1          # VS Code does this for you
pip install -r requirements.txt
Copy-Item config\paths.example.yaml config\paths.yaml   # then edit raw_root etc.
python scripts\00_setup_folders.py
python tests\run_tests.py                               # checks everything works, no internet needed
```

Raw data currently lives in `C:\Users\rmirza\Documents\RedditArchive` (local, not synced). To move it to an
external drive later, copy the folder and change `raw_root` and `derived_root` in `paths.yaml`.

Install a torrent client too: [qBittorrent](https://www.qbittorrent.org) is free.

## The r/changemyview pilot

1. **Add the Watchful1 per-subreddit torrent (2005-06 to 2025-12) with its magnet link.** Its Academic Torrents
   page and `.torrent` link return errors (as of Nov 2026), but people are still sharing it. In qBittorrent,
   *File → Add Torrent Link*, paste the line below, untick **Start torrent**, and save to
   `RedditArchive\watchful1_subreddits_2005-06_to_2025-12`:
   ```
   magnet:?xt=urn:btih:3e3f64dee22dc304cdd2546254ca1f8e8ae542b4&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce&tr=https%3A%2F%2Facademictorrents.com%2Fannounce.php
   ```
   Once the file list appears (79,955 files, 3.97 TB), right-click → **Export .torrent** into
   `RedditArchive\torrents\` and check sizes:
   ```powershell
   python scripts\01_torrent_file_sizes.py "C:\Users\rmirza\Documents\RedditArchive\torrents\<file>.torrent"
   ```
2. **Download only the files you want.** Click the torrent, open the **Content** tab, press **Select None**, type the
   subreddit name in the filter box, tick its `_comments.zst` and `_submissions.zst`, then **Start**.
   **Never start it with everything selected:** that is 3.97 TB. r/changemyview is 4.06 GiB.
3. **Pull 2026 so far through the API** (no torrent needed; about an hour per month for r/CMV):
   ```powershell
   python scripts\02_download_arcticshift_api.py changemyview --start 2026-01 --end 2026-09
   ```
4. **Check the download and the data:**
   ```powershell
   python scripts\07_inventory_raw.py "C:\Users\rmirza\Documents\RedditArchive\torrents\<file>.torrent"
   python scripts\04_check_data.py changemyview
   ```
   Look for incomplete files, empty months, jumps around 2023, and the share of threads whose post is present.
5. **Convert to Parquet:**
   ```powershell
   python scripts\05_convert_to_parquet.py changemyview
   ```
   After the first full build, rebuild only the years whose raw files changed, e.g. after adding 2026 months:
   `python scripts\05_convert_to_parquet.py changemyview --years 2026` (a minute or two instead of ~20).
6. **Check collection against Reddit's own counts:**
   ```powershell
   python scripts\08_check_thread_counts.py changemyview
   ```
7. **Record what you have:** `python scripts\06_build_manifest.py --sha256`, and a line in `docs/action_log.md`.

## Then, for everything else

The data comes in two layers:

1. **Whole-Reddit archive** (needed for user histories). Every monthly file, kept untouched on the 8 TB
   drive (Seagate Expansion Desktop, ordered Nov 2026), about 4.6 TB to the 2026 midterms. Download in this order:
   - **2026-01 onwards**: one Arctic Shift torrent per month (60-80 GB each; the most at risk of disappearing)
   - **2025-01 to 2025-12**: one Arctic Shift torrent per month, like 2026 (about 51-58 GB each). Monthly
     torrents hold just two files, so qBittorrent never creates placeholders for months you didn't want.
   - **2022-01 to 2024-12**: the same monthly torrents, or tick months inside Arctic Shift's 2005-06 to
     2025-12 bundle (3.8 TB in all; infohash `3d426c47c767d40f82c7ef0f47c3acacedd2bf44`)

   2025 and earlier months are for user histories only: `03 --all-months` skips them, because the
   per-subreddit torrent already covers those years for the planned subreddits.

   Links for every month are in Arctic Shift's
   [download list](https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md).
   Save them all under `<raw_root>\staging_monthly_dumps\`; the torrent's own subfolders are fine.
   Check your internet plan's monthly data cap first. CIND already holds 2005-2022.

   **qBittorrent safeguards (learned the hard way, 2026-11-08):** set *Tools > Options > Advanced > Torrent
   content removing mode* to *Move files to trash*; when a torrent finishes, **Stop** it, never remove it; lock
   finished files with `attrib +R "E:\RedditArchive\*.zst" /S`. A restored torrent once moved the whole first
   per-subreddit download into a hidden `.unwanted` folder (found with `Get-ChildItem -Force`).
   r/AskReddit steps: `docs/redownload_list.md`.

   Moving to the external drive: pause qBittorrent, copy `RedditArchive` across with
   `robocopy C:\Users\rmirza\Documents\RedditArchive E:\RedditArchive /E /R:2 /W:5 /XD derived`, change `raw_root`
   in `config\paths.yaml`, then run `07_inventory_raw.py` to confirm.
2. **Per-subreddit working set.** Full histories (2005-2025) from the Watchful1 torrent, which is quick to
   read, plus each 2026 month cut out of the archive with
   `python scripts\03_extract_monthly_dumps.py --files <RC/RS files>`. Once a month's extract exists,
   it replaces the API files for that month automatically in step 5.

Parquet for every planned subreddit, each over its own `analysis_start`-`analysis_end` from `subreddits.csv`
(already-built ones are skipped, so it is safe to stop and rerun):
`python scripts\05_convert_to_parquet.py --plan --projects AI`, then once the 2026 months are extracted,
`python scripts\05_convert_to_parquet.py --plan --projects AI --years 2026`.

Keep everything, raw and Parquet, on the external drive (`derived_root: "E:/RedditArchive/derived"`).
Copy only the filtered working sets to the laptop at the processing stage.

October's dump should appear around 10-12 November, and November's (with the midterms)
around 10-12 December. December's is at risk from Reddit's 12 January API deadline.

Still to write: a user-history extractor (`03` filters by subreddit; user histories need the same pass
filtered by author).

## Scripts

| Script | Does |
|---|---|
| `00_setup_folders.py` | Creates the drive layout and a project folder skeleton |
| `01_torrent_file_sizes.py` | Lists file sizes inside a `.torrent` for the planned subreddits |
| `02_download_arcticshift_api.py` | Month-by-month API download, resumable, rate-limit aware |
| `03_extract_monthly_dumps.py` | Cuts planned subreddits out of whole-Reddit monthly dumps; `--all-months` does every downloaded month, skipping ones already done; add `--add-new` after adding subreddits to the CSV to extract just those into months already done |
| `04_check_data.py` | Rows per month by source, gaps, deletions, thread coverage |
| `05_convert_to_parquet.py` | One Parquet dataset per subreddit and kind, no double counting; `--plan` does every planned subreddit over its own dates; `--years` rebuilds only those years |
| `06_build_manifest.py` | Lists every raw file with size and SHA-256 |
| `07_inventory_raw.py` | Checks torrent downloads: complete, readable, in the plan or extra |
| `08_check_thread_counts.py` | Archived comments vs Reddit's own `num_comments`, by month (collection check) |
| `09_check_removed_comments.py` | Whether removed comments' text is readable, by year (`_meta` flags and moderator notices) |
| `10_status.py` | Read-only check of where everything is: torrent files, monthly dumps, extracts, Parquet, free space |
| `11_subreddit_metadata.py` | Subscribers, creation date and Arctic Shift's post and comment counts for every planned subreddit; flags names that don't exist. `--projects AI-new` for the new ones |
| `12_check_new_subreddits.py` | Before Parquet: torrent files present and finished, and rows per 2026 month in the monthly extracts, for newly planned subreddits (`--projects AI-new` by default) |
| `reddit_io.py` | Shared reading/writing helpers |

`docs/data_format.md` explains the fields, deleted/removed content, and the processing
each project needs. `docs/data_checks/` records what each subreddit's checks found.
`docs/action_log.md` records every download, extraction and check with its date: add a line each time.
`docs/research_notes.md` collects observations from the data worth following up.

## Citing the data

- Watchful1 (2026). Subreddit comments/submissions 2005-06 to 2025-12 [Data set]. Academic Torrents.
- RaiderBDev (2026). Reddit comments/submissions 2026-MM [Data set]. Academic Torrents.
- Arctic Shift: https://github.com/ArthurHeitmann/arctic_shift
