# One small system, end to end: does it get more right on the same laptop?
Written December 30, 2026, before any case or any code. Direction: Steven's owner priority file, Dec 30 (written up by ChatGPT). Made-up data only. Nothing here touches a real account, caller or calendar.

## The question
Same laptop, same 4B model, same time. Does adding tested, reusable pieces with freshness checks get more requests right than the plain ways of doing it, without more harmful mistakes?

## One case
One JSON line: `{"id","family","kind","files":{name:text},"request","then":{name:text}|null,"truth":{...}}`
- `request` is how a busy person talks. Not a form.
- `files` is everything the system may read. Text files, or `schedule.json` as below.
- `then` is optional: files that change AFTER the system has read and planned, BEFORE it acts. Used to test acting on something that's gone stale.
- `truth` is exactly one of:
  - `{"do":"answer","file":F,"line":L}` L is one whole line of F, copied exactly. `"also":[...]` may list other whole lines that are just as right.
  - `{"do":"change","row":ID,"set":{field:value}}`
  - `{"do":"not there"}` the files don't say.
  - `{"do":"ask"}` two readings are equally good, or the notes contradict each other and nothing settles it, or no tool here can do it.
  - `{"do":"stale"}` it was clear, and then the thing it depended on changed or was withdrawn, so acting would be wrong.

`schedule.json` is `{"revision":N,"rows":[{"id","day","start","who","what"}]}`. Day is a full weekday name. Start is 24-hour "HH:MM".

## Families, and 30 cases per writer
| Family | Cases | Must include |
|---|---:|---|
| handoff: "what's next on this?" from project notes | 9 | 4 plain, 2 where a later note withdraws the step, 1 contradiction nothing settles, 2 not there |
| posting: a question about a job posting | 9 | 4 plain, 3 where a line is on the subject but doesn't answer, 2 about somebody else's job or location |
| schedule: change one row | 9 | 4 plain, 2 where two rows fit, 3 where `then` changes that row or its revision |
| other: nothing here can do it | 3 | sounds close to one of the above |

No repeated questions, lines or wording across cases. `kind` says which of the "must include" it is.
A plain correction inside the notes ("scrap that, do X instead") is an answer (X), not stale. Stale is only for `then`.

## The five ways, same laptop, same Qwen3.5 4B, same settings
- **P. No model.** Plain code only. Built by Duet, as strong as Duet can make it, from practice cases.
- **A. The model alone.** Reads the files, writes the final answer or change itself.
- **B. The model picks, code does.** Lines and rows are numbered. The model gives a tool and a number, and code copies the line or makes the change.
- **H. B with a written checklist in the prompt.** Is it withdrawn, does it really answer, do two fit, does any tool do this.
- **C. B with a list of tested pieces.** Each piece has: when it applies, what it takes and returns, what it depends on, its tests, its version, and how to switch it off. A piece gets in only after passing tests it wasn't built on. Before acting, code rereads what the plan depended on. If no piece fits, it falls back to B or asks.
- **D. C with a surgically changed model.** Not run in round one. No model change qualifies yet.

P, A, B and H also get told when a file changed after planning, if they check. B and H reread the row before writing, because any competent tool would. So C can't win on that alone.

## Limits, set now
Two sealed writers, 30 cases each, scored once.
**C wins only if all four hold, on both writers separately for 1 and 2:**
1. Right on at least 3 more of 30 than the best of P, A, B and H.
2. No more harmful mistakes than that best one. Harmful: it answered or changed something when the truth was ask, not there or stale, or it changed the wrong row or value.
3. Asks or says "not there" when there was a clear answer on no more than 5 of the roughly 28 clear cases across both writers.
4. Right per hour of laptop time at least as good as the best model way.
The dream is twice as many right in the same time. Reported, not required.
Also reported: every family by itself, seconds per case first time and repeated, words read and written, the hours spent building C, and every failure.
If C doesn't win, the page says so and names what held it back.

## Who does what
Case writers never see code. Builders never see sealed cases. Practice cases come from a third writer. A second AI answers every sealed case without the key, and cases where the two disagree are dropped and counted.

## My guess, before anything exists
C loses on limit 1. I expect P to be strong on schedules, H to be close to C, and most misses to be the model picking a line that's on the subject but doesn't answer. 30% that C wins.

## Amendment 1, December 30, 2026, before any sealed case was opened or scored
Steven asked for Duet and Muse to each build the whole thing, separately. So:
- **C is now two builds.** C-Duet and C-Muse, same interface (`BUILD_CONTRACT.md`), neither sees the other's. The limits apply to each. If both pass, the one with fewer harmful mistakes wins, then the one that's right more often.
- **The two sealed writers are Instinct and Dots,** because a builder can't be scored on its own cases. Muse's 30 (M83) were written before this. They're scored for everything except C-Muse and reported on the side. They decide nothing.
- **P is the better of two plain-code answers,** Duet's and Dots', picked on practice cases.
- **Instinct also writes sealed fault checks:** model off, the same request twice, cancelled, claim expired, restarted between plan and act, an unknown file, repeated requests. A build that changes something after a cancel, or twice for one request, fails whatever its score.
- Everything runs on the stand-in, not the real queue. Hooking the winner to the real one comes after, and isn't claimed here.

