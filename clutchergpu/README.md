# ClutcherGPU

<div align="center">

```
   ┌────────────────────────────────────────────────────────┐
   │    ⚡   C L U T C H E R G P U   P L A T F O R M   ⚡    │
   │      Monitor Hardware. Schedule Workloads. Optimize.   │
   └────────────────────────────────────────────────────────┘
```

[![License: MIT](https://img.shields.io/badge/License-MIT-8BFF45.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-8BFF45.svg)](https://www.python.org/)
[![UI: Streamlit](https://img.shields.io/badge/UI-Streamlit-8BFF45.svg)](https://streamlit.io/)
[![Hardware: NVML%20%7C%20psutil](https://img.shields.io/badge/Telemetry-NVML%20%2F%20psutil-8BFF45.svg)](https://developer.nvidia.com/management-library-nvml)
[![Tests: 24%20Passed](https://img.shields.io/badge/Tests-24%20Passing-8BFF45.svg)](tests/)

</div>

---

## 1. Project Overview & Problem Statement

Modern machine learning workloads, numerical simulations, and graphics pipelines frequently fail due to unpredictable out-of-memory (OOM) errors, CPU thrashing, thermal throttling, and uncoordinated concurrent job launches. Most existing orchestration systems (such as Slurm, Kubernetes, or Ray) are heavyweight, require complex network clusters, and are difficult to deploy on a single engineering workstation.

**ClutcherGPU** is an independent Python-based educational infrastructure engineering platform designed for single-node systems. It performs real hardware discovery across CPU and NVIDIA GPU accelerators, schedules workloads through an explainable priority queue, records persistent execution history in SQLite, detects hardware faults through threshold alerts, and orchestrates multi-stage Directed Acyclic Graph (DAG) pipelines—with seamless fallback to **CPU-Only Mode** when no compatible NVIDIA accelerator is available.

---

## 2. Core Features

- **Real Hardware Discovery**: Deep inspection of host processors, logical/physical cores, clock frequencies, system RAM headroom, and volume disk partitions via `psutil`.
- **NVIDIA GPU Monitoring**: Direct NVML hardware interrogation via `nvidia-ml-py` with automated `nvidia-smi` CLI fallback. Reads VRAM allocations, GPU core load, junction temperatures, power limits, and active GPU PIDs. Never fabricates sensor metrics.
- **CPU-Only Operational Mode**: Automatically engages when NVIDIA drivers or hardware are absent. All scheduling, queueing, analytics, and CPU workloads remain 100% operational.
- **Priority-FIFO Scheduling Engine**: Thread-safe queue supporting multiple ordering strategies (`Priority-FIFO`, `Strict-FIFO`, `Resource-Minimal`) with configurable concurrency caps.
- **Explainable Admission Control**: Deterministic admission module that evaluates requested cores, RAM limits, and estimated VRAM before job dispatch, logging transparent human-readable explanations.
- **Guarded Subprocess Execution**: Strict allow-list security policy preventing arbitrary remote code execution. Built-in workloads execute with timeouts, cooperative cancellation tokens, and accurate exit-code tracking.
- **Multi-Stage DAG Pipeline Engine**: Topological dependency sorting (Kahn's algorithm), cycle detection (`CycleDetectedError`), and automated upstream failure skipping. Generates downloadable JSON execution audit reports.
- **Threshold-Driven Alerting**: Real-time evaluation of high CPU load, RAM saturation, GPU thermal thresholds, and sudden hardware bus disconnections with deduplication.
- **Persistent SQLite History**: Full persistence of jobs, telemetry snapshots, alerts, and scheduling decisions with configurable automated data retention pruning.
- **Parrot-Green Engineering UI**: Streamlit interface designed with the official `#8BFF45` palette, high contrast, readable typography, and subtle GPU-circuit live-motion particles.

---

## 3. Technology Stack

- **Core Language**: Python 3.10+ (Tested on Python 3.11 & 3.12)
- **User Interface**: Streamlit (v1.35+) with customized engineering CSS theme
- **Hardware Telemetry**: `psutil` (System / CPU / Memory / Disk), `nvidia-ml-py` (NVML), `nvidia-smi` (CLI fallback)
- **Data & Visualization**: `pandas`, `plotly` (interactive dark-mode graphs)
- **Persistence**: SQLite (WAL journal mode, foreign keys, thread-safe transactions)
- **Automated Testing**: `pytest` (comprehensive 24-test suite covering allocation, scheduling, DAGs, security, and hardware)

---

## 4. Architecture Diagram

```mermaid
graph TD
    subgraph UI ["User Interface Layer"]
        StreamlitApp[Streamlit Dashboard app.py]
        ParticleCanvas[Subtle Hardware Particles Canvas]
        PlotlyCharts[Interactive Plotly Telemetry]
    end

    subgraph Core ["Orchestration & Scheduling Engine"]
        Scheduler[WorkloadScheduler]
        Queue[JobQueue Priority-FIFO]
        Allocator[ResourceAllocator Engine]
        Runner[Subprocess JobRunner]
        PipelineEngine[Pipeline DAG Orchestrator]
    end

    subgraph HardwareLayer ["Hardware Sensing & Discovery"]
        Discovery[HardwareDiscovery]
        NvidiaMon[NvidiaMonitor NVML / nvidia-smi]
        SystemMon[SystemMonitor psutil]
    end

    subgraph StorageLayer ["Persistence & Telemetry"]
        DB[(SQLite clutchergpu.db)]
        Alerts[AlertEngine]
        Collector[MetricsHistoryCollector]
    end

    StreamlitApp --> Scheduler
    StreamlitApp --> Discovery
    StreamlitApp --> DB

    Scheduler --> Queue
    Scheduler --> Allocator
    Scheduler --> Runner
    
    Allocator --> Discovery
    Runner --> DB
    
    PipelineEngine --> Runner
    PipelineEngine --> DB

    Discovery --> NvidiaMon
    Discovery --> SystemMon
    
    Collector --> Discovery
    Collector --> DB
    Alerts --> DB
```

---

## 5. Workload Lifecycle & Scheduling Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User as Engineer / CLI
    participant Sch as WorkloadScheduler
    participant Q as JobQueue
    participant Alloc as ResourceAllocator
    participant Inv as HardwareDiscovery
    participant Run as JobRunner (Subprocess)
    participant DB as SQLite Database

    User->>Sch: Submit Job (Requested CPU, RAM, GPU, Priority)
    Sch->>DB: Persist Job (Status: Queued)
    Sch->>Q: Enqueue (Priority-FIFO Sort)
    Sch->>Inv: Query Current Hardware State
    Sch->>Alloc: Evaluate Admission Check
    alt Insufficient Capacity or Missing GPU
        Alloc-->>Sch: Decision: REJECTED (Reason)
        Sch->>DB: Log Decision & Mark Failed
    else Sufficient Capacity & Valid Resources
        Alloc-->>Sch: Decision: ADMITTED
        Sch->>DB: Log Decision
        Sch->>Alloc: Reserve Application Tracked Allocations
        Sch->>Run: Launch Workload Subprocess
        Run->>DB: Update Status: Running
        Run-->>Sch: Execution Complete (Exit Code 0)
        Sch->>Alloc: Release Application Tracked Allocations
        Sch->>DB: Update Status: Succeeded (Duration, Logs)
    end
```

---

## 6. Installation & Execution Guide

### Windows Installation (PowerShell)

```powershell
# 1. Clone repository
git clone https://github.com/YOUR_USERNAME/clutchergpu.git
cd clutchergpu

# 2. Create and activate virtual environment
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Configure environment variables
Copy-Item .env.example .env

# 5. Run test suite to verify installation
python -m pytest -q

# 6. Launch ClutcherGPU Dashboard
python -m streamlit run app.py
```

### Linux Installation (Bash)

```bash
# 1. Clone repository
git clone https://github.com/YOUR_USERNAME/clutchergpu.git
cd clutchergpu

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Upgrade pip and install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Setup environment file
cp .env.example .env

# 5. Run automated tests
python3 -m pytest -v

# 6. Launch dashboard
python3 -m streamlit run app.py
```

---

## 7. Command Line Diagnostic Tool

To probe hardware without launching the graphical dashboard:

```bash
python scripts/hardware_diagnostics.py
```

Sample output:
```text
=================================================================
  CLUTCHERGPU HARDWARE DIAGNOSTICS & SYSTEM AUDIT TOOL
=================================================================
[+] Execution Topology:   CPU-Only
[+] Processor Arch:       x86_64 (4 Physical Cores)
[+] Logical CPU Cores:    4
[+] Host Memory (Total):  8,192.0 MB
[+] Host Memory (Free):   4,320.0 MB
[+] Host Storage (Free):  42.50 GB of 100.00 GB
[+] Operating System:     Linux 6.1.0
[+] Python Runtime:       3.11.2
[+] GPU Hardware Present: False (Count: 0)
[+] Diagnostic Note:      No compatible NVIDIA GPU / NVML interface detected.
=================================================================
```

---

## 8. Automated Test Suite

Run the full automated test suite with pytest:

```bash
python -m pytest tests/ -v
```

### Test Coverage Summary:
- `tests/test_hardware.py`: Host CPU/RAM verification, CPU-only graceful fallback, mock NVIDIA device parsing.
- `tests/test_scheduler.py`: Priority-FIFO ordering, strict FIFO mode, state transitions, cooperative cancellation tokens.
- `tests/test_allocator.py`: Capacity limits, excessive CPU/RAM rejection, GPU request rejection on CPU hosts, allocation tracking.
- `tests/test_pipeline.py`: Kahn's algorithm DAG ordering, cycle detection, invalid dependency handling, upstream failure propagation.
- `tests/test_database.py`: SQLite schema initialization, job state persistence, telemetry sampling, retention cleanup, alert deduplication.
- `tests/test_security.py`: Unauthorized workload injection prevention, timeout termination enforcement, legitimate script execution.

---

## 9. Mathematical Formulas & Performance Metrics

- **Completed Jobs**:  
  $$\text{Completed Jobs} = \text{Succeeded} + \text{Failed} + \text{Cancelled}$$
- **Failure Rate (%)**:  
  $$\text{Failure Rate} = \begin{cases} \left(\frac{\text{Failed Jobs}}{\text{Completed Jobs}}\right) \times 100 & \text{if Completed Jobs} > 0 \\ 0.0 & \text{otherwise} \end{cases}$$
- **Average Execution Duration**:  
  $$\text{Avg Duration} = \frac{1}{N} \sum_{i=1}^N \text{duration\_sec}_i$$
- **Average Queue Wait Time**:  
  $$\text{Avg Queue Wait} = \frac{1}{N} \sum_{i=1}^N (\text{started\_at}_i - \text{queued\_at}_i)$$

---

## 10. Security Boundaries & Limitations

1. **No Arbitrary Code Submission**: The workload scheduler strictly rejects ad-hoc code submitted through text fields. Only pre-verified built-in workloads in `ALLOWED_WORKLOAD_TYPES` are executed.
2. **Predictive VRAM Reservations**: Application-level VRAM tracking estimates capacity. It cannot prevent external non-supervised OS processes from acquiring CUDA memory.
3. **No OS-Level cgroup Quotas**: Admission decisions gate job execution. They do not enforce Linux cgroup memory limits or Windows Job Object hard limits.
4. **Single-Node Scope**: ClutcherGPU manages local workstation resources; it does not distribute jobs across multiple network cluster nodes.

---

## 11. Project Repository Structure

```text
clutchergpu/
├── app.py                     # Main Streamlit application entrypoint
├── config.py                  # Application configuration & validated parameters
├── requirements.txt           # Python dependency specification
├── pyproject.toml             # Project packaging & pytest configuration
├── README.md                  # Comprehensive technical documentation
├── LICENSE                    # MIT License
├── .gitignore                 # Git ignore rules
├── .env.example               # Environment variables configuration template
├── src/
│   ├── hardware/
│   │   ├── discovery.py       # Unified hardware discovery & topology
│   │   ├── nvidia_monitor.py  # NVML bindings & nvidia-smi fallback
│   │   └── system_monitor.py  # psutil CPU, memory, and volume monitoring
│   ├── scheduler/
│   │   ├── queue.py           # Thread-safe Priority-FIFO queue & concurrency pool
│   │   ├── allocator.py       # Deterministic resource admission engine
│   │   └── policies.py        # Scheduling sorting strategies
│   ├── jobs/
│   │   ├── runner.py          # Guarded subprocess execution engine
│   │   ├── models.py          # Job data models & lifecycle state transitions
│   │   └── cancellation.py    # Process cancellation tokens
│   ├── orchestration/
│   │   ├── pipeline.py        # Multi-stage DAG pipeline executor
│   │   └── dependencies.py    # Topological sort & cycle detection
│   ├── monitoring/
│   │   ├── metrics.py         # Performance analytics & statistics engine
│   │   ├── history.py         # Telemetry sampling & retention pruning
│   │   └── alerts.py          # Threshold alert triggers & deduplication
│   ├── storage/
│   │   └── database.py        # Thread-safe SQLite database manager
│   └── ui/
│       ├── dashboard.py       # 13-section Streamlit engineering interface
│       ├── components.py      # Vector SVG logo, metric cards, particle canvas
│       └── theme.py           # Parrot-green design system styling
├── tests/
│   ├── test_scheduler.py      # Queue & priority ordering test suite
│   ├── test_allocator.py      # Resource admission test suite
│   ├── test_pipeline.py       # DAG validation & failure skipping test suite
│   ├── test_hardware.py       # Hardware sensing & CPU fallback test suite
│   ├── test_database.py       # SQLite persistence & retention test suite
│   └── test_security.py       # Workload allow-list & timeout test suite
├── scripts/
│   └── hardware_diagnostics.py# CLI system probe utility
├── examples/
│   └── sample_job.json        # Example workload definition
└── docs/
    ├── architecture.md        # Deep architectural design specification
    ├── hardware_compatibility.md # GPU & operating system compatibility matrix
    ├── security.md            # Execution safety model & boundary definition
    └── screenshots/           # Application screenshots placeholder
```

---

## 12. License

This project is open-source software licensed under the [MIT License](LICENSE).
Maintainer: [ClutcherGPU Contributors](https://github.com/YOUR_USERNAME)
