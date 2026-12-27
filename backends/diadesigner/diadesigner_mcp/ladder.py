"""Direct-device subset tested in the DVP28SV3 editor, not hardware maxima."""
from __future__ import annotations

import re
from itertools import zip_longest


_ADDRESS = re.compile(r'(?:X1?[0-7]|Y(?:[0-7]|1[0-3])|[MTC](?:0|[1-9][0-9]{0,3}))')
_LIMITS = {'M': 8191, 'T': 511, 'C': 511}


def _instruction(element, kinds):
    if not isinstance(element, dict) or set(element) != {'kind', 'args'}:
        raise ValueError('Expected {kind, args}')
    kind, args = element['kind'], element['args']
    if kind not in kinds or not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise ValueError(f'Expected {kinds} with direct operands')
    preset = kind in ('TMR', 'TMRH', 'CNT')
    if len(args) != (2 if preset else 1):
        raise ValueError(f'Wrong operand count for {kind}')
    allowed = {'OUT': 'YM', 'SET': 'YM', 'TMR': 'T', 'TMRH': 'T', 'CNT': 'C', 'RST': 'CYM'}.get(kind, 'XYMTC')
    addr = args[0]
    if not _ADDRESS.fullmatch(addr) or addr[0] not in allowed or (
            addr[0] in _LIMITS and int(addr[1:]) > _LIMITS[addr[0]]):
        raise ValueError(f'{kind} requires an in-range direct {allowed} address (X/Y use octal)')
    if preset and (not re.fullmatch(r'K[1-9][0-9]{0,4}', args[1]) or int(args[1][1:]) > 32767):
        raise ValueError('Preset must be K1..K32767')
    return kind, args


def _operand(addr):
    return f'{addr[0]}0.{int(addr[1:], 8)}' if addr[0] in 'XY' else addr


def plan(rungs: list) -> tuple[list, list[str]]:
    if not isinstance(rungs, list) or not 1 <= len(rungs) <= 16:
        raise ValueError('Expected 1..16 LD networks')
    networks, expected = [], ['TKS K0']
    for n, rung in enumerate(rungs, 1):
        if not isinstance(rung, dict) or set(rung) - {'elements', 'comment'} or not isinstance(rung.get('comment', ''), str):
            raise ValueError(f'Invalid network {n}')
        elements = rung.get('elements')
        if not isinstance(elements, list) or not 2 <= len(elements) <= 7:
            raise ValueError(f'Network {n} needs 1..6 contact positions and an output')
        moves, right = [], 0
        for index, item in enumerate(elements[:-1]):
            branch = isinstance(item, dict) and set(item) == {'branch'}
            legs = item['branch'] if branch else [[item]]
            if branch and (not isinstance(legs, list) or not 2 <= len(legs) <= 3
                           or not all(isinstance(leg, list) and len(leg) == 1 for leg in legs)):
                raise ValueError('A branch requires two or three single NO/NC contacts')
            for parallel, (contact,) in enumerate(legs):
                kind, (addr,) = _instruction(contact, ('NO', 'NC'))
                nc = kind == 'NC'
                if parallel:
                    key = op = 'ORI' if nc else 'OR'
                else:
                    key = 'B' if nc else 'A'
                    op = (('LD', 'LDI') if branch or not index else ('AND', 'ANI'))[nc]
                moves.append((f'{key} {addr}', 0 if parallel else right))
                expected.append(f'{op} {_operand(addr)}')
            if branch and index:
                expected.append('ANB')
            right = 2 if branch else 1
        kind, args = _instruction(elements[-1], ('OUT', 'SET', 'TMR', 'TMRH', 'CNT', 'RST'))
        # A K-prefixed preset in the editor would declare a variable instead.
        moves.append((f'{kind} {args[0]}' + (' ' + args[1][1:] if len(args) == 2 else ''), right))
        expected.append(' '.join([kind, _operand(args[0]), *args[1:]]))
        networks.append(moves)
    return networks, expected + ['END']


def reject_duplicate_coils(rungs: list) -> None:
    """Refuse new logic that plan() accepts; projects saved earlier must stay readable."""
    writers = {}
    for n, rung in enumerate(rungs, 1):
        kind, addr = rung['elements'][-1]['kind'], rung['elements'][-1]['args'][0]
        if kind == 'RST' and addr[0] == 'C':
            continue  # resetting a counter is not a second coil
        first, at = writers.setdefault(addr, (kind, n))
        if at != n and not {first, kind} <= {'SET', 'RST'}:
            raise ValueError(f'Duplicate coil in network {n}: {addr} is already written by {first} in network {at} '
                             '(counted from 1); a later network overrides an earlier one, so write it once')


def verify(text: str, expected: list[str]) -> list[str]:
    actual = [' '.join(line.split()) for line in text.splitlines() if line.strip()]
    for n, (got, want) in enumerate(zip_longest(actual, expected), 1):
        if got != want:
            raise ValueError(f'Native readback mismatch at instruction {n}: expected {want!r}, got {got!r}')
    return actual
