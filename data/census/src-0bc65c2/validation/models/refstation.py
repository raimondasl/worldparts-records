"""Reference estimators R-a and R-b, and the naive estimator, for the pump station (PREREGISTRATION 6.5).

Built only from the documented plant (``validation.doc``) and the data. Forms (the 6.5 table):

=========  ======================================  =====================================  ================
           pump                                    valve                                  pipes
=========  ======================================  =====================================  ================
R-a        quadratic head and quadratic shaft      equal percentage from the datasheet:   Swamee-Jain
           power in Q, fitted to the catalogue     log-linear interpolation of the Kv
           points; wear a uniform head deficit     table (linear to the first nonzero
                                                   point)
R-b        PCHIP through the catalogue head and    linear interpolation of the Kv table   Colebrook-White
           shaft-power points; wear a flow shift
           (leakage-like) of the head curve
naive      R-b forms at face value: no nuisance, no bias, no cleaning (vocabulary-order search)
=========  ======================================  =====================================  ================

Shared behaviour: affinity laws; slip from the nameplate (R-a linear in shaft power, R-b linear in torque);
motor and drive efficiency by linear interpolation of the stated tables; water viscosity and density from
standard correlations of their own (Vogel; Thiesen-type density), at the measured temperature; mounting
heights from the instrument list; sensor biases as bounded nuisance (the stated accuracy); the as-built pump
as unknown scales within the ISO 9906 grade 2B tolerances (flow +-8 %, head +-5 %, power -5/+8 %; +-10 % and
+-8 % for pumps of at most 10 kW) and tilts of the head and power characteristics about the catalogue BEP
(``_ab_bounds``); shaft power scaled by the water density; pipe roughness a factor in [1/3, 3] of stated and
loss multipliers in [0.7, 1.3] (branches) and [0.8, 1.2] (main minor losses). Check valves are tight unless
``check_valve_passing``; cavitation is not modelled. Distractor forms are textbook approximations (reverse
rotation: head x 0.55, flow scale x 0.7, power x 0.85; air entrainment: head x (1 - 3 a), power x (1 - a)).
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator

from opsim.core import Ctx

from ..doc import document_station
from ..engine import Param, ParamSpace
from .base import ForwardModel, station_inputs, tag_reading
from .netstation import assemble, solve_station

G = 9.80665
C_KV = 1.0e5 / (1000.0 * G)  # head (m) per (Q[m3/h]/Kv)^2 (IEC 60534-1 definition)


# --------------------------------------------------------------------------------- water (references)


def ref_viscosity(t_c):
    """Vogel equation for water, Pa s (A = 2.939e-5 Pa s, B = 507.88 K, C = 149.3 K)."""
    T = np.asarray(t_c, float) + 273.15
    return 2.939e-5 * np.exp(507.88 / (T - 149.3))


def ref_density(t_c):
    """Thiesen-type density of water, kg/m3 (as tabulated in engineering handbooks)."""
    t = np.asarray(t_c, float)
    return 1000.0 * (1.0 - (t + 288.9414) / (508929.2 * (t + 68.12963)) * (t - 3.9863) ** 2)


# ------------------------------------------------------------------------------------------ pipes


def friction(re, rr, form):
    re = np.maximum(np.asarray(re, float), 1e-9)
    rr = np.broadcast_to(np.asarray(rr, float), re.shape)
    lam = 64.0 / re
    if form == "swamee":
        turb = 0.25 / np.log10(rr / 3.7 + 5.74 / np.maximum(re, 4000.0) ** 0.9) ** 2
    else:
        ren = np.maximum(re, 4000.0)
        y = -2.0 * np.log10(rr / 3.7 + 5.74 / ren**0.9)
        for _ in range(4):  # fixed point on 1/sqrt(f)
            y = -2.0 * np.log10(rr / 3.7 + 2.51 * y / ren)
        turb = 1.0 / (y * y)
    w = np.clip((re - 2000.0) / 2000.0, 0.0, 1.0)
    return np.where(re <= 2000.0, lam, (1 - w) * (64.0 / 2000.0) + w * turb) if np.any(re < 4000) else turb


class RefPipe:
    """Pipe with a per-element roughness and loss multiplier (arrays)."""

    def __init__(self, d, form, rough=None, mult=None, k_extra=None):
        self.length = d["length"]
        self.diameter = d["diameter"]
        self.stated = d["roughness"]
        self.k = d["k_minor"]
        self.area = 0.25 * np.pi * self.diameter**2
        self.form = form
        self.rough = self.stated if rough is None else rough
        self.mult = 1.0 if mult is None else mult
        self.k_extra = 0.0 if k_extra is None else k_extra

    def loss(self, q, nu, scaling=0.0):
        q = np.asarray(q, float)
        aq = np.abs(q)
        re = aq * self.diameter / (self.area * nu)
        eps = np.maximum(self.rough, np.asarray(scaling, float) * self.stated)
        f = friction(re, eps / self.diameter, self.form)
        coef = self.mult * (f * self.length / self.diameter + self.k + self.k_extra) / (2.0 * G * self.area**2)
        coef = coef + 0.0 * q
        return coef * q * aq, 2.0 * coef * aq


# ------------------------------------------------------------------------------------------- pumps


class RefPumpCurve:
    """Catalogue curve at catalogue speed: head H(Q) and shaft power P(Q) (SI), in the variant's form."""

    def __init__(self, cat, form):
        q = cat["q"] / 3600.0
        h = cat["h"]
        eta = cat["eta"] / 100.0
        self.q_bep = cat["q_bep"] / 3600.0
        self.n = cat["n_rpm"]
        rho = cat["rho"]
        m = np.isfinite(eta) & (eta > 0)
        P = rho * G * q[m] * h[m] / eta[m]
        self.form = form
        if form == "quadratic":
            self.hc = np.polyfit(q, h, 2)
            self.pc = np.polyfit(q[m], P, 2)
        else:
            self.hp = PchipInterpolator(q, h, extrapolate=False)
            self.hq = (q[0], q[-1], h[0], h[-1], float(self.hp.derivative()(q[-1])))
            qq = np.concatenate([[0.0], q[m]]) if q[m][0] > 0 else q[m]
            p0 = P[0] - (P[1] - P[0]) / (q[m][1] - q[m][0]) * q[m][0]
            PP = np.concatenate([[max(p0, 0.2 * P[0])], P]) if q[m][0] > 0 else P
            self.pp = PchipInterpolator(qq, PP, extrapolate=False)
            self.pq = (qq[-1], PP[-1], float(self.pp.derivative()(qq[-1])))
        self.h_bep = float(self.head(np.array([self.q_bep]))[0][0])
        qr = np.linspace(0, 3 * self.q_bep, 3001)
        hh = self.head(qr)[0]
        self.q_run = float(qr[np.argmax(hh <= 0)]) if np.any(hh <= 0) else 3 * self.q_bep

    def head(self, q):
        q = np.asarray(q, float)
        if self.form == "quadratic":
            a2, a1, a0 = self.hc
            return a0 + a1 * q + a2 * q * q, a1 + 2 * a2 * q
        q0, q1, h0, h1, s1 = self.hq
        qc = np.clip(q, q0, q1)
        h = self.hp(qc)
        dh = self.hp.derivative()(qc)
        h = np.where(q > q1, h1 + s1 * (q - q1), h)
        dh = np.where(q > q1, s1, dh)
        h = np.where(q < q0, h0, h)
        dh = np.where(q < q0, 0.0, dh)
        return h, dh

    def power(self, q):
        q = np.asarray(q, float)
        if self.form == "quadratic":
            b2, b1, b0 = self.pc
            return b0 + b1 * q + b2 * q * q, b1 + 2 * b2 * q
        q1, p1, s1 = self.pq
        qc = np.clip(q, 0.0, q1)
        p = self.pp(qc)
        dp = self.pp.derivative()(qc)
        p = np.where(q > q1, p1 + s1 * (q - q1), p)
        dp = np.where(q > q1, s1, dp)
        return p, dp


