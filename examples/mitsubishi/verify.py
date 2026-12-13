"""Compare a saved FX3U MAIN inspection with the case's GX Works2 1.580E export."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


HEADER = ['Step No.', 'Line Statement', 'Instruction', 'I/O(Device)', 'Blank', 'PI Statement', 'Note']


def _read_export(path: Path) -> list[list[str]]:
    instructions = []
    with path.open(encoding='utf-16', newline='') as file:
        rows = csv.reader(file, delimiter='\t', strict=True)
        next(rows, None)  # The title follows the local project name.
        if next(rows, None) != ['PLC Information:', 'FXCPU FX3U/FX3UC'] or next(rows, None) != HEADER:
            raise ValueError('Expected an English GX Works2 FX3U program export')
        for step, _, op, operand, _, _, _ in rows:
            if op and step.isdecimal():
                instructions.append([op])
            elif op or step or not operand or not instructions:
                raise ValueError(f'Invalid continuation at line {rows.line_num}')
            # GX Works2 puts the preset on a continuation row and pads X/Y addresses.
            if operand:
                instructions[-1].append(re.sub(r'^([XY])0+(?=\d)', r'\1', operand))
    if not instructions or instructions[-1] != ['END']:
        raise ValueError('Missing final END instruction')
    return instructions


def verify(folder: Path, snapshot: dict) -> None:
    """Accept the data field of mitsubishi_inspect_gxw_project, not a generation result."""
    if (snapshot['kind'], snapshot['cpu_menu'], snapshot['program_name'], snapshot['target_mode']) != (
        'gxw_file_snapshot', 'FX3U/FX3UC', 'MAIN.Program.pou', 'ladder'
    ):
        raise ValueError('Expected a saved FX3U MAIN Ladder snapshot')
    coverage = snapshot['coverage']
    networks = snapshot['networks']
    if (coverage['parse_status'] != 'complete' or coverage['unknown_instructions'] or
            not networks or not len(networks) == coverage['network_count'] == coverage['parsed_network_count']):
        raise ValueError('Saved program inspection is incomplete')
    saved = [[item['op'], *item['args']] for net in networks for item in net['raw_instructions']]
    expected = _read_export(folder / 'native' / 'MAIN.csv')
    if saved != expected:
        raise ValueError('Saved instructions differ from the reopened MAIN export')
    request = json.loads((folder / 'request.json').read_text(encoding='utf-8'))
    comments = {item['address']: item['comment'] for item in request['device_comments']}
    if snapshot['device_comments'] != comments:
        raise ValueError('Saved device comments differ from the case request')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('snapshot', type=Path, help='JSON data object from mitsubishi_inspect_gxw_project')
    args = parser.parse_args()
    verify(args.case, json.loads(args.snapshot.read_text(encoding='utf-8')))
    print('FX3U MAIN: ordered instructions and device comments match')
