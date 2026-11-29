"""H3a: the census k lists, drawn from one public drand round (PREREG-H3A sections 3, 4 and 6).

Standard library only. No network: the beacon is read from files that the operator saved from two drand HTTP
endpoints (``GET https://api.drand.sh/<chain hash>/public/<round>`` and ``https://drand.cloudflare.com/...``), and
this script checks that they agree.

Subcommands:

    tr           --pr-opened 2026-10-19T22:00:00Z
                 T_R by rule 4.3.2: the first 00:00 or 12:00 UTC at least MARGIN_H hours after the PR was opened
    round        --at 2026-10-20T12:00:00Z
                 the round that a stated UTC time fixes: the first round whose time is at or after it
    derive       --round R --beacon F1 --beacon-url U1 --beacon-fetched T1 --beacon F2 --beacon-url U2
                 --beacon-fetched T2 --out KLISTS.json
                 checks both beacons (same round, signature and randomness; randomness = SHA-256 of the signature;
                 two different hosts; URL names the frozen chain and the round), then writes every k list of H3a
    verify       --klists KLISTS.json --beacon F1 --beacon F2
                 re-derives from the saved beacons and the sources recorded in the file; the bytes must be identical
    scope-extract --out SCOPE.jsonl PAIRING.jsonl [PAIRING2.jsonl ...]
                 keeps only the plant fields (SCOPE_KEYS) of the F3/G-ind records of the scope pass
    subsample    --klists KLISTS.json --scope SCOPE.jsonl --out SUBSAMPLE.json
                 the paired E3 subsample (23 supported k, in the round's order) and the full-gate list
    check-public --round R --capture 20261019231502 [--archived FILE --h3a-hash HEX]
                 the freeze record was public (a web-archive capture showing the hash and R) before round R's time
    selftest     [--tmp DIR]

The derivation (version ``worldparts-h3a-klists-v2``), in words:
1. seed  = SHA-256(signature bytes); it must equal the beacon's ``randomness`` field.
2. master = SHA-256("worldparts-h3a-klists-v2" || 0x00 || chain hash (32 bytes) || round (8 bytes, big-endian) || seed).
3. Every eligible k of a list gets the key SHA-256(master || "<purpose>" 0x00 "<stratum>" 0x00 "<k in decimal>"),
   compared as lowercase hex; ties (never seen) fall back to k. The list is the eligible k sorted by key.
4. A sample of size n is the first n of that order; a longer sample continues the same order, so every prefix is a
   simple random sample of its eligible set.
5. Templates with a k-dependent sub-structure (F1: deterioration = k even; F3 ambiguous templates: the class rotates
   with (k // 8) mod 2; generators/mutation.py census_slot) are split into two half-strata, each ranked on its own
   label "<cell>|j<j>|s<s>" and given n_h / 2; the template's list interleaves them (s0, s1, s0, s1, ...), so every
   even prefix holds both halves equally.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.parse

DERIVATION = "worldparts-h3a-klists-v2"

# drand chains (chain info from https://docs.drand.love/blog/2023/10/16/quicknet-is-live/, read 2026-10-16; the operator
# confirms them against GET https://api.drand.sh/<hash>/info at the freeze, section 4 of PREREG-H3A)
CHAINS = {
    "quicknet": dict(hash="52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971", period=3,
                     genesis=1692803367, scheme="bls-unchained-g1-rfc9380"),
    # the legacy 30-second chain: a named fallback only (PREREG-H3A 4.2). Using it is an amendment that changes
    # FROZEN_CHAIN below (a new hash of this file) before its round; derive refuses any other chain.
    "default": dict(hash="8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce", period=30,
                    genesis=1595431050, scheme="pedersen-bls-chained"),
}
FROZEN_CHAIN = "quicknet"  # owner choice O7
MARGIN_H = 12  # owner choice O6: T_R is the first 00:00 or 12:00 UTC at least this many hours after the PR opens

# test-set slots per cell (worldparts-opsbench generators/cells.py COUNTS["test"]); a census k picks template k mod n
CELL_N = {"F1/G-ind": 5, "F1/G-epa": 5, "F2/G-ind": 8, "F3/G-ind": 8, "F3/G-epa": 8, "F4/G-ind": 4, "F4/G-epa": 4}
N_SLOTS = sum(CELL_N.values())  # 42

# ---------------------------------------------------------------------------------------------- seed blocks (section 3)
# census k, all cells. kind: excluded | never | reported | reserved | development
BLOCKS = [
    dict(name="looked-at", lo=0, hi=50, kind="excluded", purpose="looked at during the hook build (study plan 6)"),
    dict(name="buffer", lo=51, hi=999, kind="never", purpose="never used"),
    dict(name="E3", lo=1000, hi=2999, kind="reported", purpose="E3: census X sample, paired subsample, screen, "
         "full gate; a stage-2 E3 extension and any H3b replacement continue the same order", round="H3a"),
    dict(name="E4", lo=3000, hi=3999, kind="reported", purpose="E4 false-rejection draws", round="H3b"),
    dict(name="E2", lo=4000, hi=4999, kind="reported", purpose="E2 planted defects and their twins", round="H3b"),
    dict(name="reserve", lo=5000, hi=9999, kind="reserved", purpose="unassigned; a dated amendment before first use"),
    dict(name="dev-run1", lo=10000, hi=10999, kind="development", purpose="run 1 (M1/M1b pilot) and its reuse"),
    dict(name="dev-census", lo=11000, hi=11999, kind="development", purpose="run 2 census; census controls"),
    dict(name="dev-labeller", lo=12000, hi=12499, kind="development", purpose="labeller development"),
    dict(name="labeller-cal", lo=12500, hi=12999, kind="development", purpose="labeller calibration, if H3b uses one"),
    dict(name="dev-avmin", lo=13000, hi=13499, kind="development", purpose="AV-min development (fresh blocks)"),
    dict(name="avmin-cal", lo=13500, hi=13999, kind="development",
         purpose="AV-min calibration only, in increasing k over k mod 8 in {0, 2, 3, 6} (owner choice O11)"),
    dict(name="dev-e2", lo=14000, hi=14999, kind="development", purpose="E2 development pilots (M8 doses, baselines)"),
    dict(name="dev-future", lo=15000, hi=19999, kind="development", purpose="later development"),
]
# census k found in D:/worldparts-data folder and file names on 2026-10-16 (PREREG-H3A 3.2), plus the ranges the
# documents say were drawn; every one must fall in an excluded or development block
DEV_K_USED = sorted(set(range(0, 11)) | {22} | set(range(10000, 10055)) | set(range(11000, 11008))
                    | {12000, 12003, 12006, 12010} | set(range(13000, 13122)))

E3_BLOCK = (1000, 2999)
AVMIN_CAL_BLOCK = (13500, 13999)

# ------------------------------------------------------------------------------------------ E3 allocation (section 6)
DEFAULT_N = 18
OVERSAMPLE = {("F3/G-ind", 2): 118, ("F3/G-ind", 6): 118,  # the two train templates
              ("F4/G-ind", 2): 40, ("F4/G-epa", 2): 40}  # the certified-pump (leak_wear) templates
ALLOC = {(c, j): OVERSAMPLE.get((c, j), DEFAULT_N) for c, n in CELL_N.items() for j in range(n)}
X_PER_VERSION = 1000

# k-dependent sub-structure inside a template (generators/mutation.py census_slot, opsbench master 22fcdd1):
# F1: extra["deterioration"] = (k % 2 == 0); F3 ambiguous templates (j4, j5 of both F3 cells): the class is
# AMBIGUOUS_CLASSES[(k // 8) % 2]. F2's fouling_real = (k % 2 == 0) is fixed by j because n = 8 is even.
AMBIGUOUS_J = {"F3/G-ind": (4, 5), "F3/G-epa": (4, 5)}


def substratum(cell: str, j: int, k: int):
    """0 or 1 for a template with a k-dependent sub-structure, else None."""
    if cell.startswith("F1/"):
        return k % 2
    if j in AMBIGUOUS_J.get(cell, ()):
        return (k // CELL_N[cell]) % 2
    return None


SUB_CELL = "F3/G-ind"
SUB_FRAME_J = (0, 2, 3, 6)  # single station, single train, double station, no-fault train (AV-min harness in_scope)
SUB_N = 23
SCOPE_BATCH_N = 60  # the scope pass reads the E3-sub order in batches of 60 k (PREREG-H3A 6.5.3)
FULL_N_K = 5  # the full gate on the first 5 subsample k that pass FULL_EXCLUDE_J, at both versions: 10 draws
FULL_EXCLUDE_J = (3,)  # owner choice O5 (default): no double-fault station in the full-gate list
SCOPE_KEYS = ("cell", "k", "attempt", "status", "archetype", "control", "drive")
VERSIONS = ("0bc65c2", "6613304")

# ------------------------------------------------------------------------------------------------- time & rounds


def utc(s: str) -> int:
    """'2026-10-20T12:00:00Z' (or +00:00), or a 14-digit Wayback stamp '20261019231502' (UTC by definition) ->
    epoch seconds. Any other offset is refused: all H3a times are UTC."""
    s = str(s).strip()
    if re.fullmatch(r"\d{14}", s):
        return int(dt.datetime.strptime(s, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc).timestamp())
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None or t.utcoffset() != dt.timedelta(0):
        raise ValueError(f"not a UTC time: {s}")
    return int(t.timestamp())


def iso(t: int) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def t_r_rule(pr_opened: int, margin_h: int = MARGIN_H) -> int:
    """Rule 4.3.2: the first 00:00 or 12:00 UTC at or after pr_opened + margin (multiples of 43,200 s since the epoch
    are exactly the UTC times 00:00 and 12:00)."""
    t = pr_opened + margin_h * 3600
    return -(-t // 43200) * 43200


def round_time(chain: str, r: int) -> int:
    c = CHAINS[chain]
    if r < 1:
        raise ValueError("rounds start at 1")
    return c["genesis"] + (r - 1) * c["period"]


def round_at_or_after(chain: str, t: int) -> int:
    """The first round whose time is at or after t (drand: round 1 at genesis, one round per period)."""
    c = CHAINS[chain]
    d = t - c["genesis"]
    if d <= 0:
        return 1
    return -(-d // c["period"]) + 1


def current_round(chain: str, t: int) -> int:
    """drand's own CurrentRound: floor((t - genesis) / period) + 1 (docs.drand.love, specification)."""
    c = CHAINS[chain]
    return (t - c["genesis"]) // c["period"] + 1 if t >= c["genesis"] else 0


