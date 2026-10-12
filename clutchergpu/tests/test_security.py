"""
Automated Tests for Security Boundaries and Safe Workload Execution.
"""

import unittest

from src.jobs.models import Job, JobStatus
from src.jobs.runner import JobRunner


class TestSecurity(unittest.TestCase):
    def test_arbitrary_workload_rejection(self):
        """Test that arbitrary non-whitelisted workload types are strictly rejected."""
        malicious_job = Job(
            job_id="mal-01",
            name="Unsafe Job",
            workload_type="os_system_shell_injection",
            requested_cpu=1.0,
            requested_ram_mb=256.0,
        )

        completed = JobRunner.run_job(malicious_job)
        self.assertEqual(completed.status, JobStatus.FAILED)
        self.assertIn("not permitted by security policy", completed.failure_reason)
        self.assertEqual(completed.exit_code, 1)

    def test_timeout_enforcement(self):
        """Test that a job exceeding its allocated timeout is terminated."""
        # Using a workload with short timeout
        job = Job(
            job_id="timeout-01",
            name="Timeout Test",
            workload_type="matrix_multiplication",
            timeout_sec=0,  # 0 or 1s timeout to force immediate expiration
        )
        job.timeout_sec = 0

        completed = JobRunner.run_job(job)
        self.assertEqual(completed.status, JobStatus.FAILED)
        self.assertIn("timed out", completed.failure_reason.lower())

    def test_built_in_workload_success(self):
        """Test legitimate built-in workload executes safely to completion."""
        job = Job(
            job_id="diag-01",
            name="Safe Hardware Diag",
            workload_type="hardware_diagnostics",
            timeout_sec=30,
        )

        completed = JobRunner.run_job(job)
        self.assertEqual(completed.status, JobStatus.SUCCEEDED)
        self.assertEqual(completed.exit_code, 0)
        self.assertIn("Hardware Diagnostic", completed.logs)


if __name__ == "__main__":
    unittest.main()
