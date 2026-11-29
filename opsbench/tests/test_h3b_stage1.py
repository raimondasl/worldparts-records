"""Tests of research/h3b_stage1.py (H3B-WORKPLAN S1): the order, the cost model, the jobs builder and the counter.

Development k only, through the test switch (``main(argv, _test=...)``): fake k lists of dev-e2 k (14000-14999) and
a data root in a temporary folder. The scope runs and E4 draws are made by research/e4_scope.py with its stubs
(tests/test_e4_scope.py's fixture: nothing is drawn); every other run record (AV-min, the labeller, E2's draws and
diff baseline, the regrade) is written by the tests as the wrappers write them. No wrapper runs; the commands the
builder writes are parsed by each wrapper's own parser. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_h3b_stage1.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys

import pytest
from test_e2_reported import export_template, isolated_imports, sha  # noqa: F401
from test_e4_scope import E4_KS, M1_KS, env  # noqa: F401
from test_e4_scope import ES as ES_T  # the scope tool with its stubs (the env fixture sets them)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "research", file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load("h3b_stage1_under_test", "h3b_stage1.py")
RK = H.RK
LR = _load("labeller_reported_parse", "labeller_reported.py")
AR = _load("avmin_reported_parse", "avmin_reported.py")
E2P = _load("e2_reported_parse", "e2_reported.py")
ECP = _load("e2_census_parse", "e2_census.py")
ESP = _load("e2_screen_parse", "e2_screen.py")
CR = _load("courtesy_run_check", "courtesy_run.py")

SUB_KS = [14040, 14041, 14043]
EXT_KS = [14048]
T0 = "2026-10-27T00:00:00Z"
_OPENED = dict(armed=False, paths=[])


def _hook(event, args):
    if _OPENED["armed"] and event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _OPENED["paths"].append(RK.norm(os.fsdecode(args[0])))


sys.addaudithook(_hook)


def lines(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def record(path, exit=0, time=T0, **end):
    """A wrapper's run record as the wrappers write it: a start line and (unless ``exit`` is None) an end line."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(event="start", time_utc=time)) + "\n")
        if exit is not None:
            fh.write(json.dumps(dict(event="end", time_utc=time, exit=exit, **end)) + "\n")


@pytest.fixture
def small(monkeypatch):
    """Small frames: 3 E4 draws in stage 1 and 4 in all, one labelled ACCEPT, 2 admitted E2 draws."""
    for name, v in (("E4_V1", 3), ("E4_ALL", 4), ("E4_ACCEPTS", 1), ("E2_N_ADMIT", 2), ("E2_SPARE", 0),
                    ("SCOPE_BATCH", {"E4": 5, "E2-M1": 2})):
        monkeypatch.setattr(H, name, v)


@pytest.fixture
def cfg(env, tmp_path, small):  # noqa: F811
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB_KS}))
    ext = tmp_path / "SUBSAMPLE-EXT.json"
    ext.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": EXT_KS}))
    c = dict(schema=H.CONFIG_SCHEMA, campaign="t1", python="PY", checkout=ROOT,
             klists_h3b=dict(path=env.h3b, sha256=env.h3b_sha), subsample=dict(path=str(sub), sha256=sha(sub)),
             subsample_ext=dict(path=str(ext), sha256=sha(ext)), exports={"head": env.src, "0bc65c2": "OLD-SRC"},
             e3_draws=None, e2_screens=None, e2_admission="screen", regrade={"E4": [str(tmp_path / "regrade.jsonl")]})
    env.cfg_path = str(tmp_path / "stage1.json")
    env.fdata = RK.settings(env.test)["data_root"]  # forward slashes, as the builder writes paths
    env.out = str(tmp_path / "jobs")
    env.cfg = c
    save(env)
    return env


def save(e):
    with open(e.cfg_path, "w", encoding="utf-8") as fh:
        json.dump(e.cfg, fh)


def build(e, at=None):
    st = H.RK.settings(e.test)
    ctx = H.Ctx(H.load_config(e.cfg_path), st, at=None if at is None else H.utc(at))
    return ctx, H.build(ctx)


def jobs_of(b, stage="stage1"):
    return {j["name"]: j for s in b[stage] for j in s["jobs"]}


def run_scope_tool(e, job):
    """Run a built e4_scope job through the scope tool itself (its stubs draw nothing)."""
    argv = job["cmd"][4:]
    assert job["cmd"][:4] == ["PY", "-B", "-P", f"{ROOT}/research/e4_scope.py"]
    assert ES_T.main(argv, _test=e.test) == RK.EXIT_OK, argv


def item_of(b, step, **kw):
    s = next(s for s in b["stage1"] + b["stage2"] if s["step"] == step)
    return next(i for i in s["items"] if all(i.get(x) == v for x, v in kw.items()))


# ---------------------------------------------------------------------------------------- plan and rules


def test_the_window_and_the_plan():
    w = H.window()
    assert abs(w["days"] - (6 + 23 / 24)) < 1e-9
    assert [round(w["cpu_h"][r]) for r in H.RATES] == [77, 139, 244]  # the work plan's 77 / 139 / 244
    p = H.plan_table()
    s1 = [r for r in p["rows"] if r["stage"] == "stage 1"]
    assert [r["block"] for r in s1] == ["E3 Y", "E3 O21 replacements", "E2 at 2 and 1 Hz", "E4 draws 1-60",
                                        "E3 W at HEAD"]
    assert [r["block"] for r in p["rows"] if r["stage"] == "stage 2"] == [
        "E2f generator-space baseline", "E4 draws 61-100", "E3 W at 0bc65c2", "E2 third dose, 0.5 Hz", "M8"]
    t = p["totals"]["stage 1"]
    assert t["low"] < t["central"] < t["high"] and 60 < t["central"] < w["cpu_h"]["low"]
    # hand checks of three blocks (central): E3 Y 46 x (19/30 x 1,128 + 11/30 x 1,773); E4's AV-min 60 x 590
    assert abs(s1[0]["cpu_h"]["central"] - 46 * round(19 / 30 * 1128 + 11 / 30 * 1773) / 3600) < 1e-9
    e4 = next(ln for ln in s1[3]["lines"] if ln["what"] == "AV-min")  # E2 (S1.3) before E4 (S1.4): OWNER-17
    assert abs(e4["cpu_h"][1] - 60 * 590 / 3600) < 1e-9
    assert all(v[3] for v in H.UNITS.values())  # every unit names its source
    assert H.UNITS["avmin"][:3] == (518, 590, 1141) and H.UNITS["lab_train"][:3] == (1628, 1773, 1954)
    assert H.BUDGET == {"station": "20", "train": "15"} and H.T_FIT == 1.25
    # the screens: the pilot's 8.68 CPU-h for 72 screens (434 s), plus a job's start; 32 E2 screens in stage 1
    assert H.UNITS["screen"][:3] == (405, 434, 1440) and H.UNITS["screen_job"][1] == 434 + H.UNITS["job"][1]
    scr = [ln for ln in s1[2]["lines"] if ln["unit"] == "screen_job"]
    # every M1 screen runs (C3 reads cell E2-1): no low count of 0
    assert [ln["count"][1] for ln in scr] == [8, 12, 12] and [ln["count"][0] for ln in scr] == [6, 12, 12]
    assert H.E2_SCREEN_OPS == ("M1b", "M1")
    md = H.plan_md(p)
    assert "| S1.4 | E4 draws 1-60 |" in md and "stage 2 (after the cut-off)" in md


def test_the_plan_command(tmp_path, capsys):
    out = tmp_path / "plan.json"
    assert H.main(["plan", "--json", str(out)]) == 0
    assert "77 / 139 / 244 CPU-h" in capsys.readouterr().out
    assert json.load(open(out, encoding="utf-8"))["window"]["t_r_prime"] == H.T_R_PRIME
    assert H.main(["plan", "--t-r-prime", "2026-10-28T00:00:00Z"]) == 0
    assert "60 / 109 / 191 CPU-h" in capsys.readouterr().out  # the work plan's row for a Tuesday freeze
    assert H.main(["plan", "--t-r-prime", "Monday"]) == RK.EXIT_REFUSED


