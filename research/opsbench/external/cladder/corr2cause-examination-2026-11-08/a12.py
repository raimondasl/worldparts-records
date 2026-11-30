exec(open('C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8/load.py').read())
import readings,json
M=json.load(open('C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8/mismatches.json'))
inM={(m['split'],m['row']) for m in M}
for s in ('test','dev'):
    n=0
    for x in items:
        if x['split']==s and x['hyp'][0]=='cause_through_another' and x['key']==1:
            _,a,b=x['hyp']
            strict=all(readings.anc(g,a,b) and (a,b) not in g for g in x['ws'])
            if not strict and (s,x['row']) not in inM: n+=1
    print(s,'"causes something else" key 1, not ancestor-excluding-parent in every graph, outside the mismatches:',n)
    g=[m for m in M if m['split']==s]
    print(s,len(g),collections.Counter(m['grp'] for m in g),'lookup by key',collections.Counter(m['key'] for m in g if m['grp'].startswith('B')),'lookup by template',collections.Counter(m['template'] for m in g if m['grp'].startswith('B')))
# the worked examples, their premises' graphs
for r in (285,934,970):
    x=next(y for y in items if y['split']=='test' and y['row']==r)
    print(r,x['template'],x['hyp'],'key',x['key'],'frozen',x['rule'],'graphs',len(x['ws']),' '.join(a+'>'+b for a,b in sorted(x['ws'][0])))
