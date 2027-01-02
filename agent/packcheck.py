"""在生成、打包与实测之间核对同一版本的文件。摘要用于发现错版，不认证来源。"""
import hashlib
import json
import re
import shutil
import tempfile
import time
import zipfile
from pathlib import Path, PureWindowsPath

META = ('files.json', 'request.json', 'result.json')
SUFFIXES = ('.xlsx', '.zip', '.csv', '.h', 'hourglass.c', '驱动说明.md',
            'check_pins.c', 'review.json', 'patch.json', 'drc.json', 'drc.txt', 'netcheck.txt')


def sha(path):
    if not path.is_file():
        raise ValueError(f'缺少 {path.name}，请确认工程版本')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def metadata(folder):
    return {name: sha(folder / name) for name in META}


def selected(names):
    return sorted(name for name in names if name.lower().endswith(SUFFIXES))


def audit(folder, state, current, *, migrate=False):
    """同时检查独立保存的清单指纹和将交付的实物文件。"""
    if folder.name != state.get('id'):
        raise ValueError('版本目录与状态编号不一致')
    baseline = state.get('metadata')
    if baseline is None and not migrate:
        raise ValueError('旧版没有生成时的指纹，请重新核对图板并整理打样包')
    observed = metadata(folder)
    if baseline is not None:
        for name in META:
            if observed[name] != baseline.get(name):
                raise ValueError(f'{name} 已变更，请恢复原版本或重新生成')
    listing = json.loads((folder / 'files.json').read_text('utf-8-sig'))
    if not isinstance(listing, dict) or sorted(listing) != sorted(state['files']):
        raise ValueError('交付清单与生成记录不一致')
    files = selected(listing)
    extra = sorted(set(selected(current)) - set(files))
    if extra:
        raise ValueError('出现未登记文件，请确认是否混入其他版本：' + '、'.join(extra[:3]))
    root = (folder / 'out').resolve()
    used = set(META)
    inputs = {}
    for name in files:
        path = root / name
        if (name.casefold() in used or not name or '\\' in name or ':' in name
                or PureWindowsPath(name).drive or any(x in ('', '.', '..') for x in name.split('/'))
                or path.resolve() != path or not path.is_relative_to(root)):
            raise ValueError('打包清单有重复或无效路径：' + name)
        used.add(name.casefold())
        if not path.is_file():
            raise ValueError('缺少交付文件：' + name)
        if sha(path) != listing[name]:
            raise ValueError(name + ' 已变更，请恢复生成时的文件或创建新版本')
        inputs[name] = path
    for suffix, label in [('gerber.zip', 'Gerber'), ('bom.xlsx', 'BOM'), ('cpl.xlsx', '贴片坐标')]:
        matches = [f for f in files if f.lower().endswith(suffix)]
        if len(matches) != 1:
            raise ValueError(f'{label} 需要且只能有一份，当前 {len(matches)} 份')
    inputs.update({name: folder / name for name in META})
    return inputs, {name: listing[name] for name in files} | observed


def create(folder, state, current, *, migrate=False):
    inputs, expected = audit(folder, state, current, migrate=migrate)
    for name, path in inputs.items():
        if name.lower().endswith('.zip'):
            try:
                with zipfile.ZipFile(path) as z:
                    if not any(i.file_size for i in z.infolist() if not i.is_dir()) or z.testzip():
                        raise ValueError(name + ' 为空或校验失败')
            except zipfile.BadZipFile as exc:
                raise ValueError(name + ' 压缩包损坏') from exc
    dest = folder / 'prototype.zip'
    if state.get('packed') and state.get('bundle_sha') and dest.is_file() and sha(dest) == state['bundle_sha']:
        return state['bundle_sha'], ''
    # 先写临时包并逐项回读。异常时保留已有的打样包。
    with tempfile.TemporaryDirectory(dir=folder) as work:
        temp = Path(work) / dest.name
        with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, path in inputs.items():
                z.write(path, name)
        with zipfile.ZipFile(temp) as z:
            if sorted(z.namelist()) != sorted(expected):
                raise ValueError('压缩包目录与清单不一致')
            for name, digest in expected.items():
                with z.open(name) as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                        raise ValueError(name + ' 在打包期间变更，已停止')
        digest = sha(temp)
        backup = ''
        if dest.exists():
            backup = f'prototype-before-{time.time_ns()}.zip'
            shutil.copy2(dest, folder / backup)
        temp.replace(dest)
    if migrate:
        state['metadata'] = {name: expected[name] for name in META}
        state['migrated'] = True
    return digest, backup


def verify(folder, state, current):
    if not state.get('packed') or not re.fullmatch('[0-9a-f]{64}', state.get('bundle_sha', '')):
        raise ValueError('尚无打样包指纹，请先核对图板并整理打样包')
    inputs, hashes = audit(folder, state, current)
    if sha(folder / 'prototype.zip') != state['bundle_sha']:
        raise ValueError('prototype.zip 与打包记录不一致，请核对样板来源后恢复对应版本')
    return dict(id=state['id'], project=state['sha'], bundle=state['bundle_sha'],
                count=len(inputs), migrated=bool(state.get('migrated')),
                files={k: v for k, v in hashes.items()
                       if k.lower().endswith(('gerber.zip', 'bom.xlsx', 'cpl.xlsx'))})
