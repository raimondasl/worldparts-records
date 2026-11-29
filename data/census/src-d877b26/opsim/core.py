"""Shared containers: per-step contexts, simulation results."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def bcast(v, n: int) -> np.ndarray:
    """Broadcast a scalar or length-n array to a float array of length n (copy)."""
    a = np.asarray(v, dtype=float)
    if a.ndim == 0:
        return np.full(n, float(a))
    if a.shape != (n,):
        raise ValueError(f"expected shape ({n},), got {a.shape}")
    return a.astype(float, copy=True)


def bcast_bool(v, n: int) -> np.ndarray:
    a = np.asarray(v, dtype=bool)
    if a.ndim == 0:
        return np.full(n, bool(a))
    if a.shape != (n,):
        raise ValueError(f"expected shape ({n},), got {a.shape}")
    return a.copy()


class Ctx:
    """A bag of per-step arrays (all of one length) that can be sliced consistently."""

    def __init__(self, **arrays):
        self.__dict__["_d"] = dict(arrays)

    def __getattr__(self, k):
        try:
            return self._d[k]
        except KeyError as e:
            raise AttributeError(k) from e

    def __setattr__(self, k, v):
        self._d[k] = v

    def take(self, idx) -> Ctx:
        out = {}
        for k, v in self._d.items():
            if isinstance(v, np.ndarray) and v.ndim >= 1:
                out[k] = v[..., idx] if v.ndim > 1 else v[idx]
            else:
                out[k] = v
        return Ctx(**out)

    def keys(self):
        return self._d.keys()

    def sub(self, idx) -> Ctx:
        """``self`` when idx is None, else a sliced copy."""
        return self if idx is None else self.take(idx)

    def put(self, idx, other: Ctx, keys) -> None:
        """Write fields of a sliced copy back into this context."""
        for k in keys:
            if k in other.keys():
                if idx is None:
                    self._d[k] = other._d[k]
                else:
                    self._d[k][idx] = other._d[k]


@dataclass
class SimResult:
    """Output of an archetype simulation: time grid (s) and named signals (SI units).

    Signal naming: plain names for plant-level quantities, '<unit>.<quantity>' per component.
    Heads are piezometric heads in m above the site datum; flows m3/s; powers W; speeds rpm.
    """

    t: np.ndarray
    signals: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)

    def __getitem__(self, k):
        return self.signals[k]

    def keys(self):
        return self.signals.keys()
