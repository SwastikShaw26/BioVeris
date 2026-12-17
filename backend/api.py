"""BioVeris FastAPI backend API routes."""

import json
import os
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

# Ensure ai_explainer module is importable despite top-level directory shadowing
_AE_DIR = str(Path(__file__).resolve().parent.parent / "ai_explainer")
if _AE_DIR not in sys.path:
    sys.path.insert(0, _AE_DIR)

from ai_explainer import (  # type: ignore
    explain_with_llm,
    format_explanation_response,
)

from backend.models_registry import (
    get,
    list_models,
    ModelInfo,
    LicenceStatus,
)
from backend.local_queue import enqueue, get_status, wait_for_result
from backend.reproducibility import replay_simulation, record_reproducibility_metadata, simulation_config_hash
from backend.database import init_db, save_run, get_run, list_runs
from backend.metrics import (
    record_simulation,
    record_timing,
)

# Create FastAPI app
app = FastAPI(
    title="BioVeris",
    version="0.1.0",
    description="BioVeris Biological Simulation Platform — Backend API",
)

# CORS — restrict to known origins only
allow_origins = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"]
if os.getenv("CORS_ALLOW_ALL", "False").lower() == "True":
    allow_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


# ---------------------------------------------------------------------------
# Lifecycle: initialise database and literature DB on startup
# ---------------------------------------------------------------------------
@app.on_event("startup")
def on_startup():
    init_db()
    from ai_explainer import load_literature_db
    from backend.models_registry import register_mm_ktn
    load_literature_db()
    register_mm_ktn()


# ---------------------------------------------------------------------------
# Prometheus /metrics endpoint
# ---------------------------------------------------------------------------
@app.get("/metrics", include_in_schema=False)
async def metrics_endpoint():
    from prometheus_client import generate_latest
    return Response(generate_latest(), media_type="text/plain")


# ---------------------------------------------------------------------------
# Grafana dashboard JSON
# ---------------------------------------------------------------------------
@app.get("/dashboard", include_in_schema=False)
async def grafana_dashboard():
    import json

    dashboard_json = """{
  "dashboard": {
    "id": null,
    "title": "BioVeris Simulation Metrics",
    "tags": ["bioveris", "simulation"],
    "timezone": "browser",
    "schemaVersion": 30,
    "refresh": "30s",
    "uid": "bioveris",
    "panels": [
      {
        "type": "stat",
        "title": "Total Simulations",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "sum(bioveris_simulations_total)",
            "legendFormat": "Total"
          }
        ],
        "gridPos": {"x": 0, "y": 0, "w": 6, "h": 4}
      },
      {
        "type": "graph",
        "title": "Simulation Latency (p95)",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, sum(rate(bioveris_simulation_latency_seconds_p95[5m])) by (le)",
            "legendFormat": "p95"
          }
        ],
        "gridPos": {"x": 0, "y": 5, "w": 12, "h": 6}
      },
      {
        "type": "graph",
        "title": "Queue Wait Time",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "bioveris_simulation_queue_wait_seconds_sum / bioveris_simulation_queue_wait_seconds_count",
            "legendFormat": "avg wait"
          }
        ],
        "gridPos": {"x": 0, "y": 11, "w": 12, "h": 5}
      },
      {
        "type": "graph",
        "title": "Execution Time",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "bioveris_simulation_execution_seconds_sum / bioveris_simulation_execution_seconds_count",
            "legendFormat": "avg exec"
          }
        ],
        "gridPos": {"x": 0, "y": 16, "w": 12, "h": 5}
      },
      {
        "type": "stat",
        "title": "Active Queued",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "bioveris_active_queued",
            "legendFormat": "queued"
          }
        ],
        "gridPos": {"x": 12, "y": 16, "w": 6, "h": 4}
      },
      {
        "type": "stat",
        "title": "Active Running",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "bioveris_active_running",
            "legendFormat": "running"
          }
        ],
        "gridPos": {"x": 18, "y": 16, "w": 6, "h": 4}
      }
    ]
  },
  "overwrite": false
}"""
    return JSONResponse(content=json.loads(dashboard_json))


# ---------------------------------------------------------------------------
# Model endpoints
# ---------------------------------------------------------------------------

@app.get("/api/v1/models", response_model=list)
async def get_models():
    from backend.models_registry import list_models
    return list_models()


@app.get("/api/v1/models/{model_id}")
async def get_model(model_id: str):
    from backend.models_registry import get
    model = get(model_id)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")
    return model


# ---------------------------------------------------------------------------
# Simulation endpoints
# ---------------------------------------------------------------------------

@app.post("/api/v1/simulations", response_model=dict)
async def create_simulation(
    model_id: str = "mm_ktn",
    t_final: float = 20.0,
    steps: int = 100,
    parameter_overrides: dict = {},
):
    import time as _time

    from backend.local_queue import enqueue
    start_wall = _time.time()
    run_id = enqueue(
        model_id=model_id,
        t_final=t_final,
        steps=steps,
        parameter_overrides=parameter_overrides or {},
    )
    queue_wait = _time.time() - start_wall

    from backend.metrics import record_simulation, record_timing
    record_simulation("queued", model_id=model_id)
    record_timing(model_id, queue_wait=queue_wait, execution_time=0.0)

    try:
        from backend.reproducibility import simulation_config_hash
        config_hashes = simulation_config_hash(
            model_id=model_id,
            t_final=t_final,
            steps=steps,
            parameter_overrides=parameter_overrides or {},
        )
    except Exception:
        config_hashes = {}

    return {
        "status": "queued",
        "run_id": run_id,
        "config_hashes": config_hashes,
    }