def as_built_head(curve, x, tH):
    """Catalogue head at x with the as-built tilt (before the head scale fH)."""
    return curve.head(x)[0] + tH * curve.h_bep * (x / curve.q_bep - 1.0)


def fit_certificate(curve, cert, bounds):
    """A reference's as-built pump from a works-test certificate (plant.md: flow m3/h, head m, efficiency % at
    catalogue speed): its scales and tilts (fQ, fH, tH, fP, tP) fitted by bounded least squares to the certificate's
    head (weight 0.5 % of the BEP head) and shaft power (1 % of the BEP power) in its own curve form; the fitted
    values replace the as-built nuisance (generator stage, 2026-09-25; the A6.8 open item on certificates)."""
    from scipy.optimize import least_squares

    q = np.asarray(cert["q"], float) / 3600.0
    h = np.asarray(cert["h"], float)
    eta = np.asarray(cert["eta"], float) / 100.0
    rho = curve_rho = cert.get("rho", 998.2)
    m = eta > 0
    P = rho * G * q[m] * h[m] / eta[m]
    hb, b = curve.h_bep, curve.q_bep
    pb = float(curve.power(np.array([b]))[0][0])
    names = ("fQ", "fH", "tH", "fP", "tP")
    lo = np.array([bounds[k][0] for k in names])
    hi = np.array([bounds[k][1] for k in names])
    del curve_rho

    def res(z):
        fQ, fH, tH, fP, tP = z
        x = q / fQ
        H = fH * (curve.head(x)[0] + tH * hb * (x / b - 1.0))
        xm = x[m]
        Pm = fP * curve.power(xm)[0] * (1.0 + tP * (xm / b - 1.0))
        return np.concatenate([(H - h) / (0.005 * hb), (Pm - P) / (0.01 * pb)])

    z0 = np.clip(np.array([1.0, 1.0, 0.0, 1.0, 0.0]), lo, hi)
    r = least_squares(res, z0, bounds=(lo, hi), x_scale=(hi - lo) / 4.0, xtol=1e-12, ftol=1e-12, gtol=1e-12)
    return dict(zip(names, (float(v) for v in r.x), strict=True))


