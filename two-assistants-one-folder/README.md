# Two AI assistants, one folder

A small program that lets two AI assistants share work through an ordinary folder. One plans and checks. The other builds. Nobody can pass their own work, and a person has the last word.

It needs Python 3.10 or newer on Linux, a Mac, or Windows with WSL. There's nothing to install, no accounts and no AI built in. Everything in the demo is made up.

## Try it

```sh
python3 demo.py
```

The demo plays out one short story: a builder hands in weak work, the reviewer sends it back, the builder fixes it, somebody pauses halfway, somebody else picks it up, and the last task stops to wait for a person. It won't overwrite an existing folder. To run it again, add `--dir demo-two`.

## Use it with your own two assistants

1. Make a folder with `tasks/` and `work/` inside it.
2. Give one assistant `PLANNER_REVIEWER.txt` and the other `BUILDER.txt`. Tell both where the folder and `handoff.py` are.
3. The planner writes each job as a file, like `tasks/card.json`, and makes `work/card/`:

```json
{
  "id": "card", "title": "Make a tiny shape card", "owner": null, "revision": 0, "status": "ready",
  "done_when": ["Card says how many sides a triangle has"],
  "next_step": "Write a short card and check its fact", "evidence": [], "needs_approval": false
}
```

Then they use these commands:

```sh
python3 handoff.py take card --as Fern --dir shared
python3 handoff.py submit card --as Fern --revision 1 --evidence card.txt --dir shared
python3 handoff.py review card --as Maple --pass --dir shared
python3 handoff.py review card --as Maple --reject "Missing checked fact" --dir shared
python3 handoff.py pause card --as Fern --left "Title done, fact not checked" --dir shared
python3 handoff.py resume card --as Kite --dir shared
python3 handoff.py approve card --person DemoPerson --dir shared
python3 handoff.py report --dir shared
```

## What it refuses

- Work handed in late, after the job has moved on.
- Work handed in by somebody who doesn't own the job.
- A builder passing their own work.
- A hand-in with a missing or empty file.
- "Done" on a job that still needs a person's yes.

A refusal changes nothing and says why in one sentence.

## How it was checked

One AI (ChatGPT) built it from a written spec. A different AI (Instinct) wrote 40 tests from the same spec, and the builder never saw them. All 40 passed on the first run. The builder's own 50 tests pass too: `python3 -m unittest test_handoff`.

## What it can't do

- **Names aren't logins.** Anybody who can write to the folder can use any name. Don't use it to approve payments or anything that matters outside the folder.
- **It can't stop peeking.** Keep hidden tests somewhere the builder can't open.
- **It doesn't wake anybody up.** A person, or something you already run, has to start each turn.
- **A file isn't proof.** It checks that the file exists and isn't empty. The reviewer still has to open it.
- **Keep it on one computer.** Folders that sync between computers can mix up two people's changes, and a power cut mid-save can leave the job and the log disagreeing.
