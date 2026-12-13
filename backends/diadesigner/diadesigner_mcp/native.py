"""English DIADesigner 1.15.0.334. Import only for attended Windows jobs."""
from __future__ import annotations

import ctypes
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import win32api
import win32event
import win32gui
import win32process
from pywinauto import keyboard, mouse
from pywinauto.controls.uiawrapper import UIAWrapper
from pywinauto.uia_defines import IUIA
from pywinauto.uia_element_info import UIAElementInfo

from .project import DEVICE, PROJECT, plain

EXE = Path(r'C:\Program Files (x86)\Delta Industrial Automation\DIAStudio\DIADesigner 1.15\DIADesigner.exe')
CPU = f'{PROJECT}.{DEVICE} (DVP28SV3)'
PROGRAMMING = CPU + '.Programming'
TITLE = re.compile(r'DIADesigner 1\.15\.0\s+-\s+' + PROJECT + r'\s*\*?')


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def wait(probe, label, seconds=12):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = probe()
        if value:
            return value
        time.sleep(.15)
    raise TimeoutError(f'DIADesigner did not reach {label}')


def wrap(element):
    return UIAWrapper(UIAElementInfo(element))


def find(parent, value, prop=30011):
    # Query UIA in the target process rather than walking the whole WPF tree.
    condition = IUIA().iuia.CreatePropertyCondition(prop, value)
    items = parent.element_info.element.FindAll(4, condition)
    return [wrap(items.GetElement(i)) for i in range(items.Length)]


def one(items, label):
    matches = [a for a in items if a.is_visible()]
    require(len(matches) == 1, f'Expected one visible {label}, found {len(matches)}')
    return matches[0]


def control(parent, aid):
    return one(find(parent, aid), aid)


def named(parent, name):
    return one(find(parent, name, 30005), name)


def button(parent, label):
    return one([a for a in find(parent, label, 30005) if a.element_info.control_type == 'Button'], label)


def no_editor():
    processes = subprocess.check_output([r'C:\Windows\System32\tasklist.exe', '/FI',
                                         'IMAGENAME eq DIADesigner.exe', '/FO', 'CSV', '/NH'], timeout=10)
    require(b'diadesigner.exe' not in processes.lower(), 'Close the existing DIADesigner session first')


@contextmanager
def desktop():
    mutex = win32event.CreateMutex(None, False, r'Local\MultiPlcAgent_DIADesigner')
    require(win32event.WaitForSingleObject(mutex, 0) in (0, 128), 'Another SV3 job is active')
    try:
        version = win32api.GetFileVersionInfo(str(EXE), '\\')
        require((version['FileVersionMS'], version['FileVersionLS']) == ((1 << 16) + 15, 334),
                'Expected DIADesigner 1.15.0.334')
        user = ctypes.windll.user32
        user.SetProcessDPIAware()
        idle = (ctypes.c_uint32 * 2)(8, 0)
        require(user.GetLastInputInfo(idle) and (win32api.GetTickCount() - idle[1]) % 2**32 >= 3000,
                'Hands off: leave the desktop idle for at least three seconds')
        no_editor()
        yield
    finally:
        win32event.ReleaseMutex(mutex)
        mutex.Close()


