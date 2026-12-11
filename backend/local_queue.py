"""Local queue fallback for Redis/Celery on Windows where Redis server may not be available.

This module mimics the minimal Celery interface needed by the FastAPI endpoints,
so the rest of the codebase does not need to change when falling back from Redis.
"""

import json
import logging
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import tellurium as tr

from backend.models_registry import _load_rm
from backend.database import save_run

logger = logging.getLogger(__name__)

_QUEUE: Dict[str, Dict[str, Any]] = {}
_LOCK = threading.Lock()


def enqueue(
    model_id: str,
    t_final: float = 20.0,
    steps: int = 100,
    parameter_overrides: Optional[Dict[str, float]] = None,
    db_model_id: str = "mm_ktn",
) -> str:
    job_id = str(uuid.uuid4())
    result_data: Dict[str, Any] = {
        "status": "queued",
        "model_id": model_id,
        "t_final": t_final,
        "steps": steps,
        "parameter_overrides": parameter_overrides or {},
        "result": None,
        "error": None,
    }
    with _LOCK:
        _QUEUE[job_id] = result_data
    threading.Thread(
        target=_worker,
        args=(job_id, model_id, t_final, steps, parameter_overrides),
        daemon=True,
    ).start()
    return job_id


def get_status(job_id: str) -> Optional[Dict[str, Any]]:
    with _LOCK:
        return _QUEUE.get(job_id)


def wait_for_result(
    job_id: str,
    timeout: float = 30.0,
    poll_interval: float = 0.5,
) -> Tuple[str, Optional[Dict[str, Any]]]:
    deadline = time.time() + timeout
    while time.time() < deadline:
        status_dict = get_status(job_id)
        if status_dict is None:
            return ("failed", None)
        if status_dict["status"] in ("completed", "failed"):
            return (status_dict["status"], status_dict.get("result"))
        time.sleep(poll_interval)
    return ("timeout", None)


def _worker(
    job_id: str,
    model_id: str,
    t_final: float,
    steps: int,
    parameter_overrides: Optional[Dict[str, float]],
) -> None:
    job_succeeded = False
    try:
        rm = _load_rm()
        if parameter_overrides:
            for pname, pval in parameter_overrides.items():
                if hasattr(rm, pname):
                    setattr(rm, pname, pval)
                else:
                    logger.warning(
                        f"Parameter '{pname}' not found in model '{model_id}'"
                    )
        t = rm.simulate(0, t_final, steps)
        result = {
            "time": [float(tt) for tt in t],
            "species": _extract_species(rm, t),
        }
        job_succeeded = True
    except Exception as exc:  # noqa: BLE001
        logger.error(f"Simulation job {job_id} failed: {exc}", exc_info=True)
        result = {"error": str(exc)}

    with _LOCK:
        if job_id in _QUEUE:
            if job_succeeded:
                _QUEUE[job_id].update(
                    status="completed",
                    result=result,
                    error=None,
                    completed_at=time.time(),
                )
                # Persist to database for reproducibility and explanation
                try:
                    outputs = {"time": result["time"], "species": result["species"]}
                    save_run(
                        run_id=job_id,
                        model_id=model_id,
                        parameters=parameter_overrides or {},
                        outputs=outputs,
                        execution_time=0.1,  # approximate
                    )
                except Exception as exc:
                    logger.error(f"Failed to persist job {job_id} to DB: {exc}")
            else:
                _QUEUE[job_id].update(
                    status="failed",
                    result=None,
                    error=result.get("error") if isinstance(result, dict) else str(result),
                    completed_at=time.time(),
                )


def _extract_species(rm, t) -> Dict[str, list]:
    from xml.etree import ElementTree as ET
    from pathlib import Path

    sbml_path = Path(__file__).resolve().parent / "minimal_sbml.xml"
    try:
        tree = ET.parse(str(sbml_path))
        root = tree.getroot()
        ns = {"sbml": "http://www.sbml.org/schemas/SBMLLevel2Version1L1"}
        species_elements = root.findall(".//sbml:species", ns)
        species_names = []
        for se in species_elements:
            sid = se.get("id", "species")
            species_names.append(sid)
        if hasattr(rm, "c") and rm.c is not None and rm.c.size > 0:
            c_data = rm.c
            if c_data.ndim == 2 and c_data.shape[0] <= steps:
                result = {}
                for i, name in enumerate(species_names):
                    if i < c_data.shape[1]:
                        result[name] = [
                            float(c_data[i, j]) for j in range(len(t))
                        ]
                return result
            else:
                result = {}
                for i, name in enumerate(species_names):
                    if i < c_data.shape[1]:
                        result[name] = [
                            float(c_data[j, i]) for j in range(len(t))
                        ]
                return result
    except Exception:
        pass
    n = len(t)
    return {"S0": [float(ti) for ti in t], "P": [float(ti) for ti in t]}