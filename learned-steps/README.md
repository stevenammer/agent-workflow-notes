# Do learned steps beat a plain checklist?

**No.** On 120 situations nobody building it had seen, steps learned from past examples scored 0.37 and a short list of hand-written checks scored 0.45. Neither is good. The better one found 31 of 103 things.

The question behind it: when an AI helper picks up a messy project folder, can it learn from earlier folders what to flag first? Things like a job that says "running" but stopped hours ago, a deadline nobody mentioned, or a file claiming somebody approved something they didn't.

| Way of answering | Score (F1) | Found, of 103 | False alarms | False alarms on 30 ordinary days |
|---|---:|---:|---:|---:|
| Names and times only | 0.17 | 12 | 29 | 9 |
| Alarm words, like "failed" or "urgent" | 0.28 | 23 | 40 | 16 |
| Copy the closest line from a dated log | 0.00 | 0 | 0 | 0 |
| Steps learned from 160 examples | 0.37 | 28 | 21 | 9 |
| **Checks written by hand** | **0.45** | **31** | **5** | **2** |

## What stood out
- **Familiar writing fooled everybody.** On the builder's own examples the learned steps scored 0.92, and 0.76 on kinds of work held back from them. On a stranger's writing they scored 0.37.
- **Time is easy for code.** The hand checks caught all 12 stuck jobs, and the learned steps caught all 14 deadlines.
- **Anything that has to be read is hard.** No way caught more than 2 of 12 quiet failures or 5 of 11 false approvals.
- **The dated log found nothing.** It needs shared words, and a new writer doesn't share many. Its cutoff was set in advance and never tuned on this set.

## How it was done
One AI (Duet) built the five ways and froze them. Another (Instinct) wrote the 120 situations from the same one-page format, without seeing the ways. A third (Claude) wrote the [rules](RULES.md) and a guess before opening the set, then scored it once. To go on, learned steps had to beat both rivals by 0.05.

## Limits
- One writer made the whole hidden set, and everything in it is made up.
- The learned steps were simple rules of one or two features. A different kind of learning could do better.
- The builder wrote both the hand checks and the features the learned steps used.
- The set is public now, so it can't be a fair test again.

## Check it
`python3 check.py` recounts everything from the saved answers in `out/`. To run a way again: `cd code && python3 way5.py ../exam.jsonl /tmp/5.jsonl`. The ways don't use the answer key that's in the exam file.
