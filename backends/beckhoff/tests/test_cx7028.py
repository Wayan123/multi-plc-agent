"""Offline CX7028 acceptance boundaries. No vendor software or hardware required."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from backends.beckhoff.beckhoff_mcp import cx7028
from backends.beckhoff.beckhoff_mcp.server import MARKER, Server

CASE = Path(__file__).resolve().parents[3] / 'examples/beckhoff/04-cx7028-digital-conveyor'


@pytest.fixture
def request_data():
    return json.loads((CASE / 'request.json').read_text(encoding='utf-8'))


def test_last_channels_use_distinct_input_and_output_process_images(tmp_path, request_data):
    channels = request_data['cx7028']['channels']
    channels['DI8'] = channels.pop('DI5')
    channels['DO4'] = channels.pop('DO3')
    result = Server(tmp_path).call('validate', request_data)
    xml = result['plcopen_xml']
    assert 'CountReset AT %IX0.7' in xml and 'BatchLamp AT %QX0.3' in xml
    assert 'RunReq AT' not in xml
    assert result['ok'] and not result['io_mapping_verified'] and not result['hardware_verified']


@pytest.mark.parametrize('mutation', ['desktop', '0118', 'missing_revision', 'empty', 'DI9', 'DO5',
                                      'duplicate', 'wrong_direction', 'unknown', 'address', 'mode', 'non_bool'])
def test_invalid_profile_is_rejected_before_workspace_creation(tmp_path, request_data, mutation):
    profile = request_data['cx7028']
    channels = profile['channels']
    if mutation == 'desktop':
        del request_data['target']
    elif mutation == '0118':
        profile['revision'] = '0118'
    elif mutation == 'missing_revision':
        del profile['revision']
    elif mutation == 'empty':
        channels.clear()
    elif mutation in ('DI9', 'DO5'):
        channels[mutation] = channels.pop('DI1')
    elif mutation == 'duplicate':
        channels['DI8'] = 'StartPB'
    elif mutation == 'wrong_direction':
        channels['DI1'], channels['DO2'] = channels['DO2'], channels['DI1']
    elif mutation == 'unknown':
        channels['DO1'] = 'NotDeclared'
    elif mutation == 'address':
        request_data['variables'][5]['address'] = '%QB0'
    elif mutation == 'mode':
        profile['slots'] = ['ENC']
    else:
        request_data['variables'].append({'name': 'Word', 'type': 'INT'})
        channels['DI7'] = 'Word'
    with pytest.raises(ValueError, match='CX7028'):
        Server(tmp_path, True).call('write_ladder', dict(request_data, path='arm/test.sln'))
    assert not (tmp_path / 'arm').exists()


def test_overwrite_cannot_silently_drop_saved_mapping(tmp_path, request_data):
    folder = tmp_path / 'arm'
    folder.mkdir()
    (folder / 'test.sln').write_text('current')
    (folder / MARKER).write_text(json.dumps({'owner': 'beckhoff-mcp', 'solution': 'test.sln',
                                            'target': 'cx7000', 'cx7028': request_data.pop('cx7028')}))
    with pytest.raises(ValueError, match='CX7028'):
        Server(tmp_path, True).call('write_ladder', dict(request_data, path='arm/test.sln', overwrite=True))
    assert (folder / 'test.sln').read_text() == 'current' and not (tmp_path / 'arm.bak').exists()


@pytest.mark.parametrize('change', ['swapped', 'missing', 'extra', 'owner', 'partial'])
def test_saved_links_must_match_exact_channels_not_only_link_count(request_data, change):
    xml = ET.parse(CASE / 'native-links.xml').getroot()
    owner = xml.find('OwnerA/OwnerB')
    first, second = owner.findall('Link')[:2]
    wanted = cx7028.links(request_data['cx7028'])
    assert cx7028.links_match(xml, wanted)
    if change == 'swapped':
        first.attrib['VarB'], second.attrib['VarB'] = second.attrib['VarB'], first.attrib['VarB']
    elif change == 'missing':
        owner.remove(first)
    elif change == 'extra':
        owner.append(first)
    elif change == 'owner':
        owner.set('Name', 'TIID^Other^CX7028')
    else:
        first.set('OffsB', '1')
    assert not cx7028.links_match(xml, wanted)


@pytest.mark.parametrize('change', ['revision', 'disabled', 'module', 'pdo', 'address', 'no_export'])
def test_native_links_alone_do_not_prove_the_digital_profile(request_data, change):
    # Only identity, enabled state, module IDs and active PDO indices retained from ProduceXml.
    box = ET.parse(Path(__file__).with_name('fixtures') / 'cx7028-digital.xml').getroot()
    saved = json.loads((CASE / 'native-evidence.json').read_text(encoding='utf-8'))['saved_export']
    mapping = (CASE / 'native-links.xml').read_text(encoding='utf-8')
    profile = request_data['cx7028']

    def verify():
        result = {'box_xml': ET.tostring(box, encoding='unicode'), 'mapping_xml': mapping,
                  'declarations': saved['declarations'], 'ok': True}
        cx7028.verify(result, profile)
        return result

    assert verify()['io_mapping_verified']
    if change == 'revision':
        box.find('.//RevisionNo').text = str(118 << 16)
    elif change == 'disabled':
        box.find('Disabled').text = 'true'
    elif change == 'module':
        box.findall('.//ModuleIdent')[6].text = str(0x401B74)
    elif change == 'pdo':
        box.find('.//Sm2/Pdo').text = '0'
    elif change == 'address':
        saved['declarations']['Motor']['address'] = '%QX0.3'
    else:
        mapping = ''
    result = verify()
    assert not result['ok'] and not result['io_mapping_verified']
    assert 'box_xml' not in result and 'mapping_xml' not in result
