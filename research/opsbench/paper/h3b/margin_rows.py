"""H3b amendment 4, item 1 (D52): Table H.9's split, as a logged result.

The frozen margin_curves.py gives class counts only. Table H.9 also splits them into certified, borderline, undecided
and none found, and by group; that split comes from the frozen outcomes.y_reading(rec, margin=...). This script loads
outcomes.py by path after checking its SHA-256, calls y_reading at the three margins with its defaults, and writes one
row per record and margin: the keys y_reading returns, plus input (one of the four file lists), margin, source and
line (the record's place in its file, from 1). It reads finished labeller records only, from constant file lists with
no glob. Standard library only.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    $PY -B -P margin_rows.py --out D:/worldparts-data/h3b-stage1/amendment-4/margin-curves/h9-rows.jsonl

Without --development the script takes only that --out and refuses anything else, and refuses an --out that exists.
It stops before writing unless the record counts are the amendment's (23, 23, 30, 19) and the E2 file has its SHA-256.

**Development switch (amendment 4, item 12).**
    $PY -B -P margin_rows.py --development --k 12008 10022 --records <a.jsonl> <b.jsonl> --out <file>
    $PY -B -P margin_rows.py --development --selftest
Its k and input paths come from the command line, one k per records file. Each file must hold records of that k, any
k below 10000 is refused, outcomes.py's pin is still checked, and it writes only under SELFTESTS.

Exit codes: 0 written; 2 a refusal; 3 a hash or count mismatch; 1 a crash. It prints one line.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUTCOMES = os.path.join(HERE, "outcomes.py")
OUTCOMES_SHA256 = "f561bc90f7d8ff9c8385616be88b774db0a8aa802183c0f74a376eb04d93f9f7"  # FREEZE-H3B.sha256
MARGINS = ("power_0.10", "ln3", "ln10")  # margin_curves.MARGINS
DEV_K_MIN = 10000
OUT = "D:/worldparts-data/h3b-stage1/amendment-4/margin-curves/h9-rows.jsonl"
SELFTESTS = "D:/worldparts-data/h3b-stage1/amendment-4-selftests"
L = "D:/worldparts-data/labeller/reported"
A = "D:/worldparts-data/h3b-stage1/analysis"
SUB = (2448, 1126, 1306, 1152, 2163, 2982, 2027, 1854, 1891, 2760, 1054, 1702, 2147, 2824, 2542, 2683, 1072, 2976,
       2512, 1182, 2155, 2896, 2474)  # SUBSAMPLE-H3A.json's sub
E4K = (3066, 3115, 3123, 3176, 3248, 3307, 3326, 3382, 3387, 3418, 3475, 3558, 3576, 3696, 3728, 3742, 3795, 3931,
       3966)
E2_FILE = f"{A}/e2-collect/labeller.jsonl"
E2_SHA256 = "24c17c20f9f98b91adbf5b55b96952367ab0ac065571932ad92e77c8b4e0cd2f"  # ANALYSIS-H3B-STAGE1.sha256 line 101
INPUTS = (("e3-0bc65c2", tuple(f"{L}/e3y-0bc65c2-s1/k{k:05d}/records.jsonl" for k in SUB)),
          ("e3-6613304", tuple(f"{L}/e3y-head-s1/k{k:05d}/records.jsonl" for k in SUB)),
          ("e2", (E2_FILE,)),
          ("e4", tuple(f"{L}/e4-lab-s1/k{k:05d}/records.jsonl" for k in E4K)))
EXPECTED = {"e3-0bc65c2": 23, "e3-6613304": 23, "e2": 30, "e4": 19}


class Refused(Exception):
    """Exit 2."""


class Mismatch(Exception):
    """Exit 3."""


def norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p))).replace("\\", "/").rstrip("/")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_outcomes(path=OUTCOMES, want=OUTCOMES_SHA256):
    """outcomes.py from the very bytes whose SHA-256 is checked here."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if sha256_bytes(raw) != want:
        raise Mismatch(f"{path}: SHA-256 {sha256_bytes(raw)}, pinned {want}")
    spec = importlib.util.spec_from_file_location("outcomes", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["outcomes"] = mod
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


def parse(argv):
    """dict(selftest, inputs, out, ks); argparse's own refusals raise SystemExit(2)."""
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise Refused(f"options must be given once each and as separate tokens: {bad}")
    ap = argparse.ArgumentParser(prog="margin_rows.py", add_help=False, allow_abbrev=False)
    ap.add_argument("--out", required="--development" not in argv)
    if "--development" not in argv:
        a = ap.parse_args(argv)
        if norm(a.out) != norm(OUT):
            raise Refused(f"--out must be {OUT}")
        return dict(selftest=False, inputs=INPUTS, out=a.out, ks=None)
    ap.add_argument("--development", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--k", nargs="+", default=None)
    ap.add_argument("--records", nargs="+", default=None)
    a = ap.parse_args(argv)
    if a.selftest:
        if a.out or a.k or a.records:
            raise Refused("--selftest takes nothing else")
        return dict(selftest=True)
    if not (a.out and a.k and a.records) or len(a.k) != len(a.records):
        raise Refused("--development takes --out, --k and --records, one k per records file")
    if not all(x.isdecimal() and int(x) >= DEV_K_MIN for x in a.k):
        raise Refused(f"--development refuses any k below {DEV_K_MIN}: {a.k}")
    if not norm(a.out).startswith(norm(SELFTESTS) + "/"):
        raise Refused(f"--development writes only under {SELFTESTS}")
    return dict(selftest=False, inputs=(("development", tuple(a.records)),), out=a.out, ks=[int(x) for x in a.k])


def rows_of(oc, inputs, ks=None) -> tuple:
    """(rows, records per input). In development each file's records must be of its k."""
    rows, n = [], {}
    i_file = 0
    for name, paths in inputs:
        n[name] = 0
        for path in paths:
            for line, rec in enumerate(oc.read_jsonl(path), 1):
                if ks is not None:
                    got = oc.k_of((rec.get("draw") or {}).get("id"))
                    if got != ks[i_file] or got < DEV_K_MIN:
                        raise Refused(f"{path} line {line}: a record of k {got}, not {ks[i_file]}")
                n[name] += 1
                for margin in MARGINS:
                    rows.append(dict(input=name, margin=margin, source=norm(path), line=line,
                                     **oc.y_reading(rec, margin=margin)))
            i_file += 1
    return rows, n


def write_rows(rows, out) -> str:
    data = "".join(json.dumps(r) + "\n" for r in rows).encode("utf-8")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out + ".tmp", "xb") as fh:
        fh.write(data)
    os.replace(out + ".tmp", out)
    return sha256_bytes(data)


def check_pin(path, want) -> None:
    with open(path, "rb") as fh:
        got = sha256_bytes(fh.read())
    if got != want:
        raise Mismatch(f"{path}: SHA-256 {got}, pinned {want}")


def run(oc, p) -> int:
    if os.path.lexists(p["out"]):
        raise Refused(f"{p['out']} exists: nothing is overwritten")
    if p["ks"] is None:
        check_pin(E2_FILE, E2_SHA256)
    rows, n = rows_of(oc, p["inputs"], p["ks"])
    if p["ks"] is None and n != EXPECTED:
        raise Mismatch(f"records per input {n}, not {EXPECTED}")
    sha = write_rows(rows, p["out"])
    print(f"margin_rows: {len(rows)} rows, {sum(n.values())} records x {len(MARGINS)} margins ({n}) into "
          f"{norm(p['out'])}, sha256 {sha}", flush=True)
    return 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    try:
        p = parse(argv)
        oc = load_outcomes()
        return selftest(oc) if p["selftest"] else run(oc, p)
    except SystemExit as e:  # argparse: a refusal
        return 2 if e.code else 0
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr, flush=True)
        return 2
    except Mismatch as e:
        print(f"mismatch: {e}", file=sys.stderr, flush=True)
        return 3


