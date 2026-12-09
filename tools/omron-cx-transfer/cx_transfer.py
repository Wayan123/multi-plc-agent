"""Background CX-Programmer runner: compare, download and mode change for one owned project.

Runs under Windows Python with pywinauto + pywin32 (see requirements-windows.txt).
It never moves the mouse and never uses pywinauto's menu_select(): that sends a
synchronous WM_COMMAND, and CX-Programmer 9.75 answers it with "Another
application has locked access to the PLC" on an online CP2E. Menu commands are
posted (PostMessage WM_COMMAND), dialog buttons get BM_CLICK, and every dialog is
classified before anything is pressed. Unknown dialogs stop the run untouched.

Usage (Windows):  python cx_transfer.py check   --config transfer.json
                  python cx_transfer.py compare --config transfer.json
                  python cx_transfer.py download --config transfer.json [--dry-run]
                  python cx_transfer.py mode --config transfer.json --to run
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

import win32api
import win32con
import win32event
import win32gui
import win32process
import win32ui
from pywinauto import Application
from pywinauto.controls.hwndwrapper import HwndWrapper

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transfer_logic import (ConfigError, PlanError, TransferConfig, classify_dialog, include_plan,  # noqa: E402
                            include_rows, load_config, mode_target, mode_word)

HERE = Path(__file__).resolve().parent
RUNS = Path(win32api.ExpandEnvironmentStrings(r"%LOCALAPPDATA%\multi-plc-agent\omron-cx-transfer\runs"))
BM_CLICK = 0x00F5
IDOK, IDCANCEL, IDYES, IDNO, ID_CLOSE = 1, 2, 6, 7, 2  # Omron message boxes use id 2 for a lone OK
CPU_TEXT_ID = 10414
INCLUDE_LIST_CLASS = "AfxWnd42"
EXIT_OK, EXIT_REFUSED, EXIT_STOPPED, EXIT_LOCK, EXIT_INPUT, EXIT_MISMATCH = 0, 2, 3, 4, 5, 6

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class Stop(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def last_input_tick() -> int:
    info = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    return info.dwTime


def idle_seconds() -> float:
    return ((kernel32.GetTickCount() - last_input_tick()) & 0xFFFFFFFF) / 1000


class Journal:
    def __init__(self, folder: Path):
        self.folder = folder
        self.path = folder / "journal.jsonl"
        self.shots = 0

    def log(self, event: str, **data) -> None:
        row = {"at_utc": datetime.now(timezone.utc).isoformat(), "event": event, **data}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(json.dumps(row, ensure_ascii=False), flush=True)


def capture(hwnd: int, client: bool) -> tuple[int, int, bytes]:
    """BGRA pixels of one window via PrintWindow (works when covered; no desktop capture)."""
    if client:
        left, top, right, bottom = win32gui.GetClientRect(hwnd)
        dc = win32gui.GetDC(hwnd)
    else:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        dc = win32gui.GetWindowDC(hwnd)
    width, height = right - left, bottom - top
    source = win32ui.CreateDCFromHandle(dc)
    memory = source.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(source, width, height)
    memory.SelectObject(bitmap)
    try:
        if not user32.PrintWindow(hwnd, memory.GetSafeHdc(), 1 if client else 2):
            raise RuntimeError("PrintWindow failed")
        return width, height, bitmap.GetBitmapBits(True)
    finally:
        win32gui.DeleteObject(bitmap.GetHandle())
        memory.DeleteDC()
        source.DeleteDC()
        win32gui.ReleaseDC(hwnd, dc)


def write_bmp(path: Path, width: int, height: int, bgra: bytes, box=None, scale: int = 1, pad: int = 0) -> None:
    """24-bit BMP of an optional crop, nearest-neighbour scaled and padded white."""
    x0, y0, x1, y1 = box or (0, 0, width, height)
    out_w, out_h = (x1 - x0) * scale + 2 * pad, (y1 - y0) * scale + 2 * pad
    stride = (out_w * 3 + 3) & ~3
    rows = []
    for oy in range(out_h - 1, -1, -1):
        sy = (oy - pad) // scale + y0
        line = bytearray(b"\xff" * stride)
        if pad <= oy < out_h - pad:
            for ox in range(pad, out_w - pad):
                i = (sy * width + (ox - pad) // scale + x0) * 4
                line[ox * 3:ox * 3 + 3] = bgra[i:i + 3]
        rows.append(bytes(line))
    data = b"".join(rows)
    header = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, out_w, out_h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(header + info + data)


def ocr(path: Path) -> str:
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                             str(HERE / "ocr.ps1"), "-Path", str(path)],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(f"Windows OCR failed: {result.stderr.strip()[:300]}")
    lines = json.loads(result.stdout.strip().splitlines()[-1] or "[]")
    return " ".join(lines if isinstance(lines, list) else [lines]).strip()


class Editor:
    """One CX-Programmer process started by this run; nothing else is touched."""

    def __init__(self, cfg: TransferConfig, journal: Journal):
        self.cfg, self.j = cfg, journal
        others = _cx_processes()
        if others:
            raise Stop(EXIT_REFUSED, f"CX-Programmer already running (pid {others}); close it normally first")
        project = journal.folder / cfg.project.name
        shutil.copy2(cfg.project, project)
        if _sha(project) != cfg.sha256:
            raise Stop(EXIT_REFUSED, "working copy hash differs from config sha256")
        self.app = Application(backend="win32").start(f'"{cfg.cxp_exe}" "{project}"', work_dir=str(Path(cfg.cxp_exe).parent))
        self.pid = self.app.process
        deadline = time.monotonic() + 60
        self.main = None
        while time.monotonic() < deadline and self.main is None:
            for hwnd in _top_windows(self.pid):
                if win32gui.GetClassName(hwnd) == "OMRON CX-Programmer" and project.stem in win32gui.GetWindowText(hwnd):
                    if win32gui.IsWindowEnabled(hwnd):
                        self.main = hwnd
            time.sleep(0.3)
        if self.main is None:
            raise Stop(EXIT_STOPPED, "CX-Programmer main window did not load the project")
        self.wrapper = self.app.window(handle=self.main).wrapper_object()
        journal.log("editor_started", pid=self.pid, project=str(project), sha256=cfg.sha256)

    # -- reading ---------------------------------------------------------
    def popups(self) -> list[int]:
        return [h for h in _top_windows(self.pid) if h != self.main and win32gui.GetClassName(h) == "#32770"]

    def describe(self, hwnd: int) -> dict:
        controls = []
        for child in _children(hwnd):
            if not win32gui.IsWindowVisible(child):
                continue
            wrapper = HwndWrapper(child)
            controls.append({"class": win32gui.GetClassName(child), "id": win32gui.GetDlgCtrlID(child),
                             "text": wrapper.window_text(), "enabled": bool(win32gui.IsWindowEnabled(child))})
        title = win32gui.GetWindowText(hwnd)
        kind = classify_dialog(title, [c["text"] for c in controls], [c["class"] for c in controls])
        return {"hwnd": hwnd, "title": title, "kind": kind, "controls": controls}

    def plc_node(self):
        roots = [r for t in self.wrapper.descendants(class_name="SysTreeView32") for r in t.roots()
                 if r.text() == self.cfg.project_tree_name]
        if len(roots) != 1:
            raise Stop(EXIT_STOPPED, f"project tree root {self.cfg.project_tree_name!r} not found once")
        nodes = [x for x in roots[0].children() if x.text().startswith(self.cfg.plc_name + "[")]
        if len(nodes) != 1:
            raise Stop(EXIT_STOPPED, f"PLC node {self.cfg.plc_name!r} not found once")
        return nodes[0]

    def mode(self) -> str | None:
        return mode_word(self.plc_node().text())

    def snapshot(self, hwnd: int, name: str) -> None:
        width, height, bgra = capture(hwnd, client=False)
        self.j.shots += 1
        write_bmp(self.j.folder / f"{self.j.shots:02d}-{name}.bmp", width, height, bgra)

    # -- acting ----------------------------------------------------------
    def command(self, path: str) -> None:
        if self.popups() or not win32gui.IsWindowEnabled(self.main):
            raise Stop(EXIT_STOPPED, f"editor busy before {path}")
        if path.startswith("PLC->"):
            self.plc_node().select()  # PLC commands are enabled only with the PLC node selected
            time.sleep(0.3)
        item = self.wrapper.menu_item(path)
        if not item.is_enabled():
            raise Stop(EXIT_STOPPED, f"menu {path} is disabled")
        win32gui.PostMessage(self.main, win32con.WM_COMMAND, item.item_id(), 0)
        self.j.log("command_posted", menu=path, command_id=item.item_id())

    def press(self, dialog: dict, control_id: int | None, text: str | None = None) -> None:
        """BM_CLICK one enabled button, matched by id and/or caption."""
        matches = [c for c in _children(dialog["hwnd"]) if win32gui.GetClassName(c) == "Button"
                   and (control_id is None or win32gui.GetDlgCtrlID(c) == control_id)
                   and win32gui.IsWindowVisible(c) and win32gui.IsWindowEnabled(c)
                   and (text is None or HwndWrapper(c).window_text().replace("&", "") == text)]
        if len(matches) != 1:
            raise Stop(EXIT_STOPPED, f"button {control_id} {text!r} not unique in {dialog['title']!r}")
        win32gui.PostMessage(matches[0], BM_CLICK, 0, 0)
        self.j.log("button_clicked", dialog=dialog["kind"], control_id=control_id, text=text)

    def wait_dialog(self, timeout: float, gone: int | None = None) -> dict | None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            current = [h for h in self.popups() if h != gone]
            if current:
                time.sleep(0.3)  # let the dialog finish drawing its texts
                current = [h for h in self.popups() if h != gone]
                if current:
                    return self.describe(current[0])
            time.sleep(0.2)
        return None

    def wait_progress(self, dialog: dict, timeout: float = 300) -> None:
        """Wait while a progress dialog is busy; return once it closes or shows a result."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if dialog["hwnd"] not in self.popups() or self.describe(dialog["hwnd"])["kind"] != "progress":
                return
            time.sleep(0.3)
        raise Stop(EXIT_STOPPED, f"{dialog['title']!r} still busy after {timeout:.0f}s")

    def wait_idle(self, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.popups() and win32gui.IsWindowEnabled(self.main):
                return
            time.sleep(0.2)
        raise Stop(EXIT_STOPPED, "editor did not return to idle")

    def expect(self, dialog: dict | None, *kinds: str) -> dict:
        if dialog is None:
            raise Stop(EXIT_STOPPED, f"expected {kinds} but no dialog appeared")
        self.j.log("dialog", kind=dialog["kind"], title=dialog["title"],
                   texts=[c["text"] for c in dialog["controls"] if c["text"]])
        self.snapshot(dialog["hwnd"], dialog["kind"])
        if dialog["kind"] == "access_lock":
            self.press(dialog, None, "OK")
            raise Stop(EXIT_LOCK, "CX-Programmer reported 'Another application has locked access to the PLC'")
        if dialog["kind"] not in kinds:
            raise Stop(EXIT_STOPPED, f"unexpected dialog {dialog['kind']!r} ({dialog['title']!r}); left open")
        return dialog

    def close(self) -> None:
        if self.popups():
            self.j.log("left_open", reason="dialog still visible; operator decides")
            return
        handle = win32api.OpenProcess(win32con.SYNCHRONIZE, False, self.pid)
        try:
            win32gui.PostMessage(self.main, win32con.WM_CLOSE, 0, 0)
            closed = win32event.WaitForSingleObject(handle, 15000) == 0
        finally:
            handle.Close()
        if not closed:
            dialog = self.wait_dialog(1)
            self.j.log("close_blocked", dialog=dialog and dialog["title"])
            return
        self.j.log("editor_closed", pid=self.pid)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cx_processes() -> list[int]:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CX-P.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return [int(row.split('","')[1]) for row in out.splitlines() if row.startswith('"CX-P.exe"')]


def _top_windows(pid: int) -> list[int]:
    found = []
    def visit(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
            found.append(hwnd)
        return True
    win32gui.EnumWindows(visit, None)
    return found


def _children(hwnd: int) -> list[int]:
    found = []
    win32gui.EnumChildWindows(hwnd, lambda h, _: found.append(h) or True, None)
    return found


# -- steps --------------------------------------------------------------------
def go_online(ed: Editor) -> None:
    node = ed.plc_node()
    if not node.text().endswith(" Offline"):
        raise Stop(EXIT_STOPPED, f"PLC node not offline at start: {node.text()!r}")
    ed.command("PLC->Work Online")
    dialog = ed.expect(ed.wait_dialog(15), "connect_confirm")
    body = " ".join(c["text"] for c in dialog["controls"])
    if ed.cfg.plc_name not in body or f"- {ed.cfg.connection}" not in body:
        ed.press(dialog, IDNO, "No")
        raise Stop(EXIT_REFUSED, f"connect prompt does not name {ed.cfg.plc_name} over {ed.cfg.connection}")
    ed.press(dialog, IDYES, "Yes")
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and ed.mode() is None:
        dialog = ed.wait_dialog(0.5)
        if dialog:
            ed.expect(dialog)  # any dialog while connecting is unexpected; stop on it
    if ed.mode() is None:
        raise Stop(EXIT_STOPPED, f"no online mode after connecting: {ed.plc_node().text()!r}")
    ed.j.log("online", mode=ed.mode(), node=ed.plc_node().text())


def check_identity(ed: Editor) -> None:
    ed.command("PLC->Edit->Information")
    dialog = ed.expect(ed.wait_dialog(10), "plc_information")
    cpu = [c["text"] for c in dialog["controls"] if c["id"] == CPU_TEXT_ID]
    ed.press(dialog, ID_CLOSE, "Close")
    ed.wait_idle(10)
    if cpu != [ed.cfg.cpu]:
        raise Stop(EXIT_REFUSED, f"PLC reports CPU {cpu}, config expects {ed.cfg.cpu!r}")
    ed.j.log("identity", cpu=cpu[0])


def set_include(ed: Editor, dialog: dict, kind: str) -> None:
    lists = [c for c in _children(dialog["hwnd"]) if win32gui.GetClassName(c) == INCLUDE_LIST_CLASS]
    if len(lists) != 1:
        raise Stop(EXIT_STOPPED, "Include list not found once")
    hwnd = lists[0]
    width, height, bgra = capture(hwnd, client=True)
    rows = include_rows(width, height, bgra)
    labels = {}
    for index, (x0, top, x1, bottom, _) in enumerate(rows[:2]):
        crop = ed.j.folder / f"include-row{index}.bmp"
        write_bmp(crop, width, height, bgra, (x1 + 6, max(0, top - 2), min(width, x1 + 150), min(height, bottom + 4)), 4, 20)
        labels[index] = ocr(crop).replace(" ", "")
    states = [row[4] for row in rows]
    try:
        toggles = include_plan(states, labels, ed.cfg.include, kind)
    except PlanError as error:
        raise Stop(EXIT_STOPPED, str(error)) from error
    ed.j.log("include_observed", labels=labels, states=states, toggles=toggles)
    for row in toggles:
        # The owner-drawn tree ignores posted clicks on the checkbox itself. A posted
        # click on the label selects the row; Space then toggles the selected row.
        x0, top, x1, bottom, _ = rows[row]
        lparam = ((top + bottom) // 2) << 16 | (x1 + 40)
        win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
        win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
        time.sleep(0.3)
        win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, win32con.VK_SPACE, 0x00390001)
        win32gui.PostMessage(hwnd, win32con.WM_KEYUP, win32con.VK_SPACE, 0xC0390001)
        time.sleep(0.4)
        now = include_rows(*capture(hwnd, client=True))
        if now[row][4] == rows[row][4] or [r[4] for i, r in enumerate(now) if i != row] != [r[4] for i, r in enumerate(rows) if i != row]:
            raise Stop(EXIT_STOPPED, f"toggling Include row {row} did not change exactly that row")
        rows = now
    final = [row[4] for row in include_rows(*capture(hwnd, client=True))]
    if include_plan(final, labels, ed.cfg.include, kind):
        raise Stop(EXIT_STOPPED, f"Include list did not reach the {ed.cfg.include} state: {final}")
    ed.j.log("include_set", policy=ed.cfg.include, states=final)


def compare(ed: Editor) -> None:
    ed.command("PLC->Transfer->Compare with PLC")
    options = ed.expect(ed.wait_dialog(10), "compare_options")
    set_include(ed, options, "compare")
    ed.press(options, IDOK, "OK")
    result, gone = None, options["hwnd"]
    while True:  # progress window, then the same result in the progress window and a message box
        dialog = ed.wait_dialog(120 if result is None else 3, gone=gone)
        if dialog is None:
            break
        dialog = ed.expect(dialog, "progress", "compare_ok", "compare_mismatch")
        gone = None
        if dialog["kind"] == "progress":
            ed.wait_progress(dialog)
            continue
        if result not in (None, dialog["kind"]):
            raise Stop(EXIT_STOPPED, "conflicting compare results")
        result = dialog["kind"]
        ed.press(dialog, None, "OK")
        deadline = time.monotonic() + 5
        while dialog["hwnd"] in ed.popups() and time.monotonic() < deadline:
            time.sleep(0.2)
    ed.wait_idle(10)
    if result != "compare_ok":
        raise Stop(EXIT_MISMATCH, f"Compare with PLC did not report success ({result})")
    ed.j.log("compare_ok")


def answer_mode_prompt(ed: Editor, dialog: dict, wanted: str) -> None:
    target = mode_target([c["text"] for c in dialog["controls"]])
    if target == wanted:
        ed.press(dialog, IDYES, "Yes")
    else:
        ed.press(dialog, IDNO, "No")
        ed.j.log("mode_prompt_declined", asked=target, wanted=wanted)


def change_mode(ed: Editor, to: str) -> None:
    if ed.mode() == to:
        return
    if not ed.cfg.allow_mode_change:
        raise Stop(EXIT_REFUSED, f"mode change to {to} needs allow_mode_change: true")
    guard_input(ed, f"mode change to {to}")
    ed.command(f"PLC->Operating Mode->{to.capitalize()}")
    dialog = ed.expect(ed.wait_dialog(10), "mode_confirm")
    if mode_target([c["text"] for c in dialog["controls"]]) != to:
        ed.press(dialog, IDNO, "No")
        raise Stop(EXIT_STOPPED, f"mode prompt does not ask for {to}")
    ed.press(dialog, IDYES, "Yes")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline and ed.mode() != to:
        time.sleep(0.3)
    if ed.mode() != to:
        raise Stop(EXIT_STOPPED, f"PLC did not reach {to}: {ed.plc_node().text()!r}")
    ed.j.log("mode", mode=to)


def guard_input(ed: Editor, step: str) -> None:
    idle = idle_seconds()
    if idle < ed.cfg.input_idle_seconds:
        raise Stop(EXIT_INPUT, f"keyboard/mouse used {idle:.1f}s ago; hands off the PC before {step}")


def download(ed: Editor, dry_run: bool) -> None:
    if ed.mode() != "program" and not ed.cfg.allow_mode_change:
        raise Stop(EXIT_REFUSED, "PLC is not in PROGRAM; download needs allow_mode_change: true")
    ed.command("PLC->Transfer->To PLC")
    options = ed.expect(ed.wait_dialog(10), "download_options")
    set_include(ed, options, "download")
    if dry_run:
        ed.press(options, IDCANCEL, "Cancel")
        ed.wait_idle(10)
        ed.j.log("dry_run_cancelled")
        return
    try:
        guard_input(ed, "download")
    except Stop:
        ed.press(options, IDCANCEL, "Cancel")
        raise
    ed.press(options, IDOK, "OK")
    done = confirmed = False
    gone = options["hwnd"]
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        dialog = ed.wait_dialog(5, gone=gone)
        if dialog is None:
            if done and not ed.popups() and win32gui.IsWindowEnabled(ed.main):
                break
            continue
        dialog = ed.expect(dialog, "state_confirm", "mode_confirm", "progress", "download_ok", "download_failed")
        if dialog["kind"] == "download_failed":
            raise Stop(EXIT_STOPPED, "CX-Programmer reported a failed download; dialog left open")
        gone = None
        if dialog["kind"] == "state_confirm":
            if confirmed or done:
                ed.press(dialog, IDNO, "No")
                raise Stop(EXIT_STOPPED, "second 'affect the state of the connected PLC' prompt; declined")
            ed.press(dialog, IDYES, "Yes")
            confirmed = True
        elif dialog["kind"] == "progress":
            ed.wait_progress(dialog)
        elif dialog["kind"] == "mode_confirm":
            wanted = "program" if not done else ed.cfg.after_download
            answer_mode_prompt(ed, dialog, wanted)
        else:
            ed.press(dialog, None, "OK")
            done = True
    if not done:
        raise Stop(EXIT_STOPPED, "no download-complete message observed")
    while True:  # CX-Programmer may ask to return to the previous mode after the download
        dialog = ed.wait_dialog(3)
        if dialog is None:
            break
        answer_mode_prompt(ed, ed.expect(dialog, "mode_confirm"), ed.cfg.after_download)
    ed.wait_idle(15)
    ed.j.log("download_ok", mode=ed.mode())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["check", "compare", "download", "mode"])
    parser.add_argument("--config", required=True)
    parser.add_argument("--dry-run", action="store_true", help="download: verify options, then Cancel")
    parser.add_argument("--to", choices=["program", "monitor", "run"], help="mode: target mode")
    args = parser.parse_args()
    try:
        cfg = load_config(args.config)
    except ConfigError as error:
        print(json.dumps({"event": "refused", "reason": str(error)}))
        return EXIT_REFUSED
    folder = RUNS / datetime.now().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    journal = Journal(folder)
    journal.log("start", action=args.action, dry_run=args.dry_run, config=args.config, include=cfg.include,
                runner="cx_transfer.py", trigger="PostMessage WM_COMMAND / BM_CLICK")
    if not cfg.project.is_file() or _sha(cfg.project) != cfg.sha256:
        journal.log("refused", reason="project missing or sha256 mismatch")
        return EXIT_REFUSED
    if args.action == "download" and not (cfg.allow_download or args.dry_run):
        journal.log("refused", reason="download needs allow_download: true in the config (or --dry-run)")
        return EXIT_REFUSED
    if args.action == "mode" and not args.to:
        journal.log("refused", reason="mode needs --to")
        return EXIT_REFUSED
    if args.action == "check":
        journal.log("check_ok", cx_running=_cx_processes(), idle_seconds=round(idle_seconds(), 1))
        return EXIT_OK
    kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)  # stay awake during the run
    ed = None
    code = EXIT_OK
    try:
        ed = Editor(cfg, journal)
        go_online(ed)
        check_identity(ed)
        if args.action == "compare":
            compare(ed)
        elif args.action == "mode":
            change_mode(ed, args.to)
        else:
            download(ed, args.dry_run)
            if not args.dry_run:
                compare(ed)
                change_mode(ed, cfg.after_download)
        journal.log("done", mode=ed.mode())
    except Stop as stop:
        code = stop.code
        journal.log("stopped", code=stop.code, reason=str(stop))
    finally:
        kernel32.SetThreadExecutionState(0x80000000)
        if ed is not None:
            ed.close()
        journal.log("evidence", folder=str(folder))
    return code


if __name__ == "__main__":
    sys.exit(main())
