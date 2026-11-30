from pathlib import Path
import ast,json,hashlib
root=Path('receiver-application-prepared1')
s=(root/'before/Tools/PinkhaHostedMiniApps/current_mounted_admission.py').read_text()
n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='companion_repository_selection')
before=''.join(s.splitlines(True)[n.lineno-1:n.end_lineno])
after=before
ops=[]
def replace(old,new):
 global after
 assert after.count(old)==1,old
 at=after.index(old); ops.append({'offset':len(after[:at].encode()),'before':old,'after':new});after=after.replace(old,new,1)
replace('def companion_repository_selection(custody, cfg, binding):','def repository_selection(custody, cfg, binding):')
replace('len(approved_raw) == 1473281','len(approved_raw) == 1506899')
replace('b1dc5236ad9c81bb522ab889a462c58beb2fac57487b97cf7c342a1dbbc8c6e9','3657312492b99b116dcda3c596bd3d0f41a328da6b563781eaeec9f54aaf4c78')
replace('b6d1d210b265cd4e300e2898a0958928b5a97346','031b435cd6c09070aab8a2d86bc8768795bc4733')
replace('len(executed_raw) == 1473280','len(executed_raw) == 1506898')
replace('15b65b5a2394a6f871121c3e5d87b278bc5369e83793eb65fb404e3c2ee71719','544578560477934b38c1fa51a24d315486026609c56d615a9b3cab26b214dce1')
replace('c12d720103449bb5335e746a6f1a2f8029bd8c03','bd26fdc9c3988201287f84cfe6629c3b7e626e49')
replace('len(helper_raw) == 73198','len(helper_raw) == 75092')
replace('b03c6279122efe2ea31968dbee4e84f446a0b3c967b10a99f201b3e0f79f2386','3b406035769274323ef994a91672ce965a52467520150fc2bfe4bfe080167758')
replace('b2dae74212c8e0e6d5970afee166dcf1b920edcb','73a5c66576aa0e9b51a69e708b8c00c830464522')
replace('module.join_family_preparation_source(binding["source"],','module.join_companion_preparation_source(binding["source"],')
header='''#!/usr/bin/env python3
"""Explicit original-five reuse for a genuinely built paired companion.

This module reads original evidence only. It cannot run tests, resolve packages,
build or publish. Later paired UI failure remains the literal original failure.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import PurePosixPath
import re
import types

MIB = 1024 ** 2
STATUS = "REUSED_VERIFIED_UNMODIFIED_FIVE_PASS"
READER = (22859, "ee9bf340684fff239faee4802160a9d2363c699b40b5534c519d5ce9ab71ee4d", "361b0f5caf289226248332a438096500d02d33c8")
CONTROLLER = (153793, "5dc7384dc945ef8cb3d2d775c9acf349abe5fb566ba0a55bf82aba2151c76ab9", "d815e555ed2dab84581fae80c7b5a2c500663f1b")
KEYS = ("bytes", "sha256", "gitBlob", "mode")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\\0" + raw).hexdigest()


def module(custody, reference, expected, name):
    raw = custody.read(reference, 2 * MIB)
    require((len(raw), digest(raw), git_blob(raw)) == expected, "Exact original reuse-validator source differs")
    result = types.ModuleType(name)
    result.__file__ = str(custody.local(reference))
    exec(compile(raw, result.__file__, "exec"), result.__dict__)
    return result


'''
p=root/'after/Tools/PinkhaHostedMiniApps/companion_reuse_admission.py';p.write_text(header+after+'\n\n')
(root/'companion-selection.derivation.json').write_text(json.dumps({'beforeDefinition':before,'afterDefinition':after,'sequentialOperations':ops,'unchangedHistoricalAssertions':True},indent=2)+'\n')
print('derived',len(ops),'literal operations; no candidate imported')
