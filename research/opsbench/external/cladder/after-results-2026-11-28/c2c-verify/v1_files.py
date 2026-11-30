"""v1: file identity and structure of the corrected Corr2Cause test file against the pinned original.
Independent re-derivation (stage7/c2c-verify). Reads the two CSV files as data only.
Usage: python -I -B -X utf8 v1_files.py ORIGINAL CORRECTED TREE_JSON ORIG_TREE_JSON OUT_JSON"""
import csv, hashlib, io, json, sys

orig_p, corr_p, tree_p, otree_p, out_p = sys.argv[1:6]
REPORTED_SHA = '3ab9ad0b12c7e78b5c1807f0d3ed1db56126fe6f54794a697d3a30bc774f17a0'
PIN_SHA = 'c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be'


def blob_id(b):
    return hashlib.sha1(b'blob %d\x00' % len(b) + b).hexdigest()


def oid_of(tree_json, name):
    data = json.load(open(tree_json, encoding='utf-8'))
    hits = [e for e in data if e.get('path') == name]
    return (hits[0]['oid'], hits[0].get('size')) if hits else (None, None)


ob = open(orig_p, 'rb').read()
cb = open(corr_p, 'rb').read()
out = {}
for tag, b, tree in (('original', ob, otree_p), ('corrected', cb, tree_p)):
    oid, size = oid_of(tree, 'test.csv')
    out[tag] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'git_blob': blob_id(b),
                'tree_oid': oid, 'tree_size': size, 'blob_equals_tree_oid': blob_id(b) == oid,
                'crlf': b.count(b'\r\n'), 'lf_total': b.count(b'\n'), 'cr_total': b.count(b'\r'),
                'bom': b.startswith(b'\xef\xbb\xbf'), 'ends_with_newline': b.endswith(b'\n')}
out['corrected']['sha256_equals_reported'] = out['corrected']['sha256'] == REPORTED_SHA
out['original']['sha256_equals_pin'] = out['original']['sha256'] == PIN_SHA


def parse(b):
    rd = csv.reader(io.StringIO(b.decode('utf-8'), newline=''))
    rows = list(rd)
    return rows[0], rows[1:]


oh, orows = parse(ob)
ch, crows = parse(cb)
out['header_original'] = oh
out['header_corrected'] = ch
out['rows'] = [len(orows), len(crows)]
assert oh == ch == ['input', 'label', 'num_variables', 'template'], (oh, ch)
assert len(orows) == len(crows)
diff_by_col = {h: 0 for h in oh}
label_changes = []
for i, (a, c) in enumerate(zip(orows, crows)):
    assert len(a) == len(c) == 4
    for k, h in enumerate(oh):
        if a[k] != c[k]:
            diff_by_col[h] += 1
    if a[1] != c[1]:
        label_changes.append({'row': i, 'original': int(a[1]), 'corrected': int(c[1]), 'template': a[3],
                              'num_variables': int(a[2])})
out['differences_by_column'] = diff_by_col
out['label_values'] = {'original': sorted({r[1] for r in orows}), 'corrected': sorted({r[1] for r in crows})}
out['relabelled_rows'] = [x['row'] for x in label_changes]
out['transitions'] = {'0->1': sum(1 for x in label_changes if (x['original'], x['corrected']) == (0, 1)),
                      '1->0': sum(1 for x in label_changes if (x['original'], x['corrected']) == (1, 0))}
out['relabelled_by_template'] = {}
for x in label_changes:
    out['relabelled_by_template'][x['template']] = out['relabelled_by_template'].get(x['template'], 0) + 1
out['label_changes'] = label_changes
# Join by text as well as by position
otext = [r[0] for r in orows]
ctext = [r[0] for r in crows]
out['unique_texts'] = [len(set(otext)), len(set(ctext))]
out['texts_same_set'] = set(otext) == set(ctext)
out['texts_same_order'] = otext == ctext
out['inputs_contain_cr'] = [any('\r' in t for t in otext), any('\r' in t for t in ctext)]
# Byte level: turn CRLF into LF in the corrected file and compare
cn = cb.replace(b'\r\n', b'\n')
out['corrected_crlf_to_lf_bytes'] = len(cn)
same_len = len(cn) == len(ob)
out['same_length_after_normalisation'] = same_len
if same_len:
    pos = [k for k in range(len(ob)) if ob[k] != cn[k]]
    out['differing_bytes_after_normalisation'] = len(pos)
    # each differing byte: is it a 0/1 digit that sits in the label field (after '",' and before ',')?
    ok = []
    for k in pos:
        pair = (ob[k:k + 1], cn[k:k + 1])
        ok.append(pair in ((b'0', b'1'), (b'1', b'0')) and ob[k - 2:k] == b'",' and ob[k + 1:k + 2] == b',')
    out['all_differing_bytes_are_label_digits'] = all(ok)
# Size difference explained by record ends?
out['size_difference'] = len(cb) - len(ob)
out['records_including_header'] = len(orows) + 1
json.dump(out, open(out_p, 'w', encoding='utf-8'), indent=1)
for k in ('original', 'corrected'):
    print(k, out[k])
print('rows', out['rows'], 'diff by column', diff_by_col)
print('relabelled', out['relabelled_rows'])
print('transitions', out['transitions'], 'by template', out['relabelled_by_template'])
print('texts same order', out['texts_same_order'], 'unique', out['unique_texts'], 'CR in inputs', out['inputs_contain_cr'])
print('normalised length equal', same_len, 'differing bytes', out.get('differing_bytes_after_normalisation'),
      'all label digits', out.get('all_differing_bytes_are_label_digits'))
print('size difference', out['size_difference'], 'records incl header', out['records_including_header'])
