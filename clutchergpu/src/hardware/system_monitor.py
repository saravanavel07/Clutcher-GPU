"""
System and CPU Hardware Monitoring Module.

Uses psutil to monitor host processor, physical/virtual memory, storage volumes,
and OS telemetry across Windows and Linux environments.
"""

from __future__ import annotations

import os
import platform
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import psutil


@dataclass
class SystemMetrics:
    """Snapshot of host system resource metrics."""
    timestamp: str
    cpu_percent: float
    per_cpu_percent: List[float]
    cpu_count_logical: int
    cpu_count_physical: int
    cpu_freq_mhz: Optional[float]
    ram_total_mb: float
    ram_used_mb: float
    ram_available_mb: float
    ram_percent: float
    swap_total_mb: float
    swap_used_mb: float
    swap_percent: float
    disk_total_gb: float
    disk_used_gb: float
    disk_free_gb: float
    disk_percent: float
    os_name: str
    os_release: str
    os_architecture: str
    python_version: str
    uptime_seconds: float
    boot_time_iso: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics snapshot to dictionary."""
        return {
            "timestamp": self.timestamp,
            "cpu_percent": self.cpu_percent,
            "per_cpu_percent": self.per_cpu_percent,
            "cpu_count_logical": self.cpu_count_logical,
            "cpu_count_physical": self.cpu_count_physical,
            "cpu_freq_mhz": self.cpu_freq_mhz,
            "ram_total_mb": self.ram_total_mb,
            "ram_used_mb": self.ram_used_mb,
            "ram_available_mb": self.ram_available_mb,
            "ram_percent": self.ram_percent,
            "swap_total_mb": self.swap_total_mb,
            "swap_used_mb": self.swap_used_mb,
            "swap_percent": self.swap_percent,
            "disk_total_gb": self.disk_total_gb,
            "disk_used_gb": self.disk_used_gb,
            "disk_free_gb": self.disk_free_gb,
            "disk_percent": self.disk_percent,
            "os_name": self.os_name,
            "os_release": self.os_release,
            "os_architecture": self.os_architecture,
            "python_version": self.python_version,
            "uptime_seconds": self.uptime_seconds,
            "boot_time_iso": self.boot_time_iso,
        }


class SystemMonitor:
    """Collects host machine hardware and resource consumption metrics."""

    def __init__(self):
        self._boot_time = psutil.boot_time()

    def get_metrics(self) -> SystemMetrics:
        """Capture an instantaneous snapshot of host system metrics."""
        now_iso = datetime.now(timezone.utc).isoformat()
        
        # CPU
        cpu_pct = psutil.cpu_percent(interval=None)
        per_cpu = psutil.cpu_percent(interval=None, percpu=True)
        logical_cpus = psutil.cpu_count(logical=True) or 1
        physical_cpus = psutil.cpu_count(logical=False) or logical_cpus

        cpu_freq = None
        try:
            freq = psutil.cpu_freq()
            if freq and freq.current:
                cpu_freq = round(freq.current, 1)
        except Exception:
            cpu_freq = None

        # RAM & Swap
        mem = psutil.virtual_memory()
        ram_total = round(mem.total / (1024 * 1024), 1)
        ram_used = round(mem.used / (1024 * 1024), 1)
        ram_avail = round(mem.available / (1024 * 1024), 1)

        swap = psutil.swap_memory()
        swap_total = round(swap.total / (1024 * 1024), 1)
        swap_used = round(swap.used / (1024 * 1024), 1)

        # Disk (current working drive/partition)
        try:
            target_path = os.getcwd()
            disk = psutil.disk_usage(target_path)
            disk_total = round(disk.total / (1024 * 1024 * 1024), 2)
            disk_used = round(disk.used / (1024 * 1024 * 1024), 2)
            disk_free = round(disk.free / (1024 * 1024 * 1024), 2)
            disk_pct = disk.percent
        except Exception:
            disk_total, disk_used, disk_free, disk_pct = 0.0, 0.0, 0.0, 0.0

        # OS and Uptime
        uptime = round(time.time() - self._boot_time, 1)
        boot_dt = datetime.fromtimestamp(self._boot_time, tz=timezone.utc).isoformat()

        return SystemMetrics(
            timestamp=now_iso,
            cpu_percent=cpu_pct,
            per_cpu_percent=per_cpu,
            cpu_count_logical=logical_cpus,
            cpu_count_physical=physical_cpus,
            cpu_freq_mhz=cpu_freq,
            ram_total_mb=ram_total,
            ram_used_mb=ram_used,
            ram_available_mb=ram_avail,
            ram_percent=mem.percent,
            swap_total_mb=swap_total,
            swap_used_mb=swap_used,
            swap_percent=swap.percent,
            disk_total_gb=disk_total,
            disk_used_gb=disk_used,
            disk_free_gb=disk_free,
            disk_percent=disk_pct,
            os_name=platform.system(),
            os_release=platform.release(),
            os_architecture=platform.machine(),
            python_version=platform.python_version(),
            uptime_seconds=uptime,
            boot_time_iso=boot_dt,
        )
