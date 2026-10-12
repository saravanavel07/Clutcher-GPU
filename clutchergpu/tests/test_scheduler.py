"""
Automated Tests for Workload Scheduler and Queue.
"""

import time
import unittest
from datetime import datetime, timezone

from src.jobs.cancellation import CancellationToken
from src.jobs.models import Job, JobPriority, JobStatus
from src.scheduler.policies import SchedulingPolicy, sort_jobs
from src.scheduler.queue import JobQueue


class TestScheduler(unittest.TestCase):
    def test_priority_fifo_ordering(self):
        """Test that high priority jobs jump ahead of lower priority jobs."""
        queue = JobQueue(policy=SchedulingPolicy.PRIORITY_FIFO)

        j1 = Job(job_id="j1", name="Normal 1", priority=JobPriority.NORMAL.value)
        j2 = Job(job_id="j2", name="Low 1", priority=JobPriority.LOW.value)
        j3 = Job(job_id="j3", name="Critical 1", priority=JobPriority.CRITICAL.value)
        j4 = Job(job_id="j4", name="Normal 2", priority=JobPriority.NORMAL.value)

        # Enqueue with small delays to ensure distinct queued_at timestamps
        queue.enqueue(j1)
        time.sleep(0.01)
        queue.enqueue(j2)
        time.sleep(0.01)
        queue.enqueue(j3)
        time.sleep(0.01)
        queue.enqueue(j4)

        # Expected order: j3 (Priority 10), then j1 (Priority 5, earlier), then j4 (Priority 5, later), then j2 (Priority 1)
        first = queue.dequeue()
        second = queue.dequeue()
        third = queue.dequeue()
        fourth = queue.dequeue()

        self.assertEqual(first.job_id, "j3")
        self.assertEqual(second.job_id, "j1")
        self.assertEqual(third.job_id, "j4")
        self.assertEqual(fourth.job_id, "j2")

    def test_strict_fifo_ordering(self):
        """Test strict FIFO policy ignores priority differences and preserves arrival order."""
        queue = JobQueue(policy=SchedulingPolicy.STRICT_FIFO)

        j1 = Job(job_id="j1", name="Job 1", priority=1)
        j2 = Job(job_id="j2", name="Job 2", priority=10)

        queue.enqueue(j1)
        time.sleep(0.01)
        queue.enqueue(j2)

        self.assertEqual(queue.dequeue().job_id, "j1")
        self.assertEqual(queue.dequeue().job_id, "j2")

    def test_job_state_transitions(self):
        """Test state transitions and duration/wait calculations."""
        job = Job(job_id="j-test", name="State Test")
        self.assertEqual(job.status, JobStatus.PENDING)

        job.mark_queued()
        self.assertEqual(job.status, JobStatus.QUEUED)
        self.assertIsNotNone(job.queued_at)

        time.sleep(0.05)
        job.mark_running()
        self.assertEqual(job.status, JobStatus.RUNNING)
        self.assertIsNotNone(job.started_at)
        self.assertGreaterEqual(job.wait_sec, 0.0)

        time.sleep(0.05)
        job.mark_succeeded(exit_code=0, logs="Success")
        self.assertEqual(job.status, JobStatus.SUCCEEDED)
        self.assertEqual(job.exit_code, 0)
        self.assertGreater(job.duration_sec, 0.0)

    def test_job_cancellation_token(self):
        """Test cooperative cancellation token functionality."""
        token = CancellationToken()
        self.assertFalse(token.is_cancelled())

        token.cancel()
        self.assertTrue(token.is_cancelled())


if __name__ == "__main__":
    unittest.main()
