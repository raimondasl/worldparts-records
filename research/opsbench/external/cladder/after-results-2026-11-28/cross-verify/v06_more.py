"""Remaining checks: the 25-row sample table, the 6,121 population, 548/607, the 31 one-side band rows,
the one non-touching explaining-away row, the E verdict rule, and the recovered-direction status of the 17."""
import csv, json, collections
AUD = "D:/worldparts-data/external/cladder-audit-v1.0-download/label_readings.csv"
ITEMS = "D:/worldparts-data/external/cladder-work/dev/items.jsonl"
L = "C:/Users/raimo/world-model/_work/cladder-checks/lists/"
DP = "C:/Users/raimo/world-model/_work/paper-related/code/research/opsbench/external/cladder/dev-predictions.json"
V = "C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/release/stage5/cross-verify"
CUT = 0.005
OUT = {}


def rl(name):
    lines = [l for l in open(L + name, encoding="utf-8").read().splitlines() if not l.startswith("#")]
    return {int(r["item_id"]): r for r in csv.DictReader(lines)}


K1, K2, K3 = rl("kind1_wrong_keys.csv"), rl("kind2_missing_information.csv"), rl("kind3_rounding.csv")
NR = set(json.load(open(DP, encoding="utf-8"))["direction_recovery"]["not_identified_item_ids"])
aud = {int(r["id"]): r for r in csv.DictReader(open(AUD, encoding="utf-8", newline=""))}
items = {}
for line in open(ITEMS, encoding="utf-8"):
    d = json.loads(line)
    items[d["item_id"]] = d


def sigma(qt, pol):
    if qt == "ett":
        return -1 if pol else 1
    return 1 if pol else -1


fl = lambda x: None if x == "" else float(x)
# 25-row sample table of CROSSCHECK section 1
their = {4: ("nde", "mediation", "yes", "8 54 41 86 74 24"), 1187: ("ett", "diamond", "yes", "39 46"), 2659: ("backadj", "collision", "yes", "none"),
         4117: ("marginal", "arrowhead", "no", "18 46 61"), 5291: ("backadj", "diamond", "yes", "none"), 6671: ("backadj", "IV", "yes", "none"),
         8374: ("marginal", "confounding", "yes", "56 18 64"), 9586: ("det-counterfactual", "diamond", "yes", "none"), 10687: ("correlation", "diamondcut", "no", "30 13 17"),
         11927: ("backadj", "collision", "no", "none"), 13509: ("ate", "mediation", "yes", "77 37"), 14728: ("nde", "arrowhead", "yes", "31 78 35 77 4 31 24 66 58"),
         15973: ("correlation", "fork", "yes", "9 33 6"), 17517: ("ett", "arrowhead", "no", "43 74"), 19043: ("ate", "confounding", "yes", "95 75 24 3 41"),
         20163: ("det-counterfactual", "chain", "yes", "none"), 21298: ("exp_away", "collision", "no", "90 57 4 18 31"), 22488: ("ate", "diamondcut", "no", "38 50 42 54 44"),
         23574: ("ett", "confounding", "yes", "26 14 29 46 40"), 24692: ("ate", "diamondcut", "no", "19 87 25 70 3"), 25994: ("ett", "fork", "no", "27 65"),
         27133: ("ett", "frontdoor", "yes", "80 69 80 67 53 36"), 28194: ("marginal", "fork", "yes", "12 68 34"), 29338: ("correlation", "frontdoor", "no", "36 30 31"),
         30174: ("det-counterfactual", "chain", "no", "none")}
ok = {}
ids = sorted(aud)
for i, (qt, g, lab, nums) in their.items():
    mine = (aud[i]["query_type"], aud[i]["graph_id"], aud[i]["label"], " ".join(map(str, items[i]["numbers"])) or "none")
    ok[i] = mine == (qt, g, lab, nums)
OUT["sample_table_rows_equal"] = sum(ok.values())
OUT["sample_table_rows_bad"] = [i for i, v in ok.items() if not v]
OUT["sample_rows_with_numbers"] = sum(1 for v in their.values() if v[3] != "none")
OUT["sample_ids_evenly_spaced_positions"] = [ids.index(i) for i in sorted(their)]

