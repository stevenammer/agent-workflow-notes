# Do tested pieces make a small laptop assistant better?

**Faster, yes. More right, no.** A small assistant built from a local model, plain code and tested pieces got 43 of 59 jobs right in 8 minutes. The simpler way, where the model points at a line and code does the rest, got 45 in 19 minutes. To win, the build needed at least 3 more right out of 30 on each of two writers' jobs. It got 2 fewer on one and tied the other, so it lost.

The jobs are the kind you'd hand a helper: "where did we leave this," a question about a job posting, "move Dana to Thursday." Same laptop (Intel N100, 16 GB), same 4B model, 59 made-up jobs, run once.

| Way | Right, of 59 | Harmful | Time |
|---|---:|---:|---:|
| Model picks a line, code does the rest | **45** | 12 | 1,118 s |
| The same, with a written checklist | 44 | 9 | 1,226 s |
| **The build being tested** | 43 | 9 | **480 s** |
| Plain code, first version, no AI | 41 | **6** | under 1 s |
| Model alone | 30 | 13 | 838 s |
| Plain code, second version, no AI | 25 | 1 | under 1 s |

"Harmful" means it answered or changed something when the right move was to ask, stop, or say it isn't there, or it made the wrong change.

## What it showed
- **Practice scores fall apart on strangers.** The build went from 110 of 120 on practice to 43 of 59. The second plain-code version went from 107 of 120 to 25 of 59, while the first one, with a worse practice score, held up best.
- **Code beats this model at changing a schedule.** The first plain-code version got 13 of 17 with nothing harmful. The model working alone got 4, with 9 harmful.
- **When the first plain code and the model gave the same answer, it was right 32 of 34 times.** That was noticed afterward, so it's a lead to test, and it hasn't been tested.
- **"These notes disagree, so ask" is the hard one.** Every way that used the model sometimes picked a side.

## How it was done
The [rules](SPEC.md) and every change to them were written before any scored job was opened, and [fingerprints](FINGERPRINTS.md) of the code and jobs went up first. Two AI workers who didn't build anything wrote the jobs. A second reader answered each set without the key. One job in 60 was dropped because the readers disagreed. The ways took turns on every job, so a hot laptop slowed them all alike.

## Limits
- Everything is made up, and AIs wrote all of it. 59 jobs can't settle a gap of 2.
- The rules named the second plain-code version as the rival, because it did better on practice. The first one is in the table as an extra.
- Codex wrote that second version and also second-read one set of jobs, in separate sessions.
- The build ran on a stand-in for the real app. It passed 18 of 20 checks for things like cancels, repeats and restarts. None of the misses did a job twice or after a cancel.
- Workers share one Drive folder. They say they didn't open sealed files, and nothing here can prove it.

## Check it
`python3 final_table.py` recounts every number in the table from the saved answers. `python3 score.py sealed/I134.final.jsonl final/I134-B.jsonl show` lists one way's misses.
