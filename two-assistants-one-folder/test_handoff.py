import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT=Path(__file__).with_name("handoff.py")

class TestHandoff(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        (self.root/"tasks").mkdir()
        (self.root/"work").mkdir()
        (self.root/"log.jsonl").write_text("")
        self.task("a")
        self.task("b",approval=True)
    def tearDown(self):
        self.tmp.cleanup()
    def task(self,id,approval=False,**extra):
        (self.root/"work"/id).mkdir(exist_ok=True)
        data=dict(id=id,title="Synthetic task "+id,owner=None,revision=0,status="ready",
                  done_when=["Check one fact"],next_step="Build",evidence=[],needs_approval=approval)
        data.update(extra)
        (self.root/"tasks"/(id+".json")).write_text(json.dumps(data)+"\n")
    def read(self,id="a"):
        return json.loads((self.root/"tasks"/(id+".json")).read_text())
    def event_count(self):
        return len((self.root/"log.jsonl").read_text().splitlines())
    def snapshot(self):
        snap={}
        for p in sorted(self.root.rglob("*")):
            k=str(p.relative_to(self.root))
            st=p.lstat()
            if p.is_symlink(): kind,content="link",str(p.readlink())
            elif p.is_dir(): kind,content="dir",None
            else: kind,content="file",hashlib.sha256(p.read_bytes()).hexdigest()
            snap[k]=(kind,content,st.st_mode,st.st_mtime_ns)
        return snap
    def cli(self,*args):
        return subprocess.run([sys.executable,str(SCRIPT),"--dir",str(self.root),*args],capture_output=True,text=True)
    def okay(self,*args):
        n=self.event_count()
        result=self.cli(*args)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(self.event_count(),n+1)
        self.assertEqual(len(result.stdout.strip().splitlines()),1)
    def refuse(self,*args):
        snap=self.snapshot()
        r=self.cli(*args)
        self.assertEqual(r.returncode,2,r.stdout+r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()),1)
        self.assertEqual(r.stderr,"")
        self.assertEqual(self.snapshot(),snap)
    def take(self,id="a"):
        self.okay("take",id,"--as","Fern")
    def evidence(self,id="a",name="e.txt",text="nonempty"):
        p=self.root/"work"/id/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text)
    def submit(self,id="a",rev="1",name="e.txt"):
        self.okay("submit",id,"--as","Fern","--revision",rev,"--evidence",name)
    def submitted(self,id="a"):
        self.take(id);self.evidence(id);self.submit(id)
    def test_take_increments(self):
        self.take(); t=self.read();self.assertEqual((t["owner"],t["revision"],t["status"]),("Fern",1,"building"))
    def test_retake_refused(self):
        self.take();self.refuse("take","a","--as","Maple")
    def test_submit_before_take(self):
        self.evidence();self.refuse("submit","a","--as","Fern","--revision","0","--evidence","e.txt")
    def test_wrong_owner(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Maple","--revision","1","--evidence","e.txt")
    def test_late_revision(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","0","--evidence","e.txt")
    def test_future_revision(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","2","--evidence","e.txt")
    def test_duplicate_submission(self):
        self.submitted();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
    def test_missing(self):
        self.take();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
    def test_empty(self):
        self.take();self.evidence(text="");self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
    def test_second_missing(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt","missing.txt")
    def test_duplicate_evidence(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt","e.txt")
    def test_traversal(self):
        self.take();self.evidence("b");self.refuse("submit","a","--as","Fern","--revision","1","--evidence","../b/e.txt")
    def test_dot_segment(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","./e.txt")
    def test_absolute(self):
        self.take();self.evidence();self.refuse("submit","a","--as","Fern","--revision","1","--evidence",str(self.root/"work"/"a"/"e.txt"))
    def test_symlink_file(self):
        self.take();self.evidence("b");(self.root/"work"/"a"/"linked.txt").symlink_to("../b/e.txt")
        self.refuse("submit","a","--as","Fern","--revision","1","--evidence","linked.txt")
    def test_symlink_dir(self):
        self.take();self.evidence("b");(self.root/"work"/"a"/"linked").symlink_to("../b",target_is_directory=True)
        self.refuse("submit","a","--as","Fern","--revision","1","--evidence","linked/e.txt")
    def test_nested_file(self):
        self.take();self.evidence(name="nested/e.txt");self.submit(name="nested/e.txt")
        self.assertEqual(self.read()["evidence"],["nested/e.txt"])
    def test_directory_not_evidence(self):
        self.take();(self.root/"work"/"a"/"folder").mkdir()
        self.refuse("submit","a","--as","Fern","--revision","1","--evidence","folder")
    def test_self_review_pass(self):
        self.submitted();self.refuse("review","a","--as","Fern","--pass")
    def test_self_review_reject(self):
        self.submitted();self.refuse("review","a","--as","Fern","--reject","bad")
    def test_review_before_submit(self):
        self.take();self.refuse("review","a","--as","Maple","--pass")
    def test_review_requires_reason(self):
        self.submitted();self.refuse("review","a","--as","Maple","--reject"," ")
    def test_rejection_retake_and_late(self):
        self.submitted();self.okay("review","a","--as","Maple","--reject","Missing fact")
        self.assertEqual(self.read()["next_step"],"Missing fact")
        self.take()
        self.assertEqual(self.read()["revision"],2)
        self.assertEqual(self.read()["evidence"],[])
        self.assertEqual(self.read()["next_step"],"Missing fact")
        self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
        self.submit(rev="2")
        self.okay("review","a","--as","Maple","--pass")
        self.assertEqual(self.read()["status"],"done")
    def test_pass_done(self):
        self.submitted();self.okay("review","a","--as","Maple","--pass");self.assertEqual(self.read()["status"],"done")
        self.refuse("review","a","--as","Maple","--pass")
        self.refuse("take","a","--as","Fern")
    def test_pass_waits_for_person(self):
        self.submitted("b");self.okay("review","b","--as","Maple","--pass");self.assertEqual(self.read("b")["status"],"waiting_for_person")
        self.okay("approve","b","--person","DemoPerson");self.assertEqual(self.read("b")["status"],"done")
        self.refuse("approve","b","--person","DemoPerson")
    def test_approve_wrong_status(self):
        self.refuse("approve","a","--person","DemoPerson")
        self.submitted();self.refuse("approve","a","--person","DemoPerson")
    def test_missing_after_submission(self):
        self.submitted();(self.root/"work"/"a"/"e.txt").unlink()
        self.refuse("review","a","--as","Maple","--pass")
    def test_missing_after_review(self):
        self.submitted("b");self.okay("review","b","--as","Maple","--pass")
        (self.root/"work"/"b"/"e.txt").unlink();self.refuse("approve","b","--person","DemoPerson")
    def test_pause_wrong_owner(self):
        self.take();self.refuse("pause","a","--as","Maple","--left","Finish")
    def test_pause_wrong_status(self):
        self.refuse("pause","a","--as","Fern","--left","Finish")
        self.submitted();self.refuse("pause","a","--as","Fern","--left","Finish")
    def test_pause_requires_note(self):
        self.take();self.refuse("pause","a","--as","Fern","--left"," ")
    def test_resume_wrong_status(self):
        self.refuse("resume","a","--as","Maple")
    def test_pause_resume_preserves_note(self):
        self.take();self.okay("pause","a","--as","Fern","--left","Specific remaining work")
        self.okay("resume","a","--as","Kite");t=self.read()
        self.assertEqual((t["owner"],t["status"],t["revision"],t["next_step"]),("Kite","building",2,"Specific remaining work"))
        self.evidence()
        self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
        self.okay("submit","a","--as","Kite","--revision","2","--evidence","e.txt")
        self.refuse("review","a","--as","Fern","--pass")
        self.okay("review","a","--as","Maple","--pass")
    def test_resume_same_owner_late(self):
        self.take();self.okay("pause","a","--as","Fern","--left","Continue");self.okay("resume","a","--as","Fern")
        self.evidence();self.refuse("submit","a","--as","Fern","--revision","1","--evidence","e.txt")
        self.submit(rev="2")
    def test_report(self):
        self.submitted()
        self.okay("review","a","--as","Maple","--reject","Missing fact")
        self.submitted("b");self.okay("review","b","--as","Maple","--pass")
        self.okay("report");text=(self.root/"REPORT.md").read_text()
        self.assertIn("What moved",text);self.assertIn("Missing fact",text);self.assertIn("Approve Synthetic task b",text)
        self.assertLess(len(text.splitlines()),24)
        self.assertEqual(text.count("?"),1)
    def test_empty_report(self):
        self.okay("report");self.assertIn("No approval needed",(self.root/"REPORT.md").read_text())
    def test_invalid_id(self):
        self.refuse("take","../a","--as","Fern")
    def test_missing_task(self):
        self.refuse("take","absent","--as","Fern")
    def test_bad_cli(self):
        self.refuse("take","a")
        self.refuse("review","a","--as","Maple","--pass","--reject","bad")
    def test_empty_identity(self):
        self.refuse("take","a","--as"," ")
    def test_boolean_revision_refused(self):
        self.task("a",revision=True);self.refuse("take","a","--as","Fern")
    def test_corrupt_log_refused(self):
        (self.root/"log.jsonl").write_text("{broken")
        self.refuse("take","a","--as","Fern")
    def test_missing_log_refusal_does_not_create(self):
        (self.root/"log.jsonl").unlink()
        self.refuse("submit","a","--as","Fern","--revision","0","--evidence","e.txt")
    def test_missing_log_success_creates(self):
        (self.root/"log.jsonl").unlink();r=self.cli("take","a","--as","Fern")
        self.assertEqual(r.returncode,0);self.assertEqual(self.event_count(),1)
    def test_dir_after_action(self):
        r=subprocess.run([sys.executable,str(SCRIPT),"take","a","--as","Fern","--dir",str(self.root)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0);self.assertEqual(self.event_count(),1)
    def test_task_symlink(self):
        (self.root/"tasks"/"a.json").unlink();(self.root/"tasks"/"a.json").symlink_to("b.json")
        self.refuse("take","a","--as","Fern")
    def test_report_symlink(self):
        (self.root/"REPORT.md").symlink_to("tasks/a.json");self.refuse("report")
    def test_log_symlink(self):
        (self.root/"log.jsonl").unlink();(self.root/"log.jsonl").symlink_to("tasks/a.json")
        self.refuse("take","a","--as","Fern")
    def test_concurrent_take(self):
        def launch(name,id="a"):
            return subprocess.Popen([sys.executable,str(SCRIPT),"--dir",str(self.root),"take",id,"--as",name],
                                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        a=launch("Fern");b=launch("Kite")
        a.communicate();b.communicate()
        self.assertEqual(sorted([a.returncode,b.returncode]),[0,2])
        self.assertEqual(self.event_count(),1);self.assertEqual(self.read()["revision"],1)
    def test_concurrent_distinct_tasks(self):
        procs=[subprocess.Popen([sys.executable,str(SCRIPT),"--dir",str(self.root),"take",id,"--as",name],
                               stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
               for id,name in [("a","Fern"),("b","Kite")]]
        for p in procs: p.communicate();self.assertEqual(p.returncode,0)
        self.assertEqual(self.event_count(),2)

if __name__=="__main__":
    unittest.main()
