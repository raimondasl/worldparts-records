"""H3a timing checks (PREREG-H3A-draft 10.9), development k only, one process at a time, idle priority, BLAS 1 thread.

1. 0bc65c2 screens through e3_gate_run's test switch (k 13062, a direct-on-line train; k 13115, the measured double).
2. O20: census X at HEAD (6613304) on F4/G-ind j2 development draws 11010, 11014, ..., 11030, one process per k.
Each child's CPU (user + kernel) is read with GetProcessTimes. Results go to <OUT>/timing.jsonl.
"""
import ctypes
import ctypes.wintypes as wt
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time

ROOT = "C:/Users/raimo/world-model/worldparts-opsbench"
PY = "D:/worldparts-data/mutation/venv-branch/Scripts/python.exe"
OUT = sys.argv[1]
CENSUS_OUT = "D:/worldparts-data/census/h3a-timing-20261016"
SRC = {"6613304": "D:/worldparts-data/census/src-6613304", "0bc65c2": "D:/worldparts-data/census/src-0bc65c2"}
SCREENS = [13062, 13115]
F4_J2 = [11010, 11014, 11018, 11022, 11026, 11030]

k32 = ctypes.windll.kernel32
k32.SetPriorityClass(k32.GetCurrentProcess(), 0x40)  # IDLE_PRIORITY_CLASS, inherited by the children


def cpu_s(handle):
    c, e, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    k32.GetProcessTimes(int(handle), ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut))
    f = lambda t: (t.dwHighDateTime << 32 | t.dwLowDateTime) / 1e7  # noqa: E731
    return f(kt) + f(ut)


def env(tmp):
    os.makedirs(tmp, exist_ok=True)
    return dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1", TMP=tmp, TEMP=tmp)


def run(name, cmd, tmp, log):
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as fh:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env(tmp), stdout=fh, stderr=subprocess.STDOUT)
        p.wait()
        cpu = cpu_s(p._handle)
    rec = dict(job=name, rc=p.returncode, cpu_s=round(cpu, 1), wall_s=round(time.time() - t0, 1),
               end=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(f"{OUT}/timing.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    return rec


sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
spec = importlib.util.spec_from_file_location("e3g", f"{ROOT}/research/e3_gate_run.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)

os.makedirs(OUT, exist_ok=True)
ks = SCREENS
e3_x = {}
for c, n in G.CR.CELL_N.items():
    for k in ks:
        e3_x.setdefault(f"{c}|j{k % n}", []).append(k)
kl = (json.dumps(dict(e3_x=e3_x, e3_sub_order=ks), indent=1) + "\n").encode()
sub = (json.dumps(dict(sub=ks, full_gate_k=ks), indent=1) + "\n").encode()
open(f"{OUT}/KLISTS-dev.json", "wb").write(kl)
open(f"{OUT}/SUBSAMPLE-dev.json", "wb").write(sub)
test = dict(block=[min(ks), max(ks)], screen_root=f"{OUT}/screen", full_root=f"{OUT}/full", seed_wait_s=0)
DRIVER = ("import importlib.util, json, sys\ncfg = json.loads(sys.argv[1])\n"
          "spec = importlib.util.spec_from_file_location('e3_gate_run', cfg['path'])\n"
          "G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)\n"
          "sys.exit(G.main(cfg['argv'], _test=cfg['test']))\n")
for k in ks:
    v = "0bc65c2"
    argv = ["--stage", "screen", "--block", "E3", "--version-src", SRC[v], "--klists", f"{OUT}/KLISTS-dev.json",
            "--klists-sha256", sha(kl), "--subsample", f"{OUT}/SUBSAMPLE-dev.json", "--subsample-sha256", sha(sub),
            "--out", f"{test['screen_root']}/{v}/k{k:05d}", "--k", str(k)]
    cfg = dict(path=f"{ROOT}/research/e3_gate_run.py", argv=argv, test=test)
    print(run(f"screen-{v}-k{k}", [PY, "-B", "-P", "-c", DRIVER, json.dumps(cfg)], f"{OUT}/tmp",
              f"{OUT}/screen-{v}-k{k}.log"), flush=True)

for k in F4_J2:
    cmd = [PY, "-B", "-P", f"{ROOT}/research/census_x.py", "run", "--version-src", SRC["6613304"],
           "--out", f"{CENSUS_OUT}/k{k}", "--cells", "F4/G-ind", "--k", str(k)]
    print(run(f"censusX-6613304-F4j2-k{k}", cmd, f"{OUT}/tmp", f"{OUT}/census-k{k}.log"), flush=True)
print("TIMING DONE", flush=True)
