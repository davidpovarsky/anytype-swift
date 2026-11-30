"""Mechanical source-only UI02 map and Git-tree derivation; no candidate import."""
from pathlib import Path
import copy
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE = 'f7ce4474e94c9afe9456c5a51f64f03d7347f6d5'
BASELINE = '586c98bcc17dee425664224e508fc0e8df277678'
MAP_PATH = 'docs/any-engine-port/SOURCE_REFACTOR_MAP.json'
UI02 = HERE.parent / 'ui02-content-alignment-prepared1'

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def identity(raw):
    return {'bytes': len(raw), 'sha256': sha(raw), 'gitBlob': git_blob(raw)}

def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()

def save(relative, raw):
    p = HERE / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        assert p.read_bytes() == raw, ('Create-only output differs', relative)
    else:
        p.write_bytes(raw)
    return {'path': relative, **identity(raw)}

def literal_inverse(before, after):
    a, b = before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True)
    aa = [0]; bb = [0]
    for x in a: aa.append(aa[-1] + len(x.encode()))
    for x in b: bb.append(bb[-1] + len(x.encode()))
    operations = []
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal': continue
        old = before[aa[a0]:aa[a1]]; new = after[bb[b0]:bb[b1]]
        operations.append({'beforeOffset': aa[a0], 'beforeBytes': len(old),
            'afterOffset': bb[b0], 'afterBytes': len(new),
            'beforeSHA256': sha(old), 'afterSHA256': sha(new),
            'beforeUTF8': old.decode(), 'afterUTF8': new.decode()})
    fwd = before
    for op in reversed(operations):
        i, n = op['beforeOffset'], op['beforeBytes']
        assert fwd[i:i+n] == op['beforeUTF8'].encode()
        fwd = fwd[:i] + op['afterUTF8'].encode() + fwd[i+n:]
    inv = after
    for op in reversed(operations):
        i, n = op['afterOffset'], op['afterBytes']
        assert inv[i:i+n] == op['afterUTF8'].encode()
        inv = inv[:i] + op['beforeUTF8'].encode() + inv[i+n:]
    assert fwd == after and inv == before
    return operations

def compute_tree(rows):
    entries = {r['path']: dict(r) for r in rows}
    directories = {''}
    for name in entries:
        parts = name.split('/')[:-1]
        for n in range(1, len(parts)+1): directories.add('/'.join(parts[:n]))
    hashes = {}
    for directory in sorted(directories, key=lambda s: (-s.count('/'), -len(s))):
        prefix = directory + '/' if directory else ''
        children = []
        for name, row in entries.items():
            if not name.startswith(prefix): continue
            tail = name[len(prefix):]
            if '/' in tail: continue
            if row['type'] == 'tree':
                oid = hashes[name]
            else:
                oid = row['sha']
            mode = row['mode'].lstrip('0')
            children.append((tail, row['type'], mode, oid))
        children.sort(key=lambda r: (r[0] + ('/' if r[1] == 'tree' else '')).encode())
        body = b''.join(mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)
                        for name, kind, mode, oid in children)
        hashes[directory] = hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
    return hashes

