"""
Metrics History Collector for ClutcherGPU.

Samples host CPU, RAM, disk, and GPU sensors, persisting timestamped snapshots
into SQLite and applying data retention policies.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from config import AppConfig, CONFIG
from src.hardware.discovery import HardwareDiscovery, HardwareInventory
from src.hardware.system_monitor import SystemMetrics, SystemMonitor
from src.storage.database import DatabaseManager

logger = logging.getLogger(__name__)


class MetricsHistoryCollector:
    """Manages periodic sampling and retention cleanup of hardware telemetry."""

    def __init__(
        self,
        db: DatabaseManager,
        discovery: Optional[HardwareDiscovery] = None,
        config: Optional[AppConfig] = None,
    ):
        self.db = db
        self.discovery = discovery or HardwareDiscovery()
        self.config = config or CONFIG

    def sample_and_store(self) -> Dict[str, Any]:
        """Poll current hardware state and store a new snapshot in SQLite."""
        sys_metrics: SystemMetrics = self.discovery.system_monitor.get_metrics()
        inventory: HardwareInventory = self.discovery.discover()

        gpu_detected = 1 if inventory.gpu_detected else 0
        gpu_name = None
        gpu_util = None
        vram_used = None
        vram_total = None
        gpu_temp = None
        power_w = None

        if inventory.gpu_detected and inventory.gpu_devices:
            primary_gpu = inventory.gpu_devices[0]
            gpu_name = primary_gpu.name
            gpu_util = primary_gpu.gpu_utilization_percent
            vram_used = primary_gpu.used_vram_mb
            vram_total = primary_gpu.total_vram_mb
            gpu_temp = primary_gpu.temperature_c
            power_w = primary_gpu.power_draw_w

        sample = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cpu_percent": sys_metrics.cpu_percent,
            "ram_percent": sys_metrics.ram_percent,
            "ram_used_mb": sys_metrics.ram_used_mb,
            "ram_total_mb": sys_metrics.ram_total_mb,
            "disk_percent": sys_metrics.disk_percent,
            "gpu_detected": gpu_detected,
            "gpu_name": gpu_name,
            "gpu_util_percent": gpu_util,
            "vram_used_mb": vram_used,
            "vram_total_mb": vram_total,
            "gpu_temp_c": gpu_temp,
            "power_w": power_w,
        }

        self.db.record_metrics(sample)

        # Apply periodic retention cleanup
        self.db.purge_old_metrics(retention_hours=self.config.metrics_retention_hours)

        return sample

    def get_history(self, limit: int = 120) -> List[Dict[str, Any]]:
        """Retrieve recent ordered metrics."""
        return self.db.get_recent_metrics(limit=limit)
