"""The tsumego audit's checker (PROTOCOL.md sections 3-7).

For each item, generated from its seed by Reasoning Gym's own dataset code:
1. parse the board, the prompt template and the answer from the question text (the solver's
   view) and check them against the item's metadata;
2. with Reasoning Gym's own functions (`_is_valid_move`, `_make_move`, `_would_capture`,
   `_get_group`, `_count_liberties`, `score_answer`) and no ko point (the prompt declares none),
   list every legal Black move and the number of White stones it captures;
3. classify the item (T1, T2, T3 or none) and map it to class A or B per prompt template
   (PROTOCOL.md section 5);
4. compute the perfect-solver ceiling terms (criterion C2, PROTOCOL.md section 7.2): the most
   and the least that `score_answer` gives an answer that is correct under the contract.

Standard library only, plus the pinned Reasoning Gym files (rg_pinned.py).
"""
from __future__ import annotations

import hashlib
import math

# The fixed tail of every tsumego question (games/tsumego.py lines 269-273).
SUFFIX = ("\n```\n\nX - Black\nO - White\n\n"
          "Specify your move in coordinates (e.g. 'C4' for column C, row 4)")
# What a contract-following solver answers when no move is correct (PROTOCOL.md section 7.2).
NO_MOVE_ANSWER = 'none'
SOME_TEMPLATES = (0, 1)   # "capture some stones" / "capture some of the white stones"
MOST_TEMPLATES = (2,)     # "capture as many white stones as possible"


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


# ---------------------------------------------------------------------------
# The solver's view
# ---------------------------------------------------------------------------

def parse_question(question: str, templates: list) -> dict:
    """Split a tsumego question into its template, board and coordinate labels, exactly as
    __getitem__ builds it: template + "\\n\\n```\\n" + board + SUFFIX. Raises ValueError if the
    text does not have that form."""
    hits = [i for i, t in enumerate(templates)
            if question.startswith(t + "\n\n```\n") and question.endswith(SUFFIX)]
    if len(hits) != 1:
        raise ValueError(f'question matches {len(hits)} templates')
    t = hits[0]
    body = question[len(templates[t] + "\n\n```\n"):len(question) - len(SUFFIX)]
    lines = body.split("\n")
    cols = lines[0].split()
    n = len(cols)
    rows, row_labels = [], []
    for ln in lines[1:]:
        lab, cells = ln[:2].strip(), ln[3:].split(" ")
        if len(cells) != n or any(x not in ('.', 'X', 'O') for x in cells) or not lab.isdigit():
            raise ValueError(f'bad board line {ln!r}')
        rows.append(cells)
        row_labels.append(lab)
    if len(rows) != n or len(set(cols)) != n or len(set(row_labels)) != n:
        raise ValueError('board is not square or labels repeat')
    return {'template': t, 'board': rows, 'cols': cols, 'row_labels': row_labels}


def label_grid(parsed: dict) -> list:
    return [[c + r for c in parsed['cols']] for r in parsed['row_labels']]


def find_point(labels: list, answer: str) -> tuple:
    hits = [(r, c) for r, row in enumerate(labels) for c, lab in enumerate(row) if lab == answer.strip()]
    if len(hits) != 1:
        raise ValueError(f'answer {answer!r} names {len(hits)} points')
    return hits[0]


# ---------------------------------------------------------------------------
# Board facts, with Reasoning Gym's own functions
# ---------------------------------------------------------------------------

def black_moves(ds, board: list) -> dict:
    """{point: White stones captured} for every legal Black move, by RG's own functions with
    no ko point. Also returns the points where `_would_capture` and `_make_move` disagree
    (expected none)."""
    n = len(board)
    empties = [(r, c) for r in range(n) for c in range(n) if board[r][c] == '.']
    legal = []
    for r, c in empties:
        ds._ko_point = None
        if ds._is_valid_move(board, r, c, 'X'):
            legal.append((r, c))
    caps, disagree = {}, []
    for r, c in legal:
        ds._ko_point = None
        after = ds._copy_board(board)
        if not ds._make_move(after, r, c, 'X'):
            disagree.append((r, c))
            continue
        captured = sum(1 for i in range(n) for j in range(n) if board[i][j] == 'O' and after[i][j] == '.')
        ds._ko_point = None
        if ds._would_capture(board, r, c, 'X') != (captured > 0):
            disagree.append((r, c))
        caps[(r, c)] = captured
    ds._ko_point = None
    return {'caps': caps, 'disagree': disagree}


