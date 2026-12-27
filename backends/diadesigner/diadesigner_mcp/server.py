"""DVP28SV3 engineering in fresh, attended DIADesigner sessions only."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from .ladder import plan, reject_duplicate_coils, verify
from .project import OWNER, PROJECT, copy_source, create_folder, fingerprint, folder, owned, plain

MODEL = 'DVP28SV3'
VERSION = '1.15.0.334'
RULES = ('Octal X0..X17/Y0..Y13, decimal M0..8191/T0..511/C0..511. One to six NO/NC positions, '
         'including branches of two or three single contacts, then OUT/SET Y or M, CNT C, TMR/TMRH T '
         'or RST C/Y/M. Write each address from one network only: a second OUT, TMR/TMRH or CNT, or OUT '
         'mixed with SET/RST, is rejected. Use {kind,args}, {branch:[[contact],[contact]]}, '
         'K1..K32767 presets. Comments are request metadata only. Native jobs require an idle '
         'dedicated foreground desktop until completion; never retry a timed-out write automatically.')


def tools():
    model = {'model': {'type': 'string', 'enum': [MODEL]}}
    rungs = {'rungs': {'type': 'array', 'minItems': 1, 'maxItems': 16, 'items': {
        'type': 'object', 'required': ['elements'], 'additionalProperties': False,
        'properties': {'comment': {'type': 'string'}, 'elements': {'type': 'array', 'items': {'type': 'object'}}}}}}
    job = {'path': {'type': 'string', 'description': 'One project directory name inside the configured workspace.'},
           'hands_off': {'type': 'boolean', 'description': 'True only after the operator has released the PC.'}}
    def tool(name, description, properties, required=()):
        return {'name': name, 'description': description, 'inputSchema': {
            'type': 'object', 'additionalProperties': False, 'properties': properties, 'required': list(required)}}
    return [tool('list_targets', 'Report the offline profile, not a hardware or installation check.', {}),
            tool('validate', RULES, {**model, **rungs}, ['rungs']),
            tool('new_template', 'Create a fresh empty DVP28SV3 LD project from scratch, reopen and check task. '
                 'Never overwrites or changes trusted launch settings. Requires idle desktop.', job, job),
            tool('write_ladder', 'Create from a pinned empty LD project, compile, save, reopen and compare. '
                 'Overwrite backs up an owned project. ' + RULES,
                 {**model, **job, **rungs, 'overwrite': {'type': 'boolean'}}, [*job, 'rungs']),
            tool('compile', 'Rebuild a fresh copy of an owned project, check task and export. Requires idle desktop.', job, job),
            tool('read_program', 'Compile and export saved logic on a fresh copy; compare the entire IL and task. Requires idle desktop.', job, job)]


class Server:
    def __init__(self, workspace, template, digest, allow_write):
        self.workspace, self.template = workspace, template
        self.digest, self.allow_write = digest, allow_write

    def call(self, name, args):
        if name in ('new_template', 'write_ladder', 'compile', 'read_program') and not self.allow_write:
            raise PermissionError('Native desktop operations require --allow-write')
        schema = next((t['inputSchema'] for t in tools() if t['name'] == name), None)
        if schema is None or not isinstance(args, dict) or args.keys() - schema['properties'].keys():
            raise ValueError('Unknown tool or unexpected arguments')
        if args.get('model', MODEL) != MODEL:
            raise ValueError('Only DVP28SV3 is supported by this profile')
        if name == 'list_targets':
            return {'model': MODEL, 'designer': VERSION, 'native_opt_in': self.allow_write, 'instructions': RULES}
        writing = name == 'write_ladder'
        creating = name == 'new_template'
        if writing or name == 'validate':
            networks, expected = plan(args.get('rungs'))
            reject_duplicate_coils(args['rungs'])
            if name == 'validate':
                return {'ok': True, 'model': MODEL, 'expected_il': expected, 'compiled': False}
        if args.get('hands_off') is not True:
            raise PermissionError('Confirm operator hands_off before starting a native job')
        if not isinstance(args.get('overwrite', False), bool):
            raise ValueError('overwrite must be boolean')
        root = folder(self.workspace, args.get('path'))
        if os.name != 'nt' or not re.fullmatch(r'[A-Za-z]:[\\A-Za-z0-9_ .-]+', str(root)):
            raise ValueError('Use a local Windows workspace with simple ASCII path components')
        if not plain(self.workspace).is_dir() or self.workspace.resolve() != self.workspace:
            raise ValueError('Workspace must be an existing local directory without links')
        if writing:
            if not self.template or not self.digest or self.template.name != PROJECT or fingerprint(self.template) != self.digest:
                raise PermissionError('Configure a trusted empty SV3 template and its --template-sha256')
            if self.template.resolve().is_relative_to(root):
                raise PermissionError('Template cannot be inside the output project')
        from .native import Editor, desktop, no_editor
        with desktop():
            result = {'model': MODEL, 'designer': VERSION, 'written': False, 'simulation_verified': False,
                      'hardware_verified': False, 'ok': False, 'path': str(root)}
            if writing or creating:
                result['backup'] = str(root.with_suffix('.bak')) if root.exists() else None
                create_folder(self.workspace, args['path'], args.get('overwrite', False))
                if writing:
                    copy_source(self.template, root / PROJECT, self.digest)
            else:
                expected = plan(owned(root)['rungs'])[1]
            try:
                if writing or creating:
                    editor = Editor(root / PROJECT, create=creating)
                    if writing:
                        editor.write(networks)
                        result['build'] = editor.compile()
                        if result['build']['errors']:
                            return result
                    editor.save()
                    result['written'] = True
                    editor.close()
                digest = fingerprint(root / PROJECT)
                no_editor()
                scratch = Path(tempfile.mkdtemp(prefix='check_', dir=root))
                result['check_directory'] = str(scratch)
                copy_source(root / PROJECT, scratch / PROJECT, digest)
                reader = Editor(scratch / PROJECT)
                result['local_declarations'] = []
                if creating:
                    result['task'] = reader.task()
                    reader.close(discard=True)
                    if fingerprint(root / PROJECT) != digest:
                        raise ValueError('Template changed during verification')
                    result.update(ok=True, template=str(root / PROJECT), sha256=digest, compiled=False)
                    return result
                result['rebuild'] = reader.compile()
                if result['rebuild']['errors']:
                    return result
                result['task'] = reader.task()
                text = reader.export()
                reader.close(discard=True)
                result['il'] = verify(text, expected)
                if fingerprint(root / PROJECT) != digest:
                    raise ValueError('Project changed during verification')
                if writing:
                    marker = {'owner': OWNER, 'sha256': digest, 'rungs': args['rungs']}
                    with (root / 'sv3.json').open('x', encoding='utf-8') as output:
                        json.dump(marker, output, indent=2)
                result.update(ok=True, sha256=digest, readback_match=True)
            except Exception as exc:
                result['error'] = f'{type(exc).__name__}: {exc}. Inspect the job folder and owned editor before retrying.'
            return result


def serve(server):
    for line in sys.stdin.buffer:
        reply = {'jsonrpc': '2.0', 'id': None}
        try:
            message = json.loads(line)
        except (ValueError, UnicodeDecodeError):
            message = None
            reply['error'] = {'code': -32700, 'message': 'parse error'}
        if not isinstance(message, dict):
            reply.setdefault('error', {'code': -32600, 'message': 'invalid request'})
        elif 'id' not in message:
            continue
        else:
            reply['id'] = message['id']
            method = message.get('method')
            if method == 'initialize':
                reply['result'] = {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}},
                                   'serverInfo': {'name': OWNER, 'version': '0.1.0'}, 'instructions': RULES}
            elif method == 'ping':
                reply['result'] = {}
            elif method == 'tools/list':
                reply['result'] = {'tools': tools()}
            elif method == 'tools/call':
                params = message.get('params')
                try:
                    if not isinstance(params, dict):
                        raise ValueError('Expected tool parameters')
                    data = server.call(params.get('name'), params.get('arguments', {}))
                except Exception as exc:
                    data = {'ok': False, 'error': f'{type(exc).__name__}: {exc}'}
                reply['result'] = {'isError': data.get('ok') is False,
                                   'content': [{'type': 'text', 'text': json.dumps(data)}]}
            else:
                reply['error'] = {'code': -32601, 'message': 'method not found'}
        print(json.dumps(reply), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path.home() / 'SV3')
    parser.add_argument('--allow-write', action='store_true')
    parser.add_argument('--template', type=Path)
    parser.add_argument('--template-sha256')
    parser.add_argument('--fingerprint', type=Path, help='Hash the six source files of a trusted empty template and exit')
    args = parser.parse_args()
    if args.fingerprint:
        print(fingerprint(args.fingerprint))
        return
    serve(Server(args.workspace, args.template, args.template_sha256, args.allow_write))