class Editor:
    def __init__(self, directory: Path, *, create=False):
        self.directory = directory
        project = directory / (PROJECT + '.diade')
        args = [str(EXE)] if create else [str(EXE), str(project)]
        self.process = subprocess.Popen(args, cwd=directory.parent, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.pid = self.process.pid
        if create:
            self._new_project()
        self.hwnd = wait(self._window, 'owned project window', 120)
        self.main = wrap(self.hwnd)
        if create:
            wait(project.is_file, 'new project in requested directory', 30)
            # New Project enters Advance automatically; opening a file starts in Basic.
            self._add_device()
        else:
            wait(lambda: find(self.main, 'RowData.Row.ProjectPath'), 'recent project path', 30)
            rows = find(self.main, 'RowData.Row.ProjectPath')
            require(Path(rows[0].window_text().split(', Item:')[0]) == directory, 'Wrong active project directory')
            self.invoke(control(self.main, 'ADVButton'))
        wait(lambda: find(self.main, CPU), 'DVP28SV3 device', 45)
        self.check_main()
        for ident, child in ((CPU, PROGRAMMING), (PROGRAMMING, PROGRAMMING + '.Programs')):
            self._expand(ident, child)
        programs = PROGRAMMING + '.Programs'
        if create:
            self._add_program(programs)
        else:
            self._expand(programs, programs + '.MAIN_Digital')
            self.click(programs + '.MAIN_Digital')
        wait(lambda: find(self.main, 'CanvasScroll'), 'MAIN_Digital LD canvas', 45)
        self.offline()
        grid = control(self.main, 'grid')
        require(find(grid, 'VariableClass', 30005) and not grid.descendants(control_type='DataItem'),
                'Expected empty local declaration table for direct devices')

    def _expand(self, ident, child):
        item = control(self.main, ident)
        if item.iface_expand_collapse.CurrentExpandCollapseState == 0:
            item.expand()
        wait(lambda: find(self.main, child), child)

    def _fields(self, window, values, expected):
        self.foreground()
        for key, value in values.items():
            control(window, key).iface_value.SetValue(value)
        for key, value in {**values, **expected}.items():
            require(control(window, key).iface_value.CurrentValue.rstrip() == value, f'Unexpected {key}')

    def _new_project(self):
        def launcher():
            require(self.process.poll() is None, 'DIADesigner exited before New Project')
            hwnd = win32gui.GetForegroundWindow()
            if hwnd and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid:
                buttons = [a for a in find(wrap(hwnd), 'New Project', 30005)
                           if a.element_info.control_type == 'Button' and a.is_visible()]
                if buttons:
                    return one(buttons, 'New Project')
        self.invoke(wait(launcher, 'New Project launcher', 90))

        def wizard():
            hwnd = win32gui.GetForegroundWindow()
            if hwnd and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid and (
                    win32gui.GetWindowText(hwnd).strip() == 'DIADesigner 1.15.0'):
                window = wrap(hwnd)
                if find(window, 'NameTextBox'):
                    return window
        window = wait(wizard, 'standard project wizard', 120)
        self._fields(window, {'NameTextBox': PROJECT, 'PathTextBox': str(self.directory.parent)},
                     {'ProjectTypeTextBox': 'Standard Project', 'AuthorTextBox': '',
                      'CompanyTextBox': '', 'DescriptionTextBox': ''})
        require(not self.directory.exists() and not self.directory.is_symlink(), 'Destination exists')
        self.invoke(control(window, 'OkBtn'))

    def _dialog(self, title):
        wait(lambda: win32gui.GetWindowText(win32gui.GetForegroundWindow()) == title, title, 30)
        return wrap(self.foreground())

    def _add_device(self):
        wait(lambda: any(a.is_visible() and a.is_enabled() for a in find(self.main, 'BOP_NewDevice')),
             'Add Device command', 45)
        self.check_main()
        self.invoke(control(self.main, 'BOP_NewDevice'))
        window = self._dialog('Add Device')
        for label in ('DVP', 'DVP-S III', 'DVP28SV3'):
            wait(lambda: find(window, label, 30005), label)
            item = named(window, label).parent()
            require(item.element_info.control_type == 'TreeItem', 'Expected controller catalog')
            if label != 'DVP28SV3':
                item.expand()
        item.select()
        wait(lambda: find(window, '01.08.30', 30005), 'SV3 parameter 01.08.30')
        self._fields(window, {'DeviceNameEdit': DEVICE}, {'DeviceCountSpinEdit': '1'})
        require(item.is_selected() and control(window, 'AddCloseCheckEdit').get_toggle_state() == 1,
                'Check device and Add dialog settings')
        self.invoke(control(window, 'OKButton'))

    def _add_program(self, programs):
        self.click(programs, context=True)
        wait(lambda: find(self.main, 'PRG_NewProgram'), 'New Program command')
        self.invoke(control(self.main, 'PRG_NewProgram'))
        window = self._dialog('Add Program')
        wait(lambda: find(window, 'PouNameTextBox'), 'program name')
        self._fields(window, {'PouNameTextBox': 'MAIN_Digital'},
                     {'ProgramPOUType': 'LD (Ladder Diagram)', 'TaskTypeSupportListComboBoxEdit': 'Freewheeling',
                      'CorrespondTaskListComboBoxEdit': 'Freewheeling (0)'})
        require(control(window, 'AutoAssignCheckEdit').get_toggle_state() == 1, 'Assign POU must be checked')
        self.invoke(control(window, 'AddButton'))
        wait(lambda: find(self.main, programs + '.MAIN_Digital'), 'new MAIN_Digital')

    def _window(self):
        require(self.process.poll() is None, 'Editor exited before opening the owned project')
        hwnd = win32gui.GetForegroundWindow()
        if hwnd and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid and TITLE.fullmatch(win32gui.GetWindowText(hwnd)):
            return hwnd

    def foreground(self):
        hwnd = win32gui.GetForegroundWindow()
        require(self.process.poll() is None and hwnd and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid
                and win32gui.IsWindowEnabled(hwnd), 'Lost the owned DIADesigner foreground; stopped input')
        return hwnd

    def check_main(self):
        require(self.foreground() == self.hwnd and TITLE.fullmatch(win32gui.GetWindowText(self.hwnd)),
                'Unexpected dialog or project; inspect the owned editor')

    def offline(self):
        self.check_main()
        wait(lambda: find(self.main, 'Offline', 30005), 'offline status')
        require(any(a.is_visible() and a.element_info.control_type == 'Text' for a in find(self.main, 'Offline', 30005)),
                'Offline status not confirmed')

    def invoke(self, action):
        self.foreground()
        require(action.element_info.process_id == self.pid and action.is_visible() and action.is_enabled(),
                'Action not available in owned editor')
        action.invoke()

    def click(self, ident, context=False):
        self.check_main()
        item = control(self.main, ident)
        p = item.rectangle().mid_point()
        pos = (p.x, p.y)
        require(item.is_enabled() and win32gui.GetAncestor(win32gui.WindowFromPoint(pos), 2) == self.foreground(),
                'Project tree item obscured')
        if context:
            mouse.click(button='right', coords=pos)
        else:
            mouse.double_click(coords=pos)

    def focus(self):
        focused = wrap(IUIA().iuia.GetFocusedElement())
        require(focused.element_info.process_id == self.pid, 'Lost editor focus')
        return focused

    def send(self, element, keys, *, unicode=False):
        hwnd = self.foreground()
        root = win32gui.GetAncestor(element.handle, 2) if element.handle else element.top_level_parent().handle
        require(root == hwnd and self.focus().element_info == element.element_info, 'Unexpected input focus')
        keyboard.send_keys(keys, with_spaces=True, vk_packet=unicode, pause=.045)

    def insert(self, text, right):
        self.check_main()
        canvas = control(self.main, 'CanvasScroll')
        canvas.element_info.element.SetFocus()
        wait(lambda: self.focus().element_info == canvas.element_info, 'CanvasScroll keyboard focus', 3)
        if right:
            self.send(canvas, '{RIGHT}' * right)
        self.send(canvas, text[0].lower())
        wait(lambda: win32gui.GetForegroundWindow() != self.hwnd, 'instruction dialog')
        dialog = wrap(self.foreground())
        wait(lambda: find(dialog, 'ConfirmBtn'), 'instruction controls')
        named(dialog, 'Please enter instruction here:')
        editor = control(dialog, 'TextArea')
        wait(lambda: editor.window_text().upper() == text[0] and self.focus().element_info == editor.element_info,
             'instruction prefix and input focus', 3)
        self.send(editor, text[1:].lower())
        wait(lambda: editor.window_text().strip().upper() == text, 'exact instruction text', 3)
        ok = control(dialog, 'ConfirmBtn')
        require(ok.window_text() == 'OK', 'Unrecognized instruction dialog')
        self.invoke(ok)
        # WPF first returns the HWND, then focuses a temporary operand editor.
        wait(lambda: self._window() == self.hwnd and self.main.is_enabled()
             and self.focus().element_info.automation_id == 'MainWindow', 'operand editor dismissal')
        time.sleep(.35)

    def write(self, networks):
        for i, network in enumerate(networks):
            if i:
                self.check_main()
                action = button(self.main, 'Insert Network (Under) (Ctrl+I)')
                require(action.element_info.automation_id.endswith('InsertNetworkUnder'), 'Wrong network command')
                self.invoke(action)
                time.sleep(.35)
            for text, moves in network:
                self.insert(text, moves)

    def compile(self):
        self.offline()
        def messages():
            return [a.window_text() for a in self.main.descendants(control_type='Custom')
                    if a.element_info.automation_id.endswith(', Column Description') and a.is_visible()]
        require(not messages(), 'Stale diagnostics before compile')
        self.invoke(control(self.main, 'PRG_ProjectCompile'))
        def complete():
            rows = messages()
            return rows if any(row.startswith('Compile complete') for row in rows) else None
        rows = wait(complete, 'compile result', 60)
        require(rows[0] == 'Compile start : ' + DEVICE, 'Wrong build target')
        match = re.fullmatch(r'Compile complete : (\d+) Errors?, (\d+) Warnings?', rows[-1])
        require(match, f'Unknown compiler summary: {rows[-1][:160]}')
        errors, warnings = map(int, match.groups())
        return {'errors': errors, 'warnings': warnings, 'messages': rows[:24]}

    def save(self):
        self.check_main()
        self.invoke(control(self.main, 'BOP_SAVEPROJECT'))
        wait(lambda: list(self.directory.glob('*.diabak')), 'new save backup', 30)
        wait(lambda: self._window() == self.hwnd and self.main.is_enabled(), 'save completion', 30)

    def task(self):
        self.click(PROGRAMMING + '.Task Manager')
        wait(lambda: find(self.main, 'Row 1, Column Active'), 'task assignment')
        rows = [[control(self.main, f'Row {n}, Column {column}').window_text()
                 for column in ('Name', 'Active')] for n in (0, 1)]
        require(rows == [['Freewheeling (0)', 'Checked'], ['MAIN_Digital', 'Checked']],
                'Expected enabled MAIN_Digital under active Freewheeling (0)')
        return rows

    def export(self):
        self.offline()
        folder = self.directory.parent
        path = folder / (PROJECT + '.txt')
        require(not path.exists() and not path.is_symlink(), 'Export destination already exists')
        self.click(PROGRAMMING, context=True)
        wait(lambda: find(self.main, 'BOP_OutputILCode'), 'Export Programs to Text')
        self.invoke(control(self.main, 'BOP_OutputILCode'))
        hwnd = wait(lambda: self.foreground() if win32gui.GetWindowText(win32gui.GetForegroundWindow()) == 'Save As Project' else None,
                    'text export file dialog')
        dialog = wrap(hwnd)
        wait(lambda: find(dialog, 'FileTypeControlHost'), 'file type')
        require(control(dialog, 'FileTypeControlHost').selected_text() == 'Text File', 'Expected text file export')
        # Setting the file name via ValuePattern can leave the old path in use.
        require(self.foreground() == hwnd, 'Lost file picker')
        keyboard.send_keys('%d')
        wait(lambda: self.focus().element_info.automation_id == '41477', 'Address field')
        field = self.focus()
        require(field.window_text() == 'Address', 'Expected Windows address bar')
        self.send(field, '^a')
        self.send(field, str(folder), unicode=True)
        require(field.iface_value.CurrentValue == str(folder), 'Address entry mismatch')
        self.send(field, '{ENTER}')
        wait(lambda: find(dialog, 'Address: ' + str(folder), 30005), 'local export directory')
        filename = one([a for a in find(dialog, '1001') if a.element_info.control_type == 'Edit'], 'file name')
        require(filename.iface_value.CurrentValue == PROJECT and self.foreground() == hwnd, 'Wrong default export name')
        self.invoke(button(dialog, 'Save'))
        wait(lambda: path.is_file() and path.stat().st_size > 0 and self._window() == self.hwnd, 'fresh text export')
        return plain(path).read_text(encoding='ascii')

    def close(self, *, discard=False):
        self.check_main()
        self.main.close()
        def prompt():
            if self.process.poll() is not None:
                return 'closed'
            hwnd = win32gui.GetForegroundWindow()
            if hwnd and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid:
                return win32gui.GetWindowText(hwnd) in ('Question', 'Give us a rating')
        if wait(prompt, 'editor shutdown', 30) == 'closed':
            return
        dialog = wrap(self.foreground())
        if discard and dialog.window_text() == 'Question':
            named(dialog, 'Do you want to save the changes?')
            self.invoke(button(dialog, 'No'))
            wait(lambda: self.process.poll() is not None or win32gui.GetWindowText(win32gui.GetForegroundWindow()) == 'Give us a rating', 'close scratch copy', 30)
        if self.process.poll() is None:
            dialog = wrap(self.foreground())
            require(dialog.window_text() == 'Give us a rating', 'Unexpected close prompt; left open')
            self.invoke(button(dialog, 'No'))
        self.process.wait(timeout=30)
