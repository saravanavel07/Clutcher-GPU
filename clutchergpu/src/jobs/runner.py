"""
Workload Execution Engine for ClutcherGPU.

Executes trusted built-in workloads in isolated subprocesses with real-time
logging, execution timeouts, exit-code validation, and cancellation.
Strictly disallows arbitrary user code execution.
"""

from __future__ import annotations

import logging
import subprocess
import sys
import time
from typing import Dict, Optional

from config import ALLOWED_WORKLOAD_TYPES
from src.jobs.cancellation import CancellationToken
from src.jobs.models import Job, JobStatus

logger = logging.getLogger(__name__)

# Built-in safe workload scripts executed via Python CLI
WORKLOAD_SCRIPTS: Dict[str, str] = {
    "hardware_diagnostics": """
import sys, os, time, platform, psutil
print("=== ClutcherGPU Hardware Diagnostic Workload ===")
print(f"Platform: {platform.platform()}")
print(f"Python: {sys.version.split()[0]} on {platform.machine()}")
print(f"Physical CPU Cores: {psutil.cpu_count(logical=False)}")
print(f"Logical CPU Cores:  {psutil.cpu_count(logical=True)}")
mem = psutil.virtual_memory()
print(f"Total System RAM:   {round(mem.total / (1024**2), 1)} MB")
print(f"Available RAM:      {round(mem.available / (1024**2), 1)} MB")
try:
    import pynvml
    pynvml.nvmlInit()
    count = pynvml.nvmlDeviceGetCount()
    print(f"NVIDIA NVML: Initialized. {count} GPU device(s) discovered.")
    for i in range(count):
        h = pynvml.nvmlDeviceGetHandleByIndex(i)
        name = pynvml.nvmlDeviceGetName(h)
        if isinstance(name, bytes): name = name.decode()
        m = pynvml.nvmlDeviceGetMemoryInfo(h)
        print(f"  [GPU {i}] {name} - Total VRAM: {round(m.total / (1024**2), 1)} MB")
    pynvml.nvmlShutdown()
except Exception as e:
    print(f"NVIDIA NVML: Not available or no GPU ({e})")
time.sleep(1.0)
print("Diagnostic test completed successfully.")
sys.exit(0)
""",

    "cpu_benchmark": """
import sys, time, math
print("=== ClutcherGPU CPU Compute Benchmark ===")
start = time.perf_counter()
primes = []
count = 0
for n in range(2, 60000):
    is_prime = True
    for d in range(2, int(math.isqrt(n)) + 1):
        if n % d == 0:
            is_prime = False
            break
    if is_prime:
        primes.append(n)
        count += 1
duration = time.perf_counter() - start
print(f"Calculated {count} prime numbers up to 60,000.")
print(f"Execution Duration: {duration:.4f} seconds.")
rate = count / duration if duration > 0 else 0
print(f"Throughput: {rate:.1f} primes/sec.")
sys.exit(0)
""",

    "data_preprocessing": """
import sys, time, random
print("=== ClutcherGPU Data Preprocessing Workload ===")
rows = 50000
print(f"Generating synthetic feature matrix: {rows} rows x 8 columns...")
start = time.perf_counter()
data = [[random.gauss(50.0, 15.0) for _ in range(8)] for _ in range(rows)]
print("Normalizing features (z-score standardization)...")
col_stats = []
for c in range(8):
    vals = [data[r][c] for r in range(rows)]
    mean = sum(vals) / rows
    variance = sum((x - mean) ** 2 for x in vals) / rows
    std = variance ** 0.5 or 1.0
    col_stats.append((mean, std))
for r in range(rows):
    for c in range(8):
        mean, std = col_stats[c]
        data[r][c] = (data[r][c] - mean) / std
duration = time.perf_counter() - start
print(f"Transformation complete for {rows * 8:,} values in {duration:.4f}s.")
sys.exit(0)
""",

    "matrix_multiplication": """
import sys, time, random
print("=== ClutcherGPU Matrix Multiplication Benchmark ===")
N = 180
print(f"Initializing two {N}x{N} dense floating-point matrices...")
start = time.perf_counter()
A = [[random.random() for _ in range(N)] for _ in range(N)]
B = [[random.random() for _ in range(N)] for _ in range(N)]
C = [[0.0 for _ in range(N)] for _ in range(N)]
for i in range(N):
    for k in range(N):
        aik = A[i][k]
        for j in range(N):
            C[i][j] += aik * B[k][j]
duration = time.perf_counter() - start
flops = 2 * (N ** 3)
gflops = (flops / duration) / 1e9 if duration > 0 else 0
print(f"Matrix multiplication ({N}x{N}) completed in {duration:.4f}s.")
print(f"Estimated performance: {gflops:.4f} GFLOPS.")
sys.exit(0)
""",

    "pytorch_demo": """
import sys, time
print("=== ClutcherGPU Deep Learning Framework Probe ===")
try:
    import torch
    print(f"PyTorch Version: {torch.__version__}")
    cuda_avail = torch.cuda.is_available()
    print(f"CUDA Available: {cuda_avail}")
    if cuda_avail:
        dev_name = torch.cuda.get_device_name(0)
        print(f"Using GPU Device: {dev_name}")
        x = torch.randn(2000, 2000, device='cuda')
        y = torch.matmul(x, x)
        print("Successfully performed 2000x2000 CUDA matrix multiplication.")
    else:
        print("CUDA device not detected. Running CPU tensor operations...")
        x = torch.randn(1000, 1000)
        y = torch.matmul(x, x)
        print("Completed 1000x1000 CPU tensor multiplication.")
except ImportError:
    print("Notice: PyTorch is not installed in the current environment.")
    print("Simulating tensor tensor pipeline fallback cleanly.")
    time.sleep(1.0)
    print("Tensor simulation completed successfully.")
sys.exit(0)
""",

    "memory_stress_test": """
import sys, time, os
print("=== ClutcherGPU Memory Allocation Stress Test ===")
target_mb = 128
print(f"Allocating buffer of {target_mb} MB in RAM...")
start = time.perf_counter()
buf = bytearray(target_mb * 1024 * 1024)
for i in range(0, len(buf), 1024 * 1024):
    buf[i] = 0xAA
duration = time.perf_counter() - start
print(f"Touched memory buffer in {duration:.4f}s.")
time.sleep(1.0)
del buf
print("Memory deallocated. Verification complete.")
sys.exit(0)
""",
}


