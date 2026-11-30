"""Independent whole-source review of inactive Account4. No candidate import."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

OUT = Path('/workspace/scratch/ae335eba85e3/root_account4_review1')
LOCAL = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/account-runtime-application-prepared1')
primary = {row['name']: row for row in json.loads((OUT / 'primary-indexes.json').read_bytes())}
index = json.loads(primary['accountIndex']['body'])


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def bound(raw, row):
    observed = identity(raw)
    assert all(observed[key] == row[key] for key in observed)
    return observed


data = {}
matched = []
for row in index['rows']:
    raw = (LOCAL / row['path']).read_bytes()
    bound(raw, row)
    data[row['path']] = raw
    matched.append({'row': row, 'body': raw.decode(), 'verification': 'WHOLE_LOCAL_BYTES_MATCH_FRESH_PRIMARY_INDEX'})
assert len(matched) == 41 and sum(row['row']['bytes'] for row in matched) == 880415
(OUT / 'matched-primary-index.json').write_text(json.dumps(matched, ensure_ascii=False, indent=2) + '\n')
inverse = json.loads(data['full-source-inverse.json'])
checks = []
for pair in inverse['pairs']:
    before_path = 'before/' + pair['beforeRepositoryPath']
    after_path = 'after/' + pair['afterRepositoryPath']
    before, after = data[before_path], data[after_path]
    bound(before, pair['before']); bound(after, pair['after'])
    parts, cursor = [], 0
    for op in pair['operations']:
        i, j = op['beforeOffset'], op['afterOffset']
        old, new = op['beforeUTF8'].encode(), op['afterUTF8'].encode()
        assert i >= cursor and before[i:i + len(old)] == old
        assert len(old) == op['beforeBytes'] and len(new) == op['afterBytes']
        assert hashlib.sha256(old).hexdigest() == op['beforeSHA256']
        assert hashlib.sha256(new).hexdigest() == op['afterSHA256']
        parts.append(before[cursor:i])
        assert sum(map(len, parts)) == j
        parts.append(new); cursor = i + len(old)
    parts.append(before[cursor:]); assert b''.join(parts) == after
    parts, cursor = [], 0
    for op in pair['operations']:
        i, j = op['beforeOffset'], op['afterOffset']
        old, new = op['beforeUTF8'].encode(), op['afterUTF8'].encode()
        assert j >= cursor and after[j:j + len(new)] == new
        parts.append(after[cursor:j]); assert sum(map(len, parts)) == i
        parts.append(old); cursor = j + len(new)
    parts.append(after[cursor:]); assert b''.join(parts) == before
    name = Path(pair['afterRepositoryPath']).name
    (OUT / (name + '.diff')).write_text(''.join(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True),
                                        fromfile=pair['beforeRepositoryPath'], tofile=pair['afterRepositoryPath'])))
    checks.append({'beforePath': pair['beforeRepositoryPath'], 'afterPath': pair['afterRepositoryPath'],
                   'before': pair['before'], 'after': pair['after'], 'splices': len(pair['operations']),
                   'wholeForwardReverse': True})
assert len(checks) == 6 and sum(row['splices'] for row in checks) == 153
selected = json.loads(data['selected-tree-elements.json'])
assert len(selected) == 9 and len({row['path'] for row in selected}) == 9
for row in selected:
    assert row['path'].startswith('Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime/')
    bound(data['after/' + row['path']], row)
request = json.loads(data['after/Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime/requests/current-account.json'])
report = {'schema': 'root-current-application-account4-review-v1',
          'status': 'WHOLE_INVERSE_VERIFIED_SEMANTIC_REVIEW_PENDING',
          'indexGitBlob': primary['accountIndex']['gitBlob'], 'payloads': 41, 'payloadBytes': 880415,
          'sourcePairs': checks, 'selected': selected, 'peerGitBlob': primary['accountPeer']['gitBlob'],
          'runtimeExecuted': False, 'testsExecuted': 0, 'candidateImports': 0, 'SwiftEdits': 0,
          'actualProducts': None, 'requestTopLevelKeys': list(request)}
(OUT / 'independent-review.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'pairs': 6, 'splices': 153, 'newPaths': 9, 'payloads': 41}))
