"""
Streamlit Dashboard Module for ClutcherGPU.

Implements all 13 core navigation views, interactive Plotly visualizations,
workload submission, queue inspection, pipeline execution, and alert diagnostics.
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import (
    ALLOWED_WORKLOAD_TYPES,
    COLOR_BACKGROUND,
    COLOR_BORDERS,
    COLOR_CARDS,
    COLOR_DANGER,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_SIDEBAR,
    COLOR_TEXT,
    COLOR_WARNING,
    CONFIG,
    AppConfig,
)
from src.hardware.discovery import HardwareDiscovery, HardwareInventory
from src.jobs.models import Job, JobPriority, JobStatus
from src.monitoring.alerts import AlertEngine
from src.monitoring.history import MetricsHistoryCollector
from src.monitoring.metrics import calculate_analytics
from src.orchestration.pipeline import Pipeline, PipelineTask
from src.scheduler.policies import SchedulingPolicy
from src.scheduler.queue import WorkloadScheduler
from src.storage.database import DatabaseManager
from src.ui.components import (
    get_plotly_layout_template,
    render_logo,
    render_metric_card,
    render_particle_canvas,
)
from src.ui.theme import get_custom_css

logger = logging.getLogger(__name__)


def get_shared_state():
    """Initialize persistent singletons in Streamlit session state."""
    if "db" not in st.session_state:
        st.session_state.db = DatabaseManager(CONFIG.db_path)
    if "discovery" not in st.session_state:
        st.session_state.discovery = HardwareDiscovery()
    if "scheduler" not in st.session_state:
        st.session_state.scheduler = WorkloadScheduler(
            db=st.session_state.db,
            discovery=st.session_state.discovery,
            config=CONFIG,
        )
    if "collector" not in st.session_state:
        st.session_state.collector = MetricsHistoryCollector(
            db=st.session_state.db,
            discovery=st.session_state.discovery,
            config=CONFIG,
        )
    if "alert_engine" not in st.session_state:
        st.session_state.alert_engine = AlertEngine(
            db=st.session_state.db,
            config=CONFIG,
        )
    if "particle_enabled" not in st.session_state:
        st.session_state.particle_enabled = CONFIG.enable_particles


def run_dashboard():
    """Main Streamlit dashboard entrypoint."""
    st.set_page_config(
        page_title="ClutcherGPU — Hardware Monitoring & Workload Scheduler",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    get_shared_state()
    db: DatabaseManager = st.session_state.db
    discovery: HardwareDiscovery = st.session_state.discovery
    scheduler: WorkloadScheduler = st.session_state.scheduler
    collector: MetricsHistoryCollector = st.session_state.collector
    alert_engine: AlertEngine = st.session_state.alert_engine

    # Inject official styling
    st.markdown(get_custom_css(), unsafe_allow_html=True)

    # Inject subtle live-motion particle canvas
    if st.session_state.particle_enabled:
        st.markdown(render_particle_canvas(enabled=True), unsafe_allow_html=True)

    # Collect sample for live metrics
    try:
        collector.sample_and_store()
        sys_metrics = discovery.system_monitor.get_metrics()
        inventory = discovery.discover()
        alert_engine.evaluate_hardware(sys_metrics, inventory)
    except Exception as e:
        logger.error("Sampling error: %s", e)

    # --- Sidebar Navigation ---
    with st.sidebar:
        st.markdown(render_logo(width=44, height=44, show_title=True), unsafe_allow_html=True)
        st.markdown(
            f"<div style='font-size:0.75rem; color:{COLOR_MUTED}; margin-bottom:12px; font-style:italic;'>"
            "Monitor Hardware. Schedule Workloads. Optimize Resources."
            "</div>",
            unsafe_allow_html=True,
        )

        nav_options = [
            "1. Overview",
            "2. Hardware Inventory",
            "3. GPU Monitor",
            "4. CPU and System Monitor",
            "5. Workload Scheduler",
            "6. Job Queue",
            "7. Resource Allocation",
            "8. Pipeline Orchestration",
            "9. Execution History",
            "10. Performance Analytics",
            "11. Alerts and Diagnostics",
            "12. Configuration",
            "13. About and Documentation",
        ]

        active_nav = st.radio(
            "SYSTEM NAVIGATION",
            nav_options,
            index=0,
            label_visibility="visible",
        )

        st.markdown("---")

        # Live status pill in sidebar
        inv_quick = discovery.discover()
        mode_badge = "badge-succeeded" if inv_quick.gpu_detected else "badge-running"
        st.markdown(
            f"<div style='background:{COLOR_CARDS}; padding:10px; border:1px solid {COLOR_BORDERS}; border-radius:4px;'>"
            f"<div style='font-size:0.7rem; color:{COLOR_MUTED}; text-transform:uppercase;'>ENGINE MODE</div>"
            f"<span class='badge {mode_badge}' style='margin-top:4px;'>{inv_quick.execution_mode}</span>"
            f"<div style='font-size:0.75rem; color:{COLOR_TEXT}; margin-top:6px;'>Cores: {inv_quick.logical_cores} | RAM: {inv_quick.available_ram_mb:.0f}MB Free</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        # Refresh trigger
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if st.button("↻ Refresh Telemetry", use_container_width=True):
            st.rerun()

    # Route views
    if active_nav == "1. Overview":
        render_overview_view(db, discovery, scheduler, collector)
    elif active_nav == "2. Hardware Inventory":
        render_hardware_inventory_view(discovery)
    elif active_nav == "3. GPU Monitor":
        render_gpu_monitor_view(discovery)
    elif active_nav == "4. CPU and System Monitor":
        render_system_monitor_view(discovery, db)
    elif active_nav == "5. Workload Scheduler":
        render_workload_scheduler_view(db, discovery, scheduler)
    elif active_nav == "6. Job Queue":
        render_job_queue_view(db, scheduler)
    elif active_nav == "7. Resource Allocation":
        render_resource_allocation_view(db, scheduler, discovery)
    elif active_nav == "8. Pipeline Orchestration":
        render_pipeline_view(db)
    elif active_nav == "9. Execution History":
        render_execution_history_view(db)
    elif active_nav == "10. Performance Analytics":
        render_performance_analytics_view(db)
    elif active_nav == "11. Alerts and Diagnostics":
        render_alerts_view(db)
    elif active_nav == "12. Configuration":
        render_configuration_view(db)
    elif active_nav == "13. About and Documentation":
        render_about_view()


# ==============================================================================
# VIEW IMPLEMENTATIONS
# ==============================================================================

def render_overview_view(
    db: DatabaseManager,
    discovery: HardwareDiscovery,
    scheduler: WorkloadScheduler,
    collector: MetricsHistoryCollector
):
    """View 1: Comprehensive System Overview."""
    st.markdown("## System Infrastructure Overview")
    inventory = discovery.discover()
    sys_metrics = discovery.system_monitor.get_metrics()
    active_jobs = scheduler.get_active_jobs()
    queued_jobs = scheduler.get_queued_jobs()
    unack_alerts = db.list_alerts(only_unacknowledged=True)

    # Top KPI Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card(
            label="Execution Topology",
            value=inventory.execution_mode,
            subtext=f"{inventory.gpu_count} GPU device(s) active" if inventory.gpu_detected else "CPU fallback active"
        )
    with c2:
        render_metric_card(
            label="CPU Utilization",
            value=f"{sys_metrics.cpu_percent:.1f}%",
            subtext=f"{sys_metrics.cpu_count_physical} physical / {sys_metrics.cpu_count_logical} logical cores"
        )
    with c3:
        render_metric_card(
            label="System RAM Free",
            value=f"{sys_metrics.ram_available_mb:.0f} MB",
            subtext=f"{sys_metrics.ram_percent:.1f}% used of {sys_metrics.ram_total_mb:.0f} MB"
        )
    with c4:
        render_metric_card(
            label="Workload Concurrency",
            value=f"{len(active_jobs)} / {CONFIG.max_concurrent_jobs}",
            subtext=f"{len(queued_jobs)} jobs in queue"
        )

    # Alert notification bar if any unacknowledged alerts
    if unack_alerts:
        st.markdown(
            f"<div style='background:rgba(255,170,0,0.15); border:1px solid {COLOR_WARNING}; padding:10px 14px; border-radius:4px; margin-bottom:16px;'>"
            f"<strong style='color:{COLOR_WARNING};'>⚠️ Active Telemetry Alerts ({len(unack_alerts)})</strong>: "
            f"{unack_alerts[0]['message']} <a href='#' style='color:{COLOR_PRIMARY}; margin-left:12px;'>View in Alerts Tab</a>"
            "</div>",
            unsafe_allow_html=True
        )

    # Quick Action Bar
    st.markdown("### Quick Workload Submission")
    q1, q2, q3 = st.columns([1, 1, 2])
    with q1:
        if st.button("▶ Run Hardware Diagnostic", use_container_width=True):
            job = Job(
                name="Quick Diagnostics",
                workload_type="hardware_diagnostics",
                priority=JobPriority.NORMAL.value,
                requested_cpu=1.0,
                requested_ram_mb=256.0,
            )
            scheduler.submit_job(job)
            st.success("Diagnostic workload submitted to queue.")
            time.sleep(0.5)
            st.rerun()
    with q2:
        if st.button("▶ Run CPU Compute Benchmark", use_container_width=True):
            job = Job(
                name="Quick CPU Benchmark",
                workload_type="cpu_benchmark",
                priority=JobPriority.NORMAL.value,
                requested_cpu=1.0,
                requested_ram_mb=512.0,
            )
            scheduler.submit_job(job)
            st.success("Compute benchmark submitted to queue.")
            time.sleep(0.5)
            st.rerun()
    with q3:
        st.markdown(
            f"<div style='font-size:0.8rem; color:{COLOR_MUTED}; padding:6px;'>"
            "Workloads run safely inside isolated subprocesses with real-time exit code tracking."
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Real-Time Utilization Trend
    st.markdown("### Telemetry Trend (Past Minutes)")
    history = db.get_recent_metrics(limit=60)
    if history:
        df = pd.DataFrame(history)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["timestamp"], y=df["cpu_percent"],
            name="CPU Utilization (%)",
            line=dict(color=COLOR_PRIMARY, width=2),
            mode="lines"
        ))
        fig.add_trace(go.Scatter(
            x=df["timestamp"], y=df["ram_percent"],
            name="RAM Usage (%)",
            line=dict(color=COLOR_SECONDARY, width=2, dash="dot"),
            mode="lines"
        ))
        if inventory.gpu_detected and "gpu_util_percent" in df:
            fig.add_trace(go.Scatter(
                x=df["timestamp"], y=df["gpu_util_percent"],
                name="GPU Utilization (%)",
                line=dict(color="#45B8FF", width=2),
                mode="lines"
            ))

        fig.update_layout(
            height=280,
            template=get_plotly_layout_template(),
            yaxis=dict(range=[0, 100], title="Percentage (%)"),
            xaxis=dict(showticklabels=False),
            margin=dict(l=40, r=20, t=20, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Gathering initial telemetry samples. Refresh in a few seconds.")

    # Recent Workloads
    st.markdown("### Recent Job Activity")
    recent_jobs = db.list_jobs(limit=5)
    if recent_jobs:
        df_jobs = pd.DataFrame(recent_jobs)[["job_id", "name", "workload_type", "priority", "status", "duration_sec", "created_at"]]
        st.dataframe(df_jobs, use_container_width=True, hide_index=True)
    else:
        st.info("No recorded jobs yet. Click one of the quick buttons above to launch a test workload.")


def render_hardware_inventory_view(discovery: HardwareDiscovery):
    """View 2: Exhaustive Hardware Inventory."""
    st.markdown("## Hardware Inventory & Discovery")
    inventory = discovery.discover()
    sys_metrics = discovery.system_monitor.get_metrics()

    st.markdown(
        f"<div class='clutcher-card'>"
        f"<div style='font-weight:600; font-size:1rem; color:{COLOR_PRIMARY}; margin-bottom:4px;'>Execution Mode: {inventory.execution_mode}</div>"
        f"<div style='color:{COLOR_MUTED}; font-size:0.85rem;'>{inventory.gpu_diagnostic_note}</div>"
        f"</div>",
        unsafe_allow_html=True
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Processor & Architecture")
        cpu_table = [
            {"Property": "Processor Architecture", "Value": sys_metrics.os_architecture},
            {"Property": "Physical CPU Cores", "Value": str(inventory.physical_cores)},
            {"Property": "Logical CPU Cores", "Value": str(inventory.logical_cores)},
            {"Property": "Current CPU Frequency", "Value": f"{sys_metrics.cpu_freq_mhz} MHz" if sys_metrics.cpu_freq_mhz else "Unsupported / Dynamic"},
            {"Property": "Operating System", "Value": inventory.os_info},
            {"Property": "Python Runtime", "Value": inventory.python_version},
            {"Property": "System Boot Time", "Value": sys_metrics.boot_time_iso},
            {"Property": "Uptime", "Value": f"{sys_metrics.uptime_seconds / 3600:.1f} hours"},
        ]
        st.table(pd.DataFrame(cpu_table))

    with c2:
        st.markdown("### Memory & Volume Storage")
        mem_table = [
            {"Property": "Total Physical RAM", "Value": f"{inventory.total_ram_mb:,.1f} MB"},
            {"Property": "Available RAM Headroom", "Value": f"{inventory.available_ram_mb:,.1f} MB"},
            {"Property": "Used System RAM", "Value": f"{sys_metrics.ram_used_mb:,.1f} MB ({sys_metrics.ram_percent}%)"},
            {"Property": "Swap Memory Total", "Value": f"{sys_metrics.swap_total_mb:,.1f} MB"},
            {"Property": "Swap Memory Used", "Value": f"{sys_metrics.swap_used_mb:,.1f} MB ({sys_metrics.swap_percent}%)"},
            {"Property": "Working Disk Total", "Value": f"{inventory.total_disk_gb:.2f} GB"},
            {"Property": "Working Disk Available", "Value": f"{inventory.available_disk_gb:.2f} GB"},
            {"Property": "Disk Utilization", "Value": f"{sys_metrics.disk_percent}%"},
        ]
        st.table(pd.DataFrame(mem_table))

    st.markdown("### Accelerated Devices (NVIDIA GPUs)")
    if inventory.gpu_detected and inventory.gpu_devices:
        gpu_rows = []
        for g in inventory.gpu_devices:
            gpu_rows.append({
                "Index": g.index,
                "Device Name": g.name,
                "UUID": g.uuid,
                "Driver Version": g.driver_version,
                "Total VRAM (MB)": f"{g.total_vram_mb:,.1f}",
                "Free VRAM (MB)": f"{g.free_vram_mb:,.1f}" if g.free_vram_mb is not None else "Unsupported",
                "Telemetry Source": g.source,
            })
        st.dataframe(pd.DataFrame(gpu_rows), use_container_width=True, hide_index=True)
    else:
        st.markdown(
            f"<div style='background:{COLOR_CARDS}; border:1px solid {COLOR_BORDERS}; padding:14px; border-radius:4px;'>"
            f"<strong style='color:{COLOR_MUTED};'>No NVIDIA GPU detected on this host.</strong><br/>"
            "<span style='font-size:0.8rem; color:{COLOR_MUTED};'>"
            "ClutcherGPU remains 100% operational in CPU-only mode. All CPU monitoring, queue scheduling, "
            "pipeline execution, and analytics features are fully supported."
            "</span>"
            "</div>",
            unsafe_allow_html=True
        )


def render_gpu_monitor_view(discovery: HardwareDiscovery):
    """View 3: GPU Hardware Telemetry Monitor."""
    st.markdown("## NVIDIA GPU Real-Time Monitor")
    inventory = discovery.discover()

    if not inventory.gpu_detected or not inventory.gpu_devices:
        st.warning(
            "⚠️ CPU-Only Mode Active: No compatible NVIDIA GPU / NVML interface detected on host.\n\n"
            "All hardware metrics below are strictly reported as 'Unavailable' rather than fabricated zeros."
        )
        st.markdown(
            f"<div class='clutcher-card'>"
            f"<div style='font-size:0.85rem; color:{COLOR_MUTED}; font-family:monospace;'>"
            f"NVML Status: {inventory.gpu_diagnostic_note}<br/>"
            "NVIDIA-SMI Fallback: Attempted and exited (no GPU devices listed)."
            "</div></div>",
            unsafe_allow_html=True
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("GPU Core Utilization", "Unavailable", "No hardware detected")
        with c2:
            render_metric_card("VRAM Allocation", "Unavailable", "No device handle")
        with c3:
            render_metric_card("GPU Temperature", "Unavailable", "Thermal sensor absent")
        with c4:
            render_metric_card("Power Consumption", "Unavailable", "Power rail absent")
        return

    # When GPU is available
    for gpu in inventory.gpu_devices:
        st.markdown(f"### [Device #{gpu.index}] {gpu.name}")
        st.caption(f"UUID: {gpu.uuid} | Driver: {gpu.driver_version} | Source: {gpu.source}")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            val = f"{gpu.gpu_utilization_percent:.1f}%" if gpu.gpu_utilization_percent is not None else "Unsupported"
            render_metric_card("Core Utilization", val, "Compute engine load")
        with c2:
            val = f"{gpu.used_vram_mb:.0f} / {gpu.total_vram_mb:.0f} MB" if gpu.used_vram_mb is not None else "Unsupported"
            pct = f"{(gpu.used_vram_mb / gpu.total_vram_mb) * 100:.1f}% used" if gpu.used_vram_mb is not None and gpu.total_vram_mb > 0 else ""
            render_metric_card("VRAM Usage", val, pct)
        with c3:
            val = f"{gpu.temperature_c:.1f} °C" if gpu.temperature_c is not None else "Unsupported"
            render_metric_card("Die Temperature", val, "Target limit: 83°C")
        with c4:
            val = f"{gpu.power_draw_w:.1f} W" if gpu.power_draw_w is not None else "Unsupported"
            sub = f"Limit: {gpu.power_limit_w} W" if gpu.power_limit_w else ""
            render_metric_card("Power Draw", val, sub)

        # Active processes table
        st.markdown("#### Compute & Graphics Processes on Device")
        if gpu.active_processes:
            p_data = [{"PID": p.pid, "Name": p.name, "VRAM Used (MB)": p.used_vram_mb or "N/A"} for p in gpu.active_processes]
            st.dataframe(pd.DataFrame(p_data), use_container_width=True, hide_index=True)
        else:
            st.info("No active compute or graphics processes currently bound to this device.")


def render_system_monitor_view(discovery: HardwareDiscovery, db: DatabaseManager):
    """View 4: CPU and System Host Monitor."""
    st.markdown("## CPU and System Host Telemetry")
    sys_metrics = discovery.system_monitor.get_metrics()

    c1, c2, c3 = st.columns(3)
    with c1:
        render_metric_card("Aggregate CPU Load", f"{sys_metrics.cpu_percent:.1f}%", f"{sys_metrics.cpu_count_logical} Logical Cores")
    with c2:
        render_metric_card("Memory Utilization", f"{sys_metrics.ram_percent:.1f}%", f"{sys_metrics.ram_used_mb:,.0f} MB / {sys_metrics.ram_total_mb:,.0f} MB")
    with c3:
        render_metric_card("Disk Utilization", f"{sys_metrics.disk_percent:.1f}%", f"{sys_metrics.disk_used_gb:.1f} GB / {sys_metrics.disk_total_gb:.1f} GB")

    st.markdown("### Per-Core Processor Utilization")
    if sys_metrics.per_cpu_percent:
        core_labels = [f"Core {i}" for i in range(len(sys_metrics.per_cpu_percent))]
        fig_cores = px.bar(
            x=core_labels,
            y=sys_metrics.per_cpu_percent,
            labels={"x": "Logical Core", "y": "Utilization (%)"},
            color_discrete_sequence=[COLOR_PRIMARY],
        )
        fig_cores.update_layout(
            template=get_plotly_layout_template(),
            height=240,
            yaxis=dict(range=[0, 100]),
            margin=dict(l=40, r=20, t=10, b=30),
        )
        st.plotly_chart(fig_cores, use_container_width=True)

    st.markdown("### Host Storage Partition")
    d1, d2 = st.columns([1, 2])
    with d1:
        fig_disk = px.pie(
            names=["Used Disk", "Available Disk"],
            values=[sys_metrics.disk_used_gb, sys_metrics.disk_free_gb],
            color_discrete_sequence=[COLOR_PRIMARY, COLOR_BORDERS],
            hole=0.6,
        )
        fig_disk.update_layout(template=get_plotly_layout_template(), height=220, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_disk, use_container_width=True)
    with d2:
        st.markdown(
            f"<div class='clutcher-card' style='height:180px; display:flex; flex-direction:column; justify-content:center;'>"
            f"<div><strong>Storage Path:</strong> {os.getcwd()}</div>"
            f"<div style='margin-top:6px;'><strong>Total Capacity:</strong> {sys_metrics.disk_total_gb:.2f} GB</div>"
            f"<div style='margin-top:6px;'><strong>Space Free:</strong> {sys_metrics.disk_free_gb:.2f} GB</div>"
            f"<div style='margin-top:6px;'><strong>Used:</strong> {sys_metrics.disk_used_gb:.2f} GB ({sys_metrics.disk_percent}%)</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


def render_workload_scheduler_view(
    db: DatabaseManager,
    discovery: HardwareDiscovery,
    scheduler: WorkloadScheduler
):
    """View 5: Workload Scheduler Submission Interface."""
    st.markdown("## Workload Submission & Admission")
    inventory = discovery.discover()

    st.markdown(
        "<div style='font-size:0.85rem; color:#9AA79B; margin-bottom:14px;'>"
        "Submit trusted workloads to the local scheduler. Jobs undergo rigorous resource admission "
        "checks before entering the priority execution queue."
        "</div>",
        unsafe_allow_html=True
    )

    with st.form("job_submission_form"):
        st.markdown("#### Workload Specification")
        c1, c2 = st.columns(2)
        with c1:
            job_name = st.text_input("Job Name", value="Matrix Multiplication Benchmark")
            workload_type = st.selectbox(
                "Workload Type (Security Allow-List)",
                sorted(list(ALLOWED_WORKLOAD_TYPES)),
                index=3,
                help="Arbitrary code input is strictly prohibited. Choose from certified built-in workloads."
            )
            priority = st.select_slider(
                "Priority Level",
                options=[1, 5, 8, 10],
                value=5,
                format_func=lambda x: {1: "1 - Low", 5: "5 - Normal", 8: "8 - High", 10: "10 - Critical"}[x]
            )

        with c2:
            req_cpu = st.number_input(
                f"Requested CPU Cores (Host: {inventory.logical_cores} cores)",
                min_value=0.5,
                max_value=float(inventory.logical_cores * 2),
                value=1.0,
                step=0.5
            )
            req_ram = st.number_input(
                f"Requested RAM (MB) (Available: {inventory.available_ram_mb:.0f} MB)",
                min_value=64.0,
                max_value=32768.0,
                value=512.0,
                step=128.0
            )
            requires_gpu = st.checkbox(
                "Requires Dedicated NVIDIA GPU Acceleration",
                value=False,
                disabled=not inventory.gpu_detected,
                help="Disabled if no compatible NVIDIA GPU is present."
            )
            est_vram = st.number_input(
                "Estimated VRAM (MB)",
                min_value=0.0,
                max_value=16384.0,
                value=0.0 if not requires_gpu else 512.0,
                step=256.0
            )
            timeout_sec = st.number_input(
                "Timeout (Seconds)",
                min_value=10,
                max_value=600,
                value=CONFIG.default_job_timeout,
                step=10
            )

        submit_btn = st.form_submit_button("Submit Workload to Scheduler", use_container_width=True)

    if submit_btn:
        job = Job(
            name=job_name,
            workload_type=workload_type,
            priority=priority,
            requested_cpu=float(req_cpu),
            requested_ram_mb=float(req_ram),
            requires_gpu=requires_gpu,
            estimated_vram_mb=float(est_vram),
            timeout_sec=int(timeout_sec),
        )

        # Evaluate admission explanation live
        decision = scheduler.allocator.evaluate_admission(job, inventory)
        st.markdown(
            f"<div class='clutcher-card' style='border-left: 4px solid {'#8BFF45' if decision.admitted else '#FF5555'};'>"
            f"<strong>Admission Check:</strong> {'ACCEPTED' if decision.admitted else 'REJECTED'}<br/>"
            f"<span style='color:{COLOR_MUTED}; font-size:0.85rem;'>{decision.reason}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        scheduler.submit_job(job)
        st.success(f"Job '{job.job_id}' submitted and processed by scheduler.")
        time.sleep(0.5)
        st.rerun()


def render_job_queue_view(db: DatabaseManager, scheduler: WorkloadScheduler):
    """View 6: Active Execution Pool & Priority Queue Inspection."""
    st.markdown("## Job Queue & Concurrency Pool")

    active_jobs = scheduler.get_active_jobs()
    queued_jobs = scheduler.get_queued_jobs()

    st.markdown(f"### Currently Running Workloads ({len(active_jobs)} / {CONFIG.max_concurrent_jobs})")
    if active_jobs:
        for job in active_jobs:
            with st.container():
                c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                with c1:
                    st.markdown(f"**{job.name}** (`{job.job_id}`)")
                    st.caption(f"Type: {job.workload_type} | Priority: {job.priority}")
                with c2:
                    st.markdown(f"<span class='badge badge-running'>RUNNING</span>", unsafe_allow_html=True)
                    st.caption(f"Req: {job.requested_cpu} CPU / {job.requested_ram_mb:.0f}MB RAM")
                with c3:
                    st.markdown(f"Started: `{job.started_at}`")
                    st.caption(f"Wait time: {job.wait_sec}s")
                with c4:
                    if st.button("Cancel", key=f"cancel_{job.job_id}"):
                        scheduler.cancel_job(job.job_id)
                        st.warning(f"Cancelled {job.job_id}")
                        time.sleep(0.5)
                        st.rerun()
                st.markdown("---")
    else:
        st.info("No workloads currently executing. Concurrency worker slots are idle.")

    st.markdown(f"### Queued Workloads ({len(queued_jobs)})")
    if queued_jobs:
        q_data = []
        for j in queued_jobs:
            q_data.append({
                "Job ID": j.job_id,
                "Name": j.name,
                "Workload": j.workload_type,
                "Priority": j.priority,
                "CPU (cores)": j.requested_cpu,
                "RAM (MB)": j.requested_ram_mb,
                "GPU": "Yes" if j.requires_gpu else "No",
                "Queued At": j.queued_at,
            })
        st.dataframe(pd.DataFrame(q_data), use_container_width=True, hide_index=True)

        # Cancel specific queued job
        col_sel, col_btn = st.columns([3, 1])
        with col_sel:
            cancel_target = st.selectbox("Select Queued Job to Remove", [j.job_id for j in queued_jobs])
        with col_btn:
            if st.button("Remove from Queue"):
                scheduler.cancel_job(cancel_target)
                st.success(f"Removed {cancel_target}")
                time.sleep(0.5)
                st.rerun()
    else:
        st.info("The pending queue is empty. Submit a job from the Workload Scheduler tab.")


def render_resource_allocation_view(db: DatabaseManager, scheduler: WorkloadScheduler, discovery: HardwareDiscovery):
    """View 7: Explainable Resource Allocation Engine."""
    st.markdown("## Resource Allocation Engine & Decision Log")
    inventory = discovery.discover()

    c1, c2, c3 = st.columns(3)
    with c1:
        render_metric_card(
            "Tracked Allocated CPU",
            f"{scheduler.allocator.allocated_cpu:.1f} cores",
            f"Of {inventory.logical_cores} host logical cores"
        )
    with c2:
        render_metric_card(
            "Tracked Allocated RAM",
            f"{scheduler.allocator.allocated_ram_mb:.0f} MB",
            f"Of {inventory.available_ram_mb:.0f} MB available headroom"
        )
    with c3:
        render_metric_card(
            "Tracked Allocated VRAM",
            f"{scheduler.allocator.allocated_vram_mb:.0f} MB",
            "NVIDIA VRAM reservation" if inventory.gpu_detected else "Disabled (CPU-Only Mode)"
        )

    st.markdown("### Architectural Boundaries & Limitations")
    st.markdown(
        f"<div class='clutcher-card' style='font-size:0.85rem; color:{COLOR_TEXT}; line-height:1.6;'>"
        "• <strong>VRAM Estimations:</strong> Python-level checks are predictive estimates, not hardware reservations. Unrelated OS processes can dynamically consume VRAM.<br/>"
        "• <strong>CPU/RAM Headroom:</strong> The scheduler performs admission gating but does not configure Linux cgroups or Windows job objects quotas.<br/>"
        "• <strong>Single-Node Scope:</strong> ClutcherGPU orchestrates local hardware resources deterministically; it is not a distributed Slurm/Kubernetes cluster manager.<br/>"
        "• <strong>GPU Compatibility:</strong> Detecting an NVIDIA card does not guarantee CUDA driver compatibility with every deep learning binary."
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Explainable Admission Decision Audit Log")
    decisions = db.list_allocation_decisions(limit=25)
    if decisions:
        d_table = []
        for d in decisions:
            d_table.append({
                "Job ID": d["job_id"],
                "Timestamp": d["timestamp"],
                "Decision": d["decision"],
                "Explanation": d["reason"],
            })
        st.dataframe(pd.DataFrame(d_table), use_container_width=True, hide_index=True)
    else:
        st.info("No admission decisions recorded yet. Submit workloads to view engine audit logs.")


def render_pipeline_view(db: DatabaseManager):
    """View 8: Multi-Stage Pipeline Orchestration."""
    st.markdown("## Multi-Stage Pipeline Orchestration")
    st.markdown(
        "<div style='font-size:0.85rem; color:#9AA79B; margin-bottom:14px;'>"
        "Executes multi-task Directed Acyclic Graphs (DAGs) with topological dependency ordering, "
        "cycle detection, and automated upstream failure skipping."
        "</div>",
        unsafe_allow_html=True
    )

    p_sample = Pipeline.create_sample_pipeline()
    tasks = p_sample.tasks

    st.markdown("### Pipeline Architecture: Hardware Discovery & Benchmark DAG")
    # Display DAG stages visually
    cols = st.columns(len(tasks))
    for i, (tid, task) in enumerate(tasks.items()):
        with cols[i]:
            deps_str = ", ".join(task.dependencies) if task.dependencies else "None (Root)"
            st.markdown(
                f"<div class='clutcher-card' style='text-align:center; padding:12px;'>"
                f"<div style='font-size:0.7rem; color:{COLOR_MUTED};'>STAGE {i+1}</div>"
                f"<div style='font-weight:700; color:{COLOR_PRIMARY}; font-size:0.85rem; margin:4px 0;'>{task.name}</div>"
                f"<div style='font-size:0.7rem; color:{COLOR_MUTED};'>Prereqs: {deps_str}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    if st.button("🚀 Execute Multi-Stage Pipeline Now", use_container_width=True, type="primary"):
        with st.spinner("Executing pipeline stages in topological dependency order..."):
            pipeline = Pipeline.create_sample_pipeline()
            report = pipeline.run(db=db)

            st.success(f"Pipeline '{report.pipeline_name}' completed with status: {report.status} ({report.duration_sec}s)")

            st.markdown("#### Execution Report")
            rep_data = []
            for t in report.task_reports:
                rep_data.append({
                    "Task ID": t["task_id"],
                    "Name": t["name"],
                    "Status": t["status"],
                    "Exit Code": t["exit_code"],
                    "Duration (s)": t["duration_sec"],
                    "Failure Reason": t["failure_reason"] or "None",
                })
            st.dataframe(pd.DataFrame(rep_data), use_container_width=True, hide_index=True)

            st.download_button(
                "📥 Download JSON Execution Report",
                data=report.to_json(),
                file_name=f"pipeline_report_{report.run_id}.json",
                mime="application/json",
            )

    st.markdown("---")
    st.markdown("### Past Pipeline Execution Runs")
    runs = db.list_pipeline_runs(limit=10)
    if runs:
        df_runs = pd.DataFrame(runs)[["run_id", "pipeline_name", "status", "total_tasks", "succeeded_tasks", "failed_tasks", "duration_sec", "created_at"]]
        st.dataframe(df_runs, use_container_width=True, hide_index=True)
    else:
        st.info("No recorded pipeline executions yet.")


def render_execution_history_view(db: DatabaseManager):
    """View 9: Persistent Workload Execution History."""
    st.markdown("## Workload Execution History")

    all_jobs = db.list_jobs(limit=200)
    if not all_jobs:
        st.info("No executed jobs recorded in SQLite database. Launch a workload from the Scheduler or Overview.")
        return

    # Filter controls
    c1, c2 = st.columns([2, 1])
    with c1:
        search_query = st.text_input("Filter by Job ID or Name", "")
    with c2:
        status_filter = st.selectbox("Filter Status", ["All", "Succeeded", "Failed", "Cancelled", "Running", "Queued"])

    filtered = all_jobs
    if status_filter != "All":
        filtered = [j for j in filtered if j.get("status") == status_filter]
    if search_query:
        filtered = [j for j in filtered if search_query.lower() in j.get("name", "").lower() or search_query.lower() in j.get("job_id", "").lower()]

    st.markdown(f"Showing **{len(filtered)}** record(s):")

    df_view = pd.DataFrame(filtered)[["job_id", "name", "workload_type", "priority", "status", "exit_code", "duration_sec", "wait_sec", "created_at"]]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    # Detailed Job Inspector
    st.markdown("### Job Execution Inspector & Logs")
    job_ids = [j["job_id"] for j in filtered]
    if job_ids:
        selected_id = st.selectbox("Select Job to View Execution Logs", job_ids)
        target = db.get_job(selected_id)
        if target:
            st.markdown(
                f"<div class='clutcher-card'>"
                f"<div><strong>Job ID:</strong> {target['job_id']} | <strong>Workload:</strong> {target['workload_type']}</div>"
                f"<div><strong>Status:</strong> {target['status']} | <strong>Exit Code:</strong> {target['exit_code']}</div>"
                f"<div><strong>Duration:</strong> {target['duration_sec']}s | <strong>Wait:</strong> {target['wait_sec']}s</div>"
                f"{f'<div style=\"color:#FF5555;\"><strong>Failure Reason:</strong> {target[\"failure_reason\"]}</div>' if target.get('failure_reason') else ''}"
                "</div>",
                unsafe_allow_html=True,
            )
            st.markdown("#### Execution Output Stream (stdout / stderr):")
            st.code(target.get("logs") or "[No output logged]", language="bash")


def render_performance_analytics_view(db: DatabaseManager):
    """View 10: Performance Analytics & Statistical Metrics."""
    st.markdown("## Performance Analytics & Statistics")
    analytics = calculate_analytics(db)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Jobs Recorded", str(analytics.total_jobs), f"{analytics.completed_jobs} completed")
    with c2:
        render_metric_card(
            "Completed Failure Rate",
            f"{analytics.failure_rate_percent:.1f}%",
            "Formula: Failed / Completed * 100"
        )
    with c3:
        render_metric_card("Avg Execution Time", f"{analytics.avg_execution_duration_sec:.2f} s", "Subprocess execution")
    with c4:
        render_metric_card("Avg Queue Wait", f"{analytics.avg_queue_wait_sec:.2f} s", "Admission to dispatch")

    st.markdown("### Job Status Distribution")
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        if analytics.completed_jobs > 0:
            fig_pie = px.pie(
                names=["Succeeded", "Failed", "Cancelled"],
                values=[analytics.successful_jobs, analytics.failed_jobs, analytics.cancelled_jobs],
                color_discrete_sequence=[COLOR_PRIMARY, COLOR_DANGER, COLOR_MUTED],
                hole=0.55,
            )
            fig_pie.update_layout(template=get_plotly_layout_template(), height=260, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No completed jobs to display status distribution.")

    with col_chart2:
        st.markdown(
            f"<div class='clutcher-card' style='height:260px; display:flex; flex-direction:column; justify-content:center;'>"
            f"<div><strong>Peak Recorded CPU Load:</strong> {analytics.peak_cpu_percent:.1f}%</div>"
            f"<div style='margin-top:8px;'><strong>Peak Recorded RAM Usage:</strong> {analytics.peak_ram_used_mb:,.0f} MB</div>"
            f"<div style='margin-top:8px;'><strong>Peak Recorded VRAM:</strong> {analytics.peak_vram_used_mb:,.0f} MB</div>"
            f"<div style='margin-top:8px;'><strong>Estimated Job Throughput:</strong> {analytics.job_throughput_per_hour:.1f} jobs / hour</div>"
            f"<div style='margin-top:8px; font-size:0.8rem; color:{COLOR_MUTED};'>All metrics derived from stored SQLite records.</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


def render_alerts_view(db: DatabaseManager):
    """View 11: Alerts & Hardware Diagnostics Feed."""
    st.markdown("## Telemetry Alerts & Diagnostics Feed")

    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown(
            "<div style='font-size:0.85rem; color:#9AA79B;'>"
            "Threshold-driven notifications detecting thermal limits, resource exhaustion, and job failures."
            "</div>",
            unsafe_allow_html=True
        )
    with c2:
        if st.button("Acknowledge All Alerts", use_container_width=True):
            db.acknowledge_all_alerts()
            st.success("All alerts acknowledged.")
            time.sleep(0.5)
            st.rerun()

    alerts = db.list_alerts(limit=50)
    if alerts:
        for a in alerts:
            sev = a["severity"]
            badge_color = COLOR_DANGER if sev == "CRITICAL" else (COLOR_WARNING if sev == "WARNING" else COLOR_PRIMARY)
            ack_str = "Acknowledged" if a["acknowledged"] else "Active"

            st.markdown(
                f"<div class='clutcher-card' style='border-left: 4px solid {badge_color}; margin-bottom:12px;'>"
                f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
                f"<div><strong style='color:{badge_color};'>[{sev}]</strong> <strong>{a['metric_name']}</strong> — {a['device_or_job']}</div>"
                f"<div style='font-size:0.75rem; color:{COLOR_MUTED};'>{a['timestamp']} | {ack_str}</div>"
                f"</div>"
                f"<div style='margin-top:4px; font-size:0.9rem;'>{a['message']}</div>"
                f"<div style='margin-top:6px; font-size:0.8rem; color:{COLOR_SECONDARY};'>💡 Action: {a['suggested_action']}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
    else:
        st.success("✓ No telemetry alerts recorded. System operating within all healthy operating boundaries.")


def render_configuration_view(db: DatabaseManager):
    """View 12: Application Configuration & Environment Settings."""
    st.markdown("## Configuration & Runtime Parameters")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Active Parameters")
        cfg_table = [
            {"Key": "CLUTCHER_DB_PATH", "Value": CONFIG.db_path},
            {"Key": "CLUTCHER_MONITOR_INTERVAL", "Value": f"{CONFIG.monitor_interval} seconds"},
            {"Key": "CLUTCHER_CPU_ALERT_PERCENT", "Value": f"{CONFIG.cpu_alert_percent}%"},
            {"Key": "CLUTCHER_RAM_ALERT_PERCENT", "Value": f"{CONFIG.ram_alert_percent}%"},
            {"Key": "CLUTCHER_GPU_TEMP_ALERT_C", "Value": f"{CONFIG.gpu_temp_alert_c}°C"},
            {"Key": "CLUTCHER_VRAM_ALERT_PERCENT", "Value": f"{CONFIG.vram_alert_percent}%"},
            {"Key": "CLUTCHER_MAX_CONCURRENT_JOBS", "Value": str(CONFIG.max_concurrent_jobs)},
            {"Key": "CLUTCHER_JOB_TIMEOUT_SECONDS", "Value": f"{CONFIG.default_job_timeout} seconds"},
            {"Key": "CLUTCHER_METRICS_RETENTION_HOURS", "Value": f"{CONFIG.metrics_retention_hours} hours"},
        ]
        st.table(pd.DataFrame(cfg_table))

    with c2:
        st.markdown("### Motion & Visual Display")
        part_toggle = st.toggle("Enable Subtle Hardware Circuit Particles", value=st.session_state.particle_enabled)
        if part_toggle != st.session_state.particle_enabled:
            st.session_state.particle_enabled = part_toggle
            st.rerun()

        st.caption(
            "Particles respect 'prefers-reduced-motion' accessibility flags and stay behind all interactive controls."
        )

        st.markdown("### Database Operations")
        if st.button("Purge Metrics Older than Retention Window"):
            del_count = db.purge_old_metrics(CONFIG.metrics_retention_hours)
            st.success(f"Purged {del_count} expired metric snapshots.")


def render_about_view():
    """View 13: Project Information, Architecture & Documentation."""
    st.markdown("## About ClutcherGPU")
    st.markdown(
        f"<div class='clutcher-card' style='border-left: 4px solid {COLOR_PRIMARY};'>"
        f"<div style='font-size:1.1rem; font-weight:700; color:{COLOR_PRIMARY};'>ClutcherGPU</div>"
        f"<div style='font-style:italic; color:{COLOR_MUTED}; margin-bottom:8px;'>Monitor Hardware. Schedule Workloads. Optimize Resources.</div>"
        f"<div style='font-size:0.85rem; color:{COLOR_TEXT}; line-height:1.6;'>"
        "ClutcherGPU is an independent Python-based educational infrastructure engineering platform. "
        "It provides real hardware discovery, host and GPU telemetry polling, safe priority workload "
        "scheduling, explainable admission control, and multi-stage DAG pipeline orchestration."
        "</div>"
        "</div>",
        unsafe_allow_html=True
    )

    st.markdown("### Architectural Modules")
    st.markdown(
        """
| Module | Responsibility |
| :--- | :--- |
| `src/hardware` | Hardware discovery via `psutil`, `pynvml`, and `nvidia-smi` CLI fallback. |
| `src/scheduler` | Priority-FIFO queuing and explainable resource admission checks. |
| `src/jobs` | Isolated subprocess runner with timeouts, cancellation, and security allow-lists. |
| `src/orchestration` | Multi-task DAG pipeline engine with topological sorting and failure skipping. |
| `src/monitoring` | Threshold-based alerting engine, metric history collector, and statistical analytics. |
| `src/storage` | Thread-safe SQLite persistence for jobs, metrics, alerts, and pipeline runs. |
| `src/ui` | Streamlit interface with parrot-green theme and hardware motion background. |
        """
    )

    # Project ZIP Archive Download
    zip_path = Path("/clutchergpu.zip")
    if zip_path.exists():
        with open(zip_path, "rb") as f:
            st.download_button(
                label="📦 Download Complete ClutcherGPU Repository (ZIP Archive)",
                data=f.read(),
                file_name="clutchergpu.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
            )
    else:
        st.info("Archive packaging in progress...")