def test_the_e4_queue_rule():
    q = H.e4_queue([(1, "ACCEPT"), (2, "REJECT"), (3, "ACCEPT"), (4, "BAND_DEPENDENT"), (5, "ACCEPT")], n_accepts=2,
                   within=4)
    assert q == {1: True, 2: True, 3: True, 4: False, 5: False}  # draw 5 is past draw 4: no ACCEPT is labelled
    q = H.e4_queue([(1, None), (2, "ACCEPT"), (3, "ACCEPT"), (4, "REJECT")], n_accepts=2, within=60)
    assert q == {1: None, 2: True, 3: None, 4: True}  # draw 1 may be an ACCEPT: draw 3's rank is open
    q = H.e4_queue([(1, "ACCEPT"), (2, "ACCEPT"), (3, None), (4, "ACCEPT")], n_accepts=2, within=60)
    assert q == {1: True, 2: True, 3: None, 4: False}
    q = H.e4_queue([(1, "ERROR"), (2, "OUT_OF_SCOPE"), (3, "MARGIN_DEPENDENT")])
    assert q == {1: False, 2: False, 3: False}


def test_the_e2_admission_walk():
    a = H.e2_admission([(1, True), (2, False), (3, None), (4, True), (5, True)], n=2)
    assert [x["chosen"] for x in a] == [True, False, None, None, False]  # two admitted before 5: it is out
    a = H.e2_admission([(1, True), (2, True), (3, None), (4, True)], n=2)
    assert [x["chosen"] for x in a] == [True, True, False, False]
    a = H.e2_admission([(1, None), (2, True), (3, True)], n=2)
    assert [x["chosen"] for x in a] == [None, True, None]


def test_config_refusals(cfg, capsys):
    good = dict(cfg.cfg)
    for bad in (dict(good, schema="x"), dict(good, extra=1), dict(good, campaign="k1"), dict(good, campaign="S1"),
                dict(good, campaign="a b"), dict(good, exports={"0bc65c2": "x"}), dict(good, e2_admission="maybe"),
                dict(good, klists_h3b=dict(path=cfg.h3b, sha256="0" * 64)),
                dict(good, klists_h3b=dict(path=cfg.h3b)), dict(good, regrade={"E3": []}),
                dict(good, regrade={"E2": "regrade.jsonl"}), dict(good, regrade={"E3W": [1]}),
                dict(good, t_r_prime="Monday")):
        cfg.cfg = bad
        save(cfg)
        assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == RK.EXIT_REFUSED, bad
    assert not os.path.exists(cfg.out)
    cfg.cfg = good
    save(cfg)
    with pytest.raises(ValueError):
        H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=dict(cfg.test, block=[13999, 14999]))


# ---------------------------------------------------------------------------------------- E4


def test_e4_waves_end_to_end(cfg, tmp_path, capsys):
    # wave 0: no record: the scope batches, the E2 scope, nothing else of E4
    assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == 0
    lst = json.load(open(f"{cfg.out}/stage1-jobs.json", encoding="utf-8"))
    assert CR.check_jobs(lst)  # the courtesy runner's own check of a jobs file
    names = [j["name"] for j in lst]
    assert names == ["e2-scope-p001-002", "e2-scope-p003-004", "e4-scope-p001-005", "e4-scope-p006-009"]  # E2 first
    out0 = capsys.readouterr().out
    assert "S1.1 waits: no E3 draws manifest yet" in out0
    _, b = build(cfg)
    for j in lst[2:]:  # E4's scope
        run_scope_tool(cfg, jobs_of(b)[j["name"]])
    # wave 1: the draws of E4 draws 1-3 (stage 1) and draw 4 (stage 2)
    _, b = build(cfg)
    j1, j2 = jobs_of(b), jobs_of(b, "stage2")
    draws = [n for n in j1 if n.startswith("e4-draw-")]
    assert draws == ["e4-draw-k14003", "e4-draw-k14010", "e4-draw-k14011"] and "e4-draw-k14018" in j2
    assert not set(j1) & set(j2)  # the two lists share no job
    for n in draws:
        run_scope_tool(cfg, j1[n])
    # wave 2: AV-min on each draw, with the draw's pickle hash
    _, b = build(cfg)
    j1 = jobs_of(b)
    av = [j1[f"e4-avmin-k{k:05d}"] for k in (14003, 14010, 14011)]
    for j in av:
        a = AR.parse(j["cmd"][4:])
        assert a.block == "E4" and a.klists_sha256 == cfg.h3b_sha and a.run == "e4-avmin-t1"
        k = int(a.k)
        assert a.task_sha256 == sha(f"{cfg.fdata}/avmin/reported/e4-draws-t1/k{k:05d}/task.pkl")
        assert a.draw == f"{cfg.fdata}/avmin/reported/e4-draws-t1/k{k:05d}" and a.job == f"k{k:05d}"
        assert j["env"]["PYTHONPATH"] == ROOT
    # the AV-min jobs finish (records as the runner writes them); decisions at the decide's T_fit 1.5
    for j, dec in zip(av, ("ACCEPT", "REJECT", "ACCEPT"), strict=True):
        jd = j["meta"]["job_dir"]
        record(f"{jd}/avmin_reported.jsonl")
        with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(id=f"E4/{os.path.basename(jd)}", decision=dec)) + "\n")
    _, b = build(cfg)
    assert not [n for n in jobs_of(b) if n.startswith("e4-lab-")]  # no regrade yet: nothing queued
    s = next(s for s in b["stage1"] if s["step"] == "S1.4")
    assert "--t-fit 1.25 --no-gate-lookup" in s["regrade"] and "e4-avmin-t1/k*" in s["regrade"]
    assert "E4 draws 1-3: 3 awaiting the regrade at T_fit 1.25" in s["waiting"]
    assert s["awaiting_regrade"] == ["E4 draw 1 k14003", "E4 draw 2 k14010", "E4 draw 3 k14011"]
    # the regrade at T_fit 1.25: draw 1 stays an ACCEPT, draw 2 a REJECT; draw 3 an ACCEPT past the first one
    rg = tmp_path / "regrade.jsonl"
    with open(rg, "w", encoding="utf-8") as fh:
        for j, dec in zip(av, ("ACCEPT", "REJECT", "ACCEPT"), strict=True):
            jd = j["meta"]["job_dir"]
            fh.write(json.dumps(dict(decision_json=f"{jd}/E4__{os.path.basename(jd)}/decision.json".replace("/", "\\"),
                                     t_fit=dict(record=1.5, applied=1.25), reproduces=True,
                                     record=dict(decision="ACCEPT"), regraded=dict(decision=dec))) + "\n")
    _, b = build(cfg)
    j1 = jobs_of(b)
    lab = {n: j for n, j in j1.items() if n.startswith("e4-lab-")}
    assert sorted(lab) == ["e4-lab-k14003", "e4-lab-k14010"]  # the first ACCEPT (E4_ACCEPTS 1 here), the REJECT
    assert item_of(b, "S1.4", k=14011)["queued"] is False and item_of(b, "S1.4", k=14011)["finished"]
    for j in lab.values():
        own, labt = LR.split_argv(j["cmd"][4:])
        a = LR.parse(own)
        opts = LR.labeller_options(labt)
        k = int(a.k)
        assert a.block == "E4" and a.version_src == cfg.src and j["env"]["PYTHONPATH"] == cfg.src
        assert a.avmin_decision == f"{cfg.fdata}/avmin/reported/e4-avmin-t1/k{k:05d}/E4__k{k:05d}/decision.json"
        assert opts[opts.index("--budget") + 1] == ("20" if k == 14003 else "15")  # stations 20, trains 15
        assert opts[:8] == list(H.LABELLER_SETTING)
    # the counter: only draw 3 (no labeller queued) has finished
    ctx, _ = build(cfg)
    c = H.count(ctx, [])
    assert c["slip"]["e4_finished"] == 1 and c["slip"]["moves"]
    record(f"{cfg.fdata}/labeller/reported/e4-lab-t1/k14003/labeller_reported.jsonl", time="2026-10-28T00:00:00Z")
    record(f"{cfg.fdata}/labeller/reported/e4-lab-t1/k14010/labeller_reported.jsonl", time="2026-11-03T00:00:00Z")
    ctx, _ = build(cfg)
    assert H.count(ctx, [])["slip"]["e4_finished"] == 3
    ctx, _ = build(cfg, at=H.CUTOFF)  # read at the cut-off: draw 2's labeller ended after it
    c = H.count(ctx, [])
    assert c["slip"]["e4_finished"] == 2
    assert "at or after" in c["slip"]["verdict"] and "moves to" in c["slip"]["verdict"]
    ctx, _ = build(cfg, at="2026-10-26T00:00:00Z")  # before anything ended
    c = H.count(ctx, [])
    assert c["slip"]["e4_finished"] == 0 and "before 2026-11-02T11:00:00Z" in c["slip"]["verdict"]
    # another regrade: draw 1 a REJECT, draws 2 and 3 ACCEPTs: draw 2 is now the first ACCEPT, draw 3 past it
    with open(rg, "w", encoding="utf-8") as fh:
        for j, dec in zip(av, ("REJECT", "ACCEPT", "ACCEPT"), strict=True):
            jd = j["meta"]["job_dir"]
            fh.write(json.dumps(dict(decision_json=f"{jd}/E4__{os.path.basename(jd)}/decision.json",
                                     t_fit=dict(applied=1.25), reproduces=True, regraded=dict(decision=dec))) + "\n")
    _, b = build(cfg)
    assert sorted(n for n in jobs_of(b) if n.startswith("e4-lab-")) == ["e4-lab-k14003", "e4-lab-k14010"]
    assert item_of(b, "S1.4", k=14011)["queued"] is False


