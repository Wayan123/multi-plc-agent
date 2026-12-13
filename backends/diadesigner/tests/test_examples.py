"""Request-level scan scenarios with injected time, not a PLC simulator."""
import json
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[3] / 'examples' / 'diadesigner'


def example(name):
    rungs = json.loads((EXAMPLES / name / 'request.json').read_text())['rungs']
    bits, timers = {}, {}

    def scan(*inputs, ms=0):
        def contact(item):
            if 'branch' in item:
                return any(contact(leg) for (leg,) in item['branch'])
            (address,) = item['args']
            value = address in inputs if address.startswith('X') else bits.get(address, False)
            assert item['kind'] in ('NO', 'NC')
            return not value if item['kind'] == 'NC' else value

        for rung in rungs:
            *terms, output = rung['elements']
            power = all(map(contact, terms))
            addr, *args = output['args']
            if output['kind'] == 'OUT':
                bits[addr] = power
            else:
                unit = {'TMR': 100, 'TMRH': 1}[output['kind']]
                if not power:
                    timers.pop(addr, None)
                elif addr not in timers:
                    timers[addr] = 0
                else:
                    timers[addr] += ms
                bits[addr] = timers.get(addr, 0) >= unit * int(args[0][1:])
        return {a for a, active in bits.items() if active and a.startswith('Y')}

    return scan


def test_clearance_before_each_green_and_on_disable():
    scan = example('02-traffic-light')
    red = {'Y2', 'Y5'}
    assert scan() == scan('X0') == red
    for _ in range(2):
        assert scan('X0', ms=1999) == red
        assert scan('X0', ms=1) == {'Y0', 'Y5'}
        assert scan('X0', ms=5000) == {'Y1', 'Y5'}
        assert scan('X0', ms=2000) == red
        assert scan('X0', ms=1999) == red
        assert scan('X0', ms=1) == {'Y2', 'Y3'}
        assert scan('X0', ms=5000) == {'Y2', 'Y4'}
        assert scan('X0', ms=2000) == scan('X0') == scan('X0') == red
    assert scan('X0', ms=2000) == {'Y0', 'Y5'}
    assert scan() == scan('X0') == red


@pytest.mark.parametrize('start,opposite,command', [('X1', 'X2', 'Y10'), ('X2', 'X1', 'Y11')])
def test_conflict_reversal_and_held_start(start, opposite, command):
    scan = example('03-motor-interlock')
    assert not scan('X0', start)
    assert not scan('X0')
    assert not scan('X0', start, opposite)
    assert not scan('X0', start)
    assert not scan('X0')
    assert scan('X0', start) == scan('X0') == {command}
    assert not scan('X0', opposite)
    assert not scan('X0', opposite)
    assert not scan('X0')
    assert scan('X0', start) == {command}
    assert not scan(start)
    assert not scan('X0', start)


@pytest.mark.parametrize('start', ['X10', 'X11', 'X12'])
def test_one_shot_sequence_and_abort(start):
    scan = example('04-sequencer')
    assert not scan('X17')
    assert scan('X17', start) == scan('X17', start, ms=749) == {'Y11'}
    assert scan('X17', start, ms=1) == {'Y12'}
    assert scan('X17', start, ms=500) == {'Y13'}
    assert not scan('X17', start, ms=250)
    assert not scan('X17', start)
    assert not scan('X17', start)
    assert not scan('X17')
    assert scan('X17', start) == {'Y11'}
    assert not scan(start)
    assert not scan('X17', start)
