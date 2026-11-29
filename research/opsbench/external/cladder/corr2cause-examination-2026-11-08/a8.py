exec(open('C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8/load.py').read())
import readings; R=readings.R
best={'direct_cause':'edge','indirect_cause':'path>=2','cause_through_another':'path>=2','common_effect':'common_desc_avoid','common_cause':'common_anc_avoid'}
def H(g,h): k,a,b=h; return R[k][best[k]](g,a,b)
residual=[x for x in items if int(all(H(g,x['hyp']) for g in x['ws']))!=x['key']]
print('residual after readings',len(residual),collections.Counter(x['split'] for x in residual))
print(collections.Counter((len(x['names']),len(x['ws'])) for x in residual))
for x in residual:
    i=ORD.index((x['names'],x['stmts']))
    ws=x['ws']; tru=sum(H(g,x['hyp']) for g in ws)
    print(x['split'],x['row'],'prem',i,'n',len(x['names']),'wit',len(ws),'true_in',tru,x['hyp'],'key',x['key'])
