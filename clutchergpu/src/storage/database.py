"""
SQLite Persistence Module for ClutcherGPU.

Provides persistent storage for jobs, system metrics, hardware alerts,
pipeline execution logs, and scheduling decisions with automatic schema
initialization and retention controls.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class DatabaseManager:
    """Thread-safe SQLite manager for ClutcherGPU."""

    def __init__(self, db_path: str = "clutchergpu.db"):
        self.db_path = str(Path(db_path).resolve())
        self._lock = threading.Lock()
        self.init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a connection with foreign key support and row factory."""
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def init_schema(self) -> None:
        """Initialize required database tables and indices safely."""
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # Jobs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS jobs (
                        job_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        workload_type TEXT NOT NULL,
                        priority INTEGER NOT NULL DEFAULT 5,
                        requested_cpu REAL NOT NULL DEFAULT 1.0,
                        requested_ram_mb REAL NOT NULL DEFAULT 512.0,
                        requires_gpu INTEGER NOT NULL DEFAULT 0,
                        estimated_vram_mb REAL NOT NULL DEFAULT 0.0,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        queued_at TEXT,
                        started_at TEXT,
                        completed_at TEXT,
                        exit_code INTEGER,
                        duration_sec REAL,
                        wait_sec REAL,
                        logs TEXT,
                        failure_reason TEXT,
                        timeout_sec INTEGER NOT NULL DEFAULT 120
                    )
                """)

                # Metrics history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS metrics_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        cpu_percent REAL NOT NULL,
                        ram_percent REAL NOT NULL,
                        ram_used_mb REAL NOT NULL,
                        ram_total_mb REAL NOT NULL,
                        disk_percent REAL NOT NULL,
                        gpu_detected INTEGER NOT NULL DEFAULT 0,
                        gpu_name TEXT,
                        gpu_util_percent REAL,
                        vram_used_mb REAL,
                        vram_total_mb REAL,
                        gpu_temp_c REAL,
                        power_w REAL
                    )
                """)

                # Alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS alerts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        metric_name TEXT NOT NULL,
                        observed_value REAL,
                        threshold_value REAL,
                        device_or_job TEXT,
                        message TEXT NOT NULL,
                        suggested_action TEXT,
                        acknowledged INTEGER NOT NULL DEFAULT 0
                    )
                """)

                # Pipeline runs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS pipeline_runs (
                        run_id TEXT PRIMARY KEY,
                        pipeline_name TEXT NOT NULL,
                        status TEXT NOT NULL,
                        total_tasks INTEGER NOT NULL,
                        succeeded_tasks INTEGER NOT NULL,
                        failed_tasks INTEGER NOT NULL,
                        created_at TEXT NOT NULL,
                        completed_at TEXT,
                        duration_sec REAL,
                        report_json TEXT
                    )
                """)

                # Allocation decisions log table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS allocation_decisions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        decision TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        snapshot_json TEXT
                    )
                """)

                # Indices
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_ts ON metrics_history(timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_ack ON alerts(acknowledged)")
                conn.commit()

    # --- Job Operations ---
    def insert_job(self, job_dict: Dict[str, Any]) -> None:
        """Insert or replace a job record."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO jobs (
                        job_id, name, workload_type, priority, requested_cpu,
                        requested_ram_mb, requires_gpu, estimated_vram_mb,
                        status, created_at, queued_at, started_at, completed_at,
                        exit_code, duration_sec, wait_sec, logs, failure_reason, timeout_sec
                    ) VALUES (
                        :job_id, :name, :workload_type, :priority, :requested_cpu,
                        :requested_ram_mb, :requires_gpu, :estimated_vram_mb,
                        :status, :created_at, :queued_at, :started_at, :completed_at,
                        :exit_code, :duration_sec, :wait_sec, :logs, :failure_reason, :timeout_sec
                    )
                """, job_dict)
                conn.commit()

    def update_job_status(self, job_id: str, updates: Dict[str, Any]) -> None:
        """Update fields of an existing job."""
        if not updates:
            return
        keys = list(updates.keys())
        set_clause = ", ".join([f"{k} = :{k}" for k in keys])
        params = dict(updates)
        params["job_id"] = job_id

        with self._lock:
            with self._get_connection() as conn:
                conn.execute(f"UPDATE jobs SET {set_clause} WHERE job_id = :job_id", params)
                conn.commit()

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single job by ID."""
        with self._lock:
            with self._get_connection() as conn:
                row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
                return dict(row) if row else None

    def list_jobs(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """List jobs with optional status filter, sorted by created_at DESC."""
        with self._lock:
            with self._get_connection() as conn:
                if status:
                    rows = conn.execute(
                        "SELECT * FROM jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                        (status, limit)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
                        (limit,)
                    ).fetchall()
                return [dict(r) for r in rows]

    # --- Metrics Operations ---
    def record_metrics(self, sample: Dict[str, Any]) -> None:
        """Store a single hardware metric sample."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO metrics_history (
                        timestamp, cpu_percent, ram_percent, ram_used_mb, ram_total_mb,
                        disk_percent, gpu_detected, gpu_name, gpu_util_percent,
                        vram_used_mb, vram_total_mb, gpu_temp_c, power_w
                    ) VALUES (
                        :timestamp, :cpu_percent, :ram_percent, :ram_used_mb, :ram_total_mb,
                        :disk_percent, :gpu_detected, :gpu_name, :gpu_util_percent,
                        :vram_used_mb, :vram_total_mb, :gpu_temp_c, :power_w
                    )
                """, sample)
                conn.commit()

    def get_recent_metrics(self, limit: int = 120) -> List[Dict[str, Any]]:
        """Get the latest metric snapshots ordered by timestamp ASC."""
        with self._lock:
            with self._get_connection() as conn:
                rows = conn.execute(
                    "SELECT * FROM (SELECT * FROM metrics_history ORDER BY id DESC LIMIT ?) ORDER BY id ASC",
                    (limit,)
                ).fetchall()
                return [dict(r) for r in rows]

    def purge_old_metrics(self, retention_hours: int = 48) -> int:
        """Delete metrics older than retention window to avoid unbounded storage."""
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM metrics_history
                    WHERE timestamp < datetime('now', '-' || ? || ' hours')
                """, (retention_hours,))
                deleted = cursor.rowcount
                conn.commit()
                return deleted

    # --- Alerts Operations ---
    def record_alert(self, alert_dict: Dict[str, Any]) -> int:
        """Insert an alert record if not a duplicate recent one within 60s."""
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Check for duplicate active alert in the last 60 seconds
                cursor.execute("""
                    SELECT id FROM alerts
                    WHERE metric_name = :metric_name
                      AND acknowledged = 0
                      AND timestamp >= datetime('now', '-60 seconds')
                    LIMIT 1
                """, alert_dict)
                if cursor.fetchone():
                    return -1  # Skip duplicate

                cursor.execute("""
                    INSERT INTO alerts (
                        timestamp, severity, metric_name, observed_value,
                        threshold_value, device_or_job, message, suggested_action, acknowledged
                    ) VALUES (
                        :timestamp, :severity, :metric_name, :observed_value,
                        :threshold_value, :device_or_job, :message, :suggested_action, :acknowledged
                    )
                """, alert_dict)
                conn.commit()
                return cursor.lastrowid or 0

    def list_alerts(self, only_unacknowledged: bool = False, limit: int = 50) -> List[Dict[str, Any]]:
        """List alerts sorted by timestamp DESC."""
        with self._lock:
            with self._get_connection() as conn:
                if only_unacknowledged:
                    rows = conn.execute(
                        "SELECT * FROM alerts WHERE acknowledged = 0 ORDER BY id DESC LIMIT ?",
                        (limit,)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM alerts ORDER BY id DESC LIMIT ?",
                        (limit,)
                    ).fetchall()
                return [dict(r) for r in rows]

    def acknowledge_alert(self, alert_id: int) -> None:
        """Mark an alert as acknowledged."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))
                conn.commit()

    def acknowledge_all_alerts(self) -> None:
        """Acknowledge all alerts."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("UPDATE alerts SET acknowledged = 1 WHERE acknowledged = 0")
                conn.commit()

    # --- Allocation Decisions ---
    def record_allocation_decision(self, job_id: str, decision: str, reason: str, snapshot: Dict[str, Any]) -> None:
        """Persist an explainable allocation decision."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO allocation_decisions (
                        job_id, timestamp, decision, reason, snapshot_json
                    ) VALUES (?, ?, ?, ?, ?)
                """, (
                    job_id,
                    datetime.now(timezone.utc).isoformat(),
                    decision,
                    reason,
                    json.dumps(snapshot)
                ))
                conn.commit()

    def list_allocation_decisions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent allocation decisions."""
        with self._lock:
            with self._get_connection() as conn:
                rows = conn.execute(
                    "SELECT * FROM allocation_decisions ORDER BY id DESC LIMIT ?",
                    (limit,)
                ).fetchall()
                return [dict(r) for r in rows]

    # --- Pipeline Runs ---
    def record_pipeline_run(self, run_dict: Dict[str, Any]) -> None:
        """Record or update a pipeline run summary."""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO pipeline_runs (
                        run_id, pipeline_name, status, total_tasks,
                        succeeded_tasks, failed_tasks, created_at, completed_at,
                        duration_sec, report_json
                    ) VALUES (
                        :run_id, :pipeline_name, :status, :total_tasks,
                        :succeeded_tasks, :failed_tasks, :created_at, :completed_at,
                        :duration_sec, :report_json
                    )
                """, run_dict)
                conn.commit()

    def list_pipeline_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recent pipeline execution summaries."""
        with self._lock:
            with self._get_connection() as conn:
                rows = conn.execute(
                    "SELECT * FROM pipeline_runs ORDER BY created_at DESC LIMIT ?",
                    (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
