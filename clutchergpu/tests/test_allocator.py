"""
Automated Tests for Resource Allocation Engine.
"""

import unittest

from src.hardware.discovery import HardwareInventory
from src.hardware.nvidia_monitor import GpuDeviceInfo
from src.jobs.models import Job
from src.scheduler.allocator import ResourceAllocator


class TestAllocator(unittest.TestCase):
    def setUp(self):
        self.allocator = ResourceAllocator()
        self.cpu_inventory = HardwareInventory(
            timestamp="2026-10-10T00:00:00Z",
            execution_mode="CPU-Only",
            cpu_model="x86_64",
            logical_cores=4,
            physical_cores=2,
            cpu_freq_mhz=2400.0,
            total_ram_mb=8192.0,
            available_ram_mb=4096.0,
            total_disk_gb=100.0,
            available_disk_gb=50.0,
            os_info="Linux 6.1",
            python_version="3.11.2",
            gpu_detected=False,
            gpu_count=0,
            gpu_devices=[],
            gpu_diagnostic_note="No GPU present",
        )

    def test_admit_valid_cpu_job(self):
        """Test admission of a normal job within available capacity."""
        job = Job(job_id="j1", requested_cpu=2.0, requested_ram_mb=1024.0, requires_gpu=False)
        decision = self.allocator.evaluate_admission(job, self.cpu_inventory)

        self.assertTrue(decision.admitted)
        self.assertIn("Admitted", decision.reason)

    def test_reject_excessive_cpu(self):
        """Test rejection when requested CPU exceeds host logical cores."""
        job = Job(job_id="j2", requested_cpu=8.0, requested_ram_mb=512.0)
        decision = self.allocator.evaluate_admission(job, self.cpu_inventory)

        self.assertFalse(decision.admitted)
        self.assertIn("exceeds total host capacity", decision.reason)

    def test_reject_excessive_ram(self):
        """Test rejection when requested RAM exceeds available headroom."""
        job = Job(job_id="j3", requested_cpu=1.0, requested_ram_mb=8000.0)
        decision = self.allocator.evaluate_admission(job, self.cpu_inventory)

        self.assertFalse(decision.admitted)
        self.assertIn("exceeds available headroom", decision.reason)

    def test_reject_gpu_requirement_on_cpu_host(self):
        """Test rejection when job requires GPU but host is in CPU-only mode."""
        job = Job(job_id="j4", requested_cpu=1.0, requested_ram_mb=512.0, requires_gpu=True, estimated_vram_mb=1024.0)
        decision = self.allocator.evaluate_admission(job, self.cpu_inventory)

        self.assertFalse(decision.admitted)
        self.assertIn("CPU-only mode", decision.reason)

    def test_admit_gpu_job_with_gpu(self):
        """Test admitting GPU job on GPU-enabled inventory."""
        gpu_dev = GpuDeviceInfo(
            index=0,
            name="RTX 4090",
            uuid="GPU-TEST",
            driver_version="550",
            total_vram_mb=24000.0,
            free_vram_mb=20000.0,
        )
        gpu_inv = HardwareInventory(
            timestamp="2026-10-10T00:00:00Z",
            execution_mode="GPU-Accelerated",
            cpu_model="x86_64",
            logical_cores=8,
            physical_cores=4,
            cpu_freq_mhz=3000.0,
            total_ram_mb=16384.0,
            available_ram_mb=12000.0,
            total_disk_gb=500.0,
            available_disk_gb=300.0,
            os_info="Linux",
            python_version="3.11",
            gpu_detected=True,
            gpu_count=1,
            gpu_devices=[gpu_dev],
        )

        job = Job(job_id="j5", requested_cpu=2.0, requested_ram_mb=2048.0, requires_gpu=True, estimated_vram_mb=4096.0)
        decision = self.allocator.evaluate_admission(job, gpu_inv)

        self.assertTrue(decision.admitted)

    def test_allocate_and_release_tracking(self):
        """Test application-tracked reservations increase and decrease properly."""
        job = Job(job_id="j6", requested_cpu=2.0, requested_ram_mb=1024.0, requires_gpu=False)

        self.assertEqual(self.allocator.allocated_cpu, 0.0)
        self.assertEqual(self.allocator.allocated_ram_mb, 0.0)

        self.allocator.allocate(job)
        self.assertEqual(self.allocator.allocated_cpu, 2.0)
        self.assertEqual(self.allocator.allocated_ram_mb, 1024.0)

        self.allocator.release(job)
        self.assertEqual(self.allocator.allocated_cpu, 0.0)
        self.assertEqual(self.allocator.allocated_ram_mb, 0.0)


if __name__ == "__main__":
    unittest.main()
