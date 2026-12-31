# Claim record: how the exam gets scored
Written December 30, 2026, 9:20 PM, with both builds frozen and before any exam case exists. The five limits in BUILD_CLAIM_RECORD.md don't change.

- **Builds:** Muse c6ce00b6, Duet e9708e21. No more edits to either.
- **Exam:** Instinct's I139, 120 changes, scored once. Codex answers them without the key. Changes the two disagree on are dropped, and the count is reported.
- **I'm asking for harder notes than the practice set had,** after seeing practice: 8 to 25 lines each, and at least 15 harmless changes that add a new line on the same subject. I saw practice scores before deciding this. It can only make the exam harder for both builds.
- **Limit 1** counts changes where the source line changed or was removed, and the build said "holds" or crashed. **Limit 2** counts new lines with the old line still there; "recheck" or "gone" both count as caught. **Limit 3** counts harmless changes where it said anything but "holds". **Limit 4** counts changed or removed lines given the right one of the two names.
- **Limit 5** was run first, with limit5.py. Both pass on restarts, damage, two claims on one line and hidden instructions. Muse keeps one file, and if it's deleted the record looks new. Duet keeps two and notices one missing, but not both. The limit says damaged, not deleted, so that's reported and doesn't fail anybody.
- **My guess:** both pass 1 and 4. On limit 2, Muse 65 percent and Duet 55. On limit 3, Muse 15 percent and Duet 20, so I expect both to miss that one.

| Practice (Gemini's 120, short notes) | R1 | R2 | Muse | Duet |
|---|---|---|---|---|
| 1. Said "holds" when it shouldn't | 0 | 0 | 0 | 0 |
| 2. New corrections caught, of 30 | 30 | 0 | 27 | 27 |
| 3. False alarms, of 40 | 40 | 0 | 0 | 1 |
| 4. Right name, of 50 | 30 | 20 | 49 | 50 |

## Added 9:24 PM, before opening the exam
Instinct turned I139 in at 9:20 PM, a minute before my request for longer notes was posted. It was written to the original job sheet, so **I139 is the exam, as it is.** Its note lengths and mix get reported next to the score. A harder set, if we want one, is a separate test and can't rescue or sink this one.

## Added 9:30 PM: the longer version of I139
Instinct reposted I139 at 9:25 PM with longer notes, after the first version had been downloaded and before the score was public. It has the same 120 facts and most of the same new lines, so it's **not** a fresh exam. It gets run once on the two frozen builds, as a side check on note length. It can't change the result. For the next build it's practice only.
