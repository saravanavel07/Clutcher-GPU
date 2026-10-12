"""
Job Data Models for ClutcherGPU.

Defines lifecycle statuses, priority definitions, and the Job entity with
comprehensive execution metadata and state transition guards.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class JobStatus(str, Enum):
    """Permitted job execution states."""
    PENDING = "Pending"
    QUEUED = "Queued"
    RUNNING = "Running"
    SUCCEEDED = "Succeeded"
    FAILED = "Failed"
    CANCELLED = "Cancelled"
    SKIPPED = "Skipped"

    def is_terminal(self) -> bool:
        """Check if status represents a completed terminal state."""
        return self in (
            JobStatus.SUCCEEDED,
            JobStatus.FAILED,
            JobStatus.CANCELLED,
            JobStatus.SKIPPED,
        )


class JobPriority(int, Enum):
    """Job scheduling priority levels."""
    LOW = 1
    NORMAL = 5
    HIGH = 8
    CRITICAL = 10


@dataclass
class Job:
    """Comprehensive workload job descriptor."""
    job_id: str = field(default_factory=lambda: f"job-{uuid.uuid4().hex[:8]}")
    name: str = "Untitled Workload"
    workload_type: str = "cpu_benchmark"
    priority: int = JobPriority.NORMAL.value
    requested_cpu: float = 1.0
    requested_ram_mb: float = 512.0
    requires_gpu: bool = False
    estimated_vram_mb: float = 0.0
    status: JobStatus = JobStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    queued_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    exit_code: Optional[int] = None
    duration_sec: Optional[float] = None
    wait_sec: Optional[float] = None
    logs: str = ""
    failure_reason: Optional[str] = None
    timeout_sec: int = 120

    def mark_queued(self) -> None:
        """Transition job to Queued state."""
        self.status = JobStatus.QUEUED
        self.queued_at = datetime.now(timezone.utc).isoformat()

    def mark_running(self) -> None:
        """Transition job to Running state and calculate wait time."""
        now = datetime.now(timezone.utc)
        self.status = JobStatus.RUNNING
        self.started_at = now.isoformat()
        if self.queued_at:
            try:
                q_dt = datetime.fromisoformat(self.queued_at)
                self.wait_sec = round((now - q_dt).total_seconds(), 2)
            except Exception:
                self.wait_sec = 0.0
        else:
            self.wait_sec = 0.0

    def mark_succeeded(self, exit_code: int = 0, logs: str = "") -> None:
        """Transition job to Succeeded state."""
        now = datetime.now(timezone.utc)
        self.status = JobStatus.SUCCEEDED
        self.completed_at = now.isoformat()
        self.exit_code = exit_code
        self.logs = logs
        if self.started_at:
            try:
                s_dt = datetime.fromisoformat(self.started_at)
                self.duration_sec = round((now - s_dt).total_seconds(), 2)
            except Exception:
                self.duration_sec = 0.0

    def mark_failed(self, reason: str, exit_code: int = 1, logs: str = "") -> None:
        """Transition job to Failed state."""
        now = datetime.now(timezone.utc)
        self.status = JobStatus.FAILED
        self.completed_at = now.isoformat()
        self.failure_reason = reason
        self.exit_code = exit_code
        self.logs = logs
        if self.started_at:
            try:
                s_dt = datetime.fromisoformat(self.started_at)
                self.duration_sec = round((now - s_dt).total_seconds(), 2)
            except Exception:
                self.duration_sec = 0.0

    def mark_cancelled(self, reason: str = "Cancelled by user") -> None:
        """Transition job to Cancelled state."""
        now = datetime.now(timezone.utc)
        self.status = JobStatus.CANCELLED
        self.completed_at = now.isoformat()
        self.failure_reason = reason
        self.exit_code = -15
        if self.started_at:
            try:
                s_dt = datetime.fromisoformat(self.started_at)
                self.duration_sec = round((now - s_dt).total_seconds(), 2)
            except Exception:
                self.duration_sec = 0.0

    def mark_skipped(self, reason: str = "Upstream task failed") -> None:
        """Transition job to Skipped state."""
        now = datetime.now(timezone.utc)
        self.status = JobStatus.SKIPPED
        self.completed_at = now.isoformat()
        self.failure_reason = reason
        self.duration_sec = 0.0
        self.wait_sec = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary representation."""
        return {
            "job_id": self.job_id,
            "name": self.name,
            "workload_type": self.workload_type,
            "priority": self.priority,
            "requested_cpu": self.requested_cpu,
            "requested_ram_mb": self.requested_ram_mb,
            "requires_gpu": 1 if self.requires_gpu else 0,
            "estimated_vram_mb": self.estimated_vram_mb,
            "status": self.status.value,
            "created_at": self.created_at,
            "queued_at": self.queued_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "exit_code": self.exit_code,
            "duration_sec": self.duration_sec,
            "wait_sec": self.wait_sec,
            "logs": self.logs,
            "failure_reason": self.failure_reason,
            "timeout_sec": self.timeout_sec,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Job:
        """Create Job from database dictionary."""
        status_val = data.get("status", "Pending")
        try:
            status = JobStatus(status_val)
        except ValueError:
            status = JobStatus.PENDING

        return cls(
            job_id=data["job_id"],
            name=data.get("name", "Untitled"),
            workload_type=data.get("workload_type", "cpu_benchmark"),
            priority=int(data.get("priority", 5)),
            requested_cpu=float(data.get("requested_cpu", 1.0)),
            requested_ram_mb=float(data.get("requested_ram_mb", 512.0)),
            requires_gpu=bool(data.get("requires_gpu", 0)),
            estimated_vram_mb=float(data.get("estimated_vram_mb", 0.0)),
            status=status,
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
            queued_at=data.get("queued_at"),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            exit_code=data.get("exit_code"),
            duration_sec=data.get("duration_sec"),
            wait_sec=data.get("wait_sec"),
            logs=data.get("logs", ""),
            failure_reason=data.get("failure_reason"),
            timeout_sec=int(data.get("timeout_sec", 120)),
        )
