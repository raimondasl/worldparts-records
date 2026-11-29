"""H3b: the E4 and E2 k lists, drawn from H3b's own drand round by the H3a rules (PREREG-H3A 4.3-4.8).

Standard library only. No network. The H3a script ``../h3a/klists.py`` is loaded by path, and only after the SHA-256
of its bytes equals the value pinned below (its line in FREEZE-H3A.sha256); the bytes that were hashed are the bytes
that run. Its chain, round rule, beacon checks, master seed and rank key are used unchanged (H3a 4.8: "the same
derivation with purposes E4 and E2 and strata fixed in H3b"). This file adds only the purposes, the strata and their
frames, all set in one constants block, and the layout of KLISTS-H3B.json.

Subcommands:

    tr           --pr-opened 2026-10-25T23:30:00Z      T_R' by rule 4.3.2 (klists.py tr)
    round        --at 2026-10-26T12:00:00Z             the round a UTC time fixes (klists.py round)
    frames                                             the frames of the constants block: block names, residues,
                                                       sizes and the frames record's digest; no k and no block bounds
    derive       --round R --beacon F1 --beacon-url U1 --beacon-fetched T1 --beacon F2 --beacon-url U2
                 --beacon-fetched T2 --out KLISTS-H3B.json
                 the beacon checks of klists.py (two hosts, one round, signature and randomness agree, randomness =
                 SHA-256 of the signature), then every H3b list
    verify       --klists KLISTS-H3B.json --beacon F1 --beacon F2
                 re-derives from the saved beacons and the sources recorded in the file; the bytes must be identical
    check-public --round R --capture 20261025231502 [--archived FILE --h3b-hash HEX]
                 the H3b record was public (a web-archive capture showing the H3b hash and R) before round R's time
    selftest     [--tmp DIR]

The lists. Each is the eligible k of its frame sorted by the H3a key SHA-256(master || "<purpose>" 0x00 "<stratum>"
0x00 "<k in decimal>") (H3a 4.5.3); a sample of size n is the first n, and a longer one continues the same order.

    purpose  stratum    frame (draft values of the constants block)
    E4       F3/G-ind   F3/G-ind, k in the E4 block (3000-3999) with k mod 8 in {0, 2, 3, 6}: 500 k (work plan E4a)
    E2       M1         F3/G-ind, k in the E2 block (4000-4999) with k mod 8 in {2, 6}: 250 k (work plan E2a)
    E2       M8         optional (OD15). "stations": its own stratum, k mod 8 = 0, 125 k; "M1": M8 takes the M1 list
                        (the same DOL trains), so no list of its own; "off": no M8 list in H3b. Set to "off": M8 is
                        dropped (the owner, 2026-10-22; there is no stage 2)

The admission walks (which k of an order are supported, admitted or replaced) are not here: they read plant fields
and screens, and belong to the E4 scope tool and the E2 runner. This file only fixes the orders.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))

# the H3a script and its hash in the H3a freeze manifest (FREEZE-H3A.sha256, label paper/h3a/klists.py; H3a hash
# 821395d6...1f15, freeze commit 57c1547). The file is never edited after the freeze, so the pin never changes.
H3A_KLISTS = os.path.normpath(os.path.join(HERE, os.pardir, "h3a", "klists.py"))
H3A_KLISTS_SHA256 = "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc"


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def load_h3a(path: str = H3A_KLISTS, want: str = H3A_KLISTS_SHA256) -> types.ModuleType:
    """klists.py as a module, from the very bytes whose SHA-256 was checked (no second read of the file)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise ValueError(f"{path}: SHA-256 {got} is not the pinned H3a value {want}; nothing is derived")
    mod = types.ModuleType("h3a_klists")
    mod.__file__ = path
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


K = load_h3a()

