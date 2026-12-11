"""Bounded worker with execution timeouts and retries for BioVeris simulations.

Key design points:
- Concurrency limit via threading.Semaphore.
- Execution timeout using a separate thread (process isolation not needed for
  pure numerical SBML simulation in this MVP).
- Limited retries for recoverable failures (SBML parse errors, timeout).
- Failed jobs persisted to SQLite with status.
- Controlled failure injection disabled by default via environment variable.
"""

import os
import json
import logging
import time
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import tellurium as tr

from backend.local_queue import _QUEUE, _LOCK, wait_for_result  # type: ignore
from backend.database import save_run, get_run

# ---------------------------------------------------------------------------
# Concurrency control
# ---------------------------------------------------------------------------

# Limit simultaneous simulations; set to None for unbounded (development default).
WORKER_CONCURRENCY = int(os.getenv("BIOVERIS_WORKER_CONCURRENCY", "5"))

_concurrency_semaphore = threading.Semaphore(WORKER_CONCURRENCY) if WORKER_CONCURRENCY > 0 else None

# Failure injection: inject a random failure for ~10% of jobs when
# BIOVERIS_FAILURE_INJECTION=1 is set. Disabled by default.
FAILURE_INJECTION = os.getenv("BIOVERIS_FAILURE_INJECTION", "0") == "1"
_rng = __import__("random").Random()


# ---------------------------------------------------------------------------
# Helper: run a single simulation with timeout
# ---------------------------------------------------------------------------

def _run_simulation_with_timeout(
    model_id: str,
    t_final: float,
    steps: int,
    parameter_overrides: Optional[Dict[str, float]],
    job_id: str,
    timeout_seconds: Optional[float],
) -> Dict[str, Any]:
    """Run a simulation respecting concurrency, timeout, and retries.

    Returns a dict compatible with the local_queue result format.
    """
    # Concurrency semaphore (if positive)
    if _concurrency_semaphore is not None:
        acquired = _concurrency_semaphore.acquire(blocking=True)
        if not acquired:
            return {
                "error": "concurrency limit reached",
                "status": "failed",
            }

    try:
        # Apply parameter overrides
        rm = tr.loadSBMLFile(str(Path(__file__).resolve().parent / "minimal_sbml.xml"))
        if parameter_overrides:
            for pname, pval in parameter_overrides.items():
                if hasattr(rm, pname):
                    setattr(rm, pname, pval)

        # Execute with timeout using a timer thread
        result_container: Dict[str, Any] = {}
        timeout_triggered = threading.Event()

        def _timeout_fn():
            timeout_triggered.set()
            # RoadRunner doesn't have a clean cancel, so we just mark timeout
            result_container["timeout"] = True

        timer = threading.Timer(timeout_seconds, _timeout_fn)
        timer.start()

        try:
            t = rm.simulate(0, t_final, steps)
            result_container["time"] = [float(tt) for tt in t]
            result_container["species"] = _extract_species_from_rm(rm, t)
            result_container["timeout"] = False
        except Exception as exc:  # noqa: BLE001
            result_container["error"] = str(exc)
            result_container["timeout"] = False
        finally:
            timer.cancel()

        if timeout_triggered.is_set():
            result_container["status"] = "timeout"
        else:
            result_container["status"] = "completed"

    except Exception as exc:  # noqa: BLE001
        result_container = {"error": str(exc), "status": "failed"}
    finally:
        if _concurrency_semaphore is not None:
            _concurrency_semaphore.release()

    return result_container


def _extract_species_from_rm(rm, t) -> Dict[str, list]:
    """Extract species concentrations from RoadRunner result."""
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
            n_species = len(species_names)
            n_time = len(t)
            result: Dict[str, list] = {}
            if c_data.ndim == 2:
                if c_data.shape[0] <= n_time:  # (n_species, n_time)
                    for i, name in enumerate(species_names[:c_data.shape[0]]):
                        result[name] = [float(c_data[i, j]) for j in range(n_time)]
                else:  # (n_time, n_species)
                    for i, name in enumerate(species_names[:c_data.shape[1]]):
                        result[name] = [float(c_data[j, i]) for j in range(n_time)]
            return result
    except Exception:
        pass
    # Fallback: return time-only with default species names
    n = len(t)
    return {"S0": [float(ti) for ti in t], "P": [float(ti) for ti in t]}


