"""Drive Omron Sysmac Studio 1.47 (WPF) through UI Automation.

Run with a Windows Python that has pywinauto + pywin32:
    python sysmac_gui.py job.json        -> prints one JSON line

Ops: {"op": "import", "xml": path, "program": name, "project_name"?, "device"?}  replace/add one program
     {"op": "build"}                                                             check + build, counts
     {"op": "read", "program": name}                                             saved ladder and task

Notes proven on 1.47:
- SysmacStudio.exe restarts itself elevated through UAC unless started with "-elevate"
  on this installation. An elevated instance is unreachable for
  UIA/input from a normal process (UIPI), so this driver starts and only talks to a
  non-elevated instance it can see.
- Everything goes through UIA patterns, win32 tree messages or WM_SETTEXT/WM_COMMAND on the
  common file dialog. No global mouse or keyboard input is used.
- After File > Save the project lives in C:\\OMRON\\Data\\Solution\\<id>\\; each ladder section is
  a JSON listing file that is returned for read-back.
"""
from __future__ import annotations

import json
import shutil
from uuid import uuid4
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
from pywinauto import Desktop  # noqa: E402
from pywinauto.controls.common_controls import TreeViewWrapper  # noqa: E402
from pywinauto.uia_defines import IUIA  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from saved import controller, read_program  # noqa: E402  (driver runs as a script, not as a package)

DEFAULT_EXE = r"C:\Program Files\OMRON\Sysmac Studio\SysmacStudio.exe"
SOLUTIONS = Path(r"C:\OMRON\Data\Solution")
IUIA_ = IUIA()
WALKER = IUIA_.iuia.RawViewWalker


class Abort(Exception):
    pass


def _elevated(pid: int) -> bool:
    import win32security
    try:
        h = win32api.OpenProcess(0x1000, False, pid)
        t = win32security.OpenProcessToken(h, win32con.TOKEN_QUERY)
        return bool(win32security.GetTokenInformation(t, win32security.TokenElevation))
    except Exception:
        return True


def _sysmac_pids() -> list[int]:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq SysmacStudio.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return [int(line.split('","')[1]) for line in out.splitlines() if line.startswith('"')]


