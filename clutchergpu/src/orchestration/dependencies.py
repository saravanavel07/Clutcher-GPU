"""
Dependency Graph and Cycle Detection Module for Pipelines.

Validates directed acyclic graphs (DAGs) of pipeline tasks and ensures
deterministic execution order via topological sorting.
"""

from __future__ import annotations

from typing import Dict, List, Set


class CycleDetectedError(Exception):
    """Raised when a cycle is discovered in pipeline dependencies."""
    pass


class InvalidDependencyError(Exception):
    """Raised when a task depends on an unknown task ID."""
    pass


class DependencyGraph:
    """Manages tasks and dependency edges for workflow DAGs."""

    def __init__(self):
        self._adj: Dict[str, Set[str]] = {}  # task_id -> set of dependency task_ids

    def add_task(self, task_id: str, dependencies: List[str] | None = None) -> None:
        """Register a task and its prerequisite dependencies."""
        if task_id not in self._adj:
            self._adj[task_id] = set()
        if dependencies:
            for dep in dependencies:
                self._adj[task_id].add(dep)

    def validate(self) -> None:
        """Validate that all referenced dependencies exist and graph has no cycles."""
        # 1. Check for missing dependencies
        known_tasks = set(self._adj.keys())
        for task_id, deps in self._adj.items():
            for dep in deps:
                if dep not in known_tasks:
                    raise InvalidDependencyError(
                        f"Task '{task_id}' depends on unknown task '{dep}'."
                    )

        # 2. Cycle detection via DFS color marking
        # 0 = unvisited, 1 = visiting (in recursion stack), 2 = visited
        visited: Dict[str, int] = {t: 0 for t in self._adj}

        def dfs(node: str, path: List[str]) -> None:
            visited[node] = 1
            for neighbor in self._adj[node]:
                if visited[neighbor] == 1:
                    cycle_path = " -> ".join(path + [neighbor])
                    raise CycleDetectedError(f"Dependency cycle detected: {cycle_path}")
                if visited[neighbor] == 0:
                    dfs(neighbor, path + [neighbor])
            visited[node] = 2

        for task in self._adj:
            if visited[task] == 0:
                dfs(task, [task])

    def get_execution_order(self) -> List[str]:
        """
        Return tasks ordered such that all dependencies precede dependents (Kahn's algorithm).
        """
        self.validate()

        # In-degree computation where edge is dependency -> dependent
        # If task B depends on task A, A must run before B.
        # So dependency graph: A -> B
        dependents: Dict[str, Set[str]] = {t: set() for t in self._adj}
        in_degree: Dict[str, int] = {t: 0 for t in self._adj}

        for task_id, deps in self._adj.items():
            in_degree[task_id] = len(deps)
            for dep in deps:
                dependents[dep].add(task_id)

        # Queue nodes with in_degree == 0 (no prerequisites)
        queue = [t for t, deg in in_degree.items() if deg == 0]
        order: List[str] = []

        while queue:
            curr = queue.pop(0)
            order.append(curr)

            for dependent in dependents[curr]:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(order) != len(self._adj):
            raise CycleDetectedError("Unresolvable cyclic dependency detected during topological sort.")

        return order
