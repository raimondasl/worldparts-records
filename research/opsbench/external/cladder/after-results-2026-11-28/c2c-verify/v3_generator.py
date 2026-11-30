"""v3: which generator setting the corrected labels match, from an implementation written for this check.
- Own parser of the premise, own Markov equivalence class (skeleton + unshielded colliders, every acyclic
  orientation), own d-separation (active-trail search) to confirm each graph prints exactly the premise.
- Own implementation of the generator's label rule as the examination documents it (relation codes over
  simple paths; one stored graph per shape plus a renaming; the lookup as written or corrected; the
  fork loop as written or corrected).
- Cross-check against the frozen control's witnesses and against the examination's gen.py (loaded
  unchanged, driven by this script).
Usage: python -I -B -X utf8 v3_generator.py ORIG_TEST CORR_TEST ORIG_DEV CONTROL_PY GEN_PY MISMATCHES ITEMS_JSONL OUT_JSON"""
import csv, importlib.util, itertools, json, re, sys, collections, functools
sys.dont_write_bytecode = True
(orig_test, corr_test, orig_dev, control_p, gen_p, mm_p, items_p, out_p) = sys.argv[1:9]

# ---------------- own parser ----------------
HEAD = re.compile(r'^Premise: Suppose there is a closed system of (\d+) variables, (.*?)\. All the statistical '
                  r'relations among these (\d+) variables are as follows: (.*)\nHypothesis: (.*)$', re.S)
HYP = [('direct_cause', r'(\w) directly causes (\w)\.'),
       ('indirect_cause', r'(\w) is a cause for (\w), but not a direct one\.'),
       ('cause_through_another', r'(\w) causes something else which causes (\w)\.'),
       ('common_effect', r'There exists at least one collider \(i\.e\., common effect\) of (\w) and (\w)\.'),
       ('common_cause', r'There exists at least one confounder \(i\.e\., common cause\) of (\w) and (\w)\.')]


def names_of(s):
    return [x for x in re.split(r', | and ', s)]


def my_parse(text):
    m = HEAD.match(text)
    assert m, text[:200]
    n = int(m.group(1)); assert int(m.group(3)) == n
    names = names_of(m.group(2)); assert len(names) == n
    st = set()
    for s in [x.strip() for x in m.group(4).split('.') if x.strip()]:
        s = s[len('However, '):] if s.startswith('However, ') else s
        g = re.fullmatch(r'(\w) correlates with (\w)', s)
        if g:
            st.add(('corr', frozenset(g.groups()))); continue
        g = re.fullmatch(r'(\w) is independent of (\w)', s)
        if g:
            st.add(('ind', frozenset(g.groups()), frozenset())); continue
        g = re.fullmatch(r'(\w) and (\w) are independent given (.*)', s)
        assert g, s
        st.add(('ind', frozenset(g.groups()[:2]), frozenset(names_of(g.group(3)))))
    hyp = None
    for kind, rx in HYP:
        g = re.fullmatch(rx, m.group(5).strip())
        if g:
            hyp = (kind, g.group(1), g.group(2))
    assert hyp
    return tuple(names), frozenset(st), hyp


# ---------------- own d-separation (active trails) ----------------
def dsep(edges, x, y, Z):
    par = collections.defaultdict(set); ch = collections.defaultdict(set)
    for a, b in edges:
        par[b].add(a); ch[a].add(b)
    anZ = set(Z); todo = list(Z)
    while todo:
        v = todo.pop()
        for p in par[v]:
            if p not in anZ:
                anZ.add(p); todo.append(p)
    seen = set(); todo = [(x, 'up')]
    while todo:
        v, d = todo.pop()
        if (v, d) in seen:
            continue
        seen.add((v, d))
        if v == y and v not in Z:
            return False
        if d == 'up' and v not in Z:
            todo += [(p, 'up') for p in par[v]] + [(c, 'down') for c in ch[v]]
        elif d == 'down':
            if v not in Z:
                todo += [(c, 'down') for c in ch[v]]
            if v in anZ:
                todo += [(p, 'up') for p in par[v]]
    return True


def printed(edges, names):
    out = set()
    for x, y in itertools.combinations(names, 2):
        rest = [v for v in names if v not in (x, y)]
        for k in range(len(rest) + 1):
            for Z in itertools.combinations(rest, k):
                if dsep(edges, x, y, set(Z)):
                    out.add(('ind', frozenset((x, y)), frozenset(Z)))
                elif k == 0:
                    out.add(('corr', frozenset((x, y))))
    return frozenset(out)


