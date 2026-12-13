"""Clone only native source files, never previous compiler output or backups."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import stat
from pathlib import Path

PROJECT = 'Agent_DVP28SV3_Digital'
DEVICE = 'PLC_DVP28SV3'
FILES = (PROJECT + '.diade', *(f'{DEVICE}/{DEVICE}.{ext}' for ext in ('adedt', 'dpnt', 'mt', 'plc', 'prog')))
OWNER = 'diadesigner-mcp'


def plain(path: Path) -> Path:
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise PermissionError(f'Linked project paths are not allowed: {path.name}')
    return path


def fingerprint(source: Path) -> str:
    plain(source)
    plain(source / DEVICE)
    digest = hashlib.sha256()
    for name in FILES:
        file = plain(source / name)
        if not file.is_file() or not 0 < file.stat().st_size <= 8 * 1024 * 1024:
            raise ValueError(f'Invalid native source: {name}')
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()


def copy_source(source: Path, destination: Path, sha256: str):
    if fingerprint(source) != sha256:
        raise PermissionError('Native source fingerprint mismatch')
    destination.mkdir()
    (destination / DEVICE).mkdir()
    for name in FILES:
        shutil.copyfile(source / name, destination / name)
    if fingerprint(destination) != sha256:
        raise PermissionError('Native source changed during copy')


def folder(workspace: Path, name: str) -> Path:
    if not isinstance(name, str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,39}', name) or re.fullmatch(
        r'CON|NUL|PRN|AUX|(?:COM|LPT)[0-9]', name, re.I
    ):
        raise ValueError('path must be a single project name, not a filesystem path')
    return workspace / name


def owned(root: Path):
    marker = plain(root) / 'sv3.json'
    if not marker.is_file():
        raise PermissionError('Not an owned SV3 project')
    data = json.loads(plain(marker).read_text(encoding='utf-8'))
    if data.get('owner') != OWNER or data.get('sha256') != fingerprint(root / PROJECT):
        raise PermissionError('Unowned or modified SV3 project')
    return data


def create_folder(workspace: Path, name: str, overwrite: bool) -> Path:
    root = folder(workspace, name)
    if root.exists() and overwrite is True:
        owned(root)
        backup = root.with_suffix('.bak')
        if backup.exists() or backup.is_symlink():
            raise FileExistsError('Backup already exists; choose another project name')
        root.rename(backup)
    root.mkdir()
    return root
