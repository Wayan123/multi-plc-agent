"""Unprotected MainLD exchange blocks observed in Happy 2.2.13, not project files."""
from __future__ import annotations

import struct
import zlib

from .ladder import BIT, TIME_BASES, expected_il, parse_il

_AREAS = {'X': 0, 'Y': 0x600, 'M': 0xC00, 'T': 0x3C00, 'C': 0x4000, 'SM': 0x4200, 'S': 0x7000}
_CONTACTS = {'LD': 0xD9, 'LDI': 0xDA, 'AND': 0xE1, 'ANDI': 0xE2, 'OR': 0xE5, 'ORI': 0xE6}
_COILS = {'OUT': 6, 'SET': 7, 'RST': 8}


def _crc(data: bytes) -> bytes:
    value = 0xffff
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xa001 if value & 1 else 0)
    return struct.pack('<H', value)


def _address(addr: str) -> int:
    area, index = BIT.fullmatch(addr).groups()
    return _AREAS[area] + int(index)


def _instruction(op: str, args: list[str], first: bool) -> bytes:
    if op in _CONTACTS:
        # Loading a second expression pushes the partial result onto the LD stack.
        opcode = _CONTACTS[op] + (4 if not first and op in ('LD', 'LDI') else 0)
        return struct.pack('<BH', opcode, _address(args[0]))
    if op in ('ANDB', 'ORB'):
        return b'\xe9' if op == 'ANDB' else b'\xea'
    if op in _COILS:
        return struct.pack('<HHH', _COILS[op], 0x4206, _address(args[0]))
    if op == 'CTU':
        return struct.pack('<HBHHH', 0x10, 0x08, 0x4206, int(args[0]), _address(args[1]))
    return struct.pack('<BBHHH', 0x0b, TIME_BASES[op.removeprefix('TON.')],
                       0x4206, int(args[0]), _address(args[1]))


def encode(rungs: list[dict]) -> bytes:
    """Encode validated rungs. Each section has its own page count and final byte count."""
    code = bytearray(b'\xf8\x01')
    layout = bytearray(struct.pack('<HH', 0, len(rungs)))
    notes = bytearray()
    count = 0
    for index, rung in enumerate(rungs, 1):
        il = expected_il([rung])
        for pos, (op, args) in enumerate(il):
            code.extend(_instruction(op, args, pos == 0))
        n = len(il)
        layout.extend(struct.pack('<BHHH', 2, n, 1, 1 << (n - 1)))
        layout.extend(bytes(6 + 2*n))
        if rung.get('comment'):
            text = rung['comment'].encode('utf-16le')
            notes.extend(struct.pack('<HH', len(text) - 1, index))
            notes.extend(text)
            count += 1
    code.append(0xf9)
    comments = zlib.compress(struct.pack('<HHH', 0, count, 0) + notes) if notes else b''
    header = bytearray(b'\x0b\x02\x02\x0d')
    payload = bytearray()
    for section in (code, zlib.compress(layout), comments):
        pages = (len(section) + 63) // 64
        header.extend(struct.pack('<HB', pages, len(section) - 64*(pages-1) if pages else 0))
        for offset in range(0, len(section), 64):
            page = section[offset:offset+64].ljust(64, b'\0')
            payload.extend(page)
            payload.extend(_crc(page))
    header.extend(b'\x00\x80\x01\x00' + 'MainLD'.encode('utf-16le'))
    prefix = struct.pack('<2sI6s', b'\xb0\xb0', len(payload) + 80, b'HWFBD')
    return (prefix + header + _crc(header)).ljust(80, b'\0') + payload


def components(rungs: list[dict], aliases: dict[str, str]) -> dict[str, str]:
    result = {}

    def visit(items):
        for item in items:
            if 'branch' in item:
                for leg in item['branch']:
                    visit(leg)
            else:
                addr = item['args'][0]
                if item.get('note'):
                    result[addr] = item['note']
                elif aliases.get(addr):
                    result.setdefault(addr, aliases[addr])

    for rung in rungs:
        visit(rung['elements'])
    return result


def comment_csv(notes: dict[str, str]) -> bytes:
    return ''.join(f'{addr},{note}\r\n' for addr, note in notes.items()).encode('ascii')


def matches(text: str, rungs: list[dict]) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return (bool(lines) and lines[0] == 'Main program: [PGB:MainLD]' and lines[-1] == 'END'
            and lines.count('END') == 1 and sum('[PGB:' in line for line in lines) == 1
            and parse_il(text) == expected_il(rungs))