def acyclic(edges, nodes):
    indeg = {v: 0 for v in nodes}
    for a, b in edges:
        indeg[b] += 1
    q = [v for v in nodes if indeg[v] == 0]; seen = 0
    while q:
        v = q.pop(); seen += 1
        for a, b in edges:
            if a == v:
                indeg[b] -= 1
                if indeg[b] == 0:
                    q.append(b)
    return seen == len(nodes)


@functools.lru_cache(maxsize=None)
def my_mec(names, st):
    seps = collections.defaultdict(list)
    for s in st:
        if s[0] == 'ind':
            seps[s[1]].append(s[2])
    skel = [(a, b) for a, b in itertools.combinations(names, 2) if frozenset((a, b)) not in seps]
    adj = {v: set() for v in names}
    for a, b in skel:
        adj[a].add(b); adj[b].add(a)
    coll = set()
    for z in names:
        for a, b in itertools.combinations(sorted(adj[z]), 2):
            if b not in adj[a] and all(z not in S for S in seps[frozenset((a, b))]):
                coll.add((frozenset((a, b)), z))
    # every unshielded triple u - z - w, with the indices of its two skeleton edges
    eidx = {frozenset(e): k for k, e in enumerate(skel)}
    trip = collections.defaultdict(list)          # last edge index -> triples to check then
    for z in names:
        for u, w in itertools.combinations(sorted(adj[z]), 2):
            if w not in adj[u]:
                k1, k2 = eidx[frozenset((u, z))], eidx[frozenset((w, z))]
                trip[max(k1, k2)].append((u, z, w, (frozenset((u, w)), z) in coll))
    out = []

    def rec(k, E):
        if k == len(skel):
            if acyclic(E, names):
                out.append(frozenset(E))
            return
        a, b = skel[k]
        for e in ((a, b), (b, a)):
            E2 = E | {e}
            if all((((u, z) in E2 and (w, z) in E2) == want) for u, z, w, want in trip[k]):
                rec(k + 1, E2)

    rec(0, frozenset())
    # unshielded colliders must be exactly the implied ones: checked by the triples above
    ok = [E for E in out if printed(E, names) == st]
    return tuple(sorted(ok, key=sorted)), len(out)


# ---------------- own generator label rule ----------------
def path_code(E, path, fork_bug):
    """E: set of (parent, child); path: node list x..y along the skeleton."""
    m = len(path) - 1
    fwd = lambda i: (path[i], path[i + 1]) in E      # edge i points toward y
    if m == 1:
        return 1 if fwd(0) else 4
    f = 0
    while f < m and fwd(f):
        f += 1
    b = 0
    while b < m and not fwd(m - 1 - b):              # edges at the y end pointing toward x
        b += 1
    if f == m:
        return 2
    if b == m:
        return 8
    if f + b == m:
        return 16
    f2 = 0
    while f2 < m and not fwd(f2):                     # edges at the x end pointing into x
        f2 += 1
    if fork_bug:
        b2 = 1 if fwd(m - 1) else 0
    else:
        b2 = 0
        while b2 < m and fwd(m - 1 - b2):
            b2 += 1
    if f2 + b2 == m:
        return 32
    return 64


@functools.lru_cache(maxsize=None)
def rel_all(n, E, fork_bug):
    adj = {v: set() for v in range(1, n + 1)}
    for a, b in E:
        adj[a].add(b); adj[b].add(a)
    R = {}
    for x in range(1, n + 1):
        for y in range(1, n + 1):
            if x == y:
                continue
            code = 0
            stack = [[x]]
            while stack:
                p = stack.pop()
                if p[-1] == y:
                    code |= path_code(E, p, fork_bug); continue
                for w in adj[p[-1]]:
                    if w not in p:
                        stack.append(p + [w])
            R[x, y] = code
    return R


def pair_index(n):
    return {pq: k for k, pq in enumerate((i, j) for i in range(1, n) for j in range(i + 1, n + 1))}


