import sys; sys.path.insert(0,'C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8')
from common import *
items=load()
for it in items:
    ws,_=c.witnesses(it['names'],it['stmts']); it['ws']=ws
    it['rule']=int(all(c.holds(g,it['hyp']) for g in ws))
by=collections.defaultdict(list)
for x in items: by[(x['names'],x['stmts'])].append(x)
ORD=sorted(by,key=lambda p:(len(p[0]),by[p][0]['split'],by[p][0]['row']))
def permtest(p,v):
    names=p[0]; best=[]
    for perm in itertools.permutations(names):
        m=dict(zip(names,perm))
        mis=0
        ws=v[0]['ws']
        for x in v:
            k,a,b=x['hyp']; h=(k,m[a],m[b])
            mis+= int(all(c.holds(g,h) for g in ws))!=x['key']
        best.append((mis,perm))
    best.sort(key=lambda t:t[0])
    return best
for i,p in enumerate(ORD):
    v=by[p]; names=p[0]
    bad=[x for x in v if x['rule']!=x['key']]
    sp=collections.Counter(x['split'] for x in v)
    # undirected skeleton of witnesses
    ws=v[0]['ws']
    comp=[e for e in ws[0] if all(e in g for g in ws)]
    undir=sorted({tuple(sorted(e)) for e in ws[0]}-{tuple(sorted(e)) for e in comp})
    line=f"{i:2d} n={len(names)} wit={len(ws):3d} items={len(v)} {dict(sp)} bad={len(bad)} compelled={''.join(a+b+' ' for a,b in sorted(comp))} undirected={''.join(a+'-'+b+' ' for a,b in undir)}"
    print(line)
    if bad:
        bp=permtest(p,v)
        print('    best perms',[(m,''.join(q)) for m,q in bp[:4]],'identity mis',len(bad))
