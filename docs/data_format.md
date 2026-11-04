# What the data looks like, and what processing it needs

## Files

Every raw file in this pipeline has the same format, whichever source it came from:

- **ndjson**: one JSON object per line, each object one post ("submission") or one comment.
- **zstandard compression** (`.zst`), with a long window. Decompressors must allow a
  2 GB window (`max_window_size=2**31` in Python; `zstd --long=31 -d` on the command line).
  `scripts/reddit_io.py` handles this.
- Comments and submissions are always in separate files: `*_comments.zst` / `RC_*.zst`
  and `*_submissions.zst` / `RS_*.zst`.

Work from the compressed files. Decompressed, a single 2026 month of comments runs to
several hundred GB.

| Source | File names | One file covers |
|---|---|---|
| Watchful1 per-subreddit torrent | `changemyview_comments.zst`, `changemyview_submissions.zst` | One subreddit, 2005-06 to 2025-12 |
| Arctic Shift monthly dumps | `RC_2026-01.zst`, `RS_2026-01.zst` | All of Reddit, one month |
| Our monthly extracts (`03`) | `arcticshift_monthly_extracts/2026-01/changemyview_comments.zst` | One subreddit, one month |
| Our API pulls (`02`) | `arcticshift_api/changemyview/changemyview_comments_2026-01.zst` | One subreddit, one month |

## Who collected what

- **Up to 2023-03**: collected by Pushshift. Arctic Shift re-processed these and filled
  gaps from other sources, through 2024-03.
- **2023-04 onward**: collected by Arctic Shift from Reddit's official API. Records are
  sorted by `created_utc`, keys are sorted, `body_html` is dropped, and `retrieved_on`
  is added.
- **2023-11 onward**: each item is fetched twice, about 36 hours apart. Scores and
  comment counts are taken from the second fetch, and an `_meta` object records what
  changed in between.

The switch of collector shows up as a sharp break in **June 2023**: in r/changemyview the
share of comments with a `[deleted]` author falls from about 10% to about 1% in one month,
because Pushshift captured comments later (after more were deleted) and Arctic Shift captures
them at posting. Expect the same in every subreddit. The ChatGPT cut-off (November 2022) is
before the break, but anything that depends on surviving authors or text will jump in June
2023. See `docs/data_checks/changemyview.md`.

## Key fields

Both posts and comments:

| Field | Meaning | Watch out for |
|---|---|---|
| `id` | Base-36 ID, e.g. `abc123` | Unique within kind |
| `created_utc` | Posting time, Unix seconds (UTC) | A string in some old records; `reddit_io.to_int()` fixes it |
| `author` | Username | `[deleted]` when the account or item was deleted |
| `author_flair_text` | Flair text | On r/CMV it shows the delta count (e.g. `3∆`) |
| `score` | Upvotes minus downvotes | When it was captured varies by era; see below |
| `subreddit` | Name | Case varies over time; compare in lower case |
| `distinguished` | `moderator` / `admin` / null | Mod posts and mod comments |
| `retrieved_on` | When the archive fetched it | |
| `edited` | `false` or the edit timestamp | Mixed types |
| `_meta` | 2023-11+ only | See below |

Comments add `body`, `link_id` (the post, prefixed `t3_`), `parent_id` (`t3_…` for a
top-level comment, `t1_…` for a reply), `is_submitter` (the comment's author is the
post's author, i.e. the OP), and `controversiality`.

Submissions add `title`, `selftext` (the post body), `num_comments`, `upvote_ratio`,
`link_flair_text`, `removed_by_category`, `over_18`, `is_self`, `url`, `domain` and
`crosspost_parent_list` (crossposts carry a full copy of the original post, including
*its* `subreddit`).

Full JSON schemas for every month are in the Arctic Shift repo under `schemas/`.

## Deleted and removed content

- `body` / `selftext` of `[deleted]`: the author deleted it. `[removed]`: a moderator,
  AutoModerator or Reddit removed it.
- Because items are archived seconds after posting, the text is often still there even
  if it was removed later. From 2023-11, `_meta.was_deleted_later` and
  `_meta.removal_type` record what happened afterwards, so you can see **the original
  text of comments moderators later removed**. That is exactly what the CMV moderation
  study needs, and it is not available before 2023-11.
- `_meta.was_initially_deleted`: text was missing at first capture but recovered.
- Before 2023-11 removed items may or may not have text, depending on how quickly the
  archive captured them. Treat removal status before then as incomplete.

## Scores

Scores in the 2023-11+ files are taken about 36 hours after posting. Older files
captured scores at varying delays, sometimes months later. Treat `score` as a noisy,
era-dependent measure, and never compare raw scores across the 2023 boundary without
checking.

## Processing typically needed

1. **Combine sources by month** without double counting (`05_convert_to_parquet.py`
   does this: monthly extract > API file > Watchful1 file).
2. **Fix types**: integers for timestamps and scores; booleans; `edited` split into a
   flag and a timestamp.
3. **Convert to Parquet**, one folder per year, keeping only the columns you use. Parquet
   reads in R (`arrow::open_dataset`) and Python (`polars`, `pandas`) far faster than JSON.
4. **Build threads**: join comments to their post on `link_id`, and to their parent on
   `parent_id`, to rebuild reply trees, branches and paths. Strip `t1_` / `t3_` prefixes
   before joining on `id`.
5. **Remove bots and mod boilerplate**: `AutoModerator`, `DeltaBot` (keep its comments
   for delta detection, drop them from argument samples), stickied mod posts.
6. **Mark deletions and removals** using the text markers and `_meta`.
7. **Apply study windows and filters**: date windows from the plan spreadsheet; the AI
   keyword dictionary and relevance classifier for the AI project; first-reply length
   rules for CMV.
8. **Check before analysing**: rows per month, gaps, the share of comments whose post
   is present, and a comparison with the CIND copy for 2019–2022.

### r/CMV specifics

- **OP**: the post's `author`; in comments, `is_submitter = true`.
- **Deltas**: the OP replies with `!delta` (or Δ) and DeltaBot confirms in a reply. Code
  a delta as OP-awarded only when the awarding comment is by the OP *and* DeltaBot
  confirms it. r/DeltaLog keeps DeltaBot's public record and is a useful cross-check.
- **Rule 2 removals** (for the moderation study): from 2023-11, `_meta.removal_type` and
  the preserved text identify removed comments; the removal reason itself is usually in
  a moderator reply, not in a field.
