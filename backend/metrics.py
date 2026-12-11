"""Prometheus-compatible metrics for BioVeris simulation jobs."""

from __future__ import annotations

from typing import Dict, List

from prometheus_client import Counter, Histogram, Gauge

# ---------------------------------------------------------------------------
# Simulation lifecycle counters
# ---------------------------------------------------------------------------

SIMULATIONS_TOTAL = Counter(
    "bioveris_simulations_total",
    "Total number of simulation jobs submitted",
    ["status", "model_id"],
)

SIMULATIONS_QUEUED = Counter(
    "bioveris_simulations_queued_total",
    "Total number of simulation jobs queued",
    ["model_id"],
)

SIMULATIONS_RUNNING = Counter(
    "bioveris_simulations_running",
    "Number of simulation jobs currently running",
    ["model_id"],
)

# ---------------------------------------------------------------------------
# Queue timing metrics
# ---------------------------------------------------------------------------

SIMULATION_QUEUE_WAIT_SECONDS = Histogram(
    "bioveris_simulation_queue_wait_seconds",
    "Time spent waiting in queue before worker start",
    ["model_id"],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
)

SIMULATION_EXECUTION_SECONDS = Histogram(
    "bioveris_simulation_execution_seconds",
    "Time spent executing the simulation model",
    ["model_id"],
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0),
)

# ---------------------------------------------------------------------------
# Latency p95 metric
# ---------------------------------------------------------------------------

SIMULATION_LATENCY_P95_SECONDS = Histogram(
    "bioveris_simulation_latency_seconds_p95",
    "P95 simulation latency across all jobs",
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0),
)

# ---------------------------------------------------------------------------
# Failure counters
# ---------------------------------------------------------------------------

SIMULATION_FAILURES_TOTAL = Counter(
    "bioveris_simulations_failed_total",
    "Total number of failed simulation jobs",
    ["model_id", "error_type"],
)

# ---------------------------------------------------------------------------
# Gauges for real-time state
# ---------------------------------------------------------------------------

ACTIVE_QUEUED = Gauge(
    "bioveris_active_queued",
    "Number of simulation jobs currently queued",
)

ACTIVE_RUNNING = Gauge(
    "bioveris_active_running",
    "Number of simulation jobs currently running",
)


# ---------------------------------------------------------------------------
# Helper: increment counters after a job completes
# ---------------------------------------------------------------------------

def record_simulation(
    status: str,
    model_id: str = "mm_ktn",
    error_type: Optional[str] = None,
) -> None:
    """Record a finished simulation job in Prometheus metrics."""
    SIMULATIONS_TOTAL.labels(status=status, model_id=model_id).inc()

    if status == "queued":
        SIMULATIONS_QUEUED.labels(model_id=model_id).inc()
        ACTIVE_QUEUED.inc()
    elif status == "running":
        SIMULATIONS_RUNNING.labels(model_id=model_id).inc()
        ACTIVE_RUNNING.inc()
    elif status == "completed":
        pass  # no extra gauge needed; histogram captures timing
    elif status == "failed":
        SIMULATION_FAILURES_TOTAL.labels(
            model_id=model_id, error_type=error_type or "unknown"
        ).inc()

    if status != "running":
        ACTIVE_QUEUED.dec()
        ACTIVE_RUNNING.dec()


# ---------------------------------------------------------------------------
# Helper: record timing for a finished job
# ---------------------------------------------------------------------------

def record_timing(
    model_id: str,
    queue_wait: float,
    execution_time: float,
) -> None:
    """Record queue wait and execution time histograms."""
    SIMULATION_QUEUE_WAIT_SECONDS.labels(model_id=model_id).observe(queue_wait)
    SIMULATION_EXECUTION_SECONDS.labels(model_id=model_id).observe(execution_time)


# ---------------------------------------------------------------------------
# Grafana dashboard JSON (embedded as a module constant)
# ---------------------------------------------------------------------------

GRAFANA_DASHBOARD__JSON = """{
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
        "type": "stat",
        "title": "Completed Simulations",
        "datasource": "Prometheus",
        "targets": [
          {
            "expr": "sum(binomial_dist(bioveris_simulations_total, 0.5))",
            "legendFormat": "Completed"
          }
        ],
        "gridPos": {"x": 6, "y": 0, "w": 6, "h": 4}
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
        "title "Active Queued",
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