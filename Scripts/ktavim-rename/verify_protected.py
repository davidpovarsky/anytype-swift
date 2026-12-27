#!/usr/bin/env python3
"""Compare the literal stream to the clean base, independently of positive rules."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import sys

from rename import HERE, ROOT, Plan, archived, git, mapped, scope
from swift_scan import scan

APPROVALS = HERE / 'allowed-changes.json'


def compare(expected, actual):
    for path in sorted(expected.keys() | actual.keys()):
        left, right = expected.get(path, {}), actual.get(path, {})
        for value in sorted(left.keys() | right.keys()):
            before, after = left.get(value, 0), right.get(value, 0)
            if after != before:
                yield f'{path}: {value!r} expected {before}, found {after}'


def context(source, a, b):
    start = source.rfind('\n', 0, a) + 1
    prev = source.rfind('\n', 0, start-1) + 1 if start else 0
    end = source.find('\n', b)
    return ((source[prev:start].strip() + ' ' if start else '') +
            source[start:a].lstrip() + '<VALUE>' + source[b:end if end >= 0 else None].rstrip())


def inventory(plan, capture=True):
    """Only the original bytes and independent approvals determine permitted deltas.

    Keep each Swift fragment in order, even empty interpolated ones. Also bind
    delimiters and freeze non-Swift inputs byte for byte except approved lines.
    """
    rules = json.loads(APPROVALS.read_text()) if capture else {}
    literals, changes, hashes = {}, {}, {}
    for path in plan.paths:
        if not scope(path) or archived(path):
            continue
        file = plan.root / path
        if file.is_symlink() or not file.is_file():
            continue
        dest = mapped(path) if capture else path
        allowed = defaultdict(deque)
        for site, old, new in rules.get(path, ()):
            allowed[site, old].append(new)
        if path.endswith('.swift'):
            source = file.read_bytes().decode()
            values = []
            delimiters = hashlib.sha256()
            for kind, a, b in scan(source):
                if kind == 'delimiter':
                    delimiters.update(source[a:b].encode() + b'\0')
                if kind != 'literal':
                    continue
                value = source[a:b]
                if allowed and 'pinkha' in value.lower():
                    key = context(source, a, b), value
                    if allowed.get(key):
                        changes.setdefault(dest, {})[str(len(values))] = allowed[key].popleft()
                values.append(value)
            literals[dest] = values
            hashes[dest] = delimiters.hexdigest()
        else:
            data = file.read_bytes()
            if allowed:
                lines = data.decode().splitlines(keepends=True)
                for i, line in enumerate(lines):
                    old = line.rstrip('\r\n')
                    key = '<LINE>', old
                    if allowed.get(key):
                        lines[i] = allowed[key].popleft() + line[len(old):]
                data = ''.join(lines).encode()
            hashes[dest] = hashlib.sha256(data).hexdigest()
    return dict(literals=literals, changes=changes, hashes=hashes)


def differences(base, actual):
    for path in sorted(base['hashes'].keys() | actual['hashes'].keys()):
        if base['hashes'].get(path) != actual['hashes'].get(path):
            yield f'{path}: file or literal delimiters changed'
    for path, values in base['literals'].items():
        other = actual['literals'].get(path, [])
        changes = base['changes'].get(path, {})
        if len(values) != len(other):
            yield f'{path}: expected {len(values)} literal fragments, found {len(other)}'
        for i, (before, after) in enumerate(zip(values, other)):
            expected = changes.get(str(i), before)
            if after != expected:
                yield f'{path}: literal #{i+1} expected {expected[:100]!r}, found {after[:100]!r}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--snapshot', type=Path, default=HERE / 'snapshot.json')
    group.add_argument('--capture', type=Path, help='write a new baseline to an unused path')
    args = parser.parse_args()
    root = args.root.resolve()
    plan = Plan(root)
    if args.capture:
        if not plan.moves or plan.errors or git(root, 'status', '--porcelain'):
            plan.report()
            sys.exit('capture requires a clean, classified pre-rename checkout')
        data = dict(commit=git(root, 'rev-parse', 'HEAD').decode().strip(), files=plan.values,
                    **inventory(plan))
        with args.capture.open('x') as file:
            # One file per line keeps repeated captures diffable without expanding
            # the large generated Swift string tables to hundreds of thousands of lines.
            file.write('{\n')
            for key in ('commit', 'files', 'changes', 'hashes'):
                file.write(json.dumps(key) + ': ' + json.dumps(data[key], ensure_ascii=False,
                           sort_keys=True, indent=2) + ',\n')
            file.write('"literals": {\n')
            file.write(',\n'.join(json.dumps(p) + ': ' + json.dumps(values, ensure_ascii=False)
                                  for p, values in sorted(data['literals'].items())))
            file.write('\n}}\n')
        print('Captured', len(data['hashes']), 'files at', data['commit'])
        return
    data = json.loads(args.snapshot.read_text())
    errors = plan.errors + list(compare(data['files'], plan.values))
    for path in git(root, 'ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')[:-1]:
        if scope(path) and not archived(path):
            errors.append(f'{path}: unexpected untracked file')
    if plan.moves:
        errors.append('unmoved paths remain')
    errors.extend(differences(data, inventory(plan, capture=False)))
    for line in errors:
        print(line)
    print(f"{len(data['hashes'])} files, {sum(map(len, data['literals'].values()))} Swift literal fragments, "
          f"{sum(map(len, data['changes'].values()))} approved Swift changes against {data['commit']}, "
          f"{len(errors)} failures")
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
