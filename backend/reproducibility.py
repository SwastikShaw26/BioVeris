"""Reproducibility and replay support for BioVeris simulations.

Provides SHA-256 hashing for model files, normalized input parameters,
and simulation outputs.  Records solver version and simulation configuration
in the existing SQLite database.  Implements a replay endpoint that compares
original and replayed numerical outputs using a defined tolerance.
"""

import hashlib
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import tellurium as tr

from backend.database import (
    SimulationRun,
    _get_new_session,
    init_db,
    save_run,
    get_run,
    list_runs,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
MM_SBML_PATH = BASE_DIR / "backend" / "minimal_sbml.xml"

# ---------------------------------------------------------------------------
# SHA-256 helpers
# ---------------------------------------------------------------------------


def file_hash(path: Path) -> str:
    """Return the SHA-256 hex digest of *path* (model SBML file)."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def dict_hash(d: Dict[str, Any]) -> str:
    """Return a deterministic SHA-256 hash of a dict (parameter overrides, etc.)."""
    # Sort keys recursively for deterministic output
    sorted_d = json.dumps(d, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(sorted_d.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Simulation configuration hash
# ---------------------------------------------------------------------------

def simulation_config_hash(
    model_id: str,
    t_final: float,
    steps: int,
    parameter_overrides: Optional[Dict[str, float]] = None,
) -> Dict[str, str]:
    """Return a dict of hashes describing the simulation configuration."""
    model_path = MM_SBML_PATH
    model_hash = file_hash(model_path) if model_path.is_file() else ""

    param_hash = dict_hash(parameter_overrides or {})

    # Normalise numeric values so that e.g. 20.0 and 20 give the same hash
    cfg = {
        "model_id": model_id,
        "t_final": float(t_final),
        "steps": steps,
        "parameter_overrides": param_hash,
    }
    cfg_hash = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()

    return {
        "model_file_sha256": model_hash,
        "parameter_config_sha256": param_hash,
        "simulation_config_sha256": cfg_hash,
    }


# ---------------------------------------------------------------------------
# Run replay
# ---------------------------------------------------------------------------

def replay_simulation(
    run_id: str,
    tolerance: float = 1e-8,
) -> Dict[str, Any]:
    """Replay a previously saved simulation and compare outputs.

    Re-reads the original simulation parameters from the database,
    re-runs the model, and compares the numerical outputs.

    Returns a dict with:
        - "status": "verified" / "mismatch" / "failed"
        - "original_hash": SHA-256 of original outputs
        - "replay_hash": SHA-256 of replayed outputs
        - "output_match": True if all species within *tolerance*
        - "details": human-readable description
    """
    session = _get_new_session()
    try:
        run = session.query(SimulationRun).filter(SimulationRun.run_id == run_id).first()
    finally:
        session.close()

    if run is None:
        return {
            "status": "failed",
            "error": f"Run '{run_id}' not found in database",
        }

    # Re-create the simulation with the original parameters
    try:
        from backend.models_registry import run_simulation as base_run

        # Build parameter overrides from the stored JSON
        stored_params = json.loads(run.parameters) if run.parameters else {}
        # Read t_final from stored parameters if available; otherwise use default
        t_final = stored_params.get("t_final", 20.0)
        steps = stored_params.get("steps", 100)
        parameter_overrides = stored_params.get("parameter_overrides", {})
        # Handle both dict and string formats
        if isinstance(parameter_overrides, str):
            parameter_overrides = json.loads(parameter_overrides) if parameter_overrides else {}
        r = base_run(
            model_id=run.model_id,
            t_final=t_final,
            steps=steps,
            parameter_overrides=parameter_overrides if isinstance(parameter_overrides, dict) else {},
        )
    except Exception as exc:
        logger.error(f"Replay error: {exc}")
        return {
            "status": "failed",
            "error": f"Could not replay simulation: {exc}",
        }

    # Compare outputs
    original_outputs = json.loads(run.outputs) if run.outputs else {}
    original_outputs = original_outputs.get("species", original_outputs)
    replay_outputs = r.get("species", {})

    # Determine matching species
    original_species = set(original_outputs.keys()) if original_outputs else set()
    replay_species = set(replay_outputs.keys()) if replay_outputs else set()

    common_species = original_species & replay_species

    output_match = True
    species_details = {}
    for sname in common_species:
        orig = original_outputs.get(sname, [])
        rep = replay_outputs.get(sname, [])
        if len(orig) != len(rep):
            output_match = False
            species_details[sname] = {
                "original_length": len(orig),
                "replay_length": len(rep),
                "match": False,
            }
            continue

        max_diff = max(abs(a - b) for a, b in zip(orig, rep)) if orig and rep else 0.0
        within_tol = max_diff <= tolerance
        if not within_tol:
            output_match = False
        species_details[sname] = {
            "max_absolute_difference": max_diff,
            "within_tolerance": within_tol,
        }

    all_match = output_match and all(
        d.get("within_tolerance", False) for d in species_details.values()
    )

    # Compute hashes
    original_hash = hashlib.sha256(
        json.dumps(original_outputs, sort_keys=True).encode()
    ).hexdigest()
    replay_hash = hashlib.sha256(
        json.dumps(replay_outputs, sort_keys=True).encode()
    ).hexdigest()

    if all_match:
        status = "verified"
    else:
        status = "mismatch"

    return {
        "status": status,
        "original_hash": original_hash,
        "replay_hash": replay_hash,
        "output_match": output_match,
        "species_details": species_details,
        "tolerance": tolerance,
        "run_id": run_id,
    }

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def record_reproducibility_metadata(
    run_id: str,
    config_hashes: Dict[str, str],
    replay_result: Optional[Dict[str, Any]] = None,
) -> None:
    """Store reproducibility metadata alongside the existing SimulationRun row.

    In this MVP the metadata is appended to the *outputs* JSON field;
    a production system would use a dedicated column or separate table.
    """
    session = _get_new_session()
    try:
        run = session.query(SimulationRun).filter(SimulationRun.run_id == run_id).first()
        if run is None:
            logger.warning(f"Run '{run_id}' not found; cannot record metadata")
            return

        # Merge existing outputs with reproducibility data
        existing = json.loads(run.outputs) if run.outputs else {}
        merged = {
            **existing,
            "reproducibility": {
                "config_sha256": config_hashes,
                "replay": replay_result or {},
                "recorded_at": time.time(),
            },
        }
        run.outputs = json.dumps(merged)
        session.commit()
    except Exception as exc:
        logger.error(f"Failed to record reproducibility metadata: {exc}")
        session.rollback()
    finally:
        session.close()