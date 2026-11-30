"""Random but engineered plant designs and drivers for the three archetypes.

Used by the tests (1,000 random draws per archetype), the EPANET solver check and, if useful, by the
task generators. Designs follow ordinary sizing practice: pipe velocities of about 1-2 m/s, pumps
selected near their best-efficiency point at the duty, motors of the next IEC size above the maximum
shaft power, flooded suctions with an NPSH margin, filters at 5-12 m/h. The hidden realisations
(roughness, minor-loss multipliers, as-built pump deviation) are drawn here from their generating
priors and the stated values are kept alongside.

Sources (the numbers are ordinary engineering data, not tuned to any model):

* motor slip: s_fl = a kW^b per pole count, fitted over 0.75-355 kW to the rated speeds of the ABB
  M2BAX general-performance IE3 motors (product note 9AKK107238 EN 11-2017), 400 V 50 Hz;
* sump intakes: minimum submergence S = D (1 + 2.3 F_D), F_D = V/sqrt(g D), and an intake 0.5 D above
  the floor (ANSI/HI 9.8, pump intake design), with the suction pipe diameter as D (a plain pipe
  entrance, an opsim simplification) at 1.3 x the unit's duty flow;
* pumps are set so that NPSHa >= 1.8 NPSH3 at the minimum operating level and >= 1.5 NPSH3 at the intake
  submergence limit, both at 1.3 x BEP flow and no-slip speed (1 m allowed for suction losses, 22 C);
* filter fouling: the irreversible fraction f_irr is set from a clean-bed rise per 30 days at the design
  solids loading (FOULING_30D), so a no-fault record of 60 days fouls by at most about 10 %.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .filtration import FiltrationDrivers, FiltrationPlant
from .hydraulics import Pipe, Valve
from .pump import AsBuilt, Drive, Motor, PumpModel, draw_asbuilt, fit_catalogue, standard_motor_kw, synth_catalogue
from .pumpunit import PumpUnit
from .station import PumpStation, StationDrivers
from .train import TrainDrivers, TreatmentTrain
from .treatment import MediaFilter, UVReactor, kozeny_carman_r
from .water import G, density, viscosity

DN = np.array([0.05, 0.065, 0.08, 0.1, 0.125, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 0.9,
               1.0])
ROUGH_STATED = (0.03e-3, 0.1e-3, 0.25e-3)
ROUGH_PRIOR = (0.5, 2.0)  # realised/stated roughness, log-uniform
U_MINOR = (0.9, 1.1)  # hidden minor-loss multiplier
# full-load slip s_fl = a kW^b (ABB M2BAX IE3, 9AKK107238 EN 11-2017, fitted over 0.75-355 kW)
SLIP_FIT = {2: (0.047, -0.38), 4: (0.044, -0.33), 6: (0.054, -0.42)}
SLIP_CLIP = (0.004, 0.06)
LEVEL_MARGIN = (0.8, 3.5)  # minimum operating level above (intake limit + level variation), m
SRC_VAR = 0.3  # amplitude of the source-tank level variation (filtration and train drivers), m
FOULING_30D = (0.0, 0.05)  # no-fault clean-bed rise per 30 days at the design solids loading
F_IRR_MAX = 0.05  # at most 5 % of the retained solids stay after a backwash
NPSH3_PREF = 6.0  # m: prefer catalogue speeds whose BEP NPSH3 (at S = 190) stays below this
H_ATM_NET = 10.0  # m: atmospheric less vapour pressure head at 22 C, rounded down
H_SUC_ALLOW = 1.0  # m: suction-loss allowance in the NPSH design rules


def pick_dn(q, v=1.5):
    d = np.sqrt(4.0 * q / (np.pi * v))
    return float(DN[np.argmin(np.abs(DN - d))])


def draw_pipe(rng, length, q, v=1.5, k=1.0, name=""):
    d = pick_dn(q, v)
    eps = float(rng.choice(ROUGH_STATED))
    real = eps * float(np.exp(rng.uniform(np.log(ROUGH_PRIOR[0]), np.log(ROUGH_PRIOR[1]))))
    return Pipe(length=float(length), diameter=d, roughness=real, k_minor=float(k),
                u_minor=float(rng.uniform(*U_MINOR)), roughness_stated=eps, name=name)


def motor_for(rng, p_shaft_max_w, n_sync):
    kw = standard_motor_kw(1.1 * p_shaft_max_w / 1e3)
    poles = int(round(6000.0 / n_sync))
    a, b = SLIP_FIT[poles]
    s_fl = float(np.clip(a * kw**b, *SLIP_CLIP) * rng.uniform(0.85, 1.15))
    e100 = float(np.clip(1.0 - 0.13 * kw ** -0.2, 0.82, 0.968))
    eff = (e100 - 0.55 * (1 - e100) - 0.01, e100 - 0.15 * (1 - e100), e100 + 0.05 * (1 - e100), e100)
    return Motor(p_rated=kw * 1e3, poles=poles, n_fl=n_sync * (1.0 - s_fl), eff=tuple(round(e, 4) for e in eff))


def draw_drive(rng):
    base = np.array([0.93, 0.955, 0.965, 0.97])
    return Drive(eff=tuple(float(v) for v in np.round(base + rng.uniform(-0.01, 0.005), 4)))


def p2_max(model: PumpModel) -> float:
    """Maximum shaft power (W) of the catalogue pump over its operating range (to 1.3 x BEP flow at
    catalogue speed): ISO 9906 P2 for the small-pump tolerances, and the motor sizing basis."""
    cat = model.with_asbuilt(AsBuilt())
    return float(cat.curves(1.3 * cat.q_s, 1.0, cat.rho_ref)[3])


def pump_for_duty(rng, q_duty, h_duty, name="P", n_points=None):
    """Catalogue, fit and as-built model for a pump with its BEP near the duty point."""
    q_bep = q_duty * rng.uniform(0.92, 1.08)
    h_bep = h_duty * rng.uniform(0.97, 1.05)
    # speed from the specific speed n_q = n sqrt(Q)/H^0.75 (Q m3/s): prefer 15 <= n_q <= 60, and speeds
    # whose NPSH3 at a mid-range suction specific speed (190) stays moderate
    cands = []
    for n in (2900.0, 1450.0, 960.0):
        nq = n * np.sqrt(q_bep / 3600.0) / h_bep**0.75
        if 12.0 <= nq <= 70.0:
            cands.append(n)
    low_npsh = [n for n in cands if (n * np.sqrt(q_bep / 3600.0) / 190.0) ** (4.0 / 3.0) <= NPSH3_PREF]
    cands = low_npsh or cands
    n_cat = float(rng.choice(cands)) if cands else (2900.0 if h_bep > 30 else 1450.0)
    npts = int(rng.integers(6, 9)) if n_points is None else n_points
    cat = synth_catalogue(rng, q_bep, h_bep, n_cat, n_points=npts, name=name)
    fit = fit_catalogue(cat)
    model = PumpModel.from_fit(fit, cat)
    ab = draw_asbuilt(rng, model, p2_max_w=p2_max(model))
    return cat, fit, model.with_asbuilt(ab)


def intake_level_limit(q_unit, d_suction, z_floor=0.0):
    """Lowest permissible source level (m) for a pump suction drawing up to 1.3 x ``q_unit`` (m3/s)
    through a pipe entrance of diameter ``d_suction`` set 0.5 D above the floor: the ANSI/HI 9.8
    minimum submergence S = D (1 + 2.3 F_D), F_D = V/sqrt(g D), above the entrance centre."""
    d = float(d_suction)
    v = 1.3 * q_unit / (0.25 * np.pi * d * d)
    return float(z_floor + 0.5 * d + d * (1.0 + 2.3 * v / np.sqrt(G * d)))


def _unit(rng, name, model, q, drive, z_eye, n_sync, z_min_level=None, z_intake_min=-np.inf):
    Pmax = p2_max(model)
    mot = motor_for(rng, Pmax, n_sync)
    if z_min_level is not None and model.npsh_s > 0:
        # NPSH margin at 1.3 x BEP flow and the no-slip speed: NPSHa >= 1.8 NPSH3 at the minimum operating
        # level and >= 1.5 NPSH3 (no cavitation) down to the intake submergence limit
        r = float(mot.n_sync(mot.f_nom)) / model.n_ref
        npsh3 = float(model.npsh3(1.3 * r * model.q_s, r))
        z_eye = min(z_eye, z_min_level + H_ATM_NET - H_SUC_ALLOW - 1.8 * npsh3)
        if np.isfinite(z_intake_min):
            z_eye = min(z_eye, z_intake_min + H_ATM_NET - H_SUC_ALLOW - 1.5 * npsh3)
    suc = draw_pipe(rng, rng.uniform(3, 15), q, v=1.0, k=rng.uniform(0.5, 1.5), name=f"{name}.suction")
    dis = draw_pipe(rng, rng.uniform(3, 10), q, v=1.8, k=rng.uniform(0.5, 1.5), name=f"{name}.discharge")
    return PumpUnit(name=name, pump=model, motor=mot, suction=suc, discharge=dis,
                    drive=draw_drive(rng) if drive else None, k_strainer=float(rng.uniform(0.5, 2.0)),
                    u_strainer=float(rng.uniform(*U_MINOR)), k_check=float(rng.uniform(1.0, 3.0)),
                    u_check=float(rng.uniform(*U_MINOR)), z_eye=z_eye, z_intake_min=float(z_intake_min))


def _pipe_loss(p, q, t_c=15.0, rough=None):
    nu = viscosity(t_c) / density(t_c)
    return float(p.loss(q, nu)[0])


def random_station(rng: np.random.Generator, n_units: int | None = None, n_duty: int | None = None,
                   vfd: bool | None = None):
    """A pump-station design; returns (station, info dict with catalogues, fits and nominal values)."""
    nu_ = int(rng.integers(1, 4)) if n_units is None else n_units
    nd = (1 if nu_ == 1 else int(rng.integers(1, nu_))) if n_duty is None else n_duty
    q_tot = rng.uniform(100.0, 1500.0) / 3600.0
    q1 = q_tot / nd
    # wet well with its floor at the datum; the minimum operating level sits LEVEL_MARGIN above the intake
    # submergence limit plus the level variation below the mean (the room for low_suction_level truths)
    span = rng.uniform(1.0, 2.5)
    z_intake = intake_level_limit(q1, pick_dn(q1, 1.0))
    z_min = z_intake + 0.5 * span + rng.uniform(*LEVEL_MARGIN)
    z_max = z_min + span
    lift = rng.uniform(5.0, 50.0)
    z_res = z_max + lift
    L = rng.uniform(300.0, 4000.0)
    lam = rng.uniform(0.2, 0.8)
    main1 = draw_pipe(rng, lam * L, q_tot, v=rng.uniform(1.0, 1.8), k=rng.uniform(2, 6), name="main1")
    main2 = replace(draw_pipe(rng, (1 - lam) * L, q_tot, k=rng.uniform(1, 3), name="main2"),
                    diameter=main1.diameter, roughness=main1.roughness, roughness_stated=main1.roughness_stated)
    outlet = replace(draw_pipe(rng, rng.uniform(3, 20), q_tot, k=1.0, name="outlet"), diameter=main1.diameter)
    h_open = rng.uniform(0.3, 1.0)
    kv_max = 3600.0 * q_tot / np.sqrt(h_open * 1000.0 * G / 1e5)
    valve = Valve(kv_max=float(round(kv_max, 0)), rangeability=float(rng.choice([30.0, 50.0])))
    x_nom = rng.uniform(0.6, 1.0)
    h_valve = float(valve.loss(q_tot, x_nom)[0])
    z_mean = 0.5 * (z_min + z_max)
    h_sys = (z_res - z_mean + _pipe_loss(main1, q_tot) + _pipe_loss(main2, q_tot) + _pipe_loss(outlet, q_tot)
             + h_valve)
    h_duty = h_sys + 1.0 + 1.5 * q1**2 / (2 * G * (np.pi * pick_dn(q1, 1.8) ** 2 / 4) ** 2)
    cat, fit, model = pump_for_duty(rng, q1 * 3600.0, h_duty, name="P")
    n_sync = 3000.0 if cat.n_rpm > 2000 else (1500.0 if cat.n_rpm > 1200 else 1000.0)
    has_vfd = [bool(rng.random() < 0.5) if vfd is None else vfd for _ in range(nu_)]
    z_eye = -rng.uniform(0.3, 2.0)  # dry pit: the eyes sit below the wet-well floor (flooded suction)
    units = []
    for i in range(nu_):
        m_i = model if i == 0 else model.with_asbuilt(draw_asbuilt(rng, model.with_asbuilt(AsBuilt()),
                                                                   p2_max_w=p2_max(model)))
        units.append(_unit(rng, f"P{i + 1}", m_i, q1, has_vfd[i], z_eye, n_sync, z_min_level=z_min,
                           z_intake_min=z_intake))
    z_eye = min(u.z_eye for u in units)  # pumps of one station share the dry-pit floor
    units = [replace(u, z_eye=z_eye) for u in units]
    vol = main1.area * L
    st = PumpStation(units=tuple(units), main1=main1, main2=main2, valve=valve, outlet=outlet,
                     z_leak=float(z_mean + lam * lift * rng.uniform(0.5, 1.0)), z_header=float(z_eye + 1.0),
                     compliance=float(vol * 7e-6 * rng.uniform(1.0, 5.0)), z_min_op=float(z_min),
                     duty=tuple(range(nd)), name="station")
    info = dict(catalogue=cat, fit=fit, z_min=z_min, z_max=z_max, z_res=z_res, x_nom=x_nom, q_duty=q_tot,
                h_duty=h_duty, has_vfd=has_vfd, z_intake=z_intake)
    return st, info


def station_frequencies(st: PumpStation, on, f_vfd):
    """Supply frequencies (n_units, N) under the stations' operating rule: parallel pumps run at one
    speed. Every VFD unit follows the common schedule ``f_vfd`` and runs at the nominal frequency whenever
    a direct-on-line unit is running (a slower pump beside a faster one could not open its check valve
    and would run dead-headed; review of 2026-09-24)."""
    on = np.asarray(on, bool)
    f = np.full(on.shape, 50.0)
    vfd = np.array([u.drive is not None for u in st.units])
    if np.any(vfd):
        dol_on = np.any(on[~vfd], axis=0) if np.any(~vfd) else np.zeros(on.shape[1], bool)
        f[vfd] = np.where(dol_on, 50.0, np.broadcast_to(f_vfd, on.shape[1:]))
    return f


def station_drivers(rng, st: PumpStation, info, N, dt=60.0, t_c=None, switching=True):
    t = np.arange(N) * dt
    days = t / 86400.0
    nu_ = len(st.units)
    ph = rng.uniform(0, 2 * np.pi, 4)
    t_c = (15.0 + 6.0 * np.sin(2 * np.pi * days / rng.uniform(20, 120) + ph[0])) if t_c is None else t_c
    t_c = np.clip(t_c, 8.0, 22.0)
    zmid = 0.5 * (info["z_min"] + info["z_max"])
    zamp = 0.5 * (info["z_max"] - info["z_min"])
    z_src = zmid + zamp * np.sin(2 * np.pi * days * rng.uniform(2, 8) + ph[1])
    z_res = info["z_res"] + rng.uniform(0.3, 1.5) * np.sin(2 * np.pi * days + ph[2])
    on = np.zeros((nu_, N), bool)
    for d in st.duty:
        on[d] = True
    if switching and nu_ > 1:
        # duty rotation every few days; the next pump in the rotation joins at peak demand
        nd = len(st.duty)
        rot = (np.floor(days / rng.uniform(2, 7)).astype(int)) % nu_
        on[:] = False
        cols = np.arange(N)
        for k in range(nd):
            on[(rot + k) % nu_, cols] = True
        if nu_ > nd:
            extra = np.sin(2 * np.pi * days * rng.uniform(0.5, 2) + ph[3]) > 0.85
            on[((rot + nd) % nu_)[extra], cols[extra]] = True
    f_vfd = np.clip(46.0 + 4.0 * np.sin(2 * np.pi * days * rng.uniform(1, 3) + rng.uniform(0, 2 * np.pi)), 35.0, 50.0)
    f = station_frequencies(st, on, f_vfd)
    u_valve = np.full(N, info["x_nom"])
    return StationDrivers(t=t, t_c=t_c, z_src=z_src, z_res=z_res, on=on, f=f, u_valve=u_valve)


def f_irr_for(fouling_30d, a_dep, capture, solids_kg_m2_day):
    """Irreversible fraction of the retained solids per backwash that raises the clean-bed term by
    ``fouling_30d`` in 30 days at an inflow solids load ``solids_kg_m2_day`` (c_TSS x turbidity x filtration
    rate): the clean-bed factor is 1 + a M_irr and M_irr grows by f_irr x the solids retained."""
    retained_30d = 30.0 * solids_kg_m2_day * capture
    return float(np.clip(fouling_30d / (a_dep * retained_30d), 0.0, F_IRR_MAX)) if retained_30d > 0 else 0.0


def random_filter(rng, name, area=None, rate_mh=None, t_rated=15.0, solids_kg_m2_day=None, fouling_30d=None):
    """A pressure filter. ``solids_kg_m2_day``: the design inflow solids load at the rated rate (sets the
    fouling rate with ``fouling_30d``, the no-fault clean-bed rise per 30 days, default U(FOULING_30D))."""
    A = rng.uniform(4.0, 20.0) if area is None else area
    v = rng.uniform(5.0, 12.0) if rate_mh is None else rate_mh
    q = v * A / 3600.0
    layers = [(rng.uniform(0.7, 1.2), rng.uniform(0.55e-3, 1.0e-3), rng.uniform(0.40, 0.45), rng.uniform(0.75, 0.85))]
    if rng.random() < 0.5:
        layers.insert(0, (rng.uniform(0.3, 0.6), rng.uniform(1.0e-3, 1.6e-3), rng.uniform(0.47, 0.52),
                          rng.uniform(0.65, 0.75)))
    r = kozeny_carman_r(layers, A)
    dp_kc = r * viscosity(t_rated) * q
    share = rng.uniform(0.1, 0.3)
    k_u = share / (1 - share) * dp_kc / q**2
    a_dep = float(rng.uniform(0.2, 0.8))
    b_dep = float(rng.uniform(0.0, 0.15))
    capture = float(rng.uniform(0.85, 0.97))
    rise = float(rng.uniform(*FOULING_30D)) if fouling_30d is None else float(fouling_30d)
    load = 1.5e-3 * 3.5 * v * 24.0 if solids_kg_m2_day is None else solids_kg_m2_day  # mid-range default
    filt = MediaFilter(name=name, area=float(A), r_kc=float(r), k_u=float(k_u), a_dep=a_dep, b_dep=b_dep,
                       capture=capture, f_irr=f_irr_for(rise, a_dep, capture, load),
                       k_branch=float(rng.uniform(2.0, 5.0)),
                       u_branch=float(rng.uniform(*U_MINOR)), d_branch=pick_dn(q, 1.8),
                       media=tuple(tuple(float(v) for v in lay) for lay in layers))
    return filt, q, float(dp_kc * (1 + share / (1 - share)))


def random_filtration(rng, n_filters=None, feed_mode=None, fouling_30d=None):
    """A filtration stage. ``fouling_30d``: no-fault clean-bed rise per 30 days of every filter (default
    drawn per filter from FOULING_30D); generators set it per ``fouling_real`` stratum."""
    nf = int(rng.integers(2, 5)) if n_filters is None else n_filters
    area = rng.uniform(4.0, 20.0)
    rate = rng.uniform(5.0, 12.0)
    c_tss = float(rng.uniform(1.0e-3, 2.0e-3))
    turb_mean = float(rng.uniform(1.0, 6.0))
    solids = c_tss * turb_mean * rate * 24.0  # kg/m2/day at the rated rate
    filters, qs, dps = [], [], []
    for j in range(nf):
        fl, q, dp = random_filter(rng, f"F{j + 1}", area=area * rng.uniform(0.95, 1.05), rate_mh=rate,
                                  solids_kg_m2_day=solids, fouling_30d=fouling_30d)
        filters.append(fl)
        qs.append(q)
        dps.append(dp)
    q_tot = float(sum(qs))
    mode = str(rng.choice(["pump", "head", "flow"])) if feed_mode is None else feed_mode
    feed1 = draw_pipe(rng, rng.uniform(50, 500), q_tot, k=rng.uniform(1, 4), name="feed1")
    feed2 = replace(draw_pipe(rng, rng.uniform(10, 60), q_tot, k=rng.uniform(1, 3), name="feed2"),
                    diameter=feed1.diameter)
    outlet = draw_pipe(rng, rng.uniform(20, 150), q_tot, k=rng.uniform(2, 4), name="outlet")
    z_out = rng.uniform(3.0, 8.0)
    dp_design = 2.5 * max(dps) / (1000 * G) + filters[0].k_branch * 1.8**2 / (2 * G)
    h_need = (z_out + dp_design + _pipe_loss(feed1, q_tot) + _pipe_loss(feed2, q_tot) + _pipe_loss(outlet, q_tot))
    unit = None
    z_min_op = 0.0
    info = dict(q_rated=q_tot, z_out=z_out, feed_mode=mode, dp_clean=dps, turb_mean=turb_mean,
                rated={fl.name: (q, 15.0) for fl, q in zip(filters, qs, strict=True)})
    if mode == "pump":
        # source tank with its floor at the datum; mean level SRC_VAR above the minimum operating level
        z_intake = intake_level_limit(q_tot, pick_dn(q_tot, 1.0))
        z_min_op = z_intake + SRC_VAR + rng.uniform(*LEVEL_MARGIN)
        z_src = z_min_op + SRC_VAR
        cat, fit, model = pump_for_duty(rng, q_tot * 3600.0, h_need - z_src + 1.0, name="FP1")
        n_sync = 3000.0 if cat.n_rpm > 2000 else (1500.0 if cat.n_rpm > 1200 else 1000.0)
        unit = _unit(rng, "FP1", model, q_tot, bool(rng.random() < 0.5), -rng.uniform(0.3, 1.5), n_sync,
                     z_min_level=z_min_op, z_intake_min=z_intake)
        info.update(catalogue=cat, fit=fit, z_src=z_src, z_intake=z_intake)
    elif mode == "head":
        info.update(z_src=h_need * rng.uniform(1.0, 1.15))
    else:
        info.update(q_set=q_tot * rng.uniform(0.8, 1.0))
    z_leak = float(rng.uniform(0.0, 3.0))
    pl = FiltrationPlant(filters=tuple(filters), feed1=feed1, feed2=feed2, outlet=outlet, feed_mode=mode,
                         feed_unit=unit, z_leak=z_leak, c_tss=c_tss, z_min_op=float(z_min_op), name="filtration")
    return pl, info


def filtration_drivers(rng, pl: FiltrationPlant, info, N, dt=60.0, backwash_every_h=None):
    t = np.arange(N) * dt
    days = t / 86400.0
    nf = len(pl.filters)
    ph = rng.uniform(0, 2 * np.pi, 4)
    t_c = np.clip(15.0 + 6.0 * np.sin(2 * np.pi * days / rng.uniform(20, 120) + ph[0]), 8.0, 22.0)
    tm = info["turb_mean"] if "turb_mean" in info else rng.uniform(1.0, 6.0)
    turb = np.maximum(0.3, tm * (1.0 + 0.5 * np.sin(2 * np.pi * days * rng.uniform(0.3, 2) + ph[1])))
    svc = np.ones((nf, N), bool)
    per_h = rng.uniform(24.0, 72.0) if backwash_every_h is None else backwash_every_h
    per = max(int(per_h * 3600.0 / dt), 2)
    dur = max(int(rng.uniform(10.0, 20.0) * 60.0 / dt), 1)
    for j in range(nf):
        off = int((j + 0.5) * per / nf)
        for k in range(off, N, per):
            svc[j, k:k + dur] = False
    zs = info.get("z_src", 2.0) + SRC_VAR * np.sin(2 * np.pi * days * rng.uniform(1, 4) + ph[2])
    z_out = info["z_out"] + 0.4 * np.sin(2 * np.pi * days * rng.uniform(1, 3) + ph[3])
    q_set = info.get("q_set", 0.0) * (1.0 + 0.08 * np.sin(2 * np.pi * days + ph[0]))
    f = None
    if pl.feed_mode == "pump" and pl.feed_unit.drive is not None:
        f = np.clip(47.0 + 3.0 * np.sin(2 * np.pi * days * 2 + ph[1]), 35, 50)
    return FiltrationDrivers(t=t, t_c=t_c, z_src=zs, z_out=z_out, turb=turb, in_service=svc, on=np.ones(N, bool), f=f,
                             q_set=q_set if pl.feed_mode == "flow" else None)


def random_train(rng, control=None, meter=None, fouling_30d=None):
    """A treatment train. ``fouling_30d``: the filter's no-fault clean-bed rise per 30 days (default drawn)."""
    q = rng.uniform(40.0, 400.0) / 3600.0
    c_tss = float(rng.uniform(1.0e-3, 2.0e-3))
    turb_mean = float(rng.uniform(1.0, 5.0))
    rate = rng.uniform(6.0, 11.0)  # the filter is rated at the design flow
    fl, q_r, dp = random_filter(rng, "F1", area=q * 3600.0 / rate, rate_mh=rate,
                                solids_kg_m2_day=c_tss * turb_mean * rate * 24.0, fouling_30d=fouling_30d)
    uv_v = q * rng.uniform(2.0, 6.0)
    uv = UVReactor(name="UV1", volume=float(uv_v), e0=float(rng.uniform(40.0, 70.0) * q / uv_v),
                   uvt_ref=95.0, path_cm=float(rng.uniform(3.0, 8.0)), sensor_cm=float(rng.uniform(2.0, 5.0)),
                   i0_sensor=float(rng.uniform(50.0, 200.0)), lamp_life_h=12000.0, eoll=float(rng.uniform(0.8, 0.9)),
                   k_loss=float(rng.uniform(1.0, 3.0)), u_loss=float(rng.uniform(*U_MINOR)), d_inlet=pick_dn(q, 2.0))
    p1 = draw_pipe(rng, rng.uniform(10, 80), q, k=rng.uniform(1, 3), name="pipe1")
    p2 = draw_pipe(rng, rng.uniform(5, 30), q, k=rng.uniform(1, 2), name="pipe2")
    p3 = draw_pipe(rng, rng.uniform(10, 100), q, k=rng.uniform(1, 2), name="pipe3")
    p4 = draw_pipe(rng, rng.uniform(10, 200), q, k=rng.uniform(1, 2), name="pipe4")
    p5 = draw_pipe(rng, rng.uniform(3, 20), q, k=1.0, name="pipe5")
    kv = 3600.0 * q / np.sqrt(rng.uniform(0.5, 2.0) * 1000 * G / 1e5)
    valve = Valve(kv_max=float(round(kv, 1)), rangeability=float(rng.choice([30.0, 50.0])))
    # source tank with its floor at the datum; mean level SRC_VAR above the minimum operating level
    z_intake = intake_level_limit(q, pick_dn(q, 1.0))
    z_min_op = z_intake + SRC_VAR + rng.uniform(*LEVEL_MARGIN)
    z_src = z_min_op + SRC_VAR
    z_cw = z_src + rng.uniform(2.0, 8.0)
    h_need = (z_cw - z_src + 2.0 * dp / (1000 * G) + sum(_pipe_loss(p, q) for p in (p1, p2, p3, p4, p5))
              + float(uv.loss(q)[0]) + float(valve.loss(q, 0.7)[0]) + 1.0)
    cat, fit, model = pump_for_duty(rng, q * 3600.0, h_need, name="TP1")
    n_sync = 3000.0 if cat.n_rpm > 2000 else (1500.0 if cat.n_rpm > 1200 else 1000.0)
    ctl = str(rng.choice(["fixed", "valve_flow", "vfd_flow"])) if control is None else control
    unit = _unit(rng, "TP1", model, q, ctl == "vfd_flow" or rng.random() < 0.3, -rng.uniform(0.3, 1.5),
                 n_sync, z_min_level=z_min_op, z_intake_min=z_intake)
    tr = TreatmentTrain(unit=unit, pipe1=p1, filt=fl, pipe2=p2, uv=uv, pipe3=p3, pipe4=p4, valve=valve, pipe5=p5,
                        z_leak=float(rng.uniform(0.0, 3.0)),
                        meter=str(rng.choice(["up", "down"])) if meter is None else meter,
                        control=ctl, f_min=25.0, f_max=50.0, c_tss=c_tss, z_min_op=float(z_min_op), name="train")
    info = dict(q_design=q, z_src=z_src, z_cw=z_cw, catalogue=cat, fit=fit, h_need=h_need, turb_mean=turb_mean,
                filter_rated=(q_r, 15.0), z_intake=z_intake)
    return tr, info