@functools.lru_cache(maxsize=None)
def stored(n, H):
    """Stored graph for H's shape (smallest mask over relabellings that keep every edge low->high) and the
    first renaming, in lexicographic order, that maps the stored graph onto H."""
    k = pair_index(n); best = None
    for q in itertools.permutations(range(1, n + 1)):
        if all(q[a - 1] < q[b - 1] for a, b in H):
            mask = 0
            for a, b in H:
                mask |= 1 << k[q[a - 1], q[b - 1]]
            if best is None or mask < best:
                best = mask
    G = frozenset(pq for pq, kk in k.items() if best >> kk & 1)
    for p in itertools.permutations(range(1, n + 1)):
        if frozenset((p[a - 1], p[b - 1]) for a, b in G) == H:
            return G, p
    raise AssertionError


BIT = {'direct_cause': 0, 'indirect_cause': 1, 'cause_through_another': 1, 'common_effect': 4, 'common_cause': 5}


def my_label(names, mec, hyp, wrong_lookup, fork_bug):
    n = len(names); ix = {v: i + 1 for i, v in enumerate(names)}
    kind, a, b = hyp
    i, j = ix[a], ix[b]
    if kind in ('common_effect', 'common_cause'):
        i, j = min(i, j), max(i, j)
    k = BIT[kind]
    allhave = True
    for g in mec:
        H = frozenset((ix[u], ix[v]) for u, v in g)
        if wrong_lookup:
            G, p = stored(n, H)
            r = rel_all(n, G, fork_bug)[p[i - 1], p[j - 1]]      # renaming applied forwards
        else:
            r = rel_all(n, H, fork_bug)[i, j]                    # the relation of H itself
        allhave &= bool(r >> k & 1)
    return int(allhave)


SETTINGS = {'as_written': (True, True), 'lookup_fixed': (False, True), 'loop_fixed_only': (True, False),
            'both_fixed': (False, False)}


def load(p):
    return list(csv.DictReader(open(p, encoding='utf-8', newline='')))


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


ctl = mod('control_frozen', control_p)
gen = mod('gen_examination', gen_p)


def gen_label(names, mec, hyp, wrong, fork):
    n = len(names); ix = {v: i + 1 for i, v in enumerate(names)}
    M = [frozenset((ix[u], ix[v]) for u, v in g) for g in mec]
    cnt = gen.table(n, M, wrong, fork)
    i, j, k = gen.asked(hyp, ix)
    return int(cnt.get((i, j, k), 0) == len(M))


def run_split(rows):
    recs = []
    for r in rows:
        names, st, hyp = my_parse(r['input'])
        cn, cst, chyp = ctl.parse(r['input'])
        parse_same = (names, st, hyp) == (cn, cst, chyp)
        mec, cands = my_mec(names, st)
        cws, _ = ctl.witnesses(cn, cst)
        mec_same = set(mec) == set(cws) and len(mec) == len(cws)
        rec = {'parse_same_as_control': parse_same, 'mec_same_as_control': mec_same, 'mec': len(mec),
               'hyp': hyp, 'names': names, 'graphs': mec, 'published': int(r['label']), 'template': r['template']}
        for s, (w, f) in SETTINGS.items():
            rec['my_' + s] = my_label(names, mec, hyp, w, f)
            rec['gen_' + s] = gen_label(names, mec, hyp, w, f)
        recs.append(rec)
    return recs


test = run_split(load(orig_test))
corr = [int(r['label']) for r in load(corr_test)]
for i, r in enumerate(test):
    r['corrected'] = corr[i]
dev = run_split(load(orig_dev))
items = [json.loads(l) for l in open(items_p, encoding='utf-8')]
frozen = [x['rule_from_premise'] for x in items]
mm = json.load(open(mm_p, encoding='utf-8'))
dev_wrong = sorted(m['row'] for m in mm if m['split'] == 'dev' and m['grp'] == 'B:wrong-read')
test_wrong = sorted(m['row'] for m in mm if m['split'] == 'test' and m['grp'] == 'B:wrong-read')

out = {}
for tag, recs in (('test', test), ('dev', dev)):
    o = {'items': len(recs), 'parse_same_as_control': sum(r['parse_same_as_control'] for r in recs),
         'mec_same_as_control': sum(r['mec_same_as_control'] for r in recs),
         'distinct_premises': len({(r['names'], frozenset(map(frozenset, r['graphs']))) for r in recs})}
    for s in SETTINGS:
        o['my_equals_gen_' + s] = sum(r['my_' + s] == r['gen_' + s] for r in recs)
        o['my_' + s + '_equals_published'] = sum(r['my_' + s] == r['published'] for r in recs)
        if tag == 'test':
            o['my_' + s + '_equals_corrected'] = sum(r['my_' + s] == r['corrected'] for r in recs)
            o['gen_' + s + '_equals_corrected'] = sum(r['gen_' + s] == r['corrected'] for r in recs)
    o['lookup_fix_changes_rows'] = [i for i, r in enumerate(recs) if r['my_lookup_fixed'] != r['published']]
    o['lookup_fix_transitions'] = dict(collections.Counter(f"{r['published']}->{r['my_lookup_fixed']}"
                                                           for r in recs if r['my_lookup_fixed'] != r['published']))
    o['both_fix_changes'] = sum(r['my_both_fixed'] != r['published'] for r in recs)
    o['loop_fix_only_changes_rows'] = [i for i, r in enumerate(recs) if r['my_loop_fixed_only'] != r['published']]
    out[tag] = o