class JobRunner:
    """Executes validated jobs inside guarded Python subprocesses."""

    @staticmethod
    def run_job(job: Job, cancellation_token: Optional[CancellationToken] = None) -> Job:
        """
        Execute job with timeout, exit status checking, and cancellation support.
        Updates job state in-place and returns the modified job.
        """
        # 1. Validate workload type against security allow-list
        if job.workload_type not in ALLOWED_WORKLOAD_TYPES:
            reason = f"Workload type '{job.workload_type}' is not permitted by security policy."
            job.mark_failed(reason=reason, exit_code=1, logs=reason)
            return job

        script_code = WORKLOAD_SCRIPTS.get(job.workload_type)
        if not script_code:
            reason = f"No execution script found for '{job.workload_type}'."
            job.mark_failed(reason=reason, exit_code=1, logs=reason)
            return job

        # 2. Check early cancellation
        if cancellation_token and cancellation_token.is_cancelled():
            job.mark_cancelled("Cancelled before execution started.")
            return job

        # 3. Mark running
        job.mark_running()

        cmd = [sys.executable, "-u", "-c", script_code]

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )

            if cancellation_token:
                cancellation_token.bind_process(proc)

            try:
                stdout, stderr = proc.communicate(timeout=job.timeout_sec)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()
                reason = f"Job timed out after exceeding limit of {job.timeout_sec}s."
                combined_logs = (stdout or "") + "\n" + (stderr or "") + f"\n[ERROR] {reason}"
                job.mark_failed(reason=reason, exit_code=-9, logs=combined_logs.strip())
                return job

            combined_logs = (stdout or "") + (("\nSTDERR:\n" + stderr) if stderr else "")

            if cancellation_token and cancellation_token.is_cancelled():
                job.mark_cancelled("Job cancelled during execution.")
                job.logs = combined_logs.strip()
                return job

            if proc.returncode == 0:
                job.mark_succeeded(exit_code=0, logs=combined_logs.strip())
            else:
                reason = f"Process terminated with non-zero exit code: {proc.returncode}"
                job.mark_failed(reason=reason, exit_code=proc.returncode, logs=combined_logs.strip())

        except Exception as e:
            reason = f"Execution exception: {str(e)}"
            logger.error("Job %s crashed: %s", job.job_id, e)
            job.mark_failed(reason=reason, exit_code=1, logs=reason)

        return job