# ===================================================================== H3b constants (drafts; final at the H3b freeze)
# Every value here is a draft from the H3b work plan (E2a, E4a; owner decisions OD15, OD19). The H3b freeze fixes
# them and records this file's SHA-256 and KAT_DIGEST below. A change after the freeze is a dated amendment, made
# before H3b's round (rule 4.3), never after its randomness is known.
LAYOUT = "worldparts-h3b-klists-v1"  # the output file's layout; the derivation itself is H3a's (K.DERIVATION)
E4_PURPOSE = "E4"  # H3a 4.8: the purposes are exactly "E4" and "E2"
E2_PURPOSE = "E2"
E4_BLOCK = "E4"  # names of rows of K.BLOCKS (3000-3999 and 4000-4999); the bounds come from the frozen H3a file
E2_BLOCK = "E2"
# E4a: F3/G-ind, HEAD, the AV-min in-scope templates (j0 single station, j2 single train, j3 double station, j6
# no-fault train); supported plant types and the precondition's kept types are applied by the scope tool, not here
E4_STRATA = {"F3/G-ind": dict(cell="F3/G-ind", residues=(0, 2, 3, 6))}
# E2a: M1 (and M1b, which shares M1's draws and twins) on the F3/G-ind train templates; the walk keeps the first
# clean attempt of each k in this order until 6 DOL trains are admitted (OD19)
E2_STRATA = {"M1": dict(cell="F3/G-ind", residues=(2, 6)),
             "M8": dict(cell="F3/G-ind", residues=(0,))}  # used only when M8_FRAME == "stations"
E2_OPTIONAL = ("M8",)
M8_FRAME = "off"  # "stations" | "M1" | "off" (OD15); "off" because M8 is dropped (the owner, 2026-10-22)
M8_FRAMES = ("stations", "M1", "off")

# known answers, recorded when this file was written (2026-10-17): KAT_FIXED is the digest of derive() for
# K._fake_beacon(1, 1234) under TEST_FRAMES (it moves only when the derivation or the output layout moves);
# KAT_DIGEST is the same under the constants block above and must be re-recorded whenever a constant changes
# (re-recorded on 2026-10-22, when M8_FRAME was set to "off")
TEST_FRAMES = dict(e4={"T4": dict(cell="F3/G-ind", residues=(1, 5))},
                   e2={"T2a": dict(cell="F2/G-ind", residues=(3,)), "T2b": dict(cell="F3/G-epa", residues=(7,))},
                   m8_frame="off")
KAT_FIXED = "28c2ac5b763fdc104a2147e38eee4e4798f389b2805821cd2b6fa4b5e03e1f7f"
KAT_DIGEST = "c5901759b6e71a677aee5ac660d4588ff80d10922a3ec8fda0a9ff724bf5e201"


def current_frames() -> dict:
    return dict(e4=E4_STRATA, e2=E2_STRATA, m8_frame=M8_FRAME)


# ---------------------------------------------------------------------------------------------- frames


def block(name: str) -> dict:
    b = [x for x in K.BLOCKS if x["name"] == name]
    if len(b) != 1:
        raise ValueError(f"no single block named {name} in klists.BLOCKS")
    return b[0]


def frame_ks(cell: str, residues, blk: dict) -> list:
    n = K.CELL_N[cell]
    return [k for k in range(blk["lo"], blk["hi"] + 1) if k % n in tuple(residues)]


def lists_spec(frames: dict, plan=None) -> list:
    """[(purpose, stratum, cell, residues, block)] for every list derived under these frames, in output order, after
    the checks of section 4.8 and 3.3: purposes exactly E4 and E2, each on its own block (the K.BLOCKS row of the
    same name), frames inside their own reported H3b block, own strata of one purpose disjoint in (cell, k), no used
    development k (none can be: both blocks lie below the development blocks). plan, [(purpose, block name)], is
    the constants block's pairing unless a self-test passes another."""
    plan = ((E4_PURPOSE, E4_BLOCK), (E2_PURPOSE, E2_BLOCK)) if plan is None else tuple(plan)
    if tuple(p for p, _ in plan) != ("E4", "E2"):
        raise ValueError(f"purposes {[p for p, _ in plan]} are not exactly E4 and E2 (H3a 4.8)")
    for p, bname in plan:
        if bname != p:
            raise ValueError(f"purpose {p} on block {bname}: each purpose has its own block (H3a 3.3.3)")
    m8 = frames["m8_frame"]
    if m8 not in M8_FRAMES:
        raise ValueError(f"m8_frame {m8!r} is not one of {M8_FRAMES}")
    out = []
    for (purpose, bname), strata in zip(plan, (frames["e4"], frames["e2"])):
        blk = block(bname)
        if blk["kind"] != "reported" or blk.get("round") != "H3b":
            raise ValueError(f"block {bname} is not a reported block whose lists come from H3b's round")
        seen = {}
        for s, f in strata.items():
            if purpose == E2_PURPOSE and s in E2_OPTIONAL and m8 != "stations":
                continue
            cell, res = f["cell"], tuple(sorted(set(f["residues"])))
            if cell not in K.CELL_N or not res or any(not 0 <= j < K.CELL_N[cell] for j in res):
                raise ValueError(f"{purpose}/{s}: residues {res} are not templates of {cell}")
            ks = frame_ks(cell, res, blk)
            draws = {(cell, k) for k in ks}  # a draw is (cell, k): one k in two cells is two draws
            clash = draws & set(seen)
            if clash:
                raise ValueError(f"{purpose}/{s} overlaps {purpose}/{seen[min(clash)]}: own strata must be disjoint "
                                 f"(a shared frame takes the other stratum's list, as M8_FRAME 'M1' does)")
            if set(ks) & set(K.DEV_K_USED):
                raise ValueError(f"{purpose}/{s} touches a used development k")
            seen.update(dict.fromkeys(draws, s))
            out.append((purpose, s, cell, res, blk))
    if m8 == "M1" and "M1" not in frames["e2"]:
        raise ValueError("m8_frame 'M1' needs an M1 stratum")
    return out


