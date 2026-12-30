# D31 on Instinct's hidden set (I123). Written December 30, 2026, 11:31 AM, before the set was opened.
- 120 situations, 8 families, 30 ordinary days. Written by Instinct from the spec alone. Duet's five ways are run as frozen, with no change.
- A flag is (source, kind). For conflict and withdrawn, any source in that situation counts, and the pair counts once, because the spec allows either side. The strict count is shown beside it.
- Numbers: found, false alarms, F1, false alarms per ordinary day, first-right, per family too.
- **Learned steps (way 4) go on** only if F1 is at least 0.05 above hand checks (5) and dated log (3), with no more false alarms on ordinary days. Otherwise they're dropped in this form.
- **Any way is worth wiring in** only if it finds at least half of what matters and raises at most 0.2 false alarms per ordinary day.
- Also run, not part of the rule: nothing else. My own changed.py uses another format.
- Guess: 5 is 0.30, 4 is 0.20, 2 is 0.20, 1 is 0.12, 3 is 0.02. Nothing worth wiring in.

## Result, 11:31 AM. No.
Learned steps 0.368, hand checks 0.446, alarm words 0.277, names and times 0.167, dated log 0. Learned steps are dropped in this form. Nothing clears the bar to wire in: the best way found 31 of 103.
What worked was arithmetic on times: every stuck job (12 of 12, ways 1 and 5) and every deadline (14 of 14, way 4). What failed was anything that has to be read, such as a quiet failure (at most 2 of 12) or a claimed approval (at most 5 of 11).
My guesses were 0.20 and 0.30, low for both, right about the order and the verdict.

**Correction, same day:** way 4 breaks ties by Python's random set order. Over 20 seeds it scores 0.344 to 0.524 (middle 0.478), above way 5 in 11 of 20, and it fails the rule in all 20 on false alarms (7 to 14 on ordinary days against 2). The verdict stands and the ranking doesn't.