def test_a_regrade_line_that_does_not_reproduce_holds_the_item(cfg, tmp_path):
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E4"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    run_scope_tool(cfg, jobs_of(b)["e4-draw-k14003"])
    _, b = build(cfg)
    jd = jobs_of(b)["e4-avmin-k14003"]["meta"]["job_dir"]
    record(f"{jd}/avmin_reported.jsonl")
    with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(id="E4/k14003", decision="REJECT")) + "\n")
    with open(tmp_path / "regrade.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(decision_json=f"{jd}/E4__k14003/decision.json", t_fit=dict(applied=1.25),
                                 reproduces=False, regraded=dict(decision="REJECT"))) + "\n")
    _, b = build(cfg)
    assert "e4-lab-k14003" not in jobs_of(b)
    assert item_of(b, "S1.4", k=14003)["state"] == "the regrade does not reproduce the record (held)"
    with open(tmp_path / "regrade.jsonl", "w", encoding="utf-8") as fh:  # a regrade at another T_fit
        fh.write(json.dumps(dict(decision_json=f"{jd}/E4__k14003/decision.json", t_fit=dict(applied=1.5),
                                 reproduces=True, regraded=dict(decision="REJECT"))) + "\n")
    _, b = build(cfg)
    assert "e4-lab-k14003" not in jobs_of(b)
    with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:  # out of scope: decided, nothing queued
        fh.write(json.dumps(dict(id="E4/k14003", decision="OUT_OF_SCOPE")) + "\n")
    _, b = build(cfg)
    it = item_of(b, "S1.4", k=14003)
    assert it["decision"] == "OUT_OF_SCOPE" and it["queued"] is False and it["finished"]


def test_the_regrade_command(cfg, capsys):
    """S1.4's regrade as data (the run loop runs it): argv, env, the file it writes, and whether config regrade names
    that file."""
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E4"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    run_scope_tool(cfg, jobs_of(b)["e4-draw-k14003"])
    _, b = build(cfg)
    assert next(s for s in b["stage1"] if s["step"] == "S1.4")["regrade_cmd"] is None  # nothing to regrade yet
    jd = jobs_of(b)["e4-avmin-k14003"]["meta"]["job_dir"]
    record(f"{jd}/avmin_reported.jsonl")
    with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(id="E4/k14003", decision="ACCEPT")) + "\n")
    _, b = build(cfg)
    s = next(s for s in b["stage1"] if s["step"] == "S1.4")
    rc = s["regrade_cmd"]
    assert rc["block"] == "E4" and rc["name"] == "e4-avmin-t1-tfit"
    assert rc["argv"] == ["PY", "-B", "-P", f"{ROOT}/research/avmin_regrade.py", "--name", "e4-avmin-t1-tfit",
                          "--runs", f"{cfg.fdata}/avmin/reported/e4-avmin-t1/k*", "--t-fit", "1.25",
                          "--no-gate-lookup"]
    assert rc["env"] == {"PYTHONPATH": ROOT, "PYTHONDONTWRITEBYTECODE": "1"}
    assert rc["out"] == f"{cfg.fdata}/avmin/regrade/e4-avmin-t1-tfit/regrade.jsonl" and rc["configured"] is False
    assert s["regrade"] == " ".join(rc["argv"][:7]) + f' "{rc["argv"][7]}" --t-fit 1.25 --no-gate-lookup'
    assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == 0
    assert "config regrade does not name" in capsys.readouterr().out
    meta = json.load(open(f"{cfg.out}/stage1-jobs.meta.json", encoding="utf-8"))
    assert next(x for x in meta["steps"] if x["step"] == "S1.4")["regrade_cmd"] == json.loads(json.dumps(rc))
    cfg.cfg["regrade"] = {"E4": [rc["out"]]}
    save(cfg)
    _, b = build(cfg)
    assert next(s for s in b["stage1"] if s["step"] == "S1.4")["regrade_cmd"]["configured"] is True


def test_a_failed_job_is_listed_again_and_a_finished_one_is_not(cfg):
    _, b = build(cfg)
    j = jobs_of(b)["e4-scope-p001-005"]
    record(f"{j['meta']['job_dir']}/e4_scope.jsonl", exit=1)
    _, b = build(cfg)
    assert jobs_of(b)["e4-scope-p001-005"]["meta"]["state"] == "failed"
    assert "e4-scope-p001-005" in [x["name"] for x in H.runner_list(b["stage1"])]


# ---------------------------------------------------------------------------------------- E2


def e2_finish_draw(job, k, applied=("M1", "M1b"), clean_sha="c" * 64, mut_sha="d" * 64, time=T0, infeasible=(),
                   not_applicable=()):
    """An E2 draw job's run record as e2_reported.py writes it (draws_made: mutation.json's infeasible and
    not-applicable keys)."""
    base = f"{job['meta']['job_dir']}/draw/F3_G-ind/k{k:04d}/a001".lower()  # the record's paths are normalised
    record(f"{job['meta']['job_dir']}/e2_reported.jsonl", time=time,
           draws=[dict(variant="clean", path=f"{base}/clean", ks_named=[k], **{"task.pkl": clean_sha}),
                  dict(variant="mut", path=f"{base}/mut", ks_named=[k], applied=list(applied),
                       infeasible=list(infeasible), not_applicable=list(not_applicable), **{"task.pkl": mut_sha})])


