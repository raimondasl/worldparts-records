"""Controls (PROTOCOL.md section 8).

Negative controls: Reasoning Gym generators whose own gate checks uniqueness on what the solver
sees (games/mini_sudoku.py `_count_solutions`, lines 121-161; games/sudoku.py, lines 126-187).
The same two certificate classes are applied to them, with our own solver (not theirs):
- class B: the key is not a solution of the shown puzzle under the stated rules;
- class A: the shown puzzle has two or more solutions.
Expected: no certificate. A certificate there can only mean a fault in our code (or theirs).

Positive controls: Reasoning Gym's own tsumego `__getitem__`, run unmodified with a scripted
random source, (P1) on a position where an earlier White stone touches the planted formation,
so the fault must fire (T1), and (P0) on one where nothing touches it (no certificate). Hand-built
boards for each class are in tests/test_tsumego_audit.py.
"""
from __future__ import annotations

from random import Random

import tsumego_audit as ta

# ---------------------------------------------------------------------------
# Negative controls: sudoku and mini_sudoku
# ---------------------------------------------------------------------------

SUDOKU_FORMS = {
    # generator: (grid size, box rows, box cols, text before the grid)
    'mini_sudoku': (4, 2, 2, 'Solve this 4x4 Mini Sudoku puzzle:\n'),
    'sudoku': (9, 3, 3, 'Solve this Sudoku puzzle:\n'),
}


def parse_grid(lines: list, n: int) -> list:
    grid = []
    for ln in lines:
        cells = ln.split(' ')
        if len(cells) != n:
            raise ValueError(f'bad grid line {ln!r}')
        grid.append([0 if x == '_' else int(x) for x in cells])
    if len(grid) != n:
        raise ValueError('grid has the wrong number of rows')
    return grid


def parse_sudoku_question(gen: str, question: str) -> list:
    n, _, _, head = SUDOKU_FORMS[gen]
    i = question.index(head) + len(head)
    return parse_grid(question[i:].split('\n')[:n], n)


def _units(n: int, br: int, bc: int) -> list:
    units = [[(r, c) for c in range(n)] for r in range(n)]
    units += [[(r, c) for r in range(n)] for c in range(n)]
    units += [[(r, c) for r in range(R, R + br) for c in range(C, C + bc)]
              for R in range(0, n, br) for C in range(0, n, bc)]
    return units


def is_solution(grid: list, puzzle: list, n: int, br: int, bc: int) -> bool:
    if any(puzzle[r][c] and puzzle[r][c] != grid[r][c] for r in range(n) for c in range(n)):
        return False
    full = set(range(1, n + 1))
    return all({grid[r][c] for r, c in u} == full for u in _units(n, br, bc))


