import numpy as np
import pytest

from opsim.hydraulics import Pipe
from opsim.pump import Motor, PumpModel, fit_catalogue, synth_catalogue
from opsim.pumpunit import PumpUnit


@pytest.fixture(scope="session")
def catalogue_fit():
    rng = np.random.default_rng(42)
    cat = synth_catalogue(rng, 250.0, 40.0, 2900.0, n_points=7, name="P")
    return cat, fit_catalogue(cat)


@pytest.fixture(scope="session")
def pump_model(catalogue_fit):
    cat, fit = catalogue_fit
    return PumpModel.from_fit(fit, cat)


def make_unit(model, name="P1", drive=None, n_fl=2955.0, p_rated=45e3):
    return PumpUnit(name=name, pump=model, motor=Motor(p_rated=p_rated, poles=2, n_fl=n_fl,
                                                        eff=(0.90, 0.93, 0.94, 0.94)),
                    suction=Pipe(8.0, 0.3, 0.05e-3, k_minor=0.8), discharge=Pipe(6.0, 0.25, 0.05e-3, k_minor=0.6),
                    drive=drive, k_strainer=1.0, k_check=1.5, z_eye=-1.0)


@pytest.fixture
def unit(pump_model):
    return make_unit(pump_model)
