"""v2: our frozen reading and our 33 disagreements against the corrected labels.
Sources: the confirmatory run's frozen output (items.jsonl), the examination's mismatches.json, and
the frozen control_corr2cause.py loaded unchanged to recompute the reading from the premise.
Usage: python -I -B -X utf8 v2_frozen.py ORIGINAL CORRECTED ITEMS_JSONL MISMATCHES_JSON CONTROL_PY OUT_JSON"""
import csv, importlib.util, json, sys, collections
sys.dont_write_bytecode = True

orig_p, corr_p, items_p, mm_p, control_p, out_p = sys.argv[1:7]


def labels(p):
    return [int(r['label']) for r in csv.DictReader(open(p, encoding='utf-8', newline=''))]


def texts(p):
    return [r['input'] for r in csv.DictReader(open(p, encoding='utf-8', newline=''))]


pub = labels(orig_p)
cor = labels(corr_p)
assert len(pub) == len(cor) == 1162
items = [json.loads(l) for l in open(items_p, encoding='utf-8')]
assert [r['row'] for r in items] == list(range(1162))
assert all(r['key'] == pub[r['row']] for r in items)
frozen = [r['rule_from_premise'] for r in items]
assert all(v in (0, 1) for v in frozen)

# Recompute the frozen reading from the premise with the control, unchanged
spec = importlib.util.spec_from_file_location('control_frozen', control_p)
ctl = importlib.util.module_from_spec(spec)
sys.modules['control_frozen'] = ctl
spec.loader.exec_module(ctl)
recomputed = []
for i, t in enumerate(texts(orig_p)):
    rec = ctl.analyse(t, pub[i])
    recomputed.append(rec['rule_from_premise'])
same_as_archived = sum(a == b for a, b in zip(recomputed, frozen))
# The control applied to the corrected file's texts (identical texts) gives the same reading
recomputed_c = [ctl.analyse(t, cor[i])['rule_from_premise'] for i, t in enumerate(texts(corr_p))]

relab = [i for i in range(1162) if pub[i] != cor[i]]
dis_pub = [i for i in range(1162) if frozen[i] != pub[i]]
dis_cor = [i for i in range(1162) if frozen[i] != cor[i]]

mm = json.load(open(mm_p, encoding='utf-8'))
mt = [m for m in mm if m['split'] == 'test']
md = [m for m in mm if m['split'] == 'dev']
for m in mt:
    assert m['key'] == pub[m['row']] and m['F'] == frozen[m['row']]
groups = collections.Counter(m['grp'] for m in mt)
wrong = sorted(m['row'] for m in mt if m['grp'] == 'B:wrong-read')
broader = sorted(m['row'] for m in mt if m['grp'] != 'B:wrong-read')
broader_by = collections.defaultdict(list)
for m in mt:
    if m['grp'] != 'B:wrong-read':
        broader_by[m['grp']].append(m['row'])

out = {
    'archived_frozen_reading_rows': len(frozen),
    'recomputed_equals_archived': same_as_archived,
    'recomputed_on_corrected_texts_equals_archived': sum(a == b for a, b in zip(recomputed_c, frozen)),
    'frozen_agrees_published': 1162 - len(dis_pub),
    'frozen_agrees_corrected': 1162 - len(dis_cor),
    'frozen_disagrees_published_rows': dis_pub,
    'frozen_disagrees_corrected_rows': dis_cor,
    'mismatches_test_entries': len(mt), 'mismatches_dev_entries': len(md),
    'mismatches_test_rows_equal_frozen_disagreements': sorted(m['row'] for m in mt) == dis_pub,
    'groups_test': dict(groups),
    'groups_dev': dict(collections.Counter(m['grp'] for m in md)),
    'wrong_lookup_rows': wrong,
    'broader_rows': broader,
    'broader_by_group': {k: sorted(v) for k, v in broader_by.items()},
    'relabelled_rows': relab,
    'relabelled_and_wrong_lookup': sorted(set(relab) & set(wrong)),
    'wrong_lookup_not_relabelled': sorted(set(wrong) - set(relab)),
    'relabelled_and_broader': sorted(set(relab) & set(broader)),
    'relabelled_outside_33': sorted(set(relab) - set(dis_pub)),
    'broader_keep_published_label': all(pub[r] == cor[r] for r in broader),
    'broader_published_labels': sorted(collections.Counter(pub[r] for r in broader).items()),
    'broader_frozen_values': sorted(collections.Counter(frozen[r] for r in broader).items()),
    'wrong_lookup_corrected_equals_frozen': all(cor[r] == frozen[r] for r in wrong),
    'relabelled_corrected_equals_frozen': sum(cor[r] == frozen[r] for r in relab),
    'per_relabelled_row': [{'row': r, 'published': pub[r], 'corrected': cor[r], 'frozen': frozen[r],
                            'group': next((m['grp'] for m in mt if m['row'] == r), None),
                            'template': items[r]['template'], 'hypothesis': items[r]['hypothesis'],
                            'witnesses': items[r]['witnesses'], 'hypothesis_true_in': items[r]['hypothesis_true_in']}
                           for r in relab],
    'dis_corrected_minus_broader': sorted(set(dis_cor) - set(broader)),
    'broader_minus_dis_corrected': sorted(set(broader) - set(dis_cor)),
}
json.dump(out, open(out_p, 'w', encoding='utf-8'), indent=1)
for k, v in out.items():
    if k != 'per_relabelled_row':
        print(k, v)
for x in out['per_relabelled_row']:
    print(x)
