"""
Job Cancellation and Process Control Module.

Provides cooperative and forceful cancellation tokens for active workloads.
"""

from __future__ import annotations

import os
import signal
import subprocess
import threading
from typing import Optional


class CancellationToken:
    """Thread-safe cooperative cancellation token with PID binding."""

    def __init__(self):
        self._is_cancelled = threading.Event()
        self._process: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()

    def cancel(self) -> None:
        """Trigger cancellation and terminate associated OS subprocess."""
        self._is_cancelled.set()
        with self._lock:
            if self._process and self._process.poll() is None:
                try:
                    self._process.terminate()
                    # Wait briefly then kill if still alive
                    try:
                        self._process.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        self._process.kill()
                except Exception:
                    pass

    def is_cancelled(self) -> bool:
        """Query cancellation status."""
        return self._is_cancelled.is_set()

    def bind_process(self, proc: subprocess.Popen) -> None:
        """Attach active OS process to allow immediate cancellation."""
        with self._lock:
            self._process = proc
            if self._is_cancelled.is_set() and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
