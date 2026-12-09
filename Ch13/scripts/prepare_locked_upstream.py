"""Prepare original Ch13 upstream assets using the immutable historical byte lock.

Public upstream retrieval only. Existing directories are verified, never repaired
or overwritten. Text LF -> CRLF is allowed solely when exact locked size AND
SHA256 match. Binary assets are never transformed.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import urlopen

UPSTREAM = 'https://github.com/iit-DLSLab/locomanipulation-teleop-isaaclab'
PIN = 'd010212c3f5c9e6e5542ada61cfdacc19b00f775'
TARGET = 'upstream-iit-locomanipulation-d010212'
BASE = 'https://raw.githubusercontent.com/iit-DLSLab/locomanipulation-teleop-isaaclab/'
TEXT_SUFFIXES = {'.py', '.yaml', '.yml', '.sh', '.txt', '.msg', '.xml', '.md',
                 '.obj', '.usda', '.diff'}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def matches(data, row):
    return len(data) == row['bytes'] and sha256(data) == row['sha256']


def validate_rows(rows):
    seen = set()
    for row in rows:
        path = PurePosixPath(row['path'])
        if (path.is_absolute() or '..' in path.parts or not path.parts
                or str(path) != row['path'] or '\\' in row['path'] or row['path'] in seen):
            raise ValueError(f'Unsafe or duplicate asset path: {row["path"]}')
        if (type(row['bytes']) is not int or not 0 < row['bytes'] <= 100 * 1024 * 1024
                or not re.fullmatch('[0-9a-f]{64}', row['sha256'])):
            raise ValueError(f'Invalid locked size/hash: {path}')
        seen.add(row['path'])


def locked_bytes(data, row):
    if matches(data, row):
        return data, 'raw_exact'
    path = PurePosixPath(row['path'])
    if (path.suffix.lower() in TEXT_SUFFIXES or path.name == 'LICENSE') and (
            b'\r' not in data and b'\x00' not in data and
            len(data) + data.count(b'\n') == row['bytes']):
        # Only known text types, strictly valid UTF-8, exact old digest.
        try:
            data.decode('utf-8', errors='strict')
        except UnicodeDecodeError:
            pass
        else:
            candidate = data.replace(b'\n', b'\r\n')
            if matches(candidate, row):
                return candidate, 'lf_to_locked_crlf'
    raise ValueError(f'Locked asset mismatch: {row["path"]}')


def fetch(row):
    url = BASE + PIN + '/' + quote(row['path'], safe='/')
    with urlopen(url, timeout=60) as response:
        return response.read(row['bytes'] + 1)


def prepare(target, rows, fetcher=fetch, verify_only=False):
    validate_rows(rows)
    existing = target.exists()
    if verify_only and not existing:
        raise FileNotFoundError(target)
    if existing:
        if not target.is_dir():
            raise ValueError(f'Expected asset directory: {target}')
    else:
        target.mkdir()  # exclusive, never overwrite an existing directory
    results = []
    for row in rows:
        dest = target.joinpath(*PurePosixPath(row['path']).parts)
        if existing:
            data = dest.read_bytes()
            if not matches(data, row):
                raise ValueError(f'Existing asset mismatch (unchanged): {row["path"]}')
            mode = 'existing_exact'
            source_bytes = len(data)
            source_sha = sha256(data)
        else:
            raw = fetcher(row)
            source_bytes = len(raw)
            source_sha = sha256(raw)
            data, mode = locked_bytes(raw, row)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as output:
                output.write(data)
        # Independently read bytes on disk after writing.
        saved = dest.read_bytes()
        if not matches(saved, row):
            raise ValueError(f'Disk asset mismatch: {row["path"]}')
        results.append(dict(path=row['path'], mode=mode, source_bytes=source_bytes,
                            source_sha256=source_sha, bytes=len(saved),
                            sha256=sha256(saved)))
        print(f'{mode}: {row["path"]}', flush=True)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--verify-only', action='store_true')
    ap.add_argument('--report', type=Path)
    args = ap.parse_args()
    repo = Path(__file__).resolve().parents[2]
    lock_path = repo/'Ch13/dependencies/section_13_5_reuse.lock.json'
    raw = lock_path.read_bytes()
    lock = json.loads(raw)
    if (lock['upstream']['url'] != UPSTREAM or lock['upstream']['commit'] != PIN
            or len(lock['files']) != 94):
        raise ValueError('Unexpected upstream pin or asset count')
    if args.report is not None and args.report.exists():
        raise FileExistsError(args.report)
    target = repo.parent/TARGET
    rows = prepare(target, lock['files'], verify_only=args.verify_only)
    receipt = dict(result='PASS', upstream=UPSTREAM, pin=PIN,
                   lock_sha256=sha256(raw), asset_count=len(rows),
                   raw_exact=sum(x['mode']=='raw_exact' for x in rows),
                   crlf_restored=sum(x['mode']=='lf_to_locked_crlf' for x in rows),
                   existing_exact=sum(x['mode']=='existing_exact' for x in rows),
                   files=rows, redistribution='NOT_AUTHORIZED_BY_VERIFICATION')
    if args.report is not None:
        with args.report.open('x', encoding='utf-8') as output:
            json.dump(receipt, output, indent=2)
            output.write('\n')
    print('ASSET_HASH_PASS', len(rows), target)


if __name__ == '__main__':
    main()
