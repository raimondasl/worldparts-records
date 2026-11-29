"""Steps 1-2 of the decision (AVMIN.md section 10.1): parse, build the operating log, masks, noise and worlds."""

from __future__ import annotations

import hashlib

import numpy as np

from ..fit.noise import build_masks
from ..model.drivers import build_log
from ..model.nuisance import TIGHT
from ..model.uvblock import UVBlock
from ..model.world import make_world
from ..speedups import resolve


class Context:
    """The worlds of one decide. The first setting is the primary one (decide.pipeline: 'documented' since H3b,
    owner decision OD1 (b); 'wide' in build 5's runs, decide --setting both). With the documented setting primary, a
    world at its second-answer band ('tight': the grid code's +-0.05 Hz, slip at print) is built too, so the
    model-based masks and the VFD input variance reach it (Search writes them into every world); it is fitted only
    in the band check of a rejection."""

    def __init__(self, bundle, settings=("wide", "narrow"), speedups=None):
        b = bundle
        settings = tuple(settings)
        self.primary = settings[0]
        if self.primary == "documented" and TIGHT not in settings:
            settings = settings + (TIGHT,)
        self.settings = settings
        self.speedups = resolve(speedups)
        self.b = b
        self.ticket = b.ticket
        self.log = build_log(b)
        steady = np.flatnonzero(self.log.on.any(axis=0) & self.log.in_service)
        valid, noise, counts, all_bad, driver_bad = build_masks(b.hist, b.instruments, self.log.event_rows, steady)
        self.valid, self.noise, self.counts, self.all_bad, self.driver_bad = valid, noise, counts, all_bad, driver_bad
        self.world = {}
        self.uv = {}
        for s in settings:
            self.world[s] = make_world(b, self.log, valid.copy(), noise, all_bad, s, driver_bad)
            self.world[s].batch_jacobian = self.speedups["batch_jacobian"]
            if b.archetype == "train" and self.world[s].uv_tag is not None:
                self.uv[s] = UVBlock(self.world[s], s)
        h = hashlib.sha256()
        for k in sorted(b.files.sha256):
            h.update(k.encode() + b.files.sha256[k].encode())
        self.seed_bytes = h.digest()
        self.assumptions = list(b.doc.assumptions) + list(self.world[self.primary].assumptions)
        self.counts["frozen_cmd_rows"] = int(getattr(self.world[self.primary], "frozen_cmd_rows", 0))
        self.counts["frozen_cmd_step_rows"] = int(getattr(self.world[self.primary], "frozen_cmd_step_rows", 0))
