# Download list: per-subreddit torrent

Updated 2026-11-17. The 53 original subreddits are on `E:` except r/AskReddit. This list adds the
33 AI-study candidates from Pessianzadeh et al.: 15 approved (`AI` in config/subreddits.csv) and 18 on
hold (`AI-hold`: downloaded now so there is no second round, but not built into Parquet yet).

Torrent: Watchful1 per-subreddit dumps, 2005-06 to 2025-12
`magnet:?xt=urn:btih:3e3f64dee22dc304cdd2546254ca1f8e8ae542b4`

In qBittorrent's Content tab, filter by name and tick both files for each subreddit
(`<name>_comments.zst`, `<name>_submissions.zst`). Never press Select None or untick files already
downloaded: qBittorrent moves unticked files into a hidden `.unwanted` folder.

## Approved (AI): 15

| Subreddit | Files |
|---|---|
| LocalLLaMA | LocalLLaMA_comments.zst, LocalLLaMA_submissions.zst |
| ArtificialInteligence | ArtificialInteligence_comments.zst, ArtificialInteligence_submissions.zst |
| replika | replika_comments.zst, replika_submissions.zst |
| Bard | Bard_comments.zst, Bard_submissions.zst |
| ChatGPTCoding | ChatGPTCoding_comments.zst, ChatGPTCoding_submissions.zst |
| deepseek | deepseek_comments.zst, deepseek_submissions.zst |
| StableDiffusion | StableDiffusion_comments.zst, StableDiffusion_submissions.zst |
| PromptEngineering | PromptEngineering_comments.zst, PromptEngineering_submissions.zst |
| GPT3 | GPT3_comments.zst, GPT3_submissions.zst |
| midjourney | midjourney_comments.zst, midjourney_submissions.zst |
| Anthropic | Anthropic_comments.zst, Anthropic_submissions.zst |
| AGI | AGI_comments.zst, AGI_submissions.zst |
| PromptDesign | PromptDesign_comments.zst, PromptDesign_submissions.zst |
| MistralAI | MistralAI_comments.zst, MistralAI_submissions.zst |
| HuggingFace | HuggingFace_comments.zst, HuggingFace_submissions.zst |

## On hold (AI-hold): 18

| Subreddit | Files |
|---|---|
| MachineLearning | MachineLearning_comments.zst, MachineLearning_submissions.zst |
| learnmachinelearning | learnmachinelearning_comments.zst, learnmachinelearning_submissions.zst |
| Entrepreneur | Entrepreneur_comments.zst, Entrepreneur_submissions.zst |
| webdev | webdev_comments.zst, webdev_submissions.zst |
| deeplearning | deeplearning_comments.zst, deeplearning_submissions.zst |
| MLQuestions | MLQuestions_comments.zst, MLQuestions_submissions.zst |
| LanguageTechnology | LanguageTechnology_comments.zst, LanguageTechnology_submissions.zst |
| programming | programming_comments.zst, programming_submissions.zst |
| Automate | Automate_comments.zst, Automate_submissions.zst |
| reinforcementlearning | reinforcementlearning_comments.zst, reinforcementlearning_submissions.zst |
| GitHub | GitHub_comments.zst, GitHub_submissions.zst |
| compsci | compsci_comments.zst, compsci_submissions.zst |
| ControlProblem | ControlProblem_comments.zst, ControlProblem_submissions.zst |
| OpenSourceAI | OpenSourceAI_comments.zst, OpenSourceAI_submissions.zst |
| Claude | Claude_comments.zst, Claude_submissions.zst |
| AITools | AITools_comments.zst, AITools_submissions.zst |
| AIJobs | AIJobs_comments.zst, AIJobs_submissions.zst |
| NLP | NLP_comments.zst, NLP_submissions.zst |

## Optional: r/AskReddit (101.2 GB)

Comparator for the CMV persuasion project. Large; download only if that comparison goes ahead.

### Why r/AskReddit

The CMV-P comparator (2013 onwards), and the forum that grew ~60% in 2026 while debate forums shrank.
Skipped in November only for lack of space on C:. Its 2013-2021 data exists only in this torrent.

## Before adding the torrent

1. Lock the files already downloaded so nothing can move or delete them:
   `attrib +R "E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12\*.zst" /S`
2. qBittorrent **Tools > Options > Advanced**: *Torrent content removing mode* = **Move files to trash (if possible)**.
3. **Tools > Options > Downloads**: tick **Keep unselected files in ".unwanted" folder**, so the placeholders for
   the ~80,000 unselected files stay out of sight.

## Adding it (into a new, empty folder)

The torrent was removed from qBittorrent on 8 Nov, so add it again. Save it to a **new folder**, not the folder
holding the 106 files already downloaded: then qBittorrent never touches those.

1. **File > Add Torrent Link**, paste the magnet, wait for the file list (79,955 files).
2. **Torrent management mode: Manual**. **Save at:** `E:\RedditArchive\staging_subreddits_2026-11`.
3. Untick the top folder (everything unticked; safe here because the folder is empty).
4. For each subreddit above, type `<name>_` in the filter box and tick its `_comments.zst` and
   `_submissions.zst`. The filter matches parts of names and can show other subreddits whose names end the same way, so tick
   only the exact names.
5. Check the total before pressing OK (the 33 AI subreddits should be a few GB to a few tens of GB;
   about 101 GB more with r/AskReddit).

## After it finishes

1. Right-click the torrent > **Stop**. Do **not** remove it.
2. Copy the new files next to the others (`/MIN:1` skips the empty placeholders):
   `robocopy "E:\RedditArchive\staging_subreddits_2026-11" "E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12\reddit\subreddits25" *.zst /S /MIN:1 /A-:H`
   (check the torrent's own subfolder name in the staging folder; the copy needs the `.zst` files only.)
3. Lock them: `attrib +R "E:\RedditArchive\watchful1_subreddits_2005-06_to_2025-12\*.zst" /S`
4. `python scripts\10_status.py` (the new subreddits show both torrent files).

## Not in the torrent: download from the Arctic Shift API

Seven candidates are too small to be in the per-subreddit torrent (checked 17 Nov): PromptDesign, MistralAI,
HuggingFace (approved) and OpenSourceAI, Claude, AITools, NLP (on hold). For these, 2021-11 to 2025-12 comes
from the API (small subreddits, so quick) and 2026 from the monthly dumps (`03 --all-months --add-new`):

```powershell
foreach ($s in "PromptDesign","MistralAI","HuggingFace","OpenSourceAI","Claude","AITools","NLP") {
    python scripts\02_download_arcticshift_api.py $s --start 2021-11 --end 2025-12
}
```

They have no torrent file, so build their Parquet with `--allow-partial`:
`python scripts\05_convert_to_parquet.py --plan --only PromptDesign MistralAI HuggingFace --allow-partial`

## If the torrent has no seeders

2025-2026 can be cut out of the whole-Reddit monthly dumps already on `E:`. Earlier years would come from
CIND's 2005-2022 copy and IT's 2023-24 files, or the Arctic Shift API (`02_download_arcticshift_api.py`) for
small subreddits.
