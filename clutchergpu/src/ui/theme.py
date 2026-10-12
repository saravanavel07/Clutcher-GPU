"""
Theme and Styling Module for ClutcherGPU.

Applies the official ClutcherGPU visual identity:
Parrot Green (#8BFF45), Slate Black (#111512), Sidebar (#171D19),
Card Surface (#1B211D), Border (#303931), Primary Text (#EDF3ED).
"""

from __future__ import annotations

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


def get_custom_css() -> str:
    """Return injectible CSS stylesheet for Streamlit."""
    return f"""
    <style>
    /* ClutcherGPU Hybrid Theme: High-Voltage Parrot Green + Precision Metallic Dark Blue */
    :root {{
        --color-primary: {COLOR_PRIMARY};
        --color-secondary: {COLOR_SECONDARY};
        --color-metal-blue: {COLOR_METAL_BLUE};
        --color-metal-cyan: {COLOR_METAL_CYAN};
        --color-background: {COLOR_BACKGROUND};
        --color-sidebar: {COLOR_SIDEBAR};
        --color-card: {COLOR_CARDS};
        --color-border: {COLOR_BORDERS};
        --color-text: {COLOR_TEXT};
        --color-muted: {COLOR_MUTED};
    }}

    /* Global App Background and Fonts */
    .stApp {{
        background-color: {COLOR_BACKGROUND} !important;
        color: {COLOR_TEXT} !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }}

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {{
        background-color: {COLOR_SIDEBAR} !important;
        border-right: 1px solid {COLOR_BORDERS} !important;
    }}

    section[data-testid="stSidebar"] div.stRadio > label {{
        color: {COLOR_MUTED} !important;
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.05em;
    }}

    /* Custom Radio Buttons in Sidebar */
    section[data-testid="stSidebar"] div.stRadio div[role="radiogroup"] label {{
        background: transparent;
        padding: 6px 12px;
        border-radius: 4px;
        margin-bottom: 2px;
        transition: all 0.15s ease;
        color: {COLOR_TEXT} !important;
        border-left: 2px solid transparent;
    }}

    section[data-testid="stSidebar"] div.stRadio div[role="radiogroup"] label:hover {{
        background: rgba(139, 255, 69, 0.06);
        border-left: 2px solid {COLOR_SECONDARY};
    }}

    /* Active navigation item highlight */
    section[data-testid="stSidebar"] div.stRadio div[role="radiogroup"] label[data-checked="true"],
    section[data-testid="stSidebar"] div.stRadio div[role="radiogroup"] label:has(input:checked) {{
        background: rgba(139, 255, 69, 0.12) !important;
        border-left: 3px solid {COLOR_PRIMARY} !important;
        color: {COLOR_PRIMARY} !important;
        font-weight: 600;
    }}

    /* Metric Cards */
    div.clutcher-card {{
        background-color: {COLOR_CARDS};
        border: 1px solid {COLOR_BORDERS};
        border-radius: 6px;
        padding: 16px 20px;
        margin-bottom: 16px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
    }}

    div.clutcher-metric-val {{
        font-size: 1.75rem;
        font-weight: 700;
        color: {COLOR_PRIMARY};
        line-height: 1.2;
        font-family: "JetBrains Mono", "SF Mono", Consolas, monospace;
    }}

    div.clutcher-metric-label {{
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {COLOR_MUTED};
        margin-bottom: 4px;
    }}

    div.clutcher-metric-sub {{
        font-size: 0.75rem;
        color: {COLOR_MUTED};
        margin-top: 4px;
    }}

    /* Badges */
    .badge {{
        display: inline-block;
        padding: 2px 8px;
        font-size: 0.75rem;
        font-weight: 600;
        border-radius: 3px;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }}
    .badge-succeeded {{
        background: rgba(139, 255, 69, 0.15);
        color: {COLOR_PRIMARY};
        border: 1px solid {COLOR_PRIMARY};
    }}
    .badge-running {{
        background: rgba(69, 184, 255, 0.15);
        color: #45b8ff;
        border: 1px solid #45b8ff;
    }}
    .badge-queued {{
        background: rgba(255, 170, 0, 0.15);
        color: #ffaa00;
        border: 1px solid #ffaa00;
    }}
    .badge-failed {{
        background: rgba(255, 85, 85, 0.15);
        color: #ff5555;
        border: 1px solid #ff5555;
    }}
    .badge-cancelled {{
        background: rgba(154, 167, 155, 0.15);
        color: {COLOR_MUTED};
        border: 1px solid {COLOR_MUTED};
    }}

    /* Streamlit Default Component Overrides */
    div.stButton > button {{
        background-color: {COLOR_CARDS} !important;
        color: {COLOR_PRIMARY} !important;
        border: 1px solid {COLOR_PRIMARY} !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
        padding: 6px 16px !important;
        transition: all 0.2s ease !important;
    }}

    div.stButton > button:hover {{
        background-color: {COLOR_PRIMARY} !important;
        color: {COLOR_BACKGROUND} !important;
        box-shadow: 0 0 10px rgba(139, 255, 69, 0.3) !important;
    }}

    div.stButton > button[kind="primary"] {{
        background-color: {COLOR_PRIMARY} !important;
        color: {COLOR_BACKGROUND} !important;
        font-weight: 700 !important;
    }}

    div.stButton > button[kind="primary"]:hover {{
        background-color: {COLOR_SECONDARY} !important;
    }}

    /* Input Fields */
    input, select, textarea, div[data-baseweb="select"] {{
        background-color: {COLOR_CARDS} !important;
        border: 1px solid {COLOR_BORDERS} !important;
        color: {COLOR_TEXT} !important;
        border-radius: 4px !important;
    }}

    /* Tables & Dataframes */
    div[data-testid="stDataFrame"], table {{
        background-color: {COLOR_CARDS} !important;
        border: 1px solid {COLOR_BORDERS} !important;
        border-radius: 4px !important;
    }}

    /* Headers */
    h1, h2, h3, h4 {{
        color: {COLOR_TEXT} !important;
        font-weight: 600;
    }}
    h1 {{ font-size: 1.8rem !important; }}
    h2 {{ font-size: 1.3rem !important; }}
    h3 {{ font-size: 1.1rem !important; }}

    /* Divider */
    hr {{
        border: 0;
        height: 1px;
        background: {COLOR_BORDERS};
        margin: 16px 0;
    }}
    </style>
    """
