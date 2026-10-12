"""
Multi-Stage Pipeline Orchestration Engine for ClutcherGPU.

Executes structured task pipelines with topological dependency ordering,
failure propagation, task skipping, and JSON report generation.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from src.jobs.models import Job, JobPriority, JobStatus
from src.jobs.runner import JobRunner
from src.orchestration.dependencies import DependencyGraph
from src.storage.database import DatabaseManager

logger = logging.getLogger(__name__)


@dataclass
class PipelineTask:
    """An individual task within a pipeline stage."""
    task_id: str
    name: str
    workload_type: str
    dependencies: List[str] = field(default_factory=list)
    requested_cpu: float = 1.0
    requested_ram_mb: float = 512.0
    requires_gpu: bool = False
    estimated_vram_mb: float = 0.0
    timeout_sec: int = 120
    status: JobStatus = JobStatus.PENDING
    exit_code: Optional[int] = None
    duration_sec: Optional[float] = None
    logs: str = ""
    failure_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize task state to dict."""
        return {
            "task_id": self.task_id,
            "name": self.name,
            "workload_type": self.workload_type,
            "dependencies": self.dependencies,
            "requested_cpu": self.requested_cpu,
            "requested_ram_mb": self.requested_ram_mb,
            "requires_gpu": self.requires_gpu,
            "estimated_vram_mb": self.estimated_vram_mb,
            "timeout_sec": self.timeout_sec,
            "status": self.status.value,
            "exit_code": self.exit_code,
            "duration_sec": self.duration_sec,
            "logs": self.logs,
            "failure_reason": self.failure_reason,
        }


@dataclass
class PipelineRunReport:
    """Consolidated summary of a pipeline execution."""
    run_id: str
    pipeline_name: str
    status: str
    total_tasks: int
    succeeded_tasks: int
    failed_tasks: int
    skipped_tasks: int
    created_at: str
    completed_at: str
    duration_sec: float
    task_reports: List[Dict[str, Any]]

    def to_json(self) -> str:
        """Render report to JSON string."""
        return json.dumps({
            "run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "status": self.status,
            "total_tasks": self.total_tasks,
            "succeeded_tasks": self.succeeded_tasks,
            "failed_tasks": self.failed_tasks,
            "skipped_tasks": self.skipped_tasks,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "duration_sec": self.duration_sec,
            "tasks": self.task_reports,
        }, indent=2)


class Pipeline:
    """Manages multi-task pipeline execution and failure propagation."""

    def __init__(self, name: str = "Standard Pipeline"):
        self.pipeline_id = f"pipe-{uuid.uuid4().hex[:8]}"
        self.name = name
        self.tasks: Dict[str, PipelineTask] = {}

    def add_task(self, task: PipelineTask) -> None:
        """Register task in pipeline."""
        self.tasks[task.task_id] = task

    def validate(self) -> List[str]:
        """Validate pipeline graph and return execution order."""
        graph = DependencyGraph()
        for task_id, task in self.tasks.items():
            graph.add_task(task_id, task.dependencies)
        return graph.get_execution_order()

    def run(
        self,
        db: Optional[DatabaseManager] = None,
        on_task_update: Optional[Callable[[PipelineTask], None]] = None
    ) -> PipelineRunReport:
        """
        Execute tasks sequentially in dependency order with failure propagation.
        """
        execution_order = self.validate()
        created_at = datetime.now(timezone.utc).isoformat()
        start_time = time.time()

        succeeded = 0
        failed = 0
        skipped = 0

        failed_task_ids: set[str] = set()

        for task_id in execution_order:
            task = self.tasks[task_id]

            # Check if any prerequisite failed or was skipped
            upstream_failed = any(dep in failed_task_ids for dep in task.dependencies)

            if upstream_failed:
                task.status = JobStatus.SKIPPED
                task.failure_reason = "Upstream prerequisite task failed or was skipped."
                task.duration_sec = 0.0
                failed_task_ids.add(task_id)
                skipped += 1
                if on_task_update:
                    on_task_update(task)
                continue

            # Convert task to Job for execution
            job = Job(
                job_id=f"{self.pipeline_id}-{task.task_id}",
                name=f"[{self.name}] {task.name}",
                workload_type=task.workload_type,
                priority=JobPriority.HIGH.value,
                requested_cpu=task.requested_cpu,
                requested_ram_mb=task.requested_ram_mb,
                requires_gpu=task.requires_gpu,
                estimated_vram_mb=task.estimated_vram_mb,
                timeout_sec=task.timeout_sec,
            )

            task.status = JobStatus.RUNNING
            if on_task_update:
                on_task_update(task)

            # Run job
            completed_job = JobRunner.run_job(job)

            # Reflect outcomes back to task
            task.status = completed_job.status
            task.exit_code = completed_job.exit_code
            task.duration_sec = completed_job.duration_sec
            task.logs = completed_job.logs
            task.failure_reason = completed_job.failure_reason

            if completed_job.status == JobStatus.SUCCEEDED:
                succeeded += 1
            else:
                failed += 1
                failed_task_ids.add(task_id)

            if db:
                db.insert_job(completed_job.to_dict())

            if on_task_update:
                on_task_update(task)

        total_duration = round(time.time() - start_time, 2)
        completed_at = datetime.now(timezone.utc).isoformat()

        overall_status = "Succeeded" if failed == 0 and skipped == 0 else "Failed"

        report = PipelineRunReport(
            run_id=self.pipeline_id,
            pipeline_name=self.name,
            status=overall_status,
            total_tasks=len(self.tasks),
            succeeded_tasks=succeeded,
            failed_tasks=failed,
            skipped_tasks=skipped,
            created_at=created_at,
            completed_at=completed_at,
            duration_sec=total_duration,
            task_reports=[t.to_dict() for t in self.tasks.values()],
        )

        if db:
            db.record_pipeline_run({
                "run_id": report.run_id,
                "pipeline_name": report.pipeline_name,
                "status": report.status,
                "total_tasks": report.total_tasks,
                "succeeded_tasks": report.succeeded_tasks,
                "failed_tasks": report.failed_tasks,
                "created_at": report.created_at,
                "completed_at": report.completed_at,
                "duration_sec": report.duration_sec,
                "report_json": report.to_json(),
            })

        return report

    @classmethod
    def create_sample_pipeline(cls) -> Pipeline:
        """Create a default 4-stage hardware diagnostics and compute pipeline."""
        p = cls(name="Hardware Discovery & Workload Benchmark Pipeline")
        p.add_task(PipelineTask(
            task_id="stage-1-diag",
            name="Hardware Diagnostics & Probing",
            workload_type="hardware_diagnostics",
            dependencies=[],
            requested_cpu=1.0,
            requested_ram_mb=256.0,
        ))
        p.add_task(PipelineTask(
            task_id="stage-2-cpu-bench",
            name="CPU Prime Arithmetic Benchmark",
            workload_type="cpu_benchmark",
            dependencies=["stage-1-diag"],
            requested_cpu=1.0,
            requested_ram_mb=512.0,
        ))
        p.add_task(PipelineTask(
            task_id="stage-3-prep",
            name="Data Standardization & Preprocessing",
            workload_type="data_preprocessing",
            dependencies=["stage-2-cpu-bench"],
            requested_cpu=1.0,
            requested_ram_mb=512.0,
        ))
        p.add_task(PipelineTask(
            task_id="stage-4-matrix",
            name="Matrix Arithmetic Evaluation",
            workload_type="matrix_multiplication",
            dependencies=["stage-3-prep"],
            requested_cpu=2.0,
            requested_ram_mb=1024.0,
        ))
        return p
