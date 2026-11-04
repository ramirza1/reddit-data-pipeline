# r/changemyview: data checks

## 2005-2025 torrent files (checked 3 Nov 2026)

Source: Watchful1 per-subreddit torrent, 2005-06 to 2025-12 (`changemyview_comments.zst`
3.89 GiB, `changemyview_submissions.zst` 136.8 MiB). Output of `04_check_data.py changemyview`;
the monthly table is in `RedditArchive/logs/checks/changemyview_monthly.csv`.

| | Submissions | Comments |
|---|---|---|
| Coverage | 2013-01 to 2025-12, no empty months | 2013-01 to 2025-12, no empty months |
| Rows | 345,098 | 18,644,355 |
| Text `[removed]` | 50.6% | 1.9% |
| Threads with comments whose post is present | | 100.0% |

### Findings

1. **Collection break in June 2023.** The share of comments with a `[deleted]` author falls
   from about 10% (2022-01 to 2023-05 mean: 9.6%) to about 1% (2023-06 to 2025-12 mean: 1.0%)
   in one month. Deleted and removed comment text falls the same way. This is the switch from
   Pushshift (captured with a delay, so more deletions) to Arctic Shift (captured at posting).
   The documented switch is 2023-04; the break shows in 2023-06.
   - The ChatGPT cut-off (Nov 2022) and the six months after it are on the same collector.
   - Treat 2023-06 as a known break: a dummy, or results with and without it.
   - From 2023-11, `_meta.was_deleted_later` can recreate "deleted later" status, making
     the Arctic Shift era more comparable to the Pushshift era. 2023-06 to 2023-10 has no `_meta`.

2. **Comment volume jumps in October 2023.** About 115-140k comments a month before, over 200k
   after, while posts per month barely change (1,716 to 2,072), so roughly 25% more comments
   per thread. Both sides are Arctic Shift data, so the jump may be real. Check against an
   independent count before treating it as a trend (relevant to H5).

3. **Half of all posts show `[removed]`.** Removed posts appear from 2015-09; before that,
   Pushshift recorded them as `[deleted]`. r/CMV removes many posts for breaking posting rules,
   often before the archive captures them. To check: the share of *eligible* threads (10+
   first replies, a delta) whose OP text is available, since political-topic coding needs it.

4. **`_meta` fields present from 2023-11**, as documented. About 5% of comments a month are
   flagged as deleted or removed later; the original text is kept. This is the
   moderation study's source of removed comments for 2023-11 to 2025-12.

5. **Small anomalies.**
   - Submissions in 2024-03 have almost no `_meta` flags (26, against ~600 in other months),
     probably a gap in Arctic Shift's second fetch that month.
   - DeltaBot posts only 8 comments in 2015-06 (against ~500 in other months), likely an
     outage. That matters only for the 2013-15 check against Tan et al.
   - AutoModerator comments rise from mid-2024 (about 600-1,350 a month, from about 200),
     a moderation change.

## 2026 API pull

| Month | Posts | Comments | Notes |
|---|---|---|---|
| 2026-09 | 1,659 | 114,371 | ~1 hour; frequent HTTP 422 retries (server busy) |

September 2025 in the torrent had 3,685 posts and 250,584 comments, so 2026-09 is less than half.
Either activity fell, or the API returns fewer items than the dumps (e.g. removed ones). Check against
Arctic Shift's `time_series` counts and, once available, the 2026-09 monthly dump extract.

### Still to check
- [ ] OP text available in eligible threads, by year
- [ ] Comments per thread over time; the October 2023 jump against an independent count
- [ ] OP-awarded deltas confirmed by DeltaBot, by month
- [ ] 2019-2022 against the CIND copy
- [ ] 2026-09 API counts against the time_series endpoint and the monthly dump
- [ ] 2026-01 to 2026-08 (API pull), once downloaded
