"""Shared path configuration for tasks.py / dist.py / build.py.

Re-exports `Path` and `sys` because tasks.py and dist.py reference them
bare after doing `from invoke_config import *`.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).parent
SRC_DIR = ROOT_DIR / "src"
BIN_DIR = ROOT_DIR / "build" / "dist"
SCRIPTS_DIR = ROOT_DIR / "scripts"

__all__ = ["Path", "sys", "ROOT_DIR", "SRC_DIR", "BIN_DIR", "SCRIPTS_DIR"]
