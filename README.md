# Reddit data pipeline

Downloads, checks and converts the Reddit data used by four projects (CMV persuasion,
CMV moderation, the AI backlash, borrowed animus). The plan (which subreddits, which dates,
how much space) is in `docs/Reddit_Data_Download_Plan.xlsx`; the scripts read the same
list from `config/subreddits.csv`.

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

```powershell
cd "C:\Users\rmirza\Documents\OneDrive\Documents\Work, Research, Articles and Blog Posts\PhD\Year 2\Reddit Data Pipeline"
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item config\paths.example.yaml config\paths.yaml   # then edit the drive letter
python scripts\00_setup_folders.py --project "CMV Persuasion"
python tests\run_tests.py                               # checks everything works, no internet needed
```

Install a torrent client too: [qBittorrent](https://www.qbittorrent.org) is free.

## The r/changemyview pilot

1. **Check sizes before downloading.** Save the `.torrent` file for the Watchful1
   per-subreddit dump (2005-06 to 2025-12) from
   [Academic Torrents](https://academictorrents.com/details/3e3f64dee22dc304cdd2546254ca1f8e8ae542b4)
   into `RedditArchive\torrents\`, then:
   ```powershell
   python scripts\01_torrent_file_sizes.py E:\RedditArchive\torrents\<file>.torrent
   ```
   Paste the sizes into the plan spreadsheet.
2. **Download the two r/CMV files.** In qBittorrent: add the torrent, choose
   `watchful1_subreddits_2005-06_to_2025-12` as the save folder, right-click the file
   list → *Select None*, filter for `changemyview`, tick its two files, OK.
3. **Pull 2026 so far through the API** (no torrent needed; a few hours):
   ```powershell
   python scripts\02_download_arcticshift_api.py changemyview --start 2026-01 --end 2026-09
   ```
4. **Check it:**
   ```powershell
   python scripts\04_check_data.py changemyview --start 2013-01-01
   ```
   Look for empty months, jumps around 2023, and the share of threads whose post is present.
5. **Convert to Parquet:**
   ```powershell
   python scripts\05_convert_to_parquet.py changemyview
   ```
6. **Record what you have:** `python scripts\06_build_manifest.py --sha256`

## Then, for everything else

- **2005-2025:** tick the plan's priority 1-2 subreddits in the same torrent.
- **2026:** for each month, download that month's Arctic Shift dump (68-80 GB) into
  `staging_monthly_dumps\`, run
  `python scripts\03_extract_monthly_dumps.py --month 2026-01`,
  check `_summary.csv`, then delete the dump or hand it to CIND. Expect 1-3 hours per
  month on a laptop. Once a month's dump is extracted, it replaces the API files for
  that month automatically in step 5.
- October's dump should appear around 10-12 November, and November's (with the midterms)
  around 10-12 December. December's is at risk from Reddit's 12 January API deadline.

## Scripts

| Script | Does |
|---|---|
| `00_setup_folders.py` | Creates the drive layout and a project folder skeleton |
| `01_torrent_file_sizes.py` | Lists file sizes inside a `.torrent` for the planned subreddits |
| `02_download_arcticshift_api.py` | Month-by-month API download, resumable, rate-limit aware |
| `03_extract_monthly_dumps.py` | Cuts planned subreddits out of whole-Reddit monthly dumps |
| `04_check_data.py` | Rows per month by source, gaps, deletions, thread coverage |
| `05_convert_to_parquet.py` | One Parquet dataset per subreddit and kind, no double counting |
| `06_build_manifest.py` | Lists every raw file with size and SHA-256 |
| `reddit_io.py` | Shared reading/writing helpers |

`docs/data_format.md` explains the fields, deleted/removed content, and the processing
each project needs.

## Citing the data

- Watchful1 (2026). Subreddit comments/submissions 2005-06 to 2025-12 [Data set]. Academic Torrents.
- RaiderBDev (2026). Reddit comments/submissions 2026-MM [Data set]. Academic Torrents.
- Arctic Shift: https://github.com/ArthurHeitmann/arctic_shift
