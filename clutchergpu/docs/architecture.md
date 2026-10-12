# ClutcherGPU System Architecture & Engineering Specifications

## 1. System Overview

ClutcherGPU is an educational infrastructure platform for local hardware discovery, telemetry sampling, priority workload scheduling, and multi-stage workflow pipeline orchestration. It bridges the gap between raw hardware sensing and application-level compute scheduling without requiring external heavyweight dependencies like Kubernetes, Slurm, or Ray.

```mermaid
graph TD
    UI[Streamlit Dashboard / UI Layer] --> Orchestrator[WorkloadScheduler & Queue]
    UI --> Hardware[HardwareDiscovery Engine]
    UI --> Storage[(SQLite Persistence Layer)]
    
    Hardware --> NVML[NVIDIA NVML & nvidia-smi Fallback]
    Hardware --> SysMonitor[psutil Host System Telemetry]
    
    Orchestrator --> Allocator[Resource Allocation Engine]
    Allocator --> AdmissionCheck[Admission & Headroom Verification]
    AdmissionCheck --> Storage
    
    Orchestrator --> WorkerPool[ThreadPool Concurrency Pool]
    WorkerPool --> SubprocessRunner[Guarded Subprocess JobRunner]
    
    SubprocessRunner --> Diagnostics[Hardware Diagnostics Workload]
    SubprocessRunner --> CPUBench[Prime Arithmetic Benchmark]
    SubprocessRunner --> Preprocess[Data Preprocessing Task]
    SubprocessRunner --> Matrix[Matrix Multiplication Kernel]
    SubprocessRunner --> PyTorch[PyTorch / CUDA Deep Learning Probe]
    
    SubprocessRunner --> Storage
    
    Monitoring[MetricsHistoryCollector] --> Hardware
    Monitoring --> Storage
    Monitoring --> Alerts[AlertEngine & Threshold Triggers]
    Alerts --> Storage
```

---

## 2. Component Deconstruction

### 2.1 Hardware Layer (`src/hardware`)
- **`system_monitor.py`**: Queries host CPU count (logical and physical), utilization percentages, per-core loads, RAM utilization and headroom, disk storage, and OS runtime metadata.
- **`nvidia_monitor.py`**: Interacts with NVIDIA GPUs using official NVML C-bindings via `nvidia-ml-py` (`pynvml`). When NVML is unavailable or uninitialized, falls back gracefully to `nvidia-smi` CLI parsing. Never fabricates values; returns `None` or `'Unsupported'` when sensors cannot be interrogated.
- **`discovery.py`**: Unifies host and accelerator data into an immutable `HardwareInventory` snapshot, designating either **GPU-Accelerated** or **CPU-Only** execution modes.

### 2.2 Storage & Persistence (`src/storage`)
- Thread-safe SQLite engine (`database.py`) with WAL journal mode.
- Houses five primary tables: `jobs`, `metrics_history`, `alerts`, `pipeline_runs`, and `allocation_decisions`.
- Controlled retention pruning prevents unbounded disk growth.

### 2.3 Scheduling & Allocation (`src/scheduler`)
- **`queue.py`**: Thread-safe priority queue sorting jobs primarily by Priority descending (1 to 10), and secondarily by arrival time (`queued_at` ascending).
- **`allocator.py`**: Implements explainable admission control. Verifies requested CPU <= host logical cores, requested RAM <= available memory headroom, and GPU/VRAM prerequisites.
- **`policies.py`**: Supports `Priority-FIFO`, `Strict-FIFO`, and `Resource-Minimal` ordering policies.

### 2.4 Workload Execution (`src/jobs`)
- **`runner.py`**: Executes jobs in guarded OS subprocesses (`sys.executable -u -c ...`).
- Security allow-list prevents arbitrary code injection: only verified workloads (`hardware_diagnostics`, `cpu_benchmark`, `data_preprocessing`, `matrix_multiplication`, `pytorch_demo`, `memory_stress_test`) are permitted.
- Enforces strict process timeouts and exit-code validation.
- **`cancellation.py`**: Provides cooperative `CancellationToken` binding active subprocess PIDs for immediate termination.

### 2.5 Pipeline Orchestration (`src/orchestration`)
- **`dependencies.py`**: Models task prerequisite dependencies in a DAG. Applies Kahn's algorithm for topological sorting and detects cycles via depth-first recursion stack tracking (`CycleDetectedError`).
- **`pipeline.py`**: Coordinates sequential execution of multi-task pipelines. Propagates failures by automatically marking downstream dependent tasks as `SKIPPED`.

### 2.6 Monitoring & Telemetry (`src/monitoring`)
- **`alerts.py`**: Threshold monitoring for high CPU load, RAM exhaustion, GPU core overheating, VRAM exhaustion, and sudden hardware disconnection.
- **`metrics.py`**: Computes mathematical analytics from SQLite records without synthetic numbers.
