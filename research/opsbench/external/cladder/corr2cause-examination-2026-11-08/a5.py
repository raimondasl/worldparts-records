import sys; sys.path.insert(0,'C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8')
from common import *
items=load()
for it in items:
    ws,_=c.witnesses(it['names'],it['stmts']); it['ws']=ws
    it['rule']=int(all(c.holds(g,it['hyp']) for g in ws))
by=collections.defaultdict(list)
for x in items: by[(x['names'],x['stmts'])].append(x)
ORD=sorted(by,key=lambda p:(len(p[0]),by[p][0]['split'],by[p][0]['row']))
for i in [24,30,32,37,12,16,23,25]:
    p=ORD[i]; v=by[p]; g=v[0]['ws'][0]
    print('==== premise',i,'edges',' '.join(a+'>'+b for a,b in sorted(g)))
    t=collections.defaultdict(dict)
    for x in v:
        k,a,b=x['hyp']; t[k][(a,b)]=(x['key'],x['rule'])
    for k in t:
        one=sorted(a+b for (a,b),(ke,r) in t[k].items() if ke==1)
        rul=sorted(a+b for (a,b),(ke,r) in t[k].items() if r==1)
        mis=[a+b+f'(key{ke},rule{r})' for (a,b),(ke,r) in sorted(t[k].items()) if ke!=r]
        print(f'  {k:22s} key1: {" ".join(one)}\n  {"":22s} rule1:{" ".join(rul)}\n  {"":22s} MIS: {" ".join(mis)}')
