"""The forward model of one bundle: parameters -> predicted readings of the logged tags (hydraulic block).

``TrainWorld`` and ``StationWorld`` drive opsim's ``simulate_train`` / ``simulate_station`` with parameters parsed
from the bundle and nuisances inside the declared boxes (families.json). Predicted readings follow the instrument
list: gauge pressure at the mounting elevation, levels above their zero, flows in m3/h, power in kW (motor input for
DOL, drive input for VFD), valve travel in %.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import replace

import numpy as np

from opsim.hydraulics import positioner_play
from opsim.pump import AsBuilt, wear_deficit_pp
from opsim.pumpunit import UnitCondition
from opsim.station import StationCondition, StationDrivers, simulate_station
from opsim.train import TrainCondition, TrainDrivers, simulate_train
from opsim.water import G, viscosity

from ..errors import NotRepresentable
from ..fit.noise import L_CMD, READING_KIND_SET, centred_median, frozen_command_runs, runs_of_repeats
from .build import build_station, build_train
from .drivers import W_LEVEL, W_SLOW, W_TURB, smooth_driver
from .faults import SENSOR, FaultInst
from .nuisance import (
    AB_NAMES,
    Param,
    asbuilt_box,
    basis_of,
    guarantee,
    iso_violation,
    monotone_margin,
    p2_max,
    row_of,
    setting_family,
    slip_box,
    slip_free,
)
from .stationbatch import simulate_station_batch

PEN_W = 100.0  # soft ISO 9906 2B penalty: cost 1e4 x violation^2
# Simulations kept per world for exact repeats (a speed-up that cannot change the output). 32 covers the repeats
# the search makes: a fit's last point is re-evaluated after at most one fresh Jacobian (n + 1 <= 27 simulations).
# One entry holds every signal of one solve, about 1-2 MB on a 2-day record.
SIM_MEMO = 32
PEN_MEMO = 256  # ISO-penalty values kept per world (one float each)


class Obs:
    """One logged observation tag of the hydraulic block."""

    def __init__(self, ins, signal, y, valid, noise, seg, setting, fam):
        self.tag = ins.tag
        self.ins = ins
        self.kind = ins.kind
        self.signal = signal
        self.y = y
        self.valid = valid
        self.noise = noise
        self.seg = seg
        self.nseg = int(seg.max()) + 1
        ref = centred_median(np.where(valid, y, np.nan))
        ref = np.where(np.isfinite(ref), ref, y)
        self.sig = noise.sigma_rows(ref) if noise.relative else np.full(y.size, max(noise.sigma, noise.floor))
        self.sig_extra2 = np.zeros(y.size)
        if ins.acc_basis == "exact":
            self.bias, self.hw = None, 0.0
        elif ins.acc_basis == "reading":
            self.bias = "gain"
            self.hw = (fam["bias"]["half_width"][self.kind][0] if setting == "narrow" else ins.acc_value) / 100.0
        else:
            self.bias = "offset"
            if setting == "narrow":
                v, unit = fam["bias"]["half_width"][self.kind]
                self.hw = v / 100.0 * ins.span if "span" in unit else (v / 100.0 * ins.i_new if "new" in unit else v)
            else:
                self.hw = float(ins.stated_abs())
        self.sensor_fault = None
        if self.kind == "pressure":
            self.sensor_fault = "pressure_sensor_fault"
            self.acc = float(ins.stated_abs())
        elif self.kind == "flow":
            self.sensor_fault = "flow_sensor_fault"
            self.acc = ins.acc_value

    def sigma(self, idx):
        return np.sqrt(self.sig[idx] ** 2 + self.sig_extra2[idx])


def deadband_hold(x, db):
    """Exception-deadband compression of a series: a value is stored when it differs from the last stored value by
    more than db; the stored value is held."""
    x = np.asarray(x, float)
    out = np.empty_like(x)
    last = x[0]
    for k in range(x.size):
        v = x[k]
        if abs(v - last) > db:
            last = v
        out[k] = last
    return out


def reconstruct_command(y, db):
    """A drive frequency command logged through the historian's exception deadband (plant.md: a value is stored when
    it moves by more than 0.1 % of span; minutes are averages of the stored signal). The stored value changes when
    the command has moved by one deadband db since the last stored value. Reconstruction: linear interpolation
    between the change rows (knots), plus the residual lag of a minute average of the held signal, db / (2 M) in the
    direction of motion, M the rows between the enclosing knots (a deadband-crossing reconstruction)."""
    y = np.asarray(y, float)
    n = y.size
    ch = np.flatnonzero(np.abs(np.diff(y)) > 1e-12) + 1
    knots = np.unique(np.concatenate([[0], ch, [n - 1]]))
    f = np.interp(np.arange(n), knots, y[knots])
    if knots.size >= 2:
        seg = np.clip(np.searchsorted(knots, np.arange(n), side="right") - 1, 0, knots.size - 2)
        ka, kb = knots[seg], knots[seg + 1]
        M = np.maximum(kb - ka, 1)
        d = np.sign(y[kb] - y[ka])
        f = f + d * db / (2.0 * M)
        # a change larger than two deadbands is a step of the command (an operator change, or a direct-on-line pump
        # starting or stopping beside the drive), not a deadband crossing: hold the stored value until it
        jump = np.abs(y[kb] - y[ka]) > 2.0 * db
        f = np.where(jump, y, f)
    return f


def _gauge(rho, H, z):
    return rho * G * (H - z) / 1e5


def _seg_index(t, times):
    return np.searchsorted(np.asarray(sorted(times), float), t, side="right") if times else np.zeros(t.size, int)


class _Pending:
    """A memo entry whose solve is still to come, inside one simulate_memo_many call."""

    __slots__ = ("i",)

    def __init__(self, i):
        self.i = i


class BaseWorld:
    archetype = ""
    batch_capable = False  # simulate_many solves many parameter sets in one stacked opsim call (stations)
    batch_jacobian = False  # the run's switch (speed-up A; decide.context sets it from the run's speed-ups)

    def __init__(self, b, log, valid, noise, all_bad, setting="wide", driver_bad=None):
        self.b, self.log, self.valid, self.noise = b, log, valid, noise
        self.driver_bad = dict(driver_bad or {})
        self.all_bad = all_bad.copy()
        self.all_bad_base = all_bad.copy()
        self.setting = setting
        self.fam = setting_family(setting)
        self.t = log.t
        self.N = log.N
        self.assumptions = []
        self.rows = {}
        self.cols = {t: j for j, t in enumerate(b.hist.tags)}
        self._sim_memo = OrderedDict()
        self.sim_count = dict(solved=0, reused=0)
        self.batch_count = dict(calls=0, cases=0, stacked=0)  # simulate_many: calls, cases, cases in stacked solves
        self._pen_memo = OrderedDict()

    # --- helpers -----------------------------------------------------------------------------------------------
    def _tagcol(self, tag):
        return self.b.hist.values[:, self.cols[tag]]

    def _validcol(self, tag):
        return self.valid[:, self.cols[tag]] & ~self.all_bad

    def tags_by(self, kind, location=None):
        out = []
        for i in self.b.instruments:
            if i.kind == kind and (location is None or i.location == location):
                out.append(i)
        return out

    def _driver(self, ins, window):
        y = self._tagcol(ins.tag)
        return smooth_driver(y, self.valid[:, self.cols[ins.tag]], window)

    def make_obs(self, mapping):
        obs = []
        for ins, signal in mapping:
            v = self._validcol(ins.tag) & self.flow_rows
            seg = _seg_index(self.t, self.log.recal.get(ins.tag, ()))
            o = Obs(ins, signal, self._tagcol(ins.tag), v, self.noise[ins.tag], seg, self.setting, self.fam)
            obs.append(o)
        return obs

    def set_rows(self, mode, sim_rows):
        """sim_rows: the grid rows simulated in this mode; per tag, positions into sim_rows of valid observations."""
        sim_rows = np.asarray(sim_rows, int)
        pos = {}
        for o in self.obs:
            m = o.valid[sim_rows]
            pos[o.tag] = np.flatnonzero(m)
        self.rows[mode] = dict(sim=sim_rows, pos=pos, n=int(sum(p.size for p in pos.values())))

    def obs_data(self, mode, tag):
        r = self.rows[mode]
        o = self.obs_by[tag]
        g = r["sim"][r["pos"][tag]]
        return g, o.y[g], o.sigma(g), o.seg[g]

    @property
    def obs_by(self):
        return {o.tag: o for o in self.obs}

    def nuisance_box(self, key):
        v = self.fam[key]
        return float(v[0]), float(v[1])

    def ab_params(self, unit, cat_model):
        box = asbuilt_box(self.setting, p2_max(cat_model))
        out = []
        for k in AB_NAMES:
            lo, hi = box[k]
            out.append(Param(f"ab_{k}@{unit}", lo, hi, 1.0 if k[0] == "f" else 0.0,
                             self.fam["asbuilt"]["label"]))
        return out

    def bias_param(self, ins, name):
        if self.setting == "narrow":
            v, _ = self.fam["bias"]["half_width"][ins.kind]
        else:
            v = float(ins.stated_abs())
        return Param(name, -v, v, 0.0, "input bias of a driver tag")

    def pump_models(self, p):
        """{unit: as-built PumpModel} at parameters p."""
        out = {}
        for u, cm in self.cat_models.items():
            if f"ab_f_q@{u}" in p:
                ab = AsBuilt(**{k: p[f"ab_{k}@{u}"] for k in AB_NAMES})
                out[u] = cm.with_asbuilt(ab)
            else:
                out[u] = cm
        return out

    def penalty(self, p):
        """Soft ISO 9906 2B penalty entries, one per pump with as-built parameters. A value depends on that pump's
        five as-built parameters only, so it is kept (PEN_MEMO values, keyed by the pump and the bits of the five) and
        reused by the Jacobian columns and steps that leave them unchanged; a miss computes it exactly as before."""
        res = []
        models = None
        for u in self.cat_models:
            if f"ab_f_q@{u}" not in p:
                continue
            key = (u, np.array([p[f"ab_{k}@{u}"] for k in AB_NAMES], dtype=float).tobytes())
            v = self._pen_memo.get(key)
            if v is None:
                if models is None:
                    models = self.pump_models(p)
                q, h, e = self.guar[u]
                v = PEN_W * iso_violation(models[u], q, h, e, self.p2[u])
                self._pen_memo[key] = v
                while len(self._pen_memo) > PEN_MEMO:
                    self._pen_memo.popitem(last=False)
            else:
                self._pen_memo.move_to_end(key)
            res.append(v)
        return np.array(res, float)

    # --- exact repeats ---------------------------------------------------------------------------------------------
    def sim_state(self):
        """World-held inputs of ``simulate`` that can change during a run, as bytes (none on a train)."""
        return b""

    def _memo_key(self, p, hyp, mode):
        names = tuple(sorted(p))
        return (hyp.physical, names, np.array([p[k] for k in names], dtype=float).tobytes(),
                np.asarray(self.rows[mode]["sim"]).tobytes(), self.sim_state())

    def simulate_memo(self, p, hyp, mode):
        """``simulate(p, hyp, mode)``, reusing a recent solve whose inputs are exactly the same: the hypothesis's
        physical faults (a sensor fault does not enter the simulation), the bits of every parameter (-0.0 and 0.0 stay
        apart), the simulated rows and the world-held inputs that can change (``sim_state``). The same SimResult
        object is returned, so everything computed from it is bit-identical to a fresh solve (opsim keeps no state
        between calls, and nothing downstream writes into a SimResult). Readings are recomputed by the caller, so new
        observed positions (set_rows) are always followed."""
        try:
            key = self._memo_key(p, hyp, mode)
        except (TypeError, ValueError):  # a parameter that is not a number: no memo
            self.sim_count["solved"] += 1
            return self.simulate(p, hyp, mode)
        res = self._sim_memo.get(key)
        if res is not None:
            self._sim_memo.move_to_end(key)
            self.sim_count["reused"] += 1
            return res
        res = self.simulate(p, hyp, mode)
        self.sim_count["solved"] += 1
        self._sim_memo[key] = res
        while len(self._sim_memo) > SIM_MEMO:
            self._sim_memo.popitem(last=False)
        return res

    def simulate_many(self, ps, hyp, mode):
        """``simulate`` at every parameter set of ``ps``; a set whose solve fails gets its exception in its place.
        One call per set here; StationWorld solves them in one stacked opsim call (bit-identical)."""
        out = []
        for p in ps:
            try:
                out.append(self.simulate(p, hyp, mode))
            except Exception as e:  # noqa: BLE001 - that set's own failure, handled by its caller
                out.append(e)
        return out

    def simulate_memo_many(self, ps, hyp, mode):
        """``simulate_memo`` at every parameter set of ``ps`` in order, the solves done together (simulate_many).

        The memo sees the look-ups, insertions and evictions of one ``simulate_memo`` call per set, in order (a set
        still to be solved holds its place with a placeholder), so the same sets are reused, the same solves are kept
        and the counters move as they would. A set whose solve fails gets its exception in its place and is not kept.
        Two differences, in the counters and the kept solves only, never in a result: a failed set's placeholder may
        have evicted an older solve that one call per set would have kept, and a repeat inside one call of a set whose
        solve failed counts as reused (one call per set would solve it again and fail again)."""
        n = len(ps)
        out = [None] * n
        todo = []
        keys = {}
        for i, p in enumerate(ps):
            try:
                key = self._memo_key(p, hyp, mode)
            except (TypeError, ValueError):  # a parameter that is not a number: no memo
                self.sim_count["solved"] += 1
                todo.append(i)
                keys[i] = None
                continue
            hit = self._sim_memo.get(key)
            if hit is not None:
                self._sim_memo.move_to_end(key)
                self.sim_count["reused"] += 1
                out[i] = hit
                continue
            todo.append(i)
            keys[i] = key
            self._sim_memo[key] = _Pending(i)
            while len(self._sim_memo) > SIM_MEMO:
                self._sim_memo.popitem(last=False)
        try:
            res = self.simulate_many([ps[i] for i in todo], hyp, mode) if todo else []
        except BaseException:
            for i in todo:  # no placeholder may outlive this call
                if keys[i] is not None and isinstance(self._sim_memo.get(keys[i]), _Pending):
                    del self._sim_memo[keys[i]]
            raise
        for i, r in zip(todo, res, strict=True):
            out[i] = r
            key = keys[i]
            if key is None:
                continue
            if isinstance(r, BaseException):
                if isinstance(self._sim_memo.get(key), _Pending):
                    del self._sim_memo[key]
            else:
                self.sim_count["solved"] += 1
                if key in self._sim_memo:
                    self._sim_memo[key] = r  # keeps its place in the order
        return [out[r.i] if isinstance(r, _Pending) else r for r in out]

    # --- H3b (OD1 (b)): the slip leaf and the rows a world presses on ------------------------------------------
    def slip_params(self, units):
        """Row 5b (documented setting only): each running motor's slip factor k_s, the full-load slip a factor of the
        printed one (IEC 60034-1 Table 20). Other settings keep the printed slip (no parameter)."""
        if not slip_free(self.fam):
            return []
        out = []
        for u in units:
            lo, hi = slip_box(self.fam, self.units[u].motor.p_rated)
            out.append(Param(f"ks@{u}", lo, hi, 1.0, self.fam["slip_label"]))
        return out

    def motor_at(self, unit, p):
        """The unit's motor with its slip leaf: n_fl = n_sync(f_nom) - k_s (n_sync(f_nom) - n_fl,print), the
        labeller's slip leaf (labeller-documented/1 row 5b). Without a leaf, or at k_s = 1, the printed motor itself
        (bit-identical to a setting without the leaf)."""
        k = p.get(f"ks@{unit.name}")
        if k is None or k == 1.0:
            return unit.motor
        m = unit.motor
        ns = float(m.n_sync(m.f_nom))
        return replace(m, n_fl=ns - float(k) * (ns - m.n_fl))

    def binding_rows(self, p, tol=1e-6, mono_tol=1e-3):
        """H3b (OD1 (b), framework section 6): the rows whose box a world at parameters p presses on: every free
        nuisance (and the leak exponent) at an end of its box, with the row's basis code (families.json, documented
        setting; '' in a setting without codes), and every as-built pump whose curve is within mono_tol of failing
        'strictly falling' (row 4). A row 'binds' an absence claim when the world sits on its edge: freeing it could
        move the world (fit.censor)."""
        out = []
        boxes = [q for q in self.nuisance() if not q.fixed]
        if "f:leak_beta" in p:
            lo, hi = self.fam["leak_beta"]
            boxes.append(Param("f:leak_beta", float(lo), float(hi), 0.75, self.fam.get("leak_beta_label", "")))
        for q in boxes:
            if q.name not in p:
                continue
            key = row_of(q.name)
            if key is None:
                continue
            v = float(p[q.name])
            e = tol * max(q.hi - q.lo, 1e-12)
            side = "lo" if v <= q.lo + e else ("hi" if v >= q.hi - e else None)
            if side is None:
                continue
            basis = basis_of(self.fam, key)
            if side == "lo":  # a lower edge with a basis of its own: the leak exponent's (G), f_irr's (J; A6 fixes)
                basis = str(self.fam.get(f"{key}_lo_basis", basis))
            out.append(dict(param=q.name, row=key, side=side, value=v, box=[float(q.lo), float(q.hi)], basis=basis))
        models = None
        for u in self.cat_models:
            if f"ab_f_q@{u}" not in p:
                continue
            if models is None:
                models = self.pump_models(p)
            mm = monotone_margin(models[u])
            if mm < mono_tol:
                out.append(dict(param=f"falling curve@{u}", row="asbuilt.monotone", side="edge", value=mm, box=None,
                                basis=str(self.fam.get("asbuilt", {}).get("monotone_basis", ""))))
        return out

    def wear_bounds(self, unit):
        cm = self.cat_models[unit]
        lo, hi = 0.0, 1.0
        for _ in range(40):
            m = 0.5 * (lo + hi)
            if wear_deficit_pp(cm, m) < 30.0:
                lo = m
            else:
                hi = m
        return 1.25 * hi

    def common_fault_param(self, fi: FaultInst, vocab):
        """Natural parameters shared by trains and stations."""
        n = fi.name
        pn = fi.pname()
        if n == "worn_pump":
            return [Param(pn, 0.0, self.wear_bounds(fi.host), 0.0, "w (wear leakage at BEP head)", "fault")]
        if n == "wrong_impeller_or_trim":
            return [Param(pn, 1.0 - vocab[n].hi / 100.0, 1.0, 1.0, "trim ratio", "fault")]
        if n == "pump_running_slow":
            return [Param(pn, 1.0 - vocab[n].hi / 100.0, 1.0, 1.0, "speed ratio", "fault")]
        if n == "blocked_suction_strainer":
            return [Param(pn, 0.0, vocab[n].hi, 0.0, "extra loss at BEP flow, m", "fault")]
        if n == "air_entrainment":
            return [Param(pn, 0.0, vocab[n].hi / 100.0, 0.0, "gas fraction", "fault")]
        if n == "throttled_valve":
            return [Param(pn, 1.0 - vocab[n].hi / 100.0, 1.0, 1.0, "Kv factor", "fault")]
        if n == "pipe_scaling":
            return [Param(pn, 1.0, vocab[n].hi, 1.0, "roughness / stated", "fault")]
        if n == "leak":
            lo, hi = self.fam["leak_beta"]
            return [Param(pn, 0.0, 0.25, 0.0, "leak flow / reference flow at the reference pressure", "fault"),
                    Param("f:leak_beta", float(lo), float(hi), 0.75, "leak exponent", "fault")]
        if n == "reverse_rotation" or n in SENSOR:
            return []
        return None

    def unit_condition(self, p, hyp, unit):
        kw = {}
        for fi in hyp.physical:
            if fi.host != unit:
                continue
            v = p.get(fi.pname())
            if fi.name == "worn_pump":
                kw["w"] = v
            elif fi.name == "wrong_impeller_or_trim":
                kw["trim"] = v
            elif fi.name == "pump_running_slow":
                kw["k_slow"] = v
            elif fi.name == "blocked_suction_strainer":
                u = self.units[unit]
                kw["k_block"] = v * 2.0 * G * u.suction.area ** 2 / u.pump.q_s ** 2
            elif fi.name == "air_entrainment":
                kw["alpha"] = v
            elif fi.name == "reverse_rotation":
                kw["reverse"] = True
            elif fi.name == "check_valve_passing":
                kw["c_cv"] = v
        return UnitCondition(**kw)


# ======================================================================================================== train


class TrainWorld(BaseWorld):
    archetype = "train"

    def __init__(self, b, log, valid, noise, all_bad, setting="wide", driver_bad=None, stride=6):
        super().__init__(b, log, valid, noise, all_bad, setting, driver_bad)
        B = build_train(b)
        self.tr0 = B["tr"]
        self.unit_name = self.tr0.unit.name
        self.cat_models = {self.unit_name: B["cat_model"]}
        self.units = {self.unit_name: self.tr0.unit}
        self.rated = B["rated"]
        self.dp_clean = B["dp_clean"]
        self.lamp_hours0 = B["lamp_hours0"]
        self.guar = {self.unit_name: guarantee(B["cat_model"])}
        self.p2 = {self.unit_name: p2_max(B["cat_model"])}
        self.control = self.tr0.control
        doc = b.doc
        # drivers
        def one(kind, loc):
            x = self.tags_by(kind, loc)
            if len(x) != 1:
                raise NotRepresentable(f"train needs exactly one {kind} tag at {loc!r}")
            return x[0]
        self.i_lt1 = one("level", "source tank")
        self.i_lt2 = one("level", "clearwell")
        self.i_tt = one("temperature", "raw water")
        self.i_at1 = one("turbidity", "raw water, filter inlet")
        self.i_uvt = one("uvt", "UV reactor inlet (analyser)")
        self.lt1 = self._driver(self.i_lt1, W_LEVEL) + self.i_lt1.z_mount
        self.lt2 = self._driver(self.i_lt2, W_LEVEL) + self.i_lt2.z_mount
        self.tt = self._driver(self.i_tt, W_SLOW)
        self.turb = self._driver(self.i_at1, W_TURB)
        self.uvt = self._driver(self.i_uvt, W_SLOW)
        for i in (self.i_lt1, self.i_lt2, self.i_tt, self.i_at1):
            if i.tag in self.driver_bad:
                self.all_bad |= self.driver_bad[i.tag]
        self.on = log.on[0] & log.in_service
        self.flow_rows = self.on.copy()
        if self.control == "fixed":
            if log.u_cmd is None:
                raise NotRepresentable("fixed-control train without a valve command")
            self.y_full = positioner_play(log.u_cmd, doc.valve.deadband)
        elif self.control == "valve_flow":
            if log.q_sp is None:
                raise NotRepresentable("valve-flow train without setpoints")
            self.y_full = None
        else:
            raise NotRepresentable(f"train control {self.control}")
        self.stride = stride if self.control == "fixed" else 1
        # observations
        u = self.unit_name
        loc = {("flow", "pump discharge"): "Q1",
               ("flow", "clearwell inlet, downstream of the intermediate chamber"): "Q2",
               ("dp", f"filter {self.tr0.filt.name} vessel"): "dp",
               ("pressure", f"pump {u} suction"): f"{u}.H_suc", ("pressure", f"pump {u} discharge"): f"{u}.H_dis",
               ("pressure", "upstream of control valve V-1"): "H_vin",
               ("pressure", "downstream of control valve V-1"): "H_vout",
               ("power", f"pump set {u} electrical input"): f"{u}.P_el", ("speed", f"pump {u} shaft"): f"{u}.n",
               ("position", "control valve V-1"): "x_valve",
               ("command", "flow controller output to control valve V-1"): "x_cmd"}
        drivers = {self.i_lt1.tag, self.i_lt2.tag, self.i_tt.tag, self.i_at1.tag, self.i_uvt.tag}
        mapping = []
        self.uv_tag = None
        for i in b.instruments:
            if i.tag in drivers:
                continue
            if i.kind == "uv":
                self.uv_tag = i.tag
                continue
            key = (i.kind, i.location)
            if key not in loc:
                raise NotRepresentable(f"{i.tag}: {i.kind} at {i.location!r} not representable in the train model")
            mapping.append((i, loc[key]))
        if doc.meter != "up":
            raise NotRepresentable("FT-001 downstream of the intermediate chamber (not in build 1)")
        self.obs = self.make_obs(mapping)
        N = self.N
        self.set_rows("search", np.arange(0, N, self.stride))
        self.set_rows("full", np.arange(N))
        self._drv_cache = {}
        self.leak_scale = None
        self.assumptions += [
            "pump runs at the grid frequency 50 Hz (DOL, plant.md); wide setting profiles +-0.5 Hz" if not
            slip_free(self.fam) else "pump runs at the grid frequency 50 Hz (DOL, plant.md); the documented setting "
            "profiles one constant offset in +-0.5 Hz (EN 50160) and the motor's slip factor (IEC 60034-1)",
            "filter starts the record clean (plant.md); M_irr at the record start 0",
            "c_tss x capture held at 1.5e-3 x 0.91 (assumption, families.json 'fixed')",
            "one common roughness factor for all pipes; minor-loss multipliers in two groups (suction side: suction "
            "pipe and strainer; chain: discharge pipe, check valve, pipes 1-5, filter branch, UV inlet)",
            "pipe_scaling acts on pipes 1-4 (code-confirmed reading of 'the main pipes')",
            "lamp hours accrue only while the pump delivers (on and in service)",
        ]
        if self.control == "valve_flow":
            self.assumptions.append("valve-flow controller holds the true flow at the setpoint (opsim's controller); "
                                    "FT-001's realised gain bias or fault appears in its reading only")

    # --- parameters --------------------------------------------------------------------------------------------
    def nuisance(self):
        u = self.unit_name
        P = self.ab_params(u, self.cat_models[u])
        lo, hi = self.nuisance_box("roughness_ratio")
        P.append(Param("rough", lo, hi, 1.0, self.fam["roughness_label"]))
        lo, hi = self.nuisance_box("u_minor")
        P += [Param("u_suc", lo, hi, 1.0, self.fam["u_minor_label"]),
              Param("u_chain", lo, hi, 1.0, self.fam["u_minor_label"])]
        lo, hi = self.nuisance_box("filter_share")
        P.append(Param("share", lo, hi, min(max(0.2, lo), hi), self.fam["filter_share_label"]))
        lo, hi = self.nuisance_box("a_dep")
        P.append(Param("a_dep", lo, hi, 0.5, self.fam["deposit_label"]))
        lo, hi = self.nuisance_box("b_dep")
        P.append(Param("b_dep", lo, hi, min(0.05, hi), self.fam["deposit_label"]))
        if self.log.backwashes > 0:
            lo, hi = self.nuisance_box("f_irr")
            P.append(Param("f_irr", lo, hi, 0.0, self.fam["f_irr_label"]))
        P.append(self.bias_param(self.i_lt1, "b_lt_src"))
        P.append(self.bias_param(self.i_lt2, "b_lt_cw"))
        P.append(self.bias_param(self.i_tt, "b_tt"))
        lo, hi = self.fam["dol_df_hz"]
        P.append(Param("df", float(lo), float(hi), 0.0, self.fam["dol_df_label"]))
        P += self.slip_params([u])
        return P

    def fault_params(self, fi, vocab):
        n = fi.name
        c = self.common_fault_param(fi, vocab)
        if c is not None:
            return c
        if n == "clogged_filter":
            return [Param(fi.pname(), 1.0, 7.0, 1.0, "clean-bed factor on the Kozeny-Carman term", "fault")]
        if n == "low_suction_level":
            return []  # on a train the source level is a logged driver: a derived feature of every world
        if n == "uv_lamp_degraded":
            return []  # UV block
        raise NotRepresentable(f"{n} not representable on a train")

    # --- simulation ----------------------------------------------------------------------------------------------
    def _objects(self, p):
        tr0 = self.tr0
        u0 = tr0.unit
        rf, us, uc = p["rough"], p["u_suc"], p["u_chain"]

        def pipe(x, u):
            return replace(x, roughness=rf * x.roughness_stated, u_minor=u)

        pump = self.pump_models(p)[self.unit_name]
        unit = replace(u0, pump=pump, motor=self.motor_at(u0, p), suction=pipe(u0.suction, us),
                       discharge=pipe(u0.discharge, uc), u_strainer=us, u_check=uc)
        q_r, t_r = self.rated
        sh = p["share"]
        mu_r = float(viscosity(t_r))
        filt = replace(tr0.filt, r_kc=(1.0 - sh) * self.dp_clean / (mu_r * q_r), k_u=sh * self.dp_clean / q_r ** 2,
                       a_dep=p["a_dep"], b_dep=p["b_dep"], f_irr=p.get("f_irr", 0.0), u_branch=uc)
        uv = replace(tr0.uv, u_loss=uc)
        valve = tr0.valve if self.control == "valve_flow" else replace(tr0.valve, deadband=0.0)
        return replace(tr0, unit=unit, pipe1=pipe(tr0.pipe1, uc), filt=filt, pipe2=pipe(tr0.pipe2, uc), uv=uv,
                       pipe3=pipe(tr0.pipe3, uc), pipe4=pipe(tr0.pipe4, uc), pipe5=pipe(tr0.pipe5, uc), valve=valve)

    def _drivers(self, p, rows):
        f = 50.0 + p.get("df", 0.0)
        return TrainDrivers(t=self.t[rows], t_c=self.tt[rows] + p["b_tt"], z_src=self.lt1[rows] + p["b_lt_src"],
                            z_cw=self.lt2[rows] + p["b_lt_cw"], turb=self.turb[rows], uvt=self.uvt[rows],
                            on=self.log.on[0][rows], f=np.full(rows.size, f),
                            u_valve=None if self.y_full is None else self.y_full[rows],
                            q_sp=None if self.log.q_sp is None else self.log.q_sp[rows],
                            in_service=self.log.in_service[rows], lamp_hours0=self.lamp_hours0,
                            sleeve_cleans=self.log.wipes)

    def _condition(self, p, hyp, tr):
        kw = {}
        for fi in hyp.physical:
            v = p.get(fi.pname())
            if fi.name == "clogged_filter":
                kw["clog"] = v
            elif fi.name == "throttled_valve":
                kw["valve_k"] = v
            elif fi.name == "pipe_scaling":
                kw["scaling"] = v
            elif fi.name == "leak":
                beta = p["f:leak_beta"]
                qref, pref = self._leak_scale()
                kw["c_leak"] = v * qref / pref ** beta
                kw["beta_leak"] = beta
        return TrainCondition(unit=self.unit_condition(p, hyp, self.unit_name), **kw)

    def _leak_scale(self):
        """Reference flow and leak-point pressure head of the documented centre world (sets c_leak's scale)."""
        if self.leak_scale is None:
            p0 = {q.name: q.x0 for q in self.nuisance()}
            from .faults import NONE

            r = self.reference(p0, NONE)
            self.leak_scale = (float(r["Q1"][0]), max(float(r["H_leak"][0]) - self.tr0.z_leak, 0.5))
        return self.leak_scale

    def simulate(self, p, hyp, mode):
        rows = self.rows[mode]["sim"]
        tr = self._objects(p)
        drv = self._drivers(p, rows)
        cond = self._condition(p, hyp, tr)
        return simulate_train(tr, drv, cond)

    def readings(self, res, p, mode):
        s = res.signals
        r = self.rows[mode]
        out = {}
        rho = s["rho"]
        u = self.unit_name
        for o in self.obs:
            pos = r["pos"][o.tag]
            sg = o.signal
            if sg == "Q1":
                v = s["Q1"] * 3600.0
            elif sg == "Q2":
                v = s["Q2"] * 3600.0
            elif sg == "dp":
                v = s[f"{self.tr0.filt.name}.dp"] / 1e5
            elif sg in (f"{u}.H_suc", f"{u}.H_dis", "H_vin", "H_vout"):
                v = _gauge(rho, s[sg], o.ins.z_mount)
            elif sg == f"{u}.P_el":
                v = s[sg] / 1e3
            elif sg == f"{u}.n":
                v = s[sg]
            elif sg in ("x_valve", "x_cmd"):
                v = s[sg] * 100.0
                if o.ins.acc_basis == "exact" and self.stride == 1:
                    # an exact tag is exported through the historian's exception deadband (plant.md): predict the
                    # stored (held) value, at minute resolution
                    v = deadband_hold(v, 0.001 * o.ins.span)
            else:
                raise NotRepresentable(sg)
            out[o.tag] = v[pos]
        return out

    def aux(self, res, p):
        s = res.signals
        return dict(M_irr_end=float(s[f"{self.tr0.filt.name}.M_irr"][-1]))

    def reference(self, p, hyp):
        """The documented reference operating point (one step) in the world (p, hyp)."""
        ref = self.b.doc.ref
        tr = self._objects(p)
        q_sp = ref.get("q_sp")
        drv = TrainDrivers(t=np.zeros(1), t_c=np.full(1, ref["t_c"]), z_src=np.full(1, ref["z_src"]),
                           z_cw=np.full(1, ref["z_cw"]), turb=np.full(1, 1.0), uvt=np.full(1, 95.0),
                           on=np.ones(1, bool),
                           f=np.full(1, 50.0 + p.get("df", 0.0)),
                           u_valve=np.full(1, ref["u_valve"]) if "u_valve" in ref else None,
                           q_sp=None if q_sp is None else np.full(1, q_sp), in_service=np.ones(1, bool),
                           lamp_hours0=self.lamp_hours0)
        if self.control == "valve_flow":
            tr = replace(tr, valve=self.tr0.valve)
        cond = self._condition(p, hyp, tr) if hyp.faults else TrainCondition()
        cond = replace(cond, M0=0.0, M_irr0=0.0)
        return simulate_train(tr, drv, cond).signals

    def hours_end(self):
        run = self.log.on[0] & self.log.in_service
        return float(self.lamp_hours0 + np.sum(run[:-1]) * 60.0 / 3600.0)

    def convert(self, p, hyp, aux):
        """Ticket magnitudes of the physical faults of hyp at parameters p."""
        from opsim.faults import clean_bed_ratio

        out = {}
        for fi in hyp.physical:
            n = fi.name
            v = p.get(fi.pname())
            out[fi.id] = self._convert_common(fi, v, p, hyp)
            if n == "clogged_filter":
                q_r, t_r = self.rated
                tr = self._objects(p)
                out[fi.id] = clean_bed_ratio(tr.filt, q_r, t_r, aux.get("M_irr_end", 0.0), v)
            elif n == "leak":
                r = self.reference(p, hyp)
                out[fi.id] = 100.0 * float(r["Q_leak"][0]) / float(r["Q1"][0])
        return out

    def _convert_common(self, fi, v, p, hyp):
        n = fi.name
        if n == "worn_pump":
            pm = self.pump_models(p)[fi.host]
            return float(wear_deficit_pp(pm, v, self.cat_models[fi.host]))
        if n in ("wrong_impeller_or_trim", "pump_running_slow", "throttled_valve"):
            return 100.0 * (1.0 - v)
        if n == "blocked_suction_strainer":
            return float(v)
        if n == "air_entrainment":
            return 100.0 * v
        if n == "pipe_scaling":
            return float(v)
        if n == "reverse_rotation":
            return None
        return None


# ====================================================================================================== station


class StationWorld(BaseWorld):
    archetype = "station"
    batch_capable = True

    def __init__(self, b, log, valid, noise, all_bad, setting="wide", driver_bad=None, stride=1):
        super().__init__(b, log, valid, noise, all_bad, setting, driver_bad)
        B = build_station(b)
        self.st0 = B["st"]
        self.cat_models = B["cat_models"]
        self.units = {u.name: u for u in self.st0.units}
        self.unames = [u.name for u in self.st0.units]
        doc = b.doc
        self.guar = {u: guarantee(m) for u, m in self.cat_models.items()}
        self.p2 = {u: p2_max(m) for u, m in self.cat_models.items()}
        on = log.on
        self.running_units = [u for i, u in enumerate(self.unames) if on[i].any()]
        # levels: logged or held
        lt_src = self.tags_by("level", "wet well (sump)")
        lt_res = self.tags_by("level", "reservoir")
        self.held = dict(doc.held)
        if lt_src and "src" in self.held or (not lt_src and "src" not in self.held):
            raise NotRepresentable("wet-well level must be either logged or held")
        if lt_res and "res" in self.held or (not lt_res and "res" not in self.held):
            raise NotRepresentable("reservoir level must be either logged or held")
        self.i_lt1 = lt_src[0] if lt_src else None
        self.i_lt2 = lt_res[0] if lt_res else None
        self.lt1 = None if self.i_lt1 is None else self._driver(self.i_lt1, W_LEVEL) + self.i_lt1.z_mount
        self.lt2 = None if self.i_lt2 is None else self._driver(self.i_lt2, W_LEVEL) + self.i_lt2.z_mount
        tt = self.tags_by("temperature")
        if len(tt) != 1:
            raise NotRepresentable("station needs one temperature tag")
        self.i_tt = tt[0]
        for i in (self.i_lt1, self.i_lt2, self.i_tt):
            if i is not None and i.tag in self.driver_bad:
                self.all_bad |= self.driver_bad[i.tag]
        self.tt = self._driver(self.i_tt, W_SLOW)
        # frequencies: VFD units follow their SC tag; DOL units the grid
        self.f_cmd = np.full((len(self.unames), self.N), 50.0)
        self.vfd = []
        # rows where a pump starts or stops (events.csv): the only steps of a drive command (plant.md, Controls and
        # operation: parallel pumps run at one speed)
        steps = np.zeros(self.N, bool)
        steps[1:] = np.any(log.on[:, 1:] != log.on[:, :-1], axis=0)
        self.frozen_cmd_step_mask = np.zeros(self.N, bool)
        self.frozen_cmd_step_rows = 0
        for i, u in enumerate(self.unames):
            if self.units[u].drive is not None:
                sc = self.tags_by("frequency", f"pump {u} drive command")
                if len(sc) != 1:
                    raise NotRepresentable(f"{u}: VFD without a logged SC tag")
                y = self._tagcol(sc[0].tag)
                ok = self.valid[:, self.cols[sc[0].tag]]
                import pandas as pd

                f = pd.Series(np.where(ok, y, np.nan)).ffill().bfill().to_numpy()
                self.f_cmd[i] = reconstruct_command(f, 0.001 * sc[0].span)
                self.vfd.append(u)
                # frozen command runs (L_CMD rows or more constant) over the rows where this drive follows its own
                # command (running, and no direct-on-line pump running beside it)
                dol_on = np.zeros(self.N, bool)
                for j, v in enumerate(self.unames):
                    if self.units[v].drive is None:
                        dol_on |= log.on[j]
                own = log.on[i] & ~dol_on
                yy = np.where(own & ok, y, np.nan)
                n_cmd = 0
                for a, z in runs_of_repeats(yy, L_CMD):
                    seg = own[a:z]
                    if seg.sum() >= L_CMD:
                        self.all_bad[a + 1:z] = True
                        n_cmd += int(seg[1:].sum())
                self.frozen_cmd_rows = getattr(self, "frozen_cmd_rows", 0) + n_cmd
                # frozen command runs of any length from L_MEAS rows that end in an unexplained jump (noise.py,
                # frozen_command_runs; deadband: plant.md, Historian export, 0.1 % of the instrument span)
                db = 0.001 * sc[0].span
                held = frozen_command_runs(y, ok, db, steps)
                # the held value matters only where this drive runs. Beside a running direct-on-line pump the drive
                # runs at that pump's speed (plant.md, Controls and operation: parallel pumps run at one speed;
                # direct-on-line pumps run at the grid frequency, 50 Hz), so there a held value within two deadbands
                # of 50 Hz is right as logged (k13019 while P2 ran; k13027, whose P2 stopped inside the run)
                grid = dol_on & (np.abs(f - 50.0) <= 2.0 * db)
                held &= log.on[i] & ~grid
                self.all_bad |= held
                self.frozen_cmd_step_mask |= held
                self.frozen_cmd_step_rows += int(held.sum())
        self.y_full = positioner_play(log.u_cmd, doc.valve.deadband)
        anyon = on.any(axis=0)
        closed = self.y_full <= 0.0
        self.flow_rows = anyon & ~closed
        loc = {("flow", "station outflow in main 1, upstream of the intermediate chamber"): "Q1",
               ("flow", "main 2 at the reservoir inlet, downstream of the intermediate chamber"): "Q2",
               ("pressure", "discharge header"): "H_hdr", ("pressure", "upstream of control valve V-1"): "H_vin",
               ("pressure", "intermediate chamber, end of main 1"): "H_leak",
               ("pressure", "downstream of control valve V-1"): "H_vout",
               ("position", "control valve V-1"): "x_valve"}
        for u in self.unames:
            loc.update({("pressure", f"pump {u} suction"): f"{u}.H_suc",
                        ("pressure", f"pump {u} discharge (upstream of its check valve)"): f"{u}.H_dis",
                        ("power", f"pump set {u} electrical input"): f"{u}.P_el",
                        ("speed", f"pump {u} shaft"): f"{u}.n",
                        ("flow", f"pump {u} discharge branch"): f"{u}.q"})
        drv_tags = {x.tag for x in (self.i_lt1, self.i_lt2, self.i_tt) if x is not None}
        mapping = []
        for i in b.instruments:
            if i.tag in drv_tags or i.kind == "frequency":
                continue
            key = (i.kind, i.location)
            if key not in loc:
                raise NotRepresentable(f"{i.tag}: {i.kind} at {i.location!r} not representable in the station model")
            mapping.append((i, loc[key]))
        self.obs = self.make_obs(mapping)
        rows = np.flatnonzero(self.flow_rows)
        self.stride = stride
        self.set_rows("search", rows[::stride])
        self.set_rows("full", rows)
        self.leak_scale = None
        self.cv_c = {}  # (host, % of duty flow) -> check-valve conductance at the documented centre
        self.assumptions += [
            "direct-on-line pumps run at 50 Hz (plant.md); wide setting profiles +-0.5 Hz" if not slip_free(self.fam)
            else "direct-on-line pumps run at 50 Hz (plant.md); the documented setting profiles one constant offset in "
            "+-0.5 Hz (EN 50160) and each running motor's slip factor (IEC 60034-1)",
            "VFD pumps run at the logged SC command (held value of the exception-deadband export)",
            "a drive command steps only when a pump beside the drive starts or stops (plant.md: parallel pumps run at "
            "one speed); a constant SC run of L_MEAS rows or more that ends in a jump of more than two deadbands with "
            "no such step is a frozen export, and its rows are masked for every tag where the drive runs (except "
            "beside a running direct-on-line pump when the held value is within two deadbands of 50 Hz)",
            "rows with no pump running or the valve shut (isolated pocket) are excluded: compliance and the "
            "stopped-pump "
            "loss are undocumented",
            "one common roughness factor for all pipes; minor-loss multipliers in three groups (suction: pipes and "
            "strainers; discharge: pipes and check valves; mains: main 1, main 2, outlet)",
            "pipe_scaling acts on main 1 and main 2 (code-confirmed reading of 'the main pipes')",
        ]

    def nuisance(self):
        P = []
        for u in self.running_units:
            P += self.ab_params(u, self.cat_models[u])
        lo, hi = self.nuisance_box("roughness_ratio")
        P.append(Param("rough", lo, hi, 1.0, self.fam["roughness_label"]))
        lo, hi = self.nuisance_box("u_minor")
        for g in ("u_suc", "u_dis", "u_main"):
            P.append(Param(g, lo, hi, 1.0, self.fam["u_minor_label"]))
        hl = self.fam["held_level_m"]
        if self.i_lt1 is None:
            P.append(Param("dz_src_hold", -hl, hl, 0.0, self.fam["held_level_label"]))
        else:
            P.append(self.bias_param(self.i_lt1, "b_lt_src"))
        if self.i_lt2 is None:
            P.append(Param("dz_res_hold", -hl, hl, 0.0, self.fam["held_level_label"]))
        else:
            P.append(self.bias_param(self.i_lt2, "b_lt_res"))
        P.append(self.bias_param(self.i_tt, "b_tt"))
        if any(self.units[u].drive is None for u in self.running_units):
            lo, hi = self.fam["dol_df_hz"]
            P.append(Param("df", float(lo), float(hi), 0.0, self.fam["dol_df_label"]))
        P += self.slip_params(self.running_units)
        return P

    def fault_params(self, fi, vocab):
        n = fi.name
        c = self.common_fault_param(fi, vocab)
        if c is not None:
            return c
        if n == "low_suction_level":
            if self.i_lt1 is not None:
                return []  # logged sump level: derived feature
            return [Param(fi.pname(), 0.0, vocab[n].hi, 0.0, "mean source level below the minimum operating level, m",
                          "fault")]
        if n == "check_valve_passing":
            # Range: the ticket's plausible range. task.md, fault vocabulary: check_valve_passing, "% of duty flow",
            # plausible range "0 to 20", defined as the "backflow through a standby pump's check valve at the
            # reference operating point"; plant.md, Controls and operation, states that point. Mapped to the
            # conductance at the documented centre (every nuisance at its centre, AVMIN.md section 8, Bounds). The
            # 1.25 margin is AV-min's own convention, as for the leak range (0.25 for the ticket's 20 %) and the wear
            # bound; no document states it. A fit can therefore convert above 20 % (about 24 % at the range's end).
            # It is not refitted with that bound active (not built); fit/search.out_of_range flags it in
            # decision.json.
            c_hi = 1.25 * self.cv_conductance(fi.host, vocab[n].hi)
            return [Param(fi.pname(), 0.0, c_hi, 0.0, "check-valve conductance, m3/s per sqrt(m)", "fault")]
        raise NotRepresentable(f"{n} not representable on a station")

    def cv_conductance(self, host, m):
        """The check-valve conductance C_cv (m3/s per sqrt(m), backflow C_cv sqrt(header head - suction head)) at
        which the backflow through ``host``'s check valve is ``m`` % of the duty flow at the documented reference
        operating point, every nuisance at its centre: ratio iteration C <- C m / m(C) on this world's own converter,
        from the estimate m/100 x duty flow / sqrt(header head - wet-well level) of the fault-free reference solve."""
        key = (host, float(m))
        if key not in self.cv_c:
            from .faults import NONE, FaultInst, Hyp

            fi = FaultInst("check_valve_passing", host)
            hyp = Hyp((fi,))
            p = {q.name: q.x0 for q in self.nuisance()}
            ref = self.b.doc.ref
            r = self.reference(p, NONE)
            duty_q = sum(float(r[f"{u}.q"][0]) for u in ref["on"])
            c = m / 100.0 * duty_q / np.sqrt(max(float(r["H_hdr"][0]) - ref["z_src"], 1.0))
            for _ in range(50):
                p[fi.pname()] = c
                mc = self.convert(p, hyp, {})[fi.id]
                if not mc > 0:
                    raise ValueError(f"check_valve_passing@{host}: no backflow at the reference operating point")
                c_new = c * m / mc
                if abs(mc - m) <= 1e-6 * m:
                    c = c_new
                    break
                c = c_new
            else:
                raise ValueError(f"check_valve_passing@{host}: conductance of {m} % did not converge")
            self.cv_c[key] = float(c)
        return self.cv_c[key]

    def _objects(self, p):
        st0 = self.st0
        rf = p["rough"]

        def pipe(x, u):
            return replace(x, roughness=rf * x.roughness_stated, u_minor=u)

        pms = self.pump_models(p)
        units = tuple(replace(u, pump=pms[u.name], motor=self.motor_at(u, p), suction=pipe(u.suction, p["u_suc"]),
                              discharge=pipe(u.discharge, p["u_dis"]), u_strainer=p["u_suc"], u_check=p["u_dis"])
                      for u in st0.units)
        return replace(st0, units=units, main1=pipe(st0.main1, p["u_main"]), main2=pipe(st0.main2, p["u_main"]),
                       outlet=pipe(st0.outlet, p["u_main"]), valve=replace(st0.valve, deadband=0.0))

    def _z_src(self, p, hyp, rows):
        if self.i_lt1 is not None:
            return self.lt1[rows] + p["b_lt_src"]
        for fi in hyp.physical:
            if fi.name == "low_suction_level":
                return np.full(rows.size, self.b.doc.z_min_op - p[fi.pname()])
        return np.full(rows.size, self.held["src"] + p["dz_src_hold"])

    def _drivers(self, p, hyp, rows):
        f = self.f_cmd[:, rows].copy()
        df = p.get("df", 0.0)
        for i, u in enumerate(self.unames):
            if self.units[u].drive is None:
                f[i] = 50.0 + df
        z_res = self.lt2[rows] + p["b_lt_res"] if self.i_lt2 is not None else \
            np.full(rows.size, self.held["res"] + p["dz_res_hold"])
        return StationDrivers(t=self.t[rows], t_c=self.tt[rows] + p["b_tt"], z_src=self._z_src(p, hyp, rows),
                              z_res=z_res, on=self.log.on[:, rows], f=f, u_valve=self.y_full[rows])

    def _condition(self, p, hyp):
        kw = {}
        for fi in hyp.physical:
            v = p.get(fi.pname())
            if fi.name == "throttled_valve":
                kw["valve_k"] = v
            elif fi.name == "pipe_scaling":
                kw["scaling"] = v
            elif fi.name == "leak":
                beta = p["f:leak_beta"]
                qref, pref = self._leak_scale()
                kw["c_leak"] = v * qref / pref ** beta
                kw["beta_leak"] = beta
        ucs = tuple(self.unit_condition(p, hyp, u) for u in self.unames)
        return StationCondition(units=ucs, **kw)

    def _leak_scale(self):
        if self.leak_scale is None:
            from .faults import NONE

            p0 = {q.name: q.x0 for q in self.nuisance()}
            r = self.reference(p0, NONE)
            self.leak_scale = (float(r["Q1"][0]), max(float(r["H_leak"][0]) - self.st0.z_leak, 0.5))
        return self.leak_scale

    def simulate(self, p, hyp, mode):
        rows = self.rows[mode]["sim"]
        return simulate_station(self._objects(p), self._drivers(p, hyp, rows), self._condition(p, hyp))

    def simulate_many(self, ps, hyp, mode):
        """``simulate`` at every parameter set of ``ps`` in one stacked station solve (model.stationbatch): each set
        gets the bits of its own simulate_station call. A set that fails, while its case is built or in its solve,
        gets its exception in its place."""
        rows = self.rows[mode]["sim"]
        out = [None] * len(ps)
        cases, at = [], []
        for i, p in enumerate(ps):
            try:
                cases.append((self._objects(p), self._drivers(p, hyp, rows), self._condition(p, hyp)))
                at.append(i)
            except Exception as e:  # noqa: BLE001 - that set's own failure, as in simulate
                out[i] = e
        stats = {}
        res = simulate_station_batch(cases, errors="return", stats=stats) if cases else []
        for i, r in zip(at, res, strict=True):
            out[i] = r
        self.batch_count["calls"] += 1
        self.batch_count["cases"] += len(cases)
        self.batch_count["stacked"] += len(cases) if stats.get("batched") else 0
        if len(cases) > 1 and not stats.get("batched"):  # review of the H3b build: why a batch fell back (cost)
            fb = self.batch_count.setdefault("fallback", {})
            why = str(stats.get("why") or "?")
            fb[why] = fb.get(why, 0) + len(cases)
        return out

    def sim_state(self):
        # the drive commands: the VFD input-variance step perturbs them for one finite difference (search.py)
        return self.f_cmd.tobytes()

    def readings(self, res, p, mode):
        s = res.signals
        r = self.rows[mode]
        out = {}
        rho = s["rho"]
        for o in self.obs:
            pos = r["pos"][o.tag]
            sg = o.signal
            if sg in ("Q1", "Q2") or sg.endswith(".q"):
                v = s[sg] * 3600.0
            elif sg in ("H_hdr", "H_vin", "H_leak", "H_vout") or sg.endswith(".H_suc") or sg.endswith(".H_dis"):
                v = _gauge(rho, s[sg], o.ins.z_mount)
            elif sg.endswith(".P_el"):
                v = s[sg] / 1e3
            elif sg.endswith(".n"):
                v = s[sg]
            elif sg == "x_valve":
                v = s[sg] * 100.0
            else:
                raise NotRepresentable(sg)
            out[o.tag] = v[pos]
        return out

    def aux(self, res, p):
        return {}

    def reference(self, p, hyp):
        ref = self.b.doc.ref
        st = self._objects(p)
        nu_ = len(self.unames)
        on = np.array([[u in ref["on"]] for u in self.unames])
        f = np.full((nu_, 1), 50.0 + p.get("df", 0.0))
        drv = StationDrivers(t=np.zeros(1), t_c=np.full(1, ref["t_c"]), z_src=np.full(1, ref["z_src"]),
                             z_res=np.full(1, ref["z_res"]), on=on, f=f,
                             u_valve=positioner_play(np.full(1, ref["u_valve"]), 0.0))
        cond = self._condition(p, hyp) if hyp.faults else StationCondition()
        return simulate_station(st, drv, cond).signals

    def convert(self, p, hyp, aux):
        out = {}
        for fi in hyp.physical:
            n = fi.name
            v = p.get(fi.pname())
            if n == "leak":
                r = self.reference(p, hyp)
                out[fi.id] = 100.0 * float(r["Q_leak"][0]) / float(r["Q1"][0])
            elif n == "check_valve_passing":
                # task.md: "backflow through a standby pump's check valve at the reference operating point", in % of
                # the duty flow; plant.md names the pumps running there. A pump that runs there has no such backflow
                # (its own forward flow would read as about -100 %).
                ref_on = self.b.doc.ref["on"]
                if fi.host in ref_on:
                    raise ValueError(f"check_valve_passing@{fi.host}: {fi.host} runs at the reference operating "
                                     f"point (plant.md); the ticket states the backflow of a standby pump there")
                r = self.reference(p, hyp)
                duty_q = sum(float(r[f"{u}.q"][0]) for u in ref_on)
                out[fi.id] = 100.0 * (-float(r[f"{fi.host}.q"][0])) / duty_q
            elif n == "low_suction_level":
                out[fi.id] = float(v)
            else:
                out[fi.id] = TrainWorld._convert_common(self, fi, v, p, hyp)
        return out


def make_world(b, log, valid, noise, all_bad, setting="wide", driver_bad=None):
    if b.archetype == "train":
        return TrainWorld(b, log, valid, noise, all_bad, setting, driver_bad)
    return StationWorld(b, log, valid, noise, all_bad, setting, driver_bad)


__all__ = ["TrainWorld", "StationWorld", "make_world", "Obs", "READING_KIND_SET"]
