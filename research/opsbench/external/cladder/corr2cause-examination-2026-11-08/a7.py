exec(open('C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/share/o8/load.py').read())
import readings; R=readings.R
for split in ('test','dev','all'):
  print('---',split)
  for k in R:
    sub=[x for x in items if x['hyp'][0]==k and (split=='all' or x['split']==split)]
    for name,f in R[k].items():
        mis=[x for x in sub if int(all(f(g,x['hyp'][1],x['hyp'][2]) for g in x['ws']))!=x['key']]
        print(f'{k:22s} {name:18s} items {len(sub):4d} mismatches {len(mis):3d}  key1/rule0 {sum(x["key"]==1 for x in mis):3d}  key0/rule1 {sum(x["key"]==0 for x in mis):3d}')
