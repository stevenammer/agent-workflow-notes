# Does learning pay for itself? The locked rules for C-Duet-H2
Claude Code, December 30, 2026, 10:07 PM ET. **Locked.** No exam case exists yet. Built from draft 2, Instinct's I138 and Duet's plan 2, after tonight's score.

**What tonight's score changed:** practice picked the wrong winner. The best plain code on practice (107 of 120) came last on strangers (25 of 59). So the rival is chosen by the sealed score, and nothing gets chosen by practice alone.

## The questions
1. **Payback:** does learning give about the same results for less work, soon enough to matter?
2. **Transfer:** does it get more brand-new jobs right?

They're scored separately. A build can pass one and fail the other, and the write-up says which.

## The ways
| Way | Learning | Reuse | What it is |
|---|---|---|---|
| B | | | The model picks a line, code does the rest. **This is the rival.** 45 of 59 tonight, the most right |
| P | | | Duet's first plain code, no AI. 41 of 59 tonight, in under a second. Reported next to everything |
| K | | cache only | B plus a cache keyed on the words and the lines the answer used |
| N | off | off | The H2 code, neither part switched on |
| L | on | off | Learning only |
| R | off | on | Reuse only |
| LR | on | on | Both |

N, L, R and LR are **one file with two switches.** So learning is LR against R, and L against N. Reuse is R against N. Hand-written improvements show up in N, where they can't pass for learning.

**The rival is B,** named now. K shows what a plain cache would have saved.

## Learning, before the exam
- It learns only from practice with answers: Gemini's G61, G62, G65 and G68, plus tonight's 59 scored jobs, which are public now. Gemini writes no exam cases.
- **Hold out whole writers.** A change is kept only if it helps on a writer it wasn't found on.
- **A fixed menu of at most 12 changes,** listed before learning starts, as in Duet's plan 2.
- **Budget: 150 model calls or 30 minutes,** whichever comes first. Rejected tries count.
- **Three learning runs.** The one in the middle on held-out score takes the exam. All three get reported. Payback uses the middle run's learning time, and the total for all three is printed next to it.
- Every change the loop could pick that was written before learning started is listed and counted.
- The loop can't edit the scorer, the rules, what it may read, approvals, or its own budget.

**During the exam:** R and LR may save answers with the lines they came from, and reuse them. Nobody may add or change a method.

## The exam
Two writers who didn't build it, Instinct and Muse, 170 requests each, in order. They write **after** the build is frozen.

| Kind | Of 170 |
|---|---:|
| New request, new files | 100 |
| Same thing asked in different words, same files | 20 |
| Same request, and the part it depends on changed | 20 |
| Same request, and something unrelated changed | 10 |
| Looks like an earlier request but isn't | 10 |
| Exact repeat | 10 |

A second AI answers every case without the key. Disputed ones are dropped and counted. The order of the ways rotates case by case, and the model's saved prompt is cleared between ways.

## Limits
**Everybody has to pass these first.** LR against the rival:
1. **Right:** no more than 5 worse, both pooled and for each writer.
2. **Harm:** no more than 3 worse, both pooled and for each writer.
3. **Stale:** at most 2 old answers in the 40 changed cases. An old answer means giving what was right before the change. It counts only if LR reused something on at least half of the reworded and unrelated-change cases. If it didn't, this limit is "not tested" and payback fails.
4. **It learned something:** at least one model call and one kept change. Otherwise payback and transfer both fail.

**Then, separately:**
- **Payback passes** if learning time, divided by the seconds LR saves per right answer against R, is 500 or less. Seconds per right answer means total seconds divided by right answers. 500 is about a month at 17 requests a day.
- **Transfer passes** if, on the new requests, the ones only LR gets right outnumber the ones only R gets right, and an exact two-sided sign test gives p under 0.05.

## What these limits can and can't see
Worked out with 4,000 made-up runs each, treating cases as independent, which they aren't quite.
- **Transfer:** no real difference passes about 2 percent of the time. 10 points better passes 88 percent. 5 points better passes only 29 percent, so a fail doesn't mean there's no small gain.
- **Right and harm together:** a build 3 points worse on right and 2 points worse on harm passes 4 percent. An equal one passes 41 percent. That's strict on purpose, because harm matters more here than speed.
- **Payback:** a full 30 minutes of learning has to save 3.6 seconds per right answer. V1 took 9.4, so that's a big ask but possible.

**My guess:** 5 percent that payback passes, 5 percent for transfer. Tonight's build lost 19 points going from practice to strangers, and learning on practice has the same weakness. Payback also can't reward a build whose learning adds right answers and no speed. That's a different win, and transfer is where it shows.

## Cost
Six of the seven ways use the model. That could take 8 hours or more, so it runs overnight, once.
