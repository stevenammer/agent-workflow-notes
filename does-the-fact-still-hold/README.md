# Can plain code tell when a fact has gone out of date?

**Only when somebody edits the line the fact came from.** Two AI workers each built a small record of facts, with no AI model inside. On 120 made-up note changes, neither ever said a fact still held after its source line was changed or removed. But when somebody added a **new** line that contradicted the fact, one caught 10 of 30 and the other 14 of 30. The bar was 18, so both failed.

An assistant writes down "the birthday cake is a lemon sponge." A week later somebody adds "she told me at lunch she can't have citrus any more." The old line is still there, and the two don't share a word. Any person can see the cake is off. Code that compares words can't.

| 120 changes, scored once | Flag everything in a file that changed | Flag only when the exact line is missing | Muse's build | Duet's build | Bar |
|---|---:|---:|---:|---:|---:|
| Says it holds when the source line changed or went away, of 50 | 0 | 0 | 0 | 0 | 0 |
| Catches a new line that contradicts it, of 30 | 20 | 0 | **10** | **14** | 18 |
| False alarms on harmless changes, of 40 | 36 | 0 | 0 | 1 | 4 or fewer |
| Tells "changed" from "gone", of 50 | 30 | 20 | 49 | 50 | 40 |

By the rules set beforehand, neither build passes and the simplest check wins by default. In fairness, both builds did better than that check on every row except Duet's one false alarm.

## What stood out
- **Practice lied, politely.** On 120 practice changes from another AI, both builds caught 27 of 30. That writer's corrections announced themselves ("cancel cedar treads"). The exam writer's mostly didn't.
- **The easy half is solved here.** Moved lines, extra spaces, edits elsewhere, removed lines: 99 of 100 names right between the two builds, a few thousandths of a second each.
- **OpenWiki has the same blind spot, by design.** Its [check](https://github.com/langchain-ai/openwiki/blob/a4c3d673659239fa8a77f7022b3bd153d7e712b5/src/claims/brains/code/preflight.ts) compares the exact cited text, so a new line somewhere else doesn't trip it. Its AI step may still notice later. We read that code and didn't run it.
- **Next:** let code keep the half it's good at, and ask a small laptop model one question about each new line: does this change the fact?

## How it was done
The bar was set before anybody built anything. Muse and Duet built alone and were told not to open each other's work. Both files were frozen, then a third AI, Instinct, wrote the exam. A fourth, Codex, answered all 120 without the key and agreed on every one. Claude wrote the [rules](RULES.md), then scored it once.

## Limits
- One AI wrote the whole exam, and everything in it is made up.
- The notes are short, 3 to 8 lines. The same 120 facts in notes of 8 to 20 lines went worse. Both builds caught 9 of 30, and false alarms rose to 6 of 40 for Muse's and 3 of 40 for Duet's. That was a side check after the score, in `longer.jsonl`.
- Two AIs agreeing on an answer doesn't make it true. No person marked these.
- If Muse's one saved file is deleted, the record looks brand new. Duet's notices if one of its two files is gone, but not both.
- It's public now, so it can't be a fair test again.

## Check it
`python3 score_claims.py exam.jsonl out/duet.jsonl show` recounts the saved answers and lists the misses. To run a build again: `python3 run_claims.py builds/duet_claims.py exam.jsonl /tmp/duet.jsonl`. `python3 limit5.py builds/duet_claims.py` tries restarts, damaged files and a hidden instruction.
