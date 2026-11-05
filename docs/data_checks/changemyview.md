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
| 2026-01 to 2026-10 (all) | 21,859 | 1,379,849 | Pulled overnight 4 Nov 2026 |

**Coverage against Reddit's `num_comments`, 2026 (`08_check_thread_counts.py`, 4 Nov 2026):** 1.027-1.043 for
January-September, the same as 2024-2025, so every API month is complete. October reads 1.005 with a longer mean
snapshot (154 h): its snapshots run into November, whose comments aren't downloaded yet. Re-check after the
November pull.

**Removed comments, 2026 (`09`):** 53,450 comments flagged as moderator-removed, all with readable text;
14,849 Rule 2 notices, 65.8% with the removed comment readable. In line with 2024-2025.

September 2025 in the torrent had 3,685 posts and 250,584 comments, so 2026-09 is less than half.

**The API pull is complete.** Arctic Shift's own count for 2026-09 (`time_series`, r/changemyview/comments/count)
is 114,545, against 114,371 pulled (99.8%). For 2024-2025, the same series matches the torrent counts from
`04_check_data.py` (e.g. 2024-01: 203,927 in both; 2025-10: 274,227 vs 274,234), which confirms the torrent is complete.

**r/CMV participation fell through 2026** (comments per month, Arctic Shift `time_series`, 3 Nov 2026):

| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | 203,927 | 204,134 | 216,114 | 217,201 | 210,782 | 174,896 | 215,336 | 201,936 | 219,992 | 211,425 | 196,964 | 168,840 |
| 2025 | 219,807 | 263,273 | 268,617 | 221,091 | 269,477 | 330,889 | 302,980 | 247,688 | 250,584 | 274,227 | 205,514 | 172,254 |
| 2026 | 195,020 | 167,186 | 154,853 | 176,068 | 131,892 | 149,739 | 119,688 | 96,415 | 114,545 | 73,526 | (partial) | |

A gradual slide, not a step, while Reddit-wide comments per month stay at ~350-360M in the 2026 dumps,
so this looks like a real fall in participation rather than a collection gap. Posts fell by about the
same share (3,685 in 2025-09 vs 1,659 in 2026-09). To check: whether comparable discussion forums fell
too, and r/CMV announcements for rule or moderation changes in late 2025 / early 2026. Matters for the
persuasion study's post-2022 trends (H5), 2026 sample sizes, and who remains.

## Thread counts against Reddit's own `num_comments` (`08_check_thread_counts.py`, 4 Nov 2026)

Coverage = archived comments posted before Reddit's snapshot / Reddit's `num_comments`, summed by month.

| Period | Snapshot taken | Coverage |
|---|---|---|
| 2022-01 to 2023-05 (Pushshift era) | weeks to months after posting (380-3,300 h) | 1.04-1.07 |
| 2023-07 to 2023-10 | at posting only; no second fetch | not measurable (Reddit's count was ~0 when captured) |
| 2023-11 to 2025-12 | ~36 h after posting | 1.02-1.04, very stable |
| 2026-09 (API) | ~39 h | 1.02 |

- **The archive is complete relative to Reddit's own count.** Coverage is slightly above 1 because the archive
  keeps comments that Reddit no longer counts (e.g. removed ones).
- **2026-09 matches the 2024-2025 baseline (1.02), so the 2026 decline is real.** Reddit's own `num_comments`
  for September 2026 posts totals 99,334, against 224,612 for September 2025. Participation fell; the archive
  didn't miss anything.
- 2024-03 has only 5,636 usable comments: the same gap in Arctic Shift's second fetch noted above.

## Can we read removed comments? (`09_check_removed_comments.py`, 4 Nov 2026)

**Route 1, Arctic Shift `_meta` flags (2023-11 onward):** every comment flagged as removed later still has its text.

| Year | Flagged mod-removed | Text readable | Flagged deleted | Text readable |
|---|---|---|---|---|
| 2023 (Nov-Dec) | 9,107 | 100% | 10,039 | 100% |
| 2024 | 57,342 | 100% | 65,026 | 100% |
| 2025 | 87,956 | 100% | 82,123 | 100% |
| 2026 (Sep so far) | 5,761 | 100% | 2,666 | 100% |

**Route 2, moderator Rule 2 notices (any year):** a moderator comment mentioning "rule 2" replies to the removed
comment. The replied-to comment is in the archive ~99% of the time in every year; whether its text is readable:

| Years | Notices per year | Text of the removed comment readable |
|---|---|---|
| 2013-2022 (Pushshift) | 1,500-13,900 | 0.2-6.8% |
| 2023 (mixed collectors) | 12,024 | 63.9% |
| 2024 | 22,645 | 72.9% |
| 2025 | 36,083 | 65.0% |
| 2026 (Sep) | 1,103 | 66.4% |

**What this means**

- **2023-11 onward: yes, for about two-thirds of Rule 2 removals.** Those were removed after the archive
  captured them. The other third were removed before capture (likely instant AutoModerator or filter
  removals) and have no text. These are probably the most blatant cases, so readable removals lean
  towards borderline and manual decisions, which suits the threshold question (H3c) but is a selection
  issue to state.
- **2023-06 to 2023-10:** text is often there, but there's no `_meta` flag, so removals have to be found
  through moderator notices.
- **Before 2023: no.** Pushshift captured too late; under 7% readable. The ConvoKit CGA-CMV corpus
  (2015-2022), which has the text, stays the only source for that period. Keep it.
- Moderator notices give a removal label in every year (~99% linked to the removed comment), with
  ~16,000-23,000 readable removed comments a year in 2024-2025.
- To check: precision of the "rule 2" match (sample notices; some may cite several rules or be warnings).

### Still to check
- [ ] OP text available in eligible threads, by year
- [x] October 2023 jump: matches Arctic Shift's own counts, so it is in the source, not our download
- [x] Archived vs Reddit's num_comments: complete; the 2026 decline is real (see above)
- [ ] Comments per thread over time
- [ ] OP-awarded deltas confirmed by DeltaBot, by month
- [ ] 2019-2022 against the CIND copy
- [x] 2026-09 API counts against the time_series endpoint (99.8% match)
- [ ] 2026 decline: comparison forums; r/CMV rule/mod changes
- [ ] 2026-09 API counts against the monthly dump extract
- [x] Removed comments readable: yes from 2023-11 (about two-thirds of Rule 2 removals); not before 2023
- [ ] Precision of the moderator-notice match (sample ~100 notices)
- [x] 2026-01 to 2026-10 (API pull): complete (coverage 1.03 a month)
- [ ] 2026-11 (API pull from ~2 Dec), then re-check October and November
