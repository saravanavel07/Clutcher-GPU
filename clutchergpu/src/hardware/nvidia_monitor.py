"""
NVIDIA GPU Hardware Monitoring Module.

Uses NVML (via nvidia-ml-py) as primary discovery layer and falls back to
nvidia-smi command-line query when NVML fails or is uninitialized.
Never fabricates metrics. Unsupported metrics are explicitly marked None
or 'Unsupported'/'Unavailable'.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Try importing pynvml
NVML_AVAILABLE = False
try:
    import pynvml
    NVML_AVAILABLE = True
except ImportError:
    try:
        import nvidia_smi as pynvml  # type: ignore
        NVML_AVAILABLE = True
    except ImportError:
        NVML_AVAILABLE = False


@dataclass
class GpuProcessInfo:
    """Active process on a GPU device."""
    pid: int
    name: str
    used_vram_mb: Optional[float] = None


@dataclass
class GpuDeviceInfo:
    """Detailed hardware status for an individual NVIDIA GPU."""
    index: int
    name: str
    uuid: str
    driver_version: str
    total_vram_mb: float
    used_vram_mb: Optional[float] = None
    free_vram_mb: Optional[float] = None
    gpu_utilization_percent: Optional[float] = None
    memory_utilization_percent: Optional[float] = None
    temperature_c: Optional[float] = None
    power_draw_w: Optional[float] = None
    power_limit_w: Optional[float] = None
    fan_speed_percent: Optional[float] = None
    active_processes: List[GpuProcessInfo] = field(default_factory=list)
    source: str = "NVML"  # "NVML", "nvidia-smi", or "Unavailable"

    def to_dict(self) -> Dict[str, Any]:
        """Convert device info to dictionary representation."""
        return {
            "index": self.index,
            "name": self.name,
            "uuid": self.uuid,
            "driver_version": self.driver_version,
            "total_vram_mb": self.total_vram_mb,
            "used_vram_mb": self.used_vram_mb,
            "free_vram_mb": self.free_vram_mb,
            "gpu_utilization_percent": self.gpu_utilization_percent,
            "memory_utilization_percent": self.memory_utilization_percent,
            "temperature_c": self.temperature_c,
            "power_draw_w": self.power_draw_w,
            "power_limit_w": self.power_limit_w,
            "fan_speed_percent": self.fan_speed_percent,
            "process_count": len(self.active_processes),
            "source": self.source,
        }


class NvidiaMonitor:
    """Manages NVIDIA GPU discovery, metric polling, and fallbacks."""

    def __init__(self):
        self._nvml_initialized = False
        self._init_error: Optional[str] = None
        self._try_init_nvml()

    def _try_init_nvml(self) -> None:
        """Attempt to initialize NVML library safely."""
        if not NVML_AVAILABLE:
            self._init_error = "nvidia-ml-py / pynvml package is not installed."
            return

        try:
            pynvml.nvmlInit()
            self._nvml_initialized = True
            self._init_error = None
        except Exception as e:
            self._nvml_initialized = False
            self._init_error = f"NVML initialization failed: {e}"
            logger.debug(self._init_error)

    def is_available(self) -> bool:
        """Check if any NVIDIA GPU interface is functional."""
        if self._nvml_initialized:
            try:
                count = pynvml.nvmlDeviceGetCount()
                return count > 0
            except Exception:
                pass
        return self._check_nvidia_smi()

    def _check_nvidia_smi(self) -> bool:
        """Check if nvidia-smi executable exists and responds."""
        smi_path = shutil.which("nvidia-smi")
        if not smi_path:
            return False
        try:
            res = subprocess.run(
                [smi_path, "-L"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=2,
                check=False
            )
            return res.returncode == 0 and len(res.stdout.strip()) > 0
        except Exception:
            return False

    def get_devices(self) -> List[GpuDeviceInfo]:
        """Query all available NVIDIA GPUs using NVML or nvidia-smi fallback."""
        if self._nvml_initialized:
            try:
                return self._query_via_nvml()
            except Exception as e:
                logger.warning("NVML query encountered error, falling back to nvidia-smi: %s", e)

        if self._check_nvidia_smi():
            return self._query_via_smi()

        return []

    def _query_via_nvml(self) -> List[GpuDeviceInfo]:
        """Query GPU details directly using NVML C-bindings."""
        devices: List[GpuDeviceInfo] = []
        try:
            device_count = pynvml.nvmlDeviceGetCount()
            driver_ver = pynvml.nvmlSystemGetDriverVersion()
            if isinstance(driver_ver, bytes):
                driver_ver = driver_ver.decode("utf-8")
        except Exception as e:
            logger.error("Failed to query NVML device count: %s", e)
            return []

        for i in range(device_count):
            try:
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)

                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode("utf-8")

                uuid = pynvml.nvmlDeviceGetUUID(handle)
                if isinstance(uuid, bytes):
                    uuid = uuid.decode("utf-8")

                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                total_mb = round(mem.total / (1024 * 1024), 1)
                used_mb = round(mem.used / (1024 * 1024), 1)
                free_mb = round(mem.free / (1024 * 1024), 1)

                # Utilization
                try:
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    gpu_util = float(util.gpu)
                    mem_util = float(util.memory)
                except Exception:
                    gpu_util, mem_util = None, None

                # Temperature
                try:
                    temp = float(pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU))
                except Exception:
                    temp = None

                # Power
                try:
                    power_mw = pynvml.nvmlDeviceGetPowerUsage(handle)
                    power_w = round(power_mw / 1000.0, 1)
                except Exception:
                    power_w = None

                try:
                    limit_mw = pynvml.nvmlDeviceGetPowerManagementLimit(handle)
                    power_limit_w = round(limit_mw / 1000.0, 1)
                except Exception:
                    power_limit_w = None

                # Fan speed
                try:
                    fan_speed = float(pynvml.nvmlDeviceGetFanSpeed(handle))
                except Exception:
                    fan_speed = None

                # Active processes
                procs: List[GpuProcessInfo] = []
                try:
                    nvml_procs = pynvml.nvmlDeviceGetComputeRunningProcesses(handle)
                    for p in nvml_procs:
                        used_mem = round(p.usedGpuMemory / (1024 * 1024), 1) if p.usedGpuMemory else None
                        procs.append(GpuProcessInfo(pid=p.pid, name=f"PID {p.pid}", used_vram_mb=used_mem))
                except Exception:
                    pass

                devices.append(GpuDeviceInfo(
                    index=i,
                    name=name,
                    uuid=uuid,
                    driver_version=driver_ver,
                    total_vram_mb=total_mb,
                    used_vram_mb=used_mb,
                    free_vram_mb=free_mb,
                    gpu_utilization_percent=gpu_util,
                    memory_utilization_percent=mem_util,
                    temperature_c=temp,
                    power_draw_w=power_w,
                    power_limit_w=power_limit_w,
                    fan_speed_percent=fan_speed,
                    active_processes=procs,
                    source="NVML"
                ))
            except Exception as e:
                logger.error("Failed querying GPU index %d via NVML: %s", i, e)

        return devices

    def _query_via_smi(self) -> List[GpuDeviceInfo]:
        """Query GPU details using nvidia-smi CLI fallback."""
        smi_path = shutil.which("nvidia-smi")
        if not smi_path:
            return []

        query = (
            "index,name,uuid,driver_version,memory.total,memory.used,memory.free,"
            "utilization.gpu,utilization.memory,temperature.gpu,power.draw,power.limit,fan.speed"
        )
        try:
            res = subprocess.run(
                [smi_path, f"--query-gpu={query}", "--format=csv,noheader,nounits"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5,
                check=False
            )
            if res.returncode != 0:
                return []

            devices: List[GpuDeviceInfo] = []
            for line in res.stdout.strip().splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) < 13:
                    continue

                def parse_val(v: str) -> Optional[float]:
                    if v in ("[Not Supported]", "[N/A]", "N/A", "", "[Unavailable]"):
                        return None
                    try:
                        return float(v)
                    except ValueError:
                        return None

                dev = GpuDeviceInfo(
                    index=int(parts[0]) if parts[0].isdigit() else 0,
                    name=parts[1],
                    uuid=parts[2],
                    driver_version=parts[3],
                    total_vram_mb=parse_val(parts[4]) or 0.0,
                    used_vram_mb=parse_val(parts[5]),
                    free_vram_mb=parse_val(parts[6]),
                    gpu_utilization_percent=parse_val(parts[7]),
                    memory_utilization_percent=parse_val(parts[8]),
                    temperature_c=parse_val(parts[9]),
                    power_draw_w=parse_val(parts[10]),
                    power_limit_w=parse_val(parts[11]),
                    fan_speed_percent=parse_val(parts[12]),
                    active_processes=[],
                    source="nvidia-smi"
                )
                devices.append(dev)
            return devices
        except Exception as e:
            logger.error("nvidia-smi query execution failed: %s", e)
            return []

    def get_status_summary(self) -> Dict[str, Any]:
        """Return diagnostic status of GPU monitoring capability."""
        available = self.is_available()
        return {
            "available": available,
            "nvml_initialized": self._nvml_initialized,
            "nvml_package_installed": NVML_AVAILABLE,
            "init_error": self._init_error if not available else None,
            "fallback_smi_available": self._check_nvidia_smi(),
        }

    def shutdown(self) -> None:
        """Safely release NVML session handles if open."""
        if self._nvml_initialized:
            try:
                pynvml.nvmlShutdown()
                self._nvml_initialized = False
            except Exception:
                pass
