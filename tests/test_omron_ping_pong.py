"""End-to-end scan-model checks of the CP2E ping-pong ladder source."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/program.json'
sys.path.insert(0, str(ROOT / 'examples' / 'omron'))
from offline import Machine

EXPECTED = [1] + [2, 3, 4, 5, 6, 5, 4, 3, 2, 1] * 5


class OmronPingPongTest(unittest.TestCase):
    def setUp(self):
        program = json.loads(PROJECT.read_text(encoding='utf-8'))
        self.rungs = [rung for section in program['sections'] for rung in section['rungs']]

    def scan(self, machine):
        machine.scan(self.rungs, {}, 100)
        outputs = machine.word('100')
        self.assertEqual(outputs & (outputs - 1), 0, f'overlap on scan {machine.scans}')
        return outputs.bit_length()

    def assert_complete_run(self, machine):
        self.assertEqual(self.scan(machine), 0, 'first scan must be dark')
        trace = []
        for _ in range(700):
            lamp = self.scan(machine)
            if not trace or trace[-1][0] != lamp:
                trace.append([lamp, 0])
            trace[-1][1] += 1
        self.assertEqual([lamp for lamp, _ in trace], EXPECTED + [0])
        for lamp, scans in trace[:-1]:
            self.assertIn(scans, (10, 11), f'wrong dwell for lamp {lamp:02}')
        self.assertGreaterEqual(trace[-1][1], 100, 'must remain dark after fifth return')

    def test_exact_five_round_trips_then_stays_off(self):
        self.assert_complete_run(Machine())

    def test_restart_mid_cycle_and_after_completion_rearms_from_lamp_one(self):
        machine = Machine()
        for _ in range(170):
            self.scan(machine)
        for _ in range(2):
            # A new first scan with prior timer/counter/phase model state present.
            machine.scans = 0
            self.assert_complete_run(machine)