def avmin_finish(job, decision="ACCEPT", time=T0):
    """An AV-min job's folder as avmin_reported.py leaves it: the run record and the results row (its item id: block,
    k and variant), no decision.json (the builder reads its path only)."""
    m = job["meta"]
    record(f"{m['job_dir']}/avmin_reported.jsonl", time=time)
    item = f"{m['block']}/k{m['k']:05d}" + (f"/{m['variant']}" if m.get("variant") else "")
    with open(f"{m['job_dir']}/results.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(id=item, k=m["k"], decision=decision)) + "\n")


def write_regrade(path, jobs, decision="ACCEPT", applied=1.25, reproduces=True, mode="w"):
    """Regrade lines (avmin_regrade.py's regrade.jsonl) of finished AV-min jobs, keyed by their decision.json."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8") as fh:
        for j in jobs:
            fh.write(json.dumps(dict(decision_json=j["meta"]["decision_json"], t_fit=dict(record=1.5, applied=applied),
                                     reproduces=reproduces, record=dict(decision="ACCEPT"),
                                     regraded=dict(decision=decision))) + "\n")


def e2_finish_screen(job, accepted=True, time=T0, line=None):
    """A screen job's folder as research/e2_screen.py leaves it: the verdict line (screen.jsonl) and the run record
    whose end line holds the line's SHA-256."""
    m, a = job["meta"], ESP.parse(job["cmd"][4:])
    ln = line or dict(schema=ESP.LINE_SCHEMA, k=m["k"], variant=m["variant"], op=m["op"], dose=m["dose"],
                      accepted=accepted, verdict="accept" if accepted else "reject", rejections=[],
                      fitcheck_proxy=1.0, task_sha256=a.task_sha256, time_utc=time)
    os.makedirs(m["job_dir"], exist_ok=True)
    p = f"{m['job_dir']}/{H.SCREEN_LINE}"
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(ln) + "\n")
    record(f"{m['job_dir']}/e2_screen.jsonl", time=time, screen_line=dict(path=p, sha256=sha(p)))


def e2_scoped_and_drawn(cfg, finish=None):
    """The E2 scope pass and every candidate's draws (two DOL trains, k14026 valve_flow and k14034 fixed)."""
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E2-M1"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    j1 = jobs_of(b)
    for n in [n for n in j1 if n.startswith("e2-draw-")]:
        (finish or (lambda job, k: e2_finish_draw(job, k)))(j1[n], j1[n]["meta"]["k"])
    return j1


def test_e2_waves_end_to_end(cfg, tmp_path):
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E2-M1"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    j1 = jobs_of(b)
    draws = sorted(n for n in j1 if n.startswith("e2-draw-"))
    assert draws == sorted(f"e2-draw-{op}-{d}-k{k:05d}" for k in (14026, 14034) for op in ("m1", "m1b")
                           for d in ("2hz", "1hz"))  # the two DOL trains: valve_flow and fixed (E2 keeps both)
    assert not [n for n in j1 if n.startswith("e2-screen-")]  # nothing to screen before the draws
    for n in draws:
        a = E2P.parse(j1[n]["cmd"][4:])
        E2P.parse_op(a.op)
        op, dose = a.op.split(":")
        assert a.block == "E2-M1" and a.run == f"e2-{op.lower()}-{H.dose_label(float(dose))}-t1"
    for n in draws:
        e2_finish_draw(j1[n], j1[n]["meta"]["k"], applied=("M1",) if "-m1-" in n else ("M1b",))
    # wave: the clean twins' screens (admission), on the M1 at 2 Hz run's clean twin; nothing downstream yet
    _, b = build(cfg)
    j1 = jobs_of(b)
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert "screens of clean twins (research/e2_screen.py jobs, run e2-screen-clean)" in s["waiting"]
    assert sorted(n for n in j1 if n.startswith("e2-screen-")) == ["e2-screen-clean-k14026", "e2-screen-clean-k14034"]
    assert not [n for n in j1 if n.startswith(("e2-avmin", "e2-lab", "e2-diff"))]
    assert not s["doses"]["2"]["complete"] and "admission: 0 of 2 draws known" in s["doses"]["2"]["missing"]
    sc = j1["e2-screen-clean-k14026"]
    a = ESP.parse(sc["cmd"][4:])  # the screen's own parser takes the command the builder wrote
    assert a.block == "E2-M1" and a.klists_sha256 == cfg.h3b_sha and a.k == "14026" and a.task_sha256 == "c" * 64
    assert a.draw == f"{cfg.fdata}/mutation/reported/e2-m1-2hz-t1/k14026/draw/F3_G-ind/k14026/a001/clean"
    assert ESP.EC.DRAW_RE.search(a.draw) and a.run == "e2-screen-clean-t1" and a.job == "k14026.clean"
    assert sc["meta"]["kind"] == "screen" and sc["meta"]["cost_s"] == H.UNITS["screen_job"][1]
    assert sc["meta"]["job_dir"] == f"{cfg.fdata}/mutation/reported/e2-screen-clean-t1/k14026.clean"
    # the clean screens finish: both admitted
    for k in (14026, 14034):
        e2_finish_screen(j1[f"e2-screen-clean-k{k:05d}"])
    _, b = build(cfg)
    j1 = jobs_of(b)
    assert item_of(b, "S1.3", k=14026)["state"] == "admitted" and item_of(b, "S1.3", k=14034)["chosen"] is True
    down = sorted(n for n in j1 if n.startswith(("e2-avmin", "e2-lab", "e2-diff")))
    assert len(down) == 2 * 3 * 5  # two draws; AV-min, labeller, diff; the clean twin and four mutated draws
    mscr = sorted(n for n in j1 if n.startswith("e2-screen-m"))
    assert mscr == sorted(f"e2-screen-{op}-{d}-k{k:05d}" for k in (14026, 14034) for op in ("m1", "m1b")
                          for d in ("2hz", "1hz"))  # M1b's and M1's mutated draws (E2_SCREEN_OPS)
    m = ESP.parse(j1["e2-screen-m1b-1hz-k14026"]["cmd"][4:])
    assert m.draw == f"{cfg.fdata}/mutation/reported/e2-m1b-1hz-t1/k14026/draw/F3_G-ind/k14026/a001/mut"
    assert m.job == "k14026.mut" and m.run == "e2-screen-m1b-1hz-t1" and m.task_sha256 == "d" * 64
    # the order: in the step and in the runner's list, every screen before every AV-min and labeller job
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    kinds = [j["meta"]["kind"] for j in s["jobs"]]
    assert max(i for i, x in enumerate(kinds) if x == "screen") < min(i for i, x in enumerate(kinds)
                                                                       if x in ("avmin", "labeller"))
    lst = [x["name"] for x in H.runner_list(b["stage1"])]
    assert max(lst.index(n) for n in mscr) < min(lst.index(n) for n in down if not n.startswith("e2-diff"))
    av = j1["e2-avmin-m1b-1hz-k14026"]
    a = AR.parse(av["cmd"][4:])
    assert a.job == "k14026.mut" and a.task_sha256 == "d" * 64 and a.run == "e2-avmin-m1b-1hz-t1"
    assert a.draw == f"{cfg.fdata}/mutation/reported/e2-m1b-1hz-t1/k14026/draw/F3_G-ind/k14026/a001/mut"
    assert ECP.DRAW_RE.search(a.draw)  # the diff baseline's layout check matches the case kept
    cl = AR.parse(j1["e2-avmin-clean-k14026"]["cmd"][4:])
    assert cl.job == "k14026.clean" and cl.draw.endswith("e2-m1-2hz-t1/k14026/draw/F3_G-ind/k14026/a001/clean")
    d = ECP.parse(j1["e2-diff-m1-2hz-k14034"]["cmd"][4:])
    assert d.job == "k14034.mut" and ECP.DRAW_RE.search(d.draw) and d.run == "e2-diff-m1-2hz-t1"
    own, labt = LR.split_argv(j1["e2-lab-clean-k14034"]["cmd"][4:])
    la = LR.parse(own)
    assert la.block == "E2-M1" and la.job == "k14034" and LR.labeller_options(labt)[-1] == "15"
    # every downstream job finishes; AV-min's decisions await E2's regrade at T_fit 1.25 (PREREG-H3B 6.4)
    av = [j1[n] for n in down if j1[n]["meta"]["kind"] == "avmin"]
    for n in down:
        if j1[n]["meta"]["kind"] == "avmin":
            avmin_finish(j1[n])
        else:
            record(f"{j1[n]['meta']['job_dir']}/{H.WRAPPERS[j1[n]['meta']['kind']][2]}")
    ctx, b = build(cfg)
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert len(s["awaiting_regrade"]) == 10 and "E2 k14026 clean twin" in s["awaiting_regrade"]
    assert "E2 k14034 M1b 1 Hz" in s["awaiting_regrade"] and "E2 AV-min jobs: 10 " + H.AWAITING in s["waiting"]
    assert "k14026 M1 2 Hz avmin (awaiting the regrade at T_fit 1.25)" in s["doses"]["2"]["missing"]
    assert "k14034 clean twin avmin (awaiting the regrade at T_fit 1.25)" in s["doses"]["1"]["missing"]
    rc = s["regrade_cmd"]
    assert rc["block"] == "E2" and rc["out"] == f"{cfg.fdata}/avmin/regrade/e2-avmin-t1-tfit/regrade.jsonl"
    runs = [rc["argv"][i + 1] for i, x in enumerate(rc["argv"]) if x == "--runs"]
    assert runs == [f"{cfg.fdata}/avmin/reported/e2-avmin-{t}-t1/k*" for t in (
        "clean", "m1-2hz", "m1b-2hz", "m1-1hz", "m1b-1hz", "m1-0p5hz", "m1b-0p5hz")]  # stage 2's dose too
    assert rc["argv"][-3:] == ["--t-fit", "1.25", "--no-gate-lookup"] and rc["configured"] is False
    c = H.count(ctx, [])
    assert c["slip"]["e2_doses_complete"] == 0
    # the regrade: config regrade names E2's file; the screens of the mutated draws are then what each dose misses
    write_regrade(rc["out"], av)
    cfg.cfg["regrade"] = dict(cfg.cfg["regrade"], E2=[rc["out"]])
    save(cfg)
    ctx, b = build(cfg)
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert s["awaiting_regrade"] == [] and s["regrade_cmd"] is None
    assert sorted(s["doses"]["2"]["missing"]) == sorted(f"k{k} {op} 2 Hz screen" for k in (14026, 14034)
                                                        for op in ("M1", "M1b"))
    assert item_of(b, "S1.3", k=14026)["clean"]["avmin"] == "done"
    assert "decision" not in json.dumps(item_of(b, "S1.3", k=14026))  # the meta holds no E2 decision
    for n in mscr:
        e2_finish_screen(j1[n], accepted="m1-" in n)  # the screen accepts M1 and rejects M1b
    ctx, b = build(cfg)
    c = H.count(ctx, [])
    assert c["slip"]["e2_doses_complete"] == 2 and c["slip"]["doses"]["1"]["complete"]
    assert ctx.screen(14026, "mut", "M1b", 2.0, "d" * 64) is False and ctx.screen(14026, "mut", "M1", 1.0) is True
    assert not ctx.warnings
    # stage 2: the third dose on the admitted draws only, with its screens
    j2 = jobs_of(b, "stage2")
    assert sorted(n for n in j2 if n.startswith("e2-draw-")) == sorted(
        f"e2-draw-{op}-0p5hz-k{k:05d}" for k in (14026, 14034) for op in ("m1", "m1b"))
    assert not [n for n in j2 if "clean" in n]  # one clean twin a k, in stage 1
    for n in [n for n in j2 if n.startswith("e2-draw-")]:
        e2_finish_draw(j2[n], j2[n]["meta"]["k"], applied=("M1",) if "-m1-" in n else ("M1b",))
    _, b = build(cfg)
    assert sorted(n for n in jobs_of(b, "stage2") if n.startswith("e2-screen-")) == sorted(
        f"e2-screen-{op}-0p5hz-k{k:05d}" for k in (14026, 14034) for op in ("m1", "m1b"))
    # stage 2's AV-min jobs await the same regrade as stage 1's: one E2 file
    for j in [j for j in jobs_of(b, "stage2").values() if j["meta"]["kind"] == "avmin"]:
        avmin_finish(j)
    _, b = build(cfg)
    s24 = next(s for s in b["stage2"] if s["step"] == "S2.4")
    assert len(s24["awaiting_regrade"]) == 4 and s24["regrade_cmd"]["argv"] == rc["argv"]
    assert s24["regrade_cmd"]["configured"] is True
    assert next(s for s in b["stage1"] if s["step"] == "S1.3")["regrade_cmd"] is None


