"""EN-04 hypothetical thermal-system evaluation; no actuator interfaces."""

from .model import ThermalPlant, ThermalScenario, simulate
from .surrogate import fit_surrogate
from .envelope import export_flexibility, validate_trajectory

__all__ = ["ThermalPlant", "ThermalScenario", "simulate", "fit_surrogate",
           "export_flexibility", "validate_trajectory"]
__version__ = "0.1.0"
