"""Drive Delta WPLSoft 2.52 with window messages only (no global keys or mouse).

Run with Windows Python that has pywinauto and pywin32; prints one JSON object.

    python wplsoft_gui.py <job.json>

Job: {"path": "<project.dvp>", "save_as": "<fresh.dvp>", "from_ladder": bool, "exe": "<WPLSoft.exe>"}

Each job starts its own WPLSoft process with the project on the command line,
works only on that process's windows and closes it at the end, so other
WPLSoft windows (and other programs on a shared desktop) are left alone.

Observed UI facts this relies on:
- The menu bar is a DevExpress TdxBarControl ("MenuBar") with no native menu
  or UIA items; posted WM_LBUTTONDOWN/UP at client x=22 (File), x=107
  (Compiler) opens a TdxBarSubMenuControl whose rows are 23 px apart:
  Compiler row 0 "Ladder => Instruction", row 1 "Instruction => Ladder";
  File row 3 "Save As".
- The MDI children are TLDB ("Ladder Diagram Mode") and TInst ("Instruction
  List Mode"); WM_MDIACTIVATE selects the one a Compiler command works on.
- Results: the Message panel TListView gets "Compiling is complete!" /
  "Diagram is complete!"; a syntax error opens a "Grammar Check Error"
  dialog whose Static reads "Error code: c401 ... Reference Step Number: Step a ~ b".
- Save As is a standard file dialog (Edit 1148, button id 1).
"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
import time
import warnings
from pathlib import Path

warnings.simplefilter("ignore")
import win32api  # noqa: E402
import win32con  # noqa: E402
import win32gui  # noqa: E402
import win32process  # noqa: E402
from pywinauto.controls.common_controls import ListViewWrapper  # noqa: E402

DEFAULT_EXE = r"C:\Program Files (x86)\Delta Industrial Automation\WPLSoft 2.52\WPLSoft.exe"
MENU_X = {"file": 22, "compiler": 107}
ROW = 23


class Abort(Exception):
    pass


def _pids(exe: str) -> set[int]:
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {Path(exe).name}", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return {int(line.split('","')[1]) for line in out.splitlines() if line.startswith('"')}


def _windows(pid: int) -> list[tuple[int, str, str]]:
    found = []

    def cb(h, _):
        if win32process.GetWindowThreadProcessId(h)[1] == pid and win32gui.IsWindowVisible(h):
            found.append((h, win32gui.GetClassName(h), win32gui.GetWindowText(h)))
    win32gui.EnumWindows(cb, None)
    return found


def _children(h: int, visible: bool = True) -> list[tuple[int, str, str, int]]:
    found = []

    def cb(c, _):
        if not visible or win32gui.IsWindowVisible(c):
            found.append((c, win32gui.GetClassName(c), win32gui.GetWindowText(c), win32gui.GetDlgCtrlID(c)))
    win32gui.EnumChildWindows(h, cb, None)
    return found


def _click(h: int, x: int, y: int) -> None:
    lp = (y << 16) | x
    win32api.PostMessage(h, win32con.WM_MOUSEMOVE, 0, lp)
    time.sleep(0.2)
    win32api.PostMessage(h, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lp)
    time.sleep(0.1)
    win32api.PostMessage(h, win32con.WM_LBUTTONUP, 0, lp)
    time.sleep(0.8)


def _press(h: int, *labels: str) -> bool:
    for c in _children(h, False):
        if c[1] in ("Button", "TButton") and c[2].replace("&", "") in labels:
            win32api.PostMessage(c[0], win32con.BM_CLICK, 0, 0)
            time.sleep(1.0)
            return True
    return False


def _project_title(title: str, stem: str) -> bool:
    # With an empty internal project name WPLSoft omits the bracketed suffix.
    return title.lower().startswith((stem.lower() + "[", stem.lower() + " - delta wplsoft"))


class WPLSoft:
    def __init__(self, exe: str, path: str):
        self.dpi = ctypes.windll.user32.GetDpiForSystem()
        if self.dpi not in (96, 120):
            raise Abort("use the English WPLSoft 2.52 UI at 100% or 125% scaling")
        before = _pids(exe)
        if before:
            raise Abort("close other WPLSoft windows before running an offline job")
        subprocess.Popen([exe, path], cwd=str(Path(exe).parent), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.pid = None
        stem = Path(path).stem.lower()
        for _ in range(60):
            time.sleep(0.5)
            for pid in _pids(exe) - before:
                if any(w[1] == "TWplMain" and _project_title(w[2], stem) for w in _windows(pid)):
                    self.pid = pid
            if self.pid:
                break
        if not self.pid:
            raise Abort("WPLSoft did not open the project")
        time.sleep(1.5)
        self.main = next(w[0] for w in _windows(self.pid) if w[1] == "TWplMain")
        kids = _children(self.main, False)
        self.mdi = next(k[0] for k in kids if k[1] == "MDIClient")
        self.menubar = next(k[0] for k in kids if k[1] == "TdxBarControl" and k[2] == "MenuBar")
        self.messages = next(k[0] for k in kids if k[1] == "TListView")
        self.views = {k[1]: k[0] for k in kids if k[1] in ("TLDB", "TInst")}

    def popups(self) -> list[tuple[int, str, str]]:
        return [w for w in _windows(self.pid) if w[1] not in ("TWplMain", "TApplication")]

    def menu(self, name: str, row: int) -> None:
        if self.popups():
            raise Abort("unexpected window before menu command")
        _click(self.menubar, round(MENU_X[name] * self.dpi / 96), 12)
        sub = [w for w in _windows(self.pid) if w[1] == "TdxBarSubMenuControl"]
        if not sub:
            raise Abort(f"{name} menu did not open")
        _click(sub[0][0], 60, round((12 + ROW * row) * self.dpi / 96))

    def message_lines(self) -> list[str]:
        return [t for t in ListViewWrapper(self.messages).texts() if t]

    def convert(self, view: str, row: int) -> dict:
        win32gui.SendMessage(self.mdi, win32con.WM_MDIACTIVATE, self.views[view], 0)
        time.sleep(0.5)
        if win32gui.SendMessage(self.mdi, win32con.WM_MDIGETACTIVE, 0, 0) != self.views[view]:
            raise Abort("WPLSoft did not activate the requested editor")
        before = self.message_lines()
        expected = "Diagram is complete!" if view == "TInst" else "Compiling is complete!"
        self.menu("compiler", row)
        for _ in range(20):
            time.sleep(0.5)
            for h, cls, title in self.popups():
                if title != "Grammar Check Error":
                    raise Abort(f"unexpected compiler dialog: {cls} {title!r}")
                text = " ".join(c[2] for c in _children(h) if c[1] == "Static" and c[2])
                _press(h, "OK")
                return {"errors": [" ".join(text.split())], "messages": []}
            # 2.52 can replace the previous result instead of appending a line.
            lines = self.message_lines()
            new = lines[len(before):] if lines[:len(before)] == before else lines
            if expected in new:
                return {"errors": [], "messages": new}
        raise Abort(f"no fresh compiler confirmation: {expected}")

    def save_as(self, path: str) -> None:
        if Path(path).exists():
            raise Abort("Save As needs a fresh destination")
        self.menu("file", 3)
        dlg = None
        for _ in range(20):
            time.sleep(0.3)
            dlg = next((w[0] for w in _windows(self.pid) if w[1] == "#32770" and w[2] == "Save As"), None)
            if dlg:
                break
        if not dlg:
            raise Abort("Save As dialog did not appear")
        kids = _children(dlg)
        edit = next(k[0] for k in kids if k[1] == "Edit" and k[3] == 1148)
        win32gui.SendMessage(edit, win32con.WM_SETTEXT, 0, path)
        _press(dlg, "Save")
        for _ in range(10):
            time.sleep(0.5)
            if not self.popups() and Path(path).is_file() and _project_title(
                    win32gui.GetWindowText(self.main), Path(path).stem):
                return
        raise Abort("Save As did not complete")

    def close(self) -> None:
        win32api.PostMessage(self.main, win32con.WM_CLOSE, 0, 0)
        for _ in range(20):
            time.sleep(0.5)
            wins = _windows(self.pid)
            if not any(w[1] == "TWplMain" for w in wins):
                return
            for h, cls, _ in wins:
                if cls in ("#32770", "TMessageForm"):
                    _press(h, "No")
        raise Abort("WPLSoft did not close; inspect the owned window before continuing")


def run(job: dict) -> dict:
    path = str(Path(job["path"]))
    if not Path(path).exists():
        return {"ok": False, "error": f"{path} not found"}
    app = WPLSoft(job.get("exe") or DEFAULT_EXE, path)
    try:
        # Redrawing from IL would discard pending segment rows.
        to_ladder = None if job.get("from_ladder") else app.convert("TInst", 1)
        errors = list(to_ladder["errors"]) if to_ladder else []
        to_il = None if errors else app.convert("TLDB", 0)
        if to_il:
            errors.extend(to_il["errors"])
        result = {"ok": not errors, "error_count": len(errors), "errors": errors, "warning_count": None,
                  "instruction_to_ladder": to_ladder, "ladder_to_instruction": to_il, "saved": False}
        if job.get("save_as") and not errors:
            app.save_as(job["save_as"])
            result["saved"] = True
        return result
    finally:
        app.close()


def main() -> int:
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    try:
        result = run(job)
    except Abort as e:
        result = {"ok": False, "error": str(e)}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