# population of questions with both rounded ranges, one candidate, exp_away and ETT-confounding aside
pop = collections.Counter()
over = collections.Counter()
for i, a in aud.items():
    if a["R_low"] == "" or a["query_type"] == "exp_away":
        continue
    pm = items[i].get("per_model", [])
    if len(pm) != 1 or "c3" not in pm[0]:
        continue
    pop[a["query_type"]] += 1
    br = pm[0]["c3"]["box_range"]
    dlt = max(abs(float(a["R_low"]) - br[0]), abs(float(a["R_high"]) - br[1]))
    if dlt > 5e-7 + 1e-12:
        over[a["query_type"]] += 1
OUT["pop_one_candidate_with_both_ranges"] = dict(pop)
OUT["pop_total"] = sum(pop.values())
OUT["pop_over_5e-7_plus_1e-12"] = dict(over)

# 548 and 607 among the 200 non-binding shared correlation questions?
OUT["548_607_in_shared_band"] = {i: (i in K3, aud[i]["reason"], aud[i]["query_type"], aud[i]["R_low"], aud[i]["R_high"], items[i]["per_model"][0]["c3"]["box_range"]) for i in (548, 607)}

# the 31 one-side-of-zero band rows of our 340: do they touch zero?
one = [i for i in K3 if K3[i]["cut_role"] == "one_side_of_zero" and aud[i]["reason"] == "rounding band"]
OUT["k3_one_side_band_n"] = len(one)
OUT["k3_one_side_band_touch_zero"] = sum(1 for i in one if float(aud[i]["R_low"]) == 0.0 or float(aud[i]["R_high"]) == 0.0)

# the explaining-away rows among the audit-only band
ea = [i for i, a in aud.items() if a["reason"] == "rounding band" and a["query_type"] == "exp_away" and i not in K3]
OUT["exp_away_audit_only_band_n"] = len(ea)
rows = []
for i in ea:
    a = aud[i]
    s = sigma("exp_away", items[i]["polarity"])
    c3 = items[i]["per_model"][0]["c3"]
    rows.append((i, a["R_low"], a["R_high"], s, a["label"], c3["box_range"], c3["labels_in_box"], c3.get("witness_yes"), c3.get("witness_no")))
OUT["exp_away_audit_only_band"] = rows
OUT["exp_away_touch_key_side_ids"] = sorted(r[0] for r in rows if (float(r[1]) == 0.0 or float(r[2]) == 0.0) and
                                           ((r[3] == -1 and float(r[2]) == 0.0) or (r[3] == 1 and float(r[1]) == 0.0)))
OUT["exp_away_non_touching"] = [r for r in rows if not (float(r[1]) == 0.0 or float(r[2]) == 0.0)]

# E verdict rule: sign rule on the point value (ETT-confounding and zero-denominator aside)
ev = collections.Counter()
bad = []
for i, a in aud.items():
    if a["E_low"] == "" or (a["query_type"], a["graph_id"]) == ("ett", "confounding") or a["query_type"] in ("det-counterfactual", "backadj", "collider_bias"):
        continue
    if a["reading_E"] == "undecidable":
        continue
    v = float(a["E_low"])
    thr = 0.5 if a["query_type"] == "marginal" else 0.0
    s = sigma(a["query_type"], items[i]["polarity"])
    ans = "yes" if s * (v - thr) > 0 else "no"
    mine = "agree" if ans == a["label"] else "contradict"
    ev[mine == a["reading_E"]] += 1
    if mine != a["reading_E"]:
        bad.append((i, a["query_type"], a["E_low"], a["reading_E"]))
OUT["E_sign_rule_on_point_rebuilt"] = {str(k): v for k, v in ev.items()}
OUT["E_sign_rule_bad"] = bad[:10]

# recovered-direction status of the 17 R-contradictions outside marginal
o17 = sorted(i for i, a in aud.items() if a["reading_R"] == "contradict" and a["query_type"] != "marginal")
OUT["other17_recovered"] = {i: (aud[i]["query_type"], aud[i]["graph_id"], i not in NR) for i in o17}
OUT["other17_recovered_n"] = sum(i not in NR for i in o17)
OUT["marginal9_recovered_n"] = sum(i not in NR for i, a in aud.items() if a["reading_R"] == "contradict" and a["query_type"] == "marginal")
# the 26 restricted to recovered directions
r26 = [i for i, a in aud.items() if a["reading_R"] == "contradict" and i not in NR]
OUT["R_contradict_recovered_n"] = len(r26)
json.dump(OUT, open(V + "/v06_out.json", "w", encoding="utf-8"), indent=1, default=str)
for k, v in OUT.items():
    print(k, json.dumps(v, default=str)[:1500])
