"""
Active CPU Compute Engine & Load Generator for ClutcherGPU.

Drives genuine computational workloads across host processor cores:
Dense Matrix Floating-Point Multiplications, Multi-Threaded Prime Sieve,
Mandelbrot Fractal Iterations, and Sustained Multi-Core Compute Stress.
Reports real arithmetic operations and throughput.
"""

from __future__ import annotations

import math
import multiprocessing
import os
import random
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import psutil


@dataclass
class CpuWorkResult:
    """Outcome and telemetry of a completed or active CPU workload."""
    mode: str
    cores_used: int
    duration_sec: float
    total_ops: int
    ops_per_sec: float
    initial_cpu_pct: float
    peak_cpu_pct: float
    final_cpu_pct: float
    details: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "cores_used": self.cores_used,
            "duration_sec": round(self.duration_sec, 2),
            "total_ops": self.total_ops,
            "ops_per_sec": round(self.ops_per_sec, 1),
            "initial_cpu_pct": round(self.initial_cpu_pct, 1),
            "peak_cpu_pct": round(self.peak_cpu_pct, 1),
            "final_cpu_pct": round(self.final_cpu_pct, 1),
            "details": self.details,
        }


def _worker_prime_crunch(stop_event: threading.Event, result_list: list, index: int, max_n: int = 50000):
    """Calculates primes continuously until stop_event is set."""
    ops = 0
    while not stop_event.is_set():
        # Prime test block
        for n in range(2, max_n):
            if stop_event.is_set():
                break
            is_prime = True
            for d in range(2, int(math.isqrt(n)) + 1):
                if n % d == 0:
                    is_prime = False
                    break
            if is_prime:
                ops += 1
    result_list[index] = ops


def _worker_matrix_crunch(stop_event: threading.Event, result_list: list, index: int, size: int = 150):
    """Dense matrix multiplication iterations in tight floating-point loop."""
    ops = 0
    # Seed reproducible small matrices
    A = [[(i * j) % 97 * 0.1 for j in range(size)] for i in range(size)]
    B = [[(i + j) % 89 * 0.1 for j in range(size)] for i in range(size)]
    flops_per_mult = 2 * (size ** 3)

    while not stop_event.is_set():
        C = [[0.0] * size for _ in range(size)]
        for i in range(size):
            if stop_event.is_set():
                break
            for k in range(size):
                aik = A[i][k]
                for j in range(size):
                    C[i][j] += aik * B[k][j]
        ops += flops_per_mult
    result_list[index] = ops


def _worker_mandelbrot_crunch(stop_event: threading.Event, result_list: list, index: int):
    """High density complex number escape time calculations."""
    ops = 0
    w, h = 100, 100
    max_iter = 80
    while not stop_event.is_set():
        for py in range(h):
            if stop_event.is_set():
                break
            y0 = (py / h) * 2.4 - 1.2
            for px in range(w):
                x0 = (px / w) * 3.0 - 2.0
                x, y = 0.0, 0.0
                it = 0
                while x * x + y * y <= 4.0 and it < max_iter:
                    xtemp = x * x - y * y + x0
                    y = 2 * x * y + y0
                    x = xtemp
                    it += 1
                ops += it
    result_list[index] = ops


def _worker_stress_crunch(stop_event: threading.Event, result_list: list, index: int):
    """Maximal ALU & branch compute loop to saturate processor core load."""
    ops = 0
    while not stop_event.is_set():
        val = 0
        for i in range(10000):
            val = (val + i * 3) ^ 0x55AA55AA
        ops += 10000
    result_list[index] = ops


