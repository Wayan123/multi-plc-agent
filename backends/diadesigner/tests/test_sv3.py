import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from diadesigner_mcp.ladder import plan, verify
from diadesigner_mcp.server import Server
from diadesigner_mcp.project import PROJECT, FILES, copy_source, create_folder, fingerprint


def contact(addr, kind='NO'):
    return {'kind': kind, 'args': [addr]}


RUNG = {'elements': [contact('X0'), contact('Y0', 'OUT')]}
TEXT = 'TKS K0\r\nLD X0.0 \r\nOUT Y0.0\r\nEND \r\n'


def test_vendor_format_and_gui_are_not_interchangeable():
    networks = [{'elements': [{'branch': [[contact('X0')], [contact('M0')]]},
                              contact('C0', 'NC'), contact('M0', 'OUT')]},
                {'elements': [contact('M0'), {'kind': 'TMR', 'args': ['T0', 'K30']}]},
                {'elements': [contact('X2', 'NC'), contact('X1'), contact('Y3', 'OUT')]}]
    instructions, expected = plan(networks)
    assert instructions[0] == [('A X0', 0), ('OR M0', 0), ('B C0', 2), ('OUT M0', 1)]
    assert instructions[1][-1] == ('TMR T0 30', 1)
    observed = 'TKS K0\nLD X0.0\nOR M0\nANI C0\nOUT M0\nLD M0\nTMR T0 K30\nLDI X0.2\nAND X0.1\nOUT Y0.3\nEND\n'
    assert verify(observed, expected)[-2] == 'OUT Y0.3'


def test_sv3_native_octal_addresses_and_branch_joins():
    rungs = [
        {'elements': [{'branch': [[contact('X17', 'NC')], [contact('X10', 'NC')], [contact('M8191')]]},
                      contact('T511'), contact('Y13', 'SET')]},
        {'elements': [contact('C511'), {'branch': [[contact('M100', 'NC')], [contact('X11')]]},
                      contact('Y10', 'OUT')]},
        {'elements': [contact('X1'), contact('Y13', 'RST')]},
        {'elements': [contact('X2'), {'kind': 'TMRH', 'args': ['T511', 'K1000']}]},
    ]
    moves, expected = plan(rungs)
    assert moves[0] == [('B X17', 0), ('ORI X10', 0), ('OR M8191', 0), ('A T511', 2), ('SET Y13', 1)]
    assert moves[1] == [('A C511', 0), ('B M100', 1), ('OR X11', 0), ('OUT Y10', 2)]
    assert expected == ['TKS K0', 'LDI X0.15', 'ORI X0.8', 'OR M8191', 'AND T511', 'SET Y0.11',
                        'LD C511', 'LDI M100', 'OR X0.9', 'ANB', 'OUT Y0.8', 'LD X0.1', 'RST Y0.11',
                        'LD X0.2', 'TMRH T511 K1000', 'END']


@pytest.mark.parametrize('bad', ['X8', 'X18', 'X20', 'X01', 'X0\n', 'X0{ENTER}', 'X0.0', 'Y14', 'Y9',
                                 'M-1', 'M8192', 'C512', 'T512', 'T00', 'M３', False, {}])
def test_reject_unproven_operands_and_key_sequences(bad):
    with pytest.raises(ValueError):
        plan([{'elements': [contact(bad), contact('Y1', 'OUT')]}])


@pytest.mark.parametrize('bad', [[], [None], [contact('Y0','OUT')], [contact('X0'), contact('X1','OUT')],
    [contact('X0'), contact('M0', 'JMP')], [contact('M0'), {'kind':'CNT','args':['C0','K0']}],
    [contact('M0'), {'kind':'TMR','args':['T0','K32768']}],
    [{'branch': [[contact('X0')], []]}, contact('Y0','OUT')],
    [{'branch': [[contact('X1')]] * 4}, contact('Y0','OUT')],
    [{'branch': [[contact('X1'), contact('X2')], [contact('X3')]]}, contact('Y0','OUT')],
    [contact('X0'), contact('X1', 'SET')], [contact('X0'), contact('T1', 'RST')],
    [contact('X0'), {'kind': 'TMRH', 'args': ['T511', 'K0']}]])
def test_invalid_networks(bad):
    with pytest.raises(ValueError):
        plan([{'elements': bad}])


@pytest.mark.parametrize('bad', [TEXT.replace('X0.0','X0.1'), TEXT.replace('LD ', 'LDI '),
    TEXT.replace('K0','K1'), TEXT.replace('END',''), TEXT.replace('OUT','OUT Y0.7\nOUT'), TEXT + 'LD X0.0'])
