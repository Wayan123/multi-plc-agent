"""Original offline TwinCAT public-Automation-Interface MCP backend."""
import sys
from pathlib import Path

# multiplc.iec_ld must match this backend, so use this checkout even if another version is installed.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

__version__ = "0.1.0"