# ------------------------------------------------------------------------------------------------ the derivation


def beacon_seed(beacon: dict, chain: str, expected_round: int) -> bytes:
    """The 32-byte seed of a saved beacon: SHA-256 of its signature, which must equal its 'randomness' field. This
    checks the beacon's self-consistency only; agreement of two endpoints (check_sources) and the optional BLS check
    are what tie it to the chain."""
    if int(beacon["round"]) != int(expected_round):
        raise ValueError(f"beacon is round {beacon['round']}, the record names round {expected_round}")
    sig = bytes.fromhex(beacon["signature"])
    seed = hashlib.sha256(sig).digest()
    if "randomness" not in beacon:
        raise ValueError("beacon has no 'randomness' field")
    if beacon["randomness"].strip().lower() != seed.hex():
        raise ValueError("beacon 'randomness' is not SHA-256 of its signature: stop and log a deviation")
    if "previous_signature" in beacon and CHAINS[chain]["scheme"].find("unchained") >= 0:
        raise ValueError("an unchained chain's beacon has a previous_signature: wrong chain?")
    return seed


def check_sources(beacons: list, urls: list, rnd: int, chain: str = FROZEN_CHAIN) -> None:
    """At least two saved responses, from different hosts, each URL naming the chain hash and /public/<R>, with
    identical round, signature and randomness."""
    if len(beacons) < 2 or len(beacons) != len(urls):
        raise ValueError("two beacon files, each with its URL, are required (PREREG-H3A 4.4)")
    hosts = set()
    for b, u in zip(beacons, urls):
        p = urllib.parse.urlparse(u)
        if p.scheme != "https" or CHAINS[chain]["hash"] not in p.path or not p.path.rstrip("/").endswith(
                f"/public/{int(rnd)}"):
            raise ValueError(f"beacon URL does not name chain {chain} and round {rnd}: {u}")
        hosts.add(p.hostname)
        beacon_seed(b, chain, rnd)
    if len(hosts) < 2:
        raise ValueError("the two beacons must come from different hosts")
    keys = {(int(b["round"]), b["signature"].lower(), b["randomness"].lower()) for b in beacons}
    if len(keys) != 1:
        raise ValueError("the endpoints disagree on round R: stop and log a deviation")


