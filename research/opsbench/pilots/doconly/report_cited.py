"""The cited reading's reporting script (addendum 9 item 8 of LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md, as addendum
14 reads it).

Written before any cited output existed. Its writer read the predictions file (addenda 9 to 14), the approved mapping
note (CITED-ROWS-2026-11-09.md and cited_boxes.json), the cited labeller (opsbench research/cited/labeller.py, branch
claude/cited-labeller: decide, label_dependence, CitedNarrowWorlds, write_certificates, v_full, _refit, recheck,
main_documented_tools, Space and split_speed, threshold_world and _pin, printed_references and asbuilt_box), the frozen
scorers of stages DB to DD and the frozen records. It reads only the files named on
the command line, the certificates the records and recheck lines name, and the import sources a record names. It runs
no labeller code and no simulation. REPORTING-NOTES-CITED.md says which record fields and note facts each line reads.

    python -B -P report_cited.py
        --note CITED-ROWS-2026-11-09.md --boxes cited-rows-2026-11-09/cited_boxes.json
        --cited-file <pkg>/labeller_cited.json --documented-file <pkg>/labeller_documented.json
        --families-file <pkg>/labeller_families.json --submin-file <pkg>/labeller_submin.json
        --item7 <opsbench>/tests/data/cited_item7_certs.json [--runs-root D:/worldparts-data/labeller/runs]
        --expect code=<sha256> --expect families=<sha256> --expect documented=<sha256> --expect cited=<sha256>
        --expect note=<sha256> --expect boxes=<sha256> --expect submin=<sha256> --expect item7=<sha256>
        --expect note_commit=<40 hex>
        --expect-label d1=<text> ... --expect-label <recheck folder name>=<text> ...
                                               the --label the run-setup addendum names for each run and recheck folder
                                               (a run's label keyed by its folder's name wins over its draw's: a rerun)
        --run d1=<folder> --run d3=<folder> --run d3h1=<folder> --run k10022=<folder> --run k13064=<folder>
                                               (a draw's --run given twice: both runs are reported, in that order)
        --verify d1=<file> ...                 the separate --verify stdout of each cited run's certificates
        --frozen d1=<folder> ...               the frozen run of each draw (DB, DD, DC), for its command and the lines
                                               beside
        --recheck cited_narrow=<folder> --recheck cited_wide=<folder>     (each repeatable)
        --frozen-step0 <DA step-0 folder> ...  step 0's recheck folders (both), for the frozen line beside each recheck
        [--json-out FILE] [--out FILE]

Every line is printed in a fixed order, one block per draw, with the frozen reading's line beside it. A line the records
cannot decide says so. Nothing is guessed. The text goes to stdout as UTF-8 with LF line ends, and to --out when given;
the results file quotes the --out file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True

MARGINS = ("power_0.10", "ln3", "ln10")
NI = "non_identifiable"
RESCUED = "rescued_by_leak"
RUN_OPTION = "cited_wide"
CITED_OPTIONS = ("cited_narrow", "cited_wide")
RECHECK_BANDS = ("0.5", "0.05")
AB_KEYS = ("f_q", "f_h", "s_h", "f_l", "s_l")
ROW2_KEYS = ("f_q", "f_h")
IN_SCOPE_ROWS = ("3", "4", "6", "7", "8", "10")
FROZEN_CODE_SHA256 = "e42b29f80a851692c64fd88915aa03e43ad7a3fb0e98563cd810cf9c1851cc51"  # package e42b29f80a85
TOL = 1e-12
ITEM7_SCHEMA = "cited-item7-certs/1"
EXPECT_KEYS = ("code", "families", "documented", "cited", "note", "boxes", "submin", "item7", "note_commit")
RECHECK_DEFAULT_BANDS = "0.5,0.05,0,0.2"  # labeller.py --recheck-bands default
# The parts of a frozen command that item 7 does not fix: the output folder, the label, and the import list (the
# record's import list is compared with item 7's instead). A difference in a recorded-only option is a note.
CMD_DROP = ("--out", "--label", "--import-certs")
CMD_SOFT = ("--min-ram-gb", "--stage1-also-source")
# Options whose values are paths: compared as path keys (absolute, forward slashes, lower case), as the labeller's
# _norm reads them on Windows, so a path spelled with backslashes or in another case is the same path.
CMD_PATHS = ("--draw", "--bundle", "--version-src", "--verify-root")
# The search's stop reasons (labeller Search.stopped) that end it before stage 2, the only stage that frees the slip
# leaves of drive-fed motors, and of more than one running direct-on-line motor, under IEC slip (Default 29). A lone
# running direct-on-line motor's k_s is free in stage 1 too, through its one speed parameter f_speed (labeller Space).
STOPPED_BEFORE_STAGE2 = ("budget", "interior_witness_below_strictest_margin", "witness_below_strictest_margin")
ROWS_CAP = ("the record keeps at most 40 hypothesis rows, one per hypothesis, verdict, fit kind and membership")

# The five runs of item 7, in its order. note_key names the draw in cited_boxes.json and in the item-7 list.
DRAWS = (
    dict(key="d1", name="D1", note_key="D1", draw_id="0bc65c2/dev/ops-f3-002/a000", stage="DB", dol_band=0.05,
         slip="print", role="second answers", claim_rule=True),
    dict(key="d3", name="D3", note_key="D3", draw_id="0bc65c2/dev/ops-f3-002/a003", stage="DD", dol_band=0.05,
         slip="print", role="second answers", leak_step=True),
    dict(key="d3h1", name="D3-H1", note_key="D3-H1", draw_id="0bc65c2/dev/ops-f3-002/a060-h1", stage="DD",
         dol_band=0.5, slip="iec", role="absence", leak_step=True),
    dict(key="k10022", name="k10022 clean", note_key="k10022-clean", draw_id="head/pilot/k10022/clean", stage="DC",
         dol_band=0.5, slip="iec", role="absence"),
    dict(key="k13064", name="k13064", note_key="k13064", draw_id="head/avmin-calib/k13064", stage="DC", dol_band=0.5,
         slip="iec", role="absence"),
)
DRAW_BY_KEY = {d["key"]: d for d in DRAWS}
DRAW_BY_ID = {d["draw_id"]: d for d in DRAWS}

# The frozen reading's own summary per draw, quoted from the study's results (its section 5 table, "Result" column).
FROZEN_SUMMARY_SOURCE = ("RESULTS-DOCONLY-STAGE-DD-2026-10-16.md, section 5, the table of what the documented setting "
                         "says")
FROZEN_SUMMARY = {
    "d1": "an interior second answer; the claim is met under both claim lines",
    "d3": "no second answer found, bounded by the search (a threshold tie at the 4 % trim minimum)",
    "d3h1": ("second answers before the leak step; none of those tested survives the leak step within a margin "
             "(bounded as in §3; censored where a G or T row binds)"),
    "k10022": ("no interior second answer at hi (censored by row 10 and the T rows; bounded by the search, and on "
               "k13064 by k_s = 1, since its slip never moved: Default 28, DC results §5)"),
}
FROZEN_SUMMARY["k13064"] = FROZEN_SUMMARY["k10022"]
# The same table's "Documented reading" column: the reading each frozen result was read under. k10022 clean and
# k13064 were frozen under open_rows=widest (A(c)); their cited runs use cited_wide in its place (item 7).
FROZEN_READING = {"d1": "grid-code band, slip at print", "d3": "grid-code band, slip at print",
                  "d3h1": "EN 50160 band, IEC slip", "k10022": "the widest boxes", "k13064": "the widest boxes"}
# The frozen checklist's findings on defects 1 and 2 (DC results section 4 for stage DC's draws, DD results section 4
# for stage DD's); quoted, the DD file's Markdown bold left out. Stage DB's results predate the checklist's defects.
FROZEN_DEFECTS12_DC = "RESULTS-DOCONLY-STAGE-DC-2026-10-16.md, section 4"
FROZEN_DEFECTS12_DD = ("RESULTS-DOCONLY-STAGE-DD-2026-10-16.md, section 4, DC's four defects in DD; on D3 and D3-H1 "
                       "together")
FROZEN_DEFECTS12 = {
    "k10022": (FROZEN_DEFECTS12_DC, ("Three imports never entered the rows (k10022).",)),
    "k13064": (FROZEN_DEFECTS12_DC, ("A threshold world refitted when the candidate was already in place (k13064, "
                                     "twice).",)),
    "d3": (FROZEN_DEFECTS12_DD, ("Defect 1 cannot act: no import carries a sensor fault.",
                                 "Defect 2 did not recur: no threshold candidate already sat at c⁺ or c⁻, so all three "
                                 "threshold refits were needed.")),
}
FROZEN_DEFECTS12["d3h1"] = FROZEN_DEFECTS12["d3"]
# The frozen checklist's finding on defect 5, which it settled beyond the record (its section 4).
FROZEN_DEFECT5_SOURCE = "RESULTS-DOCONLY-STAGE-DD-2026-10-16.md, section 4, defect 5"
FROZEN_DEFECT5 = {
    "d3": ("D3's record class after the leak step (rescued_by_leak at power 0.10 and ln 3, non-identifiable at ln 10) "
           "is the product of this defect."),
    "d3h1": ("In D3-H1, the step-row candidates were built on stage-0 parents, so each polish started from its own "
             "witness"),
}
# The frozen reading's class after the leak step, as reported: the record's class with the checklist's finding. The
# record alone cannot settle D3-H1 (one V_full candidate is hidden by the record's de-duplication), so the frozen line
# is this, and the script's re-reading of the frozen record is printed on its own line.
FROZEN_LEAK = {
    "d3": dict(status="defect 5", text="not computed (defect 5): the record's {cls} is the product of defect 5 (DD "
                                       "results §4)"),
    "d3h1": dict(status="stands", text="{cls} (defect 5 did not act here: DD results §4)"),
}
UNDECIDED_RULE = "predictions §2 item 5, as stages DB to DD read it"

NOT_RECHECKED_REASON = ("not rechecked: --recheck stops at its failed own verification (labeller.py L7308 in package "
                        "e42b29f80a85, as addendum 9 item 7 cites it; L7534 in the cited package 9dedfe61b2bb); it "
                        "verifies only under stage DA's package 16d354a4f326 (addendum 9 item 7)")

# The parts of a start tag (labeller Fit.start): a first part, then the steps applied in order.
BASE_RE = re.compile(r"s\d+|pilot|w_star|imp[0-9a-f]{12}|cert|trade\S*")
STEP_RE = re.compile(r"\+F\+|\+F-|-twin|\+proj|\+leaf|\+T\*?|\+buf(?:hi|lo)\*?|\+band-?\d+(?:\.\d+)?(?:e[+-]?\d+)?\*?"
                     r"|\+(?:main|unforced|classic|mag_margin|generator_policy|own_search|primary)\b")


# ======================================================================================================= helpers
class _Missing:
    def __repr__(self):
        return "missing"


MISSING = _Missing()


def get(d, path, default=MISSING):
    cur = d
    for k in path:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur


def num(v):
    """A number as the labeller's jsonable writes it ('inf' for an infinite value); None when not a number."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        v = float(v)
        return None if math.isnan(v) else v
    if v == "inf":
        return math.inf
    if v == "-inf":
        return -math.inf
    return None


def g(v):
    """A short number for the report."""
    x = num(v)
    if x is None:
        return repr(v)
    if math.isinf(x):
        return "inf"
    return f"{x:.4g}"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as fh:
        return sha256_bytes(fh.read())


def pkey(p):
    """A path as a key: absolute, forward slashes, lower case (the labeller's _norm lower-cases paths on Windows)."""
    return os.path.abspath(str(p)).replace("\\", "/").rstrip("/").lower()


def short(p):
    """A certificate as <run folder>/<file name> (its path is <runs>/<run folder>/certs/<draw>/<file name>)."""
    parts = str(p).replace("\\", "/").rstrip("/").split("/")
    if "certs" in parts[:-1]:
        i = len(parts) - 1 - parts[::-1].index("certs")
        if i >= 1:
            return f"{parts[i - 1]}/{parts[-1]}"
    return "/".join(parts[-2:])


def cname(ctx, k):
    """A written certificate's name as on disk (case kept), from its path key."""
    return short((ctx.get("cert_paths") or {}).get(k, k))


def records_path(folder):
    """A --run value's records file: the value itself when it names a .jsonl file, else <folder>/records.jsonl."""
    return folder if str(folder).lower().endswith(".jsonl") else os.path.join(folder, "records.jsonl")


def run_root(folder):
    return os.path.dirname(records_path(folder))


def folder_name(p):
    return os.path.basename(str(p).replace("\\", "/").rstrip("/"))


