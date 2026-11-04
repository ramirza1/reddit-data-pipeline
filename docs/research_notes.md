# Research notes

Observations from working with the data that may be worth a study of their own. Each note says where it came
from and how sure we are. These are leads, not findings.

## Reddit participation is shifting, 2023-2026 (noted 4 Nov 2026)

**What our checks show** (Arctic Shift `time_series` counts and Reddit's own `num_comments`; see
`data_checks/changemyview.md`):

- r/changemyview comments fell from ~250k a month (Sep 2025) to ~115k (Sep 2026) and ~74k (Oct 2026), a gradual
  slide through 2026 after a 2025 peak (331k in June 2025). Reddit's own `num_comments` agrees (225k vs 99k for
  September posts), so this is real participation, not a collection gap.
- The fall is concentrated in political and debate forums, Sep 2025 to Sep 2026: r/Conservative -75%,
  r/AskConservatives -57%, r/changemyview -54%, r/NeutralPolitics -58% (small), r/AskALiberal -37%,
  r/PoliticalDiscussion -31%, r/politics -21%.
- Non-political controls were roughly flat: r/technology -4%, r/nba -1%, r/movies +2%, r/personalfinance -3%
  (r/Cooking -19%). r/AskReddit rose +60% (+1.8M comments a month). r/unpopularopinion returned no data
  (possibly private or restricted).
- Reddit-wide comment volume in the monthly dumps stays at ~350-360M a month through 2026, so this is
  redistribution between communities, not a smaller Reddit.
- Not what you would expect in a midterm year, when political discussion usually rises.

**Related outside analysis** (r/TheoryOfReddit post by u/krutitsky, Oct 2026, who builds the KissMyPost analytics
tool; methods and CSVs at https://kissmypost.com/research/how-many-subreddits, CC BY). Not peer-reviewed; useful
as a cross-check:

- Communities with any post or comment in a month peaked in July 2023 (just after the API blackout) at about
  489k, and were about 388k in September 2026 (-21%). That drop is mostly the long tail of barely-active subs.
- Communities with 10+ human posts a month were roughly flat (about 127k to 123k); those with 100+ rose about a
  third (about 33k to 44k), climbing since 2024.
- The share of all posts and comments in the top 1,000 subreddits fell (about 63% in Jan 2020, 45% in Jul 2023,
  38% in Sep 2026): activity is spreading across more mid-sized communities rather than concentrating.
- Author's caveat: posting data shows who writes, not who reads; changes to feeds, recommendations and paid
  promotion affect visibility in ways public data can't show. A commenter attributed the shifts to Reddit's
  discovery and recommendation changes and promoted posts; that is a claim, not something the data shows.

**Possible explanations to test** (none established):

1. Platform design: ranking, recommendation or discovery changes that send attention away from political
   and debate forums (and towards r/AskReddit).
2. Moderation and rules: tighter posting or comment rules in specific forums (e.g. flair-only on r/Conservative;
   r/CMV rule changes). Check each forum's announcements, late 2025 to early 2026.
3. AI-related: fewer AI-written or bot comments after Reddit's 2026 crackdowns; users leaving debate forums
   because they suspect AI participation (relevant after the 2025 Zurich experiment on r/CMV); AI answers
   replacing some human Q&A; or karma-farming bots inflating r/AskReddit.
4. Political demand: fatigue or migration of political talk to other platforms after the 2024 election.

**Why it matters for the projects**

- CMV persuasion (H5, post-2022 trends): 2026 has about half the threads of 2025, and the people who stayed may
  differ from those who left. Report volumes alongside per-thread measures.
- AI backlash: measure AI talk as a *share* of each forum's discussion, not raw counts, because forum sizes are
  moving. The pattern itself (politics forums shrinking during a midterm year) is relevant context.
- Borrowed animus: changes in which communities are visible and active bear directly on "whose reactions
  become visible".
- A possible stand-alone paper: how AI and platform decisions are reshaping where political discussion
  happens online, using the whole-Reddit archive (all communities, user-level movement between them).

**Next checks**

- [ ] Per-forum monthly series for all planned subreddits, 2023-2026 (time_series or the monthly dumps)
- [ ] Users who left: did r/CMV and r/Conservative regulars move to other subreddits, or stop posting? (needs the
      whole-Reddit archive and the user-history extractor)
- [ ] Forum announcements and Reddit platform announcements (r/reddit, r/modnews), late 2025 to 2026
- [ ] Wayback Machine snapshots of weekly visitors/contributions for key forums, Sep 2025 vs now

## Download scope for the whole-Reddit archive (decided 4 Nov 2026)

- r/CMV: full history through the API and the per-subreddit torrent, kept as a stand-alone dataset.
- Other subreddits, 2026: monthly whole-Reddit dumps, extracted (the API is too slow at this scale).
- Whole-Reddit archive: from **2022-01** onward (about 3.1 TB to 2026-11), overlapping CIND's 2005-2022 copy by
  one year so the two can be cross-checked before joining.

## CGA-style dataset (next)

- Rebuild the Conversations Gone Awry format (paths ending in a Rule 2 removal, paired with on-track paths from
  the same thread) for 2023-2026, as a replication; advisors have questioned the matched-pair design, so the
  main analysis may use a different design.
- Key question: is the text of removed comments readable? `09_check_removed_comments.py` measures it by year.