def master_seed(chain: str, rnd: int, seed: bytes) -> bytes:
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    m = (DERIVATION.encode("ascii") + b"\x00" + bytes.fromhex(CHAINS[chain]["hash"]) + int(rnd).to_bytes(8, "big")
         + seed)
    return hashlib.sha256(m).digest()


def rank_key(master: bytes, purpose: str, stratum: str, k: int) -> str:
    return hashlib.sha256(master + f"{purpose}\x00{stratum}\x00{int(k)}".encode("ascii")).hexdigest()


def ranked(master: bytes, purpose: str, stratum: str, ks) -> list:
    return sorted((int(k) for k in ks), key=lambda k: (rank_key(master, purpose, stratum, k), k))


def eligible(cell: str, j: int, lo: int, hi: int) -> list:
    n = CELL_N[cell]
    return [k for k in range(lo, hi + 1) if k % n == j]


def stratum_name(cell: str, j: int) -> str:
    return f"{cell}|j{j}"


def template_list(master: bytes, cell: str, j: int, n: int) -> list:
    """The first n k of the template's E3-X order; split templates interleave their two half-strata."""
    lo, hi = E3_BLOCK
    ks = eligible(cell, j, lo, hi)
    if substratum(cell, j, ks[0]) is None:
        return ranked(master, "E3-X", stratum_name(cell, j), ks)[:n]
    halves = []
    for s, m in ((0, (n + 1) // 2), (1, n // 2)):
        part = [k for k in ks if substratum(cell, j, k) == s]
        halves.append(ranked(master, "E3-X", f"{stratum_name(cell, j)}|s{s}", part)[:m])
    out = []
    for i in range(max(len(h) for h in halves)):
        for h in halves:
            if i < len(h):
                out.append(h[i])
    return out


def e3_x_lists(master: bytes) -> dict:
    return {stratum_name(c, j): template_list(master, c, j, n) for (c, j), n in sorted(ALLOC.items())}


def sub_frame(lo: int, hi: int) -> list:
    return [k for k in range(lo, hi + 1) if k % CELL_N[SUB_CELL] in SUB_FRAME_J]


def e3_sub_order(master: bytes) -> list:
    return ranked(master, "E3-sub", SUB_CELL, sub_frame(*E3_BLOCK))


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def file_bytes(obj) -> bytes:
    """The exact bytes every JSON output of this script is written with (so verify can compare byte for byte)."""
    return (json.dumps(obj, indent=1, ensure_ascii=True) + "\n").encode("ascii")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def derive(beacon: dict, rnd: int, chain: str = FROZEN_CHAIN, sources=()) -> dict:
    if chain != FROZEN_CHAIN:
        raise ValueError(f"chain {chain} is not the frozen chain {FROZEN_CHAIN} (a change is an amendment, 4.2)")
    seed = beacon_seed(beacon, chain, rnd)
    master = master_seed(chain, rnd, seed)
    x = e3_x_lists(master)
    out = dict(derivation=DERIVATION, chain=chain, chain_hash=CHAINS[chain]["hash"], round=int(rnd),
               round_time_utc=iso(round_time(chain, int(rnd))), randomness=seed.hex(), master=master.hex(),
               beacon_sources=[dict(s) for s in sources],
               e3_block=list(E3_BLOCK), alloc={stratum_name(c, j): n for (c, j), n in sorted(ALLOC.items())},
               split_templates=sorted(stratum_name(c, j) for (c, j) in ALLOC
                                      if substratum(c, j, eligible(c, j, *E3_BLOCK)[0]) is not None),
               e3_x=x, e3_x_total=sum(len(v) for v in x.values()),
               e3_sub_order=e3_sub_order(master))
    out["digest"] = hashlib.sha256(canonical(out)).hexdigest()
    return out


def verify_klists(kl_bytes: bytes, beacons: list) -> list:
    """Re-derive from the saved beacon files (dicts) and the sources recorded in the file; return the differences
    (empty when the file's bytes are exactly what the frozen derivation writes)."""
    errs = []
    kl = json.loads(kl_bytes.decode("ascii"))
    srcs = kl.get("beacon_sources") or []
    if len(beacons) != len(srcs):
        errs.append(f"{len(beacons)} beacon files given, the file records {len(srcs)} sources")
        return errs
    for (raw, b), s in zip(beacons, srcs):
        if sha_bytes(raw) != s.get("sha256"):
            errs.append(f"beacon file differs from the one recorded for {s.get('url')}")
    try:
        check_sources([b for _, b in beacons], [s.get("url", "") for s in srcs], kl["round"], kl.get("chain"))
        again = derive(beacons[0][1], kl["round"], kl.get("chain"), srcs)
    except (ValueError, KeyError) as e:
        errs.append(str(e))
        return errs
    if file_bytes(again) != kl_bytes:
        errs.append("the k-list file is not what the frozen derivation gives for this beacon (hand-edited?)")
    return errs


# -------------------------------------------------------------------------------------------- the subsample (section 6)


def supported(rec: dict) -> bool:
    """v1 scope of the paired subsample: a station (any drive), or a train with no unit on a drive and not vfd_flow
    control (RESULTS-AVMIN-FRESH2 1.3: drive trains are outside AV-min v1)."""
    if rec.get("archetype") == "station":
        return True
    if rec.get("archetype") == "train":
        return not any(bool(d) for d in (rec.get("drive") or [])) and rec.get("control") != "vfd_flow"
    return False


def read_scope(path: str) -> dict:
    """Only the fields that say what plant a k drew (SCOPE_KEYS) are kept; nothing else is read into memory."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("cell") != SUB_CELL:
                continue
            k = int(r["k"])
            if k in out:
                raise ValueError(f"scope: k {k} appears twice")
            out[k] = {key: r.get(key) for key in SCOPE_KEYS}
    return out


def scope_extract(paths: list) -> bytes:
    """The committed scope file: the plant fields of every F3/G-ind record, one JSON line each, in k order."""
    recs = {}
    for p in paths:
        for k, r in read_scope(p).items():
            if k in recs:
                raise ValueError(f"scope: k {k} appears in two files")
            recs[k] = r
    return "".join(json.dumps(recs[k], sort_keys=True) + "\n" for k in sorted(recs)).encode("utf-8")


def subsample(order: list, scope: dict, n: int = SUB_N, n_full: int = FULL_N_K,
              full_exclude_j=FULL_EXCLUDE_J) -> dict:
    sub, skipped = [], []
    last = -1
    for i, k in enumerate(order):
        if len(sub) == n:
            break
        rec = scope.get(k)
        if rec is None:
            return dict(status="incomplete", need_scope_from_index=i, next_batch=i // SCOPE_BATCH_N, next_k=k,
                        sub=sub, skipped=skipped)
        last = i
        st = rec.get("status")
        if st == "no clean draw":
            skipped.append([k, "no clean draw"])
        elif st != "ok":
            raise ValueError(f"scope record of k {k} has status {st!r}: only 'ok' and 'no clean draw' are read")
        elif supported(rec):
            sub.append(k)
        else:
            skipped.append([k, f"{rec.get('archetype')}, control {rec.get('control')}, drive {rec.get('drive')}"])
    if len(sub) < n:
        return dict(status="incomplete", need_scope_from_index=len(order), next_batch=None, next_k=None, sub=sub,
                    skipped=skipped)
    full = [k for k in sub if k % CELL_N[SUB_CELL] not in tuple(full_exclude_j)][:n_full]  # fewer only if the
    # 23 hold fewer than 5 such k; the record then lists what it has (PREREG-H3A 6.6)
    return dict(status="ok", sub_n=n, full_n_k=n_full, full_exclude_j=list(full_exclude_j), sub=sub,
                full_gate_k=full, skipped=skipped, scoped_through_index=last,
                draws=[[v, k] for k in sub for v in VERSIONS],
                full_gate_draws=[[v, k] for k in full for v in VERSIONS])


def subsample_record(kl: dict, kl_sha: str, scope_bytes: bytes) -> dict:
    """SUBSAMPLE-H3A.json: the subsample with what it was made from (frozen parameters, input hashes)."""
    scope = {}
    for ln in scope_bytes.decode("utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            scope[int(r["k"])] = {key: r.get(key) for key in SCOPE_KEYS}
    res = subsample(kl["e3_sub_order"], scope)
    res.update(klists_digest=kl["digest"], klists_sha256=kl_sha, scope_sha256=sha_bytes(scope_bytes),
               round=kl["round"])
    return res


# ------------------------------------------------------------------------------------------------- checks (section 3)


def block_of(k: int):
    for b in BLOCKS:
        if b["lo"] <= k <= b["hi"]:
            return b
    return None


def check_blocks() -> list:
    errs = []
    bs = sorted(BLOCKS, key=lambda b: b["lo"])
    for a, b in zip(bs, bs[1:]):
        if b["lo"] <= a["hi"]:
            errs.append(f"blocks overlap: {a['name']} {b['name']}")
        if b["lo"] != a["hi"] + 1:
            errs.append(f"gap between {a['name']} and {b['name']}")
    for k in DEV_K_USED:
        b = block_of(k)
        if b is None or b["kind"] not in ("excluded", "development"):
            errs.append(f"used development k {k} is in block {b and b['name']}")
    if sum(ALLOC.values()) != X_PER_VERSION:
        errs.append(f"allocation sums to {sum(ALLOC.values())}")
    if len(ALLOC) != N_SLOTS:
        errs.append("allocation does not cover the 42 templates")
    lo, hi = E3_BLOCK
    for (c, j), n in ALLOC.items():
        if n > len(eligible(c, j, lo, hi)):
            errs.append(f"{c} j{j}: {n} > eligible")
    return errs


OPSBENCH = "C:/Users/raimo/world-model/worldparts-opsbench"


def cells_match_source(path=OPSBENCH + "/generators/cells.py"):
    """CELL_N and the ambiguous templates against the opsbench source text (read only, never imported). None if the
    file is absent."""
    if not os.path.exists(path):
        return None
    txt = open(path, encoding="utf-8").read()
    m = re.search(r'"test": \{(.*?)\},\n\}', txt, re.S)
    if not m:
        return False
    got = {f"{f}/{g}": int(n) for f, g, n in re.findall(r'\("(F\d)", "(G-\w+)"\): (\d+)', m.group(1)) if int(n)}
    if got != CELL_N:
        return False
    amb = 'AMBIGUOUS_CLASSES = ("level_strainer", "valve_scaling")' in txt
    for gen in ("G-ind", "G-epa"):
        t = re.search(r'\("test", "%s"\): \[(.*?)\],\n' % gen, txt, re.S)
        if not t:
            return False
        rows = re.findall(r'\("(\w+)", "(\w+)", [^)]*\)', t.group(1))
        if [i for i, r in enumerate(rows) if r[0] == "ambiguous"] != list(AMBIGUOUS_J[f"F3/{gen}"]):
            return False
    return amb


def slot_rules_match_source(path=OPSBENCH + "/generators/mutation.py"):
    """The two k-dependent rules of census_slot that the half-strata follow (read only). None if absent."""
    if not os.path.exists(path):
        return None
    txt = open(path, encoding="utf-8").read()
    return ('group = classes[(k // n) % len(classes)]' in txt and
            'extra = {"deterioration": bool(k % 2 == 0)}' in txt)


def check_public(chain: str, rnd: int, capture: int, archived_text=None, h3a_hash=None):
    """(ok, round time, why). A capture counts only if it is dated before the round's time and, when the archived
    content is given, it shows both the H3a hash and R (PREREG-H3A 4.3.3)."""
    t = round_time(chain, rnd)
    if capture >= t:
        return False, t, "capture not before the round"
    if archived_text is not None:
        if not h3a_hash or h3a_hash.lower() not in archived_text.lower():
            return False, t, "the archived content does not show the H3a hash"
        if not re.search(r"(?<!\d)%d(?!\d)" % int(rnd), archived_text):
            return False, t, "the archived content does not show R"
    return True, t, "ok"


# ----------------------------------------------------------------------------------------------------- selftest


def _fake_beacon(i: int, rnd: int) -> dict:
    sig = hashlib.sha256(f"fake-signature-{i}".encode()).digest() + bytes(16)  # 48 bytes, like a G1 signature
    return dict(round=rnd, signature=sig.hex(), randomness=hashlib.sha256(sig).hexdigest())


def _fake_urls(rnd: int) -> list:
    h = CHAINS[FROZEN_CHAIN]["hash"]
    return [f"https://api.drand.sh/{h}/public/{rnd}", f"https://drand.cloudflare.com/{h}/public/{rnd}"]


# known answer: derive(_fake_beacon(1, 1234), 1234)["digest"] with no sources, recorded when this file was written
# (2026-10-16, derivation v2). Any change to the derivation, the chain constants, the blocks, the allocation, the
# half-strata or the output layout changes it.
KAT_DIGEST = "1bf490f3fa844b2947e699283a60fa6dbb92a4ca549380cbf61505da3377f18d"


def selftest(tmp=None) -> int:
    import tempfile

    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def refuses(fn, why, exc=ValueError):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except exc:
            pass

    # 1. rounds, times and the T_R rule
    g, p = CHAINS["quicknet"]["genesis"], CHAINS["quicknet"]["period"]
    ok(round_at_or_after("quicknet", g) == 1, "genesis is round 1")
    ok(round_at_or_after("quicknet", g + 1) == 2 and round_at_or_after("quicknet", g + 3) == 2, "rounding up")
    ok(round_at_or_after("quicknet", g + 4) == 3, "g+4 -> 3")
    for t in (utc("2026-10-20T12:00:00Z"), utc("2026-10-20T12:00:01Z"), utc("2026-10-19T23:59:59Z"), g + 10 ** 8 + 2):
        r = round_at_or_after("quicknet", t)
        ok(round_time("quicknet", r) >= t > round_time("quicknet", r - 1), f"first round at or after {t}")
        ok(current_round("quicknet", round_time("quicknet", r)) == r, "drand CurrentRound at a round's own time")
    r_ex = round_at_or_after("quicknet", utc("2026-10-20T12:00:00Z"))
    ok(r_ex == 33231412 and iso(round_time("quicknet", r_ex)) == "2026-10-20T12:00:00Z", f"example round {r_ex}")
    ok(round_at_or_after("quicknet", utc("2026-10-20T00:00:00Z")) == 33217012, "00:00 example round")
    refuses(lambda: utc("2026-10-20T12:00:00-04:00"), "a non-UTC time")
    ok(utc("20261019231502") == utc("2026-10-19T23:15:02Z"), "a Wayback stamp is UTC")
    ok(iso(t_r_rule(utc("2026-10-19T22:00:00Z"))) == "2026-10-20T12:00:00Z", "T_R: PR 22:00 + 12 h -> 12:00 next day")
    ok(iso(t_r_rule(utc("2026-10-19T12:00:00Z"))) == "2026-10-20T00:00:00Z", "T_R: exactly 12 h -> that boundary")
    ok(iso(t_r_rule(utc("2026-10-19T12:00:01Z"))) == "2026-10-20T12:00:00Z", "T_R: one second late -> next boundary")
    ok(iso(t_r_rule(utc("2026-10-19T22:00:00Z"), 2)) == "2026-10-20T00:00:00Z", "T_R with a 2 h margin")

    # 2. beacon checks, two sources
    b = _fake_beacon(1, 1234)
    ok(beacon_seed(b, "quicknet", 1234) == bytes.fromhex(b["randomness"]), "seed = SHA-256(signature)")
    for bad, why in ((dict(b, round=1235), "wrong round"), (dict(b, randomness="00" * 32), "randomness mismatch"),
                     ({k: v for k, v in b.items() if k != "randomness"}, "no randomness")):
        refuses(lambda bad=bad: beacon_seed(bad, "quicknet", 1234), f"beacon check: {why}")
    urls = _fake_urls(1234)
    check_sources([b, dict(b)], urls, 1234)
    refuses(lambda: check_sources([b], urls[:1], 1234), "one source only")
    refuses(lambda: check_sources([b, _fake_beacon(2, 1234)], urls, 1234), "endpoints disagree")
    refuses(lambda: check_sources([b, b], [urls[0], urls[0]], 1234), "same host twice")
    refuses(lambda: check_sources([b, b], [urls[0], urls[1].replace("/1234", "/1235")], 1234), "URL of another round")
    refuses(lambda: derive(b, 1234, chain="default"), "a chain other than the frozen one")

    # 3. blocks, allocation, source text
    ok(not check_blocks(), f"blocks: {check_blocks()}")
    src = cells_match_source()
    ok(src is not False, "CELL_N or the ambiguous templates differ from generators/cells.py")
    rules = slot_rules_match_source()
    ok(rules is not False, "census_slot's k-dependent rules differ from generators/mutation.py")

    # 4. derive: sizes, membership, half-strata, determinism, purposes
    d1 = derive(b, 1234)
    ok(d1["digest"] == derive(b, 1234)["digest"], "derive is deterministic")
    d2 = derive(_fake_beacon(2, 1234), 1234)
    ok(d1["e3_x"] != d2["e3_x"], "a different beacon gives different lists")
    ok(d1["e3_x_total"] == X_PER_VERSION, "1,000 k per version")
    ok("avmin_cal_order" not in d1, "no calibration list in KLISTS (O11 fixed: increasing k)")
    lo, hi = E3_BLOCK
    n_split = 0
    for (c, j), n in ALLOC.items():
        ks = d1["e3_x"][stratum_name(c, j)]
        ok(len(ks) == n == len(set(ks)), f"{c} j{j} size")
        ok(all(lo <= k <= hi and k % CELL_N[c] == j for k in ks), f"{c} j{j} membership")
        ok(not set(ks) & set(DEV_K_USED), f"{c} j{j} touches a development k")
        if substratum(c, j, ks[0]) is not None:
            n_split += 1
            el = eligible(c, j, lo, hi)
            ok(sum(substratum(c, j, k) for k in el) * 2 == len(el), f"{c} j{j}: the halves are equal in the frame")
            ok(all(substratum(c, j, ks[i]) == i % 2 for i in range(len(ks))), f"{c} j{j}: interleaved halves")
    ok(n_split == 14 and len(d1["split_templates"]) == 14, f"14 split templates (10 F1, 4 ambiguous): {n_split}")
    for j in range(8):  # F2: fouling_real is fixed by j, so no split
        ok(len({k % 2 for k in eligible("F2/G-ind", j, lo, hi)}) == 1, "F2 parity fixed by j")
    ok(sorted(d1["e3_sub_order"]) == sub_frame(*E3_BLOCK), "subsample order is a permutation of the frame")
    ok(len(d1["e3_sub_order"]) == 1000, "subsample frame: 1,000 k (k mod 8 in 0, 2, 3, 6)")
    j2 = eligible("F3/G-ind", 2, lo, hi)
    m = bytes.fromhex(d1["master"])
    ok(ranked(m, "E3-X", "F3/G-ind|j2", j2) != ranked(m, "E3-sub", "F3/G-ind|j2", j2), "purpose separation")
    ok(d1["digest"] == KAT_DIGEST, f"known-answer digest changed: {d1['digest']}")

    # 5. uniformity: each eligible k of F3/G-ind j2 is chosen about 118/250 of the time over 300 fake rounds
    counts = dict.fromkeys(j2, 0)
    trials = 300
    for i in range(trials):
        mm = master_seed("quicknet", 5000 + i, hashlib.sha256(f"u{i}".encode()).digest())
        for k in ranked(mm, "E3-X", "F3/G-ind|j2", j2)[:118]:
            counts[k] += 1
    p_sel = 118 / 250
    e = trials * p_sel
    chi2 = sum((c - e) ** 2 / (e * (1 - p_sel)) for c in counts.values())
    ok(150 < chi2 < 361, f"selection frequencies not as uniform sampling gives: statistic {chi2:.0f} on 249 df")

    # 6. verify: byte-identical re-derivation; a hand-edited k under the old digest is refused
    base = tmp or tempfile.mkdtemp(prefix="klists-selftest-")
    os.makedirs(base, exist_ok=True)
    raws = [file_bytes(b), file_bytes(dict(b))]
    srcs = [dict(url=u, fetched_utc="2026-10-20T12:00:10Z", sha256=sha_bytes(r)) for u, r in zip(urls, raws)]
    kl = derive(b, 1234, sources=srcs)
    kb = file_bytes(kl)
    beac = [(r, json.loads(r)) for r in raws]
    ok(verify_klists(kb, beac) == [], f"verify clean: {verify_klists(kb, beac)}")
    t = json.loads(kb)
    name = stratum_name("F3/G-ind", 2)
    t["e3_x"][name][0] = next(k for k in eligible("F3/G-ind", 2, lo, hi) if k not in t["e3_x"][name])
    ok(verify_klists(file_bytes(t), beac) != [], "verify refuses a hand-edited k under the old digest")
    t2 = json.loads(kb)
    t2["e3_sub_order"][0], t2["e3_sub_order"][1] = t2["e3_sub_order"][1], t2["e3_sub_order"][0]
    t2["digest"] = hashlib.sha256(canonical({k: v for k, v in t2.items() if k != "digest"})).hexdigest()
    ok(verify_klists(file_bytes(t2), beac) != [], "verify refuses a reordered list even with a recomputed digest")
    ok(verify_klists(kb, [(raws[0], beac[0][1]), (file_bytes(dict(b, extra=1)), beac[1][1])]) != [],
       "verify refuses a beacon file other than the one recorded")

    # 7. subsample: status rule, order, full-gate list, frozen parameters
    order = d1["e3_sub_order"]
    scope = {}
    for i, k in enumerate(order[:60]):
        jj = k % 8
        if jj in (0, 3):
            scope[k] = dict(cell=SUB_CELL, k=k, status="ok", archetype="station", control=None, drive=[False, i % 2 == 0])
        elif i % 3 == 0:
            scope[k] = dict(cell=SUB_CELL, k=k, status="ok", archetype="train", control="fixed", drive=[False])
        elif i % 3 == 1:
            scope[k] = dict(cell=SUB_CELL, k=k, status="ok", archetype="train", control="valve_flow", drive=[True])
        else:
            scope[k] = dict(cell=SUB_CELL, k=k, status="ok", archetype="train", control="vfd_flow", drive=[True])
    scope[order[0]] = dict(cell=SUB_CELL, k=order[0], status="no clean draw")
    s = subsample(order, scope)
    ok(s["status"] == "ok" and len(s["sub"]) == SUB_N, "23 supported k")
    ok(s["sub"] == [k for k in order if k in s["sub"]], "the subsample keeps the round's order")
    ok(all(supported(scope[k]) for k in s["sub"]), "only supported k")
    ok(order[0] not in s["sub"] and [order[0], "no clean draw"] in s["skipped"], "a k with no clean draw is skipped")
    ok(s["full_gate_k"] == [k for k in s["sub"] if k % 8 != 3][:FULL_N_K] and len(s["full_gate_draws"]) == 10,
       "full gate: the first 5 k that are not double-fault stations, 10 draws")
    ok(s["full_exclude_j"] == list(FULL_EXCLUDE_J) and s["sub_n"] == SUB_N, "frozen parameters recorded")
    nostat = dict(scope)
    nostat[order[1]] = {kk: v for kk, v in scope[order[1]].items() if kk != "status"}
    refuses(lambda: subsample(order, nostat), "a scope record with no status")
    short = {k: v for k, v in scope.items() if order.index(k) < 20}
    s2 = subsample(order, short)
    ok(s2["status"] == "incomplete" and s2["next_k"] == order[20] and s2["next_batch"] == 0,
       "stops where the scope ends")
    ok(supported(dict(archetype="station", drive=[True])) and not supported(dict(archetype="filtration")),
       "scope rule")

    # 8. scope reader and extract keep only the plant fields
    pth = os.path.join(base, "scope-pairing.jsonl")
    with open(pth, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(dict(cell=SUB_CELL, k=1000, attempt=0, status="ok", archetype="station", control=None,
                                 drive=[False], faults="secret-fingerprint", plant="x")) + "\n")
        fh.write(json.dumps(dict(cell="F3/G-epa", k=1001, status="ok", archetype="station")) + "\n")
    sc = read_scope(pth)
    ok(list(sc) == [1000] and "faults" not in sc[1000], "scope reader keeps plant fields of F3/G-ind only")
    ex = scope_extract([pth])
    ok(b"secret" not in ex and b"F3/G-epa" not in ex and ex.count(b"\n") == 1, "scope extract: plant fields only")
    refuses(lambda: scope_extract([pth, pth]), "a k in two scope files")

    # 9. check-public: before the round, and the archived content shows the hash and R
    rt = round_time("quicknet", r_ex)
    h = "ab" * 32
    ok(check_public("quicknet", r_ex, rt - 1)[0] and not check_public("quicknet", r_ex, rt)[0], "public before R")
    ok(check_public("quicknet", r_ex, rt - 60, f"hash {h}, round {r_ex}", h)[0], "archived content shows both")
    ok(not check_public("quicknet", r_ex, rt - 60, f"round {r_ex}", h)[0], "archived content without the hash")
    ok(not check_public("quicknet", r_ex, rt - 60, f"hash {h}, round {r_ex}1", h)[0], "archived content without R")

    n_checks = 9
    if fails:
        print(f"klists selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"klists selftest: OK ({n_checks} groups; cells.py check: {'skipped' if src is None else 'matched'}; "
          f"census_slot rules: {'skipped' if rules is None else 'matched'}; uniformity chi2 {chi2:.0f} on 249 df; "
          f"KAT digest {d1['digest'][:16]})")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def _write_new(path: str, data: bytes):
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: nothing is overwritten")
    with open(path, "wb") as fh:
        fh.write(data)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("tr")
    a.add_argument("--pr-opened", required=True)
    a = sp.add_parser("round")
    a.add_argument("--at", required=True)
    a = sp.add_parser("derive")
    a.add_argument("--round", type=int, required=True)
    a.add_argument("--beacon", action="append", required=True)
    a.add_argument("--beacon-url", action="append", required=True)
    a.add_argument("--beacon-fetched", action="append", required=True, help="UTC time each file was fetched")
    a.add_argument("--out", required=True)
    a = sp.add_parser("verify")
    a.add_argument("--klists", required=True)
    a.add_argument("--beacon", action="append", required=True)
    a = sp.add_parser("scope-extract")
    a.add_argument("--out", required=True)
    a.add_argument("pairing", nargs="+")
    a = sp.add_parser("subsample")
    a.add_argument("--klists", required=True)
    a.add_argument("--scope", required=True, help="the committed plant-field file (scope-extract)")
    a.add_argument("--out", required=True)
    a = sp.add_parser("check-public")
    a.add_argument("--round", type=int, required=True)
    a.add_argument("--capture", required=True, help="the capture's 14-digit Wayback stamp (UTC)")
    a.add_argument("--archived", default=None, help="the archived content, saved from the capture")
    a.add_argument("--h3a-hash", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)

    if a.cmd == "tr":
        t = t_r_rule(utc(a.pr_opened))
        r = round_at_or_after(FROZEN_CHAIN, t)
        print(json.dumps(dict(pr_opened=iso(utc(a.pr_opened)), margin_h=MARGIN_H, t_r=iso(t), chain=FROZEN_CHAIN,
                              round=r, round_time_utc=iso(round_time(FROZEN_CHAIN, r))), indent=1))
        return 0
    if a.cmd == "round":
        t = utc(a.at)
        r = round_at_or_after(FROZEN_CHAIN, t)
        print(json.dumps(dict(chain=FROZEN_CHAIN, chain_hash=CHAINS[FROZEN_CHAIN]["hash"], at=iso(t), round=r,
                              round_time_utc=iso(round_time(FROZEN_CHAIN, r))), indent=1))
        return 0
    if a.cmd == "derive":
        if not (len(a.beacon) == len(a.beacon_url) == len(a.beacon_fetched)):
            raise SystemExit("give --beacon, --beacon-url and --beacon-fetched once per saved response")
        raws = [open(p, "rb").read() for p in a.beacon]
        beacons = [json.loads(r) for r in raws]
        check_sources(beacons, a.beacon_url, a.round)
        srcs = [dict(url=u, fetched_utc=iso(utc(f)), sha256=sha_bytes(r))
                for u, f, r in zip(a.beacon_url, a.beacon_fetched, raws)]
        out = derive(beacons[0], a.round, FROZEN_CHAIN, srcs)
        data = file_bytes(out)
        _write_new(a.out, data)
        print(f"round {out['round']} ({out['round_time_utc']}); {out['e3_x_total']} E3 k per version; "
              f"digest {out['digest']}; file SHA-256 {sha_bytes(data)}")
        return 0
    if a.cmd == "verify":
        kb = open(a.klists, "rb").read()
        raws = [open(p, "rb").read() for p in a.beacon]
        errs = verify_klists(kb, [(r, json.loads(r)) for r in raws])
        print("klists verify: " + ("OK, byte-identical to the frozen derivation" if not errs else "DIFFERS"))
        for e in errs:
            print("  -", e)
        return 0 if not errs else 1
    if a.cmd == "scope-extract":
        data = scope_extract(a.pairing)
        _write_new(a.out, data)
        print(f"{data.count(b'{')} plant records -> {a.out}; SHA-256 {sha_bytes(data)}")
        return 0
    if a.cmd == "subsample":
        kb = open(a.klists, "rb").read()
        kl = json.loads(kb)
        res = subsample_record(kl, sha_bytes(kb), open(a.scope, "rb").read())
        if res["status"] != "ok":
            print(f"subsample: incomplete with {len(res['sub'])} k; scope batch {res['next_batch']} next "
                  f"(build_jobs.py scope --batch {res['next_batch']}); nothing written")
            return 2
        data = file_bytes(res)
        _write_new(a.out, data)
        print(f"subsample: {len(res['sub'])} k; full gate k {res['full_gate_k']}; SHA-256 {sha_bytes(data)}")
        return 0
    if a.cmd == "check-public":
        text = open(a.archived, encoding="utf-8", errors="replace").read() if a.archived else None
        good, t, why = check_public(FROZEN_CHAIN, a.round, utc(a.capture), text, a.h3a_hash)
        print(f"round {a.round} time {iso(t)}; capture {iso(utc(a.capture))}: "
              f"{'OK, public before the round' if good else 'NOT accepted (' + why + '): see rule 4.3.4'}")
        return 0 if good else 1
    if a.cmd == "selftest":
        return selftest(a.tmp)
    return 2


if __name__ == "__main__":
    sys.exit(main())
