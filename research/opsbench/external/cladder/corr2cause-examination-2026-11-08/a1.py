import json,csv,collections,sys,hashlib,re
sys.dont_write_bytecode=True
D='D:/worldparts-data/external/corr2cause/'
for f in ['test.csv','dev.csv']:
    print(f,hashlib.sha256(open(D+f,'rb').read()).hexdigest())
recs=[json.loads(l) for l in open('D:/worldparts-data/external/cladder-work/confirm/controls/corr2cause/items.jsonl',encoding='utf-8')]
rows=list(csv.DictReader(open(D+'test.csv',encoding='utf-8',newline='')))
bad=[r for r in recs if not r['key_equals_rule']]
print(len(recs),len(bad))
print(collections.Counter((r['template'],r['n_variables'],r['key'],r['rule_from_premise']) for r in bad))
print(collections.Counter((r['template'],r['n_variables']) for r in recs))
for r in bad[:40]:
    print(r['row'],r['template'],r['n_variables'],'key',r['key'],'rule',r['rule_from_premise'],'wit',r['witnesses'],'true_in',r['hypothesis_true_in'])
