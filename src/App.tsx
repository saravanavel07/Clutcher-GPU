/**
 * ClutcherGPU — Main Engineering Interface
 * Tagline: Monitor Hardware. Schedule Workloads. Optimize Resources.
 * 
 * Mixed Metallic Dark Blue + High-Voltage Parrot Green Interface.
 * Real Hardware Discovery, Active Multi-Core CPU Compute Engine & Stress Lab,
 * Explainable Scheduling Queue, and SQLite Persistence.
 */

import React, { useState, useEffect, useRef } from 'react';
import {
  Cpu,
  Layers,
  Activity,
  Terminal,
  Clock,
  ShieldCheck,
  AlertTriangle,
  Settings,
  HelpCircle,
  Play,
  RotateCw,
  Download,
  CheckCircle2,
  XCircle,
  Server,
  Zap,
  BarChart3,
  HardDrive,
  Flame,
  Gauge,
  Square,
  Sparkles,
  Info
} from 'lucide-react';

// Precision Hybrid Palette: Mixed Metallic Dark Blue & High-Voltage Parrot Green
const PALETTE = {
  primary: '#8BFF45',          // Electric Parrot Green
  secondary: '#B4FF83',        // Soft Lime Green
  metalBlue: '#3B82F6',        // Electric Cobalt Blue
  metalCyan: '#38BDF8',        // Metallic Ice Cyan
  metalNavy: '#1E3A8A',        // Deep Industrial Navy
  background: '#080D1A',       // Deep Dark Metallic Blue Base
  sidebar: '#0C1424',          // Brushed Dark Metallic Blue Sidebar
  cards: '#101B2C',            // Titanium Slate Surface
  cardsHover: '#15243B',       // Elevated Metallic Card Hover
  borders: '#1D2F4B',          // Cold Metallic Steel Border
  bordersActive: '#38BDF8',    // Active Metallic Cyan Accent Border
  text: '#EDF4FC',             // Pure Metallic Crisp White
  muted: '#8CA2BC',            // Metallic Slate Gray
  danger: '#FF5555',           // Alert Red
  warning: '#FFAA00',          // Warning Amber
};

