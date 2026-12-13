"""Offline CX7000 digital process image and CX7028 native readback checks."""
from __future__ import annotations

import xml.etree.ElementTree as ET

from multiplc.iec_ld import COILS, IDENT

REVISION = '0121'
PLC = 'TIPC^AgentPLC^AgentPLC Instance'
BOX = 'TIID^CX7000^CX7028'
# The four user-facing slots occupy odd positions in the ESI module list.
MODULES = (0x301B74, 0, 0x1B74, 0, 0x101B74, 0, 0x201B74, 0)
CHANNELS = tuple(f'DI{i}' for i in range(1, 9)) + tuple(f'DO{i}' for i in range(1, 5))
SCHEMA = {
    'type': 'object', 'required': ['revision', 'channels'], 'additionalProperties': False,
    'description': 'CX7000 only. Digital DIO/DIO/DI/DI profile; channel names map to distinct BOOL symbols. No explicit addresses.',
    'properties': {
        'revision': {'type': 'string', 'enum': [REVISION]},
        'channels': {'type': 'object', 'minProperties': 1, 'additionalProperties': False,
                     'properties': {key: {'type': 'string', 'pattern': IDENT.pattern} for key in CHANNELS}},
    },
}


def profile(data: dict, target: str) -> dict | None:
    if 'cx7028' not in data:
        return None
    config = data['cx7028']
    if target != 'cx7000' or not isinstance(config, dict) or set(config) != {'revision', 'channels'}:
        raise ValueError('CX7028 requires target cx7000, revision and channels only')
    if config['revision'] != REVISION:
        raise ValueError('CX7028 requires explicit digital revision 0121')
    channels = config['channels']
    if not isinstance(channels, dict) or not channels or channels.keys() - set(CHANNELS):
        raise ValueError('CX7028 requires one or more channels from DI1..DI8 or DO1..DO4')
    if any(not isinstance(v, str) or not IDENT.fullmatch(v) for v in channels.values()):
        raise ValueError('CX7028 channel values must be IEC variable names')
    if len({v.lower() for v in channels.values()}) != len(channels):
        raise ValueError('CX7028 cannot assign a variable to multiple channels')
    return config


def addresses(config: dict) -> dict[str, str]:
    return {name: ('%IX0.' if ch.startswith('DI') else '%QX0.') + str(int(ch[2]) - 1)
            for ch, name in config['channels'].items()}


def bind(config: dict, variables: list[dict], rungs: list[dict]) -> list[dict]:
    if any(v.get('address') is not None for v in variables):
        raise ValueError('CX7028 owns the process image; omit all explicit addresses')
    types = {v['name']: v.get('type', 'BOOL') for v in variables}
    coils = {out['args'][0] for rung in rungs if (out := rung['elements'][-1])['kind'] in COILS}
    mapped = addresses(config)
    for name, address in mapped.items():
        if types.get(name) != 'BOOL':
            raise ValueError(f'CX7028 requires a declared BOOL: {name}')
        if (name in coils) != address.startswith('%Q'):
            raise ValueError(f'CX7028 direction mismatch for {name}: outputs must be coils and inputs must not be coils')
    return [dict(v, address=mapped[v['name']]) if v['name'] in mapped else v for v in variables]


def links(config: dict) -> dict[str, str]:
    paths = {}
    for channel, name in config['channels'].items():
        index = int(channel[2]) - 1
        direction = 'Input' if channel.startswith('DI') else 'Output'
        mode = 'DIO_2x' if index < 4 else 'DI_2x'
        module = 2 * (index // 2) + 1
        paths[f'{PLC}^PlcTask {direction}s^MAIN.{name}'] = (
            f'{BOX}^Module {module} ({mode})^{mode} {direction} Channel {index % 2 + 1}^{direction}')
    return paths


def links_match(root: ET.Element, expected: dict[str, str]) -> bool:
    pairs = []
    for owner in root.findall('OwnerA'):
        for peer in owner.findall('OwnerB'):
            for link in peer.findall('Link'):
                if set(link.attrib) != {'VarA', 'VarB'}:
                    return False
                pairs.append((f"{owner.get('Name')}^{link.get('VarA')}", f"{peer.get('Name')}^{link.get('VarB')}"))
    return root.tag == 'VarLinks' and len(root.findall('.//Link')) == len(expected) and sorted(pairs) == sorted(expected.items())


def verify(result: dict, config: dict, *, include_xml: bool = False) -> None:
    """Consume private XAE XML; never return workstation addresses or vendor images."""
    box_xml = result.pop('box_xml', None)
    mapping_xml = result.pop('mapping_xml', None)
    result['io_mapping_verified'] = False
    try:
        if not box_xml or not mapping_xml:
            raise ValueError('Missing native box or mapping export')
        box = ET.fromstring(box_xml)
        slave = box.find('EtherCAT/Slave')
        if (box.findtext('ItemSubType') != '9592' or box.findtext('Disabled') != 'false' or slave is None
                or slave.findtext('Info/VendorId') != '2' or slave.findtext('Info/ProductCode') != str(0x1B746032)
                or slave.findtext('Info/RevisionNo') != str(int(REVISION) << 16)):
            raise ValueError('Expected enabled Beckhoff CX7028-0000-0121')
        modules = tuple(int(slot.findtext('Module/ModuleIdent', '-1')) for slot in slave.findall('Slot'))
        if modules != MODULES:
            raise ValueError('CX7028 saved slot configuration is not DIO/DIO/DI/DI')
        for sm, base, count in [('Sm3', 0x1A00, 8), ('Sm2', 0x1600, 4)]:
            active = {int(pdo.text) for pdo in slave.findall(f'ProcessData/{sm}/Pdo') if pdo.text}
            if not {base + 16 * i for i in range(count)} <= active:
                raise ValueError(f'CX7028 missing digital process data in {sm}')
        if not links_match(ET.fromstring(mapping_xml), links(config)):
            raise ValueError('CX7028 saved variable links differ from the requested mapping')
        declarations = result.get('declarations', {})
        actual = {n: v for n, v in declarations.items() if v['address']}
        expected = {n: {'address': addr, 'type': 'BOOL'} for n, addr in addresses(config).items()}
        if actual != expected:
            raise ValueError('CX7028 saved PLC declarations do not match the process image')
        result['cx7028'] = {**config, 'module_ids': modules, 'addresses': addresses(config)}
        result['io_mapping_verified'] = True
        if include_xml:
            result['native_links_xml'] = mapping_xml
    except (ValueError, ET.ParseError) as exc:
        result.update(ok=False, io_error=str(exc))