def frames_record(frames: dict) -> dict:
    """What the output file says about each list's frame (no k): purpose -> stratum -> cell, block, residues, size."""
    rec = {}
    for purpose, s, cell, res, blk in lists_spec(frames):
        rec.setdefault(purpose, {})[s] = dict(cell=cell, block=blk["name"], lo=blk["lo"], hi=blk["hi"],
                                              mod=K.CELL_N[cell], residues=list(res),
                                              n=len(frame_ks(cell, res, blk)))
    if frames["m8_frame"] == "M1":
        rec.setdefault(E2_PURPOSE, {})["M8"] = dict(same_list_as="M1")
    return rec


def frames_shown(rec: dict) -> dict:
    """The frames record as the frames subcommand prints it: block names, residues and sizes, without the block
    bounds (they stay in the file's frames record and its digest)."""
    return {p: {s: {x: v for x, v in f.items() if x not in ("lo", "hi")} for s, f in d.items()} for p, d in rec.items()}


# ------------------------------------------------------------------------------------------------ the derivation


def derive(beacon: dict, rnd: int, chain: str = None, sources=(), frames: dict = None) -> dict:
    chain = K.FROZEN_CHAIN if chain is None else chain
    if chain != K.FROZEN_CHAIN:
        raise ValueError(f"chain {chain} is not the frozen chain {K.FROZEN_CHAIN} (a change is an amendment, 4.2)")
    frames = current_frames() if frames is None else frames
    seed = K.beacon_seed(beacon, chain, rnd)
    master = K.master_seed(chain, rnd, seed)
    lists = {}
    for purpose, s, cell, res, blk in lists_spec(frames):
        lists.setdefault(purpose, {})[s] = K.ranked(master, purpose, s, frame_ks(cell, res, blk))
    out = dict(layout=LAYOUT, derivation=K.DERIVATION, h3a_klists_sha256=H3A_KLISTS_SHA256, chain=chain,
               chain_hash=K.CHAINS[chain]["hash"], round=int(rnd), round_time_utc=K.iso(K.round_time(chain, int(rnd))),
               randomness=seed.hex(), master=master.hex(), beacon_sources=[dict(s) for s in sources],
               m8_frame=frames["m8_frame"], frames=frames_record(frames), lists=lists,
               sizes={p: {s: len(v) for s, v in d.items()} for p, d in lists.items()})
    out["digest"] = hashlib.sha256(K.canonical(out)).hexdigest()
    return out


def verify_klists(kl_bytes: bytes, beacons: list, frames: dict = None) -> list:
    """Re-derive from the saved beacon files [(raw bytes, dict)] and the sources the file records; return the
    differences (empty when the file is byte for byte what this script writes under its constants)."""
    errs = []
    kl = json.loads(kl_bytes.decode("ascii"))
    srcs = kl.get("beacon_sources") or []
    if len(beacons) != len(srcs):
        return [f"{len(beacons)} beacon files given, the file records {len(srcs)} sources"]
    for (raw, _), s in zip(beacons, srcs):
        if K.sha_bytes(raw) != s.get("sha256"):
            errs.append(f"beacon file differs from the one recorded for {s.get('url')}")
    try:
        K.check_sources([b for _, b in beacons], [s.get("url", "") for s in srcs], kl["round"], kl.get("chain"))
        again = derive(beacons[0][1], kl["round"], kl.get("chain"), srcs, frames)
    except (ValueError, KeyError) as e:
        errs.append(str(e))
        return errs
    if K.file_bytes(again) != kl_bytes:
        errs.append("the k-list file is not what this script derives for this beacon under its constants "
                    "(hand-edited, or other frames?)")
    return errs


