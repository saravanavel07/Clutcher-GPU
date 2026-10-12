"""
ClutcherGPU — Main Streamlit Application Entrypoint.

Hardware Monitoring, Workload Scheduling & Resource Optimization Platform.
"""

import sys
from pathlib import Path

# Ensure root package and src directory are on sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.ui.dashboard import run_dashboard

if __name__ == "__main__":
    run_dashboard()