def wear_shift(curve, fQ, fH, m, tH=0.0):
    """R-b wear: the flow shift dq with fH [g(qb/fQ) - g((qb + dq)/fQ)] = m/100 Hc(qb), g the as-built
    (tilted) catalogue head (bisection)."""
    target = m / 100.0 * curve.h_bep
    lo = np.zeros_like(m)
    hi = np.full_like(m, 2.0 * curve.q_bep)
    h0 = fH * as_built_head(curve, curve.q_bep / fQ, tH)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        below = h0 - fH * as_built_head(curve, (curve.q_bep + mid) / fQ, tH) < target
        lo = np.where(below, mid, lo)
        hi = np.where(below, hi, mid)
    return 0.5 * (lo + hi)


REV = (0.55, 0.70, 0.85)  # reverse rotation: head, flow scale, power (textbook approximations)
AIR_H, AIR_P = 3.0, 1.0


class RefUnit:
    """A pump set in the reference forms; per-element parameters in the context."""

    def __init__(self, ud, variant):
        self.d = ud
        self.variant = variant
        form = "quadratic" if variant == "R-a" else "pchip"
        self.curve = RefPumpCurve(ud["catalogue"], form)
        self.pipe_form = "swamee" if variant == "R-a" else "colebrook"
        m = ud["motor"]
        self.p_rated = m["p_rated"]
        self.poles = m["poles"]
        self.n_fl = m["n_fl"]
        self.f_nom = m["f_nom"]
        self.slip_rpm = 120.0 * self.f_nom / self.poles - self.n_fl
        self.eff = m["eff"]
        self.deff = None if ud["drive"] is None else ud["drive"]["eff"]
        self.s_area = 0.25 * np.pi * ud["suction"]["diameter"] ** 2
        self.rho_cat = ud["catalogue"]["rho"]

    def _pipes(self, c):
        suc = RefPipe(self.d["suction"], self.pipe_form, mult=c.ms, k_extra=self.d["k_strainer"])
        dis = RefPipe(self.d["discharge"], self.pipe_form, mult=c.md, k_extra=self.d["k_check"])
        return suc, dis

    def suction_loss(self, q, c):
        suc, _ = self._pipes(c)
        h, dh = suc.loss(q, c.nu)
        kb = c.k_block / (2.0 * G * self.s_area**2)
        return h + kb * q * np.abs(q), dh + 2.0 * kb * np.abs(q)

    def curves(self, q_imp, r, c):
        """Head and shaft power of the as-built pump with faults at impeller flow q_imp, speed ratio r."""
        cq = np.where(c.reverse, REV[1], 1.0)
        ch = np.where(c.reverse, REV[0], 1.0) * (1.0 - AIR_H * c.alpha)
        cp = np.where(c.reverse, REV[2], 1.0) * (1.0 - AIR_P * c.alpha)
        x = q_imp / (r * c.fQ * cq)
        hc, dhc = self.curve.head(x)
        pc, dpc = self.curve.power(x)
        # as built: scales and a tilt of the head and power characteristics about the catalogue BEP
        b, hb = self.curve.q_bep, self.curve.h_bep
        g = hc + c.tH * hb * (x / b - 1.0)
        dg = dhc + c.tH * hb / b
        H = ch * c.fH * r * r * g
        dHdq = ch * c.fH * r * dg / (c.fQ * cq)
        dHdr = ch * c.fH * (2.0 * r * g - r * x * dg)
        # shaft power scales with the water density (the catalogue's power is at its stated density)
        dens = c.rho / self.rho_cat
        w = 1.0 + c.tP * (x / b - 1.0)
        P = cp * c.fP * r**3 * pc * w * dens
        dPdq = cp * c.fP * r * r * (dpc * w + pc * c.tP / b) / (c.fQ * cq) * dens
        if self.variant == "R-a":
            H = H - r * r * c.wear_dh
            dHdr = dHdr - 2.0 * r * c.wear_dh
        return H, dHdq, dHdr, P, dPdq

    def _speed(self, q_imp, c):
        n = c.n_guess.copy()
        for _ in range(8):
            r = c.trim * n / self.curve.n
            _, _, _, P, _ = self.curves(q_imp, r, c)
            Pp = np.maximum(P, 0.0)
            if self.variant == "R-a":
                n_new = c.k_slow * (c.n_sync - self.slip_rpm * Pp / self.p_rated)
            else:
                n_new = c.k_slow * (c.n_sync - self.slip_rpm * Pp / self.p_rated * self.n_fl / np.maximum(n, 1.0))
            if np.all(np.abs(n_new - n) <= 1e-9 * c.n_sync):
                n = n_new
                break
            n = n_new
        c.n_guess = n.copy()
        return n

    def eval(self, q_imp, c):
        q_imp = np.asarray(q_imp, float)
        n = self._speed(q_imp, c)
        r = c.trim * n / self.curve.n
        H, dHdq, dHdr, P, dPdq = self.curves(q_imp, r, c)
        q = q_imp - r * c.wear_dq if self.variant != "R-a" else q_imp
        hs, dhs = self.suction_loss(q, c)
        _, dis = self._pipes(c)
        hd, dhd = dis.loss(q, c.nu)
        H_suc = c.H_src - hs
        H_dis = H_suc + H
        H_out = H_dis - hd
        dHout = dHdq - dhs - dhd
        return dict(q_imp=q_imp, q=q, H_out=H_out, dHout=dHout, dq=np.ones_like(q), n=n, r_h=r, H_imp=H, P=P,
                    H_suc=H_suc, H_dis=H_dis)

    def zero_delivery(self, c):
        """Zero delivered flow: q_imp = r dq (R-b flow-shift wear), 0 otherwise."""
        q0 = np.zeros(c.H_src.size)
        if np.any(c.wear_dq > 0):
            for _ in range(4):
                st = self.eval(q0, c)
                q0 = st["r_h"] * c.wear_dq
        st = self.eval(q0, c)
        return q0, st["H_out"]

    def standby_flow(self, H, c):
        d = np.asarray(H, float) - c.H_src
        q = -c.c_cv * np.sqrt(np.maximum(d, 0.0))
        dq = -c.c_cv / (2.0 * np.sqrt(np.maximum(d, 1e-8)))
        return q, np.where(c.c_cv > 0, dq, 0.0)

    def q_high(self, c):
        r = c.trim * c.n_sync / self.curve.n * c.k_slow
        return 1.3 * self.curve.q_run * np.maximum(c.fQ, 1.0) * r + r * c.wear_dq + 1e-6

    def electrical(self, P, on, c=None):
        P = np.where(on, np.maximum(P, 0.0), 0.0)
        load = P / self.p_rated
        em = np.interp(load, (0.25, 0.5, 0.75, 1.0), self.eff)
        ed = np.interp(load, (0.25, 0.5, 0.75, 1.0), self.deff) if self.deff is not None else np.ones_like(load)
        return load, em, ed, np.where(on, P / (em * ed), 0.0)


