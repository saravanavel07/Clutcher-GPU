/**
 * ClutcherGPU Full-Stack Server
 * Bridges React Developer UI with Python Hardware Sensing, Scheduling,
 * SQLite storage, and pytest test execution engine.
 */

import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';
import { exec, execSync, spawn } from 'child_process';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_DIR = path.join(__dirname, 'clutchergpu');

async function createServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json());

  // Serve the zip download directly
  app.get('/download/clutchergpu.zip', (req, res) => {
    const zipPath = path.join(__dirname, 'public', 'clutchergpu.zip');
    if (fs.existsSync(zipPath)) {
      res.download(zipPath, 'clutchergpu.zip');
    } else {
      res.status(404).send('Archive not found');
    }
  });

  // API: Get live hardware discovery
  app.get('/api/hardware', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.hardware.discovery import HardwareDiscovery
inv = HardwareDiscovery().discover()
print(json.dumps(inv.to_dict()))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        const data = JSON.parse(stdout.trim());
        res.json(data);
      } catch (parseErr) {
        res.status(500).json({ error: 'Failed to parse hardware JSON', raw: stdout });
      }
    });
  });

  // API: Get live metrics snapshot
  app.get('/api/metrics', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.monitoring.history import MetricsHistoryCollector
from src.storage.database import DatabaseManager
db = DatabaseManager('clutchergpu.db')
collector = MetricsHistoryCollector(db)
sample = collector.sample_and_store()
history = db.get_recent_metrics(limit=30)
print(json.dumps({"current": sample, "history": history}))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        const data = JSON.parse(stdout.trim());
        res.json(data);
      } catch (parseErr) {
        res.status(500).json({ error: 'Failed to parse metrics JSON', raw: stdout });
      }
    });
  });

  // API: List jobs from SQLite
  app.get('/api/jobs', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.storage.database import DatabaseManager
db = DatabaseManager('clutchergpu.db')
jobs = db.list_jobs(limit=100)
print(json.dumps(jobs))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        res.json(JSON.parse(stdout.trim()));
      } catch (e) {
        res.status(500).json({ error: 'Failed parsing jobs' });
      }
    });
  });

  // In-memory tracking of active CPU compute worker
  let activeCpuProcess: any = null;
  let activeCpuMeta: any = {
    isActive: false,
    mode: 'idle',
    cores: 1,
    startTime: 0,
    duration: 5,
    lastResult: null,
    recentLog: '',
  };

  // API: Start active CPU compute workload
  app.post('/api/cpu/work', async (req, res) => {
    const { mode = 'matrix', cores = 2, duration = 10 } = req.body;

    if (activeCpuProcess) {
      try {
        activeCpuProcess.kill();
      } catch (e) {}
      activeCpuProcess = null;
    }

    const workerScript = path.join(REPO_DIR, 'scripts', 'cpu_worker.py');
    const proc = spawn('python3', [workerScript, '--mode', mode, '--cores', String(cores), '--duration', String(duration)], {
      cwd: REPO_DIR,
    });

    activeCpuMeta = {
      isActive: true,
      mode,
      cores,
      startTime: Date.now(),
      duration,
      lastResult: null,
      recentLog: `Engaged ${cores} cores on ${mode} compute for ${duration}s...`,
    };

    proc.stdout.on('data', (chunk: Buffer) => {
      const text = chunk.toString();
      activeCpuMeta.recentLog = text.trim();
    });

    proc.stderr.on('data', (chunk: Buffer) => {
      activeCpuMeta.recentLog += `\n${chunk.toString().trim()}`;
    });

    proc.on('close', (code: number) => {
      activeCpuMeta.isActive = false;
      activeCpuMeta.lastResult = {
        mode: activeCpuMeta.mode,
        cores: activeCpuMeta.cores,
        duration: (Date.now() - activeCpuMeta.startTime) / 1000,
        exitCode: code,
        completedAt: new Date().toISOString(),
        details: activeCpuMeta.recentLog,
      };
      activeCpuProcess = null;
    });

    activeCpuProcess = proc;
    res.json({ status: 'engaged', mode, cores, duration });
  });

  // API: Get active CPU compute status
  app.get('/api/cpu/status', (req, res) => {
    const pyScript = `
import sys, json, psutil
sys.path.insert(0, '${REPO_DIR}')
cpu_pct = psutil.cpu_percent(interval=None)
per_core = psutil.cpu_percent(interval=None, percpu=True)
print(json.dumps({"cpu_pct": cpu_pct, "per_core": per_core}))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout) => {
      let telemetry = { cpu_pct: 0, per_core: [] };
      if (!err && stdout) {
        try {
          telemetry = JSON.parse(stdout.trim());
        } catch (e) {}
      }

      res.json({
        isActive: activeCpuMeta.isActive,
        mode: activeCpuMeta.mode,
        cores: activeCpuMeta.cores,
        elapsedSec: activeCpuMeta.isActive ? Math.round((Date.now() - activeCpuMeta.startTime) / 1000) : 0,
        targetDuration: activeCpuMeta.duration,
        recentLog: activeCpuMeta.recentLog,
        lastResult: activeCpuMeta.lastResult,
        currentCpuPct: telemetry.cpu_pct,
        perCorePct: telemetry.per_core,
      });
    });
  });

  // API: Stop active CPU compute workload
  app.post('/api/cpu/stop', (req, res) => {
    if (activeCpuProcess) {
      try {
        activeCpuProcess.kill();
      } catch (e) {}
      activeCpuProcess = null;
      activeCpuMeta.isActive = false;
    }
    res.json({ status: 'halted' });
  });

  // API: Submit a workload with real execution
  app.post('/api/jobs/submit', (req, res) => {
    const { name, workload_type, priority, requested_cpu, requested_ram_mb, requires_gpu } = req.body;
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.storage.database import DatabaseManager
from src.scheduler.queue import WorkloadScheduler
from src.jobs.models import Job
from src.jobs.runner import JobRunner

db = DatabaseManager('clutchergpu.db')
scheduler = WorkloadScheduler(db)
job = Job(
    name='${name || 'Manual Workload'}',
    workload_type='${workload_type || 'cpu_benchmark'}',
    priority=${priority || 5},
    requested_cpu=${requested_cpu || 1.0},
    requested_ram_mb=${requested_ram_mb || 512.0},
    requires_gpu=${requires_gpu ? 'True' : 'False'}
)
scheduler.submit_job(job)
completed = JobRunner.run_job(job)
db.update_job_status(job.job_id, completed.to_dict())
print(json.dumps(completed.to_dict()))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        res.json(JSON.parse(stdout.trim()));
      } catch (e) {
        res.status(500).json({ error: 'Job submit error', raw: stdout });
      }
    });
  });

  // API: Run pipeline
  app.post('/api/pipeline/run', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.storage.database import DatabaseManager
from src.orchestration.pipeline import Pipeline
db = DatabaseManager('clutchergpu.db')
p = Pipeline.create_sample_pipeline()
rep = p.run(db=db)
print(rep.to_json())
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        res.json(JSON.parse(stdout.trim()));
      } catch (e) {
        res.status(500).json({ error: 'Pipeline error', raw: stdout });
      }
    });
  });

  // API: Run pytest test suite live
  app.get('/api/tests/run', (req, res) => {
    exec(`PYTHONPATH=. python3 -m pytest tests/ -v -c /dev/null -o cache_dir=/tmp/.pytest_cache`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      res.json({
        exitCode: err ? err.code : 0,
        output: (stdout || '') + (stderr || ''),
        passed: !err,
      });
    });
  });

  // API: Get alerts
  app.get('/api/alerts', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.storage.database import DatabaseManager
db = DatabaseManager('clutchergpu.db')
alerts = db.list_alerts(limit=50)
print(json.dumps(alerts))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        res.json(JSON.parse(stdout.trim()));
      } catch (e) {
        res.status(500).json({ error: 'Alerts error' });
      }
    });
  });

  // API: Get performance analytics
  app.get('/api/analytics', (req, res) => {
    const pyScript = `
import sys, json
sys.path.insert(0, '${REPO_DIR}')
from src.storage.database import DatabaseManager
from src.monitoring.metrics import calculate_analytics
db = DatabaseManager('clutchergpu.db')
an = calculate_analytics(db)
print(json.dumps(an.to_dict()))
`;
    exec(`python3 -c "${pyScript.replace(/"/g, '\\"')}"`, { cwd: REPO_DIR }, (err, stdout, stderr) => {
      if (err) {
        return res.status(500).json({ error: stderr || err.message });
      }
      try {
        res.json(JSON.parse(stdout.trim()));
      } catch (e) {
        res.status(500).json({ error: 'Analytics error' });
      }
    });
  });

  // Attach Vite middleware in development
  const { createServer: createViteServer } = await import('vite');
  const vite = await createViteServer({
    server: { middlewareMode: true },
    appType: 'spa',
  });
  app.use(vite.middlewares);

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`ClutcherGPU server listening on http://0.0.0.0:${PORT}`);
  });
}

createServer().catch((err) => {
  console.error('Failed to start ClutcherGPU server:', err);
  process.exit(1);
});
