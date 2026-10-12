#!/usr/bin/env python3
"""
ClutcherGPU Standalone Hardware Diagnostic CLI Script.

Probes host system architecture, memory capacity, storage volumes, and
NVML GPU driver availability from the command line without launching the UI.
"""

import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.hardware.discovery import HardwareDiscovery


def main():
    print("=" * 65)
    print("  CLUTCHERGPU HARDWARE DIAGNOSTICS & SYSTEM AUDIT TOOL")
    print("=" * 65)

    discovery = HardwareDiscovery()
    inventory = discovery.discover()
    data = inventory.to_dict()

    print(f"\n[+] Execution Topology:   {data['execution_mode']}")
    print(f"[+] Processor Arch:       {data['cpu_model']}")
    print(f"[+] Logical CPU Cores:    {data['logical_cores']}")
    print(f"[+] Physical CPU Cores:   {data['physical_cores']}")
    print(f"[+] Host Memory (Total):  {data['total_ram_mb']:,.1f} MB")
    print(f"[+] Host Memory (Free):   {data['available_ram_mb']:,.1f} MB")
    print(f"[+] Host Storage (Free):  {data['available_disk_gb']:.2f} GB of {data['total_disk_gb']:.2f} GB")
    print(f"[+] Operating System:     {data['os_info']}")
    print(f"[+] Python Runtime:       {data['python_version']}")
    print(f"[+] GPU Hardware Present: {data['gpu_detected']} (Count: {data['gpu_count']})")
    print(f"[+] Diagnostic Note:      {data['gpu_diagnostic_note']}")

    if data["gpu_detected"]:
        print("\n--- Detected Accelerated Devices ---")
        for dev in data["gpu_devices"]:
            print(f"  • [GPU {dev['index']}] {dev['name']}")
            print(f"      UUID:      {dev['uuid']}")
            print(f"      Driver:    {dev['driver_version']}")
            print(f"      Total VRAM: {dev['total_vram_mb']:,.1f} MB")
            print(f"      Free VRAM:  {dev['free_vram_mb'] or 'Unsupported'} MB")
            print(f"      Telemetry: {dev['source']}")

    print("\n" + "=" * 65)
    print("  Audit completed successfully.")
    print("=" * 65)


if __name__ == "__main__":
    main()