def check_public(rnd: int, capture: int, archived_text=None, h3b_hash=None):
    """Rule 4.3.3 for H3b's own round: a capture before round R's time whose content shows the H3b hash and R."""
    return K.check_public(K.FROZEN_CHAIN, rnd, capture, archived_text, h3b_hash)


# ----------------------------------------------------------------------------------------------------- selftest


def _dispersion(master_of, purpose, stratum, ks, n_first, trials=300):
    """Selection-frequency dispersion of the first n_first of a frame over fake rounds (H3a 4.7.6's statistic)."""
    counts = dict.fromkeys(ks, 0)
    for i in range(trials):
        for k in K.ranked(master_of(i), purpose, stratum, ks)[:n_first]:
            counts[k] += 1
    p = n_first / len(ks)
    e = trials * p
    return sum((c - e) ** 2 / (e * (1 - p)) for c in counts.values())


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

    base = tmp or tempfile.mkdtemp(prefix="klists-h3b-selftest-")
    os.makedirs(base, exist_ok=True)

    # 1. the pin: the module ran from the pinned bytes; any other bytes are refused before anything runs
    ok(hashlib.sha256(read_bytes(H3A_KLISTS)).hexdigest() == H3A_KLISTS_SHA256, "klists.py pin")
    ok(K.DERIVATION == "worldparts-h3a-klists-v2" and K.FROZEN_CHAIN == "quicknet", "H3a derivation and chain")
    bad = os.path.join(base, "klists-edited.py")
    with open(H3A_KLISTS, "rb") as fh, open(bad, "wb") as out:
        out.write(fh.read() + b"\n# edited\n")
    refuses(lambda: load_h3a(bad), "a klists.py whose bytes differ from the pinned ones")

    # 2. frames: sizes, blocks, residues, purposes, disjoint own strata, the M8 options
    fr = current_frames()
    spec = lists_spec(fr)
    names = [(p, s) for p, s, *_ in spec]
    ok({p for p, _ in names} == {"E4", "E2"} and all(p in ("E4", "E2") for p, _ in names), "purposes exactly E4, E2")
    ok(not {p for p, _ in names} & {"E3-X", "E3-sub"}, "no H3a purpose reused")
    for p, s, cell, res, blk in spec:
        ks = frame_ks(cell, res, blk)
        ok(all(blk["lo"] <= k <= blk["hi"] and k % K.CELL_N[cell] in res for k in ks), f"{p}/{s} membership")
        ok(K.block_of(ks[0])["name"] == blk["name"] == {"E4": "E4", "E2": "E2"}[p], f"{p}/{s} block")
        ok(not set(ks) & set(K.DEV_K_USED) and max(ks) < 10000, f"{p}/{s}: no development k")
    # the sizes the constants imply, counted by arithmetic on each purpose's own block (not by frame_ks); whatever
    # the constants say, the lists must have exactly these sizes
    def n_mod(blk, n, r):
        return (blk["hi"] - r) // n - (blk["lo"] - 1 - r) // n

    implied = {(p, s): sum(n_mod(block(p), K.CELL_N[f["cell"]], r) for r in set(f["residues"]))
               for p, strata in (("E4", E4_STRATA), ("E2", E2_STRATA)) for s, f in strata.items()
               if not (p == "E2" and s in E2_OPTIONAL and M8_FRAME != "stations")}
    sizes = {(p, s): len(frame_ks(c, r, b)) for p, s, c, r, b in spec}
    ok(sizes == implied, f"frame sizes {sizes} are not the {implied} the constants imply")
    refuses(lambda: lists_spec(fr, plan=(("E4", "E4"), ("E2", "E4"))), "E2 on the E4 block")
    refuses(lambda: lists_spec(fr, plan=(("E4", "E4"), ("E3-X", "E3"))), "a purpose other than E4 and E2")
    refuses(lambda: lists_spec(fr, plan=(("E2", "E2"), ("E4", "E4"))), "the purposes out of their order")
    ok(lists_spec(fr, plan=(("E4", "E4"), ("E2", "E2"))) == spec, "the constants block's pairing")
    alias = dict(fr, m8_frame="M1")
    ok([s for p, s, *_ in lists_spec(alias) if p == "E2"] == ["M1"] and frames_record(alias)["E2"]["M8"] ==
       dict(same_list_as="M1"), "M8 'M1': no list of its own, recorded as M1's")
    ok([s for p, s, *_ in lists_spec(dict(fr, m8_frame="off")) if p == "E2"] == ["M1"], "M8 'off': no M8 list")
    shown = frames_shown(frames_record(fr))
    ok(all(not {"lo", "hi"} & set(f) and ("block" in f or "same_list_as" in f) for d in shown.values()
           for f in d.values()),
       "the frames subcommand prints no block bounds")
    refuses(lambda: lists_spec(dict(fr, m8_frame="trains")), "an unknown M8 frame option")
    # these frames are set here, not taken from the constants block, so the checks hold whatever its drafts say
    trains = dict(cell="F3/G-ind", residues=(2, 6))
    refuses(lambda: lists_spec(dict(fr, m8_frame="stations", e2={"M1": trains, "M8": dict(trains, residues=(6,))})),
            "own strata of one purpose that overlap")
    two = lists_spec(dict(fr, m8_frame="stations", e2={"M1": trains, "M8": dict(cell="F3/G-epa", residues=(2,))}))
    ok([s for p, s, *_ in two if p == "E2"] == ["M1", "M8"], "one k in two cells is two draws, not an overlap")
    refuses(lambda: lists_spec(dict(fr, e4={"x": dict(cell="F3/G-ind", residues=(8,))})), "a residue >= n")
    refuses(lambda: lists_spec(dict(fr, e4={"x": dict(cell="F9/G-ind", residues=(0,))})), "an unknown cell")
    ok(len(frame_ks("F3/G-ind", (0, 2, 3, 6), block("E4"))) == 500, "E4 frame 500 k")

    # 3. derive: deterministic, H3a's own key and master, permutations, purposes and strata separated
    b = K._fake_beacon(1, 1234)
    d1 = derive(b, 1234)
    ok(d1["digest"] == derive(b, 1234)["digest"], "derive is deterministic")
    d2 = derive(K._fake_beacon(2, 1234), 1234)
    ok(d1["lists"] != d2["lists"], "a different beacon gives different lists")
    m = bytes.fromhex(d1["master"])
    ok(m == K.master_seed("quicknet", 1234, K.beacon_seed(b, "quicknet", 1234)), "master is H3a's")
    ok(d1["derivation"] == K.DERIVATION and d1["h3a_klists_sha256"] == H3A_KLISTS_SHA256, "derivation id is H3a's")
    for p, s, cell, res, blk in spec:
        ks = frame_ks(cell, res, blk)
        got = d1["lists"][p][s]
        ok(sorted(got) == ks and len(set(got)) == len(ks), f"{p}/{s} is a permutation of its frame")
        ok(got == sorted(ks, key=lambda k: (K.rank_key(m, p, s, k), k)), f"{p}/{s} sorted by H3a's rank key")
    j2 = frame_ks("F3/G-ind", (2,), block("E4"))
    ok(K.ranked(m, "E4", "F3/G-ind", j2) != K.ranked(m, "E3-sub", "F3/G-ind", j2), "purpose separation (E4, E3-sub)")
    ok(K.ranked(m, "E2", "M1", j2) != K.ranked(m, "E2", "M8", j2), "stratum separation (M1, M8)")
    ok(K.ranked(m, "E4", "F3/G-ind", j2) != K.ranked(m, "E2", "F3/G-ind", j2), "purpose separation (E4, E2)")
    refuses(lambda: derive(b, 1234, chain="default"), "a chain other than the frozen one")
    refuses(lambda: derive(dict(b, round=1235), 1234), "a beacon of another round")
    refuses(lambda: derive(dict(b, randomness="00" * 32), 1234), "randomness that is not SHA-256 of the signature")
    ok(d1["sizes"] == {p: {s: len(v) for s, v in dd.items()} for p, dd in d1["lists"].items()}, "sizes recorded")
    ok(d1["frames"] == frames_record(fr) and d1["m8_frame"] == M8_FRAME, "frames recorded")

    # 4. the beacon rules of klists.py, as H3b uses them
    urls = K._fake_urls(1234)
    K.check_sources([b, dict(b)], urls, 1234)
    refuses(lambda: K.check_sources([b], urls[:1], 1234), "one source only")
    refuses(lambda: K.check_sources([b, K._fake_beacon(2, 1234)], urls, 1234), "endpoints disagree")
    refuses(lambda: K.check_sources([b, b], [urls[0], urls[0]], 1234), "same host twice")

    # 5. rounds and T_R': the arithmetic of H3a's example, moved six days
    ok(K.round_at_or_after("quicknet", K.utc("2026-10-26T12:00:00Z")) == 33231412 + 6 * 86400 // 3,
       "round at 2026-10-26T12:00Z")
    ok(K.iso(K.t_r_rule(K.utc("2026-10-25T23:30:00Z"))) == "2026-10-26T12:00:00Z", "T_R': PR Sun 19:30 EDT -> 12:00Z")
    ok(K.iso(K.t_r_rule(K.utc("2026-10-25T12:00:00Z"))) == "2026-10-26T00:00:00Z", "T_R': PR Sun 08:00 EDT -> 00:00Z")
    r6 = K.round_at_or_after("quicknet", K.utc("2026-10-26T12:00:00Z"))
    rt = K.round_time("quicknet", r6)
    h = "cd" * 32
    ok(check_public(r6, rt - 60, f"H3b hash {h}, round {r6}", h)[0], "check-public: capture shows both")
    ok(not check_public(r6, rt, f"H3b hash {h}, round {r6}", h)[0], "check-public: a capture at the round's time")
    ok(not check_public(r6, rt - 60, f"round {r6}", h)[0], "check-public: no H3b hash")

    # 6. uniformity of the first n of each draft frame over 300 fake rounds (H3a 4.7.6's statistic and band rule:
    #    accepted if it lies between df - 4.5 sd and df + 5 sd, sd = sqrt(2 df))
    def mof(i):
        return K.master_seed("quicknet", 7000 + i, hashlib.sha256(f"h3b-u{i}".encode()).digest())

    chis = {}
    for (p, s, n_first) in (("E4", "F3/G-ind", 100), ("E2", "M1", 25)):
        ks = [x for x in spec if x[0] == p and x[1] == s]
        if not ks:
            continue
        _, _, cell, res, blk = ks[0]
        fk = frame_ks(cell, res, blk)
        chi = _dispersion(mof, p, s, fk, n_first)
        df = len(fk) - 1
        chis[f"{p}/{s}"] = round(chi)
        ok(df - 4.5 * (2 * df) ** 0.5 < chi < df + 5 * (2 * df) ** 0.5,
           f"{p}/{s}: selection frequencies not as uniform sampling gives: {chi:.0f} on {df} df")

    # 7. verify: byte-identical; a hand edit, a reorder with a new digest, another beacon file, other frames refused
    raws = [K.file_bytes(b), K.file_bytes(dict(b))]
    srcs = [dict(url=u, fetched_utc="2026-10-26T12:00:10Z", sha256=K.sha_bytes(r)) for u, r in zip(urls, raws)]
    kl = derive(b, 1234, sources=srcs)
    kb = K.file_bytes(kl)
    beac = [(r, json.loads(r)) for r in raws]
    ok(verify_klists(kb, beac) == [], f"verify clean: {verify_klists(kb, beac)}")
    t = json.loads(kb)
    m1 = t["lists"]["E2"]["M1"]
    m1[0], m1[1] = m1[1], m1[0]
    ok(verify_klists(K.file_bytes(t), beac) != [], "verify refuses a hand-edited order under the old digest")
    t["digest"] = hashlib.sha256(K.canonical({k: v for k, v in t.items() if k != "digest"})).hexdigest()
    ok(verify_klists(K.file_bytes(t), beac) != [], "verify refuses a reordered list even with a recomputed digest")
    ok(verify_klists(kb, [beac[0], (K.file_bytes(dict(b, extra=1)), beac[1][1])]) != [],
       "verify refuses a beacon file other than the one recorded")
    ofr = dict(fr, m8_frame="off" if M8_FRAME != "off" else "stations")
    other = K.file_bytes(derive(b, 1234, sources=srcs, frames=ofr))
    ok(verify_klists(other, beac) != [] and verify_klists(other, beac, ofr) == [],
       "verify refuses a file derived under other frames (and accepts it under those frames)")
    ok(verify_klists(kb, beac[:1]) != [], "verify refuses one beacon file for two sources")

    # 8. known answers
    kat_fixed = derive(b, 1234, frames=TEST_FRAMES)["digest"]
    ok(kat_fixed == KAT_FIXED, f"known-answer digest under TEST_FRAMES changed: {kat_fixed}")
    ok(d1["digest"] == KAT_DIGEST, f"known-answer digest under the constants block changed (re-record it when a "
       f"constant changes): {d1['digest']}")

    if fails:
        print(f"klists_h3b selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"klists_h3b selftest: OK (8 groups; klists.py pin {H3A_KLISTS_SHA256[:12]}; M8 frame {M8_FRAME}; "
          f"sizes {', '.join(f'{p}/{s} {n}' for (p, s), n in sizes.items())}; uniformity {chis}; "
          f"KAT {KAT_FIXED[:12]} fixed, {d1['digest'][:12]} constants)")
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
    sp.add_parser("frames")
    a = sp.add_parser("derive")
    a.add_argument("--round", type=int, required=True)
    a.add_argument("--beacon", action="append", required=True)
    a.add_argument("--beacon-url", action="append", required=True)
    a.add_argument("--beacon-fetched", action="append", required=True, help="UTC time each file was fetched")
    a.add_argument("--out", required=True)
    a = sp.add_parser("verify")
    a.add_argument("--klists", required=True)
    a.add_argument("--beacon", action="append", required=True)
    a = sp.add_parser("check-public")
    a.add_argument("--round", type=int, required=True)
    a.add_argument("--capture", required=True, help="the capture's 14-digit Wayback stamp (UTC)")
    a.add_argument("--archived", default=None, help="the archived content, saved from the capture")
    a.add_argument("--h3b-hash", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)

    if a.cmd in ("tr", "round"):
        return K.main([a.cmd, "--pr-opened" if a.cmd == "tr" else "--at", a.pr_opened if a.cmd == "tr" else a.at])
    if a.cmd == "frames":
        rec = frames_record(current_frames())
        print(json.dumps(dict(m8_frame=M8_FRAME, frames=frames_shown(rec), frames_sha256=K.sha_bytes(K.canonical(rec))),
                         indent=1))
        return 0
    if a.cmd == "derive":
        if not (len(a.beacon) == len(a.beacon_url) == len(a.beacon_fetched)):
            raise SystemExit("give --beacon, --beacon-url and --beacon-fetched once per saved response")
        raws = [read_bytes(p) for p in a.beacon]
        beacons = [json.loads(r) for r in raws]
        K.check_sources(beacons, a.beacon_url, a.round)
        srcs = [dict(url=u, fetched_utc=K.iso(K.utc(f)), sha256=K.sha_bytes(r))
                for u, f, r in zip(a.beacon_url, a.beacon_fetched, raws)]
        out = derive(beacons[0], a.round, K.FROZEN_CHAIN, srcs)
        data = K.file_bytes(out)
        _write_new(a.out, data)
        print(f"round {out['round']} ({out['round_time_utc']}); lists {out['sizes']}; digest {out['digest']}; "
              f"file SHA-256 {K.sha_bytes(data)}")
        return 0
    if a.cmd == "verify":
        kb = read_bytes(a.klists)
        raws = [read_bytes(p) for p in a.beacon]
        errs = verify_klists(kb, [(r, json.loads(r)) for r in raws])
        print("klists_h3b verify: " + ("OK, byte-identical to the frozen derivation" if not errs else "DIFFERS"))
        for e in errs:
            print("  -", e)
        return 0 if not errs else 1
    if a.cmd == "check-public":
        text = read_bytes(a.archived).decode("utf-8", errors="replace") if a.archived else None
        good, t, why = check_public(a.round, K.utc(a.capture), text, a.h3b_hash)
        print(f"round {a.round} time {K.iso(t)}; capture {K.iso(K.utc(a.capture))}: "
              f"{'OK, public before the round' if good else 'NOT accepted (' + why + '): see rule 4.3.4'}")
        return 0 if good else 1
    if a.cmd == "selftest":
        return selftest(a.tmp)
    return 2


if __name__ == "__main__":
    sys.exit(main())
