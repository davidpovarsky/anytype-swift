"""Root whole-source review of the inactive T5 Application adapter; no candidate imports."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
OUT = Path('/workspace/scratch/ae335eba85e3/root_t5_review1')
LOCAL = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/t5-current-application-prepared1')
primary = {r['name']:r for r in json.loads((OUT/'primary-indexes.json').read_bytes())}
index = json.loads(primary['t5Index']['body'])
def identity(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def bound(raw,row):
    actual=identity(raw)
    assert all(actual[k]==row[k] for k in actual),(actual,row)
    return actual
data={};matches=[]
for row in index['files']:
    raw=(LOCAL/row['path']).read_bytes();bound(raw,row);data[row['path']]=raw
    matches.append({'row':row,'body':raw.decode(),'verification':'WHOLE_LOCAL_BYTES_MATCH_FRESH_PRIMARY_INDEX'})
assert len(matches)==77 and sum(r['row']['bytes'] for r in matches)==1570533
(OUT/'matched-primary-index.json').write_text(json.dumps(matches,ensure_ascii=False,indent=2)+'\n')
inverse=json.loads(data['full-source-inverse.json']);checks=[]
for pair in inverse['pairs']:
    before=data['before/'+pair['beforeRepositoryPath']]
    after=data['after/'+pair['afterRepositoryPath']]
    bound(before,pair['before']);bound(after,pair['after'])
    parts=[];cursor=0
    for op in pair['operations']:
        i,j=op['beforeOffset'],op['afterOffset'];old,new=op['beforeUTF8'].encode(),op['afterUTF8'].encode()
        assert i>=cursor and before[i:i+len(old)]==old
        assert len(old)==op['beforeBytes'] and len(new)==op['afterBytes']
        assert hashlib.sha256(old).hexdigest()==op['beforeSHA256'] and hashlib.sha256(new).hexdigest()==op['afterSHA256']
        parts.append(before[cursor:i]);assert sum(map(len,parts))==j
        parts.append(new);cursor=i+len(old)
    parts.append(before[cursor:]);assert b''.join(parts)==after
    parts=[];cursor=0
    for op in pair['operations']:
        i,j=op['beforeOffset'],op['afterOffset'];old,new=op['beforeUTF8'].encode(),op['afterUTF8'].encode()
        assert j>=cursor and after[j:j+len(new)]==new
        parts.append(after[cursor:j]);assert sum(map(len,parts))==i
        parts.append(old);cursor=j+len(new)
    parts.append(after[cursor:]);assert b''.join(parts)==before
    declarations={}
    if pair['afterRepositoryPath'].endswith('.py'):
        def defs(raw):
            text=raw.decode();tree=ast.parse(text)
            return {n.name:ast.get_source_segment(text,n) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
        bd,ad=defs(before),defs(after)
        declarations={'whole':sorted(k for k in bd if k in ad and bd[k]==ad[k]),'changed':sorted(k for k in bd if k in ad and bd[k]!=ad[k]),'removed':sorted(set(bd)-set(ad)),'added':sorted(set(ad)-set(bd))}
    (OUT/(Path(pair['afterRepositoryPath']).name+'.diff')).write_text(''.join(difflib.unified_diff(before.decode().splitlines(True),after.decode().splitlines(True),fromfile=pair['beforeRepositoryPath'],tofile=pair['afterRepositoryPath'])))
    checks.append({'beforePath':pair['beforeRepositoryPath'],'afterPath':pair['afterRepositoryPath'],'before':pair['before'],'after':pair['after'],'splices':len(pair['operations']),'wholeForwardReverse':True,'declarations':declarations})
assert len(checks)==10 and sum(r['splices'] for r in checks)==97
selected=index['selectedTreeElements'];assert len(selected)==12 and len({r['path'] for r in selected})==12
for r in selected:
    assert r['path'].startswith('Tools/PinkhaDualEngineRuntime/hosted_application_t5/') and r['mode']=='100644'
    bound(data['after/'+r['path']],r)
    if r['path'].endswith('.py'):ast.parse(data['after/'+r['path']].decode())
request=json.loads(data['after/Tools/PinkhaDualEngineRuntime/hosted_application_t5/requests/current-t5.json'])
assert request['ready'] is False
report={'schema':'root-current-application-t5-review-v1','status':'WHOLE_INVERSE_VERIFIED_SEMANTIC_REVIEW_PENDING','indexGitBlob':primary['t5Index']['gitBlob'],'payloads':77,'payloadBytes':1570533,'sourcePairs':checks,'wholeAuthoredAdditions':inverse['wholeAdditions'],'selected':selected,'peerGitBlob':'3641cea8136ab58a2ddd64a71597701d881d1ec3','runtimeExecuted':False,'testsExecuted':0,'candidateImports':0,'ASTParsing':'Root parsed complete selected Python and derived declaration spans; no candidate code executed','SwiftEdits':0,'actualProducts':None}
(OUT/'independent-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'pairs':len(checks),'splices':sum(r['splices'] for r in checks),'newPaths':len(selected),'payloads':len(matches),'declarations':[{ 'path':r['afterPath'],**r['declarations']} for r in checks]},indent=2))
