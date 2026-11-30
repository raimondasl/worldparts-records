"""A certificate for H16bufhi (the trim family's interior world at primary hi; the run wrote none), built from the
record's row and the run's own interior-hi certificate as a template, for one labeller --verify. Data only."""
import json, copy
REC = r'D:/worldparts-data/labeller/runs/doconly-20261015-DB/records.jsonl'
CD = r'D:/worldparts-data/labeller/runs/doconly-20261015-DB/certs/0bc65c2_dev_ops-f3-002_a000/'
r = json.loads(open(REC, encoding='utf-8').read().splitlines()[0])
S = r['settings']['documented']
row = next(h for h in S['hypotheses'] if h['hid'] == 'H16bufhi')
buf = S['threshold']['readings']['primary']['families']['wrong_impeller_or_trim']['buffered'][0]['results'][0]
assert buf['hid'] == 'H16bufhi' and buf['start'] == 's1+bufhi'
tmpl = json.load(open(CD + 'documented-interior-hi-H19bufhi-s4+bufhi.json', encoding='utf-8'))
twin = json.load(open(CD + 'documented-interior-twin-world-H16bufhiT-s1+bufhi+T.json', encoding='utf-8'))
c = copy.deepcopy(tmpl)
th = row['theta']
c['world_delta'] = dict(faults=th['faults'], asbuilt=th['asbuilt'], f_dol=th['f_dol'], leaves=th['leaves'], sensor=th['sensor'])
c['search'] = dict(hypothesis_id='H16bufhi', hypothesis=row['H'], stage=row['stage'], start=row['start'], nfev=row['nfev'],
                   note='HAND-BUILT for a check; not written by the run')
c['metric'] = dict(kl=row['kl'], kl_pilot=row['kl_pilot'], kl_unprofiled=row['kl_unprofiled'], kl_symmetric=row['kl_symmetric'],
                   power=row['power'], exact_hard_rows=row['exact_hard_rows'])
c['grades'] = twin['grades']  # the same name sets (throttle + trim, both counted) against the same gold
c['gold_prime'] = None
c['hyp_faults'] = [['throttled_valve', None], ['wrong_impeller_or_trim', 'TP1']]
c['mag_bounds'] = buf['bounds']
c['role'] = 'interior-hi'; c['roles'] = ['interior-hi']
c['backs'] = []; c['backs_labels'] = ['primary/ln3:hi']
c['backs_family_labels'] = [['primary/ln3:hi', 'wrong_impeller_or_trim']]
c['backs_readings'] = {}
c['brackets'] = ['hi']
c['sides'] = row['sides']; c['n_sub'] = row['n_sub']; c['source'] = row['source']; c['forced'] = row['forced']
c['membership'] = None; c['profiled_bias'] = None; c['iso_both_bars'] = None; c['iso_claim'] = None
c['sensor_fault'] = None; c['sensor_bounds'] = None; c['sensor_bounds_kind'] = None
c['S'] = None; c['eps'] = None
json.dump(c, open('handcert/HANDBUILT-interior-hi-H16bufhi.json', 'w', encoding='utf-8'), indent=1)
print('written; mag_bounds', c['mag_bounds'], 'kl', c['metric']['kl'])
