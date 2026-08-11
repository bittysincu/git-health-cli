#!/usr/bin/env python3
"""
Self-Healing GitHub Repository Health Analyzer CLI
---------------------------------------------------
A modular, robust CLI tool for evaluating the health of a GitHub repository
or local project. Supports automatic healing (README generation, linter setup,
and code formatting).

Usage:
    python run.py <repo_url_or_path> --heal --output report.md
"""

import sys
import os

# Add the current directory to the Python path for local module discovery
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from git_health.cli import main

if __name__ == "__main__":
    sys.exit(main())