def test_reject_wrong_or_partial_vendor_logic(bad):
    expected = plan([RUNG])[1]
    assert verify(TEXT, expected)[1] == 'LD X0.0'
    with pytest.raises(ValueError):
        verify(bad, expected)


def network(kind, *args):
    return {'elements': [contact('X0'), {'kind': kind, 'args': list(args)}]}


@pytest.mark.parametrize('first, second', [
    (network('OUT', 'Y0'), network('OUT', 'Y0')),
    (network('OUT', 'M5'), network('SET', 'M5')),
    (network('RST', 'Y1'), network('OUT', 'Y1')),
    (network('TMR', 'T0', 'K30'), network('TMRH', 'T0', 'K50')),
    (network('CNT', 'C0', 'K5'), network('CNT', 'C0', 'K5')),
])
def test_duplicate_coil_is_refused_before_the_desktop(tmp_path, first, second):
    rungs = [first, network('OUT', 'Y7'), second]
    kind, addr = first['elements'][-1]['kind'], first['elements'][-1]['args'][0]
    server = Server(tmp_path, None, None, True)
    for name, args in (('validate', {}), ('write_ladder', {'path': 'demo', 'hands_off': True})):
        with pytest.raises(ValueError, match=f'network 3: {addr} is already written by {kind} in network 1'):
            server.call(name, {**args, 'rungs': rungs})
    assert not list(tmp_path.iterdir())
    plan(rungs)  # compile and read_program still accept a project saved earlier


def test_set_reset_and_counter_resets_are_not_duplicate_coils(tmp_path):
    rungs = [network('SET', 'M0'), network('SET', 'M0'), network('RST', 'M0'), network('RST', 'C0'),
             network('CNT', 'C0', 'K5'), network('RST', 'C0'), network('OUT', 'Y0'), network('OUT', 'M1')]
    assert Server(tmp_path, None, None, False).call('validate', {'rungs': rungs})['ok']


def test_server_rejects_target_or_unattended_ui(tmp_path):
    server = Server(tmp_path, None, None, False)
    with pytest.raises(ValueError, match='DVP28SV3'):
        server.call('validate', {'model':'SS2', 'rungs':[RUNG]})
    with pytest.raises(PermissionError, match='allow-write'):
        server.call('write_ladder', {'path':'demo', 'rungs':[RUNG]})
    with pytest.raises(PermissionError, match='hands_off'):
        Server(tmp_path, None, None, True).call('write_ladder', {'path':'demo', 'rungs':[RUNG]})
    with pytest.raises(PermissionError, match='allow-write'):
        server.call('new_template', {'path': 'seed', 'hands_off': True})
    enabled = Server(tmp_path, None, None, True)
    with pytest.raises(PermissionError, match='hands_off'):
        enabled.call('new_template', {'path': 'seed', 'hands_off': 1})
    with pytest.raises(ValueError):
        enabled.call('new_template', {'path': 'seed', 'hands_off': True, 'overwrite': True})
    assert not list(tmp_path.iterdir())


def test_workspace_protects_foreign_and_changed_projects(tmp_path):
    for value in ('..', 'c:/work', 'demo/file', 'CON', 'a.b', 'abc\\p', 'COM1'):
        with pytest.raises(ValueError):
            create_folder(tmp_path, value, False)
    root = create_folder(tmp_path, 'demo', False)
    with pytest.raises(FileExistsError):
        create_folder(tmp_path, 'demo', False)
    with pytest.raises(PermissionError):
        create_folder(tmp_path, 'demo', True)
    source = root / PROJECT
    for name in FILES:
        (source/name).parent.mkdir(parents=True, exist_ok=True)
        (source/name).write_bytes(b'synthetic')
    old = fingerprint(source)
    (root/'sv3.json').write_text(json.dumps({'owner':'diadesigner-mcp','sha256':old}))
    (source/FILES[0]).write_bytes(b'changed')
    with pytest.raises(PermissionError):
        create_folder(tmp_path, 'demo', True)
    (source/FILES[0]).write_bytes(b'synthetic')
    (source/'untrusted.diail').write_bytes(b'cached')
    copy_source(source, tmp_path/'clean', old)
    assert not (tmp_path/'clean'/'untrusted.diail').exists()
    assert create_folder(tmp_path, 'demo', True) == root
    assert (tmp_path/'demo.bak'/PROJECT/FILES[0]).read_bytes() == b'synthetic'
    assert not list(root.iterdir())
