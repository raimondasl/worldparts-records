"""Compare the corrected Corr2Cause test file (zluke/corr2cause-corrected, revision
da5891dc308e60e1d53a17e3a5f4de7762b1a9b7) with the pinned original test split
(causal-nlp/corr2cause, revision 42ba12c769e11ff6427c9f52d7db58e3f9bf3e53).
Both files are read as data only. Usage:
  python -I -B -X utf8 s01_compare.py ORIGINAL_TEST CORRECTED_TEST OUT_JSON
"""
import csv, hashlib, io, json, sys, collections

orig_p, corr_p, out_p = sys.argv[1:4]

def raw(p):
    b = open(p, 'rb').read()
    return b, hashlib.sha256(b).hexdigest(), hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()

ob, osha, oblob = raw(orig_p)
cb, csha, cblob = raw(corr_p)

def rows(b):
    t = b.decode('utf-8')
    rd = csv.reader(io.StringIO(t, newline=''))
    allr = list(rd)
    return allr[0], allr[1:]

oh, orows = rows(ob)
ch, crows = rows(cb)
res = dict(
    original=dict(path=orig_p, bytes=len(ob), sha256=osha, git_blob=oblob, header=oh, rows=len(orows),
                  crlf=ob.count(b'\r\n'), lf=ob.count(b'\n'), bom=ob.startswith(b'\xef\xbb\xbf')),
    corrected=dict(path=corr_p, bytes=len(cb), sha256=csha, git_blob=cblob, header=ch, rows=len(crows),
                   crlf=cb.count(b'\r\n'), lf=cb.count(b'\n'), bom=cb.startswith(b'\xef\xbb\xbf')),
)
print('original ', res['original'])
print('corrected', res['corrected'])

# column mapping by name
oi = {k: i for i, k in enumerate(oh)}
ci = {k: i for i, k in enumerate(ch)}
common = [k for k in oh if k in ci]
res['columns_common'] = common
res['columns_only_original'] = [k for k in oh if k not in ci]
res['columns_only_corrected'] = [k for k in ch if k not in oi]

# row-by-row, by position
same_len = len(orows) == len(crows)
diff_by_col = collections.Counter()
label_changes = []
text_changes = []
for r, (a, b) in enumerate(zip(orows, crows)):
    for k in common:
        if a[oi[k]] != b[ci[k]]:
            diff_by_col[k] += 1
            if k == 'label':
                label_changes.append(dict(row=r, label_original=int(a[oi['label']]), label_corrected=int(b[ci['label']]),
                                          template=a[oi['template']] if 'template' in oi else None))
            elif k == 'input':
                text_changes.append(r)
res['same_row_count'] = same_len
res['differences_by_column'] = dict(diff_by_col)
res['label_changes'] = label_changes
res['input_text_changes_rows'] = text_changes

# also join by input text, in case rows were reordered
otext = collections.defaultdict(list)
for r, a in enumerate(orows): otext[a[oi['input']]].append(r)
ctext = collections.defaultdict(list)
for r, b in enumerate(crows): ctext[b[ci['input']]].append(r)
res['text_join'] = dict(
    original_unique_texts=len(otext), corrected_unique_texts=len(ctext),
    texts_only_original=sum(1 for t in otext if t not in ctext),
    texts_only_corrected=sum(1 for t in ctext if t not in otext),
    same_position_for_all=all(otext[t] == ctext.get(t) for t in otext),
)
# byte-level explanation of the size difference
res['bytes_if_corrected_lf_only'] = len(cb.replace(b'\r\n', b'\n'))
res['bytes_if_original_lf_only'] = len(ob.replace(b'\r\n', b'\n'))
print('columns', oh, ch)
print('diff by column', dict(diff_by_col))
print('label changes', len(label_changes), collections.Counter((x['label_original'], x['label_corrected']) for x in label_changes))
print('by template', collections.Counter(x['template'] for x in label_changes))
print('rows', [x['row'] for x in label_changes])
print('text join', res['text_join'])
print('lf-only sizes', res['bytes_if_original_lf_only'], res['bytes_if_corrected_lf_only'])
json.dump(res, open(out_p, 'w', encoding='utf-8'), indent=1)
