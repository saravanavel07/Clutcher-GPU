# ClutcherGPU Security & Boundary Model

## 1. Workload Execution Security Boundary

Executing arbitrary Python or shell code submitted via open web forms introduces severe security vulnerabilities (Remote Code Execution, host privilege escalation, data destruction).

### Allow-List Policy
ClutcherGPU strictly enforces an execution allow-list:
- Only workloads defined in `ALLOWED_WORKLOAD_TYPES` (`config.py`) are accepted.
- Workloads are executed in separate OS processes using `subprocess.Popen` with verified entry scripts.
- Any attempt to submit an unverified workload type results in immediate admission failure with exit code 1.

```python
ALLOWED_WORKLOAD_TYPES = {
    "hardware_diagnostics",
    "cpu_benchmark",
    "data_preprocessing",
    "matrix_multiplication",
    "pytorch_demo",
    "memory_stress_test",
}
```

---

## 2. Resource Admission Guardrails

### 2.1 CPU & Memory Quotas
- Jobs are checked against host logical core counts and available RAM before dispatch.
- Over-committed requests are blocked during admission.
- Note: Application-level admission checks act as scheduling gates; they do not enforce Linux cgroup memory ceilings or Windows Job Object hard memory quotas.

### 2.2 VRAM Estimates
- VRAM reservations are application-level tracking abstractions.
- Third-party host processes (e.g. game engines, 3D renderers, other ML jobs) can allocate VRAM outside ClutcherGPU's supervision.

---

## 3. Data Storage & Credentials
- All data is stored locally in an embedded SQLite database (`clutchergpu.db`).
- No external cloud credentials, telemetry trackers, or secrets are transmitted or stored.
- Database queries utilize parameterized statements (`:param_name` or `?`) to prevent SQL injection vulnerabilities.
- Metrics data is subject to configurable time-based retention pruning to eliminate disk exhaustion risks.
