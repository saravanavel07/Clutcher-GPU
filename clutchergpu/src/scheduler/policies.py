"""
Scheduling Policies for ClutcherGPU.

Provides ordering strategies for queued workloads: Priority-FIFO, Pure FIFO,
and Resource-Aware priority.
"""

from __future__ import annotations

from enum import Enum
from typing import List

from src.jobs.models import Job


class SchedulingPolicy(str, Enum):
    """Scheduling sort strategies."""
    PRIORITY_FIFO = "Priority-FIFO"
    STRICT_FIFO = "Strict-FIFO"
    RESOURCE_MINIMAL = "Resource-Minimal"


def sort_jobs(jobs: List[Job], policy: SchedulingPolicy = SchedulingPolicy.PRIORITY_FIFO) -> List[Job]:
    """Sort pending/queued jobs according to selected scheduling policy."""
    if policy == SchedulingPolicy.PRIORITY_FIFO:
        # Highest priority first (descending), then earliest queued_at (ascending)
        return sorted(jobs, key=lambda j: (-j.priority, j.queued_at or j.created_at))
    elif policy == SchedulingPolicy.STRICT_FIFO:
        # Earliest arrival first regardless of priority
        return sorted(jobs, key=lambda j: j.queued_at or j.created_at)
    elif policy == SchedulingPolicy.RESOURCE_MINIMAL:
        # Jobs requesting lowest combined resources first
        return sorted(jobs, key=lambda j: (j.requested_cpu + (j.requested_ram_mb / 1024), -j.priority))
    return jobs
