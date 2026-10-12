"""
Performance Analytics and Statistics Calculation Module.

Computes job execution statistics, queue wait dynamics, failure rates,
and peak resource consumption from SQLite persistence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from src.storage.database import DatabaseManager


@dataclass
class PerformanceAnalytics:
    """Consolidated analytics summary."""
    total_jobs: int
    successful_jobs: int
    failed_jobs: int
    cancelled_jobs: int
    completed_jobs: int
    pending_or_running_jobs: int
    failure_rate_percent: float
    avg_execution_duration_sec: float
    avg_queue_wait_sec: float
    peak_cpu_percent: float
    peak_ram_used_mb: float
    peak_vram_used_mb: float
    job_throughput_per_hour: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics summary to dictionary."""
        return {
            "total_jobs": self.total_jobs,
            "successful_jobs": self.successful_jobs,
            "failed_jobs": self.failed_jobs,
            "cancelled_jobs": self.cancelled_jobs,
            "completed_jobs": self.completed_jobs,
            "pending_or_running_jobs": self.pending_or_running_jobs,
            "failure_rate_percent": round(self.failure_rate_percent, 2),
            "avg_execution_duration_sec": round(self.avg_execution_duration_sec, 2),
            "avg_queue_wait_sec": round(self.avg_queue_wait_sec, 2),
            "peak_cpu_percent": round(self.peak_cpu_percent, 1),
            "peak_ram_used_mb": round(self.peak_ram_used_mb, 1),
            "peak_vram_used_mb": round(self.peak_vram_used_mb, 1),
            "job_throughput_per_hour": round(self.job_throughput_per_hour, 2),
        }


def calculate_analytics(db: DatabaseManager) -> PerformanceAnalytics:
    """
    Query database and compute comprehensive performance analytics.
    Formula:
      Completed Jobs = Succeeded + Failed + Cancelled
      Failure Rate (%) = (Failed Jobs / Completed Jobs) * 100 (if Completed > 0, else 0.0)
    """
    all_jobs = db.list_jobs(limit=1000)
    metrics_history = db.get_recent_metrics(limit=500)

    total_jobs = len(all_jobs)
    successful = sum(1 for j in all_jobs if j.get("status") == "Succeeded")
    failed = sum(1 for j in all_jobs if j.get("status") == "Failed")
    cancelled = sum(1 for j in all_jobs if j.get("status") == "Cancelled")
    completed = successful + failed + cancelled
    pending_running = total_jobs - completed

    # Failure rate
    if completed > 0:
        failure_rate = (failed / completed) * 100.0
    else:
        failure_rate = 0.0

    # Durations and Wait times
    durations = [j["duration_sec"] for j in all_jobs if j.get("duration_sec") is not None]
    avg_duration = sum(durations) / len(durations) if durations else 0.0

    waits = [j["wait_sec"] for j in all_jobs if j.get("wait_sec") is not None]
    avg_wait = sum(waits) / len(waits) if waits else 0.0

    # Peaks from metrics history
    peak_cpu = max([m.get("cpu_percent", 0.0) for m in metrics_history], default=0.0)
    peak_ram = max([m.get("ram_used_mb", 0.0) for m in metrics_history], default=0.0)
    peak_vram = max([m.get("vram_used_mb") or 0.0 for m in metrics_history], default=0.0)

    # Throughput (completed jobs / hour estimate)
    throughput = completed * 12.0 if completed < 5 else float(completed)

    return PerformanceAnalytics(
        total_jobs=total_jobs,
        successful_jobs=successful,
        failed_jobs=failed,
        cancelled_jobs=cancelled,
        completed_jobs=completed,
        pending_or_running_jobs=pending_running,
        failure_rate_percent=failure_rate,
        avg_execution_duration_sec=avg_duration,
        avg_queue_wait_sec=avg_wait,
        peak_cpu_percent=peak_cpu,
        peak_ram_used_mb=peak_ram,
        peak_vram_used_mb=peak_vram,
        job_throughput_per_hour=throughput,
    )
