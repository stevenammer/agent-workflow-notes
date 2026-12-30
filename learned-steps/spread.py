"""Way 4 breaks ties by Python's random set order, so one run is one draw. This reruns it with 20 fixed seeds. The hidden set had already been scored once."""
import json,os,subprocess,sys,tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__))); PAIR={'conflict','withdrawn'}
K=[json.loads(l) for l in open('exam.jsonl')]; f=lambda L:{(('*' if x['kind'] in PAIR else x['source']),x['kind']) for x in L}
def score(p):
    A={r['id']:r for r in map(json.loads,open(p))}; tp=fp=fn=ofp=0
    for s in K:
        k,g=f(s['key']),f(A[s['id']]['flags']); tp+=len(k&g); fp+=len(g-k); fn+=len(k-g); ofp+=0 if k else len(g)
    return round(2*tp/(2*tp+fp+fn),3),tp,fp,ofp
for way in ('4','5'):
    R=[]
    for seed in range(20):
        with tempfile.TemporaryDirectory() as d:
            o=os.path.join(d,'o.jsonl'); subprocess.run([sys.executable,f'code/way{way}.py','exam.jsonl',o],env={**os.environ,'PYTHONHASHSEED':str(seed),'PYTHONDONTWRITEBYTECODE':'1'},check=True,capture_output=True); R.append(score(o))
    F=sorted(r[0] for r in R); print(f"way {way}: F1 {F[0]} to {F[-1]}, middle {(F[9]+F[10])/2:.3f}; found {min(r[1] for r in R)} to {max(r[1] for r in R)}; false alarms {min(r[2] for r in R)} to {max(r[2] for r in R)}; on ordinary days {min(r[3] for r in R)} to {max(r[3] for r in R)}")
    if way=='4': four=R
    else: five=R[0]
print('runs where way 4 passed the rule (0.05 above way 5, no more false alarms on ordinary days):',sum(r[0]>=five[0]+.05 and r[3]<=five[3] for r in four),'of 20; runs where it simply scored higher:',sum(r[0]>five[0] for r in four))
