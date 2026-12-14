<div align="center">
  <img src="assets/clutchergpu-logo.svg" alt="Original ClutcherGPU GPU logo" width="210" />

  <br/>

  <img src="assets/clutchergpu-motion.svg" alt="Animated ClutcherGPU hardware and workload orchestration illustration" width="900" />

  # ClutcherGPU

  **Monitor hardware. Schedule workloads. Optimize resources.**

  A single-machine hardware monitoring and workload orchestration platform, with a Python engine and a live React dashboard.

  <p>
    <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" />
    <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=111827" />
    <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white" />
    <img alt="Vite" src="https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white" />
    <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-8BFF45" />
  </p>

  <p><a href="#get-started">Get started</a> · <a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#limitations">Limitations</a></p>
</div>

---

## Overview

ClutcherGPU brings local hardware visibility and workload management into one engineering dashboard. It discovers host CPU, memory, disk, and supported NVIDIA GPU resources; samples system telemetry; checks workload resource requests; and records jobs, alerts, and metrics in SQLite.

The repository contains two ways to work with the project:

- **Full-stack dashboard:** a React and TypeScript interface served by an Express/ Vite development server, connected to the Python engine through local API routes.
- **Python dashboard:** a Streamlit application in `clutchergpu/` for running the Python platform directly.

ClutcherGPU is designed for **single-node** development, inspection, and workload experiments. NVIDIA telemetry is hardware- and driver-dependent; CPU monitoring and the CPU-only operating mode remain useful without a supported GPU.

## Features

- **Hardware discovery and monitoring** — CPU topology, logical and physical cores, memory, disk, and NVIDIA GPU information where supported.
- **Live telemetry dashboard** — system metrics, history, alerts, job records, and performance analytics.
- **CPU compute lab** — launch bounded matrix, prime, Mandelbrot, and stress workloads and observe CPU activity while they run.
- **Workload submission and scheduling** — submit supported workload types with resource requests and priority; admission checks evaluate requested CPU, RAM, and GPU availability.
- **Pipeline orchestration** — run a multi-stage workload pipeline with dependency ordering and stage results.
- **Persistent local history** — SQLite stores workload records, telemetry, alerts, and scheduling information.
- **CPU-only fallback** — the application does not require NVIDIA hardware for its system monitoring and CPU workflows.
- **Animated interface details** — subtle moving dashboard particles and this README’s animated hardware illustration.

## Technology stack

<div align="center">

  <table>
    <tr>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=python" width="68" alt="Python"/><br/><sub><b>Python</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=react" width="68" alt="React"/><br/><sub><b>React</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=ts" width="68" alt="TypeScript"/><br/><sub><b>TypeScript</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=vite" width="68" alt="Vite"/><br/><sub><b>Vite</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=nodejs" width="68" alt="Node.js"/><br/><sub><b>Node.js</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=express" width="68" alt="Express"/><br/><sub><b>Express</b></sub>
      </td>
    </tr>
    <tr>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=sqlite" width="68" alt="SQLite"/><br/><sub><b>SQLite</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=tailwind" width="68" alt="Tailwind CSS"/><br/><sub><b>Tailwind</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=streamlit" width="68" alt="Streamlit"/><br/><sub><b>Streamlit</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=nvidia" width="68" alt="NVIDIA"/><br/><sub><b>NVML</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=github" width="68" alt="GitHub"/><br/><sub><b>GitHub</b></sub>
      </td>
      <td align="center" width="112">
        <img src="https://skillicons.dev/icons?i=bash" width="68" alt="Shell"/><br/><sub><b>Shell</b></sub>
      </td>
    </tr>
  </table>

</div>

## Get started

### Prerequisites

- Node.js and npm
- Python 3.10 or later
- For NVIDIA GPU telemetry: a compatible NVIDIA GPU, installed driver, and NVML support. GPU support is optional.

### Run the full-stack dashboard

From the repository root:

```bash
git clone https://github.com/saravanavel07/Clutcher-GPU.git
cd Clutcher-GPU

# Install the web application dependencies
npm install

# Install the Python engine dependencies
python -m pip install -r clutchergpu/requirements.txt

# Start the dashboard and local API server
npm run dev
```

