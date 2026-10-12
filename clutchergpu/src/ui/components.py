"""
Reusable UI Components and Visual Artifacts for ClutcherGPU.

Includes the official hardware-inspired SVG logo, subtle hardware particle
canvas background, metric cards, and Plotly chart theme templates.
"""

from __future__ import annotations

import streamlit as st
from config import (
    COLOR_BACKGROUND,
    COLOR_BORDERS,
    COLOR_CARDS,
    COLOR_METAL_BLUE,
    COLOR_METAL_CYAN,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_SIDEBAR,
    COLOR_TEXT,
)


def render_logo(width: int = 40, height: int = 40, show_title: bool = True) -> str:
    """Render original vector SVG logo with metallic dark blue and parrot green hybrid design."""
    svg = f"""
    <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
        <svg width="{width}" height="{height}" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="metalGreenGradStreamlit" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stop-color="{COLOR_PRIMARY}" />
                    <stop offset="50%" stop-color="{COLOR_METAL_CYAN}" />
                    <stop offset="100%" stop-color="{COLOR_METAL_BLUE}" />
                </linearGradient>
            </defs>
            <!-- Background die with metallic dual gradient -->
            <rect x="15" y="15" width="70" height="70" rx="8" fill="{COLOR_CARDS}" stroke="url(#metalGreenGradStreamlit)" stroke-width="2.5"/>
            <!-- Inner silicon core in metallic dark navy -->
            <rect x="32" y="32" width="36" height="36" rx="4" fill="{COLOR_SIDEBAR}" stroke="{COLOR_METAL_CYAN}" stroke-width="1.5"/>
            <!-- Compute cores grid: Mixed 2 parrot green + 2 metallic cyan -->
            <rect x="38" y="38" width="10" height="10" rx="1.5" fill="{COLOR_PRIMARY}"/>
            <rect x="52" y="38" width="10" height="10" rx="1.5" fill="{COLOR_METAL_CYAN}"/>
            <rect x="38" y="52" width="10" height="10" rx="1.5" fill="{COLOR_METAL_CYAN}"/>
            <rect x="52" y="52" width="10" height="10" rx="1.5" fill="{COLOR_PRIMARY}"/>
            <!-- Pin Traces Top: Alternating parrot green & metallic blue -->
            <line x1="28" y1="5" x2="28" y2="15" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="42" y1="5" x2="42" y2="15" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="58" y1="5" x2="58" y2="15" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="72" y1="5" x2="72" y2="15" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <!-- Pin Traces Bottom: Alternating -->
            <line x1="28" y1="85" x2="28" y2="95" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="42" y1="85" x2="42" y2="95" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="58" y1="85" x2="58" y2="95" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="72" y1="85" x2="72" y2="95" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <!-- Left & Right Bus Traces -->
            <line x1="5" y1="35" x2="15" y2="35" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="5" y1="50" x2="15" y2="50" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="5" y1="65" x2="15" y2="65" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="85" y1="35" x2="95" y2="35" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="85" y1="50" x2="95" y2="50" stroke="{COLOR_PRIMARY}" stroke-width="2.5" stroke-linecap="round"/>
            <line x1="85" y1="65" x2="95" y2="65" stroke="{COLOR_METAL_CYAN}" stroke-width="2.5" stroke-linecap="round"/>
        </svg>
        {f'<div><span style="font-size: 1.25rem; font-weight: 700; color: {COLOR_TEXT}; letter-spacing: -0.02em;">Clutcher<span style="color: {COLOR_PRIMARY};">GPU</span></span></div>' if show_title else ''}
    </div>
    """
    return svg