def count_solutions(puzzle: list, n: int, br: int, bc: int, limit: int = 2) -> int:
    """Our own backtracking count (first empty cell in row order, bit masks), up to `limit`."""
    g = [row[:] for row in puzzle]
    rows, cols, boxes = [0] * n, [0] * n, [0] * n

    def box(r, c):
        return (r // br) * (n // bc) + c // bc
    for r in range(n):
        for c in range(n):
            v = g[r][c]
            if v:
                b = 1 << v
                if rows[r] & b or cols[c] & b or boxes[box(r, c)] & b:
                    return 0
                rows[r] |= b
                cols[c] |= b
                boxes[box(r, c)] |= b
    empties = [(r, c) for r in range(n) for c in range(n) if not g[r][c]]
    count = 0

    def rec(i):
        nonlocal count
        if i == len(empties):
            count += 1
            return count >= limit
        r, c = empties[i]
        bx = box(r, c)
        used = rows[r] | cols[c] | boxes[bx]
        for v in range(1, n + 1):
            b = 1 << v
            if not used & b:
                rows[r] |= b
                cols[c] |= b
                boxes[bx] |= b
                stop = rec(i + 1)
                rows[r] &= ~b
                cols[c] &= ~b
                boxes[bx] &= ~b
                if stop:
                    return True
        return False
    rec(0)
    return count


def check_sudoku_entry(gen: str, ds, entry: dict) -> dict:
    n, br, bc, _ = SUDOKU_FORMS[gen]
    puzzle = parse_sudoku_question(gen, entry['question'])
    key = parse_grid(entry['answer'].split('\n'), n)
    key_ok = is_solution(key, puzzle, n, br, bc)
    sols = count_solutions(puzzle, n, br, bc, limit=2)
    return {
        'empty_cells': sum(v == 0 for row in puzzle for v in row),
        'key_is_solution': key_ok,
        'solutions_up_to_2': sols,
        'certificate_B': not key_ok,
        'certificate_A': sols >= 2,
        'certificate': (not key_ok) or sols >= 2,
        'key_full_credit': ds.score_answer(entry['answer'], entry) == 1.0,
        'puzzle_equals_metadata': puzzle == entry['metadata']['puzzle'],
        'question_sha256': ta.sha256(entry['question']),
    }


# ---------------------------------------------------------------------------
# Positive controls: RG's own __getitem__ with a scripted random source
# ---------------------------------------------------------------------------

class ScriptedRandom(Random):
    """Returns recorded values in order; each call's kind and range are checked."""

    def __init__(self, script: list):
        super().__init__(0)
        self.script = list(script)

    def _next(self, kind):
        if not self.script:
            raise RuntimeError(f'script exhausted at a {kind} call')
        k, v = self.script.pop(0)
        if k != kind:
            raise RuntimeError(f'script expected {k}, generator called {kind}')
        return v

    def randint(self, a, b):
        v = self._next('randint')
        if not a <= v <= b:
            raise RuntimeError(f'scripted {v} outside randint({a}, {b})')
        return v

    def random(self):
        return self._next('random')

    def choice(self, seq):
        v = self._next('choice')
        if v not in seq:
            raise RuntimeError(f'scripted {v!r} not among the choices')
        return v


def _scripts(templates: list) -> dict:
    """Both on a 9x9 board with max_stones 5 (one random stone), a "plus" formation centred at
    row index 4, column index 4 (E5); the key is F5.
    P1: the random stone is White at row 2, column 4 (E7), which touches the formation stone at
    E6. The fill covers only the formation stones' own liberties, so the merged group keeps
    D7, E8 and F7: the key captures nothing (T1). One decoy (Black, at G5) is placed.
    P0: the random stone is Black at A9, far away. The key captures the four formation stones and
    no other move captures (no certificate)."""
    return {
        'P1_fault_fires': [('randint', 9), ('randint', 2), ('randint', 4), ('random', 0.9),
                           ('randint', 4), ('randint', 4), ('choice', 'plus'),
                           ('choice', (4, 6)), ('random', 0.3), ('choice', templates[0])],
        'P0_clean': [('randint', 9), ('randint', 0), ('randint', 0), ('random', 0.1),
                     ('randint', 4), ('randint', 4), ('choice', 'plus'), ('choice', templates[1])],
    }


EXPECTED = {'P1_fault_fires': {'type': 'T1', 'sub': 'none', 'key': 'F5'},
            'P0_clean': {'type': 'none', 'sub': '', 'key': 'F5'}}


def scripted_item(rg, script: list) -> dict:
    """RG's own TsumegoDataset.__getitem__, unmodified, with the module's `Random` replaced by
    a scripted source for this one call."""
    mod = rg.games['tsumego']
    ds = rg.create_dataset('tsumego', seed=0, size=1, min_board_size=9, max_board_size=9, max_stones=5)
    rs = ScriptedRandom(script)
    orig = mod.Random
    mod.Random = lambda *_a, **_k: rs
    try:
        item = ds[0]
    finally:
        mod.Random = orig
    if rs.script:
        raise RuntimeError(f'{len(rs.script)} scripted values were not used')
    return item


def positive_controls(rg) -> dict:
    """Run P1 and P0 through the checker. passed: each gives its expected type and key."""
    probe = rg.create_dataset('tsumego', seed=0, size=1)
    templates = probe._prompt_templates
    out = {}
    for name, script in _scripts(templates).items():
        item = scripted_item(rg, script)
        cert_ds = rg.create_dataset('tsumego', seed=0, size=1, min_board_size=9, max_board_size=9, max_stones=5)
        rec = ta.certify_entry(cert_ds, item, max_stones=5)
        exp = EXPECTED[name]
        rec['expected'] = exp
        rec['question'] = item['question']
        rec['passed'] = all(rec[k] == v for k, v in exp.items())
        out[name] = rec
    return {'items': out, 'passed': all(r['passed'] for r in out.values())}
