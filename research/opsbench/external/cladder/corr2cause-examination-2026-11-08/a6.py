exec(open('C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8/load.py').read())
print(collections.Counter((x['template'],x['hyp'][0],x['hyp'][1]<x['hyp'][2]) for x in items))
p=ORD[37]; v=by[p]
print(p[0]); print(' '.join(a+'>'+b for a,b in sorted(v[0]['ws'][0])))
print('row order sample:')
for x in v[:30]: print(x['row'],x['template'],x['hyp'],'key',x['key'],'rule',x['rule'])
print()
for k in ['direct_cause','indirect_cause','cause_through_another','common_effect','common_cause']:
    print(k,[ (x['hyp'][1]+x['hyp'][2],x['key'],x['template'][:6]) for x in v if x['hyp'][0]==k])