def read_json(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    return json.loads(raw.decode("utf-8")), sha256_bytes(raw)


def read_concat_json(path):
    """Concatenated JSON objects (a --verify stdout, a run.json). Returns (objects, unreadable tail or '')."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    dec = json.JSONDecoder()
    out, pos = [], 0
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            return out, ""
        try:
            obj, pos = dec.raw_decode(text, pos)
        except ValueError:
            return out, text[pos:pos + 80]
        out.append(obj)


def read_jsonl(path):
    """[(line number, object or None, error)] of a JSON-lines file."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, ln in enumerate(fh, 1):
            if not ln.strip():
                continue
            try:
                out.append((n, json.loads(ln), ""))
            except ValueError as e:
                out.append((n, None, f"{type(e).__name__}: {e}"))
    return out


def box_text(b):
    return "not in the note" if b is None else f"{b[0]:g} to {b[1]:g}"


def inside(v, b):
    return b[0] - TOL <= v <= b[1] + TOL


def leak_betas(theta, no_eff=None):
    """The leak exponents of a world (Delta.to_json: faults as [name, target, magnitude, beta]). With ``no_eff`` (the
    submin file's no_effect_abs), only those that W_D+ membership checks: SubRule.member_flags skips a leak whose
    magnitude is missing or at most no_effect_abs (an absent leak), and its beta with it."""
    out = []
    for f in (theta or {}).get("faults") or []:
        if isinstance(f, (list, tuple)) and len(f) >= 4 and f[0] == "leak" and num(f[3]) is not None:
            if no_eff is not None and (num(f[2]) is None or num(f[2]) <= no_eff):
                continue
            out.append(float(f[3]))
    return out


def absent_leaks(theta, no_eff):
    """The number of leaks whose magnitude is missing or at most no_effect_abs (absent; their beta is not checked)."""
    return sum(1 for f in (theta or {}).get("faults") or []
               if isinstance(f, (list, tuple)) and len(f) >= 3 and f[0] == "leak"
               and (num(f[2]) is None or num(f[2]) <= no_eff))


def fault_names(theta):
    return [f[0] for f in (theta or {}).get("faults") or [] if isinstance(f, (list, tuple)) and f]


def slip_moved(slip):
    return any(num(k) is not None and abs(num(k) - 1.0) > TOL for k in (slip or {}).values())


def parse_argv(argv):
    """A command (program first) as [(option, [values])], in order, read as argparse reads it: '--opt v1 v2' and
    '--opt=v' both. A value before any option is kept under the option None."""
    out = []
    for tok in list(argv or [])[1:]:
        t = str(tok)
        if t.startswith("--"):
            k, eq, v = t.partition("=")
            out.append((k, [v] if eq else []))
        elif out:
            out[-1][1].append(t)
        else:
            out.append((None, [t]))
    return out


def argv_last(parsed, name, default=None):
    """The values of an option given once (argparse: the last one wins); ``default`` when it is not given."""
    vals = [v for k, v in parsed if k == name]
    return vals[-1] if vals else default


def _doc_override_norm(v):
    k, _, x = str(v).partition("=")
    k, x = k.strip(), x.strip()
    if k == "dol_band" and num_text(x) is not None:
        x = repr(num_text(x))
    return f"{k}={x}"


def num_text(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def command_form(argv):
    """The parts of a run's command that item 7 fixes, as {option: [values of each use]}: every option but --out,
    --label and --import-certs; the --doc-override set sorted; --budget as a number; a path option's value as a path
    key."""
    form = {}
    for k, v in parse_argv(argv):
        if k in CMD_DROP:
            continue
        if k == "--doc-override":
            form.setdefault(k, []).extend(_doc_override_norm(x) for x in v)
        elif k == "--budget":
            form.setdefault(k, []).append([num_text(x) if num_text(x) is not None else x for x in v])
        elif k in CMD_PATHS:
            form.setdefault(k, []).append([pkey(x) for x in v])
        else:
            form.setdefault(k, []).append(list(v))
    if "--doc-override" in form:
        form["--doc-override"] = sorted(form["--doc-override"])
    return form


def expected_command_form(frozen_argv):
    """Item 7: the frozen stage's command, with --doc-override open_rows=cited_wide added, or in place of widest."""
    form = command_form(frozen_argv)
    ov = [x for x in form.get("--doc-override", []) if x != "open_rows=widest"]
    form["--doc-override"] = sorted(ov + [f"open_rows={RUN_OPTION}"])
    return form


def parse_kv(items, what, allowed=None):
    out = {}
    for it in items or ():
        if "=" not in it:
            raise SystemExit(f"{what} {it!r}: not NAME=VALUE")
        k, v = (x.strip() for x in it.split("=", 1))
        if allowed is not None and k not in allowed:
            raise SystemExit(f"{what} {it!r}: {k!r} is not one of {sorted(allowed)}")
        out.setdefault(k, []).append(v)
    return out


# =================================================================================================== the inputs
class Inputs:
    """The note, the boxes, the cited file, A(a)'s documented file, the families file, the submin file and item 7's
    list, each checked against its expected sha256, and the note's commit. ``problems`` voids every line."""

    def __init__(self, a):
        self.problems, self.facts = [], []
        self.expect = {k: v[-1] for k, v in parse_kv(a.expect, "--expect", set(EXPECT_KEYS)).items()}
        # item 7: the run-setup addendum names each run's --label; keyed by draw, by a run folder's name (it wins over
        # its draw's: a rerun), or by a recheck folder's name
        self.labels = {k: v[-1] for k, v in parse_kv(getattr(a, "expect_label", None) or [],
                                                     "--expect-label").items()}
        for k in EXPECT_KEYS:
            if k not in self.expect:
                self.problems.append(f"no expected {'commit' if k == 'note_commit' else 'sha256'} for {k} "
                                     f"(--expect {k}=...)")
        self.files = {}
        for k, p in (("note", a.note), ("boxes", a.boxes), ("cited", a.cited_file), ("documented", a.documented_file),
                     ("families", a.families_file), ("submin", a.submin_file), ("item7", a.item7)):
            if not p:
                self.problems.append(f"no {k} file given")
                continue
            try:
                self.files[k] = sha256_file(p)
            except OSError as e:
                self.problems.append(f"{k} file {p}: {type(e).__name__}")
                continue
            want = self.expect.get(k)
            if want is not None and self.files[k] != want:
                self.problems.append(f"{k} file {p}: sha256 {self.files[k][:12]}..., expected {want[:12]}...")
        self.boxes = self._load(a.boxes, "boxes")
        self.cited = self._load(a.cited_file, "cited")
        self.doc = self._load(a.documented_file, "documented")
        self.fam = self._load(a.families_file, "families")
        self.submin = self._load(a.submin_file, "submin")
        self.item7 = self._load(a.item7, "item7")
        # SubRule: a leak at or below no_effect_abs is absent (labeller.py L3313, default 1e-6)
        ne = num(self.submin.get("no_effect_abs", 1e-6)) if isinstance(self.submin, dict) else None
        self.no_eff = ne if ne is not None else 1e-6
        self.runs_root = a.runs_root or (self.item7.get("runs") if isinstance(self.item7, dict) else None)
        self._check_item7()
        self.mu = {}
        th = get(self.fam, ["margins", "thresholds"], {}) if self.fam else {}
        for m in MARGINS:
            if num(th.get(m)) is None:
                self.problems.append(f"the families file gives no threshold for {m}")
            else:
                self.mu[m] = float(th[m])
        self.vfull_cap = get(self.fam, ["search", "vfull_candidates"], None) if self.fam else None
        self.vfull_nfev = get(self.fam, ["search", "vfull_max_nfev"], None) if self.fam else None
        self._check_cited()
        self.cited_wide_equals_aa = self._wide_equals_aa()

    def _load(self, p, k):
        if not p:
            return None
        try:
            return read_json(p)[0]
        except (OSError, ValueError) as e:
            self.problems.append(f"{k} file {p}: {type(e).__name__}")
            return None

    def _check_item7(self):
        """Item 7's list (opsbench tests/data/cited_item7_certs.json): each draw's pickle hash, import list and
        recheck set, and stage DA's certificates."""
        it = self.item7
        if not isinstance(it, dict):
            return
        if it.get("schema") != ITEM7_SCHEMA:
            self.problems.append(f"item 7's list has schema {it.get('schema')!r}, not {ITEM7_SCHEMA!r}")
        for d in DRAWS:
            e = get(it, ["draws", d["note_key"]], None)
            if not isinstance(e, dict) or not isinstance(e.get("imports"), list) \
                    or not isinstance(e.get("recheck"), list) or not e.get("pickle_sha256"):
                self.problems.append(f"item 7's list gives no pickle hash, import list or recheck set for "
                                     f"{d['note_key']}")
        if not self.runs_root:
            self.problems.append("no runs root: give --runs-root, or an item 7 list that names its 'runs'")

    def item7_imports(self, nk):
        """Item 7's import list of a draw, in its order, as path keys under the runs root."""
        return [pkey(os.path.join(self.runs_root, p)) for p in get(self.item7, ["draws", nk, "imports"], []) or []]

    def item7_recheck_shas(self, nk):
        """Item 7's recheck set of a draw as {path key: sha256}."""
        return {pkey(os.path.join(self.runs_root, e["path"])): e.get("sha256")
                for e in get(self.item7, ["draws", nk, "recheck"], []) or [] if isinstance(e, dict) and e.get("path")}

    def _check_cited(self):
        c, b = self.cited, self.boxes
        if not isinstance(c, dict) or not isinstance(b, dict):
            return
        mn = c.get("mapping_note") or {}
        if self.files.get("note") and mn.get("sha256") != self.files["note"]:
            self.problems.append("the cited file names another mapping note (mapping_note.sha256 differs)")
        if self.files.get("boxes") and mn.get("boxes_sha256") != self.files["boxes"]:
            self.problems.append("the cited file names another boxes file (mapping_note.boxes_sha256 differs)")
        if "note_commit" in self.expect and mn.get("commit") != self.expect["note_commit"]:
            self.problems.append(f"the cited file names note commit {mn.get('commit')!r}, expected "
                                 f"{self.expect['note_commit']!r}")
        opts = c.get("options") or {}
        if set(opts) != set(CITED_OPTIONS) or any(set(opts[o] or {}) != {"leak_beta"} for o in opts):
            self.problems.append("the cited file holds another option or element than beta under cited_narrow and "
                                 "cited_wide (addendum 14)")
            return
        for nk, d in (b.get("draws") or {}).items():
            e = get(d, ["elements", "row8.beta"], None)
            if not isinstance(e, dict):
                continue
            for o, side in (("cited_narrow", "narrow"), ("cited_wide", "wide")):
                if [float(v) for v in opts[o]["leak_beta"]] != [float(v) for v in e.get(side) or []]:
                    self.problems.append(f"{nk}: the cited file's {o} beta {opts[o]['leak_beta']} is not the note's "
                                         f"{side} box {e.get(side)}")

    def _wide_equals_aa(self):
        """cited_wide builds A(a)'s box for every element (addendum 14): beta from the cited file, the rest from A(a)'s
        documented file. So cited_wide equals A(a) exactly when the two beta boxes are equal."""
        try:
            w = [float(v) for v in self.cited["options"]["cited_wide"]["leak_beta"]]
            a = [float(v) for v in self.doc["setting"]["leak_beta"]]
        except (TypeError, KeyError, ValueError):
            return None
        return w == a

    # --- the note's facts ----------------------------------------------------------------------------------------
    def note_draw(self, nk):
        return get(self.boxes, ["draws", nk], None) if isinstance(self.boxes, dict) else None

    def beta_box(self, nk, option):
        e = get(self.boxes, ["draws", nk, "elements", "row8.beta"], None) if self.boxes else None
        if not isinstance(e, dict) or e.get("status") != "cited":
            return None
        b = e.get("narrow" if option == "cited_narrow" else "wide")
        return (float(b[0]), float(b[1])) if isinstance(b, list) and len(b) == 2 else None

    def g_edges(self, nk):
        """Each in-scope element that keeps a G edge (item 8), from the note: rows without a source, and the G edges
        of cited boxes. None when the note does not cover the draw."""
        d = self.note_draw(nk)
        if not isinstance(d, dict):
            return None
        out = []
        keep = self.boxes.get("rows_keeping_G") or {}
        for row in IN_SCOPE_ROWS:
            if row in keep:
                out.append(f"row {row} ({keep[row]}; its G box)")
        rows_seen = set(keep)
        for el, e in sorted((d.get("elements") or {}).items()):
            row = el.split(".")[0].replace("row", "")
            rows_seen.add(row)
            if e.get("status") != "cited":
                out.append(f"{el}: {e.get('status')} (its G box)")
                continue
            w = e.get("wide") or [None, None]
            if e.get("wide_lower_edge_is_G"):
                out.append(f"row {row}'s lower edge {w[0]:g} (tied to the generator, G)")
            if e.get("wide_upper_edge_is_G"):
                out.append(f"row {row}'s upper edge {w[1]:g} (tied to the generator, G)")
        for row in IN_SCOPE_ROWS:
            if row not in rows_seen:
                out.append(f"row {row}: the note names no box for it on this draw (cannot be decided)")
        return out

    def cited_boxes_text(self, nk):
        d = self.note_draw(nk) or {}
        out = []
        for el, e in sorted((d.get("elements") or {}).items()):
            if e.get("status") == "cited":
                src = ", ".join(s.get("source", "?") for s in e.get("sources") or [])
                out.append(f"{el} cited_wide {box_text(e.get('wide'))} (cited_narrow {box_text(e.get('narrow'))}; "
                           f"sources {src})")
        return out

    def j_edges_text(self):
        """Item 8's J rows and edges. s_h's +-0.15 and row 6's 0.1 floor act only where a source opens rows 3-4 or
        reaches row 6's floor (item 3); the note says whether one did."""
        keep = (self.boxes or {}).get("rows_keeping_G") or {}
        sh = ("s_h's +-0.15 (not used: rows 3 and 4 keep their G boxes under the note)"
              if ("3" in keep and "4" in keep) else "s_h's +-0.15")
        fl = "row 6's 0.1 floor (not used: row 6 keeps its G box under the note)" if "6" in keep \
            else "row 6's 0.1 floor"
        return f"row 1's either-bar test and small-pump formula; row 2's box; {sh}; {fl}; the judgments of design §2.3"


# ========================================================================================================= a run
def load_run(spec, folder, inp, cited, verify_files=(), task_sha256=None, frozen_argv=None, frozen_rec=None):
    """One run folder (records.jsonl, run.json, certs/). ``cited``: the checks of a cited run (hashes, the cited
    overrides, the draw's pickle hash ``task_sha256``, the command against the frozen stage's ``frozen_argv``, the
    import list against item 7's, the label, and the draw's source pins and bundle against the frozen record
    ``frozen_rec``); otherwise those of the frozen run. Returns a context dict; ``hard`` lists what voids the draw's
    lines, and ``fail_kind`` says why: 'not given', 'run failed' or 'setup'."""
    ctx = dict(spec=spec, folder=folder, rec=None, S=None, hard=[], soft=[], certs={}, cert_paths={}, ver={},
               verify_junk=[], verify_absent=[], cited=cited, task_sha256=task_sha256, run_objs=[], argvs=[],
               fail_kind=None, root=None)
    if folder is None:
        ctx["hard"].append("not given")
        ctx["fail_kind"] = "not given"
        return ctx
    path = records_path(folder)
    root = os.path.dirname(path)
    ctx["root"] = root
    if not os.path.isdir(root):
        # the run-setup addendum fixes each run's folder, so a folder that does not exist is a run that never started
        # (the labeller refuses to start, for example below --min-ram-gb, before it makes its folder)
        ctx["hard"].append(f"the run folder {root} does not exist: the run did not start")
        ctx["fail_kind"] = "run failed"
        return ctx
    if not os.path.exists(path):
        # the queue makes each run's folder just before its command starts, so an empty folder is a run that did not
        # start (for example the labeller's refusal below --min-ram-gb)
        empty = not os.listdir(root)
        ctx["hard"].append("the run did not start (its folder is empty)" if empty
                           else "the run failed to finish (only records.partial.json)"
                           if os.path.exists(os.path.join(root, "records.partial.json"))
                           else "the run failed to finish (no records.jsonl)")
        ctx["fail_kind"] = "run failed"
        return ctx
    lines = read_jsonl(path)
    mine = [(n, o) for n, o, _ in lines if isinstance(o, dict) and get(o, ["draw", "id"], None) == spec["draw_id"]]
    bad = [n for n, o, _ in lines if o is None]
    if bad:
        ctx["soft"].append(f"unreadable record lines {bad}")
    if not mine:
        ctx["hard"].append(f"no record line of {spec['draw_id']} (the run failed to finish)")
        ctx["fail_kind"] = "run failed"
        return ctx
    if len(mine) > 1:
        ctx["soft"].append(f"{len(mine)} record lines of the draw; the last (line {mine[-1][0]}) is read")
    ctx["line"], rec = mine[-1]
    ctx["rec"] = rec
    S = get(rec, ["settings", "documented"], None)
    if not isinstance(S, dict):
        ctx["hard"].append("the record has no documented setting")
        ctx["fail_kind"] = "setup"
        return ctx
    ctx["S"] = S
    rj = os.path.join(root, "run.json")
    if os.path.exists(rj):
        ctx["run_objs"] = read_concat_json(rj)[0]
        ctx["argvs"] = [o["argv"] for o in ctx["run_objs"] if isinstance(o, dict) and isinstance(o.get("argv"), list)]
    # the certificates the run wrote: the folder's files (their names as on disk, case kept), then any the record lists
    # that the folder does not hold (the record's paths are lower-cased by the labeller's _norm on Windows)
    written = {}
    for dp, _dn, fns in os.walk(os.path.join(root, "certs")):
        for fn in sorted(fns):
            if fn.lower().endswith(".json"):
                written.setdefault(pkey(os.path.join(dp, fn)), os.path.join(dp, fn))
    for p in S.get("certificates") or []:
        if isinstance(p, str):
            written.setdefault(pkey(p), p)
    for k, p in sorted(written.items()):
        ctx["cert_paths"][k] = p
        try:
            ctx["certs"][k] = read_json(p)[0]
        except (OSError, ValueError) as e:
            ctx["certs"][k] = None
            ctx["soft"].append(f"certificate {short(p)} unreadable: {type(e).__name__}")
    for vf in verify_files or ():
        try:
            objs, junk = read_concat_json(vf)
        except OSError as e:
            if isinstance(e, FileNotFoundError) and not ctx["certs"]:
                ctx["verify_absent"].append(vf)  # no certificate written: the queue runs no verify, so writes no file
            else:
                ctx["verify_junk"].append(f"{vf}: {type(e).__name__}")
            continue
        if junk:
            ctx["verify_junk"].append(f"{vf}: unreadable text {junk!r}")
        for o in objs:
            if isinstance(o, dict) and isinstance(o.get("cert"), str):
                ctx["ver"].setdefault(pkey(o["cert"]), []).append(o)
    if cited:
        check_cited_run(ctx, inp, frozen_argv, frozen_rec)
        if ctx["hard"]:
            ctx["fail_kind"] = "setup"
    else:
        check_frozen_run(ctx)
    return ctx


def check_command(ctx, inp, frozen_argv):
    """Item 7: the frozen stage's command run exactly (budgets, bands and --stage1-also included), with --doc-override
    open_rows=cited_wide added or in place of widest; and the import list item 7 fixes, in its order."""
    rec, spec, hard, soft = ctx["rec"], ctx["spec"], ctx["hard"], ctx["soft"]
    if not frozen_argv:
        hard.append("the frozen stage's command is not known (give the frozen run, --frozen, with its run.json)")
    elif not ctx["argvs"]:
        hard.append("the run's run.json holds no command")
    else:
        if len(ctx["argvs"]) > 1:
            soft.append(f"run.json holds {len(ctx['argvs'])} commands (launches); each is checked")
        want = expected_command_form(frozen_argv)
        for i, argv in enumerate(ctx["argvs"], 1):
            got = command_form(argv)
            tag = f"command {i}: " if len(ctx["argvs"]) > 1 else "the command: "
            for k in sorted(set(want) | set(got), key=str):
                if want.get(k) == got.get(k):
                    continue
                txt = (f"{tag}{k} is {got.get(k, 'not given')!r}, the frozen stage's (with open_rows=cited_wide) is "
                       f"{want.get(k, 'not given')!r} (item 7)")
                (soft if k in CMD_SOFT else hard).append(txt)
            # the run-setup addendum names each command, so its --out is the folder given here
            outs = [v for k, v in parse_argv(argv) if k == "--out"]
            if not outs or [pkey(x) for x in outs[-1]] != [pkey(ctx["root"])]:
                hard.append(f"{tag}--out is {outs[-1] if outs else 'not given'!r}, not the run folder given "
                            f"({ctx['root']})")
    # item 7: the run-setup addendum names the --label; the record and every command carry it. Keyed by the run
    # folder's name first (a rerun after an ask has a folder and a label of its own), then by the draw
    fname = folder_name(ctx["root"])
    want_label = inp.labels.get(fname, inp.labels.get(spec["key"]))
    if want_label is None:
        hard.append(f"no expected label for {fname} or {spec['key']} (--expect-label <the run folder's name or "
                    f"{spec['key']}>=<the run-setup addendum's --label>)")
    else:
        if rec.get("label") != want_label:
            hard.append(f"the record's label is {rec.get('label')!r}, not the expected {want_label!r}")
        for i, argv in enumerate(ctx["argvs"], 1):
            labs = [v for k, v in parse_argv(argv) if k == "--label"]
            if not labs or labs[-1] != [want_label]:
                hard.append(f"command {i}'s --label is {labs[-1] if labs else 'not given'!r}, not the expected "
                            f"{want_label!r}")
    want_imp = inp.item7_imports(spec["note_key"])
    got_imp = get(rec, ["documented", "import_certs"], None)
    if not isinstance(got_imp, list):
        hard.append("the record names no import list (documented.import_certs)")
    else:
        got_imp = [pkey(p) for p in got_imp]
        if got_imp != want_imp:
            n = min(len(got_imp), len(want_imp))
            first = next((i for i in range(n) if got_imp[i] != want_imp[i]), n)
            hard.append(f"the import list differs from item 7's ({len(got_imp)} offered, item 7 lists "
                        f"{len(want_imp)}; the first difference at entry {first + 1}: "
                        f"{short(got_imp[first]) if first < len(got_imp) else 'none'} against "
                        f"{short(want_imp[first]) if first < len(want_imp) else 'none'})")
    ents = [e for e in get(ctx["S"], ["documented", "imports"], []) or [] if isinstance(e, dict)]
    # item 7's list gives each import's sha256 (every import is in the draw's recheck set): the file the run read must
    # be that file (the labeller's import_rows records the sha256 of each import it read)
    shas = inp.item7_recheck_shas(spec["note_key"])
    for e in ents:
        k = pkey(e["file"]) if isinstance(e.get("file"), str) else None
        if k in shas and e.get("sha256") is not None and e.get("sha256") != shas[k]:
            hard.append(f"the import {short(e['file'])} was read with sha256 {str(e.get('sha256'))[:12]}..., not "
                        f"item 7's {str(shas[k])[:12]}...")
    st = {}
    for e in ents:
        st[e.get("status")] = st.get(e.get("status"), 0) + 1
    soft.append(f"imports: {len(got_imp) if isinstance(got_imp, list) else '?'} offered; the record's import entries: "
                f"{len(ents)}" + (" (" + ", ".join(f"{v} {k}" for k, v in sorted(st.items(), key=str)) + ")"
                                  if st else ""))


def check_against_frozen(ctx, inp, frozen_rec):
    """The cited run against the frozen record of its draw: item 6 keeps the documented, families and submin files
    byte-identical to e42b29f80a85's, so the expected hashes are the frozen record's; the same draw gives the same
    source pins and bundle. The isolation allowlist is not one of item 6's files: a difference is a note."""
    rec, hard, ex = ctx["rec"], ctx["hard"], inp.expect
    if not isinstance(frozen_rec, dict):
        hard.append("the frozen record is not known (give the frozen run, --frozen)")
        return
    for name, want, frozen in (("documented", ex.get("documented"), get(frozen_rec, ["documented", "sha256"], None)),
                               ("families", ex.get("families"), get(frozen_rec, ["labeller", "families_sha256"], None)),
                               ("submin", ex.get("submin"), get(frozen_rec, ["sub_minimum", "sha256"], None))):
        if want != frozen:
            hard.append(f"item 6: the expected {name} sha256 {str(want)[:12]}... is not the frozen stage's "
                        f"{str(frozen)[:12]}... (the file must stay byte-identical)")
    for name, path in (("source_pins.digest", ["source_pins", "digest"]), ("draw.bundle_sha256", ["draw",
                                                                                                "bundle_sha256"])):
        got, frozen = get(rec, path, None), get(frozen_rec, path, None)
        if got is None or got != frozen:
            hard.append(f"{name} is not the frozen record's (" + (f"{str(got)[:40]}, frozen {str(frozen)[:40]}"
                                                                  if not isinstance(got, dict) else "files differ")
                        + ")")
    a, fa = get(rec, ["labeller", "allowlist_sha256"], None), get(frozen_rec, ["labeller", "allowlist_sha256"], None)
    if a != fa:
        ctx["soft"].append(f"labeller.allowlist_sha256 is {str(a)[:12]}..., the frozen record's {str(fa)[:12]}... "
                           "(the isolation allowlist; the audit's result is checked above)")


def check_cited_run(ctx, inp, frozen_argv=None, frozen_rec=None):
    rec, S, spec, ex, hard = ctx["rec"], ctx["S"], ctx["spec"], inp.expect, ctx["hard"]
    check_against_frozen(ctx, inp, frozen_rec)
    pairs = [("labeller.code_sha256", get(rec, ["labeller", "code_sha256"], None), ex.get("code")),
             ("labeller.families_sha256", get(rec, ["labeller", "families_sha256"], None), ex.get("families")),
             ("documented.sha256", get(rec, ["documented", "sha256"], None), ex.get("documented")),
             ("settings.documented.documented.sha256", get(S, ["documented", "sha256"], None), ex.get("documented")),
             ("documented.cited_sha256", get(rec, ["documented", "cited_sha256"], None), ex.get("cited")),
             ("settings.documented.documented.cited_sha256", get(S, ["documented", "cited_sha256"], None),
              ex.get("cited")),
             ("settings.documented.documented.cited_worlds.cited_sha256",
              get(S, ["documented", "cited_worlds", "cited_sha256"], None), ex.get("cited")),
             ("sub_minimum.sha256", get(rec, ["sub_minimum", "sha256"], None), ex.get("submin"))]
    for name, got, want in pairs:
        if got != want:
            hard.append(f"{name} is {str(got)[:12]}..., expected {str(want)[:12]}...")
    commit = get(inp.cited, ["mapping_note", "commit"], None) if inp.cited else None
    for name, got in (("documented.mapping_note_commit", get(rec, ["documented", "mapping_note_commit"], None)),
                      ("settings.documented.documented.mapping_note_commit",
                       get(S, ["documented", "mapping_note_commit"], None))):
        if got != commit:
            hard.append(f"{name} is {got!r}, not the cited file's note commit {commit!r}")
    want_ov = dict(dol_band=spec["dol_band"], slip=spec["slip"], open_rows=RUN_OPTION)
    for name, ov in (("documented.overrides", get(rec, ["documented", "overrides"], None)),
                     ("settings.documented.documented.overrides", get(S, ["documented", "overrides"], None))):
        if not isinstance(ov, dict) or set(ov) != set(want_ov) or num(ov.get("dol_band")) != want_ov["dol_band"] \
                or ov.get("slip") != want_ov["slip"] or ov.get("open_rows") != RUN_OPTION:
            hard.append(f"{name} is {ov!r}, not {want_ov!r} (the frozen stage's band and slip, open_rows=cited_wide)")
    if get(S, ["documented", "open_rows"], None) != RUN_OPTION:
        hard.append(f"settings.documented.documented.open_rows is {get(S, ['documented', 'open_rows'], None)!r}")
    cw = get(S, ["documented", "cited_worlds"], None)
    if not isinstance(cw, dict) or not isinstance(cw.get("worlds"), list):
        hard.append("the record has no documented.cited_worlds block (a cited record writes one)"
                    + (f"; the record gives the reason {S.get('reason')!r}" if S.get("reason") else ""))
    else:
        if cw.get("option") != "cited_narrow" or num(cw.get("dol_band")) != spec["dol_band"] \
                or cw.get("slip") != spec["slip"]:
            hard.append(f"cited_worlds is {cw.get('option')!r} at {cw.get('dol_band')!r} Hz, slip {cw.get('slip')!r}: "
                        "not cited_narrow at the run's band and slip reading")
        # the run's 2B bars reading: no iso_bars override (item 7), so A(a)'s documented file's (CitedNarrowWorlds)
        want_bars = get(inp.doc, ["setting", "iso_bars"], None) or "either"
        if cw.get("iso_bars") != want_bars:
            hard.append(f"cited_worlds is at the 2B bars reading {cw.get('iso_bars')!r}, not the run's {want_bars!r}")
    if get(rec, ["sub_minimum", "on"], None) is not True:
        hard.append("the sub-minimum switch is not on")
    for where, iso in (("top", get(rec, ["isolation", "ok"], None)), ("setting", get(S, ["isolation", "ok"], None))):
        if iso is False:
            hard.append(f"the isolation audit failed ({where})")
    want_sha = ctx.get("task_sha256")
    if want_sha is MISSING:
        hard.append("the draw's pickle hash is not known (give the frozen run or item 7's list)")
    elif want_sha and get(rec, ["draw", "task_sha256"], None) != want_sha:
        hard.append(f"draw.task_sha256 is {str(get(rec, ['draw', 'task_sha256'], None))[:12]}..., not the frozen "
                    f"draw's {want_sha[:12]}...")
    check_command(ctx, inp, frozen_argv)
    # the certificates it wrote carry the same hashes (write_certificates, documented_cert_fields)
    for k, c in ctx["certs"].items():
        if not isinstance(c, dict):
            continue
        hs = c.get("hashes") or {}
        diffs = [n for n, got, want in (("labeller", hs.get("labeller_sha256"), ex.get("code")),
                                        ("families", hs.get("families_sha256"), ex.get("families")),
                                        ("documented", hs.get("documented_sha256"), ex.get("documented")),
                                        ("cited", hs.get("cited_sha256"), ex.get("cited"))) if got != want]
        if c.get("w_d") != "sub_minimum" or c.get("submin_sha256") != ex.get("submin"):
            diffs.append("submin")  # a documented run needs the sub-minimum switch (labeller.py L7952-7954)
        if get(c, ["documented", "cited", "option"], None) != RUN_OPTION:
            diffs.append("documented.cited.option")
        if get(c, ["documented", "cited", "mapping_note_commit"], None) != commit:
            diffs.append("documented.cited.mapping_note_commit")
        cov = get(c, ["documented", "overrides"], None)
        if not isinstance(cov, dict) or set(cov) != set(want_ov) or num(cov.get("dol_band")) != want_ov["dol_band"] \
                or cov.get("slip") != want_ov["slip"] or cov.get("open_rows") != RUN_OPTION:
            diffs.append("documented.overrides")
        if diffs:
            ctx["soft"].append(f"certificate {cname(ctx, k)}: {', '.join(diffs)} differ from the expected")


def check_frozen_run(ctx):
    rec, S, spec = ctx["rec"], ctx["S"], ctx["spec"]
    if get(rec, ["labeller", "code_sha256"], None) != FROZEN_CODE_SHA256:
        ctx["soft"].append("the frozen record's code is not package e42b29f80a85's")
    ov = get(S, ["documented", "overrides"], {}) or {}
    if num(ov.get("dol_band")) != spec["dol_band"] or ov.get("slip") != spec["slip"]:
        ctx["soft"].append(f"the frozen record's overrides are {ov!r}")


def nc_text(ctx):
    """What a line reads when the cited run's lines cannot be computed: no run given, a run that failed to finish
    (item 7: reported as failed), or a setup check that failed."""
    k = ctx.get("fail_kind")
    if k == "not given":
        return "not computed (no cited run given)"
    if k == "run failed":
        return f"not computed ({'; '.join(ctx['hard'])}; reported as a failed run, item 7)"
    return "not computed (setup check failed)"


def verify_status(ctx, k):
    vs = ctx["ver"].get(k)
    if not vs:
        return None
    return all(v.get("ok") is True for v in vs)


def backers(ctx, label_key):
    """The certificates the run wrote whose backs_labels name the label, with their separate --verify result. A
    written certificate that cannot be read may back it: it is listed with the result 'unreadable'."""
    out = []
    for k, c in ctx["certs"].items():
        if c is None:
            out.append((k, "unreadable"))
        elif isinstance(c, dict) and label_key in (c.get("backs_labels") or []):
            out.append((k, verify_status(ctx, k)))
    return out


# =================================================================================================== the lines
def classes_line(ctx):
    """main's and primary's classes at the three margins before the leak step (readings.<r>.cls)."""
    S = ctx["S"]
    return {m: dict(main=get(S, ["readings", "main", "cls", m], MISSING),
                    primary=get(S, ["readings", "primary", "cls", m], MISSING)) for m in MARGINS}


def cls_text(v):
    if v is MISSING:
        return "not in the record"
    if v == "void":
        return "void (a certificate behind it failed its in-process verification)"
    return str(v)


# ------------------------------------------------------------------------------------- V_full and defect 5
def parse_start(start):
    """(first part, [steps]) of a start tag, or (None, why)."""
    if not isinstance(start, str) or not start:
        return None, "no start tag"
    m = BASE_RE.match(start)
    if not m:
        return None, f"start tag {start!r}: its first part is not one this script knows"
    toks, pos = [], m.end()
    while pos < len(start):
        t = STEP_RE.match(start, pos)
        if not t:
            return None, f"start tag {start!r}: the part {start[pos:]!r} is not one this script knows"
        toks.append(t.group(0))
        pos = t.end()
    return (m.group(0), toks), ""


def chain_state(base, toks, resolve_import):
    """Which world a row's parameter vector x is relative to (labeller Space, Search, _refit, refit_bounded, twins,
    _project), step by step. ref_base: x is read on the search's base world. consistent: x on that world gives the
    row's own world. faults_only: the row's world is the base world apart from its fault magnitudes. Returns (state or
    None, why, the row's stage as its start tag implies it, or None)."""
    stage = None
    if base == "s0":  # a stage-0 fit: magnitudes only, on the base world (Search._stage0)
        st, stage = dict(ref_base=True, consistent=True, faults_only=True), 0
    elif re.fullmatch(r"s\d+", base):  # a stage-1 search start, on the base world (Search, stage 1)
        st, stage = dict(ref_base=True, consistent=True, faults_only=False), 1
    elif base.startswith("imp"):
        st, why, stage = resolve_import(base[3:])
        if st is None:
            return None, why, _steps_stage(stage, toks)
    elif base == "pilot":
        return None, ("a pilot fit: it is built on the base world with the supply frequency at its nameplate value, "
                      "which the record does not compare with the base world's"), _steps_stage(0, toks)
    else:
        return None, f"a {base!r} row", None
    for t in toks:
        if t == "+proj":  # _project keeps x and moves the world, so x no longer gives the row's world
            st = dict(st, consistent=False, faults_only=False)
        elif t in ("-twin", "+F+", "+F-"):  # moved_x: x moved with the world
            continue
        elif t.endswith("*"):  # _refit from p_s(w*), the base world
            st = dict(ref_base=True, consistent=True, faults_only=False)
        elif t in ("+T", "+leaf") or t.startswith("+buf") or t.startswith("+band"):
            # _refit (and stage 2) build the space on the parent's own world
            on_base = st["ref_base"] and st["consistent"] and st["faults_only"]
            st = dict(ref_base=on_base, consistent=True, faults_only=False)
        else:  # a reading refit: refit_bounded on p_s(w*), the base world
            st = dict(ref_base=True, consistent=True, faults_only=False)
    return st, "", _steps_stage(stage, toks)


def _steps_stage(stage, toks):
    """The stage a row ends at: a refit, a twin and a reading refit are stage 1 (labeller _refit, twin, refit_bounded),
    stage 2's refinement is stage 2, and a projection or a fill twin keeps its parent's stage."""
    for t in toks:
        if t == "+leaf":
            stage = 2
        elif t not in ("+proj", "+F+", "+F-"):
            stage = 1
    return stage


def vfull_rows(ctx):
    """The rows a V_full candidate can be matched to: the record's hypotheses, the cited worlds and the run's own
    certificates."""
    S = ctx["S"]
    rows = []
    for h in S.get("hypotheses") or []:
        if isinstance(h, dict):
            rows.append(dict(H=h.get("H"), hid=h.get("hid"), stage=h.get("stage"), start=h.get("start"),
                             kind=h.get("disjoint"), member=h.get("member"), kl=h.get("kl"), theta=h.get("theta"),
                             where="hypotheses"))
    for w in get(S, ["documented", "cited_worlds", "worlds"], []) or []:
        if isinstance(w, dict):
            rows.append(dict(H=w.get("H"), hid=w.get("hid"), stage=None, start=w.get("start"), kind=None, member=None,
                             kl=w.get("kl"), theta=w.get("theta"), where="cited_worlds"))
    for k, c in ctx["certs"].items():
        if isinstance(c, dict):
            rows.append(dict(H=get(c, ["search", "hypothesis"], None), hid=get(c, ["search", "hypothesis_id"], None),
                             stage=get(c, ["search", "stage"], None), start=get(c, ["search", "start"], None),
                             kind=None, member=get(c, ["membership", "ok"], None), kl=get(c, ["metric", "kl"], None),
                             theta=c.get("world_delta"), where=f"certificate {cname(ctx, k)}"))
    return rows


def import_resolver(ctx, inp):
    """An imported row (start imp<sha12>) takes its source certificate's x, stage and world (fit_from_cert). Its x is
    read on this run's base world only if the source run had the same base world: a documented certificate of the
    same draw, at the same band, slip and iso_bars, written under cited_wide or under A(a) (equal boxes, addendum
    14). Then the source's own start tag says the rest."""
    S, rec = ctx["S"], ctx["rec"]

    def resolve(sha12):
        ents = [e for e in get(S, ["documented", "imports"], []) or []
                if isinstance(e, dict) and str(e.get("sha256", "")).startswith(sha12) and e.get("status") == "imported"]
        if len(ents) != 1:
            return None, f"import {sha12}: {len(ents)} import entries match it", None
        e = ents[0]
        try:
            cert, sha = read_json(e["file"])
        except (OSError, ValueError, KeyError) as x:
            return None, f"import {sha12}: its source certificate cannot be read ({type(x).__name__})", None
        if sha != e.get("sha256"):
            return None, f"import {sha12}: its source file has changed since the run", None
        stage = get(cert, ["search", "stage"], 1)  # fit_from_cert: the source's stage, 1 when not recorded
        stage = stage if isinstance(stage, int) and not isinstance(stage, bool) else None
        cov = get(cert, ["documented", "overrides"], {}) or {}
        rows = get(cert, ["documented", "open_rows"], None)
        ov = get(S, ["documented", "overrides"], {}) or {}
        mine = get(S, ["documented", "open_rows"], None)
        equal_boxes = rows == mine or ({rows, mine} <= {"A(a)", RUN_OPTION} and inp.cited_wide_equals_aa is True)
        same = (cert.get("setting") == "documented" and get(cert, ["w_star", "sha256"], None)
                == get(rec, ["draw", "task_sha256"], None) and num(cov.get("dol_band")) == num(ov.get("dol_band"))
                and cov.get("slip") == ov.get("slip") and cov.get("iso_bars") == ov.get("iso_bars") and equal_boxes)
        if not same:
            return None, (f"import {sha12} ({os.path.basename(e['file'])}): written under setting "
                          f"{cert.get('setting')!r}, {rows!r}, {cov!r}, so its base world may differ from this "
                          "run's"), stage
        src = get(cert, ["search", "start"], None)
        parsed, why = parse_start(src)
        if parsed is None or parsed[0].startswith("imp"):
            return None, (f"import {sha12}: its source's start tag {src!r} cannot be followed "
                          f"({why or 'an import'})"), stage
        st, why, _st = chain_state(parsed[0], parsed[1], lambda _s: (None, "a nested import", None))
        if st is None:
            return None, f"import {sha12}: {why}", stage
        return st, "", stage

    return resolve


def vfull_start(cand, rows, resolve):
    """Does V_full start a candidate from its own world (v_full: stage 2 on its own world; stage 1 with x read on the
    base world; otherwise the base world with its fault magnitudes)? Returns ('own' | 'other' | 'undecided', why)."""
    hyp, stage, kind, kl = cand.get("hyp"), cand.get("stage"), cand.get("kind"), cand.get("kl")
    name = f"{hyp} [{kind}, stage {stage}, KL {g(kl)}]"
    if stage == 2:
        return "own", f"{name}: a stage-2 candidate, whose space V_full builds on its own world"
    if stage not in (0, 1):
        return "undecided", f"{name}: stage {stage!r} is not one this check knows"
    hits = [r for r in rows if r["H"] == hyp and r["kl"] == kl and r["stage"] in (stage, None)
            and r["kind"] in (kind, None) and r["member"] in (True, None)]
    seen, res = set(), []
    for r in hits:
        if (r["hid"], r["start"]) in seen:
            continue
        seen.add((r["hid"], r["start"]))
        parsed, why = parse_start(r["start"])
        if parsed is None:
            res.append(("undecided", f"{r['hid']} {why}", r))
            continue
        st, why, implied = chain_state(parsed[0], parsed[1], resolve)
        if implied is not None and implied != stage:
            continue  # a row of another stage with the same label and KL (a cited world carries no stage)
        if st is None:
            res.append(("undecided", f"{r['hid']} ({r['start']}): {why}", r))
            continue
        if stage == 1:
            ok = st["ref_base"] and st["consistent"]
        else:
            if "leak" in fault_names(r["theta"]):
                res.append(("undecided", f"{r['hid']} ({r['start']}): a stage-0 leak world, which V_full rebuilds "
                                         "with the leak exponent at its start value", r))
                continue
            ok = st["ref_base"] and st["consistent"] and st["faults_only"]
        res.append(("own" if ok else "other", f"{r['hid']} ({r['start']}, {r['where']})", r))
    if stage == 0:
        # V_full builds a stage-0 candidate on the base world with its magnitudes (its x, which a stage-0 fit and an
        # imported stage-0 certificate hold as the magnitudes). So an imported row whose world equals that of a row
        # decided 'own' (base world plus those magnitudes) starts from its own world too.
        own_thetas = [r["theta"] for s, _, r in res if s == "own" and isinstance(r["theta"], dict)]
        res = [("own", w + " (an import whose world equals that of a row decided own)", r)
               if s == "undecided" and str(r["start"] or "").startswith("imp") and r["theta"] in own_thetas
               else (s, w, r) for s, w, r in res]
    res = [(s, w) for s, w, _r in res]
    if not res:
        return "undecided", (f"{name}: no row of the record matches it (label, stage, kind and KL; the record keeps at "
                             "most 40 hypothesis rows, one per hypothesis, verdict, fit kind and membership)")
    kinds = {s for s, _ in res}
    if len(kinds) == 1:
        s = kinds.pop()
        return s, f"{name}: " + "; ".join(w for _, w in res)
    return "undecided", f"{name}: the rows that match it differ: " + "; ".join(f"{w} -> {s}" for s, w in res)


START_WORDS = dict(own="its own world", other="another world (defect 5)",
                   undecided="a world the record cannot name")


def leak_step(ctx, inp):
    """The record's final class where the leak step runs, margin by margin, with defect 5 marked where it acts (item 6:
    a class after the leak step that rests on a V_full candidate built on another world is 'not computed (defect
    5)'). Returns dict(ran, note, margins={m: {...}}, candidates, flags)."""
    S = ctx["S"]
    vint = S.get("class_V_int") if isinstance(S.get("class_V_int"), dict) else get(S, ["readings", "main", "cls"], {})
    final = S.get("class") if isinstance(S.get("class"), dict) else {}
    leak = S.get("leak")
    out = dict(ran=False, note="", margins={}, candidates=[], flags=[], unfinished=[])
    if not isinstance(leak, dict):
        out["note"] = "the record has no leak block"
        for m in MARGINS:
            out["margins"][m] = dict(before=vint.get(m, MISSING), recorded=final.get(m, MISSING),
                                     status="not computed", text="not computed (the record has no leak block)")
        return out
    any_ni = any(str(v).startswith(NI) for v in vint.values())
    vf = leak.get("V_full")
    no_vfull = False
    if leak.get("error"):
        out["note"] = f"the leak probe failed ({leak['error']})"
    elif not leak.get("leak_present"):
        out["note"] = "no leak step: leak_present is false" + (f" ({leak['note']})" if leak.get("note") else "")
    elif not any_ni:
        out["note"] = "no leak step: no margin's class before it is non-identifiable"
    elif not isinstance(vf, dict):
        no_vfull = True
        out["note"] = "the leak is present and a class before it is non-identifiable, but no V_full block is recorded"
    else:
        out["ran"] = True
    rows = vfull_rows(ctx)
    resolve = import_resolver(ctx, inp)
    cands = []
    if isinstance(vf, dict):
        for c in vf.get("candidates") or []:
            if isinstance(c, dict):
                s, why = vfull_start(c, rows, resolve)
                cands.append(dict(hyp=c.get("hyp"), kind=c.get("kind"), stage=c.get("stage"), kl=c.get("kl"),
                                  start=s, why=why))
        for c in vf.get("checks") or []:
            if isinstance(c, dict) and "error" in c:
                # v_full tests the polished witness first; an error comes from the constrained search after it
                out["unfinished"].append(str(c.get("hyp")))
                out["flags"].append(f"V_full's constrained search for {c.get('hyp')} failed ({c.get('error')}); only "
                                    "its polished witness was tested")
    out["candidates"] = cands
    surv = [s for s in (vf or {}).get("survivors") or [] if isinstance(s, dict)] if isinstance(vf, dict) else []

    def surv_start(s):
        if s.get("source") == "as found":
            return "own"
        hit = [c for c in cands if c["hyp"] == s.get("hyp") and c["kind"] == s.get("wanted_kind")]
        return hit[0]["start"] if len(hit) == 1 else "undecided"

    for m in MARGINS:
        before, rec_c = vint.get(m, MISSING), final.get(m, MISSING)
        e = dict(before=before, recorded=rec_c)
        mu = inp.mu.get(m)
        if not out["ran"]:
            if leak.get("error") and str(before).startswith(NI):
                e.update(status="not computed", text=f"not computed (the leak probe failed: {leak['error']})")
            elif no_vfull and str(before).startswith(NI):
                # the leak step should have run here; the record's class cannot be read without V_full's block
                e.update(status="not computed", text=f"not computed (no V_full block is recorded; the record's "
                                                     f"class is {cls_text(rec_c)})")
            else:
                e.update(status="no leak step", text=f"{cls_text(rec_c)} ({out['note']})")
            out["margins"][m] = e
            continue
        if not str(before).startswith(NI):
            e.update(status="no leak step", text=f"{cls_text(rec_c)} (no leak step at this margin: the class before "
                                                 f"it is {cls_text(before)})")
        elif rec_c is MISSING or rec_c == "void" or mu is None:
            e.update(status="not computed", text=cls_text(rec_c))
        else:
            rob = [s for s in surv if s.get("kind") == "robust" and num(s.get("kl")) is not None
                   and num(s["kl"]) <= mu]
            starts = [c["start"] for c in cands]
            if rec_c == NI:
                # an NI stands on one robust survivor within the margin that starts from its own world; it rests on
                # those survivors only
                ss = [(surv_start(s), s.get("hyp")) for s in rob]
                if any(x == "own" for x, _ in ss):
                    e.update(status="stands", text=f"{NI} (a robust survivor within the margin starts from its own "
                                                   "world)")
                elif not rob:
                    e.update(status="not decided", text=f"{NI}, but the record lists no robust V_full survivor within "
                                                        "the margin (the record does not explain its class)")
                elif any(x == "undecided" for x, _ in ss):
                    und = [h for x, h in ss if x == "undecided"]
                    e.update(status="not decided", text=f"{NI}, but whether a robust survivor within the margin "
                                                        "starts from its own world cannot be decided from the "
                                                        f"record ({', '.join(map(str, und))})")
                else:
                    bad = [h for x, h in ss if x == "other"]
                    e.update(status="defect 5", text=f"not computed (defect 5): the record's {NI} rests on V_full "
                                                     f"candidates built on another world ({', '.join(map(str, bad))})")
            else:  # a tol-dependent NI or a rescue rests on every candidate that did not survive within it
                if "other" in starts:
                    bad = [c["hyp"] for c in cands if c["start"] == "other"]
                    e.update(status="defect 5", text=f"not computed (defect 5): the record's {rec_c} rests on V_full "
                                                     f"candidates built on another world ({', '.join(map(str, bad))})")
                elif "undecided" in starts:
                    und = [c["hyp"] for c in cands if c["start"] == "undecided"]
                    e.update(status="not decided", text=f"{rec_c}, but whether it rests on a V_full candidate built "
                                                        f"on another world (defect 5) cannot be decided from the "
                                                        f"record ({', '.join(map(str, und))})")
                elif not cands:
                    e.update(status="stands", text=f"{rec_c} (V_full had no candidate to refit)")
                else:
                    e.update(status="stands", text=f"{rec_c} (every V_full candidate starts from its own world)")
        out["margins"][m] = e
    # leak_classes on the record's own class_V_int and survivors: what the record's class must be
    if out["ran"]:
        for m in MARGINS:
            v, mu = vint.get(m), inp.mu.get(m)
            if mu is None or not str(v).startswith(NI):
                continue
            rob = any(s.get("kind") == "robust" and num(s.get("kl")) is not None and num(s["kl"]) <= mu for s in surv)
            tol = any(s.get("kind") == "tol_dependent" and num(s.get("kl")) is not None and num(s["kl"]) <= mu
                      for s in surv)
            want = NI if rob else (NI + "(tol_dependent)") if tol else RESCUED
            got = final.get(m)
            if got not in (want, "void"):
                out["flags"].append(f"{m}: the record's class {got} is not what leak_classes gives from its class "
                                    f"before the leak step and its survivors ({want})")
    return out


# ---------------------------------------------------------------------------------------------- the elements
def causes(failed, theta, option, beta_box, inp, p2_by_unit, wide=None):
    """The elements behind each failed membership check, computed from the world and the note (item 8). Each cause is
    dict(element, kind, text), kind 'cited' (a cited box), 'G' (an in-scope element without a source: its G box),
    'out of scope' (row 2, the band and every other out-of-scope row) or 'undecided'. ``wide``: (the same world's
    failed checks under cited_wide at the same band, the cited_wide beta box), when known. The two options differ in
    beta alone, so a magnitude check that fails under cited_narrow only, or with beta inside the wide box, splits."""
    s = (inp.doc or {}).get("setting") or {}
    abox = {k: tuple(v) for k, v in (get(s, ["asbuilt", "box"], {}) or {}).items()}
    small = get(s, ["asbuilt", "small_pump_widen"], None)
    out = []
    for f in failed or []:
        if f in ("magnitudes_in_ticket_range", "magnitudes_in_vocabulary"):
            betas = leak_betas(theta, inp.no_eff)
            if beta_box is None:
                out.append(dict(element="row 8 beta", kind="undecided",
                                text="row 8 beta: the note gives no cited box on this draw"))
                continue
            off = [b for b in betas if not inside(b, beta_box)]
            for b in off:
                out.append(dict(element="row 8 beta", kind="cited",
                                text=f"row 8 beta = {b:g}, outside the {option} box {box_text(beta_box)} "
                                     "(a cited box)"))
            wfail, wbox = wide if wide is not None else (None, None)
            if not off:
                out.append(dict(element="row 13", kind="out of scope",
                                text="row 13: a physical fault magnitude outside the ticket's range (out of scope)"))
            elif wfail is None or wbox is None or any(not inside(b, wbox) for b in betas):
                out.append(dict(element="row 13", kind="undecided",
                                text="row 13: whether a fault magnitude also lies outside the ticket's range cannot "
                                     "be decided from the record"))
            elif f in wfail:
                out.append(dict(element="row 13", kind="out of scope",
                                text="row 13: a physical fault magnitude outside the ticket's range (out of scope; "
                                     "the check fails under cited_wide too, with beta inside its box)"))
        elif f == "f_dol_in_band":
            out.append(dict(element="row 5a", kind="out of scope",
                            text=f"row 5a: the supply frequency {g((theta or {}).get('f_dol'))} Hz outside the band "
                                 "(the band, out of scope)"))
        elif f == "slip_in_box":
            out.append(dict(element="row 5b", kind="out of scope",
                            text=f"row 5b: slip leaves {(theta or {}).get('slip')} outside k_s = 1 (out of scope)"))
        elif f == "hidden_in_box":
            hit = []
            for leaf, v in sorted(((theta or {}).get("leaves") or {}).items()):
                x = num(v)
                kind = "r" if leaf.split(".")[-1] == "r" else "u"
                b = s.get("roughness_ratio") if kind == "r" else s.get("u_minor")
                if x is None or not b or inside(x, b):
                    continue
                row = "6" if kind == "r" else "7"
                hit.append(dict(element=f"row {row} {leaf}", kind="G",
                                text=f"row {row} {leaf} = {x:.4g}, outside its G box {box_text(b)} (no source)"))
            out += hit or [dict(element="rows 6-7", kind="undecided",
                                text="hidden_in_box failed, but no leaf lies outside A(a)'s boxes as computed here")]
        elif "." in f:
            u, chk = f.split(".", 1)
            ab = get(theta or {}, ["asbuilt", u], {}) or {}
            if chk == "in_box":
                hit = []
                for k in AB_KEYS:
                    v = num(ab.get(k))
                    if v is None or k not in abox:
                        continue
                    boxes = [abox[k]]
                    if small and k in (small.get("box") or {}):
                        # the recheck line's printed_refs p2_w is the code's p2_max (labeller printed_references:
                        # P2 is not printed), the value asbuilt_box compares with p2_max_w; with no printed row for the
                        # unit, both boxes are kept
                        p2 = p2_by_unit.get(u)
                        sb = tuple(small["box"][k])
                        if p2 is None:
                            boxes = [abox[k], sb]
                        elif p2 <= float(small["p2_max_w"]):
                            boxes = [sb]
                    outs = [not inside(v, b) for b in boxes]
                    row = "2" if k in ROW2_KEYS else "3"
                    if all(outs):
                        hit.append(dict(element=f"row {row} {u}.{k}", kind="out of scope" if row == "2" else "G",
                                        text=f"row {row} {u}.{k} = {v:.4g}, outside "
                                             + (f"row 2's box {box_text(boxes[0])} (J, out of scope)" if row == "2"
                                                else f"its G box {box_text(boxes[0])} (no source)")))
                    elif any(outs):
                        hit.append(dict(element=f"row {row} {u}.{k}", kind="undecided",
                                        text=f"row {row} {u}.{k} = {v:.4g}: inside one of the two boxes the pump's "
                                             "unrecorded P2 chooses between"))
                out += hit or [dict(element=f"rows 2-3 {u}", kind="undecided",
                                    text=f"{u}.in_box failed, but no as-built value lies outside A(a)'s box as "
                                         "computed here")]
            elif chk in ("iso9906_2B", "iso9906_2B_both"):
                out.append(dict(element="row 1", kind="out of scope",
                                text=f"row 1: {u} fails ISO 9906 2B at the code's guarantee point"
                                     + (" (both bars)" if chk.endswith("both") else " (the either-bar test)")
                                     + " (out of scope)"))
            elif chk in ("monotone", "positive_head"):
                out.append(dict(element=f"row 4 {u}", kind="G",
                                text=f"row 4: {u}'s installed head curve is not strictly falling (no source, its G "
                                     "rule)"))
            else:
                out.append(dict(element=f, kind="undecided", text=f"{f}: a check this script does not map"))
        elif f == "pair_rule":
            out.append(dict(element="row 14", kind="out of scope", text="row 14: the pair rule (out of scope)"))
        elif f == "sensor_in_box":
            out.append(dict(element="row 11", kind="out of scope",
                            text="row 11: the sensor fault's magnitude box (out of scope)"))
        else:
            out.append(dict(element=f, kind="undecided", text=f"{f}: a check this script does not map"))
    return out


def causes_verdict(cs):
    """Item 8: 'resting on values outside the published range' only where every such element has a cited box."""
    if not cs:
        return "the record names no failed check"
    if all(c["kind"] == "cited" for c in cs):
        return "rests on values outside the published range: " + "; ".join(c["text"] for c in cs)
    return "; ".join(c["text"] for c in cs)


# A KL that leaves a backed margin: the elements the KL's profile is over (rows 9 and 10). Neither is cited.
KL_CAUSES = (dict(element="row 9", kind="out of scope", text="row 9's bias half-widths (out of scope)"),
             dict(element="row 10", kind="G", text="row 10's drift (no source, its G box)"))
KL_CAUSES_TEXT = ("the KL is profiled over " + " and ".join(c["text"] for c in KL_CAUSES) + "; beta enters membership "
                  "only, so no cited element moves the KL; the record does not say which element binds")


# ------------------------------------------------------------------------------------------------- the labels
def world_test(w, mu, nbox, wbox, inp):
    """Item 8's cited_narrow test of one world of the record's cited_worlds at a margin mu: a member under
    cited_narrow at the run's band and slip reading, and within the margin with its KL recomputed under cited_narrow.
    ``nbox``, ``wbox``: the note's beta boxes. Returns (True | False | None, text, flags). None: the record cannot
    decide it (a fact missing, or the record not consistent with itself or with the note)."""
    if not isinstance(w, dict):
        return None, "the world is not in cited_worlds", []
    member = w.get("member_cited_narrow")
    kl = num(w.get("kl_cited_narrow"))
    betas = leak_betas(w.get("theta"), inp.no_eff)  # the leaks membership checks (an absent leak's beta is not)
    n_abs = absent_leaks(w.get("theta"), inp.no_eff)
    failed = w.get("failed_cited_narrow")
    flags = []
    head = (f"world {w.get('id')}: {w.get('hid')} {w.get('H')} ({w.get('start')})"
            + (f", beta {', '.join(f'{b:g}' for b in betas)}" if betas else "")
            + (f", {n_abs} absent leak(s) at or below {inp.no_eff:g}, whose beta membership does not check"
               if n_abs else "")
            + (f", certificate {w['certificate']}" if w.get("certificate") else ""))
    # addendum 14: the KL is the same under both options. A difference is flagged; it changes no verdict, because
    # item 8's test reads the KL recomputed under cited_narrow.
    # An infinite KL on one side only differs too. A KL that raised an error (kl_error) was not computed, so it is
    # not compared.
    k_run = num(w.get("kl"))
    if kl is not None and k_run is not None and not w.get("kl_error") and (
            math.isinf(kl) != math.isinf(k_run)
            or (not math.isinf(kl) and abs(kl - k_run) > 1e-9 * max(abs(kl), abs(k_run), 1e-300))):
        flags.append(f"world {w.get('id')}: its KL under cited_narrow ({g(kl)}) differs from its KL in the run "
                     f"({g(k_run)}), though addendum 14 says the two options give the same KL")
    if not isinstance(member, bool):
        return None, f"{head}: its cited_narrow membership is not recorded", flags
    if not isinstance(failed, list) or member == bool(failed):
        return None, (f"{head}: recorded {'a' if member else 'not a'} cited_narrow member with the failed checks "
                      f"{failed!r} (the record is not consistent)"), flags
    off = [b for b in betas if nbox is not None and not inside(b, nbox)]
    if nbox is None and betas:
        return None, f"{head}: the note gives no cited box for beta on this draw", flags
    if member and off:
        return None, (f"{head}: recorded a cited_narrow member, yet its beta lies outside the note's box "
                      f"{box_text(nbox)} (the record and the note disagree)"), flags
    if not member and not off:
        return None, (f"{head}: recorded not a cited_narrow member (failed {failed}), yet "
                      "cited_narrow differs from the run's boxes in beta alone and its beta lies inside the note's box "
                      "(the record and the note disagree)"), flags
    if not member and set(failed) != {"magnitudes_in_ticket_range"}:
        return None, (f"{head}: recorded not a cited_narrow member, failing {failed}; but an interior world is a "
                      "member under the run's boxes, and cited_narrow differs from them in beta alone, so only "
                      "magnitudes_in_ticket_range can fail (the record is not consistent)"), flags
    if not member:
        # an interior world of the run is a member under the run's boxes (cited_wide): no check fails there
        cs = causes(failed, w.get("theta"), "cited_narrow", nbox, inp, {}, wide=([], wbox))
        return False, f"{head}: not a cited_narrow member ({causes_verdict(cs)})", flags
    if w.get("kl_error") or kl is None:
        return None, (f"{head}: a member, but its KL under cited_narrow was not computed "
                      f"({w.get('kl_error') or 'not recorded'})"), flags
    if math.isinf(kl):
        # an interior world's KL in the run is within a margin, and addendum 14 says the two options give the same KL
        return None, (f"{head}: a member, but its KL under cited_narrow is infinite, against its KL in the run "
                      f"{g(k_run)} (the record is not consistent)"), flags
    if kl <= mu:
        return True, f"{head}: a cited_narrow member, KL under cited_narrow {g(kl)} within the margin", flags
    return False, f"{head}: a cited_narrow member, but its KL under cited_narrow {g(kl)} leaves the margin", flags


def label_line(ctx, inp, m, cited=True):
    """primary's label at hi at margin m. Cited: item 8's two conditions. Frozen: the label as recorded."""
    S, nk = ctx["S"], ctx["spec"]["note_key"]
    key = f"primary/{m}:hi"
    cls = get(S, ["readings", "primary", "cls", m], MISSING)
    lab = get(S, ["labels", key], MISSING)
    reason = get(S, ["threshold", "readings", "primary", "labels", f"{m}:hi", "reason"], None)
    out = dict(key=key, primary_class=cls, label=lab, reason=reason, worlds=[], flags=[], backers=[])
    rs = f" ({reason})" if reason else ""
    if cls is MISSING:
        out.update(status="not computed", text="not computed (primary's class is not in the record)")
        return out
    if cls == "void":
        out.update(status="not computed", text="not computed (primary's class is void: a certificate behind it failed)")
        return out
    if cls != NI:
        if lab is not MISSING:
            out["flags"].append(f"a label {lab!r} is recorded although primary's class is {cls}")
        out.update(status="no label", text=f"no label (primary's class is {cls})")
        return out
    if lab is MISSING:
        out.update(status="not computed", text="not computed (no label is recorded although the class is NI)")
        return out
    if lab == "void":
        out.update(status="not computed", text="not computed (the label is void: a certificate behind it failed)")
        return out
    if lab == "undecided":
        out.update(status="undecided", text=f"undecided{rs}")
        return out
    if lab != "interior":
        out.update(status="not interior", text=f"{lab}{rs}")
        return out
    if cited:
        out["backers"] = [(cname(ctx, k), v) for k, v in backers(ctx, key)]
        for k, v in out["backers"]:
            if v == "unreadable":
                out["flags"].append(f"a written certificate, {k}, cannot be read, so whether it backs the label is "
                                    "not known")
            elif v is not True:
                out["flags"].append(f"a certificate behind the label, {k}, "
                                    + ("failed the separate --verify" if v is False else
                                       "is not in the separate --verify output"))
        if not out["backers"]:
            out["flags"].append("no certificate written by the run backs the label (as stage DB flagged it)")
    if not cited:
        out.update(status="interior", text=f"interior{rs}")
        return out
    mu = inp.mu.get(m)
    ld = get(S, ["documented", "label_dependence", key], None)
    ents = ld.get("worlds") if isinstance(ld, dict) else None
    if not isinstance(ents, list):
        out.update(status="not decided", text="interior under cited_wide; not decided: the record holds no "
                                              "cited_narrow worlds for this label")
        return out
    if not ents:
        out.update(status="not decided", text="interior under cited_wide; not decided: the record lists no interior "
                                              "world behind this interior label")
        return out
    byid = {w.get("id"): w for w in get(S, ["documented", "cited_worlds", "worlds"], []) or [] if isinstance(w, dict)}
    nbox, wbox = inp.beta_box(nk, "cited_narrow"), inp.beta_box(nk, "cited_wide")
    res = []
    for e in ents:
        w = byid.get(e.get("world")) if isinstance(e, dict) else None
        ok, text, wflags = world_test(w, mu, nbox, wbox, inp)
        out["flags"] += [x for x in wflags if x not in out["flags"]]
        if ok is not None and isinstance(e, dict) and isinstance(w, dict):
            kl = num(w.get("kl_cited_narrow"))
            within = kl is not None and kl <= mu
            if e.get("within_margin_cited_narrow") is not within or e.get("passes_cited_narrow") is not ok:
                out["flags"].append(f"world {e.get('world')}: the record's within/passes "
                                    f"({e.get('within_margin_cited_narrow')}, {e.get('passes_cited_narrow')}) differ "
                                    f"from the margin test here ({within}, {ok})")
                ok, text = None, text + " (the record's flags differ from this test)"
        res.append(ok)
        out["worlds"].append(dict(world=e.get("world") if isinstance(e, dict) else None, passes=ok, text=text,
                                  w=w))
    if any(r is True for r in res):
        first = next(x["world"] for x in out["worlds"] if x["passes"] is True)
        out.update(status="interior (cited)", text=f"interior in the cited reading (world {first} passes the "
                                                   "cited_narrow test)")
    elif any(r is None for r in res):
        out.update(status="not decided", text="interior under cited_wide; whether a world behind it passes the "
                                              "cited_narrow test cannot be decided from the record")
    else:
        out.update(status="cited_wide only", text="interior under cited_wide only")
    return out


# --------------------------------------------------------------------------------------------- the claim rule
def claim_lines(ctx, inp, cited=True):
    """D1's claim rule on two lines (item 8): in, out or unknown."""
    S, spec = ctx["S"], ctx["spec"]
    key = "primary/power_0.10:hi"
    ov = get(S, ["documented", "overrides"], {}) or {}
    if ctx["hard"] and cited:
        return dict(line1="unknown", line2="unknown", why="the run's setup check failed")
    if num(ov.get("dol_band")) != spec["dol_band"] or ov.get("slip") != spec["slip"]:
        return dict(line1="unknown", line2="unknown", why=f"the record is not at the claim's band and slip ({ov})")
    lab = label_line(ctx, inp, "power_0.10", cited=cited)
    if lab["status"] == "not computed":
        return dict(line1="unknown", line2="unknown", why=lab["text"])
    if lab["status"] in ("no label", "not interior", "undecided"):
        return dict(line1="out", line2="out", why=f"primary's label at hi, power 0.10: {lab['text']}")
    # a certificate behind the label that failed, or is not in, the separate --verify leaves the label unknown (stage
    # DB's rule): an unknown condition on every world, which a failed condition still outweighs
    backer = None if cited and any(v is not True for _, v in lab["backers"]) else True
    if not cited:
        ld = get(S, ["documented", "label_dependence", key], None)
        if not isinstance(ld, dict) or not ld.get("n_worlds"):
            return dict(line1="unknown", line2="unknown", why="no label_dependence entry or no world behind it")

        def neg(v):
            return None if not isinstance(v, bool) else (not v)

        c1 = [neg(ld.get("slip_dependent")), neg(ld.get("iso_reading_dependent"))]
        c2 = [neg(ld.get("slip_dependent")), neg(ld.get("fails_claim_2b"))]
        return dict(line1=_line(c1), line2=_line(c2), why="the frozen label_dependence flags")
    if lab["status"] == "not decided" and not lab["worlds"]:
        return dict(line1="unknown", line2="unknown", why=lab["text"])
    l1, l2 = [], []
    for x in lab["worlds"]:
        w = x["w"] if isinstance(x["w"], dict) else {}
        sa = w.get("slip_away_from_1")
        not_slip = None if not isinstance(sa, bool) else (not sa)
        bb = w.get("both_bars") if isinstance(w.get("both_bars"), bool) else None
        mc = w.get("meets_claim_2b") if isinstance(w.get("meets_claim_2b"), bool) else None
        l1.append((x["world"], [backer, x["passes"], not_slip, bb]))
        l2.append((x["world"], [backer, x["passes"], not_slip, mc]))

    def any_world(rows):
        if any(all(c is True for c in cs) for _, cs in rows):
            return "in", next(wid for wid, cs in rows if all(c is True for c in cs))
        if any(not any(c is False for c in cs) for _, cs in rows):
            return "unknown", None
        return "out", None

    r1, w1 = any_world(l1)
    r2, w2 = any_world(l2)
    why = ("per world: passes the cited_narrow test, slip not away from 1, and both bars (line 1) or the claim's 2B "
           "line (line 2)")
    if backer is None:
        why += ("; a certificate behind the label failed, or is not in, the separate --verify (or a written "
                "certificate cannot be read), so no world can make a line 'in'")
    return dict(line1=r1 + (f" (world {w1})" if w1 is not None else ""),
                line2=r2 + (f" (world {w2})" if w2 is not None else ""), why=why)


def _line(conds):
    if all(c is True for c in conds):
        return "in"
    if any(c is False for c in conds):
        return "out"
    return "unknown"


# -------------------------------------------------------------------------------------------- absence claims
def worlds_slip_fact(ctx):
    S = ctx["S"]
    slips = [get(h, ["theta", "slip"], {}) for h in S.get("hypotheses") or [] if isinstance(h, dict)]
    slips += [w.get("slip") for w in get(S, ["documented", "cited_worlds", "worlds"], []) or [] if isinstance(w, dict)]
    vf = get(S, ["leak", "V_full"], None)
    if isinstance(vf, dict):
        slips += [get(c, ["delta", "slip"], {}) for c in vf.get("checks") or [] if isinstance(c, dict)]
    slips += [c.get("slip_leaves") for c in ctx["certs"].values() if isinstance(c, dict)]
    moved = sum(1 for s in slips if slip_moved(s))
    stage2 = stage2_fact(ctx)
    if moved:
        return False, (f"the slip moved from k_s = 1 in {moved} of the {len(slips)} worlds the record lists (so it was "
                       f"not held at k_s = 1 throughout); {stage2}")
    return True, f"the slip held at k_s = 1: no world the record lists moves it ({len(slips)} worlds); {stage2}"


def speed_spaces(ctx):
    """The search spaces (search.space) that the record's certificates of this draw at IEC slip hold: the run's own
    certificates, and the source certificates of its imports that are documented certificates of the same draw at
    IEC slip. Returns (number holding f_speed, number holding a space). A lone running direct-on-line motor's speed
    parameter f_speed is in the space of every stage-1 fit the run builds (labeller Space, Default 29), so one space
    with it proves that motor; a space without it proves nothing, since an imported row keeps its source's space."""
    S, rec = ctx["S"], ctx["rec"]
    spaces = [get(c, ["search", "space"], None) for c in ctx["certs"].values() if isinstance(c, dict)]
    for e in get(S, ["documented", "imports"], []) or []:
        if not isinstance(e, dict) or e.get("status") != "imported" or not isinstance(e.get("file"), str):
            continue
        try:
            cert, sha = read_json(e["file"])
        except (OSError, ValueError):
            continue
        if sha != e.get("sha256") or cert.get("setting") != "documented" \
                or get(cert, ["documented", "overrides", "slip"], None) != "iec" \
                or get(cert, ["w_star", "sha256"], None) != get(rec, ["draw", "task_sha256"], None):
            continue
        spaces.append(get(cert, ["search", "space"], None))
    spaces = [s for s in spaces if isinstance(s, list)]
    return sum(1 for s in spaces if "f_speed" in s), len(spaces)


def stage2_fact(ctx):
    """Where the run freed the slip under IEC slip (Default 29). A lone running direct-on-line motor's k_s is free in
    stage 1: its one speed parameter f_speed moves k_s beyond the band (labeller Space, split_speed). The slip leaves of
    drive-fed motors, and of more than one running direct-on-line motor, are freed in stage 2 only. Read from the
    certificates' search spaces, the search's stop reason and the stages of the rows and certificates."""
    S = ctx["S"]
    slip = get(S, ["documented", "overrides", "slip"], None)
    if slip != "iec":
        return f"the run reads the slip at {slip!r}, which holds k_s = 1 throughout"
    n_fs, n_sp = speed_spaces(ctx)
    if n_fs:
        lone = (f"a lone running direct-on-line motor's k_s was free in stage 1, through the motor's one speed "
                f"parameter (f_speed), which moves k_s beyond the band (Default 29; f_speed is in {n_fs} of the {n_sp} "
                "search spaces the record's certificates hold)")
    else:
        lone = ("whether a lone running direct-on-line motor's k_s was free in stage 1, through its one speed "
                f"parameter (f_speed, Default 29), cannot be told from the record: none of the {n_sp} search spaces "
                "the record's certificates hold has f_speed")
    stopped = get(S, ["budget", "stopped"], None)
    n2 = sum(1 for h in S.get("hypotheses") or [] if isinstance(h, dict) and h.get("stage") == 2)
    n2 += sum(1 for c in ctx["certs"].values() if isinstance(c, dict) and get(c, ["search", "stage"], None) == 2)
    if n2:
        s2 = f"stage 2 ran ({n2} rows or certificates at stage 2)"
    elif stopped in STOPPED_BEFORE_STAGE2:
        s2 = f"the run never freed those: the search stopped ({stopped}) before stage 2"
    else:
        s2 = (f"whether stage 2 ran cannot be told from the record (the search stopped: {stopped!r}; no row or "
              f"certificate is at stage 2, and {ROWS_CAP})")
    return (f"{lone}; the slip leaves of drive-fed motors, and of more than one running direct-on-line motor, are "
            f"freed in stage 2 only: {s2}")


def absence_lines(ctx, inp, labels, leak, cited=True):
    """Item 8's absence claims, read only from the runs at the EN 50160 band with IEC slip."""
    S, spec = ctx["S"], ctx["spec"]
    out = dict(margins={}, censoring=None, bounds=[])
    for m in MARGINS:
        lab = labels[m]
        claims = []
        if lab["status"] in ("no label", "not interior"):
            claims.append(("label", f"an absence claim: no interior primary label at hi ({lab['text']})"))
        elif lab["status"] == "undecided" and lab["reason"] == "budget":
            claims.append(("not decided", f"the label: not decided (undecided for the budget, which voids what reads "
                                          f"it: {UNDECIDED_RULE})"))
        elif lab["status"] == "undecided" and not lab["reason"]:
            claims.append(("not decided", "the label: not decided (undecided with no recorded reason, so the budget "
                                          "test cannot be made)"))
        elif lab["status"] == "undecided":
            claims.append(("label", f"an absence claim: no interior primary label at hi ({lab['text']}, which counts "
                                    f"as not interior: {UNDECIDED_RULE})"))
        elif lab["status"] == "cited_wide only":
            claims.append(("none", "the label is interior under cited_wide only (not an absence claim)"))
        elif lab["status"] in ("interior (cited)", "interior"):
            claims.append(("none", "the label is interior (not an absence claim)"))
        elif lab["status"] == "not decided" and lab.get("label") == "interior":
            # item 8: an absence claim is a label the run does not label interior under cited_wide; whether a world
            # behind it passes the cited_narrow test bears on second answers only
            claims.append(("none", "the label is interior under cited_wide (not an absence claim; whether a world "
                                   "behind it passes the cited_narrow test is not decided, and bears on second answers "
                                   "only)"))
        else:
            claims.append(("not decided", f"the label: not decided ({lab['text']})"))
        le = leak["margins"].get(m) if leak else None
        if le is not None and le.get("recorded") == RESCUED and leak.get("ran"):
            if le["status"] == "stands":
                claims.append(("rescue", "an absence claim: the record's class is rescued_by_leak (no world V_full "
                                         "tested survives the leak step within the margin)"))
            elif le["status"] == "defect 5":
                claims.append(("defect 5", "the rescue: not computed (defect 5)"))
            else:
                claims.append(("not decided", f"a rescue not decided ({le['text']})"))
        elif le is not None and str(le.get("before")).startswith(NI):
            # a class after the leak step that is not computed or not decided may hide a rescue
            if le["status"] == "defect 5":
                claims.append(("defect 5", "whether the class after the leak step is rescued_by_leak: not computed "
                                           "(defect 5)"))
            elif le["status"] in ("not decided", "not computed"):
                claims.append(("not decided", "whether the class after the leak step is rescued_by_leak: not decided "
                                              f"({le['text']})"))
        out["margins"][m] = claims
    edges = inp.g_edges(spec["note_key"]) if cited else None
    if cited:
        if edges is None:
            out["censoring"] = "not decided: the note does not cover this draw"
        elif edges:
            out["censoring"] = "still censored by the elements that keep a G edge: " + "; ".join(edges)
        else:
            out["censoring"] = "free of the in-scope G rows"
    else:
        out["censoring"] = "censored, as frozen (see the frozen summary)"
    doc = inp.doc or {}
    held = doc.get("held") or {}
    _slip_ok, slip_text = worlds_slip_fact(ctx)
    bud = S.get("budget") or {}
    out["bounds"] = [
        "the T rows, which censor every absence claim as frozen: " + "; ".join(held.get("T") or ["not in the file"]),
        "the X rows, read as exact: " + "; ".join(held.get("X") or ["not in the file"]),
        "the cited boxes themselves: " + ("; ".join(inp.cited_boxes_text(spec["note_key"])) or "none"),
        "the J rows and edges: " + inp.j_edges_text(),
        slip_text,
        f"the search (budget exhausted {bud.get('exhausted')}, stopped {bud.get('stopped')})",
    ]
    if any(k == "rescue" for cl in out["margins"].values() for k, _ in cl):
        n = len(leak.get("candidates") or [])
        out["bounds"].append(f"for a rescue, V_full's limits: the cap of {inp.vfull_cap} candidates (this run: {n}), "
                             f"one candidate per hypothesis label and kind, and {inp.vfull_nfev} function evaluations "
                             "per constrained search (families file; DD results §3)")
        if leak.get("unfinished"):
            out["bounds"].append("for a rescue, V_full's constrained search that failed, so that only the polished "
                                 "witness was tested: " + ", ".join(leak["unfinished"]))
    return out


# ------------------------------------------------------------------------------------------------ the rechecks
def load_rechecks(items, inp):
    """--recheck cited_narrow=<folder> / cited_wide=<folder>: each folder's run.json and recheck.jsonl, checked.
    Returns (index {(option, key): line}, folder facts)."""
    index, folders = {}, []
    for opt, fs in parse_kv(items, "--recheck", set(CITED_OPTIONS)).items():
        for f in fs:
            name = folder_name(f)
            fact = dict(option=opt, folder=f, problems=[], notes=[], n=0, label_key=name, run_failed=None)
            folders.append(fact)
            rj, path = os.path.join(f, "run.json"), os.path.join(f, "recheck.jsonl")
            # a recheck that did not start or did not finish is a failed run (item 7: kept and reported as failed),
            # not a setup failure: the run-setup addendum fixes each folder
            if not os.path.isdir(f):
                fact["run_failed"] = "the recheck folder does not exist: the recheck did not start"
                continue
            if not os.path.exists(rj) and not os.path.exists(path):
                fact["run_failed"] = "the recheck did not start (no run.json and no recheck.jsonl)"
                continue
            try:
                runs = [o for o in read_concat_json(rj)[0] if isinstance(o, dict)]
            except OSError:
                runs = []
            if not runs:
                fact["problems"].append("no run.json")
            # item 7: the run-setup addendum names the --label; keyed by the folder's name
            want_label = inp.labels.get(name)
            if want_label is None:
                fact["problems"].append(f"no expected label (--expect-label {name}=<the run-setup addendum's "
                                        "--label>)")
            for r in runs:
                if want_label is not None:
                    if r.get("label") != want_label:
                        fact["problems"].append(f"run.json label is {r.get('label')!r}, not the expected "
                                                f"{want_label!r}")
                    labs = argv_last(parse_argv(r.get("argv") or []), "--label")
                    if labs != [want_label]:
                        fact["problems"].append(f"the command's --label is {labs!r}, not the expected "
                                                f"{want_label!r}")
                outs = argv_last(parse_argv(r.get("argv") or []), "--out")
                if not outs or [pkey(x) for x in outs] != [pkey(f)]:
                    fact["problems"].append(f"the command's --out is {outs!r}, not the folder given ({f})")
                for field, got, want in (("code_sha256", r.get("code_sha256"), inp.expect.get("code")),
                                         ("families_sha256", r.get("families_sha256"), inp.expect.get("families")),
                                         ("documented_sha256", r.get("documented_sha256"),
                                          inp.expect.get("documented")),
                                         ("submin_sha256", r.get("submin_sha256"), inp.expect.get("submin")),
                                         ("cited_sha256", r.get("cited_sha256"), inp.expect.get("cited"))):
                    if got != want:
                        fact["problems"].append(f"run.json {field} is {str(got)[:12]}..., expected "
                                                f"{str(want)[:12]}...")
                if r.get("overrides") != {"open_rows": opt}:
                    fact["problems"].append(f"run.json overrides are {r.get('overrides')!r}, not open_rows={opt}")
                # the command as argparse reads it: '--opt v' or '--opt=v'; --recheck-bands keeps its last value
                # (default 0.5,0.05,0,0.2); --trade-to appends every value (default: band:0.05 trades)
                parsed = parse_argv(r.get("argv") or [])
                bv = argv_last(parsed, "--recheck-bands")
                bands = bv[-1] if bv else RECHECK_DEFAULT_BANDS
                try:
                    got = [f"{float(x):g}" for x in bands.split(",")]
                except ValueError:
                    got = None
                if got is None:
                    fact["problems"].append(f"--recheck-bands is {bands!r}: not a list of numbers")
                elif not set(RECHECK_BANDS) <= set(got):
                    fact["problems"].append(f"--recheck-bands is {bands!r}: it lacks one of {list(RECHECK_BANDS)} Hz")
                elif got[0] != RECHECK_BANDS[0]:
                    # recheck builds the fit, kl_documented, printed_refs and the 2B bars at the first band
                    fact["problems"].append(f"--recheck-bands is {bands!r}: the reference band is {got[0]} Hz, not "
                                            f"{RECHECK_BANDS[0]} Hz as at step 0 (the first band is the reference "
                                            "band)")
                elif set(got) != set(RECHECK_BANDS):
                    fact["notes"].append(f"--recheck-bands {bands!r}"
                                         + (" (the labeller's default)" if not bv else "")
                                         + f": only {list(RECHECK_BANDS)} Hz are reported")
                trades = [x for k, v in parsed if k == "--trade-to" for x in v]
                if trades != ["none"]:
                    fact["problems"].append(f"--trade-to is {trades!r}, not ['none']")
            if not os.path.exists(path):
                fact["run_failed"] = "the recheck did not finish (run.json, but no recheck.jsonl)"
                continue
            for n, o, err in read_jsonl(path):
                if o is None:
                    fact["notes"].append(f"line {n} unreadable ({err})")
                    continue
                if o.get("cited_sha256") != inp.expect.get("cited"):
                    fact["problems"].append(f"line {n}: cited_sha256 {str(o.get('cited_sha256'))[:12]}...")
                if want_label is not None and o.get("label") != want_label:
                    fact["problems"].append(f"line {n}: label {o.get('label')!r}, not the expected one")
                k = (opt, pkey(o.get("cert", "")))
                if k in index:
                    fact["notes"].append(f"{short(o.get('cert'))} rechecked twice under {opt}; the last line is read")
                index[k] = dict(o, _folder=f, _bad=None)
                fact["n"] += 1
            # recheck writes one line per certificate as it goes (an error included), so a folder with fewer
            # certificates lined than its last command named was cut off: a failed run (item 7), not 'setup ok'
            named = argv_last(parse_argv(runs[-1].get("argv") or []), "--recheck", []) if runs else []
            named_keys = {pkey(x) for x in named}
            lined = {kk for (oo, kk), v in index.items() if oo == opt and v["_folder"] == f}
            if named_keys and len(lined & named_keys) < len(named_keys):
                fact["run_failed"] = (f"the recheck did not finish ({len(lined & named_keys)} of {len(named_keys)} "
                                      "certificates its command names have a line)")
            if fact["problems"]:
                for v in index.values():
                    if v["_folder"] == f:
                        v["_bad"] = "; ".join(fact["problems"])
    return index, folders


def load_step0(folders, inp):
    """--frozen-step0: step 0's recheck folders (stage DA). Each must be a recheck by stage DA's package under DA's
    documented file (item 7's list names both); a folder that is not gives no line. Returns (index {cert key: line},
    folder facts)."""
    out, facts = {}, []
    da_pkg = os.path.basename(str(get(inp.item7, ["da", "package"], "") or "").replace("\\", "/").rstrip("/"))
    da_doc = get(inp.item7, ["da", "documented_sha256"], None)
    for f in folders or ():
        fact = dict(folder=f, problems=[], n=0)
        facts.append(fact)
        try:
            runs = [o for o in read_concat_json(os.path.join(f, "run.json"))[0] if isinstance(o, dict)]
        except OSError:
            runs = []
        if not runs:
            fact["problems"].append("no run.json")
        for r in runs:
            if not da_pkg or not str(r.get("code_sha256") or "").startswith(da_pkg):
                fact["problems"].append(f"run.json code_sha256 {str(r.get('code_sha256'))[:12]}... is not stage DA's "
                                        f"package {da_pkg or '(item 7 names none)'}")
            if da_doc is None or r.get("documented_sha256") != da_doc:
                fact["problems"].append(f"run.json documented_sha256 {str(r.get('documented_sha256'))[:12]}... is not "
                                        f"stage DA's {str(da_doc)[:12]}...")
            parsed = parse_argv(r.get("argv") or [])
            if not any(k == "--recheck" for k, _v in parsed):
                fact["problems"].append("run.json holds no --recheck command")
            # step 0 is A(a): no override; its reference band (the first) is 0.5 Hz, and it holds 0.05 Hz too
            if r.get("overrides") not in (None, {}):
                fact["problems"].append(f"run.json overrides are {r.get('overrides')!r}, not none (A(a))")
            bv = argv_last(parsed, "--recheck-bands")
            bands = bv[-1] if bv else RECHECK_DEFAULT_BANDS
            try:
                got = [f"{float(x):g}" for x in bands.split(",")]
            except ValueError:
                got = []
            if not got or got[0] != RECHECK_BANDS[0] or not set(RECHECK_BANDS) <= set(got):
                fact["problems"].append(f"--recheck-bands is {bands!r}: not 0.5 Hz first with 0.05 Hz")
        p = os.path.join(f, "recheck.jsonl")
        if not os.path.exists(p):
            fact["problems"].append("no recheck.jsonl")
            continue
        if fact["problems"]:
            continue
        for _n, o, _e in read_jsonl(p):
            if isinstance(o, dict) and o.get("cert"):
                out[pkey(o["cert"])] = o
                fact["n"] += 1
    return out, facts


def step0_text(rel, want_sha, step0, step0_facts, inp, setting=None):
    """The frozen line beside a rechecked certificate: step 0's A(a) recheck. Step 0 rechecked every certificate of
    the folders item 7's list names as step0_folders (stage DA); a certificate of another folder was written after
    step 0. Returns (text, flags, the step-0 line or None)."""
    flags = []
    s0 = step0.get(pkey(os.path.join(inp.runs_root, rel)))
    top = str(rel).replace("\\", "/").split("/")[0]
    in_step0 = top in (get(inp.item7, ["step0_folders"], []) or [])
    if s0 is not None:
        # the line is step 0's reading of this certificate only when it rechecked it: no error, its own verification
        # passed, and the file it read is the one item 7 lists. Otherwise no reading is printed (and None returned).
        ov = s0.get("own_verify") if isinstance(s0.get("own_verify"), dict) else {}
        if s0.get("error"):
            return f"step 0: not rechecked (its recheck failed: {s0['error']})", flags, None
        if not ov.get("ok"):
            return (f"step 0: not rechecked (its own verification failed: "
                    f"{ov.get('error') or ov.get('diffs') or 'not recorded'})"), flags, None
        if want_sha and s0.get("sha256") != want_sha:
            flags.append("its step-0 line's sha256 differs from item 7's list")
            return (f"step 0 rechecked another version of the file (sha256 {str(s0.get('sha256'))[:12]}..., item 7 "
                    f"{want_sha[:12]}...): no step-0 reading of this certificate"), flags, None
        fm = []
        for b in RECHECK_BANDS:
            mb = get(s0, ["membership", b, "member"], None)
            fm.append(f"{'a member' if mb else 'not a member'} at {b} Hz" if isinstance(mb, bool)
                      else f"membership at {b} Hz not recorded")
        kd = num(s0.get("kl_documented"))
        return (f"step 0 (A(a)): {', '.join(fm)}; " + (f"KL {g(kd)}" if kd is not None else "KL not recorded"),
                flags, s0)
    if not in_step0:
        return (f"not rechecked at step 0 (written in {top}, after step 0"
                + (f"; a certificate of {setting}" if setting else "") + ")"), flags, None
    if not step0_facts:
        return f"not given (no --frozen-step0 folder; step 0 rechecked every certificate of {top})", flags, None
    if any(f["problems"] for f in step0_facts):
        return (f"not given (a step-0 folder failed its check; step 0 rechecked every certificate of {top})", flags,
                None)
    return (f"no step-0 line in the step-0 folders given (step 0 rechecked every certificate of {top})", flags, None)


def backs_margins(cert):
    """The margins a certificate backs (recheck's backs_m): backs, the margins of backs_labels and backs_readings."""
    ms = set(cert.get("backs") or [])
    for lab in cert.get("backs_labels") or []:
        if "/" in lab:
            ms.add(lab.split("/", 1)[1].split(":")[0])
    for v in (cert.get("backs_readings") or {}).values():
        ms |= set(v or [])
    return [m for m in MARGINS if m in ms] + sorted(ms - set(MARGINS))


def recheck_entry(ck, lines, step0, inp, nk, rel=None, want_sha=None, step0_facts=()):
    """One rechecked certificate: membership under cited_narrow and cited_wide at 0.5 and 0.05 Hz, its KL under
    cited_narrow against the margins it backs, and the elements behind a failure (item 8), band by band. Each option
    with a good line is reported; an option without one is 'not computed'. ``rel`` and ``want_sha``: the certificate's
    path and sha256 in item 7's list; a line or a file with another sha256 is not the certificate item 7 lists."""
    out = dict(cert=ck, text=[], status="ok", flags=[], options={}, frozen=None)
    good, why = {}, {}
    for o in CITED_OPTIONS:
        ln = lines.get((o, ck))
        if ln is None:
            why[o] = "not computed (no recheck line)"
        elif ln.get("_bad"):
            why[o] = f"not computed (the recheck folder's setup check failed: {ln['_bad']})"
        elif ln.get("error"):
            why[o] = f"not computed (the recheck failed: {ln['error']})"
        elif not (ln.get("own_verify") or {}).get("ok"):
            ov = ln.get("own_verify") or {}
            why[o] = f"not rechecked: its own verification failed ({ov.get('error') or ov.get('diffs')})"
        elif want_sha and ln.get("sha256") != want_sha:
            why[o] = (f"not computed (the certificate rechecked is not the file item 7 lists: sha256 "
                      f"{str(ln.get('sha256'))[:12]}..., item 7 {want_sha[:12]}...)")
        else:
            good[o] = ln
    cert = sha = None
    if good:
        try:
            cert, sha = read_json(next(iter(good.values()))["cert"])
        except (OSError, ValueError) as e:
            for o in list(good):
                why[o] = f"not computed (the certificate cannot be read: {type(e).__name__})"
            good = {}
    if good and want_sha and sha != want_sha:
        for o in list(good):
            why[o] = (f"not computed (the certificate file is not the one item 7 lists: sha256 {sha[:12]}..., item 7 "
                      f"{want_sha[:12]}...)")
        good = {}
    for o in list(good):
        if good[o].get("sha256") != sha:
            why[o] = "not computed (the certificate file differs from the one rechecked)"
            del good[o]
    out["options"] = {o: ("ok" if o in good else why[o]) for o in CITED_OPTIONS}
    # the frozen line beside: step 0's A(a) recheck, printed whatever the cited side gives
    s0_text, s0_flags, s0 = step0_text(rel if rel is not None else ck, want_sha, step0, step0_facts, inp,
                                       setting=(cert or {}).get("setting"))
    out["frozen"] = s0_text
    out["flags"] += s0_flags
    if not good:
        out["status"] = "not computed"
        out["text"] = [f"{o}: {why[o]}" for o in CITED_OPTIONS]
        out["narrow_causes"] = None
        return out
    if len(good) < len(CITED_OPTIONS):
        out["status"] = "partial"
    nl, wl = good.get("cited_narrow"), good.get("cited_wide")
    theta = cert.get("world_delta") or {}
    p2 = {u: num((r or {}).get("p2_w")) for u, r in ((nl or wl).get("printed_refs") or {}).items()}
    p2 = {u: v for u, v in p2.items() if v is not None}
    backs = backs_margins(cert)
    own_ov = get(cert, ["documented", "overrides"], None)
    out["text"].append(f"a certificate of setting {cert.get('setting')}"
                       + (f" ({get(cert, ['documented', 'open_rows'], None)}, {own_ov})" if own_ov else "")
                       + f", backs {backs or 'no margin'}; it stays a certificate of the setting and reading it was "
                         "written under")
    mem, band_cs = {}, {}
    wbox = inp.beta_box(nk, "cited_wide")
    for o in CITED_OPTIONS:
        ln = good.get(o)
        if ln is None:
            out["text"].append(f"{o}: {why[o]}")
            continue
        box = inp.beta_box(nk, o)
        parts = []
        for band in RECHECK_BANDS:
            b = get(ln, ["membership", band], None)
            if not isinstance(b, dict) or not isinstance(b.get("member"), bool):
                parts.append(f"at {band} Hz not recorded")
                mem[(o, band)] = None
                if o == "cited_narrow":
                    band_cs[band] = None
                continue
            mem[(o, band)] = b
            if b["member"]:
                parts.append(f"a member at {band} Hz")
                if o == "cited_narrow":
                    band_cs[band] = []
            else:
                # row 13 shares beta's failure name: the same world's cited_wide line at this band splits them
                wide = None
                if o == "cited_narrow" and isinstance(get(wl, ["membership", band, "failed"], None), list):
                    wide = (get(wl, ["membership", band, "failed"], None), wbox)
                cs = causes(b.get("failed"), theta, o, box, inp, p2, wide=wide)
                parts.append(f"not a member at {band} Hz: " + "; ".join(c["text"] for c in cs))
                if o == "cited_narrow":
                    band_cs[band] = cs or [dict(element="membership", kind="undecided",
                                                text="not a member, but the line names no failed check")]
        out["text"].append(f"{o}: " + "; ".join(parts))
    for t in (nl or {}).get("trades") or []:
        if isinstance(t, dict) and t.get("certificate"):
            out["flags"].append(f"the cited_narrow recheck traded and wrote {short(t['certificate'])} (--trade-to "
                                "none writes none)")
    # cited_narrow's box lies inside cited_wide's, and the two differ in beta alone
    for band in RECHECK_BANDS:
        n0, w0 = (mem.get(("cited_narrow", band)) or {}).get("member"), (mem.get(("cited_wide", band)) or {}).get(
            "member")
        if n0 is True and w0 is False:
            out["flags"].append(f"a member under cited_narrow but not under cited_wide at {band} Hz, though "
                                "cited_narrow's box lies inside cited_wide's (the recheck is not consistent)")
    kn = num(nl.get("kl_documented")) if nl else None
    kw = num(wl.get("kl_documented")) if wl else None
    own = num(get(cert, ["metric", "kl"], None))
    left, kl_cs = [], []
    if nl is None:
        kl_cs = band_cs = None  # not computed: no cited_narrow line
    elif kn is None:
        out["text"].append("KL under cited_narrow: not recorded")
        if backs:
            kl_cs = None
    else:
        rels = []
        for m in backs:
            mu = inp.mu.get(m)
            if mu is None:
                continue
            ok = kn <= mu
            rels.append(f"{'within' if ok else 'leaves'} {m}")
            if not ok:
                left.append(m)
        out["text"].append(f"KL under cited_narrow {g(kn)} (its own {g(own)}): "
                           + ("; ".join(rels) if rels else "it backs no margin"))
        if left:
            kl_cs = [dict(c) for c in KL_CAUSES]
    out["left"] = left
    # no cited_narrow line: not computed (None), never an empty list of causes
    out["narrow_causes"] = None if nl is None else dict(bands=band_cs, kl=kl_cs)
    if nl is not None:
        if all(band_cs.get(b) == [] for b in RECHECK_BANDS) and kl_cs == []:
            out["text"].append("under cited_narrow: a member at both bands and "
                               + ("within every margin it backs" if backs else "it backs no margin"))
        else:
            for band in RECHECK_BANDS:
                cs = band_cs.get(band)
                if cs is None:
                    out["text"].append(f"under cited_narrow at {band} Hz: membership not recorded (not decided)")
                elif not cs:
                    out["text"].append(f"under cited_narrow at {band} Hz: a member")
                elif kl_cs == []:
                    # item 8: 'resting on values outside the published range' only where every element behind the
                    # certificate has a cited box; the KL is within every margin it backs (or it backs none), so it
                    # adds none
                    uniq = list({c["text"]: c for c in cs}.values())
                    out["text"].append(f"under cited_narrow at {band} Hz, the elements behind it: "
                                       + causes_verdict(uniq))
                else:
                    # the KL's elements (rows 9 and 10) are behind the certificate too where its KL leaves a backed
                    # margin, and neither is cited; the KL is computed once, at the reference band, so this holds at
                    # both bands. A KL that is not recorded may or may not leave one, so the verdict is not decided.
                    uniq = list({c["text"]: c for c in cs}.values())
                    if not all(c["kind"] == "cited" for c in uniq):
                        tail = ""
                    elif kl_cs:
                        tail = (f"; not resting on values outside the published range as a whole: its KL leaves "
                                f"{left} (rows 9 and 10)")
                    else:
                        tail = ("; whether it rests on values outside the published range as a whole is not decided: "
                                "its KL under cited_narrow is not recorded")
                    out["text"].append(f"under cited_narrow at {band} Hz, the elements behind it: "
                                       + "; ".join(c["text"] for c in uniq) + tail)
            if kl_cs is None:
                out["text"].append("under cited_narrow, its KL: not recorded, against the margins it backs (not "
                                   "decided)")
            elif kl_cs:
                fr = [t for t, v in (nl.get("bias_fractions") or {}).items()
                      if num((v or {}).get("total_frac")) is not None and num(v["total_frac"]) >= 1.0 - 1e-9]
                edge = f"; bias at its edge on {fr}" if fr else ""
                out["text"].append(f"under cited_narrow, its KL leaves {left}: {KL_CAUSES_TEXT}{edge}")
            elif backs:
                out["text"].append("under cited_narrow, its KL: within every margin it backs")
            else:
                out["text"].append("under cited_narrow, its KL: it backs no margin"
                                   + (" (its KL is not recorded)" if kn is None else ""))
    if kn is not None and kw is not None and kn != kw:
        out["flags"].append(f"its KL differs between cited_narrow ({g(kn)}) and cited_wide ({g(kw)}), though they "
                            "differ in beta alone")
    if s0 is not None:
        if inp.cited_wide_equals_aa:
            for b in RECHECK_BANDS:
                w0, w1 = get(s0, ["membership", b, "member"], None), (mem.get(("cited_wide", b)) or {}).get("member")
                if isinstance(w0, bool) and isinstance(w1, bool) and w0 != w1:
                    out["flags"].append(f"cited_wide gives {w1} at {b} Hz where step 0 (A(a), equal boxes) gave {w0}")
    return out


# ===================================================================================================== the report
def settle_frozen_leak(k, flk):
    """The frozen reading's class after the leak step, as reported (FROZEN_LEAK): the record's class with the frozen
    checklist's finding on defect 5. Returns a copy of ``flk`` with each margin where the step ran so settled."""
    if not flk or not flk.get("ran") or k not in FROZEN_LEAK:
        return flk
    fl = FROZEN_LEAK[k]
    out = dict(flk, margins={})
    for m, e in flk["margins"].items():
        if str(e.get("before")).startswith(NI) and e.get("recorded") not in (MISSING, "void"):
            out["margins"][m] = dict(e, status=fl["status"], text=fl["text"].format(cls=e["recorded"]))
        else:
            out["margins"][m] = e
    return out


SENSOR_HYP_RE = re.compile(r"(pressure_sensor_fault|flow_sensor_fault)@([^:]+):(offset|drift)([+-])@([0-9.]+)")


def import_is_stage0_sensor(e):
    """Is an import a stage-0 sensor-fault fit, the only kind defect 1 drops (candidate_worlds keeps the stage-0
    sensor fits with the lowest fit objective; DC results section 4 item 1)? Read from its source certificate, as
    fit_from_cert reads it: search.stage (1 when not recorded), and a sensor fault named by search.hypothesis or
    written as sensor_fault. Returns True, False or None (the source cannot be read)."""
    try:
        cert, sha = read_json(e["file"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if sha != e.get("sha256"):
        return None
    stage = get(cert, ["search", "stage"], 1)
    sensor = bool(SENSOR_HYP_RE.search(str(get(cert, ["search", "hypothesis"], "") or ""))) \
        or cert.get("sensor_fault") is not None
    return stage == 0 and sensor


def defect1_text(ctx):
    """Defect 1 (DC results section 4 item 1: an import recorded as imported that never entered the rows), read from
    the record: an imported row proves entry. An import with no row may have been dropped, or hidden by the record's
    cap on its rows, so the record alone cannot tell; but defect 1 drops only stage-0 sensor-fault fits."""
    S = ctx["S"]
    imps = [e for e in get(S, ["documented", "imports"], []) or [] if isinstance(e, dict)
            and e.get("status") == "imported"]
    rows = [h for h in S.get("hypotheses") or [] if isinstance(h, dict)]
    hids = {h.get("hid") for h in rows}
    missing = [e for e in imps if e.get("hid") not in hids]
    if not imps:
        return "no import is recorded as imported (defect 1 cannot act)"
    if not missing:
        return f"each of the {len(imps)} imports recorded as imported has a hypothesis row (defect 1 did not act)"
    kinds = [(e, import_is_stage0_sensor(e)) for e in missing]

    def names(es):
        return ", ".join(f"{e.get('hid')} KL {g(e.get('kl'))}" for e in es)

    def n_is(es, one, many):
        return f"{len(es)} {one if len(es) == 1 else many}"
    sens = [e for e, s in kinds if s is True]
    unk = [e for e, s in kinds if s is None]
    other = [e for e, s in kinds if s is False]
    parts = []
    if sens:
        parts.append(f"{n_is(sens, 'is a stage-0 sensor-fault fit', 'are stage-0 sensor-fault fits')}, the kind "
                     f"defect 1 drops ({names(sens)})")
    if unk:
        parts.append(f"{n_is(unk, 'has', 'have')} a source certificate that cannot be read, so the kind is not known "
                     f"({names(unk)})")
    if other:
        parts.append(f"{n_is(other, 'is not a stage-0 sensor-fault fit', 'are not stage-0 sensor-fault fits')}, so "
                     f"defect 1 cannot drop {'it' if len(other) == 1 else 'them'} ({names(other)})")
    them = "it" if len(missing) == 1 else "they"
    verdict = (f"defect 1 may have acted: whether {them} entered the rows cannot be told from the record "
               "(record-only: the checklist settles it, item 6)" if sens or unk else
               f"defect 1 did not act (whether {them} entered the rows cannot be told from the record)")
    return (f"{len(missing)} of the {len(imps)} imports recorded as imported "
            + ("has" if len(missing) == 1 else "have") + " no hypothesis row: "
            + "; ".join(parts) + f"; {ROWS_CAP} (it holds {len(rows)}); {verdict}")


def pin_interval(inp, name, side):
    """T's pinned interval for a fault of S on the candidate's own side (labeller threshold_world, _pin, SubRule):
    [c+, c+ + pin_rel eps] when counted, [c- - pin_rel eps, c-] when sub, with c+- = m_min +- eps and eps = eps_rel (U -
    L), from the submin file. None for a fault whose range is not in the file (a sensor fault's range is in units of
    its tag's accuracy, which the record does not give)."""
    sub = inp.submin if isinstance(inp.submin, dict) else {}
    r = get(sub, ["ranges", name], None)
    er, pr = num(sub.get("eps_rel")), num(sub.get("pin_rel"))
    if not isinstance(r, dict) or er is None or pr is None:
        return None
    lo, hi, mm = num(r.get("L")), num(r.get("U")), num(r.get("m_min"))
    if lo is None or hi is None or mm is None:
        return None
    eps = er * (hi - lo)
    if side == "counted":
        c = mm + eps
        return c, c + eps * pr
    if side == "sub":
        c = mm - eps
        return c - eps * pr, c
    return None


def defect2_text(ctx, inp):
    """Defect 2 (DC results section 4 item 2: when the candidate already sits at c+ or c-, T is the candidate itself
    and no refit is made; the frozen package refits all the same). Read per twin block of the record
    (S.threshold.readings.<r>.families.<f>.twin.<b>): the candidate's row, found by hid and start among the hypothesis
    rows, the cited worlds and the run's certificates; each fault of S on the candidate's own side against T's pinned
    interval; and whether a refit was made (T is not the candidate's own row; for a fill twin it is)."""
    S = ctx["S"]
    rows = {}
    for h in S.get("hypotheses") or []:
        if isinstance(h, dict):
            rows.setdefault((h.get("hid"), h.get("start")), h.get("theta"))
    for w in get(S, ["documented", "cited_worlds", "worlds"], []) or []:
        if isinstance(w, dict):
            rows.setdefault((w.get("hid"), w.get("start")), w.get("theta"))
    for c in ctx["certs"].values():
        if isinstance(c, dict):
            rows.setdefault((get(c, ["search", "hypothesis_id"], None), get(c, ["search", "start"], None)),
                            c.get("world_delta"))
    def items(d):
        return d.items() if isinstance(d, dict) else ()

    blocks = []
    for rd, r in items(get(S, ["threshold", "readings"], None)):
        for fam, fb in items(r.get("families") if isinstance(r, dict) else None):
            for b, tw in items(fb.get("twin") if isinstance(fb, dict) else None):
                if isinstance(tw, dict):
                    blocks.append((f"{rd}/{fam}/{b}", tw))
    if not blocks:
        return "no twin block is recorded (defect 2 cannot act)"
    acted, needed, fill, untold = {}, [], [], []
    for name, tw in blocks:
        c, T = tw.get("candidate"), tw.get("T")
        if not isinstance(c, dict) or not isinstance(T, dict):
            untold.append(f"{name}: no candidate or no T is recorded")
            continue
        ck, tk = (c.get("hid"), c.get("start")), (T.get("hid"), T.get("start"))
        if ck == tk:
            fill.append(name)
            continue
        theta = rows.get(ck)
        if not isinstance(theta, dict):
            untold.append(f"{name}: the candidate's row {ck[0]} ({ck[1]}) is not among the record's rows")
            continue
        faults = [f for f in theta.get("faults") or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
        sides = [s for s in c.get("sides") or [] if isinstance(s, (list, tuple)) and len(s) >= 2]
        vals, why = [], ""
        for nm in tw.get("S") or []:
            fs, sd = [f for f in faults if f[0] == nm], [s[1] for s in sides if s[0] == nm]
            if not fs or len(fs) != len(sd):
                why = f"{nm}'s magnitude or side is not recorded"
                break
            for f, side in zip(fs, sd, strict=True):
                p, v = pin_interval(inp, nm, side), num(f[2])
                if p is None or v is None:
                    why = f"{nm}'s pinned interval cannot be computed from the submin file"
                    break
                tol = 1e-12 * max(1.0, abs(v))
                vals.append((nm, side, v, p, p[0] - tol <= v <= p[1] + tol))
            if why:
                break
        if why or not vals:
            untold.append(f"{name}: {why or 'S is not recorded'}")
            continue
        if all(ok for *_, ok in vals):
            txt = "; ".join(f"{nm} = {v:.10g}, inside its {'c+' if sd == 'counted' else 'c-'} interval {p[0]:.10g} to "
                            f"{p[1]:.10g}" for nm, sd, v, p, _ok in vals)
            acted.setdefault((ck, tk), dict(blocks=[], txt=txt))["blocks"].append(name)
        else:
            needed.append(name)
    n = len(blocks)
    parts = []
    if acted:
        nb = sum(len(a["blocks"]) for a in acted.values())
        parts.append(f"acted at {nb} of the {n} twin blocks ({len(acted)} refit{'s' if len(acted) > 1 else ''}, each "
                     "made though the candidate's fault in S already sat at c+ or c-): "
                     + "; ".join(f"{ck[0]} {ck[1]} -> {tk[1]} ({', '.join(a['blocks'])}: {a['txt']})"
                                 for (ck, tk), a in acted.items()))
    if needed and len(needed) == n:
        parts.append(f"did not act: at each of the {n} twin blocks, the candidate's fault in S was not at c+ or c-, so "
                     "the refit was needed")
    elif needed:
        parts.append(f"did not act at {len(needed)} (the candidate's fault in S was not at c+ or c-, so the refit was "
                     "needed)")
    if fill:
        parts.append(f"no refit at {len(fill)} (a fill twin: T is the candidate itself): {', '.join(fill)}")
    if untold:
        cap = f"; {ROWS_CAP}" if any("is not among the record's rows" in x for x in untold) else ""
        parts.append(f"cannot be told at {len(untold)} ({'; '.join(untold)}{cap})")
    return "; ".join(parts)


def frozen_lines(d, fz, inp):
    """The frozen reading's lines of a draw, computed from the frozen record by the same functions; None when the
    frozen record cannot be read. The class after the leak step is the one the frozen checklist settled."""
    if fz["hard"]:
        return None
    fl = dict(classes=classes_line(fz), leak=leak_step(fz, inp), defect1=defect1_text(fz),
              defect2=defect2_text(fz, inp))
    fl["leak_settled"] = settle_frozen_leak(d["key"], fl["leak"])
    fl["labels"] = {m: label_line(fz, inp, m, cited=False) for m in MARGINS}
    fl["claim"] = claim_lines(fz, inp, cited=False) if d.get("claim_rule") else None
    fl["absence"] = (absence_lines(fz, inp, fl["labels"], fl["leak_settled"], cited=False)
                     if d["role"] == "absence" else None)
    return fl


def run_block(d, ctx, fl, inp, P):
    """Sections 1 to 7 of one cited run of a draw, each line with the frozen reading's line beside it."""
    k = d["key"]
    ok = not ctx["hard"]
    nc = nc_text(ctx)
    dr = dict(folder=ctx["folder"], setup=dict(hard=ctx["hard"], soft=ctx["soft"], fail_kind=ctx["fail_kind"]))
    P("  1 setup: " + ("ok" if ok else ("RUN FAILED (reported as a failed run, item 7): "
                                        if ctx["fail_kind"] == "run failed" else "FAILED: ") + "; ".join(ctx["hard"])))
    for x in ctx["soft"]:
        P(f"      note: {x}")
    # 2: the separate verification of every certificate the run wrote
    if ok:
        written = sorted(ctx["certs"])
        st = {c: verify_status(ctx, c) for c in written}
        failed = [cname(ctx, c) for c, v in st.items() if v is False]
        missing = [cname(ctx, c) for c, v in st.items() if v is None]
        dr["verify"] = dict(written=len(written), failed=failed, missing=missing, junk=ctx["verify_junk"],
                            absent=ctx["verify_absent"])
        if not written and ctx["verify_absent"] and not ctx["verify_junk"]:
            P("  2 certificates written: 0; separate --verify: no verify output (no certificate written, so the queue "
              "runs no verify)")
        else:
            P(f"  2 certificates written: {len(written)}; separate --verify: "
              f"{sum(1 for v in st.values() if v is True)} passed"
              + (f", FAILED {failed}" if failed else "") + (f", NOT IN THE OUTPUT {missing}" if missing else "")
              + (f"; unreadable verify output {ctx['verify_junk']}" if ctx["verify_junk"] else ""))
    else:
        P(f"  2 certificates: {nc}")
    # 3: classes before the leak step
    P("  3 classes before the leak step (main, primary):")
    cl = classes_line(ctx) if ok else None
    dr["classes"] = cl
    for m in MARGINS:
        c = f"main {cls_text(cl[m]['main'])}, primary {cls_text(cl[m]['primary'])}" if ok else nc
        f = (f"main {cls_text(fl['classes'][m]['main'])}, primary {cls_text(fl['classes'][m]['primary'])}" if fl
             else "not given")
        P(f"      {m}: {c}   [frozen: {f}]")
    # 4: the record's final class where the leak step runs
    lk = leak_step(ctx, inp) if ok else None
    flk = fl["leak"] if fl else None
    fls = fl["leak_settled"] if fl else None
    dr["leak"] = lk
    if d.get("leak_step") or (lk and lk["ran"]) or (flk and flk["ran"]):
        P("  4 the record's class after the leak step (defect 5 marked where it acts):")
        for m in MARGINS:
            c = (f"before the leak step {cls_text(lk['margins'][m]['before'])}; after it: "
                 f"{lk['margins'][m]['text']}") if ok else nc
            f = fls["margins"][m]["text"] if fl else "not given"
            P(f"      {m}: {c}   [frozen: {f}]")
        if fl and k in FROZEN_LEAK and flk.get("ran"):
            for m in MARGINS:
                P(f"      [frozen record, re-read here from the record alone] {m}: {flk['margins'][m]['text']}")
        if k in FROZEN_DEFECT5:
            P(f"      frozen checklist ({FROZEN_DEFECT5_SOURCE}): \"{FROZEN_DEFECT5[k]}\"")
        for x in (lk or {}).get("candidates") or []:
            P(f"      V_full candidate {x['why']} -> starts from {START_WORDS[x['start']]}")
        for x in (lk or {}).get("flags") or []:
            P(f"      flag: {x}")
        for x in (flk or {}).get("candidates") or []:
            P(f"      [frozen] V_full candidate {x['why']} -> starts from {START_WORDS[x['start']]}")
        for x in (flk or {}).get("flags") or []:
            P(f"      [frozen] flag: {x}")
    else:
        P("  4 the record's class after the leak step: " + (lk["note"] if ok else nc)
          + f"   [frozen: {flk['note'] if fl else 'not given'}]")
    # 4b: defects 1 and 2 (item 6: each is reported where it acts; defect 5 is marked in line 4)
    P("  4b defects 1 and 2 (item 6; defect 5 is marked in line 4):")
    d1t = defect1_text(ctx) if ok else nc
    d2t = defect2_text(ctx, inp) if ok else nc
    fd1 = fl["defect1"] if fl else "not given"
    fd2 = fl["defect2"] if fl else "not given"
    dr["defects12"] = dict(defect1=d1t, defect2=d2t)
    P(f"      defect 1 (imports that never entered the rows): {d1t}   [frozen: {fd1}]")
    P(f"      defect 2 (a threshold world refitted when the candidate was already in place): {d2t}   "
      f"[frozen: {fd2}]")
    if k in FROZEN_DEFECTS12:
        src, quotes = FROZEN_DEFECTS12[k]
        for q in quotes:
            P(f"      frozen checklist ({src}): \"{q}\"")
    # 5: primary's labels at hi
    P("  5 primary's labels at hi:")
    labs = {m: label_line(ctx, inp, m) for m in MARGINS} if ok else None
    flabs = fl["labels"] if fl else None
    dr["labels"] = {m: dict(status=v["status"], text=v["text"], flags=v["flags"]) for m, v in labs.items()} \
        if labs else None
    for m in MARGINS:
        c = labs[m]["text"] if ok else nc
        f = flabs[m]["text"] if fl else "not given"
        P(f"      {m}: {c}   [frozen: {f}]")
        if ok:
            for x in labs[m]["worlds"]:
                P(f"         {x['text']}")
            for x in labs[m]["flags"]:
                P(f"         flag: {x}")
    # 6: D1's claim rule
    if d.get("claim_rule"):
        cr = claim_lines(ctx, inp) if ok else dict(line1="unknown", line2="unknown", why=nc)
        fcr = fl["claim"] if fl else dict(line1="not given", line2="not given", why="")
        dr["claim"] = cr
        P("  6 D1's claim rule:")
        P(f"      line 1 (Default 24 as frozen, with the cited_narrow test): {cr['line1']}   "
          f"[frozen: {fcr['line1']}]")
        P(f"      line 2 (with addendum 5's 2B line): {cr['line2']}   [frozen: {fcr['line2']}]")
        P(f"      read from: {cr['why']}")
    # 7: absence claims, or the second-answer band's negatives
    if d["role"] == "absence":
        P("  7 absence claims (EN 50160 band, IEC slip):")
        fab = fl["absence"] if fl else None
        ab = absence_lines(ctx, inp, labs, lk) if ok else None
        dr["absence"] = ab
        for m in MARGINS:
            c = "; ".join(t for _k, t in ab["margins"][m]) if ok else nc
            f = "; ".join(t for _k, t in fab["margins"][m]) if fab else "not given"
            P(f"      {m}: {c}   [frozen: {f}]")
        if ok:
            kinds = {m: [kk for kk, _ in ab["margins"][m]] for m in MARGINS}
            parts = []
            for kind, words in (("not decided", "not decided"), ("defect 5", "not computed (defect 5)")):
                at = [m for m in MARGINS if kind in kinds[m]]
                if at:
                    parts.append(f"{words} at: {', '.join(at)}")
            if any(kk in ("label", "rescue") for ks in kinds.values() for kk in ks):
                P(f"      each claim is {ab['censoring']}   [frozen: {fab['censoring'] if fab else 'not given'}]")
                P("      each is also bounded by:")
                for x in ab["bounds"]:
                    P(f"        - {x}")
                if parts:
                    P(f"      besides the claims: {'; '.join(parts)}")
            elif parts:
                P(f"      no absence claim decided on this run ({'; '.join(parts)})")
            else:
                P("      no absence claim on this run")
    else:
        P("  7 at the second-answers band (design §4.4):")
        for m in MARGINS:
            c = negative_text(labs[m]) if ok else nc
            f = negative_text(flabs[m]) if fl else "not given"
            P(f"      {m}: {c}   [frozen: {f}]")
    return dr


def report(a):
    inp = Inputs(a)
    runs = parse_kv(a.run, "--run", set(DRAW_BY_KEY))
    frozen = {k: v[-1] for k, v in parse_kv(a.frozen, "--frozen", set(DRAW_BY_KEY)).items()}
    verify = parse_kv(a.verify, "--verify", set(DRAW_BY_KEY))
    rep = dict(inputs=dict(files=inp.files, expect=inp.expect, problems=inp.problems,
                           cited_wide_equals_aa=inp.cited_wide_equals_aa), draws={}, rechecks={})
    lines = []
    P = lines.append
    P("Cited reading (addendum 9 item 8, as addendum 14 reads it), beside the frozen reading")
    P(f"  mapping note sha256 {inp.files.get('note', '?')[:12]}...; boxes {inp.files.get('boxes', '?')[:12]}...; "
      f"cited file {inp.files.get('cited', '?')[:12]}...; documented file {inp.files.get('documented', '?')[:12]}...; "
      f"families file {inp.files.get('families', '?')[:12]}...; submin file {inp.files.get('submin', '?')[:12]}...; "
      f"item 7's list {inp.files.get('item7', '?')[:12]}...; note commit {inp.expect.get('note_commit', '?')[:12]}...")
    P(f"  cited_wide equals A(a) on every element (beta boxes equal): {inp.cited_wide_equals_aa}")
    if inp.problems:
        P("  NO LINE IS COMPUTED: the inputs fail their checks:")
        for x in inp.problems:
            P(f"    - {x}")
        return "\n".join(lines) + "\n", rep
    item7 = inp.item7
    step0, s0facts = load_step0(a.frozen_step0, inp)
    rep["step0_folders"] = s0facts
    for f in s0facts:
        P(f"  step-0 folder {f['folder']}: {f['n']} lines"
          + (f"; FAILED ITS CHECK (its lines are not used): {'; '.join(f['problems'])}" if f["problems"]
             else "; stage DA's package and documented file"))
    if not s0facts:
        P("  no step-0 folder given (--frozen-step0): the frozen step-0 line of a certificate step 0 rechecked reads "
          "'not given'")
    rindex, rfolders = load_rechecks(a.recheck, inp)
    rep["recheck_folders"] = rfolders
    for f in rfolders:
        P(f"  recheck folder {f['folder']} ({f['option']}): {f['n']} lines"
          + (f"; THE RECHECK FAILED (reported as a failed run, item 7): {f['run_failed']}" if f.get("run_failed")
             else "")
          + (f"; SETUP FAILED: {'; '.join(f['problems'])}" if f["problems"]
             else ("" if f.get("run_failed") else "; setup ok"))
          + (f"; notes: {'; '.join(f['notes'])}" if f["notes"] else ""))
    for o in CITED_OPTIONS:
        if not any(f["option"] == o for f in rfolders):
            P(f"  no recheck folder under {o}: every certificate is 'not computed' under it")
    run_names = {folder_name(run_root(f)) for fs in runs.values() for f in fs}
    known = set(DRAW_BY_KEY) | {f.get("label_key") for f in rfolders} | run_names
    for k in sorted(set(inp.labels) - known):
        P(f"  note: an expected label is given for {k!r}, which names no draw, no run folder and no recheck folder "
          "given")
    # the rechecked certificates per draw: item 7's list (addendum 9 item 7)
    per_draw, outside, seen = {d["key"]: [] for d in DRAWS}, [], set()
    for d in DRAWS:
        for e in get(item7, ["draws", d["note_key"], "recheck"], []) or []:
            ck = pkey(os.path.join(inp.runs_root, e["path"]))
            per_draw[d["key"]].append((ck, e.get("sha256"), e["path"]))
            seen.add(ck)
    for (_o, ck) in rindex:
        if ck not in seen:
            seen.add(ck)
            outside.append(ck)
    da_all = [c for c in get(item7, ["da", "certs"], []) or [] if isinstance(c, dict)]
    da_mine = [c for c in da_all if c.get("draw") in [d["note_key"] for d in DRAWS]]
    n_all = sum(len(v) for v in per_draw.values())
    P(f"  item 7's list: {n_all} certificates to recheck ("
      + ", ".join(f"{d['name']} {len(per_draw[d['key']])}" for d in DRAWS)
      + f"); stage DA's certificates on these draws: {len(da_mine)}"
      + ("" if len(da_mine) == 12 else " (FLAG: item 7 says 12)"))
    rep["item7"] = dict(recheck={d["key"]: len(per_draw[d["key"]]) for d in DRAWS}, da=len(da_mine))
    for d in DRAWS:
        k = d["key"]
        P("")
        fz = load_run(d, frozen.get(k), inp, cited=False)
        fl = frozen_lines(d, fz, inp)
        widest = any(x == "open_rows=widest" for x in command_form(fz["argvs"][-1]).get("--doc-override", [])) \
            if fz["argvs"] else (d["stage"] == "DC")
        P(f"== {d['name']} ({d['draw_id']}): stage {d['stage']}'s command with open_rows=cited_wide"
          + (" in place of open_rows=widest" if widest else " added") + f"; +-{d['dol_band']:g} Hz, slip {d['slip']} "
          f"({d['role']})")
        if widest:
            P("  frozen reading: stage DC under open_rows=widest (A(c), the widest boxes); the cited run uses "
              "cited_wide in its place (item 7), which keeps A(a)'s boxes for rows 2-4, 6, 7 and 10. So each frozen "
              "line of lines 3 to 7 beside a cited one was read under other boxes for those rows, and a difference "
              "there in the rows that censor a claim comes from leaving widest, not from the cited boxes. Section 8's "
              "frozen lines are step 0's A(a) rechecks"
              + (", under the same boxes as cited_wide (the beta boxes are equal)" if inp.cited_wide_equals_aa
                 else ""))
        P("  frozen run: " + ("ok" if not fz["hard"] else "; ".join(fz["hard"]))
          + (f" ({fz['folder']})" if fz["folder"] else ""))
        for x in fz["soft"]:
            P(f"      frozen note: {x}")
        want_sha = get(item7, ["draws", d["note_key"], "pickle_sha256"], None)
        if want_sha is None:
            want_sha = get(fz["rec"], ["draw", "task_sha256"], None) if fz["rec"] else None
        if want_sha is None:
            want_sha = MISSING
        frozen_argv = fz["argvs"][-1] if fz["argvs"] else None
        folders = runs.get(k) or [None]
        dr = dict(runs=[], frozen_setup=dict(hard=fz["hard"], soft=fz["soft"]))
        rep["draws"][k] = dr
        for i, folder in enumerate(folders, 1):
            if len(folders) > 1:
                P(f"  -- cited run {i} of {len(folders)}, in the order given (item 7: a run that fails to finish is "
                  f"kept and reported as failed, and a rerun after an ask is reported beside it): {folder}")
            ctx = load_run(d, folder, inp, cited=True, verify_files=verify.get(k, []), task_sha256=want_sha,
                           frozen_argv=frozen_argv, frozen_rec=fz["rec"] if not fz["hard"] else None)
            dr["runs"].append(run_block(d, ctx, fl, inp, P))
        if len(folders) > 1:
            P("  -- the draw's certificates (every run of the draw):")
        # 8: the rechecks of the draw's certificates
        P("  8 rechecks of the draw's certificates (cited_narrow and cited_wide at 0.5 and 0.05 Hz, k_s = 1, no "
          "trade):")
        exp = per_draw[k]
        found = {o: sum(1 for ck, _, _r in exp if (o, ck) in rindex) for o in CITED_OPTIONS}
        P(f"      item 7's list: {len(exp)} certificates; recheck lines found: "
          + ", ".join(f"{o} {found[o]}" for o in CITED_OPTIONS)
          + ("" if all(found[o] == len(exp) for o in CITED_OPTIONS)
             else "; a certificate without a line is 'not computed (no recheck line)' under that option"))
        ents = []
        for ck, want, rel in exp:
            e = recheck_entry(ck, rindex, step0, inp, d["note_key"], rel=rel, want_sha=want, step0_facts=s0facts)
            ents.append(e)
            P(f"      {short(os.path.join(inp.runs_root, rel))}:")
            for t in e["text"]:
                P(f"         {t}")
            if e.get("frozen"):
                P(f"         [frozen: {e['frozen']}]")
            for x in e["flags"]:
                P(f"         flag: {x}")
        rep["rechecks"][k] = [dict(cert=e["cert"], status=e["status"], options=e["options"], text=e["text"],
                                   frozen=e.get("frozen"), flags=e["flags"],
                                   narrow_causes=e.get("narrow_causes")) for e in ents]
        for c in [c for c in da_mine if c.get("draw") == d["note_key"]]:
            P(f"      {short(c['path'])}: {NOT_RECHECKED_REASON}")
        P(f"  frozen summary ({FROZEN_SUMMARY_SOURCE}): documented reading \"{FROZEN_READING[k]}\"; result "
          f"\"{FROZEN_SUMMARY[k]}\"")
    if outside:
        P("")
        P("Recheck lines of no certificate in item 7's list: " + ", ".join(short(c) for c in outside))
    for c in [c for c in da_all if c not in da_mine]:
        where = c.get("draw") or (f"the list gives it no draw; its note on stage DA's certificates: "
                                  f"\"{get(item7, ['da', 'note'], '')}\"")
        P(f"Stage DA certificate on a draw outside item 7 ({where}): {short(c['path'])}")
    # item 7's list: every other run folder holding certificates of these draws, with its reason for leaving it out
    excl = get(item7, ["excluded"], {}) or {}
    if isinstance(excl, dict) and excl:
        P("Run folders item 7's list leaves out, with its reasons:")
        for f, why in excl.items():
            P(f"  {f}: {why}")
    rep["item7_excluded"] = excl if isinstance(excl, dict) else {}
    return "\n".join(lines) + "\n", rep


def negative_text(lab):
    """Item 8: at the second-answers band a negative is 'no second answer found (bounded by the search)'. An undecided
    label follows predictions §2 item 5: for the budget, or with no recorded reason, it is not decided; for another
    reason, it counts as not interior, so it is a negative."""
    st = lab["status"]
    if st == "interior (cited)":
        return "a second answer (interior in the cited reading)"
    if st == "interior":
        return "a second answer (interior)"
    if st == "cited_wide only":
        return ("no second answer in the cited reading: the label is interior under cited_wide only (no world behind "
                "it passes the cited_narrow test)")
    if st in ("no label", "not interior"):
        return "no second answer found (bounded by the search)"
    if st == "undecided" and lab.get("reason") == "budget":
        return "not decided (the label is undecided for the budget: predictions §2 item 5)"
    if st == "undecided" and lab.get("reason"):
        return (f"no second answer found (bounded by the search; the label is {lab['text']}, which counts as not "
                f"interior: {UNDECIDED_RULE})")
    if st == "undecided":
        return "not decided (the label is undecided with no recorded reason)"
    return lab["text"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--note", required=True)
    ap.add_argument("--boxes", required=True)
    ap.add_argument("--cited-file", required=True)
    ap.add_argument("--documented-file", required=True)
    ap.add_argument("--families-file", required=True)
    ap.add_argument("--submin-file", required=True)
    ap.add_argument("--item7", required=True)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--expect", action="append", default=[])
    ap.add_argument("--expect-label", action="append", default=[], help="KEY=TEXT: the --label the run-setup "
                    "addendum names, KEY a draw (d1, d3, d3h1, k10022, k13064), a run folder's name (it wins over its "
                    "draw's: a rerun) or a recheck folder's name")
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--verify", action="append", default=[])
    ap.add_argument("--frozen", action="append", default=[])
    ap.add_argument("--recheck", action="append", default=[])
    ap.add_argument("--frozen-step0", action="append", default=[])
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--out", default=None, help="also write the text here (UTF-8, LF line ends)")
    a = ap.parse_args(argv)
    text, rep = report(a)
    if hasattr(sys.stdout, "reconfigure"):
        try:  # UTF-8 with LF line ends, as --out writes it (Windows would turn each into CRLF)
            sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        except (ValueError, OSError):
            pass
    sys.stdout.write(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
