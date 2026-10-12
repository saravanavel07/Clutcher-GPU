"""
Resource Allocation Engine for ClutcherGPU.

Performs deterministic admission control checks against host hardware inventory
and active process allocations, providing transparent explanations for every decision.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.hardware.discovery import HardwareInventory
from src.jobs.models import Job

logger = logging.getLogger(__name__)


@dataclass
class AdmissionDecision:
    """Detailed outcome of a resource admission check."""
    admitted: bool
    reason: str
    job_id: str
    snapshot: Dict[str, Any] = field(default_factory=dict)


class ResourceAllocator:
    """Evaluates job resource requirements against system capacity and active workloads."""

    def __init__(self):
        # Application-level active reservation tracking
        self.allocated_cpu: float = 0.0
        self.allocated_ram_mb: float = 0.0
        self.allocated_vram_mb: float = 0.0

    def evaluate_admission(self, job: Job, inventory: HardwareInventory) -> AdmissionDecision:
        """
        Evaluate if job can be scheduled based on inventory and active allocations.
        Returns an explainable AdmissionDecision.
        """
        snapshot = {
            "requested_cpu": job.requested_cpu,
            "requested_ram_mb": job.requested_ram_mb,
            "requires_gpu": job.requires_gpu,
            "estimated_vram_mb": job.estimated_vram_mb,
            "host_logical_cores": inventory.logical_cores,
            "host_available_ram_mb": inventory.available_ram_mb,
            "host_gpu_detected": inventory.gpu_detected,
            "allocated_cpu": self.allocated_cpu,
            "allocated_ram_mb": self.allocated_ram_mb,
            "allocated_vram_mb": self.allocated_vram_mb,
        }

        # 1. CPU Requirement Check
        if job.requested_cpu > inventory.logical_cores:
            reason = (
                f"Requested CPU ({job.requested_cpu} cores) exceeds total host capacity "
                f"({inventory.logical_cores} logical cores)."
            )
            return AdmissionDecision(admitted=False, reason=reason, job_id=job.job_id, snapshot=snapshot)

        # 2. RAM Requirement Check
        remaining_ram = inventory.available_ram_mb - self.allocated_ram_mb
        if job.requested_ram_mb > remaining_ram:
            reason = (
                f"Requested RAM ({job.requested_ram_mb:.0f} MB) exceeds available headroom "
                f"({max(0.0, remaining_ram):.0f} MB remaining after active allocations)."
            )
            return AdmissionDecision(admitted=False, reason=reason, job_id=job.job_id, snapshot=snapshot)

        # 3. GPU Requirement Check
        if job.requires_gpu:
            if not inventory.gpu_detected or not inventory.gpu_devices:
                reason = (
                    "Job explicitly requires NVIDIA GPU acceleration, but the host system "
                    "is running in CPU-only mode (no compatible NVIDIA GPU/NVML interface detected)."
                )
                return AdmissionDecision(admitted=False, reason=reason, job_id=job.job_id, snapshot=snapshot)

            # Check VRAM across available GPUs
            primary_gpu = inventory.gpu_devices[0]
            free_vram = primary_gpu.free_vram_mb if primary_gpu.free_vram_mb is not None else primary_gpu.total_vram_mb
            remaining_vram = free_vram - self.allocated_vram_mb

            if job.estimated_vram_mb > remaining_vram:
                reason = (
                    f"Estimated VRAM requirement ({job.estimated_vram_mb:.0f} MB) exceeds free headroom "
                    f"on {primary_gpu.name} ({max(0.0, remaining_vram):.0f} MB free)."
                )
                return AdmissionDecision(admitted=False, reason=reason, job_id=job.job_id, snapshot=snapshot)

        # Admitted
        reason = (
            f"Admitted: Host has sufficient capacity ({inventory.logical_cores} cores, "
            f"{inventory.available_ram_mb:.0f} MB RAM free"
            + (f", GPU: {inventory.gpu_devices[0].name}" if job.requires_gpu and inventory.gpu_devices else "")
            + ")."
        )
        return AdmissionDecision(admitted=True, reason=reason, job_id=job.job_id, snapshot=snapshot)

    def allocate(self, job: Job) -> None:
        """Reserve application-tracked resources for an active running job."""
        self.allocated_cpu += job.requested_cpu
        self.allocated_ram_mb += job.requested_ram_mb
        if job.requires_gpu:
            self.allocated_vram_mb += job.estimated_vram_mb

    def release(self, job: Job) -> None:
        """Release application-tracked resources upon job completion."""
        self.allocated_cpu = max(0.0, self.allocated_cpu - job.requested_cpu)
        self.allocated_ram_mb = max(0.0, self.allocated_ram_mb - job.requested_ram_mb)
        if job.requires_gpu:
            self.allocated_vram_mb = max(0.0, self.allocated_vram_mb - job.estimated_vram_mb)

    def reset(self) -> None:
        """Reset all tracked allocations."""
        self.allocated_cpu = 0.0
        self.allocated_ram_mb = 0.0
        self.allocated_vram_mb = 0.0
