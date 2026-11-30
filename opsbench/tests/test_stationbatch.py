"""agentview.model.stationbatch (speed-up A): many cases of one station in one call, a separate entry point to opsim's
station solve (it lives in agentview/ so that opsim/ stays byte-identical; the generator never calls it).

Every case of a batch must give exactly the bits of its own ``simulate_station`` call: the batch stacks the cases'
time steps on one element axis and gives every element its own parameters, but each element follows the arithmetic of
the single call, and every iteration whose stop is decided over all elements (the motor-slip Newton loop) stops per
case, where the case's own call would have stopped."""
from dataclasses import replace

import numpy as np
import pytest

import agentview.model.stationbatch as sb
import opsim.station as station
from agentview.model.stationbatch import simulate_station_batch
from opsim.design import random_station, station_drivers
from opsim.pumpunit import UnitCondition
from opsim.station import StationCondition, simulate_station


def _base(seed, n_units, n_duty, N=300, dt=600.0, faulty=True):
    rng = np.random.default_rng(seed)
    st, info = random_station(rng, n_units=n_units, n_duty=n_duty)
    drv = station_drivers(rng, st, info, N, dt=dt)
    cond = None
    if faulty:
        ucs = tuple(UnitCondition(w=rng.uniform(0, 0.1), c_cv=rng.uniform(0, 1e-3) * st.units[0].discharge.area,
                                  k_block=rng.uniform(0, 3)) for _ in st.units)
        cond = StationCondition(units=ucs, c_leak=rng.uniform(0, 1e-4) * st.main1.area * 100,
                                beta_leak=rng.uniform(0.5, 1.0), valve_k=rng.uniform(0.5, 1.0),
                                scaling=rng.uniform(0, 3))
    return st, drv, cond


def _pipe(p, f=1.0, u=None):
    return replace(p, roughness=p.roughness * f, u_minor=p.u_minor if u is None else u)


def _variants(st, drv, cond):
    """The base case and cases that move every parameter a Jacobian column of AV-min can move: roughness and
    minor-loss multipliers of every pipe, the strainer and check-valve multipliers, a pump's as-built curve, a motor's
    full-load speed (the documented setting's slip leaf), the driver levels, temperature and frequency, every fault
    parameter (a second leak exponent among them)."""
    cond = cond or StationCondition()
    h = 1e-6
    u0 = st.units[0]
    ab = u0.pump.asbuilt
    out = [(st, drv, cond)]
    units = tuple(replace(u, suction=_pipe(u.suction, 1 + h), discharge=_pipe(u.discharge, 1 + h)) for u in st.units)
    out.append((replace(st, units=units), drv, cond))
    units = tuple(replace(u, suction=_pipe(u.suction, u=1.0 + h), u_strainer=1.0 + h) for u in st.units)
    out.append((replace(st, units=units), drv, cond))
    units = tuple(replace(u, discharge=_pipe(u.discharge, u=1.0 - h), u_check=1.0 - h) for u in st.units)
    out.append((replace(st, units=units), drv, cond))
    out.append((replace(st, main1=_pipe(st.main1, 1 + h), main2=_pipe(st.main2, 1 + h),
                        outlet=_pipe(st.outlet, 1 + h)), drv, cond))
    out.append((replace(st, main1=_pipe(st.main1, u=1 + h), main2=_pipe(st.main2, u=1 + h),
                        outlet=_pipe(st.outlet, u=1 + h)), drv, cond))
    for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
        ab2 = replace(ab, **{k: getattr(ab, k) + h})
        out.append((replace(st, units=(replace(u0, pump=u0.pump.with_asbuilt(ab2)),) + st.units[1:]), drv, cond))
    # the documented setting's slip leaf (AV-min, H3b): a motor's full-load speed, as agentview's motor_at moves it
    for i, ks in ((0, 1.0 + h), (len(st.units) - 1, 0.8)):
        u = st.units[i]
        m = u.motor
        ns = float(m.n_sync(m.f_nom))
        units = list(st.units)
        units[i] = replace(u, motor=replace(m, n_fl=ns - ks * (ns - m.n_fl)))
        out.append((replace(st, units=tuple(units)), drv, cond))
    out.append((st, replace(drv, z_src=drv.z_src + 1e-3), cond))
    out.append((st, replace(drv, z_res=drv.z_res - 1e-3), cond))
    out.append((st, replace(drv, t_c=drv.t_c + 1e-2), cond))
    out.append((st, replace(drv, f=drv.f * (1 + h)), cond))
    ucs = list(cond.units) + [UnitCondition()] * (len(st.units) - len(cond.units))
    for k, v in (("w", 0.02), ("trim", 0.97), ("k_slow", 0.98), ("k_block", 1.0), ("c_cv", 1e-4)):
        u2 = list(ucs)
        u2[-1] = replace(u2[-1], **{k: v})
        out.append((st, drv, replace(cond, units=tuple(u2))))
    out.append((st, drv, replace(cond, valve_k=0.9 * float(cond.valve_k))))
    out.append((st, drv, replace(cond, scaling=2.5)))
    out.append((st, drv, replace(cond, c_leak=float(cond.c_leak) * 1.5 + 1e-6)))
    out.append((st, drv, replace(cond, beta_leak=0.62)))
    out.append((st, drv, replace(cond, dz_src=-0.2)))
    return out


