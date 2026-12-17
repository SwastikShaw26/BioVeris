"""Biological Model Registry — BioVeris Phase 2.

Registry of verified SBML models with metadata, parameter bounds,
and simulation dispatch. No unverified licences or scientific claims.
"""

from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import tellurium as tr

# ---------------------------------------------------------------------------
# Model licence status
# ---------------------------------------------------------------------------

class LicenceStatus(Enum):
    PUBLIC_DOMAIN = "public_domain"
    OPEN_SOURCE = "open_source"
    VERIFIED_RESTRICTIVE = "verified_restrictive"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Model metadata dataclass
# ---------------------------------------------------------------------------

@dataclass
class ModelInfo:
    model_id: str
    name: str
    description: str
    version: str
    source: str  # SBML string or file path
    licence: LicenceStatus
    parameters: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def validate_parameter(self, name: str, value: float) -> bool:
        """Return True if *value* is within declared bounds for *name*."""
        if name not in self.parameters:
            return True  # no bounds declared → allow any float
        bounds = self.parameters[name]
        lo = bounds.get("min", float("-inf"))
        hi = bounds.get("max", float("inf"))
        if "min" in bounds and value < lo:
            return False
        if "max" in bounds and value > hi:
            return False
        return True


# ---------------------------------------------------------------------------
# In-memory registry (Phase 2 MVP; persisted by DB in Phase 4)
# ---------------------------------------------------------------------------

_MODEL_REGISTRY: Dict[str, ModelInfo] = {}


def register(model: ModelInfo) -> None:
    """Register a model in the global registry."""
    _MODEL_REGISTRY[model.model_id] = model


def get(model_id: str) -> Optional[ModelInfo]:
    """Return ModelInfo or None."""
    return _MODEL_REGISTRY.get(model_id)


def list_models() -> List[ModelInfo]:
    """Return all registered models."""
    return list(_MODEL_REGISTRY.values())


# ---------------------------------------------------------------------------
# Pre-registered model: Michaelis–Menten enzyme kinetics
# SBML shipped as backend/minimal_sbml.xml (validated with tellurium).
# Licence: SBML standard; no clinical validation claimed.
# ---------------------------------------------------------------------------

_MM_MODEL_ID = "mm_ktn"

# ---------------------------------------------------------------------------
# Pre-registered model: Michaelis–Menten enzyme kinetics
# SBML shipped as backend/minimal_sbml.xml (validated with tellurium).
# Hucka et al., Bioinformatics 2003, DOI 10.1093/bioinformatics/btg015
# Licence: PUBLIC_DOMAIN — no clinical validation claimed.
# ---------------------------------------------------------------------------

_MM_MODEL = ModelInfo(
    model_id=_MM_MODEL_ID,
    name="Michaelis-Menten Kinetics",
    description="Standard enzyme kinetics model with one substrate and one product",
    version="1.0",
    source=str(Path(__file__).resolve().parent / "minimal_sbml.xml"),
    licence=LicenceStatus.PUBLIC_DOMAIN,
)


def register_mm_ktn() -> None:
    """Register the mm_ktn model in the global registry."""
    register(_MM_MODEL)


def _load_rm() -> tr.ExtendedRoadRunner:
    """Load the minimal SBML model into RoadRunner."""
    from pathlib import Path
    sbml_path = Path(__file__).resolve().parent / "minimal_sbml.xml"
    return tr.loadSBMLModel(str(sbml_path))


# Register the model immediately so it's available on import
register_mm_ktn()


# ---------------------------------------------------------------------------
# Simulation dispatch — fresh RoadRunner per call (no shared mutable state)
# ---------------------------------------------------------------------------

def run_simulation(
    model_id: str = _MM_MODEL_ID,
    t_final: float = 20.0,
    steps: int = 100,
    parameter_overrides: Optional[Dict[str, float]] = None,
) -> dict:
    """Run a deterministic simulation and return frontend-compatible JSON.

    Each invocation loads the SBML file freshly so runs do not share
    mutable solver state.
    """
    rm = _load_rm()

    # Apply parameter overrides before simulation
    if parameter_overrides:
        for pname, pval in parameter_overrides.items():
            if hasattr(rm, pname):
                setattr(rm, pname, pval)
            else:
                raise ValueError(f"Parameter '{pname}' not available in model '{model_id}'")

    # Run simulation and read species from the simulator's own result columns
    data = rm.simulate(0, t_final, steps)
    t = data[:, 0]
    species_data = {
        str(col).strip("[]"): [float(v) for v in data[:, i]]
        for i, col in enumerate(data.colnames)
        if str(col) != "time"
    }

    result = {
        "model_id": model_id,
        "t_final": t_final,
        "steps": steps,
        "time": [float(tt) for tt in t],
        "species": species_data,
    }
    return result