def selftest(oc) -> int:
    """Fake records under SELFTESTS, a new folder each time; no real record is opened."""
    base = f"{SELFTESTS}/selftest-margin-rows/{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%S%fZ')}"
    os.makedirs(base)
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def rc(args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(args)

    def jl(name, recs):
        path = f"{base}/{name}"
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in recs))
        return path

    rec = oc._lab("non_identifiable", label="interior", did="x/k10001")
    s = rec["settings"]["documented"]
    s["class_V_int"]["ln3"] = s["class"]["ln3"] = "absorbed"
    s["class"]["ln10"] = "void"
    a, b = jl("a.jsonl", [rec]), jl("b.jsonl", [oc._lab("absorbed", did="x/k10002")])
    o1 = f"{base}/rows.jsonl"
    ok(rc(["--development", "--k", "10001", "10002", "--records", a, b, "--out", o1]) == 0, "a development run")
    rows = oc.read_jsonl(o1)
    ok(len(rows) == 6 and [r["margin"] for r in rows[:3]] == list(MARGINS), "one row per record and margin, in order")
    ok([r["row"] for r in rows[:3]] == ["interior", "absorbed", "void"], f"y_reading at each margin: {rows[:3]}")
    ok(rows[0]["key"] == "primary/power_0.10:hi" and rows[1]["key"] == "primary/ln3:hi", "the margin reaches y_reading")
    ok(rows[3]["k"] == 10002 and rows[3]["line"] == 1 and rows[3]["source"] == norm(b), "source, line and k")
    ok(rc(["--development", "--k", "10001", "10002", "--records", a, b, "--out", o1]) == 2, "an --out that exists")
    bad = oc._lab("absorbed", overrides={"dol_band": 0.5, "slip": "iec"}, did="x/k10001")
    try:
        main(["--development", "--k", "10001", "--records", jl("bad.jsonl", [bad]), "--out", f"{base}/x.jsonl"])
        ok(False, "y_reading's defaults refuse another band")
    except ValueError:
        pass
    ok(not os.path.exists(f"{base}/x.jsonl"), "a failed reading writes nothing")
    for args, why in ((["--development", "--k", "9999", "--records", a, "--out", f"{base}/1"], "a k below 10000"),
                      (["--development", "--k", "3966", "--records", a, "--out", f"{base}/2"], "a real k"),
                      (["--development", "--k", "10002", "--records", a, "--out", f"{base}/3"], "another k's records"),
                      (["--development", "--k", "10001", "10002", "--records", a, "--out", f"{base}/4"], "k per file"),
                      (["--development", "--k", "10001", "--records", a, "--out", "D:/worldparts-data/x"], "the root"),
                      (["--development", "--k=10001", "--records", a, "--out", f"{base}/5"], "--opt=value"),
                      (["--development", "--selftest", "--k", "10001"], "--selftest takes nothing else"),
                      (["--out", f"{base}/6"], "a real run's --out is the constant"),
                      (["--out", OUT, "--records", a], "a real run takes only --out"),
                      (["--out", OUT, "--development2"], "an unknown option"), (["--ou", OUT], "no abbreviation"),
                      ([], "a real run names --out")):
        ok(rc(args) == 2, f"refused: {why}")
        ok(not any(os.path.exists(f"{base}/{i}") for i in range(1, 7)), f"nothing written: {why}")
    fake = jl("outcomes-copy.py", [])
    try:
        load_outcomes(fake)
        ok(False, "a changed outcomes.py is refused")
    except Mismatch:
        pass
    try:
        check_pin(fake, E2_SHA256)
        ok(False, "a changed E2 file is refused")
    except Mismatch:
        pass
    ok(len(SUB) == 23 == len(set(SUB)) and len(E4K) == 19 == len(set(E4K)), "the constant k lists")
    ok([len(p) for _, p in INPUTS] == [23, 23, 1, 19] and sum(EXPECTED.values()) == 95, "the constant file lists")
    if fails:
        print(f"margin_rows selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"margin_rows selftest: OK (in {base})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