def _same(a, b):
    assert a.t.tobytes() == b.t.tobytes()
    assert sorted(a.keys()) == sorted(b.keys())
    for k in a.keys():
        assert np.asarray(a[k]).tobytes() == np.asarray(b[k]).tobytes(), k
    assert a.info == b.info


@pytest.mark.parametrize("seed,n_units,n_duty", [(0, 3, 2), (1, 2, 1), (2, 1, 1), (3, 3, 1)])
def test_batch_gives_every_case_the_bits_of_its_own_call(seed, n_units, n_duty):
    cases = _variants(*_base(seed, n_units, n_duty))
    stats = {}
    got = simulate_station_batch(cases, stats=stats)
    assert stats["batched"], stats
    for case, g in zip(cases, got, strict=True):
        _same(g, simulate_station(*case))


def test_batch_keeps_the_coarse_warm_start_per_case(monkeypatch):
    """Large subsets are warm-started from a coarse pre-solve of every k-th step (station.COARSE_MIN). A batch decides
    and samples that per case, never over the stacked steps. The batch takes the threshold from opsim.station."""
    assert sb.COARSE_MIN == station.COARSE_MIN == 3000
    monkeypatch.setattr(station, "COARSE_MIN", 500)  # the single call samples every (size // 500)-th step
    monkeypatch.setattr(sb, "COARSE_MIN", 500)  # the batch's own name for it
    names, warm = [], []
    real_rtsafe, real_header = sb.rtsafe, sb._header_solve

    def rts(*a, **k):
        names.append(k.get("name", ""))
        return real_rtsafe(*a, **k)

    def hdr(*a, **k):
        warm.append(k.get("warm", True))
        return real_header(*a, **k)

    monkeypatch.setattr(sb, "rtsafe", rts)
    monkeypatch.setattr(sb, "_header_solve", hdr)
    for seed, nu_, nd in ((1, 2, 1), (0, 3, 2)):  # one duty pump: the lead root; two: the header root
        st, drv, cond = _base(seed, nu_, nd, N=1300)
        short = replace(drv, t=drv.t[:400], t_c=drv.t_c[:400], z_src=drv.z_src[:400], z_res=drv.z_res[:400],
                        on=drv.on[:, :400], f=drv.f[:, :400], u_valve=drv.u_valve[:400])
        cases = _variants(st, drv, cond)[:4] + [(st, short, cond)]  # the short case is below the threshold
        stats = {}
        got = simulate_station_batch(cases, stats=stats)
        assert stats["batched"]
        for case, g in zip(cases, got, strict=True):
            _same(g, simulate_station(*case))
    assert any(n.endswith("lead (coarse)") for n in names)
    assert False in warm


def test_batch_of_one_station_with_cases_of_different_lengths():
    st, drv, cond = _base(1, 2, 1)
    k = 170
    short = replace(drv, t=drv.t[:k], t_c=drv.t_c[:k], z_src=drv.z_src[:k], z_res=drv.z_res[:k], on=drv.on[:, :k],
                    f=drv.f[:, :k], u_valve=drv.u_valve[:k])
    cases = [(st, drv, cond), (st, short, cond), (replace(st, main1=_pipe(st.main1, 1.001)), short, cond)]
    stats = {}
    got = simulate_station_batch(cases, stats=stats)
    assert stats["batched"]
    for case, g in zip(cases, got, strict=True):
        _same(g, simulate_station(*case))