def train_drivers(rng, tr: TreatmentTrain, info, N, dt=60.0):
    t = np.arange(N) * dt
    days = t / 86400.0
    ph = rng.uniform(0, 2 * np.pi, 5)
    t_c = np.clip(15.0 + 6.0 * np.sin(2 * np.pi * days / rng.uniform(20, 120) + ph[0]), 8.0, 22.0)
    tm = info["turb_mean"] if "turb_mean" in info else rng.uniform(1.0, 5.0)
    turb = np.maximum(0.3, tm * (1.0 + 0.5 * np.sin(2 * np.pi * days * rng.uniform(0.3, 2) + ph[1])))
    uvt = np.clip(rng.uniform(88.0, 96.0) + 1.5 * np.sin(2 * np.pi * days / 7 + ph[2]), 80.0, 99.0)
    svc = np.ones(N, bool)
    per = max(int(rng.uniform(24.0, 72.0) * 3600.0 / dt), 2)
    dur = max(int(15 * 60.0 / dt), 1)
    for k in range(per // 2, N, per):
        svc[k:k + dur] = False
    on = svc.copy()
    q_sp = info["q_design"] * rng.uniform(0.75, 0.95) * (1.0 + 0.05 * np.sin(2 * np.pi * days * 2 + ph[3]))
    # a drive holds its logged 48 Hz command (events.csv); a direct-on-line pump runs at the grid frequency, which
    # plant.md states (logged fix 2026-09-27: every train ran at 48 Hz, a direct-on-line one included)
    f = np.full(N, 48.0 if tr.unit.drive is not None else float(tr.unit.motor.f_nom))
    return TrainDrivers(t=t, t_c=t_c, z_src=info["z_src"] + SRC_VAR * np.sin(2 * np.pi * days * 3 + ph[4]),
                        z_cw=info["z_cw"] + 0.5 * np.sin(2 * np.pi * days + ph[0]), turb=turb, uvt=uvt, on=on,
                        f=f, u_valve=np.full(N, 0.7), q_sp=q_sp, in_service=svc,
                        lamp_hours0=float(rng.uniform(0, 8000)),
                        sleeve_cleans=tuple(np.arange(1, int(N * dt / 86400) + 1) * 86400.0))