def test_e2_a_rejected_twin_and_an_operator_not_applicable(cfg):
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E2-M1"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    j1 = jobs_of(b)
    for n in [n for n in j1 if n.startswith("e2-draw-")]:
        k = j1[n]["meta"]["k"]
        e2_finish_draw(j1[n], k, applied=() if "m1b-1hz" in n else ("M1", "M1b"),
                       clean_sha=("e" if n == "e2-draw-m1b-2hz-k14034" else "c") * 64)
    _, b = build(cfg)
    j1 = jobs_of(b)
    e2_finish_screen(j1["e2-screen-clean-k14026"], accepted=False)
    e2_finish_screen(j1["e2-screen-clean-k14034"], accepted=True)
    ctx, b = build(cfg)
    assert item_of(b, "S1.3", k=14026)["state"] == "rejected: its screen"
    assert "e2-screen-clean-k14026" in jobs_of(b)  # listed with its candidate, finished
    it = item_of(b, "S1.3", k=14034)
    assert it["chosen"] is True and it["doses"]["1"]["M1b"] == "infeasible (recorded, not counted): M1b not applied"
    assert it["infeasible"] == [dict(op="M1b", dose=1.0, why="M1b not applied")]
    assert it["clean"]["screen"] == "done"
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert "admission: 1 of 2 draws known" in s["doses"]["2"]["missing"]  # the frame holds no third DOL train
    assert any("drew different clean pickles" in w for w in ctx.warnings)
    assert not [n for n in jobs_of(b) if n.endswith("k14026") and n.startswith(("e2-avmin", "e2-lab", "e2-screen-m"))]
    assert "e2-screen-m1b-1hz-k14034" not in jobs_of(b) and "e2-screen-m1-1hz-k14034" in jobs_of(b)


def test_e2_a_screen_line_that_is_not_its_records_is_no_verdict(cfg):
    j1 = e2_scoped_and_drawn(cfg)
    _, b = build(cfg)
    j1 = jobs_of(b)
    sc = j1["e2-screen-clean-k14026"]
    e2_finish_screen(sc)
    with open(f"{sc['meta']['job_dir']}/{H.SCREEN_LINE}", "a", encoding="utf-8") as fh:
        fh.write("\n")  # the file is not the one the record names
    other = j1["e2-screen-clean-k14034"]
    e2_finish_screen(other, line=dict(k=14034, variant="clean", accepted=True, task_sha256="f" * 64))  # another pickle
    ctx, b = build(cfg)
    assert item_of(b, "S1.3", k=14026)["state"] == "waiting for its screen"
    assert item_of(b, "S1.3", k=14034)["state"] == "waiting for its screen"
    assert len([w for w in ctx.warnings if "no verdict read" in w]) == 2
    # read at a time before the screens ended: no verdict either, and no warning
    ctx, b = build(cfg, at="2026-10-26T00:00:00Z")
    assert not [w for w in ctx.warnings if "no verdict read" in w]


def test_e2_a_config_verdict_and_a_jobs_own(cfg, tmp_path):
    """Config e2_screens (verdicts by hand, development) admits; a finished screen job's own line comes after it and
    wins."""
    e2_scoped_and_drawn(cfg)
    scr = tmp_path / "screens.jsonl"
    with open(scr, "w", encoding="utf-8") as fh:
        for k in (14026, 14034):
            fh.write(json.dumps(dict(k=k, variant="clean", accepted=True, task_sha256="c" * 64)) + "\n")
    cfg.cfg["e2_screens"] = str(scr)
    save(cfg)
    _, b = build(cfg)
    assert item_of(b, "S1.3", k=14026)["state"] == "admitted"
    e2_finish_screen(jobs_of(b)["e2-screen-clean-k14026"], accepted=False)
    _, b = build(cfg)
    assert item_of(b, "S1.3", k=14026)["state"] == "rejected: its screen"


