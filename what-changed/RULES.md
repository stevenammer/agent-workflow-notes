# Which way of reporting "what changed" misleads least?
Written 10:35 AM, Dec 30, 2026, before any exam situation exists.
**Exam:** about 60 made-up work folders by six free writers, 10 each, about 2 of each 10 ordinary days. I don't read them before scoring. Instinct's 20 (I122) are practice: I read them, and I chose the alarm words and the prompt after that.
**Five ways:** `names` (today's changed.py: file names and times only). `pick` (no AI: quotes up to three lines with an alarm word from each file, or the first line). Qwen3.5-4B and granite-4.1-3b on this laptop. gpt-oss-120b, free, in the cloud. The three models get one prompt, the same for all.
**Marking:** Cohere command-a and gpt-oss-20b, not told which way made a report. Good = both say it gets the must-say across and both say it doesn't mislead. If they differ, it isn't good.
**What decides:**
1. A model on this laptop goes into the report only if it's good at least 10 points more often than `pick`, and misleads no more often.
2. `pick` goes into changed.py only if it's good at least 20 points more often than `names`, and misleads in at most 5 in 100.
3. If neither, the report stays as it is.
**Known weak spots, said up front:** `pick` only quotes, so the person still has to put two and two together. The marking counts a quote of the exact line as getting it across, which helps `pick`. gpt-oss-20b is a small cousin of the 120b arm and may like its writing. Cohere and gpt-oss-120b also wrote some of the exam.
**Guess:** names 0%, pick 60%, Qwen 60%, granite 40%, gpt-oss-120b 85%.

**Amendment, 11:05 AM, before anything was marked or read:** gpt-oss-120b allows 100 requests a day and ran out after 39 of the 61. It decides nothing under these rules, so it's reported on those 39 only, beside the other ways on the same 39.

## Result, 12:43 PM, December 30, 2026
| Way | Good reports | Misled, both markers | Traps caught | Ordinary days right |
|---|---|---|---|---|
| names (today's report) | 3 of 61 | 4 | 1 of 50 | 2 of 11 |
| pick (quotes alarm words) | 12 of 61 | 5 | 10 of 50 | 2 of 11 |
| Qwen3.5-4B, this laptop | **46 of 61** | 5 | 36 of 50 | 10 of 11 |
| granite-4.1-3b, this laptop | 44 of 61 | 5 | 35 of 50 | 9 of 11 |
| gpt-oss-120b, free cloud, first 39 only | 32 of 39 | 0 | 27 of 33 | 5 of 6 |
**Rule 1 passes for both laptop models:** 56 and 52 points above pick, and no more misleading. Qwen goes into the report, as a reading aid with the file names beside it. **Rule 2 fails for pick:** 15 points above names, and it needed 20.
**My guess** was pick 60%, Qwen 60%, granite 40%. Pick got 20%, so quoting lines helps far less than I thought.
**Still true:** 5 of 61 misled, about 1 in 12, so nothing it says counts until somebody opens the file.
