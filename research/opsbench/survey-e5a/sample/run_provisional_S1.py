"""Run sample.py (PROTOCOL.md Appendix C, unchanged) on the provisional S1-only eligible list.

Only S1 has screened (no S2, no J), so sample/eligible.txt does not exist yet and sample.py must not be
run on it. This wrapper executes the exact text of sample.py with one substitution: the input path
sample/eligible.txt -> sample/eligible-provisional-S1.txt. Run from the repository root:

    uv run --no-project --python 3.12 python opsbench/survey-e5a/sample/run_provisional_S1.py

With --families FILE (JSON {benchmark_id: [family, ...]}), it also applies sample.py's draw_family to each
listed benchmark and prints the draws.
"""
import contextlib, io, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
src = (HERE / "sample.py").read_text(encoding="utf-8")
OLD = '"opsbench/survey-e5a/sample/eligible.txt"'
NEW = '"opsbench/survey-e5a/sample/eligible-provisional-S1.txt"'
assert src.count(OLD) == 1
ns = {"__name__": "sample_provisional"}
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    exec(compile(src.replace(OLD, NEW), "sample.py (provisional input)", "exec"), ns)
out = json.loads(buf.getvalue())
out["input"] = "opsbench/survey-e5a/sample/eligible-provisional-S1.txt (S1 only; not eligible.txt)"
if len(sys.argv) > 2 and sys.argv[1] == "--families":
    fam = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    out["family_draws"] = {b: {"families": sorted(f), "drawn": ns["draw_family"](b, f)} for b, f in fam.items()}
print(json.dumps(out, indent=2))