export default function App() {
  const [activeTab, setActiveTab] = useState('Overview');
  const [hardware, setHardware] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [testOutput, setTestOutput] = useState<any>(null);
  const [runningTests, setRunningTests] = useState(false);
  const [particlesEnabled, setParticlesEnabled] = useState(true);
  const [pipelineRunning, setPipelineRunning] = useState(false);
  const [pipelineReport, setPipelineReport] = useState<any>(null);

  // Active CPU Compute Engine State
  const [cpuWorkState, setCpuWorkState] = useState<any>({
    isActive: false,
    mode: 'matrix',
    cores: 2,
    elapsedSec: 0,
    targetDuration: 10,
    recentLog: '',
    lastResult: null,
    currentCpuPct: 0,
    perCorePct: [],
  });

  const [cpuWorkConfig, setCpuWorkConfig] = useState({
    mode: 'matrix',
    cores: 2,
    duration: 10,
  });

  // Poll active CPU state
  const pollCpuStatus = async () => {
    try {
      const res = await fetch('/api/cpu/status');
      if (res.ok) {
        const data = await res.json();
        setCpuWorkState(data);
      }
    } catch (e) {}
  };

  const handleStartCpuWork = async (mode?: string, cores?: number, duration?: number) => {
    const payload = {
      mode: mode || cpuWorkConfig.mode,
      cores: cores || cpuWorkConfig.cores || (hardware?.logical_cores || 2),
      duration: duration || cpuWorkConfig.duration,
    };
    try {
      await fetch('/api/cpu/work', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      await pollCpuStatus();
      await fetchData();
    } catch (e) {
      console.error('CPU compute start error:', e);
    }
  };

  const handleStopCpuWork = async () => {
    try {
      await fetch('/api/cpu/stop', { method: 'POST' });
      await pollCpuStatus();
      await fetchData();
    } catch (e) {
      console.error('CPU compute stop error:', e);
    }
  };

  // Job Submission Form State
  const [jobForm, setJobForm] = useState({
    name: 'Dense Matrix Multiplication',
    workload_type: 'matrix_multiplication',
    priority: 5,
    requested_cpu: 1.0,
    requested_ram_mb: 512.0,
    requires_gpu: false,
    timeout_sec: 120,
  });
  const [jobSubmitResult, setJobSubmitResult] = useState<any>(null);

  // Fetch initial telemetry
  const fetchData = async () => {
    try {
      const [hwRes, metRes, jobsRes, alertsRes, anRes] = await Promise.all([
        fetch('/api/hardware').then((r) => (r.ok ? r.json() : null)),
        fetch('/api/metrics').then((r) => (r.ok ? r.json() : null)),
        fetch('/api/jobs').then((r) => (r.ok ? r.json() : [])),
        fetch('/api/alerts').then((r) => (r.ok ? r.json() : [])),
        fetch('/api/analytics').then((r) => (r.ok ? r.json() : null)),
      ]);
      if (hwRes) {
        setHardware(hwRes);
        if (hwRes.logical_cores && cpuWorkConfig.cores === 2) {
          setCpuWorkConfig((prev) => ({ ...prev, cores: hwRes.logical_cores }));
        }
      }
      if (metRes) setMetrics(metRes);
      if (jobsRes) setJobs(jobsRes);
      if (alertsRes) setAlerts(alertsRes);
      if (anRes) setAnalytics(anRes);
    } catch (e) {
      console.error('Telemetry fetch error:', e);
    }
  };

  useEffect(() => {
    fetchData();
    pollCpuStatus();
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    // When CPU is actively computing, poll at higher frequency for instant UI responsiveness
    const cpuInterval = setInterval(pollCpuStatus, cpuWorkState.isActive ? 600 : 2500);
    return () => clearInterval(cpuInterval);
  }, [cpuWorkState.isActive]);

  // Submit Workload
  const handleSubmitJob = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setJobSubmitResult(null);
    try {
      const res = await fetch('/api/jobs/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(jobForm),
      });
      if (res.ok) {
        const data = await res.json();
        setJobSubmitResult(data);
        await fetchData();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  // Run Multi-Stage Pipeline
  const handleRunPipeline = async () => {
    setPipelineRunning(true);
    try {
      const res = await fetch('/api/pipeline/run', { method: 'POST' });
      if (res.ok) {
        const rep = await res.json();
        setPipelineReport(rep);
        await fetchData();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setPipelineRunning(false);
    }
  };

  // Run Automated Pytest Suite
  const handleRunTests = async () => {
    setRunningTests(true);
    try {
      const res = await fetch('/api/tests/run');
      if (res.ok) {
        const out = await res.json();
        setTestOutput(out);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setRunningTests(false);
    }
  };

  // Subtle Particle Background: Mixed Metallic Dark Blue & Parrot Green
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  useEffect(() => {
    if (!particlesEnabled) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };
    window.addEventListener('resize', handleResize);

    const count = Math.min(42, Math.floor(width / 32));
    const nodes: any[] = [];
    const colorChoices = [PALETTE.primary, PALETTE.secondary, PALETTE.metalCyan, PALETTE.metalBlue];
    for (let i = 0; i < count; i++) {
      nodes.push({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.45,
        vy: (Math.random() - 0.5) * 0.45,
        size: Math.random() > 0.75 ? 2.5 : 1.5,
        color: colorChoices[i % colorChoices.length],
      });
    }

    let animId: number;
    const draw = () => {
      ctx.clearRect(0, 0, width, height);

      // Connect near neighbors with metallic dual gradient lines
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 115) {
            const alpha = (1 - dist / 115) * 0.18;
            ctx.beginPath();
            ctx.strokeStyle = i % 2 === 0 ? `rgba(139, 255, 69, ${alpha})` : `rgba(56, 189, 248, ${alpha})`;
            ctx.lineWidth = 0.75;
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.stroke();
          }
        }
      }

      // Draw particle nodes
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        ctx.fillStyle = n.color;
        ctx.fillRect(n.x - n.size / 2, n.y - n.size / 2, n.size, n.size);
        n.x += n.vx;
        n.y += n.vy;
        if (n.x < 0) n.x = width;
        if (n.x > width) n.x = 0;
        if (n.y < 0) n.y = height;
        if (n.y > height) n.y = 0;
      }
      animId = requestAnimationFrame(draw);
    };
    draw();

    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animId);
    };
  }, [particlesEnabled]);

  const navItems = [
    { id: 'Overview', label: '1. Overview', icon: Activity },
    { id: 'Hardware Inventory', label: '2. Hardware Inventory', icon: Server },
    { id: 'GPU Monitor', label: '3. GPU Monitor', icon: Zap },
    { id: 'CPU and System Monitor', label: '4. CPU & System Monitor', icon: Cpu },
    { id: 'Workload Scheduler', label: '5. Workload Scheduler', icon: Play },
    { id: 'Job Queue', label: '6. Job Queue', icon: Clock },
    { id: 'Resource Allocation', label: '7. Resource Allocation', icon: Layers },
    { id: 'Pipeline Orchestration', label: '8. Pipeline Orchestration', icon: Terminal },
    { id: 'Execution History', label: '9. Execution History', icon: HardDrive },
    { id: 'Performance Analytics', label: '10. Performance Analytics', icon: BarChart3 },
    { id: 'Alerts and Diagnostics', label: '11. Alerts & Diagnostics', icon: AlertTriangle },
    { id: 'Configuration', label: '12. Configuration', icon: Settings },
    { id: 'About and Documentation', label: '13. About & Documentation', icon: HelpCircle },
  ];

  return (
    <div
      style={{
        backgroundColor: PALETTE.background,
        color: PALETTE.text,
        minHeight: '100vh',
        fontFamily:
          '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
      }}
      className="flex flex-col md:flex-row relative overflow-hidden"
    >
      {/* Background Particles Canvas */}
      {particlesEnabled && (
        <canvas
          ref={canvasRef}
          className="fixed top-0 left-0 w-full h-full pointer-events-none"
          style={{ opacity: 0.5, zIndex: 0 }}
        />
      )}

      {/* Sidebar Navigation */}
      <aside
        style={{
          backgroundColor: PALETTE.sidebar,
          borderColor: PALETTE.borders,
        }}
        className="w-full md:w-64 border-r flex-shrink-0 flex flex-col z-10"
      >
        {/* Brand Header */}
        <div className="p-4 border-b" style={{ borderColor: PALETTE.borders }}>
          <div className="flex items-center gap-3">
            <svg
              width="40"
              height="40"
              viewBox="0 0 100 100"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
            >
              <defs>
                <linearGradient id="metalGreenGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#8BFF45" />
                  <stop offset="45%" stopColor="#38BDF8" />
                  <stop offset="100%" stopColor="#1E3A8A" />
                </linearGradient>
                <linearGradient id="metalCoreSurface" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#15243B" />
                  <stop offset="100%" stopColor="#080D1A" />
                </linearGradient>
              </defs>
              {/* Outer Die Frame with metallic dual gradient */}
              <rect
                x="15"
                y="15"
                width="70"
                height="70"
                rx="8"
                fill={PALETTE.cards}
                stroke="url(#metalGreenGradient)"
                strokeWidth="2.5"
              />
              {/* Inner Silicon Core in dark metallic blue */}
              <rect
                x="32"
                y="32"
                width="36"
                height="36"
                rx="4"
                fill="url(#metalCoreSurface)"
                stroke={PALETTE.metalCyan}
                strokeWidth="1.5"
              />
              {/* Compute Cores: Mixed 2 Parrot Green + 2 Metallic Ice Blue */}
              <rect x="38" y="38" width="10" height="10" rx="1.5" fill={PALETTE.primary} />
              <rect x="52" y="38" width="10" height="10" rx="1.5" fill={PALETTE.metalCyan} />
              <rect x="38" y="52" width="10" height="10" rx="1.5" fill={PALETTE.metalCyan} />
              <rect x="52" y="52" width="10" height="10" rx="1.5" fill={PALETTE.primary} />
              {/* Top Pin Traces: Alternating parrot green & metallic blue */}
              <line x1="28" y1="5" x2="28" y2="15" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="42" y1="5" x2="42" y2="15" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="58" y1="5" x2="58" y2="15" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="72" y1="5" x2="72" y2="15" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              {/* Bottom Pin Traces */}
              <line x1="28" y1="85" x2="28" y2="95" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="42" y1="85" x2="42" y2="95" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="58" y1="85" x2="58" y2="95" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="72" y1="85" x2="72" y2="95" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              {/* Left & Right Bus Traces */}
              <line x1="5" y1="35" x2="15" y2="35" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="5" y1="50" x2="15" y2="50" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="5" y1="65" x2="15" y2="65" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="85" y1="35" x2="95" y2="35" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="85" y1="50" x2="95" y2="50" stroke={PALETTE.primary} strokeWidth="2.5" strokeLinecap="round" />
              <line x1="85" y1="65" x2="95" y2="65" stroke={PALETTE.metalCyan} strokeWidth="2.5" strokeLinecap="round" />
            </svg>
            <div>
              <div className="font-bold text-base leading-tight tracking-tight text-white">
                Clutcher<span style={{ color: PALETTE.primary }}>GPU</span>
              </div>
              <div className="text-[10px] font-mono tracking-wider uppercase text-cyan-400">
                Hardware Platform
              </div>
            </div>
          </div>
          <div style={{ color: PALETTE.muted }} className="text-[11px] italic mt-2.5 leading-tight">
            Monitor Hardware. Schedule Workloads. Optimize Resources.
          </div>
        </div>

        {/* Navigation List */}
        <nav className="p-2 space-y-1 overflow-y-auto flex-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                style={{
                  backgroundColor: isActive ? 'rgba(139, 255, 69, 0.12)' : 'transparent',
                  color: isActive ? PALETTE.primary : PALETTE.text,
                  borderLeft: isActive ? `3px solid ${PALETTE.primary}` : '3px solid transparent',
                }}
                className="w-full text-left px-3 py-2 text-xs font-medium rounded flex items-center gap-2.5 transition-colors hover:bg-[rgba(56,189,248,0.08)]"
              >
                <Icon size={14} style={{ color: isActive ? PALETTE.primary : PALETTE.muted }} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Footer Status Pill & Download */}
        <div className="p-3 border-t" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.cards }}>
          <div className="flex items-center justify-between text-[11px] mb-2 font-mono">
            <span style={{ color: PALETTE.muted }}>TOPOLOGY:</span>
            <span
              className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider"
              style={{
                backgroundColor: hardware?.gpu_detected ? 'rgba(139, 255, 69, 0.15)' : 'rgba(56, 189, 248, 0.15)',
                color: hardware?.gpu_detected ? PALETTE.primary : PALETTE.metalCyan,
                border: `1px solid ${hardware?.gpu_detected ? PALETTE.primary : PALETTE.metalCyan}`,
              }}
            >
              {hardware?.execution_mode || 'CPU-Only'}
            </span>
          </div>

          <a
            href="/download/clutchergpu.zip"
            download="clutchergpu.zip"
            style={{
              backgroundColor: PALETTE.primary,
              color: PALETTE.background,
            }}
            className="w-full py-1.5 px-3 rounded text-xs font-bold flex items-center justify-center gap-1.5 transition hover:brightness-110 shadow-sm"
          >
            <Download size={13} />
            <span>Download Repo (ZIP)</span>
          </a>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 p-4 md:p-6 overflow-y-auto z-10 max-w-7xl mx-auto w-full">
        {/* Global Header Bar */}
        <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between pb-4 mb-5 border-b gap-3" style={{ borderColor: PALETTE.borders }}>
          <div>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <span>{activeTab}</span>
              <span
                className="text-[11px] px-2.5 py-0.5 rounded font-mono font-medium flex items-center gap-1.5"
                style={{
                  backgroundColor: 'rgba(56, 189, 248, 0.1)',
                  border: `1px solid ${PALETTE.borders}`,
                  color: PALETTE.metalCyan,
                }}
              >
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse"></span>
                Hardware Engine Active
              </span>
            </h1>
            <p className="text-xs mt-1" style={{ color: PALETTE.muted }}>
              Production Python-based hardware telemetry, active CPU compute saturation, and priority workload orchestration.
            </p>
          </div>

          {/* Quick CPU Action Dock & Controls */}
          <div className="flex flex-wrap items-center gap-2">
            {cpuWorkState.isActive ? (
              <div
                className="px-3 py-1.5 rounded border flex items-center gap-2 text-xs font-mono font-bold computing-pulse"
                style={{
                  backgroundColor: 'rgba(139, 255, 69, 0.15)',
                  borderColor: PALETTE.primary,
                  color: PALETTE.primary,
                }}
              >
                <Flame size={14} className="animate-bounce" />
                <span>CPU ENGAGED ({cpuWorkState.currentCpuPct}%)</span>
                <button
                  onClick={handleStopCpuWork}
                  className="px-2 py-0.5 rounded bg-red-600/80 text-white hover:bg-red-600 transition text-[10px]"
                >
                  HALT
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => handleStartCpuWork('matrix', undefined, 10)}
                  style={{
                    backgroundColor: 'rgba(56, 189, 248, 0.12)',
                    borderColor: PALETTE.metalCyan,
                    color: PALETTE.metalCyan,
                  }}
                  className="px-2.5 py-1.5 border rounded text-xs font-semibold flex items-center gap-1 hover:bg-[rgba(56,189,248,0.2)] transition"
                  title="Run active 10s matrix multiplication benchmark on CPU"
                >
                  <Flame size={12} />
                  <span>Work CPU (10s)</span>
                </button>

                <button
                  onClick={() => handleStartCpuWork('stress', undefined, 5)}
                  style={{
                    backgroundColor: 'rgba(139, 255, 69, 0.12)',
                    borderColor: PALETTE.primary,
                    color: PALETTE.primary,
                  }}
                  className="px-2.5 py-1.5 border rounded text-xs font-semibold flex items-center gap-1 hover:bg-[rgba(139,255,69,0.2)] transition"
                  title="Stress all CPU cores for 5s"
                >
                  <Zap size={12} />
                  <span>CPU Stress (5s)</span>
                </button>
              </div>
            )}

            <button
              onClick={fetchData}
              style={{
                backgroundColor: PALETTE.cards,
                borderColor: PALETTE.borders,
                color: PALETTE.text,
              }}
              className="px-3 py-1.5 border rounded text-xs font-medium flex items-center gap-1.5 hover:border-[rgba(56,189,248,0.5)] transition"
            >
              <RotateCw size={13} className={loading ? 'animate-spin' : ''} />
              <span>Poll Sensors</span>
            </button>

            <button
              onClick={handleRunTests}
              style={{
                backgroundColor: PALETTE.cards,
                borderColor: PALETTE.primary,
                color: PALETTE.primary,
              }}
              className="px-3 py-1.5 border rounded text-xs font-semibold flex items-center gap-1.5 hover:bg-[rgba(139,255,69,0.1)] transition"
            >
              <ShieldCheck size={14} />
              <span>{runningTests ? 'Running pytest...' : 'Run pytest (24 tests)'}</span>
            </button>
          </div>
        </div>

        {/* Pytest Output Drawer (if triggered) */}
        {testOutput && (
          <div
            style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }}
            className="mb-6 border rounded p-4 font-mono text-xs"
          >
            <div className="flex justify-between items-center mb-2">
              <span className="font-bold flex items-center gap-2" style={{ color: testOutput.passed ? PALETTE.primary : PALETTE.danger }}>
                {testOutput.passed ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                Pytest Execution Result: {testOutput.passed ? 'ALL 24 TESTS PASSED' : 'TESTS FAILED'}
              </span>
              <button onClick={() => setTestOutput(null)} className="text-xs opacity-60 hover:opacity-100">
                Close
              </button>
            </div>
            <pre className="p-3 rounded overflow-x-auto text-[11px] leading-relaxed max-h-56 bg-black/60 text-[#EDF4FC]">
              {testOutput.output}
            </pre>
          </div>
        )}

        {/* VIEW 1: OVERVIEW */}
        {activeTab === 'Overview' && (
          <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase tracking-wider">
                  Hardware Topology
                </div>
                <div style={{ color: PALETTE.primary }} className="text-2xl font-bold font-mono mt-1">
                  {hardware?.execution_mode || 'CPU-Only'}
                </div>
                <div style={{ color: PALETTE.muted }} className="text-xs mt-1">
                  {hardware?.gpu_count ? `${hardware.gpu_count} GPU device(s)` : 'Host CPU fallback active'}
                </div>
              </div>

              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase tracking-wider">
                  Host CPU Utilization
                </div>
                <div style={{ color: cpuWorkState.isActive ? PALETTE.primary : PALETTE.metalCyan }} className="text-2xl font-bold font-mono mt-1">
                  {cpuWorkState.isActive ? cpuWorkState.currentCpuPct?.toFixed(1) : (metrics?.current?.cpu_percent?.toFixed(1) || '0.0')}%
                </div>
                <div style={{ color: PALETTE.muted }} className="text-xs mt-1">
                  {hardware?.logical_cores || 2} logical cores detected
                </div>
              </div>

              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase tracking-wider">
                  System RAM Headroom
                </div>
                <div style={{ color: PALETTE.secondary }} className="text-2xl font-bold font-mono mt-1">
                  {hardware?.available_ram_mb ? `${Math.round(hardware.available_ram_mb)} MB` : 'Gathering...'}
                </div>
                <div style={{ color: PALETTE.muted }} className="text-xs mt-1">
                  Total capacity: {hardware?.total_ram_mb ? `${Math.round(hardware.total_ram_mb)} MB` : '-'}
                </div>
              </div>

              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase tracking-wider">
                  Jobs in SQLite
                </div>
                <div style={{ color: PALETTE.primary }} className="text-2xl font-bold font-mono mt-1">
                  {jobs.length}
                </div>
                <div style={{ color: PALETTE.muted }} className="text-xs mt-1">
                  {analytics?.successful_jobs || 0} succeeded | {analytics?.failed_jobs || 0} failed
                </div>
              </div>
            </div>

            {/* DEDICATED ACTIVE CPU COMPUTE LAB */}
            <div
              style={{
                backgroundColor: PALETTE.cards,
                borderColor: cpuWorkState.isActive ? PALETTE.primary : PALETTE.borders,
              }}
              className={`p-5 rounded border transition-all ${cpuWorkState.isActive ? 'computing-pulse' : ''}`}
            >
              <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3 mb-4 pb-3 border-b" style={{ borderColor: PALETTE.borders }}>
                <div>
                  <h3 className="text-base font-bold text-white flex items-center gap-2">
                    <Flame size={18} style={{ color: PALETTE.primary }} />
                    <span>Active CPU Hardware Compute Lab</span>
                    <span
                      className="text-[10px] uppercase font-mono px-2 py-0.5 rounded font-bold"
                      style={{
                        backgroundColor: cpuWorkState.isActive ? 'rgba(139, 255, 69, 0.2)' : 'rgba(56, 189, 248, 0.1)',
                        color: cpuWorkState.isActive ? PALETTE.primary : PALETTE.metalCyan,
                        border: `1px solid ${cpuWorkState.isActive ? PALETTE.primary : PALETTE.metalCyan}`,
                      }}
                    >
                      {cpuWorkState.isActive ? 'STATUS: COMPUTING IN PROGRESS' : 'STATUS: ENGINE IDLE'}
                    </span>
                  </h3>
                  <p className="text-xs mt-0.5" style={{ color: PALETTE.muted }}>
                    Drives genuine mathematical floating-point operations, primes, mandelbrot, and multi-core ALU saturation across host CPU cores.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  {cpuWorkState.isActive ? (
                    <button
                      onClick={handleStopCpuWork}
                      style={{ backgroundColor: PALETTE.danger, color: '#fff' }}
                      className="px-4 py-2 rounded text-xs font-bold flex items-center gap-1.5 hover:brightness-110 transition shadow-lg"
                    >
                      <Square size={13} />
                      <span>Halt CPU Compute</span>
                    </button>
                  ) : (
                    <button
                      onClick={() => handleStartCpuWork()}
                      style={{
                        background: 'linear-gradient(135deg, #8BFF45 0%, #38BDF8 100%)',
                        color: PALETTE.background,
                      }}
                      className="px-5 py-2.5 rounded text-xs font-extrabold flex items-center gap-2 hover:brightness-110 transition shadow-lg"
                    >
                      <Play size={14} />
                      <span>ENGAGE HOST CPU COMPUTE</span>
                    </button>
                  )}
                </div>
              </div>

              {/* Compute Configuration Toolbar */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4 text-xs">
                <div>
                  <label className="block text-[11px] font-semibold mb-1" style={{ color: PALETTE.muted }}>
                    Compute Mode
                  </label>
                  <select
                    value={cpuWorkConfig.mode}
                    disabled={cpuWorkState.isActive}
                    onChange={(e) => setCpuWorkConfig({ ...cpuWorkConfig, mode: e.target.value })}
                    style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                    className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                  >
                    <option value="matrix">⚡ Dense Matrix FLOPs (Floating-Point Tensor)</option>
                    <option value="primes">🔢 Multi-Core Prime Sieve (Integer Arithmetic)</option>
                    <option value="mandelbrot">🌀 Mandelbrot Fractal (Complex Number Escape)</option>
                    <option value="stress">🔥 Core Saturation Stress (Max ALU & Branch)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold mb-1" style={{ color: PALETTE.muted }}>
                    Target CPU Cores
                  </label>
                  <select
                    value={cpuWorkConfig.cores}
                    disabled={cpuWorkState.isActive}
                    onChange={(e) => setCpuWorkConfig({ ...cpuWorkConfig, cores: Number(e.target.value) })}
                    style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                    className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                  >
                    <option value="1">1 Core (Single-Threaded Baseline)</option>
                    <option value="2">2 Cores (Dual-Core Balanced)</option>
                    {hardware?.logical_cores > 2 && (
                      <option value={hardware.logical_cores}>
                        All {hardware.logical_cores} Cores (Maximal Parallel Saturation)
                      </option>
                    )}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold mb-1" style={{ color: PALETTE.muted }}>
                    Duration (Seconds)
                  </label>
                  <select
                    value={cpuWorkConfig.duration}
                    disabled={cpuWorkState.isActive}
                    onChange={(e) => setCpuWorkConfig({ ...cpuWorkConfig, duration: Number(e.target.value) })}
                    style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                    className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                  >
                    <option value="5">5 Seconds (Quick Burst)</option>
                    <option value="10">10 Seconds (Standard Benchmark)</option>
                    <option value="20">20 Seconds (Extended Load Test)</option>
                    <option value="30">30 Seconds (Thermal & Sustained Burn)</option>
                  </select>
                </div>
              </div>

              {/* Real-time Hardware Telemetry HUD during computation */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                {/* Instantaneous CPU Core Meter */}
                <div className="p-3 rounded border" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                  <div className="flex justify-between items-center text-[11px] mb-1 font-mono">
                    <span style={{ color: PALETTE.muted }}>HOST PROCESSOR LOAD:</span>
                    <span className="font-bold text-sm" style={{ color: PALETTE.primary }}>
                      {cpuWorkState.currentCpuPct}%
                    </span>
                  </div>
                  <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden mb-3">
                    <div
                      style={{
                        width: `${Math.min(100, Math.max(0, cpuWorkState.currentCpuPct))}%`,
                        background: 'linear-gradient(90deg, #38BDF8 0%, #8BFF45 100%)',
                      }}
                      className="h-full rounded-full transition-all duration-300"
                    />
                  </div>

                  {/* Per Core Meters */}
                  <div className="space-y-1.5 font-mono text-[10px]">
                    <div style={{ color: PALETTE.muted }} className="uppercase text-[9px] font-bold">Per-Core Saturation:</div>
                    {cpuWorkState.perCorePct?.map((val: number, idx: number) => (
                      <div key={idx} className="flex items-center gap-2">
                        <span className="w-12 text-slate-400">Core #{idx}:</span>
                        <div className="flex-1 bg-black/40 h-1.5 rounded-full overflow-hidden">
                          <div
                            style={{
                              width: `${val}%`,
                              backgroundColor: idx % 2 === 0 ? PALETTE.primary : PALETTE.metalCyan,
                            }}
                            className="h-full rounded-full"
                          />
                        </div>
                        <span className="w-10 text-right">{val}%</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Operations & Throughput */}
                <div className="p-3 rounded border font-mono text-xs" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                  <div style={{ color: PALETTE.muted }} className="text-[10px] uppercase font-bold mb-2">Arithmetic Output</div>
                  <div className="space-y-2">
                    <div>
                      <div style={{ color: PALETTE.muted }} className="text-[10px]">Active Compute Mode:</div>
                      <div className="font-bold text-sm text-white uppercase">{cpuWorkState.mode}</div>
                    </div>
                    <div>
                      <div style={{ color: PALETTE.muted }} className="text-[10px]">Active Worker Threads:</div>
                      <div className="font-bold text-sm text-cyan-400">{cpuWorkState.cores} Core(s) Engaged</div>
                    </div>
                    <div>
                      <div style={{ color: PALETTE.muted }} className="text-[10px]">Execution Elapsed:</div>
                      <div className="font-bold text-sm text-white">
                        {cpuWorkState.elapsedSec}s / {cpuWorkState.targetDuration}s
                      </div>
                    </div>
                  </div>
                </div>

                {/* Live Console Output */}
                <div className="p-3 rounded border font-mono text-[11px] flex flex-col" style={{ borderColor: PALETTE.borders, backgroundColor: 'rgba(0,0,0,0.6)' }}>
                  <div className="flex justify-between items-center text-[10px] text-slate-400 border-b pb-1 mb-1 border-white/10">
                    <span className="flex items-center gap-1.5">
                      <Terminal size={11} className="text-[#8BFF45]" />
                      <span>CPU Worker Process Console</span>
                    </span>
                    <span className="text-cyan-400">{cpuWorkState.isActive ? 'RUNNING' : 'COMPLETED'}</span>
                  </div>
                  <div className="flex-1 overflow-y-auto max-h-32 text-slate-300 whitespace-pre-wrap text-[10px] leading-tight font-mono">
                    {cpuWorkState.recentLog || 'No active computation log yet. Engage CPU Compute to begin.'}
                  </div>
                </div>
              </div>

              {/* Last Benchmark Summary Card */}
              {cpuWorkState.lastResult && (
                <div
                  className="p-3 rounded border text-xs font-mono"
                  style={{
                    backgroundColor: 'rgba(56, 189, 248, 0.08)',
                    borderColor: PALETTE.metalCyan,
                  }}
                >
                  <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-2 mb-2">
                    <span className="font-bold flex items-center gap-1.5 text-cyan-300">
                      <CheckCircle2 size={14} className="text-[#8BFF45]" />
                      <span>Last Computation Result Verified ({cpuWorkState.lastResult.mode.toUpperCase()})</span>
                    </span>
                    <span className="text-[11px] text-slate-400">
                      Finished in {cpuWorkState.lastResult.duration.toFixed(2)}s on {cpuWorkState.lastResult.cores} Cores (Exit Code: {cpuWorkState.lastResult.exitCode})
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-300 whitespace-pre-wrap max-h-20 overflow-y-auto bg-black/40 p-2 rounded">
                    {cpuWorkState.lastResult.details}
                  </div>
                </div>
              )}
            </div>

            {/* Quick Action Workload Dispatcher */}
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Zap size={15} style={{ color: PALETTE.primary }} />
                <span>Standard Workload Quick Dispatcher</span>
              </h3>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => {
                    setJobForm({
                      name: 'Hardware Diagnostics Task',
                      workload_type: 'hardware_diagnostics',
                      priority: 8,
                      requested_cpu: 1.0,
                      requested_ram_mb: 256.0,
                      requires_gpu: false,
                      timeout_sec: 60,
                    });
                    handleSubmitJob();
                  }}
                  style={{ backgroundColor: PALETTE.primary, color: PALETTE.background }}
                  className="px-4 py-2 rounded text-xs font-bold flex items-center gap-1.5 hover:brightness-110 transition"
                >
                  <Play size={13} />
                  <span>Launch Hardware Diagnostics</span>
                </button>

                <button
                  onClick={() => {
                    setJobForm({
                      name: 'CPU Prime Benchmark',
                      workload_type: 'cpu_benchmark',
                      priority: 5,
                      requested_cpu: 1.0,
                      requested_ram_mb: 512.0,
                      requires_gpu: false,
                      timeout_sec: 120,
                    });
                    handleSubmitJob();
                  }}
                  style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar, color: PALETTE.text }}
                  className="px-4 py-2 rounded text-xs font-semibold border flex items-center gap-1.5 hover:border-[rgba(56,189,248,0.5)] transition"
                >
                  <Play size={13} style={{ color: PALETTE.metalCyan }} />
                  <span>Launch CPU Prime Benchmark</span>
                </button>

                <button
                  onClick={handleRunPipeline}
                  disabled={pipelineRunning}
                  style={{ borderColor: PALETTE.secondary, backgroundColor: 'rgba(180,255,131,0.08)', color: PALETTE.secondary }}
                  className="px-4 py-2 rounded text-xs font-semibold border flex items-center gap-1.5 hover:bg-[rgba(180,255,131,0.15)] transition"
                >
                  <Terminal size={13} />
                  <span>{pipelineRunning ? 'Executing Pipeline...' : 'Run 4-Stage Benchmark Pipeline'}</span>
                </button>
              </div>
            </div>

            {/* Recent Executions Table */}
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Recent Workload Activity</h3>
              {jobs.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b" style={{ borderColor: PALETTE.borders, color: PALETTE.muted }}>
                        <th className="py-2">Job ID</th>
                        <th className="py-2">Name</th>
                        <th className="py-2">Type</th>
                        <th className="py-2">Priority</th>
                        <th className="py-2">Status</th>
                        <th className="py-2">Duration</th>
                        <th className="py-2">Created At</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y" style={{ borderColor: PALETTE.borders }}>
                      {jobs.slice(0, 6).map((j: any) => (
                        <tr key={j.job_id} className="hover:bg-white/[0.02]">
                          <td className="py-2.5 font-mono text-[11px]">{j.job_id}</td>
                          <td className="py-2.5 font-medium">{j.name}</td>
                          <td className="py-2.5 font-mono text-[11px]" style={{ color: PALETTE.muted }}>{j.workload_type}</td>
                          <td className="py-2.5">{j.priority}</td>
                          <td className="py-2.5">
                            <span
                              className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider"
                              style={{
                                backgroundColor:
                                  j.status === 'Succeeded'
                                    ? 'rgba(139, 255, 69, 0.15)'
                                    : j.status === 'Running'
                                    ? 'rgba(56, 189, 248, 0.15)'
                                    : 'rgba(255, 85, 85, 0.15)',
                                color:
                                  j.status === 'Succeeded'
                                    ? PALETTE.primary
                                    : j.status === 'Running'
                                    ? PALETTE.metalCyan
                                    : PALETTE.danger,
                              }}
                            >
                              {j.status}
                            </span>
                          </td>
                          <td className="py-2.5 font-mono">{j.duration_sec ? `${j.duration_sec}s` : '-'}</td>
                          <td className="py-2.5 text-[11px]" style={{ color: PALETTE.muted }}>{j.created_at ? new Date(j.created_at).toLocaleTimeString() : '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div style={{ color: PALETTE.muted }} className="text-xs py-4 text-center">
                  No jobs logged yet. Click one of the buttons above to trigger a workload.
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 2: HARDWARE INVENTORY */}
        {activeTab === 'Hardware Inventory' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-base font-bold text-white mb-1">Host Processor & Platform</h3>
              <p className="text-xs mb-4" style={{ color: PALETTE.muted }}>{hardware?.gpu_diagnostic_note}</p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                <div className="space-y-2">
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Architecture:</span>
                    <span>{hardware?.cpu_model}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Logical Cores:</span>
                    <span style={{ color: PALETTE.primary }}>{hardware?.logical_cores}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Physical Cores:</span>
                    <span>{hardware?.physical_cores}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Clock Frequency:</span>
                    <span>{hardware?.cpu_freq_mhz ? `${hardware.cpu_freq_mhz} MHz` : 'Dynamic / Sensor Unavailable'}</span>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Physical RAM Total:</span>
                    <span>{hardware?.total_ram_mb ? `${Math.round(hardware.total_ram_mb)} MB` : '-'}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>Working Disk Free:</span>
                    <span>{hardware?.available_disk_gb ? `${hardware.available_disk_gb.toFixed(1)} GB` : '-'}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* GPU Device Table */}
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Accelerators & GPUs</h3>
              {hardware?.gpu_detected && hardware?.gpu_devices?.length > 0 ? (
                <div className="space-y-4">
                  {hardware.gpu_devices.map((g: any) => (
                    <div key={g.index} className="p-3 rounded border" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                      <div className="flex justify-between items-center mb-2">
                        <span className="font-bold text-sm text-white">GPU #{g.index}: {g.name}</span>
                        <span className="text-xs font-mono" style={{ color: PALETTE.primary }}>Driver {g.driver_version}</span>
                      </div>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                        <div>VRAM: {g.used_vram_mb || 0} / {g.total_vram_mb} MB</div>
                        <div>Util: {g.gpu_utilization_percent !== null ? `${g.gpu_utilization_percent}%` : 'Unsupported'}</div>
                        <div>Temp: {g.temperature_c !== null ? `${g.temperature_c}°C` : 'Unsupported'}</div>
                        <div>Power: {g.power_draw_w !== null ? `${g.power_draw_w} W` : 'Unsupported'}</div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-4 rounded border text-xs" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                  <div className="font-bold" style={{ color: PALETTE.muted }}>No NVIDIA GPU hardware detected.</div>
                  <div className="mt-1" style={{ color: PALETTE.muted }}>
                    ClutcherGPU operates reliably in CPU-Only Mode. All CPU monitoring, memory safety, workload scheduling, and DAG pipeline features remain active.
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 3: GPU MONITOR */}
        {activeTab === 'GPU Monitor' && (
          <div className="space-y-6">
            {!hardware?.gpu_detected ? (
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-6 rounded border text-center">
                <AlertTriangle size={32} className="mx-auto mb-3" style={{ color: PALETTE.warning }} />
                <h3 className="text-base font-bold text-white">CPU-Only Operational Mode Active</h3>
                <p className="text-xs max-w-md mx-auto mt-2" style={{ color: PALETTE.muted }}>
                  NVML initialization reports no compatible physical NVIDIA GPU in this container.
                  Metrics are designated as <code className="text-white">Unavailable</code> rather than fabricating synthetic zeros.
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 max-w-2xl mx-auto">
                  {['Core Utilization', 'VRAM Allocation', 'Thermal Sensor', 'Power Draw'].map((item) => (
                    <div key={item} className="p-3 border rounded text-xs" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                      <div style={{ color: PALETTE.muted }} className="text-[10px] uppercase font-bold">{item}</div>
                      <div className="font-mono font-bold mt-1 text-white opacity-40">Unavailable</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-xs">Live GPU Telemetry Stream active.</div>
            )}
          </div>
        )}

        {/* VIEW 4: CPU & SYSTEM MONITOR */}
        {activeTab === 'CPU and System Monitor' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase">CPU Load</div>
                <div style={{ color: cpuWorkState.isActive ? PALETTE.primary : PALETTE.metalCyan }} className="text-2xl font-bold font-mono mt-1">
                  {cpuWorkState.isActive ? cpuWorkState.currentCpuPct?.toFixed(1) : (metrics?.current?.cpu_percent?.toFixed(1) || '0.0')}%
                </div>
                <div className="w-full bg-white/10 h-1.5 rounded-full mt-3 overflow-hidden">
                  <div
                    style={{
                      width: `${cpuWorkState.isActive ? cpuWorkState.currentCpuPct : (metrics?.current?.cpu_percent || 0)}%`,
                      backgroundColor: cpuWorkState.isActive ? PALETTE.primary : PALETTE.metalCyan,
                    }}
                    className="h-full rounded-full transition-all duration-300"
                  />
                </div>
              </div>

              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase">RAM Used</div>
                <div style={{ color: PALETTE.secondary }} className="text-2xl font-bold font-mono mt-1">
                  {metrics?.current?.ram_percent?.toFixed(1) || '0.0'}%
                </div>
                <div className="w-full bg-white/10 h-1.5 rounded-full mt-3 overflow-hidden">
                  <div style={{ width: `${metrics?.current?.ram_percent || 0}%`, backgroundColor: PALETTE.secondary }} className="h-full rounded-full transition-all duration-500" />
                </div>
              </div>

              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[11px] font-bold uppercase">Storage Used</div>
                <div style={{ color: PALETTE.text }} className="text-2xl font-bold font-mono mt-1">
                  {metrics?.current?.disk_percent?.toFixed(1) || '0.0'}%
                </div>
                <div className="w-full bg-white/10 h-1.5 rounded-full mt-3 overflow-hidden">
                  <div style={{ width: `${metrics?.current?.disk_percent || 0}%`, backgroundColor: PALETTE.primary }} className="h-full rounded-full transition-all duration-500" />
                </div>
              </div>
            </div>

            {/* Quick Actions to Work CPU right here */}
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-2 flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <Flame size={15} style={{ color: PALETTE.primary }} />
                  <span>Immediate CPU Stress & Compute Lab</span>
                </span>
                {cpuWorkState.isActive && (
                  <span className="text-[11px] text-[#8BFF45] font-mono animate-pulse">Computing active...</span>
                )}
              </h3>
              <div className="flex flex-wrap gap-2 text-xs">
                <button
                  onClick={() => handleStartCpuWork('matrix', 2, 10)}
                  className="px-3 py-1.5 rounded bg-cyan-600/30 border border-cyan-500 text-cyan-200 hover:bg-cyan-600/50 transition font-mono"
                >
                  ⚡ Matrix Flops (2 Cores, 10s)
                </button>
                <button
                  onClick={() => handleStartCpuWork('primes', 2, 10)}
                  className="px-3 py-1.5 rounded bg-lime-600/30 border border-lime-500 text-lime-200 hover:bg-lime-600/50 transition font-mono"
                >
                  🔢 Prime Sieve (2 Cores, 10s)
                </button>
                <button
                  onClick={() => handleStartCpuWork('mandelbrot', 2, 10)}
                  className="px-3 py-1.5 rounded bg-indigo-600/30 border border-indigo-500 text-indigo-200 hover:bg-indigo-600/50 transition font-mono"
                >
                  🌀 Mandelbrot Fractal (10s)
                </button>
                <button
                  onClick={() => handleStartCpuWork('stress', hardware?.logical_cores || 2, 5)}
                  className="px-3 py-1.5 rounded bg-red-600/30 border border-red-500 text-red-200 hover:bg-red-600/50 transition font-mono"
                >
                  🔥 Full Core Saturation (All Cores, 5s)
                </button>
                {cpuWorkState.isActive && (
                  <button
                    onClick={handleStopCpuWork}
                    className="px-3 py-1.5 rounded bg-red-600 text-white hover:bg-red-700 transition font-bold"
                  >
                    ⏹ Stop CPU Engine
                  </button>
                )}
              </div>
            </div>

            {/* Historical Samples */}
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Live Telemetry Samples (Past Cycles)</h3>
              <div className="space-y-1.5 font-mono text-[11px]">
                {metrics?.history?.slice(-8).map((h: any, idx: number) => (
                  <div key={idx} className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                    <span style={{ color: PALETTE.muted }}>{new Date(h.timestamp).toLocaleTimeString()}</span>
                    <span>CPU: <strong style={{ color: PALETTE.primary }}>{h.cpu_percent}%</strong></span>
                    <span>RAM: <strong style={{ color: PALETTE.secondary }}>{h.ram_percent}%</strong> ({Math.round(h.ram_used_mb)} MB)</span>
                    <span style={{ color: PALETTE.muted }}>Disk: {h.disk_percent}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* VIEW 5: WORKLOAD SCHEDULER */}
        {activeTab === 'Workload Scheduler' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-5 rounded border">
              <h3 className="text-base font-bold text-white mb-1">Submit Trusted Workload</h3>
              <p className="text-xs mb-4" style={{ color: PALETTE.muted }}>
                Submissions are validated against security allow-lists and resource admission constraints. Arbitrary code is prohibited.
              </p>

              <form onSubmit={handleSubmitJob} className="space-y-4 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Job Name</label>
                    <input
                      type="text"
                      value={jobForm.name}
                      onChange={(e) => setJobForm({ ...jobForm, name: e.target.value })}
                      style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                      className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                      required
                    />
                  </div>

                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Workload Type (Allow-List)</label>
                    <select
                      value={jobForm.workload_type}
                      onChange={(e) => setJobForm({ ...jobForm, workload_type: e.target.value })}
                      style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                      className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                    >
                      <option value="matrix_multiplication">matrix_multiplication (Dense Float Benchmark)</option>
                      <option value="cpu_benchmark">cpu_benchmark (Prime Arithmetic Engine)</option>
                      <option value="data_preprocessing">data_preprocessing (Standardization & Features)</option>
                      <option value="hardware_diagnostics">hardware_diagnostics (Platform & NVML Audit)</option>
                      <option value="pytorch_demo">pytorch_demo (Framework / CUDA Probe)</option>
                      <option value="memory_stress_test">memory_stress_test (Controlled Memory Touch)</option>
                    </select>
                  </div>

                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Priority (1=Low, 5=Normal, 8=High, 10=Critical)</label>
                    <select
                      value={jobForm.priority}
                      onChange={(e) => setJobForm({ ...jobForm, priority: Number(e.target.value) })}
                      style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                      className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                    >
                      <option value="1">1 - Low</option>
                      <option value="5">5 - Normal</option>
                      <option value="8">8 - High</option>
                      <option value="10">10 - Critical</option>
                    </select>
                  </div>

                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Requested CPU Cores</label>
                    <input
                      type="number"
                      step="0.5"
                      min="0.5"
                      max="16"
                      value={jobForm.requested_cpu}
                      onChange={(e) => setJobForm({ ...jobForm, requested_cpu: Number(e.target.value) })}
                      style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                      className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                    />
                  </div>

                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Requested RAM (MB)</label>
                    <input
                      type="number"
                      step="128"
                      min="64"
                      max="8192"
                      value={jobForm.requested_ram_mb}
                      onChange={(e) => setJobForm({ ...jobForm, requested_ram_mb: Number(e.target.value) })}
                      style={{ backgroundColor: PALETTE.sidebar, borderColor: PALETTE.borders, color: PALETTE.text }}
                      className="w-full px-3 py-2 rounded border focus:outline-none focus:border-[#8BFF45]"
                    />
                  </div>

                  <div>
                    <label className="block font-medium mb-1" style={{ color: PALETTE.muted }}>Requires Dedicated GPU</label>
                    <div className="flex items-center gap-2 mt-2">
                      <input
                        type="checkbox"
                        checked={jobForm.requires_gpu}
                        disabled={!hardware?.gpu_detected}
                        onChange={(e) => setJobForm({ ...jobForm, requires_gpu: e.target.checked })}
                        className="rounded"
                      />
                      <span style={{ color: hardware?.gpu_detected ? PALETTE.text : PALETTE.muted }}>
                        {hardware?.gpu_detected ? 'Request GPU acceleration' : 'Disabled (host running in CPU-only mode)'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="pt-2">
                  <button
                    type="submit"
                    disabled={loading}
                    style={{ backgroundColor: PALETTE.primary, color: PALETTE.background }}
                    className="w-full py-2.5 rounded font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 hover:brightness-110 transition"
                  >
                    <Play size={14} />
                    <span>{loading ? 'Submitting & Evaluating Admission...' : 'Submit to Priority Queue & Run'}</span>
                  </button>
                </div>
              </form>

              {/* Execution Feedback Result */}
              {jobSubmitResult && (
                <div className="mt-4 p-4 rounded border bg-black/60 font-mono text-xs" style={{ borderColor: PALETTE.borders }}>
                  <div className="flex justify-between items-center mb-2 font-bold" style={{ color: PALETTE.primary }}>
                    <span>Job Complete: {jobSubmitResult.name}</span>
                    <span>Status: {jobSubmitResult.status} ({jobSubmitResult.duration_sec}s)</span>
                  </div>
                  <pre className="text-[11px] text-slate-300 whitespace-pre-wrap max-h-32 overflow-y-auto">
                    {jobSubmitResult.logs}
                  </pre>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 6: JOB QUEUE */}
        {activeTab === 'Job Queue' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Priority-FIFO Workload Pool</h3>
              <p className="text-xs mb-4" style={{ color: PALETTE.muted }}>
                Concurrency Limit: 2 parallel jobs. Jobs sort by Priority descending, then earliest arrival.
              </p>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b" style={{ borderColor: PALETTE.borders, color: PALETTE.muted }}>
                      <th className="py-2">Job ID</th>
                      <th className="py-2">Name</th>
                      <th className="py-2">Type</th>
                      <th className="py-2">Priority</th>
                      <th className="py-2">Status</th>
                      <th className="py-2">Duration</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y" style={{ borderColor: PALETTE.borders }}>
                    {jobs.map((j: any) => (
                      <tr key={j.job_id} className="hover:bg-white/[0.02]">
                        <td className="py-2.5 font-mono text-[11px]">{j.job_id}</td>
                        <td className="py-2.5 font-medium">{j.name}</td>
                        <td className="py-2.5 font-mono text-[11px]" style={{ color: PALETTE.muted }}>{j.workload_type}</td>
                        <td className="py-2.5 font-bold" style={{ color: PALETTE.primary }}>{j.priority}</td>
                        <td className="py-2.5">
                          <span
                            className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider"
                            style={{
                              backgroundColor:
                                j.status === 'Succeeded'
                                  ? 'rgba(139, 255, 69, 0.15)'
                                  : j.status === 'Running'
                                  ? 'rgba(56, 189, 248, 0.15)'
                                  : 'rgba(255, 85, 85, 0.15)',
                              color:
                                j.status === 'Succeeded'
                                  ? PALETTE.primary
                                  : j.status === 'Running'
                                  ? PALETTE.metalCyan
                                  : PALETTE.danger,
                            }}
                          >
                            {j.status}
                          </span>
                        </td>
                        <td className="py-2.5 font-mono">{j.duration_sec ? `${j.duration_sec}s` : '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 7: RESOURCE ALLOCATION */}
        {activeTab === 'Resource Allocation' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-base font-bold text-white mb-2">Resource Allocation Engine Principles</h3>
              <div className="space-y-2 text-xs leading-relaxed" style={{ color: PALETTE.text }}>
                <p>• <strong>Admission Control Gating:</strong> Jobs requesting more cores than logical CPU count or more memory than host available headroom are intercepted and denied before entering execution.</p>
                <p>• <strong>Predictive VRAM Headroom:</strong> VRAM checks estimate free space using NVML query handles. ClutcherGPU does not hold exclusive OS driver locks.</p>
                <p>• <strong>Single-Node Scope:</strong> ClutcherGPU manages local infrastructure deterministically without requiring external network cluster managers.</p>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 8: PIPELINE ORCHESTRATION */}
        {activeTab === 'Pipeline Orchestration' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3 mb-4">
                <div>
                  <h3 className="text-base font-bold text-white">Multi-Stage DAG Pipeline</h3>
                  <p className="text-xs" style={{ color: PALETTE.muted }}>
                    Topological dependency sorting with automated upstream failure skipping.
                  </p>
                </div>
                <button
                  onClick={handleRunPipeline}
                  disabled={pipelineRunning}
                  style={{ backgroundColor: PALETTE.primary, color: PALETTE.background }}
                  className="px-4 py-2 rounded text-xs font-bold flex items-center gap-1.5 hover:brightness-110 transition"
                >
                  <Play size={13} />
                  <span>{pipelineRunning ? 'Executing Stages...' : 'Execute Benchmark DAG'}</span>
                </button>
              </div>

              {/* Pipeline Stage Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 my-4">
                {[
                  { stage: '1', title: 'Hardware Diagnostics', deps: 'Root (None)', type: 'hardware_diagnostics' },
                  { stage: '2', title: 'CPU Benchmark', deps: 'Stage 1', type: 'cpu_benchmark' },
                  { stage: '3', title: 'Data Preprocessing', deps: 'Stage 2', type: 'data_preprocessing' },
                  { stage: '4', title: 'Matrix Evaluation', deps: 'Stage 3', type: 'matrix_multiplication' },
                ].map((s) => (
                  <div key={s.stage} className="p-3 rounded border text-center" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                    <div style={{ color: PALETTE.muted }} className="text-[10px] font-bold uppercase">STAGE {s.stage}</div>
                    <div className="font-bold text-xs mt-1" style={{ color: PALETTE.primary }}>{s.title}</div>
                    <div style={{ color: PALETTE.muted }} className="text-[10px] mt-1 font-mono">Prereq: {s.deps}</div>
                  </div>
                ))}
              </div>

              {pipelineReport && (
                <div className="mt-4 p-4 rounded border bg-black/40 font-mono text-xs" style={{ borderColor: PALETTE.borders }}>
                  <div className="flex justify-between items-center mb-2 font-bold" style={{ color: PALETTE.primary }}>
                    <span>Pipeline Run: {pipelineReport.pipeline_name} ({pipelineReport.status})</span>
                    <span>Duration: {pipelineReport.duration_sec}s</span>
                  </div>
                  <div className="space-y-1 text-[11px]">
                    {pipelineReport.tasks?.map((t: any) => (
                      <div key={t.task_id} className="flex justify-between py-1 border-b" style={{ borderColor: PALETTE.borders }}>
                        <span>{t.name}</span>
                        <span style={{ color: t.status === 'Succeeded' ? PALETTE.primary : PALETTE.danger }}>{t.status} ({t.duration_sec}s)</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 9: EXECUTION HISTORY */}
        {activeTab === 'Execution History' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Persistent SQLite Job Records ({jobs.length})</h3>
              <div className="space-y-3">
                {jobs.map((j: any) => (
                  <div key={j.job_id} className="p-3 rounded border text-xs" style={{ borderColor: PALETTE.borders, backgroundColor: PALETTE.sidebar }}>
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-bold text-white">{j.name} <code className="text-[11px] font-mono text-[#8BFF45]">({j.job_id})</code></span>
                      <span className="font-mono text-[11px]" style={{ color: j.status === 'Succeeded' ? PALETTE.primary : PALETTE.danger }}>{j.status}</span>
                    </div>
                    <div className="flex gap-4 text-[11px] font-mono" style={{ color: PALETTE.muted }}>
                      <span>Type: {j.workload_type}</span>
                      <span>Exit Code: {j.exit_code ?? '-'}</span>
                      <span>Duration: {j.duration_sec ? `${j.duration_sec}s` : '-'}</span>
                    </div>
                    {j.logs && (
                      <pre className="mt-2 p-2 rounded bg-black/50 text-[10px] text-white/80 overflow-x-auto max-h-24">
                        {j.logs}
                      </pre>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* VIEW 10: PERFORMANCE ANALYTICS */}
        {activeTab === 'Performance Analytics' && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[10px] font-bold uppercase">Total Workloads</div>
                <div style={{ color: PALETTE.primary }} className="text-2xl font-bold font-mono mt-1">{analytics?.total_jobs || jobs.length}</div>
              </div>
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[10px] font-bold uppercase">Failure Rate</div>
                <div style={{ color: PALETTE.danger }} className="text-2xl font-bold font-mono mt-1">{analytics?.failure_rate_percent || 0}%</div>
                <div className="text-[10px] mt-1" style={{ color: PALETTE.muted }}>Failed / Completed * 100</div>
              </div>
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[10px] font-bold uppercase">Avg Duration</div>
                <div style={{ color: PALETTE.secondary }} className="text-2xl font-bold font-mono mt-1">{analytics?.avg_execution_duration_sec || 0}s</div>
              </div>
              <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
                <div style={{ color: PALETTE.muted }} className="text-[10px] font-bold uppercase">Throughput</div>
                <div style={{ color: PALETTE.text }} className="text-2xl font-bold font-mono mt-1">{analytics?.job_throughput_per_hour || 0} / hr</div>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 11: ALERTS & DIAGNOSTICS */}
        {activeTab === 'Alerts and Diagnostics' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Active Telemetry Alerts</h3>
              {alerts.length > 0 ? (
                <div className="space-y-3">
                  {alerts.map((a: any) => (
                    <div
                      key={a.id}
                      className="p-3 rounded border text-xs"
                      style={{
                        borderColor: a.severity === 'CRITICAL' ? PALETTE.danger : PALETTE.warning,
                        backgroundColor: PALETTE.sidebar,
                      }}
                    >
                      <div className="flex justify-between items-center mb-1">
                        <span className="font-bold" style={{ color: a.severity === 'CRITICAL' ? PALETTE.danger : PALETTE.warning }}>
                          [{a.severity}] {a.metric_name} — {a.device_or_job}
                        </span>
                        <span className="text-[10px]" style={{ color: PALETTE.muted }}>{new Date(a.timestamp).toLocaleTimeString()}</span>
                      </div>
                      <p className="text-white mt-1">{a.message}</p>
                      <p className="text-[11px] mt-1" style={{ color: PALETTE.secondary }}>💡 Action: {a.suggested_action}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-xs p-4 text-center rounded border" style={{ borderColor: PALETTE.borders, color: PALETTE.primary }}>
                  ✓ All sensors operating within normal thresholds.
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 12: CONFIGURATION */}
        {activeTab === 'Configuration' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-4 rounded border">
              <h3 className="text-sm font-semibold mb-3">Parameters & Display Settings</h3>
              <div className="flex items-center justify-between py-2 border-b" style={{ borderColor: PALETTE.borders }}>
                <span className="text-xs">Subtle Hardware Live-Motion Particles</span>
                <button
                  onClick={() => setParticlesEnabled(!particlesEnabled)}
                  style={{
                    backgroundColor: particlesEnabled ? PALETTE.primary : PALETTE.sidebar,
                    color: particlesEnabled ? PALETTE.background : PALETTE.muted,
                    borderColor: PALETTE.borders,
                  }}
                  className="px-3 py-1 rounded text-xs font-bold border transition"
                >
                  {particlesEnabled ? 'Enabled' : 'Disabled'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 13: ABOUT & DOCUMENTATION */}
        {activeTab === 'About and Documentation' && (
          <div className="space-y-6">
            <div style={{ backgroundColor: PALETTE.cards, borderColor: PALETTE.borders }} className="p-5 rounded border">
              <h2 className="text-lg font-bold text-white">ClutcherGPU Platform</h2>
              <p className="text-xs italic mb-4" style={{ color: PALETTE.primary }}>
                Monitor Hardware. Schedule Workloads. Optimize Resources.
              </p>
              <p className="text-xs leading-relaxed" style={{ color: PALETTE.text }}>
                ClutcherGPU is an independent Python-based educational infrastructure engineering platform for single-node hardware discovery,
                active multi-core CPU compute testing, guarded Priority-FIFO workload orchestration, DAG pipeline execution, and persistent SQLite telemetry.
              </p>

              <div className="mt-4 pt-4 border-t flex flex-wrap gap-4" style={{ borderColor: PALETTE.borders }}>
                <a
                  href="/download/clutchergpu.zip"
                  download="clutchergpu.zip"
                  style={{ backgroundColor: PALETTE.primary, color: PALETTE.background }}
                  className="px-4 py-2 rounded text-xs font-bold flex items-center gap-2 hover:brightness-110 transition"
                >
                  <Download size={14} />
                  <span>Download Complete Repository (clutchergpu.zip)</span>
                </a>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