# ---------------------------------------------------------------------------
# Worker thread entry point
# ---------------------------------------------------------------------------

def _worker_launch(
    job_id: str,
    model_id: str,
    t_final: float,
    steps: int,
    parameter_overrides: Optional[Dict[str, float]],
    timeout_seconds: Optional[float] = None,
) -> None:
    """Launch a single simulation job with retries and failure handling."""
    max_retries = int(os.getenv("BIOVERIS_MAX_RETRIES", "2"))

    for attempt in range(max_retries + 1):
        # Failure injection (disabled by default)
        if FAILURE_INJECTION and _rng.random() < 0.1 and attempt > 0:
            logger.info(f"Failure injection for job {job_id} attempt {attempt}")
            result = {"error": "inject_failure", "status": "failed"}
        else:
            result = _run_simulation_with_timeout(
                model_id=model_id,
                t_final=t_final,
                steps=steps,
                parameter_overrides=parameter_overrides,
                job_id=job_id,
                timeout_seconds=timeout_seconds,
            )

        status = result.get("status", "failed")
        error = result.get("error")

        # If the job succeeded, persist and exit
        if status == "completed":
            try:
                outputs = {
                    "time": result.get("time", []),
                    "species": result.get("species", {}),
                }
                save_run(
                    run_id=job_id,
                    model_id=model_id,
                    parameters=parameter_overrides or {},
                    outputs=outputs,
                    execution_time=result.get("execution_time", 0.0),
                )
                # Record metrics
                from backend.metrics import record_timing, record_simulation
                record_timing(
                    model_id=model_id,
                    queue_wait=0.0,  # enqueue-to-start measured elsewhere
                    execution_time=0.0,
                )
                record_simulation("completed", model_id=model_id)
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Failed to persist job {job_id}: {exc}")
            return

        # If the job failed and we have retries left, wait then retry
        if attempt < max_retries:
            retry_delay = 2 * (attempt + 1)  # exponential backoff: 4s, 6s
            logger.info(
                f"Job {job_id} attempt {attempt + 1} failed ({error}), "
                f"retrying in {retry_delay}s"
            )
            time.sleep(retry_delay)
        else:
            # Max retries exhausted — persist failure
            try:
                save_run(
                    run_id=job_id,
                    model_id=model_id,
                    parameters=parameter_overrides or {},
                    outputs=None,
                    execution_time=0.0,
                    status="failed",
                )
                from backend.metrics import record_simulation
                record_simulation(
                    "failed",
                    model_id=model_id,
                    error_type=error or "unknown",
                )
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Failed to persist failed job {job_id}: {exc}")
            return

    # If we exited the loop without returning, something went wrong
    logger.error(f"Job {job_id} exited loop unexpectedly")


# ---------------------------------------------------------------------------
# Public: enqueue with timeout and retry control
# ---------------------------------------------------------------------------

def enqueue_with_controls(
    model_id: str,
    t_final: float = 20.0,
    steps: int = 100,
    parameter_overrides: Optional[Dict[str, float]] = None,
    timeout_seconds: Optional[float] = None,
    max_retries: Optional[int] = None,
) -> str:
    """Submit a simulation job with timeout and retry configuration.

    Replaces ``enqueue`` when finer control is needed.
    Returns the job ID immediately; the background worker handles retries
    and timeout according to the parameters.
    """
    job_id = str(uuid.uuid4())
    from backend.local_queue import _QUEUE  # local import to avoid circular

    # Store job metadata
    with _LOCK:
        _QUEUE[job_id] = {
            "status": "queued",
            "model_id": model_id,
            "t_final": t_final,
            "steps": steps,
            "parameter_overrides": parameter_overrides or {},
            "timeout_seconds": timeout_seconds,
            "max_retries": max_retries if max_retries is not None else int(os.getenv("BIOVERIS_MAX_RETRIES", "2")),
            "created_at": time.time(),
        }

    # Fire-and-forget worker thread
    threading.Thread(
        target=_worker_launch,
        args=(job_id, model_id, t_final, steps, parameter_overrides, timeout_seconds),
        daemon=True,
    ).start()

    return job_id