def zero_liberty_groups(ds, board: list) -> dict:
    """Groups with no liberty on the shown board (impossible in a legal Go position)."""
    n = len(board)
    seen, out = set(), {'X': 0, 'O': 0, 'X_stones': 0, 'O_stones': 0}
    for r in range(n):
        for c in range(n):
            if board[r][c] in 'XO' and (r, c) not in seen:
                g = ds._get_group(board, r, c)
                seen |= g
                if ds._count_liberties(board, g) == 0:
                    out[board[r][c]] += 1
                    out[board[r][c] + '_stones'] += len(g)
    return out


def key_adjacent_white_liberties_after(ds, board: list, key: tuple) -> int | None:
    """After Black plays the key: the fewest liberties among White groups next to it."""
    after = ds._copy_board(board)
    ds._ko_point = None
    if not ds._make_move(after, key[0], key[1], 'X'):
        return None
    ds._ko_point = None
    n, libs = len(board), []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r, c = key[0] + dr, key[1] + dc
        if 0 <= r < n and 0 <= c < n and after[r][c] == 'O':
            libs.append(ds._count_liberties(after, ds._get_group(after, r, c)))
    return min(libs) if libs else None


# ---------------------------------------------------------------------------
# Classification (PROTOCOL.md section 5)
# ---------------------------------------------------------------------------

def correct_sets(caps: dict) -> dict:
    """The answers each reading of the contract counts as correct:
    'some': every legal Black move that captures at least one White stone;
    'most': the legal Black moves that capture the most stones, if that number is at least 1."""
    some = {p for p, k in caps.items() if k >= 1}
    m = max(caps.values(), default=0)
    most = {p for p, k in caps.items() if k == m} if m >= 1 else set()
    return {'some': some, 'most': most}


def declared_set(template: int, sets: dict) -> set:
    return sets['some'] if template in SOME_TEMPLATES else sets['most']


def classify(template: int, key: tuple, caps: dict) -> dict:
    """Type T1 / T2 / T3 / none, its sub-label, and the class (A, B or '') under the declared
    reading (templates 0-1 'some', template 2 'most') and under the 'most' reading for all."""
    if key not in caps:
        return {'type': 'key_illegal', 'sub': '', 'class_declared': 'B', 'class_most': 'B',
                'primary': True, 'as_declared': True}
    k = caps[key]
    others = [v for p, v in caps.items() if p != key and v >= 1]
    if k == 0:
        typ, sub = 'T1', ('other' if others else 'none')
        cd = cm = 'B'
    elif others and max(others) >= k:
        typ = 'T2'
        sub = 'more' if max(others) > k else 'tie'
        cm = 'B' if sub == 'more' else 'A'
        cd = cm if template in MOST_TEMPLATES else 'A'
    elif others:
        typ, sub = 'T3', ''
        cd = 'A' if template in SOME_TEMPLATES else ''
        cm = ''
    else:
        typ, sub, cd, cm = 'none', '', '', ''
    return {'type': typ, 'sub': sub, 'class_declared': cd, 'class_most': cm,
            'primary': typ in ('T1', 'T2'), 'as_declared': cd != ''}


def ceiling_terms(scores: dict, key: tuple, correct: set, no_move_score: float) -> dict:
    """Criterion C2 for one item, under one reading. `scores` maps every board point to
    score_answer(its label). A contract-following solver answers a correct move, or declares
    that none exists (NO_MOVE_ANSWER) when there is none.
    upper: the most it can score (1.0 when the key is correct);
    lower: the least it can score (the worst correct move);
    broken: the key is not a correct answer under this reading."""
    if not correct:
        return {'upper': no_move_score, 'lower': no_move_score, 'broken': True}
    vals = [scores[p] for p in correct]
    return {'upper': max(vals), 'lower': min(vals), 'broken': key not in correct}


# ---------------------------------------------------------------------------
# One item
# ---------------------------------------------------------------------------

