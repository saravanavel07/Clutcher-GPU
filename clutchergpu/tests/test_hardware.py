"""
Automated Tests for Hardware Discovery and Monitoring.
"""

import unittest
from unittest.mock import MagicMock, patch

from src.hardware.discovery import HardwareDiscovery
from src.hardware.nvidia_monitor import GpuDeviceInfo, NvidiaMonitor
from src.hardware.system_monitor import SystemMonitor


class TestHardware(unittest.TestCase):
    def test_system_monitor_metrics(self):
        """Test system monitor retrieves valid host CPU, RAM and disk metrics."""
        monitor = SystemMonitor()
        metrics = monitor.get_metrics()

        self.assertGreater(metrics.cpu_count_logical, 0)
        self.assertGreater(metrics.cpu_count_physical, 0)
        self.assertGreater(metrics.ram_total_mb, 0)
        self.assertGreater(metrics.disk_total_gb, 0)
        self.assertIsInstance(metrics.cpu_percent, float)
        self.assertTrue(0.0 <= metrics.cpu_percent <= 100.0)

    def test_cpu_only_discovery(self):
        """Test discovery behavior when no GPU is present."""
        mock_nvidia = MagicMock(spec=NvidiaMonitor)
        mock_nvidia.get_devices.return_value = []
        mock_nvidia.is_available.return_value = False
        mock_nvidia.get_status_summary.return_value = {
            "available": False,
            "nvml_initialized": False,
            "init_error": "No NVIDIA GPU hardware detected.",
        }

        discovery = HardwareDiscovery(nvidia_monitor=mock_nvidia)
        inventory = discovery.discover()

        self.assertFalse(inventory.gpu_detected)
        self.assertEqual(inventory.gpu_count, 0)
        self.assertEqual(inventory.execution_mode, "CPU-Only")
        self.assertIn("No NVIDIA GPU", inventory.gpu_diagnostic_note)

    def test_gpu_discovery_with_device(self):
        """Test discovery behavior when an NVIDIA GPU device is present (mocked)."""
        mock_device = GpuDeviceInfo(
            index=0,
            name="NVIDIA GeForce RTX 4090",
            uuid="GPU-12345678-ABCD",
            driver_version="550.54.14",
            total_vram_mb=24576.0,
            used_vram_mb=4096.0,
            free_vram_mb=20480.0,
            gpu_utilization_percent=12.5,
            temperature_c=48.0,
            power_draw_w=75.0,
            source="NVML",
        )

        mock_nvidia = MagicMock(spec=NvidiaMonitor)
        mock_nvidia.get_devices.return_value = [mock_device]
        mock_nvidia.is_available.return_value = True
        mock_nvidia.get_status_summary.return_value = {
            "available": True,
            "nvml_initialized": True,
        }

        discovery = HardwareDiscovery(nvidia_monitor=mock_nvidia)
        inventory = discovery.discover()

        self.assertTrue(inventory.gpu_detected)
        self.assertEqual(inventory.gpu_count, 1)
        self.assertEqual(inventory.execution_mode, "GPU-Accelerated")
        self.assertEqual(inventory.gpu_devices[0].name, "NVIDIA GeForce RTX 4090")
        self.assertEqual(inventory.gpu_devices[0].total_vram_mb, 24576.0)


if __name__ == "__main__":
    unittest.main()