class ActiveCpuComputeEngine:
    """Manages active CPU workload execution and monitors real-time core load."""

    def __init__(self):
        self._running = False
        self._stop_event = threading.Event()
        self._threads: List[threading.Thread] = []
        self._result_list: List[int] = []
        self._start_time: float = 0.0
        self._mode: str = "idle"
        self._cores_used: int = 1
        self._peak_cpu: float = 0.0
        self._last_result: Optional[CpuWorkResult] = None
        self._lock = threading.Lock()

    def start_workload(
        self,
        mode: str = "matrix",
        cores: Optional[int] = None,
        duration_sec: Optional[float] = 5.0,
    ) -> Dict[str, Any]:
        """
        Engage host CPU processor cores with real mathematical computation.
        Mode options: 'matrix', 'primes', 'mandelbrot', 'stress'.
        """
        with self._lock:
            if self._running:
                return {"status": "already_running", "mode": self._mode, "cores": self._cores_used}

            logical_cores = psutil.cpu_count(logical=True) or 2
            cores_to_use = max(1, min(logical_cores, cores or logical_cores))

            self._mode = mode
            self._cores_used = cores_to_use
            self._running = True
            self._stop_event.clear()
            self._result_list = [0] * cores_to_use
            self._threads = []
            self._start_time = time.time()
            self._peak_cpu = psutil.cpu_percent(interval=None)

            target_fn = {
                "primes": _worker_prime_crunch,
                "matrix": _worker_matrix_crunch,
                "mandelbrot": _worker_mandelbrot_crunch,
                "stress": _worker_stress_crunch,
            }.get(mode, _worker_matrix_crunch)

            for i in range(cores_to_use):
                t = threading.Thread(
                    target=target_fn,
                    args=(self._stop_event, self._result_list, i),
                    name=f"clutcher-cpu-worker-{i}",
                    daemon=True,
                )
                self._threads.append(t)
                t.start()

            # Schedule auto-stop if duration specified
            if duration_sec and duration_sec > 0:
                def auto_stopper():
                    time.sleep(duration_sec)
                    self.stop_workload()
                threading.Thread(target=auto_stopper, daemon=True).start()

            return {
                "status": "engaged",
                "mode": mode,
                "cores_used": cores_to_use,
                "duration_sec": duration_sec,
                "start_time": self._start_time,
            }

    def stop_workload(self) -> CpuWorkResult:
        """Halt active computation and return final statistics."""
        with self._lock:
            if not self._running:
                return self._last_result or CpuWorkResult(
                    mode=self._mode,
                    cores_used=self._cores_used,
                    duration_sec=0.0,
                    total_ops=0,
                    ops_per_sec=0.0,
                    initial_cpu_pct=0.0,
                    peak_cpu_pct=0.0,
                    final_cpu_pct=0.0,
                    details="Engine is idle.",
                )

            self._stop_event.set()
            elapsed = max(0.001, time.time() - self._start_time)
            
            # Wait briefly for worker threads to finish current loop
            for t in self._threads:
                t.join(timeout=0.2)

            total_ops = sum(self._result_list)
            ops_sec = total_ops / elapsed
            final_cpu = psutil.cpu_percent(interval=None)

            res = CpuWorkResult(
                mode=self._mode,
                cores_used=self._cores_used,
                duration_sec=elapsed,
                total_ops=total_ops,
                ops_per_sec=ops_sec,
                initial_cpu_pct=self._peak_cpu,
                peak_cpu_pct=max(self._peak_cpu, final_cpu),
                final_cpu_pct=final_cpu,
                details=f"Calculated {total_ops:,} operations across {self._cores_used} cores in {elapsed:.2f}s.",
            )

            self._last_result = res
            self._running = False
            self._threads = []
            return res

    def get_status(self) -> Dict[str, Any]:
        """Poll instantaneous compute state and real-time CPU measurements."""
        with self._lock:
            current_cpu = psutil.cpu_percent(interval=None)
            per_core = psutil.cpu_percent(interval=None, percpu=True)
            elapsed = time.time() - self._start_time if self._running else 0.0
            ops_so_far = sum(self._result_list) if self._running else (self._last_result.total_ops if self._last_result else 0)
            rate = ops_so_far / elapsed if elapsed > 0 else (self._last_result.ops_per_sec if self._last_result else 0.0)

            if self._running and current_cpu > self._peak_cpu:
                self._peak_cpu = current_cpu

            return {
                "is_active": self._running,
                "mode": self._mode,
                "cores_used": self._cores_used,
                "elapsed_sec": round(elapsed, 1),
                "ops_completed": ops_so_far,
                "ops_per_sec": round(rate, 1),
                "current_cpu_pct": current_cpu,
                "per_core_pct": per_core,
                "peak_cpu_pct": self._peak_cpu,
                "last_result": self._last_result.to_dict() if self._last_result else None,
            }


# Global engine instance
CPU_ENGINE = ActiveCpuComputeEngine()
