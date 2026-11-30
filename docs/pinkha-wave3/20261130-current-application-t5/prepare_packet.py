#!/usr/bin/env python3
"""Inventory exact source packet originals for immutable Git storage."""
from pathlib import Path
import hashlib
import json
HERE=Path(__file__).resolve().parent
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
  'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
paths=[]
for directory in ('after','before','originals','current'):
 paths.extend(p for p in sorted((HERE/directory).rglob('*')) if p.is_file())
for name in ('README.md','derive_initial.py','derive_context_profile.py','derive_runner_request.py',
             'qualify_current.fragment.py','run_current.fragment.py','seal_source.py','prepare_packet.py',
             'source-data.json','full-source-inverse.json','selected-tree-elements.json','tree-inverse-plan.json',
             'source-review.json','activation-prerequisites.json','primary-base-commit.original.json',
             'primary-new-namespace-absence.original.json','primary-legacy-run-identity.json','native-original-source-join.json'):
 paths.append(HERE/name)
rows=[]
for path in paths:
 body=path.read_bytes();body.decode('utf-8')
 rows.append({'path':path.relative_to(HERE).as_posix(),'mode':'100644',**pin(body)})
assert len({r['path'] for r in rows})==len(rows)
(HERE/'payload-list.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
print(json.dumps({'files':len(rows),'bytes':sum(r['bytes'] for r in rows),
                  'selected':12,'candidateImports':0,'tests':0}))
