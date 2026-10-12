"""
ClutcherGPU Configuration Module.

Handles environment loading, application constants, default thresholds,
and hardware scheduler limits with explicit validation.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Set

# Explicitly load .env file if it exists
try:
    from dotenv import load_dotenv

    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
    else:
        # Also check root workspace
        load_dotenv()
except ImportError:
    pass


# Official Project Identity Colors — Metallic Dark Blue & Parrot Green Hybrid
COLOR_PRIMARY = "#8BFF45"     # Electric Parrot green
COLOR_SECONDARY = "#B4FF83"   # Light lime green
COLOR_METAL_BLUE = "#3B82F6"  # Metallic electric blue
COLOR_METAL_CYAN = "#38BDF8"  # Metallic ice cyan
COLOR_BACKGROUND = "#0B111A"  # Deep dark metallic blue void
COLOR_SIDEBAR = "#0F1724"     # Brushed metallic dark blue sidebar
COLOR_CARDS = "#141E2D"       # Metallic slate dark blue cards
COLOR_BORDERS = "#22334A"     # Metallic steel blue border
COLOR_TEXT = "#EDF4FC"        # Clean metallic high-contrast light text
COLOR_MUTED = "#8CA5C0"       # Metallic slate-blue muted text
COLOR_DANGER = "#FF5555"      # High severity alert
COLOR_WARNING = "#FFAA00"     # Warning alert
COLOR_INFO = "#38BDF8"        # Informational alert (Metallic ice cyan)


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration with validation."""
    db_path: str
    monitor_interval: int
    cpu_alert_percent: float
    ram_alert_percent: float
    gpu_temp_alert_c: float
    vram_alert_percent: float
    max_concurrent_jobs: int
    default_job_timeout: int
    metrics_retention_hours: int
    enable_particles: bool

    @classmethod
    def from_env(cls) -> AppConfig:
        """Construct config with environment overrides and validated fallbacks."""
        db_path = os.getenv("CLUTCHER_DB_PATH", "clutchergpu.db")

        try:
            monitor_interval = max(1, int(os.getenv("CLUTCHER_MONITOR_INTERVAL", "3")))
        except ValueError:
            monitor_interval = 3

        try:
            cpu_alert = min(100.0, max(1.0, float(os.getenv("CLUTCHER_CPU_ALERT_PERCENT", "85.0"))))
        except ValueError:
            cpu_alert = 85.0

        try:
            ram_alert = min(100.0, max(1.0, float(os.getenv("CLUTCHER_RAM_ALERT_PERCENT", "90.0"))))
        except ValueError:
            ram_alert = 90.0

        try:
            gpu_temp_alert = min(120.0, max(30.0, float(os.getenv("CLUTCHER_GPU_TEMP_ALERT_C", "82.0"))))
        except ValueError:
            gpu_temp_alert = 82.0

        try:
            vram_alert = min(100.0, max(1.0, float(os.getenv("CLUTCHER_VRAM_ALERT_PERCENT", "90.0"))))
        except ValueError:
            vram_alert = 90.0

        try:
            max_concurrent = max(1, int(os.getenv("CLUTCHER_MAX_CONCURRENT_JOBS", "2")))
        except ValueError:
            max_concurrent = 2

        try:
            default_timeout = max(5, int(os.getenv("CLUTCHER_JOB_TIMEOUT_SECONDS", "120")))
        except ValueError:
            default_timeout = 120

        try:
            retention_hours = max(1, int(os.getenv("CLUTCHER_METRICS_RETENTION_HOURS", "48")))
        except ValueError:
            retention_hours = 48

        enable_particles_str = os.getenv("CLUTCHER_ENABLE_PARTICLES", "true").lower()
        enable_particles = enable_particles_str in ("1", "true", "yes", "on")

        return cls(
            db_path=db_path,
            monitor_interval=monitor_interval,
            cpu_alert_percent=cpu_alert,
            ram_alert_percent=ram_alert,
            gpu_temp_alert_c=gpu_temp_alert,
            vram_alert_percent=vram_alert,
            max_concurrent_jobs=max_concurrent,
            default_job_timeout=default_timeout,
            metrics_retention_hours=retention_hours,
            enable_particles=enable_particles,
        )


# Allow-list of safe built-in workload types (Security policy: no arbitrary code execution)
ALLOWED_WORKLOAD_TYPES: Set[str] = {
    "hardware_diagnostics",
    "cpu_benchmark",
    "data_preprocessing",
    "matrix_multiplication",
    "pytorch_demo",
    "memory_stress_test",
}

# Global default config instance
CONFIG = AppConfig.from_env()
