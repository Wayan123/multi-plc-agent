"""Behavior of the explicitly limited educational scan evaluator, not CX-Simulator."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'examples'/'omron'))
from offline import Machine


def rung(*lines):
    return {'instructions':list(lines)}


class BinaryScanBehavior(unittest.TestCase):
    def test_binary_timer_units_and_enable_reset(self):
        m=Machine()
        logic=[rung('LD W0.00','TIMX 0 &10'),rung('LD W0.00','TIMHX 1 &10')]
        m.scan(logic,{'W0.00':True},90)
        self.assertFalse(m.bit('T0')); self.assertFalse(m.bit('T1'))
        m.scan(logic,{},10)
        self.assertFalse(m.bit('T0')); self.assertTrue(m.bit('T1'))
        m.scan(logic,{},899)
        self.assertFalse(m.bit('T0'))
        m.scan(logic,{},1)
        self.assertTrue(m.bit('T0'))
        m.scan(logic,{'W0.00':False},1000)
        self.assertFalse(m.bit('T0')); self.assertFalse(m.bit('T1'))
        m.scan(logic,{'W0.00':True},99)
        self.assertFalse(m.bit('T1'))

    def test_binary_counter_counts_edges_and_reset_dominates(self):
        m=Machine(); logic=[rung('LD W0.00','LD W0.01','CNTX 2 &2')]
        m.scan(logic,{'W0.01':True})
        m.scan(logic,{'W0.01':False,'W0.00':True})
        self.assertFalse(m.bit('C2'))
        m.scan(logic,{})
        self.assertFalse(m.bit('C2'))
        m.scan(logic,{'W0.00':False})
        m.scan(logic,{'W0.00':True})
        self.assertTrue(m.bit('C2'))
        m.scan(logic,{'W0.01':True})
        self.assertFalse(m.bit('C2'))
        m.scan(logic,{'W0.01':False})
        self.assertFalse(m.bit('C2'))

    def test_counter_reset_does_not_reset_other_counters(self):
        m=Machine()
        logic=[rung('LD W0.00','LD W0.01','CNTX 1 &1'),rung('LD W1.00','LD W1.01','CNTX 2 &1')]
        m.scan(logic,{'W0.01':True,'W1.01':True})
        m.scan(logic,{'W0.01':False,'W1.01':False,'W0.00':True,'W1.00':True})
        self.assertTrue(m.bit('C1')); self.assertTrue(m.bit('C2'))
        m.scan(logic,{'W0.01':True})
        self.assertFalse(m.bit('C1')); self.assertTrue(m.bit('C2'))

    def test_latch_is_reset_dominant_and_retains_without_inputs(self):
        m=Machine(); logic=[rung('LD W0.00','LD W0.01','KEEP(011) W1.00')]
        m.scan(logic,{'W0.00':True,'W0.01':False})
        self.assertTrue(m.bit('W1.00'))
        m.scan(logic,{'W0.00':False})
        self.assertTrue(m.bit('W1.00'))
        m.scan(logic,{'W0.00':True,'W0.01':True})
        self.assertFalse(m.bit('W1.00'))
        m.scan(logic,{'W0.00':False,'W0.01':False})
        self.assertFalse(m.bit('W1.00'))

    def test_falling_edge_is_one_scan_and_inverted_output_tracks(self):
        m=Machine(); logic=[rung('LD W0.00','DIFD(014) W1.00'),rung('LD W0.00','OUTNOT W1.01')]
        m.scan(logic,{'W0.00':True})
        self.assertFalse(m.bit('W1.00')); self.assertFalse(m.bit('W1.01'))
        m.scan(logic,{'W0.00':False})
        self.assertTrue(m.bit('W1.00')); self.assertTrue(m.bit('W1.01'))
        m.scan(logic,{})
        self.assertFalse(m.bit('W1.00')); self.assertTrue(m.bit('W1.01'))

    def test_word_xor_masks_to_sixteen_bits_and_respects_enable(self):
        m=Machine(); logic=[rung('LD W0.00','XORW(036) D10 #FFFF D20')]
        m.scan(logic,{'W0.00':True,'D10':0x1234})
        self.assertEqual(m.word('D20'),0xEDCB)
        m.scan(logic,{'W0.00':False,'D10':0})
        self.assertEqual(m.word('D20'),0xEDCB)

    def test_bcd_timer_presets_are_decimal_digits_not_hex_counts(self):
        m = Machine()
        logic = [rung('LD W0.00', 'TIM 0 #0010')]
        m.scan(logic, {'W0.00': True}, 999)
        self.assertFalse(m.bit('T0'))
        m.scan(logic, {}, 1)
        self.assertTrue(m.bit('T0'))
        with self.assertRaisesRegex(ValueError, 'BCD'):
            m.scan([rung('LD P_On', 'TIM 1 #00AF')], {})

    def test_extended_memory_banks_are_distinct_and_multiword_access_stays_in_bank(self):
        m = Machine()
        logic = [rung('LD P_On', 'MOV &1234 E0_0'),
                 rung('LD P_On', 'MOV &4321 E18_32767'),
                 rung('LD P_On', 'MOV E18_32767 D160')]
        m.scan(logic, {})
        self.assertEqual(m.word('E0_0'), 1234)
        self.assertEqual(m.word('E18_32767'), 4321)
        self.assertEqual(m.word('D160'), 4321)
        with self.assertRaisesRegex(ValueError, 'bank boundary'):
            m.long('E18_32767')


if __name__=='__main__':unittest.main()
