import sys; sys.path.insert(0,'C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8')
from common import *
items=load()
for it in items:
    ws,_=c.witnesses(it['names'],it['stmts']); it['ws']=ws
    it['rule']=int(all(c.holds(g,it['hyp']) for g in ws))
by=collections.defaultdict(list)
for x in items: by[(x['names'],x['stmts'])].append(x)
ORD=sorted(by,key=lambda p:(len(p[0]),by[p][0]['split'],by[p][0]['row']))
