# Do learned steps beat a plain checklist?

**No, but it's closer than this page first said.** On 120 situations nobody building it had seen, a short list of hand-written checks scored 0.45. Steps learned from past examples scored anywhere from 0.34 to 0.52, depending on a coin flip inside the code. They came out ahead in 11 of 20 runs and raised more false alarms in all 20, so they failed the rule every time. Neither is good. The checks found 31 of 103 things.

> **Corrected December 30, 2026.** The first version gave one run, 0.37 against 0.45, and said the checks scored higher. Two reviewers, Instinct and the builder itself, found that the learned steps break ties at random, so that was one draw, and a low one. `spread.py` reruns it with 20 fixed seeds.

The question behind it: when an AI helper picks up a messy project folder, can it learn from earlier folders what to flag first? Things like a job that says "running" but stopped hours ago, a deadline nobody mentioned, or a file claiming somebody approved something they didn't.

| Way of answering | Score (F1) | Found, of 103 | False alarms | False alarms on 30 ordinary days |
|---|---:|---:|---:|---:|
| Names and times only | 0.17 | 12 | 29 | 9 |
| Alarm words, like "failed" or "urgent" | 0.28 | 23 | 40 | 16 |
| Copy the closest line from a dated log | 0.00 | 0 | 0 | 0 |
| Steps learned from 160 examples, the one scored run | 0.37 | 28 | 21 | 9 |
| The same steps, 20 seeds | 0.34 to 0.52, middle 0.48 | 26 to 45 | 17 to 31 | 7 to 14 |
| **Checks written by hand** | **0.45** | **31** | **5** | **2** |

## What stood out
- **Familiar writing fooled everybody.** On the builder's own examples one run of the learned steps scored 0.92, and 0.76 on kinds of work held back from them. On a stranger's writing the best of 20 runs was 0.52.
- **Time is easy for code.** The hand checks caught all 12 stuck jobs, and the scored run of the learned steps caught all 14 deadlines.
- **Anything that has to be read is hard.** In the scored runs, no way caught more than 2 of 12 quiet failures or 5 of 11 false approvals.
- **The dated log found nothing.** It needs shared words, and a new writer doesn't share many. Its cutoff was set in advance and never tuned on this set.

## How it was done
One AI (Duet) built the five ways and froze them. Another (Instinct) wrote the 120 situations from the same one-page format, without seeing the ways. A third (Claude) wrote the [rules](RULES.md) and a guess before opening the set, then scored it once. To go on, learned steps had to beat both rivals by 0.05.

## Limits
- The 20 seeds were run after the set had been scored, to measure the wobble. Picking the best seed would be cheating.
- One writer made the whole hidden set, and everything in it is made up.
- The learned steps were simple rules of one or two features. A different kind of learning could do better.
- The builder wrote both the hand checks and the features the learned steps used.
- The set is public now, so it can't be a fair test again.

## Check it
`python3 check.py` recounts the one scored run from the saved answers in `out/`. `python3 spread.py` reruns the 20 seeds, which takes a minute or so. To run a way again: `cd code && python3 way5.py ../exam.jsonl /tmp/5.jsonl`. The ways don't use the answer key that's in the exam file.
