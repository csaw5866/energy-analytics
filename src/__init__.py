"""
Energy Sales Intelligence & Analytics Platform
================================================

A production-ready data analytics platform for energy transition optimization.
"""

from pathlib import Path

__version__ = "1.0.0"
__author__ = "Data Analytics Team"

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
CLEANED_DATA_DIR = DATA_DIR / "cleaned"
CURATED_DATA_DIR = DATA_DIR / "curated"

# Configuration
CONFIG_DIR = PROJECT_ROOT / "config"

# Logs
LOGS_DIR = PROJECT_ROOT / "logs"

# Ensure directories exist
for directory in [RAW_DATA_DIR, CLEANED_DATA_DIR, CURATED_DATA_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
