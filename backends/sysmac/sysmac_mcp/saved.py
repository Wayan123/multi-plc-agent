"""Read the native Sysmac 1.47 project index and task files, never write them."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from uuid import UUID


def _file(folder: Path, entity: ET.Element) -> Path:
    return folder / f"{UUID(entity.attrib['id'])}.xml"


def controller(folder: Path, project: str, device: str) -> ET.Element:
    index = ET.parse(folder / f"{folder.name}.oem")
    solution, = index.findall(".//Entity[@type='Solution']")
    if solution.get('id') != folder.name or solution.get('name') != project:
        raise ValueError('Saved solution identity differs from the open project')
    cpu, = solution.findall(".//Entity[@type='Device']")
    # The index can say NJ501 for an NX1P2. Check the controller settings instead.
    settings = ET.parse(_file(folder, cpu))
    model = f"{settings.findtext('ModelName')}-{settings.findtext('ModelDetail')}"
    if model != device:
        raise ValueError(f'Saved CPU is {model}, expected {device}')
    return cpu


def _assignment(folder: Path, cpu: ET.Element, program: str, tracking: str) -> dict | None:
    matches = []
    for task in cpu.findall(".//Entity[@type='NexTask']"):
        rows = ET.parse(_file(folder, task)).findall('Programs/AssociatedProgramData')
        for position, row in enumerate(rows, start=1):
            same_name = row.get('ProgramName') == program
            same_id = row.get('IniFileTrackingId', '').replace('-', '').lower() == tracking
            if not same_name and not same_id:
                continue
            if not (same_name and same_id and task.get('subtype') == 'Base'
                    and task.get('name') == 'PrimaryTask' and row.get('InstanceName') == program
                    and row.get('StartupSetting') == 'TRUE' and row.get('IsDebugProgram') == 'false'
                    and row.get('SequenceNumber') == str(position)):
                return None
            matches.append({'name': task.get('name'), 'program': program, 'initial_status': 'Run',
                            'sequence': position})
    return matches[0] if len(matches) == 1 else None


def read_program(folder: Path, project: str, device: str, program: str) -> dict:
    cpu = controller(folder, project, device)
    pou, = [p for p in cpu.findall(".//Entity[@type='Program']")
            if p.get('name') == program and p.get('subtype') == 'MultipartLadder']
    task = _assignment(folder, cpu, program, UUID(pou.attrib['trackingId']).hex)
    sections = [{'name': body.attrib['name'], 'listing': _file(folder, body).read_text(encoding='utf-8-sig')}
                for body in pou.findall(".//Entity[@type='PouBody'][@subtype='Ladder']")]
    variables = pou.find(".//Entity[@type='Variables'][@subtype='Ladder']")
    return {'solution_dir': str(folder), 'project_name': project, 'device': device,
            'sections': sections, 'task': task, 'task_bound': task is not None,
            'variables_text': _file(folder, variables).read_text(encoding='utf-8-sig') if variables is not None else ''}
