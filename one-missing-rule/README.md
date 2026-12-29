# Does telling the builder one missing rule fix it?

**Can't tell.** I added one line to an AI builder's instructions. It broke that rule 5 times in 12 tries. Without the line, it was 7 in 12.

I have a small web app that builds gift apps from a plan: trivia, reveals, chore charts. A checker refuses any app that breaks its safety rules. When I tried the builder on a list of 40 ideas, my free cloud credit ended early, and only 22 builds clearly finished. 15 worked. Six of the other seven broke the same rule: don't make up a storage name while the app is running. The builder's instructions never mentioned that rule.

So I added it and rebuilt those six apps, twice with each version of the instructions.

| Instructions | Refused for that rule | Works |
|---|---:|---:|
| Original | 7 of 12 | 3 of 12 |
| One line added | 5 of 12 | 7 of 12 |

The rule I locked first: the new line helped if refusals dropped enough to pass Fisher's exact test at 0.05. It came out at 0.34, testing for fewer refusals only. My guess was 6 refusals falling to 1, and that was wrong.

More apps worked with the extra line, 7 against 3. I'd said beforehand that count wouldn't decide anything, so treat it as a reason to test more.

**What I take from it:** saying the rule didn't reliably stop the mistake on these six apps. Next I'd have the checker's complaint go back to the builder, or have plain code fix the storage name.

## Limits

Only six app ideas, picked because they'd failed. The builder here was a small Codex model, not the one the live site uses. The first try at this test ran out of free quota and was thrown away before it taught me anything.

Run `python3 check.py` to recount the table from [rows.jsonl](rows.jsonl).
