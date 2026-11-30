"""Invariant checks shared by the archetype tests (continuity, element head balances, energy order,
explicit-Euler slow states). Each returns the largest scaled violation."""
import numpy as np

from opsim.hydraulics import leak_flow
from opsim.water import G, kinematic_viscosity, viscosity


def power_order(res, units):
    """max over running units of violations of P_el >= P_shaft >= P_hyd (W, relative to P_shaft)."""
    s = res.signals
    worst = 0.0
    for u in units:
        on = s[f"{u}.on"] > 0
        if not np.any(on):
            continue
        P = s[f"{u}.P_shaft"][on]
        Pel = s[f"{u}.P_el"][on]
        Ph = s["rho"][on] * G * np.maximum(s[f"{u}.q"][on], 0.0) * s[f"{u}.H"][on]
        worst = max(worst, float(np.max((Ph - P) / np.maximum(P, 1.0))), float(np.max((P - Pel) / np.maximum(P, 1.0))))
    return worst


def station_invariants(st, cond, res):
    s = res.signals
    nu = kinematic_viscosity(s["T"])
    qs = sum(s[f"{u.name}.q"] for u in st.units)
    qscale = max(float(np.max(np.abs(qs))), 1e-6)
    cont = np.abs(qs - s["Q_store"] - s["Q_leak"] - s["Q2"]) / qscale
    cont = max(float(np.max(cont)), float(np.max(np.abs(s["Q1"] - qs)) / qscale))
    hscale = max(float(np.ptp(np.concatenate([s["H_hdr"], s["H_src"], s["H_res"]]))), 1.0)
    en = 0.0
    beta = cond.beta_leak if cond is not None else 0.75
    rough = 0.0 if cond is None else cond.scaling
    vk = 1.0 if cond is None else cond.valve_k
    c_leak = 0.0 if cond is None else cond.c_leak
    for i, u in enumerate(st.units):
        on = s[f"{u.name}.on"] > 0
        q = s[f"{u.name}.q"]
        op = on & (q > 1e-9)
        if np.any(op):
            from opsim.pumpunit import UnitCondition
            uc = cond.units[i] if (cond is not None and i < len(cond.units)) else UnitCondition()
            c = u.context(q.size, uc, s["H_src"], s[f"{u.name}.f"], _ws(s), 101325.0)
            hd, _ = u.discharge_loss(q, c)
            hs, _ = u.suction_loss(q, c)
            # suction flange, pump head and header
            r_suc = np.abs(s["H_src"] - hs - s[f"{u.name}.H_suc"])[op]
            en = max(en, float(np.max(r_suc)) / hscale)
            en = max(en, float(np.max(np.abs(s[f"{u.name}.H_dis"] - hd - s["H_hdr"])[op]) / hscale))
            r_pump = np.abs(s[f"{u.name}.H_dis"] - s[f"{u.name}.H_suc"] - s[f"{u.name}.H"])[op]
            en = max(en, float(np.max(r_pump)) / hscale)
    # main: leak node, valve equation
    q1m = s["Q1"] - s["Q_store"]
    h1, _ = st.main1.loss(q1m, nu, rough)
    n_on = sum(s[f"{u.name}.on"] for u in st.units)
    iso = (s["Q_store"] != 0) | ((n_on == 0) & (st.valve.kv(s["x_valve"]) * vk <= 1e-9))
    HL = np.where(iso, s["H_hdr"], s["H_hdr"] - h1)
    en = max(en, float(np.max(np.abs(HL - s["H_leak"])) / hscale))
    QL, _ = leak_flow(s["H_leak"] - st.z_leak, c_leak, beta)
    cont = max(cont, float(np.max(np.abs(QL - s["Q_leak"])) / qscale))
    op = st.valve.kv(s["x_valve"]) * vk > 1e-9
    if np.any(op):
        hv, _ = st.valve.loss(s["Q2"][op], s["x_valve"][op], np.broadcast_to(vk, s["Q2"].shape)[op])
        en = max(en, float(np.max(np.abs(s["H_vin"][op] - hv - s["H_vout"][op])) / hscale))
    return cont, en


def _ws(s):
    from opsim.water import water_state
    return water_state(s["T"])


def filtration_invariants(pl, cond, res):
    s = res.signals
    qscale = max(float(np.max(np.abs(s["Q_feed"]))), 1e-6)
    qsum = sum(s[f"{f.name}.q"] for f in pl.filters)
    cont = float(np.max(np.abs(s["Q_feed"] - s["Q_leak"] - qsum)) / qscale)
    cont = max(cont, float(np.max(np.abs(s["Q_f"] - qsum)) / qscale))
    hscale = max(float(np.ptp(np.concatenate([s["H_in"], s["H_down"], s["H_src"]]))), 1.0)
    rho = s["rho"]
    mu = viscosity(s["T"])
    en = 0.0
    nu = kinematic_viscosity(s["T"])
    ho, _ = pl.outlet.loss(s["Q_f"], nu)
    en = max(en, float(np.max(np.abs(s["H_out"] - s["H_down"] - ho)) / hscale))
    for j, fl in enumerate(pl.filters):
        clog = 1.0 if cond is None or j >= len(cond.clog) else cond.clog[j]
        a, b = fl.coeffs(rho, mu, s[f"{fl.name}.M"], s[f"{fl.name}.M_irr"], clog)
        q = s[f"{fl.name}.q"]
        insvc = (s[f"{fl.name}.in_service"] > 0) & (s["Q_feed"] > 0)
        r = s["H_in"] - s["H_out"] - (a * q + b * q * np.abs(q))
        if np.any(insvc):
            en = max(en, float(np.max(np.abs(r[insvc])) / hscale))
    return cont, en


def filtration_euler(pl, drv, res):
    """max |M[k+1] - (M[k] + dt rate)| in kg/m2 (with backwash resets)."""
    s = res.signals
    t = res.t
    dt = np.diff(t)
    worst = 0.0
    for fl in pl.filters:
        M = s[f"{fl.name}.M"]
        svc = s[f"{fl.name}.in_service"] > 0
        rate = pl.c_tss * np.asarray(drv.turb) * np.maximum(s[f"{fl.name}.q"], 0) * fl.capture / fl.area
        pred = np.where(svc[:-1], M[:-1] + dt * rate[:-1], 0.0)
        worst = max(worst, float(np.max(np.abs(M[1:] - pred))))
        # irreversible deposit
        Mi = s[f"{fl.name}.M_irr"]
        start = svc[:-1] & ~svc[1:]
        predi = Mi[:-1]
        predi = predi + np.where(np.r_[False, start[:-1]], fl.f_irr * M[:-1], 0.0)
        worst = max(worst, float(np.max(np.abs(Mi[1:] - predi))))
    return worst


def train_invariants(tr, cond, res):
    s = res.signals
    qscale = max(float(np.max(np.abs(s["Q1"]))), 1e-6)
    cont = float(np.max(np.abs(s["Q1"] - s["Q_leak"] - s["Q2"])) / qscale)
    hscale = max(float(np.ptp(np.concatenate([s["H_po"], s["H_cw"], s["H_src"]]))), 1.0)
    vk = 1.0 if cond is None else cond.valve_k
    op = (tr.valve.kv(s["x_valve"]) * vk > 1e-9) & (s[f"{tr.unit.name}.on"] > 0)
    en = 0.0
    if np.any(op):
        hv, _ = tr.valve.loss(s["Q2"][op], s["x_valve"][op], np.broadcast_to(vk, s["Q2"].shape)[op])
        en = float(np.max(np.abs(s["H_vin"][op] - hv - s["H_vout"][op])) / hscale)
    return cont, en