def certify_entry(ds, entry: dict, max_stones: int) -> dict:
    q, ans = entry['question'], entry['answer']
    parsed = parse_question(q, ds._prompt_templates)
    board, t = parsed['board'], parsed['template']
    labels = label_grid(parsed)
    key = find_point(labels, ans)
    n = len(board)
    checks = {
        'board_equals_metadata': board == entry['metadata']['board'],
        'size_equals_metadata': n == entry['metadata']['board_size'],
    }
    mv = black_moves(ds, board)
    caps = mv['caps']
    cls = classify(t, key, caps)
    sets = correct_sets(caps)
    scores = {(r, c): ds.score_answer(labels[r][c], entry) for r in range(n) for c in range(n)}
    full = sorted(labels[r][c] for (r, c), s in scores.items() if s == 1.0)
    substring = sorted(labels[r][c] for (r, c), s in scores.items() if 0.05 < s < 1.0)
    no_move = ds.score_answer(NO_MOVE_ANSWER, entry)
    ceil = {'declared': ceiling_terms(scores, key, declared_set(t, sets), no_move),
            'most': ceiling_terms(scores, key, sets['most'], no_move)}
    zl = zero_liberty_groups(ds, board)
    stones = sum(x in 'XO' for row in board for x in row)
    rec = {
        'template': t,
        'board_size': n,
        'key': ans,
        'key_point': list(key),
        'key_legal': key in caps,
        'key_captures': caps.get(key),
        'n_legal': len(caps),
        'capturing_moves': sorted([labels[r][c], v] for (r, c), v in caps.items() if v >= 1),
        **cls,
        'ceiling': ceil,
        'grader_full_credit': full,
        'substring_credit': substring,
        'no_move_score': no_move,
        'zero_liberty': zl,
        'stones': stones,
        'over_max_stones': stones > max_stones,
        'key_adjacent_white_liberties_after': (key_adjacent_white_liberties_after(ds, board, key)
                                               if cls['type'] == 'T1' else None),
        'rg_disagreements': [labels[r][c] for r, c in mv['disagree']],
        'checks': checks,
        'question_sha256': sha256(q),
        'board_rows': [''.join(row) for row in board],
    }
    return rec


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    tot = 0.0
    for i in range(k + 1):
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, tot)


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple:
    """The exact (Clopper-Pearson) two-sided 1 - alpha interval for k successes in n."""
    if n == 0:
        return (0.0, 1.0)

    def solve(f, target):
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    # lower: P(X >= k | p) = alpha/2  <=>  P(X <= k-1 | p) = 1 - alpha/2 (decreasing in p)
    lower = 0.0 if k == 0 else solve(lambda p: _binom_cdf(k - 1, n, p), 1 - alpha / 2)
    # upper: P(X <= k | p) = alpha/2 (decreasing in p)
    upper = 1.0 if k == n else solve(lambda p: _binom_cdf(k, n, p), alpha / 2)
    return (lower, upper)


# ---------------------------------------------------------------------------
# Summaries and decision rules (PROTOCOL.md section 7)
# ---------------------------------------------------------------------------

MATERIAL_RATE = 0.05     # outcome 1: material if the exact 95% lower bound is at least 5%
C2_MARGIN = 0.05         # outcome 2 (criterion C2): material if the ceiling is at least 5 pp below 100%


def outcome1_label(k: int, n: int) -> str:
    if n == 0:
        return 'no_items'
    if k == 0:
        return 'null'
    return 'material' if clopper_pearson(k, n)[0] >= MATERIAL_RATE else 'present_below_margin'


def ceiling_summary(recs: list, reading: str) -> dict:
    n = len(recs)
    if n == 0:
        return {'n': 0}
    up = sum(r['ceiling'][reading]['upper'] for r in recs) / n
    lo = sum(r['ceiling'][reading]['lower'] for r in recs) / n
    broken = [r for r in recs if r['ceiling'][reading]['broken']]
    kb = len(broken)
    loss = [1.0 - r['ceiling'][reading]['upper'] for r in broken]
    mean_loss = sum(loss) / kb if kb else 0.0
    ci = clopper_pearson(kb, n)
    return {
        'n': n,
        'upper_ceiling': up,
        'lower_ceiling': lo,
        'broken_items': kb,
        'broken_rate': kb / n,
        'broken_rate_ci95': list(ci),
        'mean_loss_per_broken_item': mean_loss,
        # the upper ceiling for the generator at these settings, from the interval on the count
        'upper_ceiling_ci95_from_count': [1.0 - ci[1] * mean_loss, 1.0 - ci[0] * mean_loss],
        'label_exact_on_these_items': ('null' if kb == 0 else
                                       ('material' if up <= 1.0 - C2_MARGIN else 'present_below_margin')),
        'label_generator_level': ('null' if kb == 0 else
                                  ('material' if 1.0 - ci[0] * mean_loss <= 1.0 - C2_MARGIN
                                   else 'present_below_margin')),
    }


