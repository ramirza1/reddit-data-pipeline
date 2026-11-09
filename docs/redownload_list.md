# Re-download list: per-subreddit torrent

Written 2026-11-08, after the first download (3 Nov) was lost (see `action_log.md`).
Generated from `config/subreddits.csv`.

Torrent: Watchful1 per-subreddit dumps, 2005-06 to 2025-12
`magnet:?xt=urn:btih:3e3f64dee22dc304cdd2546254ca1f8e8ae542b4`
(No longer maintained by Watchful1, so download it before the 2022-2025 months.)

## Before adding the torrent

1. qBittorrent **Tools > Options > Advanced**: *Torrent content removing mode* = **Move files to trash (if possible)**.
2. **Tools > Options > Downloads**: tick **Keep unselected files in ".unwanted" folder**.
3. Delete `E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12` if it exists, so the download starts clean.

## Adding it

1. **File > Add Torrent Link**, paste the magnet, wait for the file list.
2. **Torrent management mode: Manual**. **Save at:** `E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12`.
3. Untick everything (untick the top folder).
4. For each row below, type the name **with the trailing underscore** in the filter box and tick both files.
   The filter matches parts of names, so `politics_` also shows `moderatepolitics_`, `Conservative_` shows
   `askaconservative_`, and `Liberal_` shows `AskALiberal_`: tick only the exact name.
5. Check the total before pressing OK: about **66 GB** for the AI list, **92 GB** with the optional list.

## AI project subreddits (46, 66.0 GB)

The AI project starts at 2021-11, so this torrent supplies 2021-11 to 2025-12; 2026 comes from the monthly dumps.

| Done | Type in the filter box | Files to tick | GB | Group |
|---|---|---|---|---|
| [ ] | `politics_` | `politics_comments.zst`, `politics_submissions.zst` | 29.16 | General political |
| [ ] | `PoliticalDiscussion_` | `PoliticalDiscussion_comments.zst`, `PoliticalDiscussion_submissions.zst` | 1.40 | General political |
| [ ] | `NeutralPolitics_` | `NeutralPolitics_comments.zst`, `NeutralPolitics_submissions.zst` | 0.12 | General political |
| [ ] | `Conservative_` | `Conservative_comments.zst`, `Conservative_submissions.zst` | 2.86 | Partisan (right) |
| [ ] | `Republican_` | `Republican_comments.zst`, `Republican_submissions.zst` | 0.28 | Partisan (right) |
| [ ] | `democrats_` | `democrats_comments.zst`, `democrats_submissions.zst` | 0.43 | Partisan (left) |
| [ ] | `Liberal_` | `Liberal_comments.zst`, `Liberal_submissions.zst` | 0.10 | Partisan (left) |
| [ ] | `progressive_` | `progressive_comments.zst`, `progressive_submissions.zst` | 0.08 | Partisan (left) |
| [ ] | `LateStageCapitalism_` | `LateStageCapitalism_comments.zst`, `LateStageCapitalism_submissions.zst` | 0.97 | Ideological (left) |
| [ ] | `socialism_` | `socialism_comments.zst`, `socialism_submissions.zst` | 0.53 | Ideological (left) |
| [ ] | `antiwork_` | `antiwork_comments.zst`, `antiwork_submissions.zst` | 3.96 | Ideological / labor |
| [ ] | `Libertarian_` | `Libertarian_comments.zst`, `Libertarian_submissions.zst` | 2.17 | Ideological (right) |
| [ ] | `AskConservatives_` | `AskConservatives_comments.zst`, `AskConservatives_submissions.zst` | 0.76 | Cross-partisan Q&A (right answers) |
| [ ] | `AskALiberal_` | `AskALiberal_comments.zst`, `AskALiberal_submissions.zst` | 0.91 | Cross-partisan Q&A (left answers) |
| [ ] | `technology_` | `technology_comments.zst`, `technology_submissions.zst` | 5.22 | Tech topical |
| [ ] | `Futurology_` | `Futurology_comments.zst`, `Futurology_submissions.zst` | 2.00 | Tech topical |
| [ ] | `ChatGPT_` | `ChatGPT_comments.zst`, `ChatGPT_submissions.zst` | 1.30 | AI topical |
| [ ] | `artificial_` | `artificial_comments.zst`, `artificial_submissions.zst` | 0.13 | AI topical |
| [ ] | `singularity_` | `singularity_comments.zst`, `singularity_submissions.zst` | 0.64 | AI topical |
| [ ] | `OpenAI_` | `OpenAI_comments.zst`, `OpenAI_submissions.zst` | 0.25 | AI topical |
| [ ] | `ClaudeAI_` | `ClaudeAI_comments.zst`, `ClaudeAI_submissions.zst` | 0.13 | AI topical |
| [ ] | `cscareerquestions_` | `cscareerquestions_comments.zst`, `cscareerquestions_submissions.zst` | 1.33 | Careers |
| [ ] | `jobs_` | `jobs_comments.zst`, `jobs_submissions.zst` | 1.29 | Careers |
| [ ] | `GradSchool_` | `GradSchool_comments.zst`, `GradSchool_submissions.zst` | 0.26 | Academia |
| [ ] | `DigitalArt_` | `DigitalArt_comments.zst`, `DigitalArt_submissions.zst` | 0.27 | Creative work |
| [ ] | `writing_` | `writing_comments.zst`, `writing_submissions.zst` | 1.37 | Creative work |
| [ ] | `Virginia_` | `Virginia_comments.zst`, `Virginia_submissions.zst` | 0.25 | Local (state) |
| [ ] | `nova_` | `nova_comments.zst`, `nova_submissions.zst` | 0.58 | Local (region) |
| [ ] | `Ohio_` | `Ohio_comments.zst`, `Ohio_submissions.zst` | 0.53 | Local (state) |
| [ ] | `Columbus_` | `Columbus_comments.zst`, `Columbus_submissions.zst` | 0.62 | Local (city) |
| [ ] | `wisconsin_` | `wisconsin_comments.zst`, `wisconsin_submissions.zst` | 0.39 | Local (state) |
| [ ] | `texas_` | `texas_comments.zst`, `texas_submissions.zst` | 0.82 | Local (state) |
| [ ] | `arizona_` | `arizona_comments.zst`, `arizona_submissions.zst` | 0.14 | Local (state) |
| [ ] | `phoenix_` | `phoenix_comments.zst`, `phoenix_submissions.zst` | 0.42 | Local (city) |
| [ ] | `Georgia_` | `Georgia_comments.zst`, `Georgia_submissions.zst` | 0.21 | Local (state) |
| [ ] | `Atlanta_` | `Atlanta_comments.zst`, `Atlanta_submissions.zst` | 0.47 | Local (city) |
| [ ] | `Pennsylvania_` | `Pennsylvania_comments.zst`, `Pennsylvania_submissions.zst` | 0.33 | Local (state) |
| [ ] | `philadelphia_` | `philadelphia_comments.zst`, `philadelphia_submissions.zst` | 0.69 | Local (city) |
| [ ] | `aiwars_` | `aiwars_comments.zst`, `aiwars_submissions.zst` | 0.36 | AI debate |
| [ ] | `antiai_` | `antiai_comments.zst`, `antiai_submissions.zst` | 0.13 | AI debate |
| [ ] | `ArtistLounge_` | `ArtistLounge_comments.zst`, `ArtistLounge_submissions.zst` | 0.27 | Creative work |
| [ ] | `CapitalismVSocialism_` | `CapitalismVSocialism_comments.zst`, `CapitalismVSocialism_submissions.zst` | 0.85 | Ideological debate |
| [ ] | `TexasPolitics_` | `TexasPolitics_comments.zst`, `TexasPolitics_submissions.zst` | 0.12 | Local political (state) |
| [ ] | `philly_` | `philly_comments.zst`, `philly_submissions.zst` | 0.11 | Local (city) |
| [ ] | `askaconservative_` | `askaconservative_comments.zst`, `askaconservative_submissions.zst` | 0.09 | Cross-partisan Q&A (right answers) |
| [ ] | `moderatepolitics_` | `moderatepolitics_comments.zst`, `moderatepolitics_submissions.zst` | 0.75 | General political |

