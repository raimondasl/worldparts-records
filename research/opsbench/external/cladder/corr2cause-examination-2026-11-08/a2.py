import json,csv,sys
D='D:/worldparts-data/external/corr2cause/'
recs=[json.loads(l) for l in open('D:/worldparts-data/external/cladder-work/confirm/controls/corr2cause/items.jsonl',encoding='utf-8')]
rows=list(csv.DictReader(open(D+'test.csv',encoding='utf-8',newline='')))
for i in [115,285,321,458,574,920]:
    r=recs[i]; print('=====',i,r['template'],'key',r['key'],'rule',r['rule_from_premise'],'wit',r['witnesses'],'true',r['hypothesis_true_in'],r['n_statements'])
    print(rows[i]['input']); print(r.get('example_witnesses'))
