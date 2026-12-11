"""Load testing helpers for BioVeris simulation jobs.

Executes N concurrent simulation submissions and measures latency,
throughput, success rate and failures.  Results are returned as a dict
that can be logged or forwarded to Prometheus metrics.
"""

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

# Ensure the backend package is on the path so ``curl`` can hit the API.
_BACKEND_DIR = "D:/CAREER BC!!/Competitions/BioVeris"


def _submit_job(run_prefix: str = "load") -> Dict[str, Any]:
    """Submit a single simulation job via the API and return the payload."""
    import requests

    try:
        resp = requests.post(
            f"http://127.0.0.1:8000/api/v1/simulations",
            json={"model_id": "mm_ktn", "t_final": 20.0, "steps": 50},
            timeout=10,
        )
        data = resp.json()
        return {
            "run_id": data.get("run_id", ""),
            "status": data.get("status", "unknown"),
            "submitted_at": time.time(),
        }
    except Exception as exc:  # noqa: BLE001
        return {"run_id": "", "status": "error", "error": str(exc), "submitted_at": time.time()}


def run_load_test(
    concurrency: int,
    duration_seconds: int = 30,
    jobs_per_second: Optional[int] = None,
) -> Dict[str, Any]:
    """Run a load test with *concurrency* simultaneous simulation submissions.

    Parameters
    ----------
    concurrency: int
        Number of simultaneous simulation submissions.
    duration_seconds: int
        How long to run the test (seconds).  If ``None`` the test stops
        after ``concurrency * 2`` jobs have been submitted.
    jobs_per_second: int
        If provided, the driver will attempt to submit that many jobs per
        second (rate-limited driver).  If ``None`` the driver submits as fast
        as possible up to *concurrency* parallel jobs.

    Returns
    -------
    dict with keys:
        "concurrency", "duration_seconds", "total_submitted",
        "successful", "failed", "timeout", "latencies" (list of float seconds),
        "throughput_per_sec".
    """
    start = time.time()
    total_submitted = 0
    successful = 0
    failed = 0
    timed_out = 0
    latencies: List[float] = []

    # Function to submit one job and record latency
    def submit_one() -> None:
        nonlocal total_submitted, successful, failed, timed_out
        t0 = time.time()
        result = _submit_job()
        dt = time.time() - t0
        latencies.append(dt)
        total_submitted += 1
        s = result.get("status", "")
        if s == "queued" or s == "completed":
            successful += 1
        elif s == "failed":
            failed += 1
        elif s == "timeout":
            timed_out += 1

    # Rate limiter generator (yield sleep time if jobs_per_second given)
    if jobs_per_second is not None:
        interval = 1.0 / jobs_per_second
    else:
        interval = None

    # Determine when to stop
    stop_time = start + duration_seconds if duration_seconds else None
    max_jobs = int(concurrency * 2) if duration_seconds is None else None

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = []
        job_count = 0

        while stop_time is None or time.time() < stop_time:
            if max_jobs is not None and total_submitted >= max_jobs:
                break

            # Submit a job
            if interval is not None:
                future = pool.submit(submit_one)
                futures.append(future)
                job_count += 1
                if job_count >= jobs_per_second * duration_seconds:
                    break
                # Sleep to respect the rate
                time.sleep(interval)
            else:
                # Burst mode: submit up to concurrency in parallel
                for _ in range(concurrency):
                    if max_jobs is not None and total_submitted >= max_jobs:
                        break
                    future = pool.submit(submit_one)
                    futures.append(future)
                    total_submitted += 1
                # Small yield so the pool doesn't spin-endlessly
                time.sleep(0.05)

        # Wait for in-flight futures
        for f in as_completed(futures):
            try:
                result = f.result()
                dt = latencies[-1] if latencies else 0.0
                latencies[-1] = dt  # ensure we have a value
                s = result.get("status", "")
                if s in ("completed", "queued"):
                    successful += 1
                elif s == "failed":
                    failed += 1
                elif s == "timeout" or result.get("error"):
                    timed_out += 1
            except Exception:
                pass

    elapsed = time.time() - start
    throughput = total_submitted / elapsed if elapsed > 0 else 0.0

    # Compute p95 latency
    sorted_lat = sorted(latencies)
    p95_idx = int(len(sorted_lat) * 0.95) - 1
    p95_latency = sorted_lat[p95_idx] if sorted_lat else 0.0

    return {
        "concurrency": concurrency,
        "duration_seconds": duration_seconds,
        "total_submitted": total_submitted,
        "successful": successful,
        "failed": failed,
        "timeout": timed_out,
        "latencies": latencies,
        "p95_latency_seconds": p95_latency,
        "throughput_per_sec": throughput,
    }


# Entry point when invoked as ``python -m backend.load_test``
if __name__ == "__main__":
    import json

    for conc in [10, 25, 50]:
        result = run_load_test(concurrency=conj, duration_seconds=30)
        print(json.dumps(result, indent=2))