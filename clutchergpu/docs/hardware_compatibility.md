# ClutcherGPU Hardware Compatibility & Platform Matrix

## 1. Supported Operating Systems

| Operating System | Support Status | Telemetry Mechanisms | Notes |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | Full Support | `psutil`, NVML via `nvidia-ml-py`, `nvidia-smi.exe` | Requires PowerShell 5.1+ or 7+ |
| **Windows Server 2019/2022** | Full Support | `psutil`, NVML, `nvidia-smi` | Enterprise drivers tested |
| **Linux (Ubuntu / Debian / RHEL)** | Full Support | `psutil`, NVML, `nvidia-smi` | glibc 2.31+, Linux kernel 5.4+ |
| **macOS (Apple Silicon / Intel)** | CPU-Only | `psutil` | Apple Metal GPUs unsupported by NVML; operates in CPU-only mode |

---

## 2. NVIDIA GPU Acceleration Matrix

ClutcherGPU leverages NVIDIA Management Library (NVML) bindings through `nvidia-ml-py`.

| Architecture | Example GPUs | NVML Support | nvidia-smi Fallback | Compute Workloads |
| :--- | :--- | :--- | :--- | :--- |
| **Blackwell** | B200, B100 | Full | Supported | Supported |
| **Ada Lovelace** | RTX 4090, 4080, L40S | Full | Supported | Supported |
| **Hopper** | H100, H200, H800 | Full | Supported | Supported |
| **Ampere** | RTX 3090, 3080, A100 | Full | Supported | Supported |
| **Turing** | RTX 2080, T4, GTX 1660 | Full | Supported | Supported |
| **Volta** | V100, Titan V | Full | Supported | Supported |
| **Pascal** | GTX 1080 Ti, P100 | Full | Supported | Supported |

### Metric Support Breakdown
- **Core Utilization (%)**: Supported on Pascal and newer.
- **VRAM Total / Used / Free (MB)**: Supported across all architectures.
- **GPU Temperature (°C)**: Supported on all consumer and datacenter cards.
- **Power Draw (W)**: Supported on desktop and datacenter boards. Some mobile laptop GPUs restrict power telemetry reporting.
- **Fan Speed (%)**: Supported on desktop boards with PWM fan controllers. Passively cooled datacenter boards report `Unsupported`.

---

## 3. CPU-Only Mode

When physical NVIDIA hardware is absent or when running inside CPU-only virtual environments:
1. ClutcherGPU detects the absence within 50 milliseconds during startup.
2. The UI switches dynamically to **CPU-Only Mode**.
3. All CPU monitoring, memory inspection, priority job queuing, and DAG pipeline orchestration remain 100% operational.
4. Jobs requiring dedicated GPU acceleration are safely rejected during admission with transparent explanations.
5. Unsupported GPU sensor metrics are reported as `Unavailable` instead of synthetic zeros.
