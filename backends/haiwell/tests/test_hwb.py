import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from haiwell_mcp import hwb, server
from haiwell_mcp.ladder import expected_il, il_text, validate


def contact(addr, kind='NO'):
    return {'kind': kind, 'args': [addr]}


def rung(addr, kind, *args, **options):
    return {'elements': [contact(addr), {'kind': kind, 'args': list(args), **options}]}


REFERENCE = [rung('X0', 'OUT', 'Y0'), rung('X1', 'TON', 'T0', 30), rung('T0', 'OUT', 'Y1')]


def test_native_block_payload():
    # Native File > Export > MainLD, 2.2.13.240603. Includes both page checksums.
    data = hwb.encode(REFERENCE)
    assert hashlib.sha256(data[80:]).hexdigest() == '0277265d708c9d9b11e5c55abbc400ee54a7192542e0cd68eed7407379d9cf3e'
    assert data[41:43] == bytes.fromhex('07 bb')


def test_native_counter_does_not_consume_the_reset_rung():
    data = hwb.encode([rung('X3', 'CTU', 'C0', 10), rung('X4', 'RST', 'C0')])
    # The CTU record in Happy's conveyor export is one byte longer than TON.
    assert data[82:104] == bytes.fromhex(
        'd9 03 00 10 00 08 06 42 0a 00 00 40 d9 04 00 08 00 06 42 00 40 f9')


def test_nested_branch_and_timer_units():
    branch = {'branch': [[contact('X0'), contact('X1')], [contact('X2'),
                         {'branch': [[contact('X3')], [contact('X4', 'NC')]]}]]}
    rungs = [{'elements': [branch, contact('Y0', 'OUT')]},
             rung('Y0', 'TON', 'T1', 10, time_base='10ms'), rung('Y0', 'TON', 'T2', 10, time_base='100ms')]
    assert not validate(rungs, method='hwb')
    assert validate(rungs)
    assert il_text(expected_il(rungs)) == [
        'LD          X0', 'AND         X1', 'LD          X2', 'LD          X3', 'ORI         X4',
        'ANDB', 'ORB', 'OUT         Y0', 'LD          Y0', 'TON.10ms    10, T1, TV1',
        'LD          Y0', 'TON.100ms   10, T2, TV2']
    assert hwb.encode(rungs)[82:102] == bytes.fromhex('d9 00 00 e1 01 00 dd 02 00 dd 03 00 e6 04 00 e9 ea 06 00 06')


@pytest.mark.parametrize('bad', [rung('X0', 'TON', 'T252', 3), rung('X0', 'TON', 'T1', 3, time_base='1ms'),
    rung('X0', 'OUT', 'Y0', time_base='10ms'), rung('M12288', 'OUT', 'Y0'), rung('X0', 'RST', 'X1'),
    rung('X0', 'OUT', 'Y0', note='a,b'), rung('X0', 'TON', 'T0', '²'),
    {'elements': [contact('X0')] * 16 + [contact('Y0', 'OUT')]},
    {'elements': [{'branch': [[contact('X1')], [{'branch': [[], []]}]]}, contact('M0', 'OUT')]}])
def test_unsafe_input_rejected_before_write(bad, tmp_path):
    service = server.Server(None, None, True, tmp_path)
    result = service.call('write_ladder', {'method': 'hwb', 'rungs': [bad], 'path': str(tmp_path/'out.gpc')})
    assert not result['written'] and result['findings']
    assert not list(tmp_path.iterdir())


def test_separate_native_csv_rows_and_operand_override():
    notes = hwb.components([rung('X0', 'OUT', 'M0', note='Enabled')],
                           {'X0': 'Request', 'M0': 'Old', 'Y0': 'Unused'})
    assert hwb.comment_csv(notes) == b'X0,Request\r\nM0,Enabled\r\n'


def test_workspace_and_nonreplacement(tmp_path):
    path = tmp_path/'out.gpc'
    args = {'method': 'hwb', 'rungs': REFERENCE, 'path': str(path)}
    service = server.Server(None, None, True, tmp_path)
    with pytest.raises(PermissionError):
        service.call('write_ladder', {**args, 'path': str(tmp_path.parent/'outside.gpc')})
    path.write_bytes(b'existing project')
    with pytest.raises(FileExistsError):
        service.call('write_ladder', args)
    assert path.read_bytes() == b'existing project'
    assert not list(tmp_path.glob('*.bak'))
    with pytest.raises(PermissionError, match='workspace'):
        server.Server(None, None, True).call('write_ladder', args)
    with pytest.raises(PermissionError, match='overwrite'):
        service.call('write_ladder', {**args, 'method': 'keys'})
    backup = tmp_path/'out.gpc.bak'
    backup.write_bytes(b'previous backup')
    with pytest.raises(FileExistsError):
        service.call('write_ladder', {**args, 'method': 'keys', 'overwrite': True})
    assert backup.read_bytes() == b'previous backup'


@pytest.mark.parametrize('suffix', ['Main program: [PGB:Other]\nLD X1\n', 'Sub program: [PGB:MainLD]\n', ''])
def test_refuse_extra_blocks_or_incomplete_export(suffix):
    text = 'Main program: [PGB:MainLD]\nLD X0\nOUT Y0\n' + suffix + ('END\n' if suffix else '')
    assert not hwb.matches(text, [REFERENCE[0]])
