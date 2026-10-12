"""
Automated Tests for Pipeline Orchestration and DAG Validation.
"""

import unittest

from src.jobs.models import JobStatus
from src.orchestration.dependencies import (
    CycleDetectedError,
    DependencyGraph,
    InvalidDependencyError,
)
from src.orchestration.pipeline import Pipeline, PipelineTask


class TestPipeline(unittest.TestCase):
    def test_topological_sort_order(self):
        """Test valid DAG resolves correct prerequisite execution order."""
        graph = DependencyGraph()
        graph.add_task("task_c", ["task_b"])
        graph.add_task("task_b", ["task_a"])
        graph.add_task("task_a", [])

        order = graph.get_execution_order()
        self.assertEqual(order, ["task_a", "task_b", "task_c"])

    def test_cycle_detection(self):
        """Test cyclic dependencies are caught and raise CycleDetectedError."""
        graph = DependencyGraph()
        graph.add_task("task_1", ["task_2"])
        graph.add_task("task_2", ["task_3"])
        graph.add_task("task_3", ["task_1"])  # Cycle: 1 -> 2 -> 3 -> 1

        with self.assertRaises(CycleDetectedError):
            graph.validate()

    def test_missing_dependency_error(self):
        """Test unknown dependency task raises InvalidDependencyError."""
        graph = DependencyGraph()
        graph.add_task("task_1", ["non_existent_task"])

        with self.assertRaises(InvalidDependencyError):
            graph.validate()

    def test_pipeline_execution_and_skipping(self):
        """Test multi-stage execution with upstream failure skipping."""
        pipeline = Pipeline(name="Test Failure Pipeline")

        # Task 1 uses an invalid workload type so it will fail
        pipeline.add_task(PipelineTask(
            task_id="t1",
            name="Failing Task",
            workload_type="unauthorized_workload_type",
            dependencies=[],
        ))

        # Task 2 depends on Task 1, so it should be skipped
        pipeline.add_task(PipelineTask(
            task_id="t2",
            name="Dependent Task",
            workload_type="cpu_benchmark",
            dependencies=["t1"],
        ))

        report = pipeline.run()

        self.assertEqual(report.status, "Failed")
        self.assertEqual(report.failed_tasks, 1)
        self.assertEqual(report.skipped_tasks, 1)

        t1_status = pipeline.tasks["t1"].status
        t2_status = pipeline.tasks["t2"].status
        self.assertEqual(t1_status, JobStatus.FAILED)
        self.assertEqual(t2_status, JobStatus.SKIPPED)


if __name__ == "__main__":
    unittest.main()
