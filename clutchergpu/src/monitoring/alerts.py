"""
Threshold-Based Alerting Engine for ClutcherGPU.

Continuously inspects telemetry against configurable thresholds, detects
hardware status transitions, prevents duplicate flapping, and logs recommended remediation actions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from config import AppConfig, CONFIG
from src.hardware.discovery import HardwareInventory
from src.hardware.system_monitor import SystemMetrics
from src.jobs.models import Job, JobStatus
from src.storage.database import DatabaseManager

logger = logging.getLogger(__name__)


class AlertSeverity(str, Enum):
    """Classification of alert criticality."""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class AlertItem:
    """An alert notification instance."""
    severity: AlertSeverity
    metric_name: str
    observed_value: Optional[float]
    threshold_value: Optional[float]
    device_or_job: str
    message: str
    suggested_action: str
    timestamp: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to database dictionary."""
        return {
            "timestamp": self.timestamp or datetime.now(timezone.utc).isoformat(),
            "severity": self.severity.value,
            "metric_name": self.metric_name,
            "observed_value": self.observed_value,
            "threshold_value": self.threshold_value,
            "device_or_job": self.device_or_job,
            "message": self.message,
            "suggested_action": self.suggested_action,
            "acknowledged": 0,
        }


class AlertEngine:
    """Evaluates telemetry snapshots and raises persistent alerts."""

    def __init__(self, db: DatabaseManager, config: Optional[AppConfig] = None):
        self.db = db
        self.config = config or CONFIG
        self._last_gpu_count: Optional[int] = None

    def evaluate_hardware(self, sys_metrics: SystemMetrics, inventory: HardwareInventory) -> List[AlertItem]:
        """Check hardware thresholds and log triggered alerts."""
        alerts: List[AlertItem] = []
        now_iso = datetime.now(timezone.utc).isoformat()

        # 1. CPU Utilization
        if sys_metrics.cpu_percent >= self.config.cpu_alert_percent:
            sev = AlertSeverity.CRITICAL if sys_metrics.cpu_percent >= 95.0 else AlertSeverity.WARNING
            alerts.append(AlertItem(
                severity=sev,
                metric_name="CPU_UTILIZATION_HIGH",
                observed_value=sys_metrics.cpu_percent,
                threshold_value=self.config.cpu_alert_percent,
                device_or_job="Host CPU",
                message=f"CPU utilization reached {sys_metrics.cpu_percent:.1f}% (Threshold: {self.config.cpu_alert_percent:.1f}%).",
                suggested_action="Throttle concurrent background workloads or reduce requested task CPU limits.",
                timestamp=now_iso,
            ))

        # 2. System RAM Usage
        if sys_metrics.ram_percent >= self.config.ram_alert_percent:
            sev = AlertSeverity.CRITICAL if sys_metrics.ram_percent >= 95.0 else AlertSeverity.WARNING
            alerts.append(AlertItem(
                severity=sev,
                metric_name="RAM_UTILIZATION_HIGH",
                observed_value=sys_metrics.ram_percent,
                threshold_value=self.config.ram_alert_percent,
                device_or_job="System RAM",
                message=f"System RAM usage reached {sys_metrics.ram_percent:.1f}% (Threshold: {self.config.ram_alert_percent:.1f}%).",
                suggested_action="Investigate memory leaks, release cached datasets, or pause non-essential batch workloads.",
                timestamp=now_iso,
            ))

        # 3. GPU Metrics (when GPUs are present)
        if inventory.gpu_detected:
            for gpu in inventory.gpu_devices:
                # Temperature
                if gpu.temperature_c is not None and gpu.temperature_c >= self.config.gpu_temp_alert_c:
                    sev = AlertSeverity.CRITICAL if gpu.temperature_c >= 88.0 else AlertSeverity.WARNING
                    alerts.append(AlertItem(
                        severity=sev,
                        metric_name="GPU_TEMPERATURE_HIGH",
                        observed_value=gpu.temperature_c,
                        threshold_value=self.config.gpu_temp_alert_c,
                        device_or_job=f"GPU-{gpu.index} ({gpu.name})",
                        message=f"GPU temperature reached {gpu.temperature_c:.1f}°C (Threshold: {self.config.gpu_temp_alert_c:.1f}°C).",
                        suggested_action="Inspect fan profile, airflow, thermal paste, or throttle intensive CUDA tasks.",
                        timestamp=now_iso,
                    ))

                # VRAM Usage
                if gpu.used_vram_mb is not None and gpu.total_vram_mb > 0:
                    vram_pct = (gpu.used_vram_mb / gpu.total_vram_mb) * 100.0
                    if vram_pct >= self.config.vram_alert_percent:
                        alerts.append(AlertItem(
                            severity=AlertSeverity.WARNING,
                            metric_name="VRAM_UTILIZATION_HIGH",
                            observed_value=round(vram_pct, 1),
                            threshold_value=self.config.vram_alert_percent,
                            device_or_job=f"GPU-{gpu.index} ({gpu.name})",
                            message=f"VRAM usage reached {vram_pct:.1f}% ({gpu.used_vram_mb:.0f}/{gpu.total_vram_mb:.0f} MB).",
                            suggested_action="Reduce batch sizes, offload layers, or empty PyTorch CUDA cache.",
                            timestamp=now_iso,
                        ))

        # 4. Hardware Availability Transition
        curr_gpu_count = inventory.gpu_count
        if self._last_gpu_count is not None and self._last_gpu_count > 0 and curr_gpu_count == 0:
            alerts.append(AlertItem(
                severity=AlertSeverity.CRITICAL,
                metric_name="GPU_HARDWARE_DISCONNECTED",
                observed_value=0.0,
                threshold_value=1.0,
                device_or_job="PCIe / NVML Subsystem",
                message="Previously detected NVIDIA GPU is no longer responding or driver lost communication.",
                suggested_action="Check PCIe physical connection, power delivery, or check dmesg/Event Viewer for driver crash.",
                timestamp=now_iso,
            ))
        self._last_gpu_count = curr_gpu_count

        # Persist triggered alerts
        for item in alerts:
            self.db.record_alert(item.to_dict())

        return alerts

    def check_job_event(self, job: Job) -> Optional[AlertItem]:
        """Generate alert on job failure or timeout."""
        if job.status == JobStatus.FAILED:
            now_iso = datetime.now(timezone.utc).isoformat()
            is_timeout = "timeout" in (job.failure_reason or "").lower()
            metric = "JOB_TIMEOUT" if is_timeout else "JOB_FAILURE"
            sev = AlertSeverity.WARNING if not is_timeout else AlertSeverity.CRITICAL

            alert = AlertItem(
                severity=sev,
                metric_name=metric,
                observed_value=float(job.duration_sec or 0.0),
                threshold_value=float(job.timeout_sec),
                device_or_job=f"Job {job.job_id} ({job.name})",
                message=f"Job failed: {job.failure_reason}",
                suggested_action="Review job execution logs, check resource limits, or extend timeout threshold.",
                timestamp=now_iso,
            )
            self.db.record_alert(alert.to_dict())
            return alert
        return None
