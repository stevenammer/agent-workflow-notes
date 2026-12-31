# How I build things with AI agents

One person, one cheap laptop (Intel N100), a Claude subscription, a Codex subscription, and a shared Drive folder.
This page was drafted by Claude from the build record. Numbers come from one project, [Ammerland](https://github.com/stevenammer/ammerland).

## The loop
1. I say what I want, usually in one rough sentence.
2. The cheapest worker that can do it gets it: a local model for small chores, free API tiers for sorting and search, Codex for well-specified builds, Claude for judgment and checking.
3. A separate agent writes tests the builder never sees. "Done" is supposed to mean those pass.
4. Each worker writes its status to the Drive folder, so the next one can pick it up.
5. Nothing ships, installs or publishes until I say so.

## What worked
- **Delegating builds.** Features arrived quickly from short specs.
- **Unseen tests.** On the last three features all three failed the first round. They caught a missing object in a room and wrong text on a parent screen. The third failure was a mistake in the spec itself.
- **Keeping failures in the record.** A script that installed after its own backup failed is written up in the study, not quietly dropped.

## What didn't
- **The test rule was mostly not enforced.** Before the last day, only 1 of 7 unseen test suites had ever recorded a pass.
- **I was the message bus.** 35 of 108 prompts were kicking, refilling or polling agents.
- **Setup ate time.** 26 of 108 prompts were cables, permissions, PINs and installs.
- **"Tests pass" from a builder** only covers the builder's own run.
- **Unseen tests stop being unseen** once the fixer reads them.

## What I'd change
- Block "done" in the tooling until the unseen suite passes.
- One queue file that workers read on a schedule, instead of me poking them.
- A preflight checklist for cables, sign-ins and permissions.

## Limits
One person, one project, about three days, different models doing different jobs. It can't rank the models.

Try it yourself: [two AI assistants sharing one folder](two-assistants-one-folder/README.md). A builder, a reviewer, and a person who has the last word. It takes about five minutes.

One small test: [does telling the builder one missing rule fix it?](one-missing-rule/README.md) Can't tell.

Another: [do learned steps beat a plain checklist?](learned-steps/README.md) No by the rule set in advance, though they sometimes scored higher. Both missed most of it.

And one that worked: [can a small model on a cheap laptop tell you what changed?](what-changed/README.md) Good reports on 46 of 61 made-up folders, and misleading on 5.

The newest: [can plain code tell when a fact has gone out of date?](does-the-fact-still-hold/README.md) Yes when the line it came from changes. When somebody adds a new line that contradicts it, the better of two builds caught 14 of 30.

The big one: [do tested pieces make a small laptop assistant better?](one-small-system/README.md) Faster, yes: 43% of the time. More right, no: 43 of 59 against 45.

Local model picks and speed tests: [n100-compute-notes](https://github.com/stevenammer/n100-compute-notes).
