import json,collections,sys,os; os.chdir(os.path.dirname(os.path.abspath(__file__)))
K=[json.loads(l) for l in open('exam.jsonl') if l.strip()]; PAIR={'conflict','withdrawn'}
def run(w,loose):
    A={r['id']:r for r in map(json.loads,open(f'out/{w}.jsonl'))}; R=collections.defaultdict(collections.Counter); kinds=collections.defaultdict(lambda:[0,0])
    for s in K:
        a=A[s['id']]; f=lambda L:{(('*' if loose and x['kind'] in PAIR else x['source']),x['kind']) for x in L}; k,g=f(s['key']),f(a['flags'])
        for z in ('ALL',s['family']):
            c=R[z]; c['tp']+=len(k&g); c['fp']+=len(g-k); c['fn']+=len(k-g)
            if not k: c['ord']+=1; c['ofp']+=len(g)
            else: c['bad']+=1; c['first']+=a.get('first')==s['first']
        for x in k: kinds[x[1]][1]+=1; kinds[x[1]][0]+=x in g
    return R,kinds
F=lambda c:2*c['tp']/max(1,2*c['tp']+c['fp']+c['fn'])
for loose in (True,False):
    print('EITHER SIDE COUNTS' if loose else 'STRICT')
    for w in '12345':
        R,k=run(w,loose); c=R['ALL']; print(f"way {w}: F1 {F(c):.3f} found {c['tp']} of {c['tp']+c['fn']}, false alarms {c['fp']}, on {c['ord']} ordinary days {c['ofp']} ({c['ofp']/max(1,c['ord']):.2f} a day), first right {c['first']} of {c['bad']}")
        if loose: print('   by family',{z:round(F(v),2) for z,v in R.items() if z!='ALL'}); print('   by kind',{z:f'{a}/{b}' for z,(a,b) in k.items()})
