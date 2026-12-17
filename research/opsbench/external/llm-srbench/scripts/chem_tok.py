import re, collections, pyarrow.parquet as pq
D = 'D:/worldparts-data/external/llm-srbench-data'
t = pq.read_table(f'{D}/data/lsr_synth_chem_react-00000-of-00001.parquet').to_pylist()
toks = collections.Counter()
for r in t:
    for m in re.findall(r'[0-9.]+(_[A-Za-z0-9]+)', r['expression']):
        toks[m] += 1
print('suffix tokens:', dict(toks))
print('expressions with no suffix token:', sum(1 for r in t if not re.search(r'[0-9.]+_[A-Za-z0-9]+', r['expression'])))
for r in t[:4]:
    print(r['name'], '|', r['expression'])
print('symbols sets:', collections.Counter(tuple(r['symbols']) for r in t))