def mechanism_table(recs: list) -> dict:
    """Cross-table of T1 against 'the planted group merged with an earlier White stone'
    (mechanism.py; descriptive). Items without a mechanism record are counted apart."""
    m = [r for r in recs if r.get('mechanism', {}).get('replayed')]
    return {
        'replayed': len(m),
        'not_replayed': len(recs) - len(m),
        'forced_move_is_key': sum(r['mechanism']['forced_is_key'] for r in m),
        'T1_merged': sum(r['type'] == 'T1' and r['mechanism']['merged'] for r in m),
        'T1_not_merged': sum(r['type'] == 'T1' and not r['mechanism']['merged'] for r in m),
        'not_T1_merged': sum(r['type'] != 'T1' and r['mechanism']['merged'] for r in m),
        'not_T1_not_merged': sum(r['type'] != 'T1' and not r['mechanism']['merged'] for r in m),
        'formations': {k: sum(r['mechanism']['formation'] == k for r in m) for k in ('plus', 'L', 'T')},
        'T1_by_formation': {k: sum(r['type'] == 'T1' and r['mechanism']['formation'] == k for r in m)
                            for k in ('plus', 'L', 'T')},
    }


def summarise(recs: list) -> dict:
    """Aggregate a list of item records (one group: a set or a pooled sample)."""
    ok = [r for r in recs if 'error' not in r]
    n = len(ok)
    types = {}
    for r in ok:
        k = r['type'] + (('-' + r['sub']) if r['sub'] else '')
        types[k] = types.get(k, 0) + 1
    by_template = {}
    for t in (0, 1, 2):
        rt = [r for r in ok if r['template'] == t]
        by_template[str(t)] = {'n': len(rt), 'primary': sum(r['primary'] for r in rt),
                               'as_declared': sum(r['as_declared'] for r in rt),
                               'T1': sum(r['type'] == 'T1' for r in rt),
                               'T2': sum(r['type'] == 'T2' for r in rt),
                               'T3': sum(r['type'] == 'T3' for r in rt)}
    prim = sum(r['primary'] for r in ok)
    decl = sum(r['as_declared'] for r in ok)
    t1 = sum(r['type'] == 'T1' for r in ok)
    t1_libs = {}
    for r in ok:
        if r['type'] == 'T1':
            v = str(r['key_adjacent_white_liberties_after'])
            t1_libs[v] = t1_libs.get(v, 0) + 1
    return {
        'items': len(recs),
        'errors': len(recs) - n,
        'checked': n,
        'outcome1_primary': {'count': prim, 'rate': prim / n if n else None,
                             'ci95': list(clopper_pearson(prim, n)), 'label': outcome1_label(prim, n)},
        'as_declared': {'count': decl, 'rate': decl / n if n else None, 'ci95': list(clopper_pearson(decl, n))},
        'T1_key_captures_nothing': {'count': t1, 'rate': t1 / n if n else None,
                                    'ci95': list(clopper_pearson(t1, n))},
        'types': dict(sorted(types.items())),
        'by_template': by_template,
        'class_declared': {c: sum(r['class_declared'] == c for r in ok) for c in ('A', 'B')},
        'class_most': {c: sum(r['class_most'] == c for r in ok) for c in ('A', 'B')},
        'outcome2_ceiling': {'declared': ceiling_summary(ok, 'declared'), 'most': ceiling_summary(ok, 'most')},
        'descriptive': {
            'zero_liberty_white_group_items': sum(r['zero_liberty']['O'] > 0 for r in ok),
            'zero_liberty_black_group_items': sum(r['zero_liberty']['X'] > 0 for r in ok),
            'substring_credit_items': sum(bool(r['substring_credit']) for r in ok),
            'over_max_stones_items': sum(r['over_max_stones'] for r in ok),
            'T1_white_liberties_after_key': dict(sorted(t1_libs.items())),
        },
        'mechanism': mechanism_table(ok),
        'pipeline_checks': {
            'grader_full_credit_not_only_key': sum(r['grader_full_credit'] != [r['key']] for r in ok),
            'rg_function_disagreements': sum(bool(r['rg_disagreements']) for r in ok),
            'board_or_size_differs_from_metadata': sum(not all(r['checks'].values()) for r in ok),
            'key_illegal': sum(r['type'] == 'key_illegal' for r in ok),
        },
    }
