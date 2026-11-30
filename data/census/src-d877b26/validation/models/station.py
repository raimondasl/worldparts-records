"""Oracle forward model of the pump station (G-ind): opsim's own component forms with the generator's
priors (PREREGISTRATION 6.2; sealed appendix A2, A5).

The oracle knows the forms and the priors, not the realised values. Its plant parameters:

* per pump, the as-built deviation (f_q, f_h, s_h, f_l, s_l) on the A2 prior box, constrained to pass
  ISO 9906 grade 2B at the guarantee point (a steep penalty residual), or fixed by the certificate curve
  when plant.md gives one;
* per pump, a suction-side and a discharge-side loss parameter t in [0, 1]: the pipe roughness factor
  0.5 * 4^t (the log-uniform [0.5, 2] prior) and the minor-loss, strainer and check-valve multipliers
  0.9 + 0.2 t (the U(0.9, 1.1) priors) move together along the diagonal of their prior box. A loss is
  increasing in each of them, so the diagonal spans exactly the range of the side's total loss; what
  it drops is only the split between friction and minor loss at equal total loss, whose Reynolds-number
  signature over the operating range is below 1e-3 of the loss (checked by the Asimov truth fit);
* the main's roughness factor (log-uniform [0.5, 2], exact) and one diagonal parameter for the main,
  outlet and valve-branch minor losses and the outlet roughness;
* the fault magnitudes of the hypothesis, in their vocabulary units and bounds, and the leak exponent
  beta ~ U(0.5, 1.0) under ``leak``.

Inputs per evaluation sample: water temperature (measured), sump and reservoir levels (measured, or the
stated constant level), and the operating log (pumps running, VFD frequency, valve command through the
stated positioner deadband). Level and temperature transmitter biases (at most 4 mm and 0.15 K) are
neglected; their effect is checked by the Asimov truth fit.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from opsim.core import Ctx
from opsim.pump import ASBUILT_PRIOR, ISO9906_GRADES, ISO9906_SMALL, AsBuilt, iso9906_small_teta
from opsim.pumpunit import UnitCondition
from opsim.station import main_residual
from opsim.water import G, atmospheric_pressure, water_state

from ..engine import Param, ParamSpace
from .base import ForwardModel, station_inputs, tag_reading
from .netstation import assemble, solve_station

U_LO, U_HI = 0.9, 1.1
R_LO, R_HI = 0.5, 2.0
PUMP_FAULTS = ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
               "blocked_suction_strainer", "air_entrainment", "check_valve_passing")


def diag_rough(t):
    return R_LO * (R_HI / R_LO) ** np.asarray(t, float)


def diag_u(t):
    return U_LO + (U_HI - U_LO) * np.asarray(t, float)


class OracleUnit:
    """opsim PumpUnit with per-element parameters taken from the context."""

    def __init__(self, base):
        self.base = base
        self.x_run = float(base.pump.shape.x_runout())

    def unit(self, c):
        b = self.base
        pump = replace(b.pump, asbuilt=AsBuilt(f_q=c.fq, f_h=c.fh, s_h=c.sh, f_l=c.fl, s_l=c.sl))
        return replace(b, pump=pump, suction=replace(b.suction, roughness=c.rs, u_minor=c.us),
                       discharge=replace(b.discharge, roughness=c.rd, u_minor=c.ud), u_strainer=c.ustr,
                       u_check=c.uchk)

    def eval(self, q, c):
        return self.unit(c).eval(q, c)

    def standby_flow(self, H, c):
        return self.unit(c).standby_flow(H, c)

    def suction_loss(self, q, c):
        return self.unit(c).suction_loss(q, c)

    def electrical(self, P, on, c=None):
        return self.base.electrical(P, on)

    def q_high(self, c):
        p = self.base.pump
        r_h = c.trim * c.n_sync / p.n_ref * c.k_slow
        rev = np.where(c.reverse, 0.65, 1.0)
        return (1.3 * 1.1 * self.x_run * np.maximum(c.fq, 1.0) * r_h * p.q_s * rev
                + c.cw * np.sqrt(1.5 * r_h**2 * p.h_s) + 1e-6)


class OracleMain:
    def __init__(self, st):
        self.st = st

    def station(self, c):
        st = self.st
        return replace(st, main1=replace(st.main1, roughness=c.rm, u_minor=c.um1),
                       main2=replace(st.main2, roughness=c.rm, u_minor=c.um2),
                       outlet=replace(st.outlet, roughness=c.ro, u_minor=c.uo))

    def residual(self, H, Q1, c):
        return main_residual(self.station(c), H, Q1, c, c.beta)

    def outputs(self, H, Q1, c):
        from opsim.hydraulics import leak_flow

        st = self.station(c)
        h1, _ = st.main1.loss(Q1, c.nu, c.scaling)
        HL = H - h1
        QL, _ = leak_flow(HL - st.z_leak, c.c_leak, c.beta)
        Q2 = np.where(c.closed, 0.0, Q1 - QL)
        h2, _ = st.main2.loss(Q2, c.nu, c.scaling)
        ho, _ = st.outlet.loss(Q2, c.nu)
        return dict(H_leak=HL, Q_leak=QL, Q2=Q2, H_vin=HL - h2, H_vout=c.H_res + ho)


def asbuilt_violation(model, fq, fh, sh, fl, sl, p2max_w=None, grade="2B"):
    """How far as-built parameters (arrays) are from passing the acceptance grade at the catalogue BEP
    (ISO 9906:2012 4.4.3 and 4.4.4, small pumps 4.4.2), as a non-negative relative measure."""
    tol = dict(ISO9906_GRADES[grade])
    if p2max_w is not None and p2max_w <= 10e3:
        tol.update(ISO9906_SMALL)
        tol["teta"] = iso9906_small_teta(p2max_w / 1e3)
    cat = model.with_asbuilt(AsBuilt())
    rho = model.rho_ref
    q_g = model.q_s
    Hg, _, _, Pg, _, _ = cat.curves(q_g, 1.0, rho)
    h_g = float(Hg)
    eta_g = rho * G * q_g * h_g / float(Pg)
    m = model.with_asbuilt(AsBuilt(f_q=fq, f_h=fh, s_h=sh, f_l=fl, s_l=sl))

    def head(q):
        return m.curves(q * np.ones_like(fq), 1.0, rho)[0]

    vert = np.maximum(np.abs(head(q_g) - h_g) - tol["th"] * h_g, 0.0) / h_g
    hl, hr = head(q_g * (1 - tol["tq"])), head(q_g * (1 + tol["tq"]))
    horiz = np.maximum(np.maximum(h_g - hl, hr - h_g), 0.0) / h_g
    v_head = np.minimum(vert, horiz)
    lo = np.full_like(fq, 1e-9)
    hi = np.full_like(fq, 5.0 * q_g)
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        above = head(mid) - h_g / q_g * mid > 0
        lo = np.where(above, mid, lo)
        hi = np.where(above, hi, mid)
    qi = 0.5 * (lo + hi)
    H, _, _, P, _, _ = m.curves(qi, 1.0, rho)
    eta = rho * G * qi * H / P
    v_eta = np.maximum(eta_g * (1.0 + tol["teta"]) - eta, 0.0) / eta_g
    return v_head + v_eta


class _WearTable:
    """w for a wear magnitude m (pp head deficit at the catalogue BEP versus the as-built curve) for
    per-set as-built parameters: a per-set table of the deficit on a w grid, inverted by monotone
    interpolation (opsim.pump.wear_deficit_pp semantics, vectorised)."""

    GRID = np.concatenate([np.linspace(0.0, 0.2, 21)[:-1], np.linspace(0.2, 1.2, 21)])

    AB = ("f_q", "f_h", "s_h", "f_l", "s_l")
    MEMO_MAX = 20000

    def __init__(self, model):
        self.model = model
        self._h0 = {}  # as-built row -> delivered head at the catalogue BEP flow and speed, unworn
        self._tab = {}  # as-built row -> deficit table on GRID
        self._rows = {}  # (as-built row, magnitudes row) -> w row
        self._h_cat = None

    def _keys(self, ab_rows, S):
        A = np.stack([np.broadcast_to(np.asarray(ab_rows[k], float), (S,)) for k in self.AB], axis=1)
        return A, [A[s].tobytes() for s in range(S)]

    def _model_rows(self, A, k):
        return self.model.with_asbuilt(AsBuilt(**{n: np.repeat(A[:, i], k) for i, n in enumerate(self.AB)}))

    def _memo(self, d, keys, compute):
        """``[d[key] for key in keys]``, with the missing values computed by ``compute(miss)`` (a sequence
        aligned with ``miss``, the indices of the missing keys). A memo that would overflow is cleared before the
        batch is stored, and the result is built from the values in hand, so a clear never loses a value of this
        call (clearing inside the batch once raised a KeyError on the lookup that followed)."""
        out = [d.get(kk) for kk in keys]
        miss = [s for s, v in enumerate(out) if v is None]
        if miss:
            vals = compute(miss)
            if len(d) + len(miss) > self.MEMO_MAX:
                d.clear()
            for s, v in zip(miss, vals):
                out[s] = d[keys[s]] = v
        return out

    def deficit(self, ab_rows, w):
        """Deficit pp for as-built rows (dict of (S,) arrays) and w (S, k). The unworn head of each as-built row
        is computed once (memoised on the row's exact values)."""
        from opsim.pump import delivered_head_at

        S, k = w.shape
        if self._h_cat is None:
            cat = self.model.with_asbuilt(AsBuilt())
            self._h_cat = float(cat.curves(cat.q_s, 1.0, cat.rho_ref)[0])
        A, keys = self._keys(ab_rows, S)

        def unworn(miss):
            h = delivered_head_at(self._model_rows(A[miss], 1), np.full(len(miss), self.model.q_s), 1.0,
                                  np.zeros(len(miss)))
            return [float(x) for x in h]

        h0 = np.array(self._memo(self._h0, keys, unworn))
        hw = delivered_head_at(self._model_rows(A, k), np.full(S * k, self.model.q_s), 1.0, w.ravel())
        return 100.0 * (h0[:, None] - hw.reshape(S, k)) / self._h_cat

    def table(self, ab_rows, S):
        """Deficit on GRID for each as-built row (memoised per row)."""
        A, keys = self._keys(ab_rows, S)

        def tab(miss):
            sub = {n: A[miss, i] for i, n in enumerate(self.AB)}
            D = self.deficit(sub, np.broadcast_to(self.GRID, (len(miss), self.GRID.size)))
            return [D[i].copy() for i in range(len(miss))]

        return np.stack(self._memo(self._tab, keys, tab))

    def w_for(self, ab_rows, m):
        """w (S, k) for magnitudes m (S, k): table interpolation, then two secant corrections on the
        exact deficit (so the inversion is exact to about 1e-10 pp). Memoised per parameter set on the exact
        inputs (a Jacobian changes the wear inputs of a few sets only, and the reference-point calibration asks
        for the same w up to 40 times per set); the result of a row does not depend on the other rows."""
        m = np.asarray(m, float)
        S = m.shape[0]
        A, keys = self._keys(ab_rows, S)
        rk = [(keys[s], m[s].tobytes()) for s in range(S)]

        def rows(miss):
            sub = {n: A[miss, i] for i, n in enumerate(self.AB)}
            w = self._w_for(sub, m[miss])
            return [w[i].copy() for i in range(len(miss))]

        return np.stack(self._memo(self._rows, rk, rows))

    def _w_for(self, ab_rows, m):
        S = m.shape[0]
        D = self.table(ab_rows, S)
        w = np.empty_like(m)
        slope = np.empty_like(m)
        for s in range(S):
            w[s] = np.interp(m[s], D[s], self.GRID)
            j = np.clip(np.searchsorted(D[s], m[s]), 1, self.GRID.size - 1)
            slope[s] = (D[s][j] - D[s][j - 1]) / (self.GRID[j] - self.GRID[j - 1])
        for _ in range(2):
            d = self.deficit(ab_rows, w)
            w = np.maximum(w + (m - d) / np.maximum(slope, 1e-6), 0.0)
        return np.where(m <= 0, 0.0, w)


class OracleStation(ForwardModel):
    name = "oracle"
    sensor_mode = "oracle"
    per_row_frequency = True  # simulate accepts inputs['f_per_row'] (keys.F1Keys.energy batches its secant)

    def __init__(self, task):
        super().__init__(task)
        st = task.plant
        self.st = st
        self.names = [u.name for u in st.units]
        self.units = [OracleUnit(u) for u in st.units]
        self.main = OracleMain(st)
        self.p_atm = float(atmospheric_pressure(st.site_elevation))
        self.input_signals = {"T", "H_src", "H_res"}
        self.level_tag = next((s for s in task.sensors if s.signal == "H_src"), None)
        self.res_tag = next((s for s in task.sensors if s.signal == "H_res"), None)
        self.temp_tag = next((s for s in task.sensors if s.signal == "T"), None)
        self.cert = {}
        for name, ab in task.certificate.items():
            self.cert[name] = ab  # AsBuilt fitted to the certificate curve (fixed)
        self.wear = {u.name: _WearTable(u.pump.with_asbuilt(AsBuilt())) for u in st.units}
        from opsim.design import p2_max

        self.p2 = {u.name: p2_max(u.pump) for u in st.units}
        self.f1 = None  # F1 mode: {"target": unit, "T": record length} -> wear trajectory d0, d1
        self._warm = None
        self.inputs = None
        # tests only: exact realised nuisance values {unit: {rs, us, ustr, rd, ud, uchk}, "main": {rm, ...}}
        self.override = None
        self.newpump = None  # F1 energy counterfactual: this unit becomes a new catalogue pump

    # ------------------------------------------------------------------------------------ inputs
    def supports(self, signal):
        base = signal.split(".")[-1]
        if "." in signal:
            return base in ("q", "H_suc", "H_dis", "P_el", "n", "P_shaft")
        return signal in ("Q1", "Q2", "H_hdr", "H_leak", "H_vin", "H_vout", "x_valve")

    def make_inputs(self, samples, log, idx, t_int):
        return station_inputs(self, samples, log, idx, t_int, self.task.stated)

    def set_inputs(self, samples, log, eval_idx, t_int):
        """Model inputs at the evaluation samples of one realisation."""
        self.inputs, self.eval_valid = self.make_inputs(samples, log, eval_idx, t_int)
        self._samples, self._log, self._t_int = samples, log, t_int
        self._warm = None

    # ------------------------------------------------------------------------------ parameters
    def param_space(self, hyp):
        ps = []
        for u in self.st.units:
            nm = u.name
            if nm not in self.cert:
                for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
                    lo, hi = ASBUILT_PRIOR[k]
                    ps.append(Param(f"{nm}.{k}", lo, hi, 0.5 * (lo + hi), (hi - lo) / 4.0))
            ps.append(Param(f"{nm}.ts", 0.0, 1.0, 0.5, 0.25))
            ps.append(Param(f"{nm}.td", 0.0, 1.0, 0.5, 0.25))
        a, b = np.log(R_LO), np.log(R_HI)
        ps.append(Param("main.lnr", a, b, 0.0, (b - a) / 4.0))
        ps.append(Param("main.tm", 0.0, 1.0, 0.5, 0.25))
        if self.f1 is not None:
            nm = self.f1["target"]
            ps.append(Param(f"{nm}.d0", 0.0, 30.0, 5.0, 5.0, "fault"))
            ps.append(Param(f"{nm}.d1", 0.0, 30.0, 5.0, 5.0, "fault"))
        for name, tgt in hyp.faults:
            if name in ("pressure_sensor_fault", "flow_sensor_fault"):
                continue
            key = f"{name}@{tgt}" if tgt else name
            if name == "reverse_rotation":
                continue
            lo, hi = self.magnitude_bounds(name)
            ps.append(Param(key, lo, hi, np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi), (hi - lo) / 4.0, "fault"))
            if name == "leak":
                ps.append(Param("leak.beta", 0.5, 1.0, 0.75, 0.125))
        return ParamSpace(ps)

    # --------------------------------------------------------------------------------- building
    def _rows(self, Theta, space):
        """Named parameter columns (S,) with defaults for the parameters a space does not contain."""
        names = space.names
        cols = {nm: Theta[:, j] for j, nm in enumerate(names)}
        S = Theta.shape[0]
        out = {}
        for u in self.st.units:
            nm = u.name
            if nm in self.cert:
                ab = self.cert[nm]
                for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
                    out[f"{nm}.{k}"] = np.full(S, getattr(ab, k))
            else:
                for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
                    out[f"{nm}.{k}"] = cols[f"{nm}.{k}"]
            out[f"{nm}.ts"] = cols[f"{nm}.ts"]
            out[f"{nm}.td"] = cols[f"{nm}.td"]
        out["main.lnr"] = cols["main.lnr"]
        out["main.tm"] = cols["main.tm"]
        for k, v in cols.items():
            out.setdefault(k, v)
        if self.newpump is not None:
            # counterfactual: a new pump on the catalogue curve (as built = catalogue, no wear)
            nm = self.newpump
            for k, v0 in (("f_q", 1.0), ("f_h", 1.0), ("s_h", 0.0), ("f_l", 1.0), ("s_l", 0.0)):
                out[f"{nm}.{k}"] = np.full(S, v0)
            for k in (f"{nm}.d0", f"{nm}.d1"):
                if k in out:
                    out[k] = np.zeros(S)
        return out

    # ------------------------------------------------------------------------------------ F1 keys
    def units_have_drive(self, i):
        return self.st.units[i].drive is not None

    def head_deficit_end(self, Theta, space, tgt):
        """F1 key: deficit versus the catalogue at the catalogue BEP flow and speed at the record end."""
        from opsim.pump import delivered_head_at

        rows = self._rows(np.atleast_2d(Theta), space)
        u = self.st.units[self.names.index(tgt)]
        ab = {k: rows[f"{tgt}.{k}"] for k in ("f_q", "f_h", "s_h", "f_l", "s_l")}
        d1 = rows[f"{tgt}.d1"]
        w = self.wear[tgt].w_for(ab, d1[:, None])[:, 0]
        h_cat = u.pump.h_s  # the catalogue head at the catalogue BEP flow (plant.md's point; keys.f1_truth)
        m = u.pump.with_asbuilt(AsBuilt(**ab))
        h = delivered_head_at(m, np.full(w.size, u.pump.q_s), 1.0, w)
        return 100.0 * (h_cat - h) / h_cat

    def _unit_arrays(self, rows, hyp, S, reps, t_samples):
        """Per-unit condition and nuisance arrays over elements (S * reps)."""
        E = S * reps
        per = []
        for u in self.st.units:
            nm = u.name

            def el(v):
                return np.repeat(np.asarray(v, float), reps) if np.ndim(v) else np.full(E, float(v))

            d = dict(w=np.zeros(E), k_slow=np.ones(E), trim=np.ones(E), k_block=np.zeros(E), c_cv=np.zeros(E),
                     alpha=np.zeros(E), reverse=np.zeros(E, bool))
            ab_rows = {k: rows[f"{nm}.{k2}"] for k, k2 in (("f_q", "f_q"), ("f_h", "f_h"), ("s_h", "s_h"),
                                                            ("f_l", "f_l"), ("s_l", "s_l"))}
            if self.f1 is not None and self.f1["target"] == nm:
                d0, d1 = rows[f"{nm}.d0"], rows[f"{nm}.d1"]
                frac = (t_samples - self.inputs["t0"]) / max(self.inputs["t_end"] - self.inputs["t0"], 1.0)
                m = d0[:, None] + (d1 - d0)[:, None] * frac[None, :]
                # w(d) is smooth and d(t) linear: invert on a 21-point deficit grid per set, interpolate
                lo = np.minimum(d0, d1)
                hi = np.maximum(d0, d1) + 1e-9
                grid = lo[:, None] + (hi - lo)[:, None] * np.linspace(0.0, 1.0, 21)[None, :]
                wg = self.wear[nm].w_for(ab_rows, grid)
                d["w"] = np.concatenate([np.interp(m[s], grid[s], wg[s]) for s in range(S)])
            for name, tgt in hyp.faults:
                if tgt != nm:
                    continue
                key = f"{name}@{tgt}"
                if name == "worn_pump":
                    m = rows[key][:, None]
                    d["w"] = el(self.wear[nm].w_for(ab_rows, m)[:, 0])
                elif name == "pump_running_slow":
                    d["k_slow"] = el(1.0 - rows[key] / 100.0)
                elif name == "wrong_impeller_or_trim":
                    d["trim"] = el(1.0 - rows[key] / 100.0)
                elif name == "blocked_suction_strainer":
                    a = u.suction.area
                    d["k_block"] = el(rows[key] * 2.0 * G * a * a / u.pump.q_s**2)
                elif name == "air_entrainment":
                    d["alpha"] = el(rows[key] / 100.0)
                elif name == "reverse_rotation":
                    d["reverse"] = np.ones(E, bool)
            nui = dict(fq=el(rows[f"{nm}.f_q"]), fh=el(rows[f"{nm}.f_h"]), sh=el(rows[f"{nm}.s_h"]),
                       fl=el(rows[f"{nm}.f_l"]), sl=el(rows[f"{nm}.s_l"]),
                       rs=el(u.suction.roughness_stated * diag_rough(rows[f"{nm}.ts"])),
                       us=el(diag_u(rows[f"{nm}.ts"])),
                       ustr=el(diag_u(rows[f"{nm}.ts"])),
                       rd=el(u.discharge.roughness_stated * diag_rough(rows[f"{nm}.td"])),
                       ud=el(diag_u(rows[f"{nm}.td"])), uchk=el(diag_u(rows[f"{nm}.td"])))
            if self.override and nm in self.override:
                for k, v in self.override[nm].items():
                    nui[k] = np.full(E, float(v))
            per.append((d, nui))
        return per

    def _contexts(self, per, H_src, f, ws, on_all, slip=True):
        ucs = []
        for i, u in enumerate(self.st.units):
            d, nui = per[i]
            E = H_src.size
            cond = UnitCondition(**d)
            c = u.context(E, cond, H_src, f[i], ws, self.p_atm, slip)
            for k, v in nui.items():
                setattr(c, k, v)
            ucs.append(c)
        return ucs

    def _main_ctx(self, rows, reps, ws, H_res, x, extra):
        st = self.st
        E = H_res.size

        def el(v):
            return np.repeat(np.asarray(v, float), reps)

        t = rows["main.tm"]
        vk = extra.get("vk", np.ones(E))
        kv = st.valve.kv(x) * vk
        c = Ctx(nu=ws.nu, H_res=H_res, y=x, vk=vk, scaling=extra.get("scaling", np.zeros(E)),
                c_leak=extra.get("c_leak", np.zeros(E)), closed=kv <= 1e-9, beta=extra.get("beta", np.full(E, 0.75)),
                rm=el(st.main1.roughness_stated * np.exp(rows["main.lnr"])), um1=el(diag_u(t)), um2=el(diag_u(t)),
                uo=el(diag_u(t)), ro=el(st.outlet.roughness_stated * diag_rough(t)))
        if self.override and "main" in self.override:
            for k, v in self.override["main"].items():
                setattr(c, k, np.full(E, float(v)))
        return c

    def _faults_main(self, rows, hyp, reps, E):
        extra = {}
        for name, tgt in hyp.faults:
            key = f"{name}@{tgt}" if tgt else name
            if name == "throttled_valve":
                extra["vk"] = np.repeat(1.0 - rows[key] / 100.0, reps)
            elif name == "pipe_scaling":
                extra["scaling"] = np.repeat(rows[key], reps)
        return extra

    # ------------------------------------------------------------------------ reference point
    def _reference(self, rows, hyp, per_extra_cv=None, c_leak=None, beta=None):
        """Solve the reference operating point for every parameter set; returns signals (S,)."""
        rd = self.task.ref_drivers
        S = next(iter(rows.values())).shape[0]
        H_src = np.full(S, float(np.asarray(rd.z_src).ravel()[0]))
        H_res = np.full(S, float(np.asarray(rd.z_res).ravel()[0]))
        T = np.full(S, float(np.asarray(rd.t_c).ravel()[0]))
        ws = water_state(T)
        on = np.asarray(rd.on, bool).reshape(len(self.st.units), 1).repeat(S, axis=1)
        f = np.asarray(rd.f, float).reshape(len(self.st.units), 1).repeat(S, axis=1)
        x = np.full(S, float(np.asarray(rd.u_valve).ravel()[0]))
        per = self._unit_arrays(rows, hyp, S, 1, np.zeros(1))
        if per_extra_cv is not None:
            i, cv = per_extra_cv
            per[i][0]["c_cv"] = cv
        ucs = self._contexts(per, H_src, f, ws, on)
        extra = self._faults_main(rows, hyp, 1, S)
        if c_leak is not None:
            extra["c_leak"] = c_leak
            extra["beta"] = beta
        mc = self._main_ctx(rows, 1, ws, H_res, x, extra)
        H, qimp = solve_station(self.units, ucs, self.main, mc, on, H_src, H_res, self.st.z_leak)
        return assemble(self.units, ucs, self.main, mc, on, H, qimp, H_src, self.names)

    def _calibrate(self, rows, hyp):
        """Condition parameters of the flow faults (check_valve_passing, leak) from their magnitudes at
        the reference point (A5.1), for every parameter set: ratio iteration c <- c m / m(c). Faults are
        calibrated in hypothesis order, each with the ones before it present (as opsim.faults does)."""
        out = {}
        S = next(iter(rows.values())).shape[0]
        for name, tgt in hyp.faults:
            key = f"{name}@{tgt}" if tgt else name
            cv = out.get("c_cv")
            cl = out.get("c_leak")
            bl = out.get("beta")
            if name == "check_valve_passing":
                i = self.names.index(tgt)
                duty = [j for j in range(len(self.names)) if bool(np.asarray(self.task.ref_drivers.on)[j].ravel()[0])]
                target = rows[key]
                c = 1e-3 * self.st.units[i].discharge.area * np.ones(S)
                for _ in range(40):
                    sig = self._reference(rows, hyp, per_extra_cv=(i, c), c_leak=cl, beta=bl)
                    back = -sig[f"{tgt}.q"]
                    dq = sum(sig[f"{self.names[j]}.q"] for j in duty)
                    meas = 100.0 * back / dq
                    cn = c * target / np.maximum(meas, 1e-12)
                    done = np.all(np.abs(cn - c) <= 1e-10 * c)
                    c = cn
                    if done:
                        break
                out["c_cv"] = (i, c)
            elif name == "leak":
                beta = rows["leak.beta"]
                target = rows[key]
                c = 1e-3 * self.st.main1.area * np.ones(S)
                for _ in range(40):
                    sig = self._reference(rows, hyp, per_extra_cv=cv, c_leak=c, beta=beta)
                    meas = 100.0 * sig["Q_leak"] / sig["Q1"]
                    cn = c * target / np.maximum(meas, 1e-12)
                    done = np.all(np.abs(cn - c) <= 1e-10 * c)
                    c = cn
                    if done:
                        break
                out["c_leak"] = c
                out["beta"] = beta
        return out

    # -------------------------------------------------------------------------------- predict
    def simulate(self, Theta, hyp, space=None, inputs=None, keep_warm=True):
        """All model signals at the evaluation samples for parameter rows Theta: {signal: (S, n)}."""
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        Theta = np.atleast_2d(Theta)
        S = Theta.shape[0]
        n = inp["n"]
        E = S * n
        rows = self._rows(Theta, space)
        H_src = np.tile(inp["H_src"], S)
        if hyp.has("low_suction_level") and self.level_tag is None:
            H_src = np.repeat(self.st.z_min_op - rows["low_suction_level"], n)
        H_res = np.tile(inp["H_res"], S)
        T = np.tile(inp["T"], S)
        ws = water_state(T)
        on = np.tile(inp["on"], (1, S))
        # drive frequencies: the samples' (tiled over the rows), or one row of them per parameter set
        # (``inputs['f_per_row']``, (n_units, S * n): the F1 energy key's secant on the new pump's speed)
        f = np.asarray(inp["f"], float) if inp.get("f_per_row") else np.tile(inp["f"], (1, S))
        x = np.tile(inp["x"], S)
        per = self._unit_arrays(rows, hyp, S, n, inp["t"])
        cal = self._calibrate(rows, hyp) if (hyp.has("check_valve_passing") or hyp.has("leak")) else {}
        if "c_cv" in cal:
            i, c = cal["c_cv"]
            per[i][0]["c_cv"] = np.repeat(c, n)
        ucs = self._contexts(per, H_src, f, ws, on)
        extra = self._faults_main(rows, hyp, n, E)
        if "c_leak" in cal:
            extra["c_leak"] = np.repeat(cal["c_leak"], n)
            extra["beta"] = np.repeat(cal["beta"], n)
        mc = self._main_ctx(rows, n, ws, H_res, x, extra)
        wH = wq = None
        if self._warm is not None and self._warm[0].size == n:
            wH = np.tile(self._warm[0], S)
            wq = np.tile(self._warm[1], (1, S))
        H, qimp = solve_station(self.units, ucs, self.main, mc, on, H_src, H_res, self.st.z_leak, wH, wq)
        sig = assemble(self.units, ucs, self.main, mc, on, H, qimp, H_src, self.names)
        if keep_warm and np.all(np.isfinite(H[:n])):
            self._warm = (H[:n].copy(), qimp[:, :n].copy())
        sig["rho"] = ws.rho
        sig["x_valve"] = x
        sig["H_src"] = H_src
        sig["H_res"] = H_res
        sig["T"] = T
        return {k: np.asarray(v).reshape(S, n) for k, v in sig.items()}

    def predict(self, Theta, hyp):
        sig = self.simulate(Theta, hyp)
        out = {}
        rho = sig["rho"]
        for tag in self.observable():
            spec = self.specs[tag]
            out[tag] = tag_reading(spec, sig[spec.signal], rho)
        return out

    # -------------------------------------------------------------------------------- penalty
    def penalty(self, Theta, hyp):
        Theta = np.atleast_2d(Theta)
        space = self.param_space(hyp)
        rows = self._rows(Theta, space)
        parts = []
        for u in self.st.units:
            nm = u.name
            if nm in self.cert:
                continue
            v = asbuilt_violation(u.pump, rows[f"{nm}.f_q"], rows[f"{nm}.f_h"], rows[f"{nm}.s_h"],
                                  rows[f"{nm}.f_l"], rows[f"{nm}.s_l"], self.p2[nm])
            parts.append(1e4 * v)
        # measured sump level against the operating range (low_suction_level; A6)
        if self.level_tag is not None and self.inputs is not None:
            b = 0.004  # A3 level bias bound (m)
            s = 0.002 * np.sqrt(60.0 / self.task.hist.avg_s)  # A3 level noise of one export sample (m)
            if hyp.has("low_suction_level"):
                m = rows["low_suction_level"]
                d = np.abs(self.inputs["level_mean"] - (self.st.z_min_op - m))
                parts.append(np.maximum(d - b, 0.0) / s)
            else:
                lv = self.inputs["H_src"]
                viol = np.maximum(self.st.z_min_op - b - 4.0 * s - np.min(lv), 0.0) / s
                parts.append(np.full(Theta.shape[0], viol))
        if not parts:
            return None
        return np.stack(parts, axis=1)
