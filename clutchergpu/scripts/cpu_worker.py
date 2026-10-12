#!/usr/bin/env python3
"""
ClutcherGPU Active CPU Compute CLI Utility.

Engages host processor cores with real mathematical computation:
primes, matrix multiplication, mandelbrot fractal, and multi-core stress.
"""

import argparse
import json
import sys
import time
from pathlib import Path

# Add project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.hardware.cpu_worker import CPU_ENGINE


def main():
    parser = argparse.ArgumentParser(description="ClutcherGPU Active CPU Workload Generator")
    parser.add_argument("--mode", choices=["matrix", "primes", "mandelbrot", "stress"], default="matrix")
    parser.add_argument("--cores", type=int, default=None, help="Number of cores to engage")
    parser.add_argument("--duration", type=float, default=5.0, help="Duration in seconds")
    args = parser.parse_args()

    print("=" * 65)
    print(f"  ENGAGING HOST CPU IN {args.mode.upper()} COMPUTE")
    print(f"  Duration: {args.duration}s | Target Cores: {args.cores or 'All'}")
    print("=" * 65)

    res = CPU_ENGINE.start_workload(mode=args.mode, cores=args.cores, duration_sec=args.duration)
    print(f"[+] Started: {res}")

    start_t = time.time()
    while time.time() - start_t < args.duration + 0.2:
        status = CPU_ENGINE.get_status()
        print(f"  [Computing...] CPU: {status['current_cpu_pct']}% | Cores: {status['per_core_pct']} | Elapsed: {status['elapsed_sec']}s", end="\r")
        time.sleep(0.5)

    final = CPU_ENGINE.stop_workload()
    print("\n" + "=" * 65)
    print("  CPU COMPUTATION FINISHED")
    print(f"  Total Operations: {final.total_ops:,}")
    print(f"  Throughput:       {final.ops_per_sec:,.1f} ops/sec")
    print(f"  Peak CPU Load:    {final.peak_cpu_pct}%")
    print(f"  Execution Time:   {final.duration_sec:.2f}s")
    print("=" * 65)


if __name__ == "__main__":
    main()