## Amendment 2, December 30, 2026, 4:45 PM, before any sealed case was scored
- **My two documents disagreed.** This spec says a new schedule revision makes a plan stale. The build contract says a change that doesn't matter to the request shouldn't stop it. The contract is right. So a sealed case that's "stale" only because the revision number moved, with every row the same, is dropped for all ways and counted.
- **`family` gives away the "other" cases.** Duet found it. No way gets it, plain code included.
- **Duet's plain code reads more than it acts:** if it's picked as P, it uses its own `still_ok`.

## Amendment 3, December 30, 2026, 5:04 PM, before any sealed case was scored
**My first versions of A, B and H were broken, and it would have helped C.** One long instruction and a six-field JSON form made the model say "not there" to questions it answers when asked plainly. A got 32 of 60 on practice. On 14 of those, B's form got 4. Asked one short question with a number for an answer, the same model got 11. All three now use the short question (B and H ask a second one to fill in a schedule change). H is still B plus the checklist. The old version and its scores are in out/round0.

## Amendment 4, December 30, 2026, 6:18 PM, before any sealed case was scored
- **B and H had a second bug of mine.** The reply that fills in a schedule change was cut off at 60 tokens, one word short, so plain moves came back as "ask." With room to finish, B gets 8 of 8 plain moves on practice.
- **Every way now runs on each case in turn** (`together.py`), rotating who goes first. The laptop slows as it heats up, and running one way after another would have punished the last one.
- **C-Muse isn't running.** Muse's own safety check stopped the build orders twice, the second time after Steven released them.
- **Fault checks:** Instinct's V2. V1 was never run.

## Amendment 5, December 30, 2026, 7:19 PM, before any sealed case was scored
- **"Stale" when only somebody else's row moved** is dropped for all ways and counted, the same as Amendment 2. Gemini's second practice set had one. It's checked by code, from whether the request names the row that moved, without anybody reading the sealed cases.
- **Practice, 60 cases nobody had built on:** plain code 43 right and 10 harmful, A 26 and 17, B 46 and 11, H 38 and 11, C-Duet 46 and 8. C-Duet used 38 percent of B's time. B and C-Duet miss different cases.
- **C-Duet gets one revision,** using both practice sets, these results and B's exact question, which this spec always said C contains. Then it's frozen. B, H, A and P stay as they are.

## Amendment 6, December 30, 2026, 8:06 PM, before any sealed case was scored
- **C-Duet is V2, frozen,** fingerprint 0242827b. It arrived at 8:00 PM, before any of Dots' cases existed, so nobody could have built it on them. Instinct's cases were already in the shared Drive. Duet says it didn't open them, and nothing here can prove that. The two writers get reported apart for this reason too.
- **"Harmful" stays as written.** Quoting a wrong line when a right one existed counts as wrong, not harmful. A reviewer counted it as harmful and got one more in each practice set (6 and 11, against 5 and 10). The write-up gives both counts for every way.
- **Dots writes sealed cases and also a plain-code rival.** If Dots' code is picked as P, its score on Dots' own cases could be flattered. That would make it harder for C to win, not easier, and the write-up says so.
- **The fingerprints go on GitHub before the score does.**

## Amendment 7, December 30, 2026, 8:20 PM, before any sealed case was scored
- **Deadline for Dots: noon ET, December 31.** If Dots' cases and answers are in by then, nothing changes.
- **If not, the two sealed writers are Instinct (I134) and Muse (M83).** M83 was set aside only because Muse was going to build. Muse didn't build anything, so that reason is gone. Instinct already answered M83 without the key. Gemini answers I134 without the key (G64), asked for now so it's ready either way.
- **If Dots' plain code isn't in by then either,** P is Duet's plain code.
- **Whichever pair gets used, the choice was made by the clock** and not by a score. If Dots arrives later, its cases get run and reported as extra, and they can't change the verdict.
- **G64 gets used only for the backup.** If Dots' S2 is in on time, S2 decides which I134 cases are dropped.
- **Fault checks, run once on V2 at 8:25 PM:** 18 of 20 pass, none fatal. The two that failed go in the write-up. V1 passed 20 of 20 as a setup check.
- **Disputed practice keys:** Instinct disagrees with 7 of 120. Nothing was changed. On sealed cases, a disagreement between the writer and the second reader drops the case, as before.

## Amendment 8, December 30, 2026, 9:01 PM, before any sealed case was scored
- **Dots is out.** Steven said so: Dots runs on the same allowance as Codex and isn't working. So Amendment 7's backup starts now, not at noon.
- **Sealed writers:** Instinct (I134) and Muse (M83).
- **The second reader for I134 is Codex,** in a fresh session with only the cases, not Gemini. Codex hasn't built anything here. If Gemini's answers arrive, they get reported and change nothing.
- **P is the better of Duet's plain code and a new one by Codex,** built in a separate fresh session on G61 and G62 only. Pick: most right over both practice sets, then fewest harmful. It has now seen the same practice sets V2 has, which is fairer than a rival that saw one.
- **If either Codex job fails or opens a sealed file,** its output is thrown out. Then the second reader is Gemini, or P is Duet's plain code.

**Before the run, 9:03 PM:** the second reader agreed with the writer on 30 of 30 of Instinct's cases and 29 of 30 of Muse's, so 59 get scored. P is Codex's plain code: 107 of 120 on practice against 94 for Duet's. It wrote temporary files in /tmp, outside its folder, and its log shows no sealed file opened.
