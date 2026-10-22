"""MECH-H1-P9 (../MECH-H1-P9.md): the ablated pre-fix gate (documented 50 Hz) with the witness pair
{throttled_valve, wrong_impeller_or_trim} as a candidate, on D1 (ops-f3-002 attempt 0).

Run from the copied gate (D:/worldparts-data/h1/mech-p9/src) with the first check's environment:

    cd D:/worldparts-data/h1/mech-p9/src
    PYTHONPATH=. D:/worldparts-data/h1/mech/src/.venv/Scripts/python.exe <this file>

The checkpoint folder holds the first check's draw, setup and single-fault fits (reused as MECH-H1-P9 states);
everything else is computed again. The report goes to D:/worldparts-data/h1/mech-p9/p9_report.json.
"""

import json
import os
import sys
import time
from pathlib import Path

HERE = Path.cwd().resolve()
sys.path.insert(0, str(HERE))
os.environ["P9_PAIRS"] = "throttled_valve,wrong_impeller_or_trim"

import validation  # noqa: E402

assert Path(validation.__file__).resolve().parent.parent == HERE, f"wrong code imported: {validation.__file__}"

from generators.scheduler import Runtime  # noqa: E402
from validation.seqval import Checkpoint, code_hash, validate_draw  # noqa: E402

OUT = HERE.parent
LOG = OUT / "p9_run.log"


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [jsonable(v) for v in x]
    if hasattr(x, "item"):
        try:
            return x.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(x, (str, int, float, bool)) or x is None:
        return x
    return repr(x)


def main():
    ck = Checkpoint(str(HERE / "work" / "checkpoints" / "dev" / "ops-f3-002" / "a000"))
    task = ck.load("task.pkl")
    log(f"code {code_hash()}; task {task.task_id} stratum {task.stratum}; P9_PAIRS {os.environ['P9_PAIRS']}")
    rt = Runtime(workers=1, active_workers=1, log=log, work=str(HERE / "work"), what="MECH-H1-P9")
    t0 = time.time()
    try:
        rep, stage = validate_draw(rt, ck, task, log=log, tag="ops-f3-002/p9")
    finally:
        rt.shutdown()
    out = dict(stage=stage, accepted=rep.accepted, rejections=rep.rejections, rates=rep.rates, info=rep.info,
               timing=rep.timing, wall_s=round(time.time() - t0, 1), code=code_hash())
    (OUT / "p9_report.json").write_text(json.dumps(jsonable(out), indent=1), encoding="utf-8")
    log(f"done: stage {stage}; accepted {rep.accepted}; rejections {rep.rejections}")


if __name__ == "__main__":
    main()