@app.get("/api/v1/simulations/{run_id}")
async def get_simulation(run_id: str):
    from backend.local_queue import get_status
    status_dict = get_status(run_id)
    if status_dict is None:
        raise HTTPException(status_code=404, detail=f"Job '{run_id}' not found")

    if status_dict["status"] == "completed":
        from backend.metrics import record_simulation
        record_simulation("completed", model_id=status_dict.get("model_id", "mm_ktn"))
        return {
            "status": "completed",
            "run_id": run_id,
            "result": status_dict["result"],
        }
    elif status_dict["status"] == "failed":
        from backend.metrics import record_simulation
        record_simulation(
            "failed",
            model_id=status_dict.get("model_id", "mm_ktn"),
            error_type=status_dict.get("error", "unknown"),
        )
        raise HTTPException(
            status_code=422,
            detail=f"Job '{run_id}' failed: {status_dict.get('error', 'unknown error')}",
        )
    else:
        return {"status": status_dict["status"], "run_id": run_id}


@app.get("/api/v1/simulations/{run_id}/status")
async def get_job_status(run_id: str):
    from backend.local_queue import get_status
    status_dict = get_status(run_id)
    if status_dict is None:
        raise HTTPException(status_code=404, detail=f"Job '{run_id}' not found")
    return {"status": status_dict["status"], "error": status_dict.get("error")}


@app.post("/api/v1/simulations/{run_id}/replay")
async def replay_simulation_endpoint(run_id: str, tolerance: float = 1e-8):
    from backend.reproducibility import replay_simulation as replay_fn
    result = replay_fn(run_id, tolerance=tolerance)
    try:
        from backend.database import record_reproducibility_metadata
        record_reproducibility_metadata(run_id, {}, result)
    except Exception:
        pass
    return result


# ---------------------------------------------------------------------------
# AI explanation endpoints
# ---------------------------------------------------------------------------

@app.post("/api/v1/simulations/{run_id}/explain")
async def explain_simulation(
    run_id: str,
    parameter_overrides: dict = {},
) -> dict:
    """Generate a citation-backed AI explanation for a simulation run.

    - If the run has saved outputs, they are used to build the explanation.
    - If the LLM is unavailable (or disabled), a deterministic template-based
      explanation is returned instead.
    - Scientific citations are drawn from the curated literature database.
    - Numerical claims are validated against the simulation outputs.
    - A research-use disclaimer is always included.
    """
    from backend.reproducibility import get_run

    run = get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")

    # Build explanation based on saved data or fallback
    saved_outputs = json.loads(run.outputs) if run.outputs else None
    if saved_outputs and "species" in saved_outputs and "time" in saved_outputs:
        species_data = saved_outputs["species"]
        time_data = saved_outputs["time"]
        species_name = next((k for k in species_data if k != "time"), None)
        if species_name:
            s_data = species_data[species_name]
            if len(s_data) > 0 and len(time_data) > 0:
                initial_val = float(s_data[0])
                max_val = max(s_data) if s_data else 0.0
                # Find time of maximum concentration
                if max_val in s_data:
                    idx = s_data.index(max_val)
                    time_of_max = float(time_data[min(idx, len(time_data) - 1)])
                else:
                    time_of_max = float(time_data[-1])

                params = json.loads(run.parameters) if run.parameters else {}
                has_param_changes = parameter_overrides or (
                    params.get("k1") is not None and len(parameter_overrides) > 0
                )

                if has_param_changes:
                    expl = explain_with_llm(
                        model_id=run_id,
                        species_name=species_name,
                        initial_value=initial_val,
                        max_concentration=max_val,
                        time_to_max=time_of_max,
                        time_range="0–20 time units",
                        model_name="Michaelis-Menten Kinetics",
                        citation_key="mm_ktn",
                        simulation_context={"time": time_data, "species": saved_outputs["species"]},
                    )
                else:
                    expl = explain_with_llm(
                        model_id=run_id,
                        species_name=species_name,
                        initial_value=initial_val,
                        max_concentration=max_val,
                        time_to_max=time_of_max,
                        time_range="0–20 time units",
                        model_name="Michaelis-Menten Kinetics",
                        citation_key="mm_ktn",
                        simulation_context={"time": time_data, "species": saved_outputs["species"]},
                    )

                return format_explanation_response(
                    explanation=expl["explanation"],
                    citations=expl["citations"],
                    run_id=run_id,
                    model_id=run_id,
                    template=expl["template"],
                )
    # No completed simulation results available — reject with 404
    raise HTTPException(
        status_code=404,
        detail=f"Run '{run_id}' has no completed simulation results available for explanation.",
    )


# ---------------------------------------------------------------------------
# API health check
# ---------------------------------------------------------------------------
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "BioVeris", "version": "0.1.0"}


# ---------------------------------------------------------------------------
# Web UI: serve the built frontend (frontend/dist) from the same origin
# ---------------------------------------------------------------------------
_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="web")