def render_particle_canvas(enabled: bool = True) -> str:
    """
    Render subtle GPU circuit particles background.
    Strictly isolated behind UI with pointer-events: none, minimal CPU load,
    respects prefers-reduced-motion, and toggleable by configuration.
    """
    if not enabled:
        return ""

    return f"""
    <!-- Subtle Live-Motion Hardware Particles Canvas -->
    <div id="clutcher-particle-container" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; pointer-events: none; z-index: 0; overflow: hidden; opacity: 0.45;">
        <canvas id="clutcher-canvas" style="width: 100%; height: 100%;"></canvas>
    </div>
    <script>
    (function() {{
        const canvas = document.getElementById('clutcher-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        // Check prefers-reduced-motion
        if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {{
            return;
        }}

        let width = canvas.width = window.innerWidth;
        let height = canvas.height = window.innerHeight;

        window.addEventListener('resize', () => {{
            width = canvas.width = window.innerWidth;
            height = canvas.height = window.innerHeight;
        }});

        // Generate tiny hardware circuit nodes mixing parrot green and metallic blue
        const nodeCount = Math.min(36, Math.floor(width / 35));
        const nodes = [];
        const colorPalette = ['#8BFF45', '#B4FF83', '#38BDF8', '#3B82F6'];
        for (let i = 0; i < nodeCount; i++) {
            nodes.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.4,
                vy: (Math.random() - 0.5) * 0.4,
                size: Math.random() > 0.75 ? 2.5 : 1.5,
                color: colorPalette[i % colorPalette.length],
                isBlue: i % 2 === 0
            });
        }

        function draw() {
            ctx.clearRect(0, 0, width, height);

            // Connect nearby nodes with blended circuit traces
            for (let i = 0; i < nodes.length; i++) {
                for (let j = i + 1; j < nodes.length; j++) {
                    const dx = nodes[i].x - nodes[j].x;
                    const dy = nodes[i].y - nodes[j].y;
                    const dist = Math.sqrt(dx * dx + dy * dy);
                    if (dist < 115) {
                        const alpha = (1 - dist / 115) * 0.16;
                        if (nodes[i].isBlue && nodes[j].isBlue) {
                            ctx.strokeStyle = `rgba(56, 189, 248, ${alpha})`;
                        } else if (!nodes[i].isBlue && !nodes[j].isBlue) {
                            ctx.strokeStyle = `rgba(139, 255, 69, ${alpha})`;
                        } else {
                            ctx.strokeStyle = `rgba(80, 225, 200, ${alpha * 1.2})`;
                        }
                        ctx.lineWidth = 0.85;
                        ctx.beginPath();
                        ctx.moveTo(nodes[i].x, nodes[i].y);
                        ctx.lineTo(nodes[j].x, nodes[j].y);
                        ctx.stroke();
                    }
                }
            }

            // Draw nodes
            for (let i = 0; i < nodes.length; i++) {{
                const n = nodes[i];
                ctx.fillStyle = n.color;
                ctx.fillRect(n.x - n.size / 2, n.y - n.size / 2, n.size, n.size);

                n.x += n.vx;
                n.y += n.vy;

                if (n.x < 0) n.x = width;
                if (n.x > width) n.x = 0;
                if (n.y < 0) n.y = height;
                if (n.y > height) n.y = 0;
            }}

            requestAnimationFrame(draw);
        }}

        draw();
    }})();
    </script>
    """


def render_metric_card(label: str, value: str, subtext: str = "", delta: str = "") -> None:
    """Render compact, standardized metric container."""
    html = f"""
    <div class="clutcher-card">
        <div class="clutcher-metric-label">{label}</div>
        <div class="clutcher-metric-val">{value}</div>
        {f'<div class="clutcher-metric-sub">{subtext}</div>' if subtext else ''}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def get_plotly_layout_template() -> dict:
    """Standardized dark-mode plot styling with parrot green accents."""
    return dict(
        paper_bgcolor=COLOR_CARDS,
        plot_bgcolor=COLOR_CARDS,
        font=dict(color=COLOR_TEXT, family="-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"),
        xaxis=dict(
            gridcolor=COLOR_BORDERS,
            zerolinecolor=COLOR_BORDERS,
            showline=True,
            linecolor=COLOR_BORDERS,
        ),
        yaxis=dict(
            gridcolor=COLOR_BORDERS,
            zerolinecolor=COLOR_BORDERS,
            showline=True,
            linecolor=COLOR_BORDERS,
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            bordercolor=COLOR_BORDERS,
            font=dict(color=COLOR_TEXT),
        ),
        margin=dict(l=40, r=20, t=30, b=40),
    )
