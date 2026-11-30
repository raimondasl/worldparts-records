import os
import sys
from pathlib import Path

# RUN-CONFIRM.md requires one BLAS thread: the development reproductions compare floats exactly,
# and differ by about 1e-13 with more threads. Set before numpy is imported by any test module.
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope='session')
def items():
    import data
    return data.load_items()


@pytest.fixture(scope='session')
def idx():
    import data
    return data.ModelIndex(data.load_meta())


def item_context(items, idx, item_id, reading='own-spec'):
    import data
    import run_dev
    row = items[items.id == item_id].iloc[0]
    mp, parsed = data.map_item(row, idx)
    return row, mp, parsed, run_dev.make_ctx(row, parsed, idx, mp.model_id, reading)
