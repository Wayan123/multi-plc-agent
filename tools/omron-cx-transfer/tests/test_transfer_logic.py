"""Behaviour of the CX-Programmer transfer rules, without Windows or a PLC."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from transfer_logic import (ConfigError, PlanError, classify_dialog, include_plan, include_rows,  # noqa: E402
                            load_config, mode_target, mode_word)

GOOD = {
    "project": "C:\\plc\\CP2E_Six_Lamps.cxp",
    "sha256": "c96a8dc2cf6a92ee573ca3a639be3b722ee43349e6ddffccc050c43fa4cd1036",
    "project_tree_name": "OmronTeachingExample",
    "plc_name": "ExamplePLC",
    "cpu": "CP2E E",
    "connection": "USB",
}


def config(**changes):
    data = {**GOOD, **changes}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump({k: v for k, v in data.items() if v is not None}, handle)
    return load_config(handle.name)


class ConfigTest(unittest.TestCase):
    def test_defaults_are_read_only(self):
        cfg = config()
        self.assertFalse(cfg.allow_download)
        self.assertFalse(cfg.allow_mode_change)
        self.assertEqual(cfg.include, "program-only")
        self.assertEqual(cfg.after_download, "program")

    def test_running_after_download_requires_mode_permission(self):
        with self.assertRaises(ConfigError):
            config(after_download="run")
        self.assertEqual(config(after_download="run", allow_mode_change=True).after_download, "run")

    def test_rejects_unsafe_or_ambiguous_values(self):
        for change in ({"sha256": "abc"}, {"project": "C:\\plc\\x.cxt"}, {"include": "everything"},
                       {"allow_download": "yes"}, {"cpu": ""}, {"surprise": 1}, {"input_idle_seconds": 0}):
            with self.subTest(change=change), self.assertRaises(ConfigError):
                config(**change)


class DialogTest(unittest.TestCase):
    """Texts copied from CX-Programmer 9.75 dialogs observed on 2026-12-09."""

    def test_observed_dialogs(self):
        cases = [
            ("CX-Programmer v9.7", ["OK", "Another application has locked access to the PLC.\nCannot complete the operation.\n"], "access_lock"),
            ("CX-Programmer v9.7", ["&Yes", "&No", "About to connect to the PLC.\nDo you wish to continue ? \n\nExamplePLC[CP2E] \n- USB"], "connect_confirm"),
            ("CX-Programmer v9.7", ["&Yes", "&No", "Make sure that there aren't any problems if the PLC is stopped.\nDo you wish to switch the PLC into program mode?"], "mode_confirm"),
            ("CX-Programmer v9.7", ["OK", "Compare successful"], "compare_ok"),
            ("CX-Programmer v9.7", ["&Yes", "&No", "This command will affect the state of the connected PLC.\nDo you wish to continue ?"], "state_confirm"),
            ("Download Options", ["PLC:", "ExamplePLC", "Include:", "OK", "Cancel", "Transfer All"], "download_options"),
            ("Compare Options", ["PLC:", "ExamplePLC", "Include:", "OK", "Cancel"], "compare_options"),
            ("PLC Information - ExamplePLC", ["CP2E E", "Close"], "plc_information"),
            ("Download", ["Cancel", "Program Download to PLC ExamplePLC", "Storing Program Area...", "Progress1"], "progress"),
            ("Download", ["OK", "Program Download to PLC ExamplePLC", "Download successful", "Progress1"], "download_ok"),
            ("CX-Programmer v9.7", ["OK", "Something new happened"], "unknown"),
        ]
        for title, texts, kind in cases:
            with self.subTest(kind=kind, texts=texts):
                classes = ["msctls_progress32"] if title == "Download" else []
                self.assertEqual(classify_dialog(title, texts, classes), kind)

    def test_mode_prompt_target_is_read_from_text(self):
        self.assertEqual(mode_target(["Do you wish to switch the PLC into program mode?"]), "program")
        self.assertEqual(mode_target(["Do you wish to switch the PLC into Run mode?"]), "run")
        self.assertEqual(mode_target(["Make sure that there aren't any problems if the PLC is started.\nDo you wish to return the PLC to Runmode?"]), "run")
        self.assertIsNone(mode_target(["Compare successful"]))

    def test_plc_node_mode(self):
        self.assertEqual(mode_word("ExamplePLC[CP2E] Run Mode"), "run")
        self.assertEqual(mode_word("ExamplePLC[CP2E] Stop/Program Mode"), "program")
        self.assertIsNone(mode_word("ExamplePLC[CP2E] Offline"))
        self.assertIsNone(mode_word("ExamplePLC[CP2E] Connecting..."))


class IncludeTest(unittest.TestCase):
    def setUp(self):
        meta = json.loads((HERE / "fixtures/include-list-cp2e.json").read_text())
        self.width, self.height = meta["width"], meta["height"]
        self.bgra = zlib.decompress((HERE / "fixtures/include-list-cp2e.bgra.z").read_bytes())

    def test_reads_default_download_state_from_real_capture(self):
        rows = include_rows(self.width, self.height, self.bgra)
        self.assertEqual([r[4] for r in rows], [True, False, True, True, True])
        self.assertTrue(all(r[1] < r[3] for r in rows))

    def test_program_only_untick_symbols_comments_index_and_never_settings(self):
        labels = {0: "Program(s)", 1: "Settings"}
        self.assertEqual(include_plan([True, False, True, True, True], labels, "program-only"), [2, 3, 4])
        self.assertEqual(include_plan([True, True, False, False, False], labels, "program-and-comments"), [1, 2, 3, 4])
        self.assertEqual(include_plan([False, False, False, False, False], labels, "program-only"), [0])

    def test_compare_has_only_program_row(self):
        self.assertEqual(include_plan([True], {0: "Program(s)"}, "program-only", "compare"), [])
        self.assertEqual(include_plan([False], {0: "Program(s)"}, "program-only", "compare"), [0])

    def test_refuses_unrecognized_layout(self):
        for states, labels, dialog in (([True, False, True, True, True], {0: "Settings", 1: "Program(s)"}, "download"),
                                       ([True, False, True], {0: "Program(s)", 1: "Settings"}, "download"),
                                       ([True], {0: "Program(s)"}, "download"),
                                       ([True, False], {0: "Program(s)"}, "compare")):
            with self.subTest(states=states, dialog=dialog), self.assertRaises(PlanError):
                include_plan(states, labels, "program-only", dialog)


if __name__ == "__main__":
    unittest.main()