Open **http://localhost:3000** in your browser. The server invokes `python3` for Python engine operations; if your system uses a different Python executable name, update the Python command in `server.ts` for your environment.

### Run the Python Streamlit dashboard

```bash
cd clutchergpu
python -m venv .venv

# Activate the virtual environment, then install dependencies
python -m pip install -r requirements.txt

# Launch the Python dashboard
python -m streamlit run app.py
```

Activation examples:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

### Run checks and tests

From the repository root:

```bash
npm run lint
npm run build
```

Run the Python tests from the Python project directory:

```bash
cd clutchergpu
python -m pytest tests/ -v
```

## Architecture

```mermaid
flowchart LR
    Browser[React + TypeScript dashboard] -->|HTTP / JSON| Server[Express + Vite server]
    Server -->|Local Python processes| Engine[Python hardware and workload engine]
    Engine --> Discovery[Hardware discovery and telemetry]
    Engine --> Scheduler[Admission checks and workload scheduler]
    Engine --> Pipeline[Pipeline orchestration]
    Engine --> Store[(SQLite history)]
    Discovery --> CPU[CPU / memory / disk]
    Discovery --> GPU[Optional NVIDIA NVML telemetry]
```

The web app is at the repository root (`src/`); the Python engine and Streamlit app live in `clutchergpu/`. The Express server exposes local endpoints for hardware, metrics, jobs, CPU workloads, pipeline runs, tests, alerts, and analytics.

## Project layout

```text
.
├── src/                      # React + TypeScript dashboard
├── server.ts                 # Express API and Vite development server
├── package.json              # Web dependencies and scripts
├── assets/
│   └── clutchergpu-motion.svg# Animated README illustration
└── clutchergpu/              # Python engine and Streamlit application
    ├── app.py
    ├── requirements.txt
    ├── pyproject.toml
    ├── src/
    │   ├── hardware/          # Hardware discovery and monitoring
    │   ├── jobs/              # Workload models and execution
    │   ├── monitoring/        # Metrics and alerts
    │   ├── orchestration/     # Pipeline execution
    │   ├── scheduler/         # Queue and resource admission
    │   └── storage/           # SQLite persistence
    ├── scripts/               # Worker and diagnostic scripts
    └── tests/                  # Python test suite
```

## API overview

The full-stack dashboard uses the local Express server’s endpoints, including:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/hardware` | Discover host hardware |
| `GET` | `/api/metrics` | Sample current metrics and return recent history |
| `GET` | `/api/jobs` | List stored workloads |
| `POST` | `/api/jobs/submit` | Submit a supported workload |
| `POST` | `/api/cpu/work` | Start a CPU compute workload |
| `GET` | `/api/cpu/status` | Read CPU worker and telemetry status |
| `POST` | `/api/cpu/stop` | Stop the active CPU worker |
| `POST` | `/api/pipeline/run` | Run the sample pipeline |
| `GET` | `/api/alerts` | List stored alerts |
| `GET` | `/api/analytics` | Read workload analytics |
| `GET` | `/api/tests/run` | Run the Python pytest suite |

These are local application endpoints, not a hosted service API.

## Limitations

- **Single-node scope:** this project manages the machine on which it is running; it is not a distributed cluster scheduler.
- **GPU-specific features require supported NVIDIA hardware and drivers.** Without them, the engine uses CPU-only operation.
- **Resource admission is not an operating-system isolation boundary.** It does not impose hard cgroup or Windows Job Object quotas.
- **GPU memory availability can change outside the application** when other processes use the device.
- **Run only on systems you control.** The server starts local Python workloads and should not be exposed publicly without appropriate authentication, validation, and deployment hardening.

## Contributing

Issues and pull requests are welcome. For changes to the Python engine, please run its pytest suite; for dashboard changes, run the TypeScript check and production build before submitting a pull request.

## License

This project is distributed under the MIT License. See [`clutchergpu/LICENSE`](clutchergpu/LICENSE).

---

<div align="center">
  <sub>Built for visibility into the hardware and workloads running on your own machine.</sub>
</div>
