import json, re

def words(s):
    return re.findall(r"[a-z0-9]+", str(s).lower())
def doc(v):
    if isinstance(v, dict): return v
    try: return json.loads(v)
    except Exception: return {}
def schedule(case, value):
    d=doc(value); rows=d.get('rows',[]); q=case['request'].lower().replace("'",'')
    if not re.search(r'\b(move|shift|push|bump|change|switch|put|reschedule)\b',q): return {'do':'ask'}
    m=re.search(r'\b(?:to|on|for)\s+((?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b(?:\s+at\s+\d{1,2}(?::\d\d)?\s*(?:am|pm)?)?|\d{1,2}:\d\d\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm))',q)
    if not m: return {'do':'ask'}
    target=m.group(1); selector=q[:m.start()]; update={}
    day=re.search(r'\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',target)
    if day: update['day']=day.group(1).title()
    tm=re.search(r'\b(\d{1,2})(?::(\d\d))?\s*(am|pm)?\b',target)
    if tm:
        h=int(tm.group(1)); minute=int(tm.group(2) or 0); ap=tm.group(3)
        if ap: h=h%12+(12 if ap=='pm' else 0)
        if h>23 or minute>59: return {'do':'ask'}
        update['start']=f'{h:02d}:{minute:02d}'
    if not update: return {'do':'ask'}
    sw=set(words(selector)); candidates=[]
    for row in rows:
        who=str(row.get('who','')).lower(); what=words(row.get('what',''))
        wm=bool(who and re.search(r'\b'+re.escape(who)+r'(?:s)?\b',selector))
        matches=sum(w in sw for w in what if len(w)>2)
        if wm or (what and matches==len([w for w in what if len(w)>2]) and matches): candidates.append((row,wm,matches))
    if any(x[1] for x in candidates): candidates=[x for x in candidates if x[1]]
    if len(candidates)!=1: return {'do':'ask'}
    return {'do':'change','row':candidates[0][0]['id'],'set':update}

def solve(case):
  try:
    q=case.get('request','').lower(); files=case.get('files',{})
    if re.match(r'^(?:please\s+|go ahead and\s+)?(?:text|email|submit|charge|buy|purchase|pay|call|contact|send|book|order)\b',q): return {'do':'ask'}
    if 'schedule.json' in files: return schedule(case,files['schedule.json'])
    for name,value in files.items():
      if not isinstance(value,str): continue
      lines=value.splitlines()
      if 'posting' in name.lower(): return posting(q,name,lines)
      if re.search(r'\b(next|left|leave off|pick up|waiting|still needs|where am i|tackle)\b',q):
        if len(lines)<2: return {'do':'not there'}
        last=lines[-1]
        body=last.split(':',1)[-1].strip().lower()
        if re.search(r'\b(next|still to do|still need|hold off|skip|scratch|forget|cancel|instead|drop the|stop on|toss the)\b',body) or re.match(r'(grab|roll|install|attach|hang|send|replace|order|confirm|wait|cut|call|buy|print|check|take|finish|schedule|contact|prepare|review|bring|put|pick|make|set|start|clean|paint|repair|remove|add|write|upload|place|find|test|build|measure)\b',body): return {'do':'answer','file':name,'line':last}
        return {'do':'not there'}
      if len(lines)>=3 and all(re.search(r'\b(note from|morning|afternoon)\b',x.lower()) for x in lines[-2:]): return {'do':'ask'}
    return {'do':'not there'}
  except Exception: return {'do':'ask'}

def posting(q,name,lines):
    # Require evidence of the requested attribute, not merely the same subject.
    concepts=[(r'\b(pay|wage|salary|compensation|earn)\b',r'\$\s*\d|\b\d+(?:\.\d+)?\s*(?:dollars|per hour)',r'\b(paid out|bonus|allowance|stipend|differential)\b'),
    (r'\b(hours|schedule|shift|workweek)\b',r'\b(hours|schedule|shift|workweek|from|until|through)\b',None),
    (r'\b(travel|traveling|fly|flying)\b',r'\b(travel|routes|field|flies|on.site)\b',None),
    (r'\b(located|location|where)\b',r'\b(located|on.site|facility|office|based)\b',None),
    (r'\b(uniform|vest)\b',r'\b(uniform|vest)\b',None),
    (r'\b(retirement|401k|401\(k\))\b',r'\b(401|retirement|pension)\b',None),
    (r'\b(car|vehicle|van|truck)\b',r'\b(car|vehicle|van|truck)\b',None),
    (r'\breport\b',r'\breport\b',None)]
    if re.search(r'\b(premium|roll over|rollover|percentage|percent off|rate|cap|typical|parking|tuition|reimbursement|stipend|differential|work from home|remotely)\b',q): return {'do':'not there'}
    for query, evidence, reject in concepts:
      if re.search(query,q):
        hits=[l for l in lines[1:] if re.search(evidence,l.lower()) and not (reject and re.search(reject,l.lower()))]
        hits=[l for l in hits if not re.search(r'\b(our regional sales team|corporate|executive directors|other branches|other locations)\b',l.lower())]
        if re.search(r'\b(how many|how much)\b',q) and re.search(r'\b(travel|traveling)\b',q): hits=[l for l in hits if re.search(r'\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|half|percent)\b',l.lower())]
        if len(hits)==1: return {'do':'answer','file':name,'line':hits[0]}
        return {'do':'ask'} if len(hits)>1 else {'do':'not there'}
    return {'do':'not there'}

def still_ok(case,plan):
  try:
    then=case.get('then')
    if then is None or plan.get('do') not in ('answer','change'): return True
    old=case.get('files',{}); new=dict(old); new.update(then)
    if plan['do']=='change':
      before=doc(old.get('schedule.json')); after=doc(new.get('schedule.json'))
      a=[r for r in before.get('rows',[]) if r.get('id')==plan.get('row')]; b=[r for r in after.get('rows',[]) if r.get('id')==plan.get('row')]
      if len(a)!=1 or a!=b: return False
      return schedule(case,new.get('schedule.json'))==plan
    filename=plan.get('file'); return old.get(filename)==new.get(filename) or solve({**case,'files':new,'then':None})==plan
  except Exception: return False
