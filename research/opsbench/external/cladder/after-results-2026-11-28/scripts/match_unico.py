import csv, sys
csv.field_size_limit(10**9)
rows = {r['id']: r for r in csv.DictReader(open(sys.argv[1], encoding='utf-8'))}
txt = open(sys.argv[2], encoding='utf-8').read()
for qid in ('27383', '23996'):
    p = rows[qid]['prompt'].strip()
    print(qid, 'verbatim in UniCo text:', p in txt, '| label', rows[qid]['label'], rows[qid]['query_type'], rows[qid]['graph_id'])
    print('  reasoning:', rows[qid]['reasoning'].replace('\n',' | ')[:600])
