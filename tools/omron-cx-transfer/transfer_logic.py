"""Pure, platform-independent rules for the CX-Programmer transfer runner.

Everything here is testable without Windows: configuration validation, dialog
classification and the Include-list plan. The Windows runner (cx_transfer.py)
only reads the GUI and applies these decisions.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

SHA256 = re.compile(r"^[0-9a-f]{64}$")
MODES = ("program", "monitor", "run")
INCLUDE_POLICIES = ("program-only", "program-and-comments")
GRAY, BLACK = (128, 128, 128), (0, 0, 0)


class ConfigError(ValueError):
    pass


class PlanError(RuntimeError):
    """The Include list does not look like the one this runner was verified on."""


@dataclass(frozen=True)
class TransferConfig:
    project: Path
    sha256: str
    project_tree_name: str
    plc_name: str
    cpu: str
    connection: str
    include: str
    after_download: str
    allow_download: bool
    allow_mode_change: bool
    cxp_exe: str
    input_idle_seconds: float


def load_config(path: str | Path) -> TransferConfig:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict):
        raise ConfigError("config must be a JSON object")
    known = {"project", "sha256", "project_tree_name", "plc_name", "cpu", "connection", "include",
             "after_download", "allow_download", "allow_mode_change", "cxp_exe", "input_idle_seconds"}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ConfigError(f"unknown keys: {unknown}")
    for key in ("project", "sha256", "project_tree_name", "plc_name", "cpu", "connection"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ConfigError(f"'{key}' is required")
    project = Path(data["project"])
    if project.suffix.lower() != ".cxp":
        raise ConfigError("'project' must be a .cxp file")
    sha = data["sha256"].lower()
    if not SHA256.match(sha):
        raise ConfigError("'sha256' must be 64 hex characters")
    include = data.get("include", "program-only")
    if include not in INCLUDE_POLICIES:
        raise ConfigError(f"'include' must be one of {INCLUDE_POLICIES}")
    after = data.get("after_download", "program")
    if after not in MODES:
        raise ConfigError(f"'after_download' must be one of {MODES}")
    for key in ("allow_download", "allow_mode_change"):
        if not isinstance(data.get(key, False), bool):
            raise ConfigError(f"'{key}' must be true or false")
    allow_mode = data.get("allow_mode_change", False)
    if after != "program" and not allow_mode:
        raise ConfigError("'after_download' other than program needs 'allow_mode_change': true")
    idle = data.get("input_idle_seconds", 3)
    if not isinstance(idle, (int, float)) or not 0 < idle <= 60:
        raise ConfigError("'input_idle_seconds' must be between 0 and 60")
    return TransferConfig(
        project=project, sha256=sha, project_tree_name=data["project_tree_name"],
        plc_name=data["plc_name"], cpu=data["cpu"], connection=data["connection"],
        include=include, after_download=after, allow_download=data.get("allow_download", False),
        allow_mode_change=allow_mode,
        cxp_exe=data.get("cxp_exe", r"C:\Program Files (x86)\OMRON\CX-One\CX-Programmer\CX-P.exe"),
        input_idle_seconds=float(idle),
    )


def _flat(texts: list[str]) -> str:
    return " ".join(" ".join(texts).split()).lower()


def classify_dialog(title: str, texts: list[str], classes: list[str] = ()) -> str:
    """Name a CX-Programmer dialog from its title and visible control texts.

    Unrecognized dialogs return "unknown"; the runner stops on them rather than
    guessing which button is safe.
    """
    body = _flat(texts)
    if title == "Download Options":
        return "download_options"
    if title == "Compare Options":
        return "compare_options"
    if title.startswith("PLC Information"):
        return "plc_information"
    if "locked access to the plc" in body:
        return "access_lock"
    if "about to connect to the plc" in body:
        return "connect_confirm"
    if "this command will affect the state of the connected plc" in body:
        return "state_confirm"
    if re.search(r"(?:switch|return) the plc (?:back )?(?:in)?to", body):
        return "mode_confirm"
    # Result checks come first: the Download dialog keeps its progress bar and
    # turns into "Download successful" + OK in place.
    if "compare successful" in body:
        return "compare_ok"
    if "compare" in body and ("differ" in body or "mismatch" in body or "unsuccessful" in body):
        return "compare_mismatch"
    if "download successful" in body:
        return "download_ok"
    if "download" in body and ("fail" in body or "error" in body or "abort" in body):
        return "download_failed"
    if "msctls_progress32" in classes:
        return "progress"
    return "unknown"


def include_plan(states: list[bool], labels: dict[int, str], policy: str, dialog: str = "download") -> list[int]:
    """Rows of the Include list to toggle so it matches the policy.

    `states` are the observed check states, row 0 first. `labels` maps rows
    that text recognition read. Compare Options on CP2E lists Program(s) only;
    Download Options lists Program(s), Settings, Symbols, Comments and Program
    index. Any other layout stops the run. PLC Settings are never transferred.
    """
    if not states or labels.get(0) != "Program(s)":
        raise PlanError(f"Include row 0 must read Program(s), read {labels.get(0)!r}")
    if dialog == "compare":
        if len(states) != 1:
            raise PlanError(f"Compare Options: expected 1 Include row, saw {len(states)}")
        return [] if states[0] else [0]
    if len(states) != 5 or labels.get(1) != "Settings":
        raise PlanError(f"Download Options: expected 5 rows with Settings second, saw {len(states)} / {labels.get(1)!r}")
    wanted = [True, False] + [policy == "program-and-comments"] * 3
    return [row for row, (have, want) in enumerate(zip(states, wanted)) if have != want]


def mode_word(plc_node_text: str) -> str | None:
    """'ExamplePLC[CP2E] Run Mode' -> 'run'; 'Stop/Program Mode' -> 'program'; Offline -> None."""
    match = re.search(r"\]\s+(?:Stop/)?(Program|Monitor|Run) Mode$", plc_node_text)
    return match.group(1).lower() if match else None


def mode_target(texts: list[str]) -> str | None:
    """Mode named by a 'Do you wish to switch the PLC into <mode> mode?' prompt."""
    match = re.search(r"(?:switch|return) the plc (?:back )?(?:in)?to (program|monitor|run) ?mode", _flat(texts))
    return match.group(1) if match else None


def include_rows(width: int, height: int, bgra: bytes) -> list[tuple[int, int, int, int, bool]]:
    """Checkbox rows (x0, top, x1, bottom, checked) of the owner-drawn Include list.

    A checkbox is a gray square: two gray horizontal edges 8-14 px apart that
    start in the left-most gray column. Row icons to the right are ignored.
    """
    def px(x, y):
        i = (y * width + x) * 4
        return bgra[i + 2], bgra[i + 1], bgra[i]
    starts = []
    for y in range(height):
        for x in range(0, min(width, 80) - 9):
            if all(px(x + k, y) == GRAY for k in range(9)) and (x == 0 or px(x - 1, y) != GRAY):
                starts.append((x, y))
                break
    if not starts:
        return []
    column = min(x for x, _ in starts)
    lines = [y for x, y in starts if x == column]
    boxes, i = [], 0
    while i + 1 < len(lines):
        top, bottom = lines[i], lines[i + 1]
        if 8 <= bottom - top <= 14:
            right = column
            while right + 1 < width and px(right + 1, top) == GRAY:
                right += 1
            black = sum(px(x, y) == BLACK for y in range(top + 1, bottom) for x in range(column + 1, right))
            boxes.append((column, top, right, bottom, black >= 6))
            i += 2
        else:
            i += 1
    return boxes