def test_a_draw_record_without_a_pickle_hash_builds_nothing_on_it(cfg):
    cfg.cfg["e2_admission"] = "none"
    save(cfg)
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    j1 = jobs_of(b)
    for n in [n for n in j1 if n.startswith("e2-draw-")]:
        e2_finish_draw(j1[n], j1[n]["meta"]["k"], mut_sha=None if n == "e2-draw-m1-1hz-k14026" else "d" * 64)
    record(f"{j1['e4-draw-k14003']['meta']['job_dir']}/e4_scope.jsonl")  # a draw record with no task_sha256
    ctx, b = build(cfg)
    names = list(jobs_of(b))
    assert "e4-avmin-k14003" not in names and "e2-avmin-m1-1hz-k14026" not in names
    assert "e2-screen-m1-1hz-k14026" not in names and "e2-screen-m1-2hz-k14026" in names
    assert "e2-avmin-m1-2hz-k14026" in names and not any("None" in " ".join(j["cmd"]) for j in jobs_of(b).values())
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    # a mutated draw without its pickle is no E2 unit (the E2 analysis's rule): listed, not counted, with a warning
    assert item_of(b, "S1.3", k=14026)["doses"]["1"]["M1"] == "infeasible (recorded, not counted): no mutated pickle"
    assert not [m for m in s["doses"]["1"]["missing"] if m.startswith("k14026 M1 1 Hz")]
    assert not s["doses"]["1"]["complete"]  # the other jobs have not run
    assert len([w for w in ctx.warnings if "no pickle SHA-256" in w]) == 1  # E4's draw
    assert len([w for w in ctx.warnings if "names no mutated pickle" in w]) == 1


def test_e2_without_admission_screens(cfg):
    """e2_admission "none": every clean candidate is admitted; the screens are still measured, on the admitted draws
    only (OD19's alternative reports admission per draw)."""
    cfg.cfg["e2_admission"] = "none"
    save(cfg)
    e2_scoped_and_drawn(cfg)
    _, b = build(cfg)
    j1 = jobs_of(b)
    assert len([n for n in j1 if n.startswith("e2-avmin")]) == 10
    assert len([n for n in j1 if n.startswith("e2-screen-")]) == 2 + 2 * 2 * 2  # clean twins; 2 ops at 2 doses
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert "k14026 clean twin screen" in s["doses"]["2"]["missing"]
    assert not [w for w in s["waiting"] if "screens of clean twins" in w]


def test_e2_screen_ops_can_skip_m1(cfg, monkeypatch):
    monkeypatch.setattr(H, "E2_SCREEN_OPS", ("M1b",))  # E2d's skip
    cfg.cfg["e2_admission"] = "none"
    save(cfg)
    e2_scoped_and_drawn(cfg)
    _, b = build(cfg)
    assert not [n for n in jobs_of(b) if n.startswith("e2-screen-m1-")]
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert not [m for m in s["doses"]["2"]["missing"] if " M1 2 Hz screen" in m]


def e2_finish_all(b, decision="ACCEPT"):
    """Every unfinished E2 screen, AV-min, labeller and diff-baseline job of stage 1 finishes."""
    done = []
    for j in jobs_of(b).values():
        m = j["meta"]
        if m["block"] != "E2-M1" or m["state"] == "done" or m["kind"] in ("scope", "e2draw"):
            continue
        if m["kind"] == "screen":
            e2_finish_screen(j)
        elif m["kind"] == "avmin":
            avmin_finish(j, decision)
        else:
            record(f"{m['job_dir']}/{H.WRAPPERS[m['kind']][2]}")
        done.append(j)
    return done


def test_e2_infeasible_units_get_no_downstream_jobs(cfg):
    """A unit is an E2 unit only if its draw record applied the operator, names the mutated pickle and lists nothing
    infeasible or not applicable (the E2 analysis's collect rule): any other gets no screen, AV-min, labeller or diff
    baseline, is listed in its item, and its dose is complete without it."""
    cfg.cfg["e2_admission"] = "none"
    save(cfg)

    def finish(job, k):
        n = job["name"]
        if n == "e2-draw-m1-2hz-k14034":  # mutation_draw files a saturated valve under "infeasible"; the pickle exists
            e2_finish_draw(job, k, applied=("M1",), infeasible=("feasibility",))
        elif n == "e2-draw-m1b-1hz-k14026":  # not applicable on this draw: nothing applied, no mutated pickle
            e2_finish_draw(job, k, applied=(), not_applicable=("M1b",), mut_sha=None)
        else:
            e2_finish_draw(job, k, applied=("M1",) if "-m1-" in n else ("M1b",))

    e2_scoped_and_drawn(cfg, finish)
    ctx, b = build(cfg)
    names = list(jobs_of(b))
    for unit in ("m1-2hz-k14034", "m1b-1hz-k14026"):
        assert not [n for n in names if n.endswith(unit) and not n.startswith("e2-draw-")], unit
    assert "e2-avmin-clean-k14034" in names and "e2-screen-m1-1hz-k14034" in names  # the rest of the draw stands
    assert "e2-avmin-m1-2hz-k14026" in names and "e2-diff-m1b-2hz-k14026" in names
    assert item_of(b, "S1.3", k=14034)["infeasible"] == [dict(op="M1", dose=2.0, why="infeasible (feasibility)")]
    assert item_of(b, "S1.3", k=14026)["infeasible"] == [
        dict(op="M1b", dose=1.0, why="not applicable (M1b); M1b not applied; no mutated pickle")]
    assert item_of(b, "S1.3", k=14034)["doses"]["2"]["M1"].startswith("infeasible (recorded, not counted)")
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert s["walk"]["infeasible"] == 2 and not ctx.warnings
    assert not [m for d in ("1", "2") for m in s["doses"][d]["missing"]
                if m.startswith(("k14034 M1 2 Hz", "k14026 M1b 1 Hz"))]
    # every other job finishes and AV-min's decisions are regraded: both doses are complete without the two units
    av = [j for j in e2_finish_all(b) if j["meta"]["kind"] == "avmin"]
    assert len(av) == 2 * 5 - 2
    rg = f"{cfg.base}/e2-regrade.jsonl"
    write_regrade(rg, av)
    cfg.cfg["regrade"] = dict(cfg.cfg["regrade"], E2=[rg])
    save(cfg)
    ctx, b = build(cfg)
    c = H.count(ctx, [])
    assert c["slip"]["e2_doses_complete"] == 2, c["slip"]["doses"]


def test_e2_a_regrade_line_that_is_held_holds_the_dose(cfg):
    """E2's AV-min decisions with E4's holds: a line at another T_fit, or one that does not reproduce its record, holds
    the job (its dose is not complete); an OUT_OF_SCOPE results row stands without a line."""
    cfg.cfg["e2_admission"] = "none"
    save(cfg)
    e2_scoped_and_drawn(cfg, lambda job, k: e2_finish_draw(job, k, applied=("M1",) if "-m1-" in job["name"]
                                                             else ("M1b",)))
    _, b = build(cfg)
    av = {j["name"]: j for j in e2_finish_all(b) if j["meta"]["kind"] == "avmin"}
    avmin_finish(av.pop("e2-avmin-m1-1hz-k14034"), "OUT_OF_SCOPE")
    rg = f"{cfg.base}/e2-regrade.jsonl"
    cfg.cfg["regrade"] = dict(cfg.cfg["regrade"], E2=[rg])
    save(cfg)
    write_regrade(rg, [j for n, j in av.items() if n not in ("e2-avmin-m1-2hz-k14026", "e2-avmin-m1b-1hz-k14034")])
    write_regrade(rg, [av["e2-avmin-m1-2hz-k14026"]], applied=1.5, mode="a")
    write_regrade(rg, [av["e2-avmin-m1b-1hz-k14034"]], reproduces=False, mode="a")
    ctx, b = build(cfg)
    s = next(s for s in b["stage1"] if s["step"] == "S1.3")
    assert s["doses"]["2"]["missing"] == ["k14026 M1 2 Hz avmin (the regrade line is at T_fit 1.5, not 1.25)"]
    assert s["doses"]["1"]["missing"] == ["k14034 M1b 1 Hz avmin (the regrade does not reproduce the record (held))"]
    assert s["awaiting_regrade"] == [] and s["regrade_cmd"] is None  # held, not awaiting: no regrade to run
    assert "E2 AV-min jobs: 1 the regrade does not reproduce the record (held)" in s["waiting"]
    assert H.count(ctx, [])["slip"]["e2_doses_complete"] == 0
    write_regrade(rg, av.values())
    ctx, b = build(cfg)
    assert H.count(ctx, [])["slip"]["e2_doses_complete"] == 2


