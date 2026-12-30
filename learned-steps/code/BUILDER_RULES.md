# D31 rules, written before any run (Dec 30, 2026)
- Format: SPEC_WHAT_CHANGED_TEST.md.
- Families: 10. practice = 200 situations (20 per family). The families "move" and "research" are held out: ways 3 and 4 learn only from the other 160, and ways 2 and 5 are tuned only by reading those 160.
- Phrasing: each signal kind has 12 wordings. Tuned families draw 0-7, held-out families draw 4-11.
- Third set: written by a helper that sees the spec and nothing else, after the five ways are frozen.
- One flag = (source, kind). Score = precision, recall, F1, false alarms per ordinary day, first-right. Reported per family.
- "4 beats 5 and 3" means: F1 on held-out families at least 0.05 above both, with no more false alarms on ordinary days. Same test on the third set.
- First priority in my sets: order, failure, deadline, claimed_approval, stuck, empty_success, blocked, withdrawn, conflict, stale.
- Deadline = due within 48 hours and no file dated today mentions it. Stuck = running with no output for over 6 hours. Conflict flags the later of the two sources.
# Guess before running
Held-out F1: way5 0.75, way4 0.65, way3 0.45, way2 0.35, way1 0.10. I expect 4 NOT to beat 5.
