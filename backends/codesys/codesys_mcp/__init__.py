"""CODESYS V3.5 MCP backend for multi-plc-agent."""

import sys
from pathlib import Path

# multiplc.iec_ld must match this backend, so use this checkout even if another version is installed.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

__version__ = "0.2.0"
