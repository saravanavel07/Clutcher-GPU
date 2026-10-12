"""
Workload Queue and Concurrency Scheduler for ClutcherGPU.

Coordinates job submission, priority sorting, resource admission checks,
concurrent execution pools, and persistent history tracking.
"""

from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

from config import AppConfig, CONFIG
from src.hardware.discovery import HardwareDiscovery
from src.jobs.cancellation import CancellationToken
from src.jobs.models import Job, JobStatus
from src.jobs.runner import JobRunner
from src.scheduler.allocator import AdmissionDecision, ResourceAllocator
from src.scheduler.policies import SchedulingPolicy, sort_jobs
from src.storage.database import DatabaseManager

logger = logging.getLogger(__name__)


class JobQueue:
    """Thread-safe priority-aware queue for pending workloads."""

    def __init__(self, policy: SchedulingPolicy = SchedulingPolicy.PRIORITY_FIFO):
        self._jobs: List[Job] = []
        self._lock = threading.Lock()
        self.policy = policy

    def enqueue(self, job: Job) -> None:
        """Add job to queue and mark it queued."""
        with self._lock:
            job.mark_queued()
            self._jobs.append(job)
            self._sort()

    def dequeue(self) -> Optional[Job]:
        """Pop the highest priority job next in order."""
        with self._lock:
            if not self._jobs:
                return None
            return self._jobs.pop(0)

    def peek(self) -> Optional[Job]:
        """View next job without removing it."""
        with self._lock:
            return self._jobs[0] if self._jobs else None

    def list_all(self) -> List[Job]:
        """Return a copy of currently queued jobs."""
        with self._lock:
            return list(self._jobs)

    def remove(self, job_id: str) -> Optional[Job]:
        """Remove a specific job from queue."""
        with self._lock:
            for i, j in enumerate(self._jobs):
                if j.job_id == job_id:
                    return self._jobs.pop(i)
        return None

    def _sort(self) -> None:
        """Internal sort based on active policy."""
        self._jobs = sort_jobs(self._jobs, self.policy)

    def set_policy(self, policy: SchedulingPolicy) -> None:
        """Change policy and re-sort queue."""
        with self._lock:
            self.policy = policy
            self._sort()

    def __len__(self) -> int:
        with self._lock:
            return len(self._jobs)


class WorkloadScheduler:
    """Central orchestrator managing job lifecycle, admission, and execution."""

    def __init__(
        self,
        db: DatabaseManager,
        discovery: Optional[HardwareDiscovery] = None,
        config: Optional[AppConfig] = None,
    ):
        self.db = db
        self.discovery = discovery or HardwareDiscovery()
        self.config = config or CONFIG
        self.queue = JobQueue()
        self.allocator = ResourceAllocator()

        self._active_jobs: Dict[str, Job] = {}
        self._cancellation_tokens: Dict[str, CancellationToken] = {}
        self._lock = threading.Lock()

        self._executor = ThreadPoolExecutor(
            max_workers=self.config.max_concurrent_jobs,
            thread_name_prefix="clutcher-worker"
        )

    def submit_job(self, job: Job) -> Job:
        """Submit a new job into the scheduler system."""
        # Persist initial job record
        self.db.insert_job(job.to_dict())
        self.queue.enqueue(job)
        self.db.update_job_status(job.job_id, {"status": job.status.value, "queued_at": job.queued_at})
        logger.info("Enqueued job %s (%s) with priority %d", job.job_id, job.name, job.priority)
        self.process_queue()
        return job

    def process_queue(self) -> int:
        """
        Evaluate queue against current hardware and available concurrency slots.
        Launches eligible jobs. Returns number of dispatched jobs.
        """
        with self._lock:
            available_slots = self.config.max_concurrent_jobs - len(self._active_jobs)
            if available_slots <= 0:
                return 0

        inventory = self.discovery.discover()
        dispatched_count = 0

        # We inspect pending jobs in queue
        queued_jobs = self.queue.list_all()

        for candidate in queued_jobs:
            with self._lock:
                if len(self._active_jobs) >= self.config.max_concurrent_jobs:
                    break

            # Evaluate admission
            decision: AdmissionDecision = self.allocator.evaluate_admission(candidate, inventory)

            # Persist decision
            self.db.record_allocation_decision(
                job_id=candidate.job_id,
                decision="ADMITTED" if decision.admitted else "REJECTED",
                reason=decision.reason,
                snapshot=decision.snapshot
            )

            if decision.admitted:
                # Remove from queue and mark running
                job_to_run = self.queue.remove(candidate.job_id)
                if not job_to_run:
                    continue

                cancel_token = CancellationToken()
                with self._lock:
                    self._active_jobs[job_to_run.job_id] = job_to_run
                    self._cancellation_tokens[job_to_run.job_id] = cancel_token
                    self.allocator.allocate(job_to_run)

                self._executor.submit(self._execute_worker, job_to_run, cancel_token)
                dispatched_count += 1
            else:
                # If cannot be admitted due to hard incompatibilities (e.g., requires GPU on CPU host)
                if not candidate.requires_gpu or not inventory.gpu_detected:
                    if candidate.requested_cpu > inventory.logical_cores or (candidate.requires_gpu and not inventory.gpu_detected):
                        # Permanently reject invalid configuration to prevent queue blockage
                        rejected_job = self.queue.remove(candidate.job_id)
                        if rejected_job:
                            rejected_job.mark_failed(reason=decision.reason, exit_code=1, logs=decision.reason)
                            self.db.update_job_status(rejected_job.job_id, rejected_job.to_dict())

        return dispatched_count

    def _execute_worker(self, job: Job, token: CancellationToken) -> None:
        """Worker thread entry point."""
        try:
            self.db.update_job_status(job.job_id, {
                "status": JobStatus.RUNNING.value,
                "started_at": job.started_at,
                "wait_sec": job.wait_sec,
            })

            # Run workload safely
            JobRunner.run_job(job, cancellation_token=token)

            # Update database
            self.db.update_job_status(job.job_id, job.to_dict())

        finally:
            with self._lock:
                self.allocator.release(job)
                self._active_jobs.pop(job.job_id, None)
                self._cancellation_tokens.pop(job.job_id, None)

            # Trigger processing of remaining queue
            self.process_queue()

    def cancel_job(self, job_id: str) -> bool:
        """Cancel an active or queued job."""
        # 1. Check if running
        with self._lock:
            token = self._cancellation_tokens.get(job_id)
            if token:
                token.cancel()
                return True

        # 2. Check if in queue
        removed = self.queue.remove(job_id)
        if removed:
            removed.mark_cancelled("Cancelled while waiting in queue.")
            self.db.update_job_status(removed.job_id, removed.to_dict())
            return True

        return False

    def get_active_jobs(self) -> List[Job]:
        """List currently executing jobs."""
        with self._lock:
            return list(self._active_jobs.values())

    def get_queued_jobs(self) -> List[Job]:
        """List pending jobs in queue."""
        return self.queue.list_all()

    def shutdown(self) -> None:
        """Gracefully terminate executor threads."""
        with self._lock:
            for token in self._cancellation_tokens.values():
                token.cancel()
        self._executor.shutdown(wait=False)