# ---------------------------------------------------------------------------------------- E3


def manifest(e, entries):
    p = os.path.join(os.path.dirname(e.cfg_path), "e3-draws.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(dict(schema=H.MANIFEST_SCHEMA, draws=entries), fh)
    e.cfg["e3_draws"] = p
    save(e)
    return p


def entry(e, k, version="head", lst="sub", role="sub", plant=("station", None, [True]), draw=None):
    return dict(k=k, version=version, list=lst, role=role, draw=draw or f"{e.base}/e3/{version}/k{k:05d}",
                task_sha256="a" * 64, archetype=plant[0], control=plant[1], drive=plant[2])


def test_e3_jobs(cfg):
    ents = [entry(cfg, 14040), entry(cfg, 14040, "0bc65c2"),
            entry(cfg, 14041, plant=("train", "fixed", [False])), entry(cfg, 14041, "0bc65c2",
                                                                         plant=("train", "fixed", [False])),
            entry(cfg, 14043, plant=("train", "vfd_flow", [True])), entry(cfg, 14043, "0bc65c2",
                                                                         plant=("train", "vfd_flow", [True])),
            entry(cfg, 14048, lst="ext", role="replacement", plant=("train", "valve_flow", [False])),
            entry(cfg, 14048, "0bc65c2", lst="ext", role="replacement", plant=("train", "valve_flow", [False]))]
    manifest(cfg, ents)
    _, b = build(cfg)
    j1 = jobs_of(b)
    y = sorted(n for n in j1 if n.startswith("e3y-"))
    assert y == ["e3y-0bc65c2-k14040", "e3y-0bc65c2-k14041", "e3y-0bc65c2-k14043", "e3y-head-k14040",
                 "e3y-head-k14041", "e3y-head-k14043", "e3y-head-k14048"]  # the replacement: Y at HEAD only
    assert j1["e3y-head-k14048"]["meta"]["step"] == "S1.2" and j1["e3y-head-k14040"]["meta"]["step"] == "S1.1"
    own, labt = LR.split_argv(j1["e3y-0bc65c2-k14041"]["cmd"][4:])
    a = LR.parse(own)
    assert a.block == "E3-sub" and a.version_src == "OLD-SRC" and a.run == "e3y-0bc65c2-t1"
    assert LR.labeller_options(labt)[-1] == "15" and a.task_sha256 == "a" * 64
    w = sorted(n for n in j1 if n.startswith("e3w-"))
    assert w == ["e3w-head-k14040", "e3w-head-k14048"]  # kept types at HEAD only: an all-drive station, valve_flow
    a = AR.parse(j1["e3w-head-k14048"]["cmd"][4:])
    assert a.block == "E3-sub" and a.klists_sha256 == cfg.cfg["subsample_ext"]["sha256"]  # the extension's list
    # the order of the runner's list: the cheap kinds first, then the steps in order
    lst = H.runner_list(b["stage1"])
    kinds = [jobs_of(b)[x["name"]]["meta"]["kind"] for x in lst]
    steps = [jobs_of(b)[x["name"]]["meta"]["step"] for x in lst if jobs_of(b)[x["name"]]["meta"]["kind"] not in H.PREP]
    assert kinds.index("labeller") > max(i for i, x in enumerate(kinds) if x in H.PREP)
    assert steps == sorted(steps)


def test_e3_w_items_read_their_regrade(cfg):
    """S1.5's items: an AV-min job counts once its decision at T_fit 1.25 is known, from E3 W's regrade (the run
    e3w-head), with E4's holds; a type not kept runs no AV-min."""
    manifest(cfg, [entry(cfg, 14040), entry(cfg, 14040, "0bc65c2"),
                   entry(cfg, 14041, plant=("train", "fixed", [False])),
                   entry(cfg, 14048, lst="ext", role="replacement", plant=("train", "valve_flow", [False]))])

    def s15(b):
        return next(s for s in b["stage1"] if s["step"] == "S1.5")

    _, b = build(cfg)
    assert [(i["k"], i["state"]) for i in s15(b)["items"]] == [
        (14040, "AV-min not finished"), (14041, "not a kept type (OD29): no AV-min"), (14048, "AV-min not finished")]
    assert s15(b)["regrade_cmd"] is None and "E3 W at HEAD: 2 AV-min not finished" in s15(b)["waiting"]
    j1 = jobs_of(b)
    assert j1["e3w-head-k14040"]["meta"]["decision_json"] == \
        f"{cfg.fdata}/avmin/reported/e3w-head-t1/k14040/E3-sub__k14040/decision.json"
    avmin_finish(j1["e3w-head-k14040"])
    avmin_finish(j1["e3w-head-k14048"], "OUT_OF_SCOPE")  # stands as written
    _, b = build(cfg)
    s = s15(b)
    assert item_of(b, "S1.5", k=14040)["state"] == H.AWAITING and item_of(b, "S1.5", k=14048)["finished"]
    assert s["awaiting_regrade"] == ["E3 W head k14040"]
    rc = s["regrade_cmd"]
    assert rc["block"] == "E3W" and rc["argv"] == [
        "PY", "-B", "-P", f"{ROOT}/research/avmin_regrade.py", "--name", "e3w-head-t1-tfit", "--runs",
        f"{cfg.fdata}/avmin/reported/e3w-head-t1/k*", "--t-fit", "1.25", "--no-gate-lookup"]
    assert rc["out"] == f"{cfg.fdata}/avmin/regrade/e3w-head-t1-tfit/regrade.jsonl" and not rc["configured"]
    cfg.cfg["regrade"] = dict(cfg.cfg["regrade"], E3W=[rc["out"]])
    save(cfg)
    write_regrade(rc["out"], [j1["e3w-head-k14040"]], reproduces=False)
    _, b = build(cfg)
    it = item_of(b, "S1.5", k=14040)
    assert it["state"] == "the regrade does not reproduce the record (held)" and not it["finished"]
    assert s15(b)["regrade_cmd"] is None and "decision" not in json.dumps(s15(b)["items"])
    write_regrade(rc["out"], [j1["e3w-head-k14040"]], applied=1.5)
    _, b = build(cfg)
    assert item_of(b, "S1.5", k=14040)["state"] == "the regrade line is at T_fit 1.5, not 1.25"
    write_regrade(rc["out"], [j1["e3w-head-k14040"]], decision="REJECT")
    _, b = build(cfg)
    assert item_of(b, "S1.5", k=14040)["state"] == "finished" and not s15(b)["waiting"]


def test_avmin_regrade_finds_the_e2_and_e3w_jobs(cfg):
    """The regrade commands' ``--runs`` take E2's and E3 W's AV-min runs as avmin_reported.py names and writes them:
    avmin_regrade.py's own find_items reaches each job's decision.json at the path the builder looks the line up by."""
    manifest(cfg, [entry(cfg, 14040), entry(cfg, 14048, lst="ext", role="replacement",
                                            plant=("train", "valve_flow", [False]))])
    cfg.cfg["e2_admission"] = "none"
    save(cfg)
    e2_scoped_and_drawn(cfg, lambda job, k: e2_finish_draw(job, k, applied=("M1",) if "-m1-" in job["name"]
                                                             else ("M1b",)))
    ctx, b = build(cfg)
    av = [j for j in jobs_of(b).values() if j["meta"]["kind"] == "avmin"]
    assert {j["meta"]["block"] for j in av} == {"E2-M1", "E3-sub"} and len(av) == 10 + 2
    for j in av:
        avmin_finish(j)
        os.makedirs(os.path.dirname(j["meta"]["decision_json"]))
        with open(j["meta"]["decision_json"], "w", encoding="utf-8") as fh:
            fh.write("{}")
    saved, path = sys.modules.pop("avmin_harness", None), list(sys.path)
    try:
        s = importlib.util.spec_from_file_location("avmin_regrade_find", os.path.join(ROOT, "research",
                                                                                     "avmin_regrade.py"))
        RG = importlib.util.module_from_spec(s)
        s.loader.exec_module(RG)
        found = {}
        for blk in ("E2", "E3W"):
            argv = H.regrade_cmd(ctx, blk)["argv"]
            found[blk] = RG.find_items([argv[i + 1] for i, x in enumerate(argv) if x == "--runs"])
    finally:
        sys.modules.pop("avmin_harness", None)
        sys.path[:] = path
        if saved is not None:
            sys.modules["avmin_harness"] = saved
    for blk, block in (("E2", "E2-M1"), ("E3W", "E3-sub")):
        want = {RK.norm(j["meta"]["decision_json"]) for j in av if j["meta"]["block"] == block}
        # regrade_line's decision_json is the path find_items gives, with '/' for '\\'; the builder normalises it
        assert {RK.norm(p.replace("\\", "/")) for _, _, _, p in found[blk]} == want, blk
        assert {k for _, k, _, _ in found[blk]} == {j["meta"]["k"] for j in av if j["meta"]["block"] == block}
    assert {i for i, _, _, _ in found["E2"]} >= {"E2-M1/k14026/clean", "E2-M1/k14034/mut"}


def test_manifest_refusals(cfg):
    good = [entry(cfg, 14040)]
    for bad in ([entry(cfg, 14042)],  # not in the list
                [entry(cfg, 14048)],  # an extension k under the subsample list
                [entry(cfg, 14040, draw=f"{cfg.base}/e3/head/draw")],  # the path names no k
                [entry(cfg, 14040, draw=f"{cfg.base}/e3/k14041/k14040")],  # two k
                [entry(cfg, 14040), entry(cfg, 14040)],  # twice
                [entry(cfg, 14040, version="9ee0110")], [entry(cfg, 14040, role="extra")],
                [dict(entry(cfg, 14040), drive="yes")], [{k: v for k, v in entry(cfg, 14040).items() if k != "draw"}],
                [entry(cfg, 14040, plant=("filtration", None, []))]):
        manifest(cfg, bad)
        assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == RK.EXIT_REFUSED, bad
    manifest(cfg, good)
    assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == 0


# ---------------------------------------------------------------------------------------- the two lists


def test_the_stage_two_list_and_what_cannot_be_built(cfg):
    _, b = build(cfg)
    steps = {s["step"]: s for s in b["stage2"]}
    assert [s for s in steps] == ["S2.1", "S2.2", "S2.3", "S2.4", "S2.5"]
    for st in ("S2.1", "S2.3", "S2.5"):
        assert steps[st]["jobs"] == [] and steps[st]["waiting"][0].startswith("not buildable")
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope" and j["meta"]["block"] == "E4"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    assert [n for n in jobs_of(b, "stage2") if n.startswith("e4-")] == ["e4-draw-k14018"]
    s1 = {(j["meta"]["area"], j["meta"]["run"], j["meta"]["job"]) for s in b["stage1"] for j in s["jobs"]}
    s2 = {(j["meta"]["area"], j["meta"]["run"], j["meta"]["job"]) for s in b["stage2"] for j in s["jobs"]}
    assert not s1 & s2


def test_the_jobs_command_writes_the_lists_and_their_meta(cfg, capsys):
    assert H.main(["jobs", "--config", cfg.cfg_path, "--out", cfg.out], _test=cfg.test) == 0
    for stage in ("stage1", "stage2"):
        lst = json.load(open(f"{cfg.out}/{stage}-jobs.json", encoding="utf-8"))
        meta = json.load(open(f"{cfg.out}/{stage}-jobs.meta.json", encoding="utf-8"))
        assert meta["schema"] == H.META_SCHEMA and meta["config"]["sha256"] == sha(cfg.cfg_path)
        assert meta["inputs"]["E4"] == cfg.h3b_sha and meta["inputs"]["sub"] == cfg.cfg["subsample"]["sha256"]
        built = [j["name"] for s in meta["steps"] for j in s["jobs"]]
        assert {j["name"] for j in lst} <= set(built)
        if lst:
            CR.check_jobs(lst)
        for j in lst:
            assert set(j) == {"name", "cmd", "env"} and j["env"]["PYTHONDONTWRITEBYTECODE"] == "1"
    capsys.readouterr()
    with open(f"{cfg.base}/afile", "w") as fh:
        fh.write("x")
    assert H.main(["jobs", "--config", cfg.cfg_path, "--out", f"{cfg.base}/afile"], _test=cfg.test) == \
        RK.EXIT_REFUSED


def test_the_count_command(cfg, capsys, tmp_path):
    runner = tmp_path / "runner"
    _, b = build(cfg)
    j = jobs_of(b)["e4-scope-p001-005"]
    run_scope_tool(cfg, j)
    os.makedirs(runner / j["name"])
    with open(runner / j["name"] / "DONE.json", "w", encoding="utf-8") as fh:
        json.dump(dict(ok=True, cpu_s=36.0), fh)
    out = tmp_path / "count.json"
    assert H.main(["count", "--config", cfg.cfg_path, "--runner-out", str(runner), "--json", str(out),
                   "--at", "2020-01-01T00:00:00Z"], _test=cfg.test) == 0
    text = capsys.readouterr().out
    assert "**Slip rule (OD27):** E4 items finished 0 of 3" in text and "would move to 2026-11-09T11:00:00Z" in text
    c = json.load(open(out, encoding="utf-8"))
    s13 = next(s for s in c["steps"] if s["step"] == "S1.4")
    assert s13["done"] == 0  # the scope job ended (today) after --at
    assert H.main(["count", "--config", cfg.cfg_path, "--runner-out", str(runner), "--json", str(out) + "2"],
                  _test=cfg.test) == 0
    s13 = next(s for s in json.load(open(str(out) + "2", encoding="utf-8"))["steps"] if s["step"] == "S1.4")
    assert s13["done"] == 1 and abs(s13["cpu_h"] - 0.01) < 1e-9


def test_the_builder_opens_no_draw_and_no_finding(cfg, tmp_path):
    """A build reads run records, results rows and regrade lines; never a pickle, a bundle, a decision.json or a
    labeller record (their paths only)."""
    manifest(cfg, [entry(cfg, 14040), entry(cfg, 14040, "0bc65c2")])
    _, b = build(cfg)
    for j in [j for j in jobs_of(b).values() if j["meta"]["kind"] == "scope"]:
        run_scope_tool(cfg, j)
    _, b = build(cfg)
    for n in [n for n in jobs_of(b) if n.startswith("e4-draw-")]:
        run_scope_tool(cfg, jobs_of(b)[n])
    _, b = build(cfg)
    for k in (14003, 14010, 14011):
        jd = jobs_of(b)[f"e4-avmin-k{k:05d}"]["meta"]["job_dir"]
        record(f"{jd}/avmin_reported.jsonl")
        os.makedirs(f"{jd}/E4__k{k:05d}")
        with open(f"{jd}/E4__k{k:05d}/decision.json", "w", encoding="utf-8") as fh:
            fh.write("{}")
        with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(id=f"E4/k{k:05d}", decision="REJECT")) + "\n")
        with open(tmp_path / "regrade.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(decision_json=f"{jd}/E4__k{k:05d}/decision.json", t_fit=dict(applied=1.25),
                                     reproduces=True, regraded=dict(decision="REJECT"))) + "\n")
    _OPENED.update(armed=True, paths=[])
    try:
        _, b = build(cfg)
    finally:
        _OPENED["armed"] = False
    assert [n for n in jobs_of(b) if n.startswith("e4-lab-")]
    opened = _OPENED["paths"]
    assert opened and not [p for p in opened if p.endswith(("task.pkl", "decision.json", "records.jsonl"))]
    assert not [p for p in opened if "/e3/" in p]