t = out['test']
t['lookup_fix_rows_equal_relabelled'] = t['lookup_fix_changes_rows'] == [i for i, r in enumerate(test)
                                                                         if r['corrected'] != r['published']]
# Independent definition of "wrong lookup": frozen reading differs from the published label, and
# correcting the lookup alone (loop as written) makes the generator agree with the frozen reading.
t['own_wrong_lookup_rows'] = [i for i, r in enumerate(test) if frozen[i] != r['published'] and r['my_lookup_fixed'] == frozen[i]]
t['own_wrong_lookup_equals_mismatches'] = t['own_wrong_lookup_rows'] == test_wrong
d = out['dev']
d['examination_wrong_lookup_rows'] = dev_wrong
d['lookup_fix_rows_in_wrong_lookup'] = len(set(d['lookup_fix_changes_rows']) & set(dev_wrong))
d['wrong_lookup_not_changed'] = sorted(set(dev_wrong) - set(d['lookup_fix_changes_rows']))
d['extra_rows'] = sorted(set(d['lookup_fix_changes_rows']) - set(dev_wrong))
d['extra_detail'] = []
for i in d['extra_rows']:
    r = dev[i]; kind, a, b = r['hyp']
    d['extra_detail'].append({'row': i, 'hyp': r['hyp'], 'template': r['template'], 'graphs': r['mec'],
                              'published': r['published'], 'lookup_fixed': r['my_lookup_fixed'],
                              'direct_edge_in': sum((a, b) in g for g in r['graphs']),
                              'longer_path_in': sum(any(c != b and b in ctl.descendants(g, c) for c in ctl.children(g, a)) for g in r['graphs']),
                              'frozen_reading_true_in': sum(ctl.holds(g, r['hyp']) for g in r['graphs'])})

# Row 869 in detail
r = test[869]; kind, a, b = r['hyp']; n = len(r['names']); ix = {v: i + 1 for i, v in enumerate(r['names'])}
inv_ix = {i: v for v, i in ix.items()}
det = []
for g in r['graphs']:
    H = frozenset((ix[u], ix[v]) for u, v in g)
    G, p = stored(n, H)
    i, j = ix[a], ix[b]
    wrong_pair = (inv_ix[p[p[i - 1] - 1]], inv_ix[p[p[j - 1] - 1]])   # the pair of H that the forward renaming reads
    det.append({'edges': sorted(f'{u}>{v}' for u, v in g), 'direct_A_E': (a, b) in g,
                'longer_chain_A_E': any(c != b and b in ctl.descendants(g, c) for c in ctl.children(g, a)),
                'frozen_reading_true': ctl.holds(g, r['hyp']),
                'correct_lookup_bit': bool(rel_all(n, H, True)[i, j] >> 1 & 1),
                'wrong_lookup_reads_pair_of_H': wrong_pair,
                'wrong_lookup_bit': bool(rel_all(n, G, True)[p[i - 1], p[j - 1]] >> 1 & 1)})
out['row_869'] = {'hyp': r['hyp'], 'template': r['template'], 'graphs': len(r['graphs']), 'published': r['published'],
                  'corrected': r['corrected'], 'frozen': frozen[869],
                  **{s: r['my_' + s] for s in SETTINGS}, 'per_graph': det}
# per relabelled row: settings
out['relabelled_detail'] = [{'row': i, 'published': x['published'], 'corrected': x['corrected'], 'frozen': frozen[i],
                             **{s: x['my_' + s] for s in SETTINGS}} for i, x in enumerate(test) if x['corrected'] != x['published']]
json.dump(out, open(out_p, 'w', encoding='utf-8'), indent=1, default=list)
print(json.dumps({k: v for k, v in out.items()}, indent=1, default=list))