def wait_for(check, description, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = check()
        if value:
            return value
        time.sleep(0.3)
    raise Abort(f"Timed out waiting for {description}")


def select_exact(combo, value: str) -> None:
    combo.expand()
    matches = wait_for(lambda: [item for item in combo.descendants(control_type="ListItem")
                                if item.element_info.name == value], f"exact option {value!r}", 5)
    if len(matches) != 1:
        raise Abort(f"Ambiguous option {value!r}")
    matches[0].iface_selection_item.Select()
    combo.collapse()


class Sysmac:
    def __init__(self, job: dict):
        session = job.get("session")
        if session:
            self.pid = session["pid"]
            self.project = session["project"]
            self.device = session["device"]
            self.folder = SOLUTIONS / session["id"]
            if _sysmac_pids() != [self.pid] or _elevated(self.pid):
                raise Abort("The session-owned Sysmac instance is no longer available alone")
            if job.get("project_name") not in (None, self.project) or job.get("device", self.device) != self.device:
                raise Abort("Project or CPU differs from the session-owned project")
            self.check_project()
            return
        if job["op"] != "import" or _sysmac_pids():
            raise Abort("Start a new write session with Sysmac Studio closed")
        self.project = job.get("project_name") or f"Mpa_{uuid4().hex[:12]}"
        self.device = job["device"]
        process = subprocess.Popen([job.get("exe") or DEFAULT_EXE, "-elevate"], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.pid = process.pid
        wait_for(lambda: self._ready(self.pid), "the new Sysmac start page", 180)
        if _elevated(self.pid) or _sysmac_pids() != [self.pid] or self.project_open():
            raise Abort("Expected only the new non-elevated Sysmac start page")
        before = set(SOLUTIONS.iterdir())
        self.new_project(self.project, self.device)
        self.save()
        fresh = [d for d in SOLUTIONS.iterdir() if d not in before and (d / f"{d.name}.oem").is_file()]
        if len(fresh) != 1:
            raise Abort("Cannot identify a unique newly created Sysmac solution")
        self.folder = fresh[0]
        self.check_project()

    def check_project(self) -> None:
        if not self.project_open() or not self.main().window_text().startswith(self.project + " - "):
            raise Abort("Expected the session-owned project in Sysmac Studio")
        controller(self.folder, self.project, self.device)

    def _ready(self, pid: int) -> bool:
        for w in Desktop(backend="uia").windows(process=pid):
            if any(d.element_info.automation_id in ("NewProjectToggle", "MainMenu") for d in w.descendants()):
                return True
        return False

    def main(self):
        for _ in range(20):
            for w in Desktop(backend="uia").windows(process=self.pid):
                if "Sysmac Studio" in (w.element_info.name or ""):
                    return w
            time.sleep(0.5)
        raise Abort("Sysmac Studio window not found")

    def find(self, root=None, **kw):
        keys = {"auto": "automation_id", "name": "name", "type": "control_type", "cls": "class_name"}
        for d in [root or self.main()] + (root or self.main()).descendants():
            if all(getattr(d.element_info, keys[k]) == v for k, v in kw.items()):
                return d
        return None

    def menu(self, *path: str) -> None:
        cur = self.main()
        for i, name in enumerate(path):
            items = [d for d in cur.descendants(control_type="MenuItem") if d.element_info.name == name]
            if not items:
                raise Abort(f"menu item {name!r} not found")
            if i < len(path) - 1:
                items[0].expand(); time.sleep(1.0); cur = items[0]
            else:
                if not items[0].is_enabled():
                    raise Abort(f"menu item {name!r} is disabled")
                items[0].invoke()

    def msgbox(self, press: str | None = None):
        for d in self.main().children():
            if d.element_info.control_type == "Window" and d.element_info.automation_id == "MessageBoxView":
                text = "\n".join(p.element_info.name for p in d.descendants(control_type="Pane") if p.element_info.name)
                buttons = d.descendants(control_type="Button")
                if press:
                    for b in buttons:
                        if b.element_info.name == press:
                            b.invoke(); break
                return text, [b.element_info.name for b in buttons if b.element_info.name]
        return None

    def wait_msgbox(self, timeout: float = 120):
        end = time.time() + timeout
        while time.time() < end:
            mb = self.msgbox()
            if mb:
                return mb
            time.sleep(1)
        return None

    # --- project ---------------------------------------------------------------
    def project_open(self) -> bool:
        return self.find(auto="MainMenu") is not None and self.find(auto="SolutionTreeView") is not None

    def new_project(self, name: str, device: str) -> None:
        family, _, model = device.partition("-")
        toggle = self.find(auto="NewProjectToggle")
        if toggle is None:
            raise Abort("start page not shown; close the open project first")
        toggle.select(); time.sleep(2)
        props = self.find(cls="SolutionPropertiesView")
        [c for c in props.children() if c.element_info.control_type == "Edit"][0].set_edit_text(name)
        view = self.find(cls="InsertDeviceView")

        def combos():
            return [c for c in view.children() if c.element_info.control_type == "ComboBox"]
        select_exact(combos()[1], family)
        wait_for(lambda: combos()[1].selected_text() == family, "controller family")
        select_exact(combos()[2], model)
        wait_for(lambda: [c.selected_text() for c in combos()[1:3]] == [family, model], "controller model")
        self.find(auto="CreateButton").invoke()
        end = time.time() + 180
        while time.time() < end and not self.project_open():
            time.sleep(2)
        if not self.project_open():
            raise Abort("project was not created")
        time.sleep(5)

    def tree(self):
        t = self.find(auto="SolutionTreeView")
        tv = TreeViewWrapper(t.element_info.handle)
        out = []

        def walk(it, path):
            p = path + [it.text().strip()]
            out.append(("/".join(p), it))
            for c in it.children():
                walk(c, p)
        for r in tv.roots():
            walk(r, [])
        return out

    def programs(self) -> list[str]:
        pre = "Programming/POUs/Programs/"
        return [p[len(pre):] for p, _ in self.tree() if p.startswith(pre) and "/" not in p[len(pre):]]

    def delete_program(self, name: str) -> None:
        for p, it in self.tree():
            if p == "Programming/POUs/Programs/" + name:
                it.select(); time.sleep(0.5)
                self.menu("Edit", "Delete")
                mb = self.wait_msgbox(10)
                if not mb or "delete" not in mb[0].lower():
                    raise Abort(f"unexpected prompt deleting {name}: {mb}")
                self.msgbox("Yes"); time.sleep(2)
                return

    def save(self) -> None:
        f = [d for d in self.main().descendants(control_type="MenuItem") if d.element_info.automation_id == "_File"][0]
        f.expand(); time.sleep(1.2)
        [d for d in f.descendants(control_type="MenuItem") if d.element_info.name == "Save"][0].invoke()
        time.sleep(6)

    def file_dialog(self, path: str, timeout: float = 15) -> None:
        end = time.time() + timeout
        dlg = None
        while time.time() < end and not dlg:
            found = []
            win32gui.EnumWindows(lambda h, _: found.append(h) if win32gui.GetClassName(h) == "#32770" and win32gui.IsWindowVisible(h)
                                 and win32process.GetWindowThreadProcessId(h)[1] == self.pid else None, None)
            dlg = found[0] if found else None
            time.sleep(0.3)
        if not dlg:
            raise Abort("file dialog not found")
        edits = []
        win32gui.EnumChildWindows(dlg, lambda h, _: edits.append(h) if win32gui.GetClassName(h) == "Edit" else None, None)
        target = next((h for h in edits if 1148 in (win32gui.GetDlgCtrlID(win32gui.GetParent(win32gui.GetParent(h))),
                                                     win32gui.GetDlgCtrlID(win32gui.GetParent(h))) or win32gui.GetDlgCtrlID(h) == 1152), edits[0])
        win32gui.SendMessage(target, win32con.WM_SETTEXT, 0, path)
        time.sleep(0.3)
        win32gui.SendMessage(dlg, win32con.WM_COMMAND, 1, win32gui.GetDlgItem(dlg, 1))
        time.sleep(1.5)

    # --- output / build panes ---------------------------------------------------
    def _pane(self, auto: str):
        return self.main().element_info.element.FindFirst(4, IUIA_.iuia.CreatePropertyCondition(30011, auto))

    def _container(self):
        return WALKER.GetParentElement(self._pane("buildWindowsViewWindow"))

    def _raw(self, elem, depth: int = 12):
        out = []

        def walk(e, lvl):
            try:
                out.append((lvl, e.CurrentLocalizedControlType, e.CurrentName or ""))
            except Exception:
                return
            if lvl < depth:
                c = WALKER.GetFirstChildElement(e)
                while c:
                    walk(c, lvl + 1); c = WALKER.GetNextSiblingElement(c)
        walk(elem, 0)
        return out

    def _select_tab(self, auto: str) -> None:
        import comtypes.gen.UIAutomationClient as UIA
        self._pane(auto).GetCurrentPattern(10010).QueryInterface(UIA.IUIAutomationSelectionItemPattern).Select()
        time.sleep(1)

    def log_lines(self) -> list[str]:
        # the two tab panes swap content in the UIA tree; pick the one holding the log list
        for tab in ("buildWindowsViewWindow", "outputWindowsViewWindow"):
            self._select_tab(tab)
            items = self._raw(self._container())
            if any(t == "list view" for _, t, _ in items):
                return [n for _, t, n in items if t == "text" and n and n != "Title"]
        return []

    def build_messages(self) -> dict:
        for tab in ("outputWindowsViewWindow", "buildWindowsViewWindow"):
            self._select_tab(tab)
            items = self._raw(self._container())
            if any(t == "datagrid" for _, t, _ in items):
                break
        counts = {}
        for i, (_, t, n) in enumerate(items):
            if t == "text" and n in ("Errors", "Warnings") and items[i - 1][1] == "text" and items[i - 1][2].isdigit():
                counts[n.lower()] = int(items[i - 1][2])
        rows, row, lvl = [], None, 0
        for level, t, n in items:
            if t == "dataitem":
                if row is not None:
                    rows.append(row)
                row, lvl = [], level
            elif row is not None and level > lvl and t == "text" and n:
                row.append(n)
            elif row is not None and level <= lvl:
                rows.append(row); row = None
        if row is not None:
            rows.append(row)
        messages = [{"description": r[1], "program": r[2], "location": r[3]} for r in rows if len(r) >= 4]
        return {"errors": counts.get("errors"), "warnings": counts.get("warnings"), "messages": messages}

    # --- operations ------------------------------------------------------------
    def xml_import(self, path: str) -> dict:
        self.menu("Tools", "IEC 61131-10 XML", "Import...")
        dlg = None
        for _ in range(30):
            mb = self.msgbox()
            if mb and "saved" in mb[0]:
                self.msgbox("Yes"); time.sleep(4)
            dlg = next((d for d in self.main().children() if d.element_info.name == "IEC 61131-10 XML Import"), None)
            if dlg:
                break
            time.sleep(0.5)
        if dlg is None:
            raise Abort("IEC 61131-10 XML Import dialog did not open")
        self.find(dlg, auto="FilePathArea_ShowSelectFileDialogButton").invoke()
        self.file_dialog(path)
        shown = self.find(dlg, auto="FilePathArea_FilePath").get_value()
        if Path(shown).name != Path(path).name:
            raise Abort(f"file dialog did not select {path} (shows {shown!r})")
        self.find(dlg, auto="OkButton").invoke()
        mb = self.wait_msgbox(180)
        if mb is None:
            raise Abort("import did not finish")
        text = mb[0]
        if "completed" in text or "failed" in text:
            self.msgbox("OK")
        else:
            raise Abort(f"unexpected prompt during import: {mb}")
        time.sleep(1)
        log = self.log_lines()
        start = max((i for i, s in enumerate(log) if s.startswith("IEC 61131-10 XML Import started")), default=0)
        return {"imported": "completed" in text, "message": text.replace("\r", ""), "log": log[start:]}

    def build(self) -> dict:
        self.menu("Project", "Check All Programs"); time.sleep(10)
        result = self.build_messages()
        if result["errors"] == 0:
            self.menu("Project", "Build Controller"); time.sleep(15)
            result = self.build_messages()
        result["ok"] = result["errors"] == 0
        return result

    def _open_task_settings(self) -> None:
        group = "Configurations and Setup"
        items = dict(self.tree())
        parent, settings = items[group], items[group + "/Task Settings"]

        def send_key(item, key):
            item.ensure_visible()
            item.select()
            wait_for(item.is_selected, "selected task tree node")
            handle = item.tree_ctrl.handle
            scan = win32api.MapVirtualKey(key, 0) << 16
            if key == win32con.VK_RIGHT:
                scan |= 1 << 24  # Extended key, not the numeric keypad.
            win32gui.PostMessage(handle, win32con.WM_KEYDOWN, key, scan | 1)
            win32gui.PostMessage(handle, win32con.WM_KEYUP, key, scan | 0xC0000001)

        if not parent.is_expanded():
            send_key(parent, win32con.VK_RIGHT)
            wait_for(parent.is_expanded, "expanded Configurations and Setup")
        send_key(settings, win32con.VK_RETURN)

    def bindings(self, program: str) -> list[str]:
        return [p for p, _ in self.tree() if p.startswith("Programming/Tasks/") and p.endswith("/" + program)]

    def assign(self, program: str) -> None:
        expected = [f"Programming/Tasks/PrimaryTask/{program}"]
        current = self.bindings(program)
        if current == expected:
            return
        if current:
            raise Abort("Program already assigned to another task")
        self._open_task_settings()
        tab = wait_for(lambda: self.find(cls="BaseTaskPOUSetting"), "Program Assignment Settings")
        tab.parent().invoke()
        panel = self.find(name="Task Settings", type="Pane")

        def primary_groups():
            return [group for group in panel.descendants(class_name="Expander")
                    if any(t.element_info.name == "PrimaryTask" for t in group.descendants(control_type="Text"))]

        primary, = wait_for(primary_groups, "PrimaryTask assignment table")
        add, = [b for b in primary.children(control_type="Button")
                if b.element_info.element.CurrentHelpText == "Add Program"]
        listing, = primary.children(control_type="List")

        def rows():
            return listing.children(control_type="ListItem")

        before = len(rows())
        add.invoke()
        wait_for(lambda: len(rows()) == before + 1, "a new program row")
        choice, startup = rows()[-1].descendants(control_type="ComboBox")
        if choice.selected_text() or startup.selected_text() != "Run":
            raise Abort("Expected a blank new program row with initial status Run")
        select_exact(choice, program)
        wait_for(lambda: self.bindings(program) == expected, "PrimaryTask program assignment")

    def reopen(self) -> None:
        self.check_project()
        self.menu("File", "Close")
        toggle = wait_for(lambda: not self.project_open() and self.find(auto="OpenProjectToggle"),
                          "closed project", 60)
        toggle.select()
        field = wait_for(lambda: self.find(auto="FilterTextBox"), "project filter")
        field.set_edit_text(self.project)
        listing = wait_for(lambda: self.find(auto="SolutionsListView"), "saved projects")
        def matching_rows():
            matches = []
            for row in listing.descendants(control_type="DataItem"):
                cells = row.descendants(control_type="Text")
                if cells and cells[0].element_info.name == self.project:
                    matches.append(row)
            return matches

        items = wait_for(matching_rows, "the saved project")
        if len(items) != 1:
            raise Abort("Project name is ambiguous; refusing to open another solution")
        items[0].iface_selection_item.Select()
        button = self.find(auto="OpenSolutionButton")
        wait_for(lambda: items[0].is_selected() and button.is_enabled(), "selected project")
        button.invoke()
        wait_for(self.project_open, "reopened project", 180)
        self.check_project()

    def read(self, program: str) -> dict:
        self.check_project()
        saved = read_program(self.folder, self.project, self.device, program)
        saved["task_bound"] = saved["task_bound"] and self.bindings(program) == [f"Programming/Tasks/PrimaryTask/{program}"]
        return saved


def run(job: dict) -> dict:
    sm = Sysmac(job)
    op = job["op"]
    if op == "import":
        program = job["program"]
        created = not job.get("session")
        replaced = program in sm.programs()
        backup = None
        if replaced:
            if not (created and program == "Program0"):
                if not job.get("overwrite"):
                    raise Abort("Program already exists; explicit overwrite required")
                assigned = [p for p, _ in sm.tree() if p.startswith("Programming/Tasks/PrimaryTask/")]
                if not sm.read(program)["task_bound"] or assigned[-1] != f"Programming/Tasks/PrimaryTask/{program}":
                    raise Abort("Cannot replace without changing task order or initial status")
                backup = SOLUTIONS.parent / "MultiPlcBackups" / (sm.folder.name + ".bak")
                if backup.exists():
                    raise Abort("A backup already exists for this solution; refusing to overwrite it")
                sm.save()
                shutil.copytree(sm.folder, backup)
            sm.delete_program(program)
        res = sm.xml_import(job["xml"])
        res.update({"created_project": created, "replaced_program": replaced, "programs": sm.programs(),
                    "backup": str(backup) if backup else None})
        if res["imported"]:
            sm.assign(program)
            sm.save()
            sm.reopen()
            res["saved_closed_reopened"] = True
            res["build"] = sm.build()
            res.update(sm.read(program))
            res["session"] = {"pid": sm.pid, "id": sm.folder.name, "project": sm.project, "device": sm.device}
        res["ok"] = bool(res["imported"] and res["build"]["ok"] and res["task_bound"])
        return res
    if op == "build":
        return sm.build()
    if op == "read":
        saved = sm.read(job["program"])
        return {"ok": bool(saved["sections"] and saved["task_bound"]), **saved}
    raise Abort(f"unknown op {op}")


def main() -> int:
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    try:
        result = run(job)
    except Abort as e:
        result = {"ok": False, "error": str(e)}
    except Exception as e:  # report driver crashes as data for the server
        result = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
