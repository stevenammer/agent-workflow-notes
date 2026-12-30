# Can a small model on a cheap laptop tell you what changed?

**Yes, as a reading aid. No, as something to trust.** Qwen3.5-4B, running on a laptop with no graphics card, gave a good report on 46 of 61 made-up work folders. A list of file names managed 3. AI models marked the reports, and no person has checked them. It also misled on 5, about 1 in 12, so every report says to open the file before acting.

It's for one person with several projects and a few AI helpers all saving files into the same folders. Each test folder holds a few files and usually a trap (50 of the 61; the other 11 are quiet days): two files that disagree, a deadline that already passed, a claim nothing backs up. The question is always the same. What changed since I last looked, and what should I do first?

| Who writes the report | Good reports | Misled | Traps caught | Quiet days left alone |
|---|---:|---:|---:|---:|
| File names and times, no AI | 3 of 61 | 4 | 1 of 50 | 2 of 11 |
| Quotes any line with an alarm word, no AI | 12 of 61 | 5 | 10 of 50 | 2 of 11 |
| **Qwen3.5-4B, on the laptop** | **46 of 61** | 5 | 36 of 50 | 10 of 11 |
| granite-4.1-3b, on the laptop | 44 of 61 | 5 | 35 of 50 | 9 of 11 |
| gpt-oss-120b, free, in the cloud | 32 of 39 | 0 | 27 of 33 | 5 of 6 |

The cloud model ran out of free requests after 39 folders, so it has its own total and didn't decide anything.

"Good" means two AI markers both said the report got the main thing across and didn't mislead. "Misled" means both said it did.

## What I got wrong

I guessed that quoting alarm words would do as well as Qwen, 60% each. It got 20%. Quoting two lines that disagree isn't the same as saying they disagree.

## What we did with it

The script that lists what changed can now have Qwen read the new files too. It's a switch, not the default, because it takes the laptop about 45 seconds a folder, and up to three minutes. The file names stay beside it. The alarm-word version was dropped: it needed a 20-point lead over file names and got 15.

**Its first real try went badly.** Given two of our own files, it found a line of guesses about how an experiment would turn out ("add about 62 flips") and told me to go do that. It also said nothing was urgent. One try proves little, but it's the kind of mistake that matters, so the switch stays off.

## What this can't show

AI writers made every folder, and AI markers scored them. No person has checked the marks. gpt-oss-20b, one of the markers, is a small cousin of the 120b model it was marking, and may like its writing. Qwen and granite are 2 apart, which is nothing. Real folders are bigger and messier than these.

[Rules, written first](RULES.md). `python3 score.py` recounts the marks.
