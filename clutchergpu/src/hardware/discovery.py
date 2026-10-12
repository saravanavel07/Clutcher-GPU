"""
Unified Hardware Discovery Module for ClutcherGPU.

Combines system CPU/RAM discovery and NVIDIA GPU detection into a single,
comprehensive HardwareInventory snapshot. Operates reliably in CPU-only mode.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.hardware.nvidia_monitor import GpuDeviceInfo, NvidiaMonitor
from src.hardware.system_monitor import SystemMetrics, SystemMonitor


@dataclass
class HardwareInventory:
    """Consolidated hardware specifications and live state."""
    timestamp: str
    execution_mode: str  # "GPU-Accelerated" or "CPU-Only"
    cpu_model: str
    logical_cores: int
    physical_cores: int
    cpu_freq_mhz: Optional[float]
    total_ram_mb: float
    available_ram_mb: float
    total_disk_gb: float
    available_disk_gb: float
    os_info: str
    python_version: str
    gpu_detected: bool
    gpu_count: int
    gpu_devices: List[GpuDeviceInfo] = field(default_factory=list)
    gpu_diagnostic_note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert inventory snapshot to dictionary."""
        return {
            "timestamp": self.timestamp,
            "execution_mode": self.execution_mode,
            "cpu_model": self.cpu_model,
            "logical_cores": self.logical_cores,
            "physical_cores": self.physical_cores,
            "cpu_freq_mhz": self.cpu_freq_mhz,
            "total_ram_mb": self.total_ram_mb,
            "available_ram_mb": self.available_ram_mb,
            "total_disk_gb": self.total_disk_gb,
            "available_disk_gb": self.available_disk_gb,
            "os_info": self.os_info,
            "python_version": self.python_version,
            "gpu_detected": self.gpu_detected,
            "gpu_count": self.gpu_count,
            "gpu_devices": [g.to_dict() for g in self.gpu_devices],
            "gpu_diagnostic_note": self.gpu_diagnostic_note,
        }


class HardwareDiscovery:
    """Discovers host hardware resources and monitors changes."""

    def __init__(self, nvidia_monitor: Optional[NvidiaMonitor] = None, system_monitor: Optional[SystemMonitor] = None):
        self.nvidia_monitor = nvidia_monitor or NvidiaMonitor()
        self.system_monitor = system_monitor or SystemMonitor()

    def discover(self) -> HardwareInventory:
        """Perform comprehensive hardware inspection."""
        sys_metrics = self.system_monitor.get_metrics()
        gpu_devices = self.nvidia_monitor.get_devices()
        gpu_detected = len(gpu_devices) > 0
        gpu_summary = self.nvidia_monitor.get_status_summary()

        if gpu_detected:
            execution_mode = "GPU-Accelerated"
            diagnostic_note = f"Active NVIDIA GPU detected via {gpu_devices[0].source}."
        else:
            execution_mode = "CPU-Only"
            diagnostic_note = gpu_summary.get("init_error") or "No compatible NVIDIA GPU / NVML interface detected."

        return HardwareInventory(
            timestamp=datetime.now(timezone.utc).isoformat(),
            execution_mode=execution_mode,
            cpu_model=f"{sys_metrics.os_architecture} ({sys_metrics.cpu_count_physical} Physical Cores)",
            logical_cores=sys_metrics.cpu_count_logical,
            physical_cores=sys_metrics.cpu_count_physical,
            cpu_freq_mhz=sys_metrics.cpu_freq_mhz,
            total_ram_mb=sys_metrics.ram_total_mb,
            available_ram_mb=sys_metrics.ram_available_mb,
            total_disk_gb=sys_metrics.disk_total_gb,
            available_disk_gb=sys_metrics.disk_free_gb,
            os_info=f"{sys_metrics.os_name} {sys_metrics.os_release}",
            python_version=sys_metrics.python_version,
            gpu_detected=gpu_detected,
            gpu_count=len(gpu_devices),
            gpu_devices=gpu_devices,
            gpu_diagnostic_note=diagnostic_note,
        )