def test_batch_falls_back_to_single_calls_where_it_cannot_stack():
    """Stations that differ in more than the per-element parameters, and steps with the isolated pocket (pumps off,
    valve shut: a time-stepped state), are solved one case at a time: the same bits, by the same code."""
    st, drv, cond = _base(0, 2, 1)
    st2, drv2, cond2 = _base(1, 2, 1)
    stats = {}
    got = simulate_station_batch([(st, drv, cond), (st2, drv2, cond2)], stats=stats)
    assert not stats["batched"] and "structure" in stats["why"]
    _same(got[0], simulate_station(st, drv, cond))
    _same(got[1], simulate_station(st2, drv2, cond2))
    on = drv.on.copy()
    u = drv.u_valve.copy()
    on[:, 100:106] = False
    u[99:107] = 0.0
    hold = replace(drv, on=on, u_valve=u)
    cases = [(st, hold, cond), (replace(st, main1=_pipe(st.main1, 1.001)), hold, cond)]
    got = simulate_station_batch(cases, stats=stats)
    assert not stats["batched"] and "pocket" in stats["why"]
    for case, g in zip(cases, got, strict=True):
        _same(g, simulate_station(*case))


def test_any_failure_of_the_stacked_solve_falls_back_to_single_calls(monkeypatch):
    """Whatever goes wrong in the stacked solve (here an unexpected TypeError), every case is solved alone: the same
    bits, and stats says why. A caller that treats any exception of a single call as that case's failure (AV-min's
    Problem) keeps that behaviour."""
    st, drv, cond = _base(1, 2, 1, N=80)
    cases = _variants(st, drv, cond)[:3]

    def boom(*a, **k):
        raise TypeError("unexpected")

    monkeypatch.setattr(sb, "_solve", boom)
    stats = {}
    got = simulate_station_batch(cases, stats=stats)
    assert not stats["batched"] and "TypeError" in stats["why"]
    for case, g in zip(cases, got, strict=True):
        _same(g, simulate_station(*case))


def test_a_failing_case_fails_alone():
    """errors='return': a case whose own call raises gets that exception in its slot; every other case its result.
    errors='raise' (the default) raises it, as a loop of single calls would."""
    st, drv, cond = _base(0, 2, 1)
    bad = replace(drv, f=np.where(drv.on, -1.0, drv.f))  # a running pump at a non-positive frequency
    cases = [(st, drv, cond), (st, bad, cond), (replace(st, main1=_pipe(st.main1, 1.001)), drv, cond)]
    got = simulate_station_batch(cases, errors="return")
    assert isinstance(got[1], ValueError)
    _same(got[0], simulate_station(*cases[0]))
    _same(got[2], simulate_station(*cases[2]))
    with pytest.raises(ValueError):
        simulate_station_batch(cases)


def test_slip_iteration_stops_per_case(monkeypatch):
    """The motor-slip Newton loop stops when every element of the call has converged. In a batch it stops per case:
    a case that converges early is not iterated further because another case needs more steps (an extra Newton step at
    a converged point can move the last bit)."""
    st, drv, cond = _base(0, 3, 2, N=120)
    cases = _variants(st, drv, cond)[:3]
    cases.append((st, drv, replace(cond, units=(UnitCondition(k_slow=0.9),) + tuple(cond.units[1:]))))
    got = sb.simulate_station_batch(cases)
    for case, g in zip(cases, got, strict=True):
        _same(g, simulate_station(*case))


def test_the_batch_rejects_bad_arguments():
    st, drv, cond = _base(2, 1, 1, N=50)
    assert simulate_station_batch([]) == []
    with pytest.raises(ValueError):
        simulate_station_batch([(st, drv, cond)], errors="ignore")
    # a single case is solved by simulate_station itself
    stats = {}
    (one,) = simulate_station_batch([(st, drv, None)], stats=stats)
    _same(one, simulate_station(st, drv))
