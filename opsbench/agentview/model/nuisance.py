"""Nuisance boxes (W_D, AVMIN.md section 7) and the as-built pump's documented membership (ISO 9906 2B, falling curve).

The boxes come from ``agentview/families.json`` (copied from labeller-families/1, labelled). Numbers are never
imported from the generator side.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace

import numpy as np

from opsim.pump import AsBuilt, passes_iso9906

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_NAMES = ("f_q", "f_h", "s_h", "f_l", "s_l")
ISO_2B = dict(tq=0.08, th=0.05, teta=-0.05)  # ISO 9906:2012 Table 8 grade 2B (the standard's published values)
ISO_SMALL = dict(tq=0.10, th=0.08)  # ISO 9906:2012 4.4.2, pumps of at most 10 kW shaft power


def families() -> dict:
    with open(os.path.join(HERE, "families.json"), encoding="utf-8") as fh:
        return json.load(fh)


PRIMARY_SETTINGS = ("documented", "wide")  # a decide's primary setting: the first of its settings (decide.pipeline)
TIGHT = "tight"  # the documented setting at the second-answer band (families.json settings.tight)


def setting_family(setting: str) -> dict:
    """A setting's boxes from families.json. 'tight' (H3b, OD1 (b)) is derived: the documented setting with its
    second-answer band (the grid code's +-0.05 Hz and the slip at print, families.json documented.bands); every other
    setting is read as written. A setting with a slip leaf carries 'slip' = 'iec' (the documented setting); 'print'
    or no key means the printed full-load slip (no leaf)."""
    fam = families()["settings"]
    s = fam[setting]
    if s.get("derived_from"):
        base = json.loads(json.dumps(fam[s["derived_from"]]))
        band = base["bands"][s["band"]]
        base.update(dol_df_hz=list(band["dol_df_hz"]), slip=band["slip"], label=s["label"],
                    dol_df_label=band["label"], derived_from=s["derived_from"], band=s["band"])
        return base
    return s


def slip_free(fam: dict) -> bool:
    """Whether a setting frees each running motor's full-load slip (row 5b, IEC 60034-1): the documented setting."""
    return fam.get("slip") == "iec"


def slip_box(fam: dict, p_rated_w: float) -> tuple:
    """The slip factor k_s's box of a motor (IEC 60034-1 Table 20: +-20 % of the declared slip, +-30 % below 1 kW)."""
    small = p_rated_w < float(fam.get("slip_small_p_rated_w", 1000.0))
    lo, hi = fam["slip_factor_small"] if small else fam["slip_factor"]
    return float(lo), float(hi)


# H3b (OD1 (b)): the basis code of the box each nuisance parameter lives in, from families.json's documented setting
# (design section 2.2 and section 6 item 5). An ACCEPT that a G row could bind is censored (framework section 6);
# fit.censor reads this map. The keys are the parameter names (a prefix ends in '@' or '_'); the value is the
# families.json key whose '<key>_basis' (or nested 'basis') gives the code.
PARAM_ROWS = (("ab_f_q@", "asbuilt.f_q"), ("ab_f_h@", "asbuilt.f_h"), ("ab_s_h@", "asbuilt.s_h"),
              ("ab_f_l@", "asbuilt.f_l"), ("ab_s_l@", "asbuilt.s_l"), ("rough", "roughness"), ("u_", "u_minor"),
              ("share", "filter_share"), ("a_dep", "deposit"), ("b_dep", "deposit"), ("f_irr", "f_irr"),
              ("dz_src_hold", "held_level"), ("dz_res_hold", "held_level"), ("b_lt_", "bias"), ("b_tt", "bias"),
              ("df", "dol_df"), ("ks@", "slip"), ("f:leak_beta", "leak_beta"))


def basis_of(fam: dict, key: str) -> str:
    """The basis code (D, C, J, G, T, or 'D+C') of a families.json row key of a documented setting; '' when the
    setting gives none (narrow and wide carry labels, not codes)."""
    if key.startswith("asbuilt."):
        return (fam.get("asbuilt", {}).get("basis") or {}).get(key.split(".", 1)[1], "")
    if key == "bias":
        return (fam.get("bias") or {}).get("basis", "")
    return str(fam.get(f"{key}_basis", ""))


def row_of(name: str):
    """The families.json row key of nuisance parameter ``name``, or None (a fault parameter, or no row)."""
    for prefix, key in PARAM_ROWS:
        if name == prefix or name.startswith(prefix):
            return key
    return None


@dataclass
class Param:
    name: str
    lo: float
    hi: float
    x0: float
    label: str = ""
    group: str = "nuisance"  # nuisance | fault

    @property
    def fixed(self) -> bool:
        return self.hi <= self.lo


def asbuilt_box(setting: str, p2_max_w: float) -> dict:
    fam = setting_family(setting)["asbuilt"]
    box = {k: tuple(v) for k, v in fam["box"].items()}
    sw = fam.get("small_pump_widen")
    if sw and p2_max_w <= sw["p2_max_w"]:
        box.update({k: tuple(v) for k, v in sw["box"].items()})
    return box


def p2_max(cat_model) -> float:
    """Maximum shaft power of the catalogue pump to 1.3 x BEP flow at catalogue speed (ISO 9906 P2, 4.4.2)."""
    return float(cat_model.curves(1.3 * cat_model.q_s, 1.0, cat_model.rho_ref)[3])


def guarantee(cat_model):
    """Guarantee point at the catalogue BEP: (Q_G m3/s, H_G m, eta_G)."""
    q = cat_model.q_s
    H, _, _, P, _, _ = cat_model.curves(q, 1.0, cat_model.rho_ref)
    eta = cat_model.rho_ref * 9.80665 * q * float(H) / float(P)
    return q, float(H), eta


def iso_violation(model, q_g, h_g, eta_g, p2) -> float:
    """A continuous measure of how far an as-built curve is outside ISO 9906 2B at the guarantee point (0 inside),
    plus the falling-curve condition; used as a soft penalty during the search."""
    tol = dict(ISO_2B)
    if p2 <= 10e3:
        tol.update(ISO_SMALL)
        tol["teta"] = -(10.0 * (1.0 - p2 / 1e4) + 7.0) / 100.0
    rho = model.rho_ref

    def head(q):
        return float(model.curves(q, 1.0, rho)[0])

    dv = abs(head(q_g) / h_g - 1.0) - tol["th"]
    # horizontal bar: flow where the curve meets H_G
    lo, hi = 0.0, 3.0 * q_g
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if head(m) > h_g:
            lo = m
        else:
            hi = m
    dh = abs(0.5 * (lo + hi) / q_g - 1.0) - tol["tq"]
    v_head = max(0.0, min(dv, dh))
    lo, hi = 1e-9, 5.0 * q_g
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if head(m) - h_g / q_g * m > 0:
            lo = m
        else:
            hi = m
    qi = 0.5 * (lo + hi)
    H, _, _, P, _, _ = model.curves(qi, 1.0, rho)
    eta = rho * 9.80665 * qi * float(H) / float(P)
    v_eta = max(0.0, eta_g * (1.0 + tol["teta"]) - eta) / eta_g
    xs = np.linspace(0.0, 1.6, 60)
    _, dg = model._g(xs)
    v_mono = max(0.0, float(np.max(dg)) + 1e-6)
    return float(v_head + v_eta + v_mono)


def iso_member(model, q_g, h_g, eta_g, p2) -> bool:
    from opsim.pump import is_monotone

    return bool(passes_iso9906(model, q_g, h_g, eta_g, "2B", p2_max_w=p2) and is_monotone(model))


def shrink_to_member(cat_model, ab: AsBuilt, q_g, h_g, eta_g, p2):
    """Project a non-member as-built deviation onto the 2B set by shrinking it towards the catalogue curve
    (bisection on the shrink factor). Returns (AsBuilt, factor)."""
    def at(lam):
        return AsBuilt(**{k: (1.0 if k[0] == "f" else 0.0) + lam * (getattr(ab, k) - (1.0 if k[0] == "f" else 0.0))
                          for k in AB_NAMES})

    if iso_member(cat_model.with_asbuilt(ab), q_g, h_g, eta_g, p2):
        return ab, 1.0
    lo, hi = 0.0, 1.0
    for _ in range(30):
        m = 0.5 * (lo + hi)
        if iso_member(cat_model.with_asbuilt(at(m)), q_g, h_g, eta_g, p2):
            lo = m
        else:
            hi = m
    return at(lo), lo


def monotone_margin(model, x_max: float = 1.6) -> float:
    """How far an as-built curve is from failing 'strictly falling' (row 4, G): -max(dg/dx) on is_monotone's grid
    (positive: falling everywhere; near 0: the row binds)."""
    xs = np.linspace(0.0, x_max, 400)
    _, dg = model._g(xs)
    return float(-np.max(dg))


__all__ = ["Param", "families", "setting_family", "slip_free", "slip_box", "basis_of", "row_of", "PARAM_ROWS",
           "PRIMARY_SETTINGS", "TIGHT", "monotone_margin", "asbuilt_box", "p2_max", "guarantee", "iso_violation",
           "iso_member", "shrink_to_member", "AB_NAMES", "replace"]