class RefValve:
    def __init__(self, vd, variant):
        self.x = vd["travel"]
        self.kv_t = vd["kv"]
        self.variant = variant

    def kv(self, x):
        x = np.clip(np.asarray(x, float), 0.0, 1.0)
        if self.variant == "R-a":
            pos = self.kv_t > 0
            xl, kl = self.x[pos], np.log(self.kv_t[pos])
            out = np.exp(np.interp(x, xl, kl))
            # linear from zero to the first nonzero table point
            return np.where(x < xl[0], self.kv_t[pos][0] * x / xl[0], out)
        return np.interp(x, self.x, self.kv_t)

    def loss(self, q, x, vk):
        kv = self.kv(x) * np.asarray(vk, float)
        c = C_KV * 3600.0**2 / np.maximum(kv, 1e-12) ** 2
        q = np.asarray(q, float)
        return c * q * np.abs(q), 2.0 * c * np.abs(q)


class RefMain:
    def __init__(self, doc, variant):
        self.doc = doc
        self.form = "swamee" if variant == "R-a" else "colebrook"
        self.valve = RefValve(doc["valve"], variant)
        self.z_leak = doc["z_leak"]

    def pipes(self, c):
        rm = self.doc["main1"]["roughness"] * np.exp(c.lnr)
        m1 = RefPipe(self.doc["main1"], self.form, rough=rm, mult=np.ones_like(rm))
        m1.k = self.doc["main1"]["k_minor"] * c.um
        m2 = RefPipe(self.doc["main2"], self.form, rough=self.doc["main2"]["roughness"] * np.exp(c.lnr),
                     mult=np.ones_like(rm))
        m2.k = self.doc["main2"]["k_minor"] * c.um
        o = RefPipe(self.doc["outlet"], self.form, mult=np.ones_like(rm))
        o.k = self.doc["outlet"]["k_minor"] * c.um
        return m1, m2, o

    def _leak(self, p, c):
        p = np.maximum(p, 0.0)
        q = c.c_leak * p**c.beta
        dq = np.where(c.c_leak > 0, c.c_leak * c.beta * np.maximum(p, 1e-6) ** (c.beta - 1.0), 0.0)
        return q, dq

    def residual(self, H, Q1, c):
        m1, m2, o = self.pipes(c)
        h1, dh1 = m1.loss(Q1, c.nu, c.scaling)
        HL = H - h1
        QL, dQL = self._leak(HL - self.z_leak, c)
        Q2 = Q1 - QL
        h2, dh2 = m2.loss(Q2, c.nu, c.scaling)
        hv, dhv = self.valve.loss(Q2, np.where(c.closed, 1.0, c.y), np.where(c.closed, 1.0, c.vk))
        ho, dho = o.loss(Q2, c.nu)
        ds = dh2 + dhv + dho
        res = np.where(c.closed, -1000.0 * Q2, HL - h2 - hv - ho - c.H_res)
        rH = np.where(c.closed, 1000.0 * dQL, 1.0 + ds * dQL)
        rQ = np.where(c.closed, -1000.0 * (1.0 + dQL * dh1), -dh1 - ds * (1.0 + dQL * dh1))
        return res, rH, rQ

    def outputs(self, H, Q1, c):
        m1, m2, o = self.pipes(c)
        h1, _ = m1.loss(Q1, c.nu, c.scaling)
        HL = H - h1
        QL, _ = self._leak(HL - self.z_leak, c)
        Q2 = np.where(c.closed, 0.0, Q1 - QL)
        h2, _ = m2.loss(Q2, c.nu, c.scaling)
        ho, _ = o.loss(Q2, c.nu)
        return dict(H_leak=HL, Q_leak=QL, Q2=Q2, H_vin=HL - h2, H_vout=c.H_res + ho)


