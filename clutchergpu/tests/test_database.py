"""
Automated Tests for SQLite Persistence Layer.
"""

import os
import tempfile
import unittest
from datetime import datetime, timezone

from src.storage.database import DatabaseManager


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_clutcher.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_schema_initialization(self):
        """Test tables are created upon initialization."""
        self.assertTrue(os.path.exists(self.db_path))

    def test_job_crud_lifecycle(self):
        """Test inserting, updating, and querying job records."""
        job_data = {
            "job_id": "test-job-001",
            "name": "Integration Test Workload",
            "workload_type": "cpu_benchmark",
            "priority": 8,
            "requested_cpu": 2.0,
            "requested_ram_mb": 1024.0,
            "requires_gpu": 0,
            "estimated_vram_mb": 0.0,
            "status": "Queued",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "queued_at": datetime.now(timezone.utc).isoformat(),
            "started_at": None,
            "completed_at": None,
            "exit_code": None,
            "duration_sec": None,
            "wait_sec": None,
            "logs": "Queued waiting for slot",
            "failure_reason": None,
            "timeout_sec": 60,
        }
        self.db.insert_job(job_data)

        retrieved = self.db.get_job("test-job-001")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["name"], "Integration Test Workload")
        self.assertEqual(retrieved["status"], "Queued")

        # Update status
        self.db.update_job_status("test-job-001", {
            "status": "Succeeded",
            "exit_code": 0,
            "duration_sec": 1.45,
            "logs": "Completed with code 0",
        })

        updated = self.db.get_job("test-job-001")
        self.assertEqual(updated["status"], "Succeeded")
        self.assertEqual(updated["exit_code"], 0)
        self.assertEqual(updated["duration_sec"], 1.45)

    def test_metrics_recording_and_retention(self):
        """Test logging metrics and retention purge."""
        sample = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cpu_percent": 34.5,
            "ram_percent": 45.2,
            "ram_used_mb": 4096.0,
            "ram_total_mb": 16384.0,
            "disk_percent": 50.0,
            "gpu_detected": 0,
            "gpu_name": None,
            "gpu_util_percent": None,
            "vram_used_mb": None,
            "vram_total_mb": None,
            "gpu_temp_c": None,
            "power_w": None,
        }
        self.db.record_metrics(sample)

        recent = self.db.get_recent_metrics(limit=10)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["cpu_percent"], 34.5)

        # Retention purge should not delete recent sample
        deleted = self.db.purge_old_metrics(retention_hours=24)
        self.assertEqual(deleted, 0)

    def test_alert_recording_and_acknowledgement(self):
        """Test alert creation, deduplication, and acknowledgement."""
        alert = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "WARNING",
            "metric_name": "CPU_UTILIZATION_HIGH",
            "observed_value": 89.2,
            "threshold_value": 85.0,
            "device_or_job": "Host CPU",
            "message": "High CPU alert",
            "suggested_action": "Throttle background workloads",
            "acknowledged": 0,
        }
        alert_id = self.db.record_alert(alert)
        self.assertGreater(alert_id, 0)

        # Immediate duplicate should be prevented
        dup_id = self.db.record_alert(alert)
        self.assertEqual(dup_id, -1)

        unack = self.db.list_alerts(only_unacknowledged=True)
        self.assertEqual(len(unack), 1)

        self.db.acknowledge_alert(alert_id)
        unack_after = self.db.list_alerts(only_unacknowledged=True)
        self.assertEqual(len(unack_after), 0)


if __name__ == "__main__":
    unittest.main()
