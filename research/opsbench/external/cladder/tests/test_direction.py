"""The direction-recovery rule of PROTOCOL-draft.md, section 4 (predictions.recover_direction).

On development items, where the printed direction is known, the rule must recover it on
every item where it identifies one, and must report 'not identified' only for items whose
answer is the same under both directions (review of 2026-10-08, fix 2)."""
import json
from pathlib import Path

import pytest

import engine
from predictions import ITEMS, recover_direction


def rec(qt, label, *values):
    return {'query_type': qt, 'label': label, 'per_model': [{'gen_value': v} for v in values]}


def test_rule_on_constructed_records():
    # outside the 0.005 zone the two directions give opposite answers
    assert recover_direction(rec('ate', 'yes', 0.03)) is True
    assert recover_direction(rec('ate', 'no', 0.03)) is False
    # ETT has the inverted sign (ett.py:104-115)
    assert recover_direction(rec('ett', 'yes', 0.03)) is False
    # inside the zone both directions answer 'no': not identified
    assert recover_direction(rec('nie', 'no', 0.004)) is None
    assert recover_direction(rec('nde', 'no', -0.0049)) is None
    # exactly zero gives 'unknown' for ATE under both directions: not identified
    assert recover_direction(rec('ate', 'no', 0.0)) is None
    # marginal: the side of 0.5 decides; no cut
    assert recover_direction(rec('marginal', 'yes', 0.503)) is True
    assert recover_direction(rec('marginal', 'yes', 0.497)) is False
    # candidates that disagree: not identified
    assert recover_direction(rec('ate', 'yes', 0.03, -0.03)) is None
    assert recover_direction(rec('ate', 'yes', 0.03, 0.02)) is True


@pytest.mark.skipif(not ITEMS.exists(), reason='development items.jsonl not present')
def test_rule_recovers_printed_direction_on_development_items():
    items = [json.loads(l) for l in ITEMS.read_text(encoding='utf-8').splitlines() if l.strip()]
    num = [r for r in items if 'per_model' in r]
    assert len(num) == 6952
    lost = []
    for r in num:
        d = recover_direction(r)
        if d is None:
            lost.append(r['item_id'])
            # not identified only where both directions give the same answer for some candidate
            assert any(engine.answer(r['query_type'], p['gen_value'], True)
                       == engine.answer(r['query_type'], p['gen_value'], False) for p in r['per_model'])
        else:
            assert d == r['polarity'], r['item_id']
    assert len(lost) == 109
    for i in (13292, 21105, 24996):  # C2 flips whose key lies inside the zone
        assert i in lost
