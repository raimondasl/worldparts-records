"""Loading, prompt parsing and item-to-model mapping for CLadder v1.5 (development file).

Data pins (development only):
- full_v1.5_default.csv: HF causal-nlp/CLadder revision 18d684e4,
  sha256 d9f74e43dcd7a3a98eae35d5ec462b434162d3625402a9f595163c7d2a030676
- cladder-v1-meta-models.json and cladder-v1-questions.json: github causalNLP/cladder
  commit 3d2d1169 (hashes recorded in the run summary).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

import engine
import shown
from engine import Model

DATA = Path('D:/worldparts-data/external')
CSV = DATA / 'cladder' / 'full_v1.5_default.csv'
REPO = DATA / 'cladder-repo'
META = REPO / 'data' / 'cladder-v1-meta-models.json'
QUESTIONS = REPO / 'data' / 'cladder-v1-questions.json'
CSV_SHA256 = 'd9f74e43dcd7a3a98eae35d5ec462b434162d3625402a9f595163c7d2a030676'

NUMERIC_TYPES = ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away')


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def load_items() -> pd.DataFrame:
    return pd.read_csv(CSV, keep_default_na=False)


@lru_cache(maxsize=1)
def load_meta() -> List[dict]:
    with open(META, encoding='utf-8') as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_questions() -> List[dict]:
    with open(QUESTIONS, encoding='utf-8') as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Prompt parsing
# ---------------------------------------------------------------------------

_PCT = re.compile(r'(?<![\w.])(\d{1,3})%')
_CORR = re.compile(r'the correlation between .+ is (-?\d+\.\d{2})\.')

# question polarity patterns (templates: interventional.py:96-97, ett.py:16-18,
# mediators.py:113-116 and 198-200, associative.py:16-17, 170-172, 322-325,
# interventional.py:360-363). Each pattern must match exactly once.
_POLARITY = {
    'ate': (re.compile(r'^Will .+ (increase|decrease) the chance of .+\?$'), {'increase': True, 'decrease': False}),
    'ett': (re.compile(r'would it be (more|less) likely to see .+\?$'), {'more': True, 'less': False}),
    'nde': (re.compile(r'^If we disregard the mediation effect through .+, would .+ (positively|negatively) affect .+\?$'),
            {'positively': True, 'negatively': False}),
    'nie': (re.compile(r'^Does .+ (positively|negatively) affect .+ through .+\?$'), {'positively': True, 'negatively': False}),
    'marginal': (re.compile(r'^Is .+ (more|less) likely than .+ overall\?$'), {'more': True, 'less': False}),
    'correlation': (re.compile(r'^Is the chance of .+ (larger|smaller) when observing .+\?$'), {'larger': True, 'smaller': False}),
    'exp_away': (re.compile(r'does the chance of .+ (increase|decrease) when .+\?$'), {'increase': True, 'decrease': False}),
    'collider_bias': (re.compile(r'does it mean that .+ (affects|does not affect) .+\?$'), {'affects': True, 'does not affect': False}),
}


@dataclass
class Parsed:
    background: Optional[str]
    given: str
    question: str
    numbers: List[int]
    polarity: Optional[bool]
    corr_shown: Optional[float] = None
    problems: List[str] = field(default_factory=list)


def split_question(text: str) -> Tuple[str, str]:
    """Split 'given info. Question?' at the last '. ' (given info always ends with '.')."""
    text = text.strip()
    i = text.rfind('. ')
    if i < 0:
        return '', text
    return text[:i + 1], text[i + 2:]


def parse_prompt(prompt: str, qt: str, background: Optional[str]) -> Parsed:
    problems = []
    if background is not None and prompt.startswith(background + ' '):
        rest = prompt[len(background) + 1:]
    else:
        rest = prompt
        if background is not None:
            problems.append('background-prefix-mismatch')
    given, question = split_question(rest)
    numbers = [int(x) for x in _PCT.findall(given)]
    if _PCT.search(question):
        problems.append('percent-in-question')
    polarity = None
    if qt in _POLARITY:
        pat, words = _POLARITY[qt]
        ms = list(pat.finditer(question))
        if len(ms) != 1:
            problems.append(f'polarity-parse-{len(ms)}')
        else:
            polarity = words[ms[0].group(1)]
    corr = None
    if qt == 'collider_bias':
        mc = _CORR.search(given)
        corr = float(mc.group(1)) if mc else None
    return Parsed(background, given, question, numbers, polarity, corr, problems)


_REPORTED = re.compile(r'=\s*(-?\d+\.\d+)\s*$')


def reported_value(reasoning: str) -> Optional[float]:
    """The 2-decimal value at the end of the worked solution (second-last line)."""
    lines = reasoning.split('\n')
    if len(lines) < 2:
        return None
    m = _REPORTED.search(lines[-2].strip())
    return float(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Mapping items to released hidden models
# ---------------------------------------------------------------------------

class ModelIndex:
    """Meta-models grouped by (story_id, graph_id); models built lazily and cached."""

    def __init__(self, meta: List[dict]):
        self.meta = {mm['model_id']: mm for mm in meta}
        self.by_sg: Dict[Tuple[str, str], List[int]] = {}
        for mm in meta:
            self.by_sg.setdefault((mm['story_id'], mm['graph_id']), []).append(mm['model_id'])
        self._models: Dict[int, Model] = {}
        self._render: Dict[Tuple[int, str, str], Tuple[float, ...]] = {}

    def model(self, mid: int) -> Model:
        if mid not in self._models:
            self._models[mid] = Model.from_params(self.meta[mid]['params'])
        return self._models[mid]

    def rendering(self, mid: int, qt: str, how: str) -> Optional[Tuple[float, ...]]:
        """Shown values of model `mid` for query type `qt`; how = 'exact' or 'bp'."""
        key = (mid, qt, how)
        if key not in self._render:
            mm = self.meta[mid]
            qs = shown.quantities(qt, mm['structure'])
            if qs is None:
                self._render[key] = None
            else:
                m = self.model(mid)
                fn = None
                if how == 'bp' and mm['graph_id'] not in shown.LOOP_FREE:
                    from bp import faithful_cond
                    fn = faithful_cond
                self._render[key] = tuple(shown.render(m, qs, fn))
        return self._render[key]


GT_KEY = {'ate': 'ATE(Y | X)', 'ett': 'ETT(Y | X)', 'nde': 'NDE(Y | X)', 'nie': 'NIE(Y | X)',
          'marginal': 'P(Y=1)'}


def key_value(idx: 'ModelIndex', mid: int, qt: str) -> float:
    """The answer key's value for (model, query type), as the generator computed it.
    Stored in the meta-model `groundtruth` block (generator.py:340-348) for ate, ett,
    nde, nie and marginal. Not stored for correlation and exp_away; for those we
    recompute it with the generator's formula and the BP replica (both graphs involved
    are such that BP equals exact there; see bp.bp_equals_exact)."""
    if qt in GT_KEY:
        return float(idx.meta[mid]['groundtruth'][GT_KEY[qt]])
    from bp import faithful_cond
    m = idx.model(mid)
    if qt == 'correlation':
        px = faithful_cond(m, 'X', {})
        return m.prob(X=1, Y=1) / px - m.prob(X=0, Y=1) / (1 - px)
    if qt == 'exp_away':
        return faithful_cond(m, 'Y', {'X': 1, 'V3': 1}) - faithful_cond(m, 'Y', {'V3': 1})
    raise KeyError(qt)


@dataclass
class Mapping:
    item_id: int
    model_id: Optional[int]
    status: str  # 'unique', 'ambiguous-equivalent', 'ambiguous', 'none', 'structural'
    candidates: List[int]
    render_match_bp: Optional[bool] = None
    render_match_exact: Optional[bool] = None
    note: str = ''


def _pct_list(vals) -> List[int]:
    return [engine.pct_int(v) for v in vals]


def map_item(row, idx: ModelIndex) -> Tuple[Mapping, Optional[Parsed]]:
    """Mapping key: (story_id, graph_id) + the model's `background` text is a prefix of the
    prompt + the model's builder is compatible with the item (deterministic models for
    det-counterfactual items, Bernoulli models otherwise) + for numeric items, every
    displayed percentage equals the generator-faithful rendering (BP replica) of the model."""
    qt = row['query_type']
    sg = (row['story_id'], row['graph_id'])
    cands = []
    for mid in idx.by_sg.get(sg, []):
        mm = idx.meta[mid]
        if not row['prompt'].startswith(mm['background'] + ' '):
            continue
        is_det = mm['equation_type'] == 'deterministic'
        if (qt == 'det-counterfactual') != is_det:
            continue
        cands.append(mid)
    if not cands:
        return Mapping(int(row['id']), None, 'none', []), None
    parsed = parse_prompt(row['prompt'], qt, idx.meta[cands[0]]['background'])
    if qt in NUMERIC_TYPES:
        hits = [mid for mid in cands if idx.rendering(mid, qt, 'bp') is not None
                and _pct_list(idx.rendering(mid, qt, 'bp')) == parsed.numbers]
        if len(hits) == 1:
            mid = hits[0]
            return Mapping(int(row['id']), mid, 'unique', hits, True,
                           _pct_list(idx.rendering(mid, qt, 'exact')) == parsed.numbers), parsed
        if len(hits) > 1:
            # tie-break 1: the candidate's key value must reproduce the item's label under
            # the generator's rule and the 2-decimal value printed in the worked solution
            rep = reported_value(row['reasoning'])
            keep = []
            for mid in hits:
                kv = key_value(idx, mid, qt)
                ok_label = parsed.polarity is not None and engine.answer(qt, kv, parsed.polarity) == row['label']
                ok_value = rep is None or abs(kv - rep) <= 0.005 + 1e-9
                if ok_label and ok_value:
                    keep.append(mid)
            if len(keep) == 1:
                mid = keep[0]
                return Mapping(int(row['id']), mid, 'unique-after-key-tiebreak', hits, True,
                               _pct_list(idx.rendering(mid, qt, 'exact')) == parsed.numbers,
                               note=f'{len(hits)} models render the prompt; one reproduces label and printed value'), parsed
            pool = keep or hits
            p0 = json.dumps(idx.meta[pool[0]]['params'])
            same = all(json.dumps(idx.meta[h]['params']) == p0 for h in pool)
            st = 'ambiguous-equivalent' if same else 'ambiguous'
            return Mapping(int(row['id']), pool[0] if same else None, st, pool, True,
                           _pct_list(idx.rendering(pool[0], qt, 'exact')) == parsed.numbers), parsed
        return Mapping(int(row['id']), None, 'none', cands, False, None, 'no candidate renders the numbers'), parsed
    if qt == 'collider_bias':
        hits = []
        for mid in cands:
            m = idx.model(mid)
            c = engine.pearson_correlation(m, 'X', 'Y', V3=1)
            if parsed.corr_shown is not None and f'{c:.2f}' == f'{parsed.corr_shown:.2f}':
                hits.append(mid)
        st = 'unique' if len(hits) == 1 else ('ambiguous' if hits else 'none')
        return Mapping(int(row['id']), hits[0] if len(hits) == 1 else None, st, hits or cands,
                       note='matched on the displayed correlation (2 decimals)'), parsed
    if qt == 'det-counterfactual':
        return Mapping(int(row['id']), None, 'structural', cands,
                       note='deterministic: matched by formulas in det_check'), parsed
    return Mapping(int(row['id']), None, 'structural', cands, note='no displayed numbers'), parsed