def main():
    before = (HERE/'before'/MAP_PATH).read_bytes()
    assert git_blob(before) == '6ecac5c7c4e97eb531668d965c558aea26a25189'
    original = json.loads(before)
    assert encoded(original) == before and len(original['changes']) == 153
    assert original['baselineCommit'] == BASELINE
    selection = json.loads((UI02/'selected-tree-elements.json').read_text())
    selected = {r['path']: r for r in selection}
    requirements = json.loads((UI02/'admission-followers.json').read_text())
    paths = {r['path']: r for r in requirements['paths']}
    after = copy.deepcopy(original)
    semantic = []
    for index, name in [(5, 'AnyTypeTests/Pinkha/PinkhaTextDirectionUIKitAdapterTests.swift'),
                        (100, 'Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionUIKitAdapter.swift')]:
        row = after['changes'][index]
        old = copy.deepcopy(row)
        assert row['from'] == row['to'] == name
        assert row['replacementBlob'] == paths[name]['before']['gitBlob']
        row['replacementBlob'] = selected[name]['sha']
        row['validation'].append(
            'UI02 source-only follower: the immediately preceding replacement '+old['replacementBlob']+
            ' at '+BASE+' is preserved whole by inverse 64b299fd2377e9051277e9e2e3c1ad9f7a89fc4c; '+
            'the selected replacement is '+row['replacementBlob']+'. Earlier provenance and runtime '+
            'statements above retain their original source/run scope. No new Swift or UI execution is claimed.')
        semantic.append({'operation':'replace-existing-row','index':index,'before':old,'after':copy.deepcopy(row)})
    new_paths = [
        'Modules/PinkhaKit/Sources/PinkhaKit/RTL/PinkhaWritingDirectionPolicy.swift',
        'Modules/PinkhaKit/Tests/PinkhaKitTests/RTL/PinkhaWritingDirectionPolicyTests.swift',
        'PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift']
    reasons = [
        'UI02: recognized nonempty block content selects automatic paragraph alignment; empty or unresolved content follows the interface. Explicit left/right/center/justified formatting remains authoritative. No data write or IME behavior is added.',
        'UI02: retain every original shared writing-policy selector and explicit-format case; follow the corrected automatic-alignment expectations and add focused empty/unresolved fallback coverage. This is source preparation only.',
        'UI02: preserve the complete current Stage1 four-journey source, including all earlier additions, fixture strings, gestures, selection/caret checks, engine switch and cold reopen. Supply known nonempty fixture text only to the existing alignment expectation helper; empty-row interface expectations remain unchanged.']
    for name, reason in zip(new_paths, reasons):
        item = paths[name]
        assert not any(r.get('from') == name for r in original['changes'])
        row = {'kind':'refactor','from':name,'to':name,
            'baselineBlob':item['baseline']['gitBlob'],
            'replacementBlob':selected[name]['sha'],
            'inheritedSourceCommit':BASE,
            'inheritedSourceBlob':item['before']['gitBlob'],
            'reason':reason,'sharedSources':[],
            'validation':[
                'The exact baseline '+BASELINE+' body and current preimage '+item['before']['gitBlob']+
                ' are retained separately. A differing baseline/current body is not claimed byte-identical.',
                'UI02 whole-source inverse 64b299fd2377e9051277e9e2e3c1ad9f7a89fc4c restores the complete immediately preceding body; all original declarations and unrelated current additions remain present.',
                'Source-only mechanical reconstruction passed. Swift/compiler/UI/runtime tests were not run; current product compilation and affected original acceptance remain separate.']}
        index = len(after['changes']); after['changes'].append(row)
        semantic.append({'operation':'append-baseline-row','index':index,'before':None,'after':row})
    assert len(semantic) == 5 and len(after['changes']) == 156
    for index, row in enumerate(original['changes']):
        if index not in (5,100): assert row == after['changes'][index]
    for key in original:
        if key != 'changes': assert original[key] == after[key]
    native = [p for p in paths if p.startswith('Modules/PinkhaAnyUI/')]
    assert len(native) == 2 and all(paths[p]['baseline']['entryAbsent'] for p in native)
    assert all(not any(r.get('from') == p for r in after['changes']) for p in native)
    after_raw = encoded(after)
    ref = save('after/'+MAP_PATH, after_raw)
    inverse = {'schema':'pinkha-ui02-five-retention-operations-v1','sourceBase':BASE,
        'path':MAP_PATH,'mode':'100644','before':identity(before),'after':identity(after_raw),
        'semanticOperations':semantic,'literalOperations':literal_inverse(before,after_raw),
        'wholeForwardExact':True,'wholeInverseExact':True,
        'unchangedOriginalRows':151,'beforeRows':153,'afterRows':156,
        'allOtherTopLevelFieldsUnchanged':True,
        'originalGuardsModified':False,'runtimeExecuted':False,
        'nativePathsAbsentAtBaseline':[{'path':p,'baselineCommit':BASELINE,
          'primaryErrorCode':'NOT_FOUND','status':404,'mapRowAdded':False} for p in native]}
    save('retention-map-inverse.json',encoded(inverse))
    roots = {}
    for module in ('PinkhaKit','PinkhaAnyUI'):
        prefix='Modules/'+module
        tree=json.loads((HERE/'primary'/f'{module}.tree.original.json').read_text())
        assert tree['truncated'] is False
        computed=compute_tree(tree['tree'])
        assert computed[''] == tree['sha']
        for row in tree['tree']:
            if row['type']=='tree': assert computed[row['path']] == row['sha']
        newrows=copy.deepcopy(tree['tree']); changes=[]
        for row in newrows:
            full=prefix+'/'+row['path']
            if full not in selected: continue
            assert row['type']=='blob' and row['mode']=='100644'
            assert row['sha']==paths[full]['before']['gitBlob']
            changes.append({'path':full,'mode':row['mode'],'before':row['sha'],'after':selected[full]['sha']})
            row['sha']=selected[full]['sha'];row['size']=selected[full]['bytes']
        assert len(changes)==2
        result=compute_tree(newrows)
        roots[prefix]={'before':tree['sha'],'after':result[''],
            'entries':len(tree['tree']),'leafChanges':changes,
            'wholeBeforeTreeReconstructed':True,'allOtherLeafModesAndOIDsUnchanged':True,
            'GitTreeCreated':False,'derivedSubtreeHashes':result}
    save('module-tree-followers.json',encoded({'schema':'pinkha-ui02-module-tree-followers-v1',
        'sourceBase':BASE,'roots':roots,'rootIntegrationRequired':True,
        'actualProducts':None,'acceptanceClaimed':False}))
    print(json.dumps({'retentionAfter':ref,'semanticOperations':5,
        'literalSplices':len(inverse['literalOperations']),'rows':156,
        'moduleTrees':{k:v['after'] for k,v in roots.items()},'runtimeExecuted':False}))

if __name__ == '__main__':
    main()