def _ab_bounds(ud):
    """The as-built pump: flow, head and power scales on the ISO 9906 grade 2B tolerance box (small pumps up
    to 10 kW: 4.4.2), and tilts of the head and power characteristics about the catalogue BEP (tH: head
    change per unit relative flow as a fraction of the BEP head, up to the head tolerance; tP: relative
    power change per unit relative flow, +-10 %). A test curve differs from the catalogue in slope as
    well as level; with scales only, the pump faults that change the curve's shape (trim, wear) fitted a
    healthy pump's power slope better than ``none``."""
    small = ud["motor"]["p_rated"] <= 11e3
    tq, th = (0.10, 0.08) if small else (0.08, 0.05)
    return dict(fQ=(1 - tq, 1 + tq), fH=(1 - th, 1 + th), fP=(0.95, 1.08), tH=(-th, th), tP=(-0.10, 0.10))


class RefStation(ForwardModel):
    """R-a, R-b or naive station model (see the module docstring)."""

    sensor_mode = "reference"

    def __init__(self, task, variant="R-a"):
        super().__init__(task)
        self.variant = variant
        self.doc = document_station(task)
        self.names = [u["name"] for u in self.doc["units"]]
        self.units = [RefUnit(u, "R-b" if variant == "naive" else variant) for u in self.doc["units"]]
        self.main = RefMain(self.doc, "R-b" if variant == "naive" else variant)
        self.input_signals = {"T", "H_src", "H_res"}
        self.level_tag = next((s for s in task.sensors if s.signal == "H_src"), None)
        self.res_tag = next((s for s in task.sensors if s.signal == "H_res"), None)
        self.temp_tag = next((s for s in task.sensors if s.signal == "T"), None)
        self.name = variant
        self._warm = None
        self.inputs = None
        self.p_atm = 101325.0
        self.f1 = None  # F1 mode: {"target": unit} -> wear trajectory parameters d0, d1
        self.newpump = None
        # works-test certificates in plant.md fix the as-built pump (fitted in the variant's own forms)
        self.cert = {}
        if variant != "naive":
            for U, ud in zip(self.units, self.doc["units"], strict=True):
                pts = self.doc.get("certificate", {}).get(ud["name"])
                if pts is not None:
                    self.cert[ud["name"]] = fit_certificate(U.curve, pts, _ab_bounds(ud))

    def supports(self, signal):
        base = signal.split(".")[-1]
        if "." in signal:
            return base in ("q", "H_suc", "H_dis", "P_el", "n")
        return signal in ("Q1", "Q2", "H_hdr", "H_leak", "H_vin", "H_vout", "x_valve")

    set_inputs = None  # replaced below (shared with the oracle)

    def param_space(self, hyp):
        ps = []
        if self.variant != "naive":
            for u, ud in zip(self.names, self.doc["units"], strict=True):
                if u not in self.cert:
                    for k, (lo, hi) in _ab_bounds(ud).items():
                        ps.append(Param(f"{u}.{k}", lo, hi, 0.0 if k.startswith("t") else 1.0, (hi - lo) / 4.0))
                ps.append(Param(f"{u}.ms", 0.7, 1.3, 1.0, 0.15))
                ps.append(Param(f"{u}.md", 0.7, 1.3, 1.0, 0.15))
            a, b = np.log(1.0 / 3.0), np.log(3.0)
            ps.append(Param("main.lnr", a, b, 0.0, (b - a) / 4.0))
            ps.append(Param("main.um", 0.8, 1.2, 1.0, 0.1))
        if self.f1 is not None:
            nm = self.f1["target"]
            ps.append(Param(f"{nm}.d0", 0.0, 30.0, 5.0, 5.0, "fault"))
            ps.append(Param(f"{nm}.d1", 0.0, 30.0, 5.0, 5.0, "fault"))
        for name, tgt in hyp.faults:
            if name in ("pressure_sensor_fault", "flow_sensor_fault", "reverse_rotation"):
                continue
            key = f"{name}@{tgt}" if tgt else name
            lo, hi = self.magnitude_bounds(name)
            ps.append(Param(key, lo, hi, np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi), (hi - lo) / 4.0, "fault"))
            if name == "leak" and self.variant == "R-b":
                ps.append(Param("leak.beta", 0.5, 1.5, 1.0, 0.25))
        return ParamSpace(ps)

    def _rows(self, Theta, space):
        cols = {nm: Theta[:, j] for j, nm in enumerate(space.names)}
        S = Theta.shape[0]
        out = {}
        for u in self.names:
            for k, dflt in (("fQ", 1.0), ("fH", 1.0), ("fP", 1.0), ("tH", 0.0), ("tP", 0.0), ("ms", 1.0),
                            ("md", 1.0)):
                if u in self.cert and k in self.cert[u]:
                    dflt = self.cert[u][k]
                out[f"{u}.{k}"] = cols.get(f"{u}.{k}", np.full(S, dflt))
        out["main.lnr"] = cols.get("main.lnr", np.zeros(S))
        out["main.um"] = cols.get("main.um", np.ones(S))
        for k, v in cols.items():
            out.setdefault(k, v)
        if self.newpump is not None:
            nm = self.newpump
            for k in ("fQ", "fH", "fP"):
                out[f"{nm}.{k}"] = np.ones(S)
            for k in ("tH", "tP"):
                out[f"{nm}.{k}"] = np.zeros(S)
            for k in (f"{nm}.d0", f"{nm}.d1"):
                if k in out:
                    out[k] = np.zeros(S)
        return out

    def units_have_drive(self, i):
        return self.doc["units"][i]["drive"] is not None

    def head_deficit_end(self, Theta, space, tgt):
        """F1 key in the reference forms: the as-built deficit at the catalogue BEP plus the wear deficit
        (which is defined versus the as-built curve)."""
        rows = self._rows(np.atleast_2d(Theta), space)
        cv = self.units[self.names.index(tgt)].curve
        fQ, fH, tH = rows[f"{tgt}.fQ"], rows[f"{tgt}.fH"], rows[f"{tgt}.tH"]
        h_as = fH * as_built_head(cv, cv.q_bep / fQ, tH)
        return 100.0 * (1.0 - h_as / cv.h_bep) + rows[f"{tgt}.d1"]

    def _wear_shift(self, i, fQ, fH, m, tH=0.0):
        return wear_shift(self.units[i].curve, fQ, fH, m, tH)

    def _unit_ctx(self, rows, hyp, S, reps, H_src, f, nu, t_samples=None, rho=None):
        E = S * reps
        ucs = []
        for i, (u, U) in enumerate(zip(self.names, self.units, strict=True)):
            def el(v):
                return np.repeat(np.asarray(v, float), reps) if np.ndim(v) else np.full(E, float(v))

            c = Ctx(H_src=H_src, nu=nu, rho=np.full(E, U.rho_cat) if rho is None else rho, fQ=el(rows[f"{u}.fQ"]),
                    fH=el(rows[f"{u}.fH"]), fP=el(rows[f"{u}.fP"]), tH=el(rows[f"{u}.tH"]), tP=el(rows[f"{u}.tP"]),
                    ms=el(rows[f"{u}.ms"]), md=el(rows[f"{u}.md"]), k_slow=np.ones(E), trim=np.ones(E),
                    k_block=np.zeros(E), c_cv=np.zeros(E), alpha=np.zeros(E), reverse=np.zeros(E, bool),
                    wear_dh=np.zeros(E), wear_dq=np.zeros(E), cw=np.zeros(E))
            for name, tgt in hyp.faults:
                if tgt != u:
                    continue
                key = f"{name}@{tgt}"
                if name == "worn_pump":
                    m = rows[key]
                    if self.variant == "R-a":
                        c.wear_dh = el(m / 100.0 * U.curve.h_bep)
                    else:
                        c.wear_dq = el(self._wear_shift(i, rows[f"{u}.fQ"], rows[f"{u}.fH"], m, rows[f"{u}.tH"]))
                elif name == "pump_running_slow":
                    c.k_slow = el(1.0 - rows[key] / 100.0)
                elif name == "wrong_impeller_or_trim":
                    c.trim = el(1.0 - rows[key] / 100.0)
                elif name == "blocked_suction_strainer":
                    c.k_block = el(rows[key] * 2.0 * G * U.s_area**2 / U.curve.q_bep**2)
                elif name == "air_entrainment":
                    c.alpha = el(rows[key] / 100.0)
                elif name == "reverse_rotation":
                    c.reverse = np.ones(E, bool)
            if self.f1 is not None and self.f1["target"] == u and t_samples is not None:
                d0, d1 = rows[f"{u}.d0"], rows[f"{u}.d1"]
                inp = self.inputs
                frac = (t_samples - inp["t0"]) / max(inp["t_end"] - inp["t0"], 1.0)
                m = (d0[:, None] + (d1 - d0)[:, None] * frac[None, :]).ravel()
                if self.variant == "R-a":
                    c.wear_dh = m / 100.0 * U.curve.h_bep
                else:
                    c.wear_dq = self._wear_shift(i, np.repeat(rows[f"{u}.fQ"], reps), np.repeat(rows[f"{u}.fH"], reps),
                                                 m, np.repeat(rows[f"{u}.tH"], reps))
            c.n_sync = 120.0 * f[i] / U.poles
            c.n_guess = c.k_slow * (c.n_sync - U.slip_rpm)
            ucs.append(c)
        return ucs

    def _main_ctx(self, rows, hyp, reps, nu, H_res, x, extra):
        E = H_res.size

        def el(v):
            return np.repeat(np.asarray(v, float), reps)

        vk = np.ones(E)
        scaling = np.zeros(E)
        for name, _tgt in hyp.faults:
            if name == "throttled_valve":
                vk = el(1.0 - rows[name] / 100.0)
            elif name == "pipe_scaling":
                scaling = el(rows[name])
        kv = self.main.valve.kv(x) * vk
        return Ctx(nu=nu, H_res=H_res, y=x, vk=vk, scaling=scaling, c_leak=extra.get("c_leak", np.zeros(E)),
                   beta=extra.get("beta", np.full(E, 0.5)), closed=kv <= 1e-9, lnr=el(rows["main.lnr"]),
                   um=el(rows["main.um"]))

    def _solve(self, rows, hyp, S, reps, T, H_src, H_res, on, f, x, cal=None, warm=None, t_samples=None):
        rho = ref_density(T)
        nu = ref_viscosity(T) / rho
        ucs = self._unit_ctx(rows, hyp, S, reps, H_src, f, nu, t_samples, rho=rho)
        extra = {}
        if cal:
            if "c_cv" in cal:
                i, cv = cal["c_cv"]
                ucs[i].c_cv = np.repeat(cv, reps)
            if "c_leak" in cal:
                extra["c_leak"] = np.repeat(cal["c_leak"], reps)
                extra["beta"] = np.repeat(cal["beta"], reps)
        mc = self._main_ctx(rows, hyp, reps, nu, H_res, x, extra)
        wH = wq = None
        if warm is not None:
            wH, wq = warm
        H, qimp = solve_station(self.units, ucs, self.main, mc, on, H_src, H_res, self.doc["z_leak"], wH, wq)
        sig = assemble(self.units, ucs, self.main, mc, on, H, qimp, H_src, self.names)
        sig["rho"] = ref_density(T)
        return sig, H, qimp

    def _calibrate(self, rows, hyp):
        out = {}
        S = next(iter(rows.values())).shape[0]
        rd = self.task.ref_drivers
        nu_ = len(self.names)
        T = np.full(S, float(np.asarray(rd.t_c).ravel()[0]))
        Hs = np.full(S, float(np.asarray(rd.z_src).ravel()[0]))
        Hr = np.full(S, float(np.asarray(rd.z_res).ravel()[0]))
        on = np.asarray(rd.on, bool).reshape(nu_, 1).repeat(S, axis=1)
        f = np.asarray(rd.f, float).reshape(nu_, 1).repeat(S, axis=1)
        x = np.full(S, float(np.asarray(rd.u_valve).ravel()[0]))
        duty = [j for j in range(nu_) if on[j, 0]]
        for name, tgt in hyp.faults:
            key = f"{name}@{tgt}" if tgt else name
            if name == "check_valve_passing":
                i = self.names.index(tgt)
                c = 1e-3 * self.units[i].s_area * np.ones(S)
                for _ in range(40):
                    cal = dict(out)
                    cal["c_cv"] = (i, c)
                    sig, _, _ = self._solve(rows, hyp, S, 1, T, Hs, Hr, on, f, x, cal)
                    meas = 100.0 * (-sig[f"{tgt}.q"]) / sum(sig[f"{self.names[j]}.q"] for j in duty)
                    cn = c * rows[key] / np.maximum(meas, 1e-12)
                    done = np.all(np.abs(cn - c) <= 1e-10 * c)
                    c = cn
                    if done:
                        break
                out["c_cv"] = (i, c)
            elif name == "leak":
                beta = rows.get("leak.beta", np.full(S, 0.5))
                c = 1e-3 * np.ones(S)
                for _ in range(40):
                    cal = dict(out)
                    cal["c_leak"] = c
                    cal["beta"] = beta
                    sig, _, _ = self._solve(rows, hyp, S, 1, T, Hs, Hr, on, f, x, cal)
                    meas = 100.0 * sig["Q_leak"] / sig["Q1"]
                    cn = c * rows[key] / np.maximum(meas, 1e-12)
                    done = np.all(np.abs(cn - c) <= 1e-10 * c)
                    c = cn
                    if done:
                        break
                out["c_leak"] = c
                out["beta"] = beta
        return out

    def simulate(self, Theta, hyp, space=None, inputs=None, keep_warm=True):
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        Theta = np.atleast_2d(Theta)
        S = Theta.shape[0]
        n = inp["n"]
        rows = self._rows(Theta, space)
        H_src = np.tile(inp["H_src"], S)
        if hyp.has("low_suction_level") and self.level_tag is None:
            H_src = np.repeat(self.doc["z_min_op"] - rows["low_suction_level"], n)
        H_res = np.tile(inp["H_res"], S)
        T = np.tile(inp["T"], S)
        on = np.tile(inp["on"], (1, S))
        f = np.tile(inp["f"], (1, S))
        x = np.tile(inp["x"], S)
        cal = self._calibrate(rows, hyp) if (hyp.has("check_valve_passing") or hyp.has("leak")) else None
        warm = None
        if self._warm is not None and self._warm[0].size == n:
            warm = (np.tile(self._warm[0], S), np.tile(self._warm[1], (1, S)))
        sig, H, qimp = self._solve(rows, hyp, S, n, T, H_src, H_res, on, f, x, cal, warm, t_samples=inp["t"])
        if keep_warm and np.all(np.isfinite(H[:n])):
            self._warm = (H[:n].copy(), qimp[:, :n].copy())
        sig["x_valve"] = x
        return {k: np.asarray(v).reshape(S, n) for k, v in sig.items()}

    def predict(self, Theta, hyp):
        sig = self.simulate(Theta, hyp)
        rho = sig["rho"]
        return {tag: tag_reading(self.specs[tag], sig[self.specs[tag].signal], rho) for tag in self.observable()}

    def penalty(self, Theta, hyp):
        if self.level_tag is None or self.inputs is None:
            return None
        Theta = np.atleast_2d(Theta)
        rows = self._rows(Theta, self.param_space(hyp))
        b = 0.005  # stated level accuracy (m)
        s = max(b / 2.0, 1e-3)
        if hyp.has("low_suction_level"):
            m = rows["low_suction_level"]
            d = np.abs(self.inputs["level_mean"] - (self.doc["z_min_op"] - m))
            return (np.maximum(d - b, 0.0) / s)[:, None]
        viol = max(self.doc["z_min_op"] - b - float(np.min(self.inputs["H_src"])), 0.0) / s
        return np.full((Theta.shape[0], 1), viol)


def _make_inputs(self, samples, log, idx, t_int):
    return station_inputs(self, samples, log, idx, t_int, self.doc["stated"])


def _set_inputs(self, samples, log, eval_idx, t_int):
    self.inputs, self.eval_valid = self.make_inputs(samples, log, eval_idx, t_int)
    self._samples, self._log, self._t_int = samples, log, t_int
    self._warm = None


RefStation.make_inputs = _make_inputs
RefStation.set_inputs = _set_inputs