## Optional: the other subreddits you had (7, 26.4 GB)

r/changemyview's Parquet (2013-01 to 2026-10) survived on C: and is backed up to `E:\RedditArchive\derived_backup`,
so its raw files are only needed to rebuild that Parquet from scratch.

| Done | Type in the filter box | Files to tick | GB | Group |
|---|---|---|---|---|
| [ ] | `changemyview_` | `changemyview_comments.zst`, `changemyview_submissions.zst` | 4.32 | Deliberative forum |
| [ ] | `DeltaLog_` | `DeltaLog_comments.zst`, `DeltaLog_submissions.zst` | 0.02 | Deltabot log |
| [ ] | `fuckcars_` | `fuckcars_comments.zst`, `fuckcars_submissions.zst` | 0.61 | Lifestyle-political |
| [ ] | `DisasterUpdate_` | `DisasterUpdate_comments.zst`, `DisasterUpdate_submissions.zst` | 0.01 | News (events) |
| [ ] | `news_` | `news_comments.zst`, `news_submissions.zst` | 12.84 | General news |
| [ ] | `unpopularopinion_` | `unpopularopinion_comments.zst`, `unpopularopinion_submissions.zst` | 7.35 | Opinion forum (comparator) |
| [ ] | `TrueUnpopularOpinion_` | `TrueUnpopularOpinion_comments.zst`, `TrueUnpopularOpinion_submissions.zst` | 1.24 | Opinion forum (comparator) |

## Recommended: r/AskReddit (101.2 GB)

The CMV-P comparator (2013 onwards), and the forum that grew ~60% in 2026 while debate forums shrank. It was skipped
in November only for lack of space on C:. The 8 TB drive removes that, and this torrent is no longer maintained, so
take it now. After 2021 it could also come from the monthly dumps, but 2013-2021 could not.

| Done | Type in the filter box | Files to tick | GB | Group |
|---|---|---|---|---|
| [ ] | `AskReddit_` | `AskReddit_comments.zst`, `AskReddit_submissions.zst` | 101.22 | General (comparator) |

Tip: right-click the two AskReddit files > **Priority > Low**, so the smaller subreddits finish first.
Total with everything ticked: about **193 GB**.

## After it finishes

1. `python scripts\07_inventory_raw.py` (every row above should be complete and readable).
2. Lock the files: `attrib +R "E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12\*.zst" /S`
3. Right-click the torrent > **Stop**. Do **not** remove it.

## If the torrent has no seeders

Every AI subreddit can be cut out of the whole-Reddit monthly dumps with `03_extract_monthly_dumps.py`.
That needs 2021-11 and 2021-12 ticked in the Arctic Shift bundle as well as 2022-2025. Slower, but complete.
