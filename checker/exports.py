"""Both worlds' exports: the numbers behind one certificate's agreement test, written as gzip-compressed JSON.

A certificate claims that its world (the "certificate world") and the whole world agree on everything the task shows.
The test compares, for each observed tag (one historian signal) and each export interval (one row of the shown
historian), two noise-free means: the whole world's and the certificate world's. "Noise-free" means the sensor's
reading of the simulated true value, without the random noise of a realisation. The whole world's sigma is the noise
spread that the test divides by.

The frozen labeller computes these numbers in memory and keeps none of them. ``verify_certs.py`` records them while
the frozen ``verify()`` runs, and this module writes them out. Nothing here changes a number: every array is read from
the labeller's own objects (``Metric.star_mu``, ``Metric.star_sig``, ``Metric.means``, ``Metric._columns``).

Both means use the whole world's sensor realisations. ``whole_world_mean`` (``Metric.star_mu``) reads them as they are,
with any sensor fault the whole world has. ``certificate_world_mean`` (``Metric.means``) reads them with those faults
removed, and adds the certificate's sensor fault when the certificate fixes one. A sensor fault that the test fits
(a profiled one) enters only as the profile column ``fault``.

With a file written here, the agreement number can be re-computed without the simulator:

    z = (certificate_world_mean + columns @ x - whole_world_mean) / whole_world_sigma

on the rows where ``in_bundle`` is 1 and the sigma is above 0, with ``x`` the certificate's ``profiled_bias`` for
the tag, in the order of ``profile.names``. The KL number is half the sum of z squared over all tags. Exact tags
(``exact`` true) have no profile columns. Each file reports this sum (``kl_from_this_file``), once with the biases
the certificate records and once with the biases ``verify()`` recomputed, next to the KL it should equal. The
hand-built certificate records no biases, so only the second sum exists for it.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import os

SCHEMA = "worldparts-export/1"


def _floats(a, stats):
    """A list of Python floats; non-finite values become None (counted in ``stats``)."""
    out = []
    for v in a.tolist() if hasattr(a, "tolist") else list(a):
        v = float(v)
        if math.isfinite(v):
            out.append(v)
        else:
            out.append(None)
            stats["non_finite"] = stats.get("non_finite", 0) + 1
    return out


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if hasattr(x, "tolist"):
        return _jsonable(x.tolist())
    if isinstance(x, bool) or x is None or isinstance(x, (int, str)):
        return x
    if isinstance(x, float) or hasattr(x, "__float__"):
        v = float(x)
        return v if math.isfinite(v) else str(v)
    return str(x)


def build(np, metric, world, sensor, cert, cert_sha256, cert_release_path, package_id, recomputed):
    """The export of one certificate as a JSON-ready dict.

    ``metric``: the labeller's full-grid ``Metric`` of the whole world (the one ``verify()`` used); ``world``: the
    certificate world as the labeller's builder simulated it; ``sensor``: the sensor-fault argument ``verify()``
    passed (a profiled or a fixed sensor fault, or None); ``recomputed``: the labeller's report of that world."""
    stats = {}
    grid = metric.grid
    mw = metric.means(world, sensor=sensor)
    recorded_bias = cert.get("profiled_bias") or {}
    recomputed_bias = recomputed.get("profiled") or {}
    tags = []
    kl_rec, kl_new = 0.0, 0.0  # the agreement number from this file's arrays, with each set of biases
    missing_bias = []
    for s in metric.sensors:
        tag = s.tag
        info = metric.tags[tag]
        mu_w, tr = mw[tag]
        mu, sig = metric.star_mu[tag], metric.star_sig[tag]
        mask = np.asarray(info["mask"], bool)
        entry = dict(tag=tag, kind=str(info["kind"]), exact=bool(info["exact"]), decimals=int(s.decimals),
                     span_width=float(s.span_width), deadband_frac=float(metric.state.hist.deadband_frac),
                     deadband=float(metric.state.hist.deadband_frac) * float(s.span_width),
                     sigma_exact=float(info["sig_exact"]), bias_kind=str(info["bias"]),
                     in_bundle=[int(v) for v in mask.tolist()],
                     whole_world_mean=_floats(mu, stats), whole_world_sigma=_floats(sig, stats),
                     certificate_world_mean=_floats(mu_w, stats))
        ok = mask & (sig > 0)
        z_rec = z_new = (mu_w - mu)
        if not info["exact"]:
            A, lb, ub, names = metric._columns(tag, tr, sensor)
            if A is not None:
                entry["profile"] = dict(names=list(names), lower=_floats(lb, stats), upper=_floats(ub, stats),
                                        columns={n: _floats(A[:, j], stats) for j, n in enumerate(names)})
            # a tag without a usable row has no profiled bias (the labeller fits none) and adds nothing to KL
            if A is not None and ok.any():
                xb = recorded_bias.get(tag)
                if xb is None or any(n not in xb for n in names):
                    missing_bias.append(tag)
                else:
                    z_rec = z_rec + A @ np.array([float(xb[n]) for n in names])
                xn = recomputed_bias.get(tag)
                if xn is not None and all(n in xn for n in names):
                    z_new = z_new + A @ np.array([float(xn[n]) for n in names])
        z_rec, z_new = z_rec[ok] / sig[ok], z_new[ok] / sig[ok]
        kl_rec += 0.5 * float(z_rec @ z_rec)
        kl_new += 0.5 * float(z_new @ z_new)
        tags.append(entry)
    rec_kl = float((cert.get("metric") or {}).get("kl", float("nan")))
    new_kl = float(recomputed.get("kl", float("nan")))

    def rel(a, b):
        """|a - b| / |b|; None when it is undefined (b is 0 and a is not, or a number is not finite)."""
        if not (math.isfinite(a) and math.isfinite(b)):
            return None
        if b == 0:
            return 0.0 if a == 0 else None
        return abs(a - b) / abs(b)

    doc = dict(
        schema=SCHEMA,
        about=("Both worlds' noise-free export-interval means for one certificate, with the whole world's sigma and "
               "the profile columns of each tag. See checker/exports.py for the definitions."),
        certificate=dict(path=cert_release_path, sha256=cert_sha256, role=cert.get("role"),
                         setting=cert.get("setting")),
        whole_world=dict(pickle_sha256=cert["w_star"]["sha256"], draw_id=cert["w_star"].get("draw_id"),
                         version=cert["w_star"].get("version"),
                         historian_sha256=cert["w_star"].get("historian_sha256")),
        labeller_package=package_id,
        grid=dict(n_intervals=int(grid.n), interval_s=int(grid.avg), t_s=_floats(grid.t_int, stats)),
        sensor_argument=_jsonable(sensor),
        recorded=dict(kl=rec_kl, power=(cert.get("metric") or {}).get("power"),
                      profiled_bias=_jsonable(recorded_bias)),
        recomputed=dict(kl=recomputed.get("kl"), kl_pilot=recomputed.get("kl_pilot"),
                        kl_unprofiled=recomputed.get("kl_unprofiled"), power=recomputed.get("power"),
                        profiled_bias=_jsonable(recomputed.get("profiled") or {})),
        kl_from_this_file=dict(
            with_recorded_bias=None if missing_bias else kl_rec,
            relative_difference_to_recorded_kl=None if missing_bias else rel(kl_rec, rec_kl),
            tags_without_recorded_bias=missing_bias,
            with_recomputed_bias=kl_new, relative_difference_to_recomputed_kl=rel(kl_new, new_kl)),
        tags=tags,
        non_finite_values=stats.get("non_finite", 0),
    )
    return doc


def write(doc, out_dir, name):
    """Write ``doc`` as ``<out_dir>/<name>`` (gzip, no file name or time in the header, so the bytes repeat)."""
    raw = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    gz = gzip.compress(raw, compresslevel=9, mtime=0)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(gz)
    os.replace(tmp, path)
    return dict(file=name, sha256=hashlib.sha256(gz).hexdigest(), bytes=len(gz), json_bytes=len(raw))
