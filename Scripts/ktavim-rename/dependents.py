#!/usr/bin/env python3
"""Emit a read-only index of downstream consumers from a pre-rename checkout."""
import argparse
import gzip
from collections import defaultdict
from functools import cache
from pathlib import Path
import re
import string

from rename import ROOT, Plan, WORD, archived, replace

FOLDERS = {'Tools', '.github', 'docs', 'source-carriers', 'evidence', 'Evidence', '.agents', 'Config', 'Scripts'}
# Split large minified manifests in C, avoiding regex backtracking over
# entire base64 payloads or long, unbranded file names.
WORD_BYTES = (string.ascii_letters + string.digits + '_./+-').encode()
SEPARATORS = bytes(i if i in WORD_BYTES else 32 for i in range(256))


def references(data):
    # Seek directly to hits. Some source carriers have a whole manifest on
    # one line, with only a handful of relevant paths among millions of words.
    if b'\0' in data:
        return
    lower = data.lower()
    offset, line = 0, 1
    while (hit := lower.find(b'pinkha', offset)) >= 0:
        line += data.count(b'\n', offset, hit)
        end = data.find(b'\n', hit)
        if end == -1:
            end = len(data)
        start = max(offset, data.rfind(b'\n', offset, hit) + 1)
        words = data[start:end].translate(SEPARATORS)
        selected = set()
        while hit < end:
            left = words.rfind(b' ', 0, hit-start) + 1
            right = words.find(b' ', hit-start)
            if right == -1:
                right = len(words)
            word = words[left:right]
            if b'pinkha' in word or b'Pinkha' in word or b'PINKHA' in word:
                selected.add(word)
            hit = lower.find(b'pinkha', start+right, end)
            if hit == -1:
                break
        for word in sorted(selected):
            yield line, word.decode().strip('.')
        offset = end + 1
        line += 1


def priority(p):
    if p.startswith('.github/workflows/'):
        return 0
    if Path(p).suffix in {'.py', '.sh', '.rb', '.swift', '.js', '.ps1', '.yml', '.yaml', '.ts', '.bash', '.zsh', '.mjs'}:
        return 1
    return 2


def rows(root):
    plan = Plan(root)
    names = set()
    for p in plan.moves:
        names.update(old for old, new in zip(p.split("/"), plan.moves[p].split("/")) if old != new)
    for p, new in plan.edits.items():
        if p in plan.files:
            original = plan.files[p][0]
            names.update(w for w in set(WORD.findall(original)) if replace(w) in new)
    names.discard('Pinkha')
    names.discard('pinkha')
    ui = tuple(sorted(key for key in plan.ui
                      if len(key) > 8 and not plan.rules.protects('literal', key)))

    @cache
    def relevant(ref):
        return (any(w in names for w in WORD.findall(ref)) or
                re.search(r'(?:Sources|Tests|AnytypeTests)/Pinkha\b|Modules/Pinkha|pinkha-any-(?:integration|host)-probe', ref)
                or ref.startswith(ui))

    for p in sorted(plan.paths, key=lambda p: (priority(p), p)):
        if p.startswith('Scripts/ktavim-rename/') or not (p.split('/')[0] in FOLDERS or archived(p)):
            continue
        f = root / p
        if f.is_symlink() or not f.is_file():
            continue
        hits = defaultdict(list)
        for line, ref in references(f.read_bytes()):
            if relevant(ref):
                hits[ref].append(line)
        for ref, lines in hits.items():
            yield priority(p), p + ':' + ','.join(map(str, lines)) + '\t' + ref


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--out', type=Path, help='split the index into scripts and compressed data')
    args = parser.parse_args()
    header = 'file:lines\told path or name\n'
    if args.out:
        with (args.out/'path-dependents.tsv').open('w') as scripts, gzip.GzipFile(
                args.out/'path-dependents-data.tsv.gz', 'wb', mtime=0, compresslevel=3) as data:
            scripts.write(header)
            data.write(header.encode())
            for group, row in rows(args.root.resolve()):
                if group < 2:
                    scripts.write(row+'\n')
                else:
                    data.write((row+'\n').encode())
    else:
        print(header, end='')
        for group, row in rows(args.root.resolve()):
            print(row)
