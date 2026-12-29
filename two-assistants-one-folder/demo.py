#!/usr/bin/env python3
"""Made-up story only. Creates a fresh demo folder; never overwrites existing work."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dir",default="demo-folder")
    args=p.parse_args()
    root=Path(args.dir)
    if root.exists():
        print("Choose a fresh demo folder; existing folders are never overwritten.",file=sys.stderr)
        return 2
    root.mkdir(parents=True)
    (root/"tasks").mkdir()
    (root/"work").mkdir()
    (root/"log.jsonl").write_text("")
    for id,title,approval,next_step in [
        ("sample-card","Make a fictional reading card",False,"Build a tiny card with title and one checked fact."),
        ("sample-list","Prepare fictional sample checklist",True,"Leave the checklist for approval before use.")]:
        (root/"work"/id).mkdir()
        data=dict(id=id,title=title,owner=None,revision=0,status="ready",
                  done_when=["Contains title and a checked fact"],next_step=next_step,evidence=[],needs_approval=approval)
        (root/"tasks"/(id+".json")).write_text(json.dumps(data,indent=2)+"\n")
    script=Path(__file__).with_name("handoff.py")
    def call(*args,expected=0):
        display=["python3","handoff.py",*args,"--dir",str(root)]
        print("$ "+shlex.join(display),flush=True)
        r=subprocess.run([sys.executable,str(script),*args,"--dir",str(root)],capture_output=True,text=True)
        print(r.stdout,end="")
        if r.stderr:
            print(r.stderr,end="",file=sys.stderr)
        print(f"exit={r.returncode}",flush=True)
        if r.returncode!=expected:
            raise RuntimeError(f"Expected exit {expected}, received {r.returncode}")
    print("MADE-UP STORY: Maple, Fern and Kite are fictional assistant labels. No assistants were invoked.")
    print("Brief: two synthetic tasks, one requiring person approval.")
    call("take","sample-card","--as","Fern")
    card=root/"work"/"sample-card"/"card.txt"
    card.write_text("Reading card\n")  # intentionally defective
    call("submit","sample-card","--as","Fern","--revision","1","--evidence","card.txt")
    call("review","sample-card","--as","Maple","--reject","Card has no checked fact")
    call("take","sample-card","--as","Fern")
    call("submit","sample-card","--as","Fern","--revision","1","--evidence","card.txt",expected=2)
    card.write_text("Reading card\nChecked fact: a triangle has three sides.\n")
    call("submit","sample-card","--as","Fern","--revision","2","--evidence","card.txt")
    call("review","sample-card","--as","Maple","--pass")
    call("take","sample-list","--as","Fern")
    call("pause","sample-list","--as","Fern","--left","Title done; add checked item")
    call("resume","sample-list","--as","Kite")
    task=json.loads((root/"tasks"/"sample-list.json").read_text())
    assert task["next_step"]=="Title done; add checked item"
    (root/"work"/"sample-list"/"list.txt").write_text("Checklist\nChecked fact: a square has four sides.\n")
    call("submit","sample-list","--as","Kite","--revision","2","--evidence","list.txt")
    call("review","sample-list","--as","Fern","--pass",expected=2)
    call("review","sample-list","--as","Maple","--pass")
    call("report")
    print((root/"REPORT.md").read_text(),end="")
    print("The second task is waiting for a real person's decision; this demo ends before making it.")
    print("The next command, only when the person actually decides yes (still fictional data):")
    print(shlex.join(["python3","handoff.py","approve","sample-list","--person","DemoPerson","--dir",str(root)]))
    return 0

if __name__=="__main__":
    sys.exit(main())
