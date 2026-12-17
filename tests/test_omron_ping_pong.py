"""End-to-end scan-model checks of the CP2E ping-pong ladder source."""
import csv
from hashlib import sha256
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

    def test_hmi_revision_matches_saved_project_and_actual_scan_transitions(self):
        folder = PROJECT.parent
        contract = json.loads((folder / 'hmi-contract.json').read_bytes())
        receipt = json.loads((folder / 'verification.json').read_bytes())
        program = json.loads(PROJECT.read_bytes())
        self.assertEqual(contract['example_id'], program['id'])
        self.assertEqual(contract['model'], program['model'])
        self.assertEqual([program['device'], program['cpu']], receipt['cpu_profile'])
        expected = {'program.json', 'CP2E_Six_Lamps_Ping_Pong.cxp', 'signals.csv', 'verification.json'}
        self.assertEqual(set(contract['sha256']), expected)
        for name, digest in contract['sha256'].items():
            self.assertEqual(sha256((folder / name).read_bytes()).hexdigest(), digest, name)
        for name, digest in receipt['sha256'].items():
            self.assertEqual(contract['sha256'][name], digest)

        with (folder / 'signals.csv').open(encoding='utf-8', newline='') as source:
            rows = list(csv.DictReader(source))
        coils = [op.split()[1] for rung in self.rungs for op in rung['instructions']
                 if op.startswith('OUT 100.')]
        self.assertEqual(coils, [f'100.{i:02}' for i in range(6)])
        self.assertEqual([(r['signal'], r['address'], r['type'], r['unit'], r['hmi_access']) for r in rows],
                         [(f'lamp_{i:02}', coil, 'BOOL', 'bool', 'read') for i, coil in enumerate(coils, 1)])
        machine = Machine()
        observed = []
        for _ in range(701):
            self.scan(machine)
            mask = machine.word('100')
            if not observed or observed[-1] != mask:
                observed.append(mask)
        self.assertEqual(contract['model_masks'], observed)
        self.assertEqual(observed, [0] + [1 << (i - 1) for i in EXPECTED] + [0])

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
