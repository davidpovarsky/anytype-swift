#!/usr/bin/env python3
"""Independent complete source/inverse verification. No Swift, App, Mac or Native execution."""
import datetime, hashlib, json, os, pathlib, re, stat, time
E=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-question-source-selection-original-source-peer-r1')
S=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/question-source-selection-preclaim-r1/source-r1')
META={}
BODY={}
def digest(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def identity(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(p):
    p=pathlib.Path(p); before=p.lstat()
    assert stat.S_ISREG(before.st_mode) and not stat.S_ISLNK(before.st_mode), str(p)
    assert before.st_size <= 4*1024*1024, str(p)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        opened=os.fstat(fd); assert identity(opened)==identity(before), str(p)
        with os.fdopen(fd,'rb',closefd=False) as f: b=f.read(4*1024*1024+1)
        after=os.fstat(fd)
    finally: os.close(fd)
    assert len(b)==before.st_size and identity(after)==identity(before)==identity(p.lstat()), str(p)
    row={'path':str(p),**digest(b),'identity':list(identity(before))}
    if str(p) in META: assert META[str(p)]==row and BODY[str(p)]==b, str(p)
    META[str(p)]=row; BODY[str(p)]=b
    return b
def verify_metadata(p,q):
    b=read(p); got=digest(b)
    for key in ['bytes','sha256','gitBlob']:
        if key in q: assert got[key]==q[key], (str(p),key,got[key],q[key])
    return b
def read_json(p):
    return json.loads(read(p).decode('utf-8'))
def public_body(row,kind):
    q=row['expected']; p=q.get('localPath',q.get('path'))
    local=verify_metadata(p,q)
    r=row['response']; assert r['encoding']=='utf-8'
    actual=r['content'].encode('utf-8')
    assert actual==local and r['sha']==digest(actual)['gitBlob'], (kind,p)
    return {'kind':kind,'ref':row['ref'],'repositoryPath':q.get('repositoryPath'),
            'localPath':p,**digest(actual),'fullBytesEqual':True,'gitBlobVerified':True}
def literal_chain(before,after,operations,label):
    value=before; rows=[]
    for index,op in enumerate(operations,1):
        old=op['before'].encode('utf-8'); new=op['after'].encode('utf-8')
        assert old and value.count(old)==1,(label,index,'forward multiplicity')
        prior=digest(value); value=value.replace(old,new,1)
        rows.append({'index':index,'beforeState':prior,'afterState':digest(value),
                     'oldLiteral':digest(old),'newLiteral':digest(new)})
    assert value==after,(label,'complete forward')
    for index,op in reversed(list(enumerate(operations,1))):
        old=op['before'].encode('utf-8'); new=op['after'].encode('utf-8')
        assert new and value.count(new)==1,(label,index,'reverse multiplicity')
        value=value.replace(new,old,1)
    assert value==before,(label,'complete reverse')
    return {'path':label,'operations':rows,'completeForwardEqual':True,'completeReverseEqual':True}
def compare_graph(g,parent,child,paths):
    assert g['status']=='ahead' and g['total_commits']==1 and g['behind_by']==0
    assert g['base_commit']['sha']==parent and g['merge_base_commit']['sha']==parent
    assert len(g['commits'])==1 and g['commits'][0]['sha']==child
    assert [p['sha'] for p in g['commits'][0]['parents']]==[parent]
    assert set(f['filename'] for f in g['files'])==set(paths)
    return {'parent':parent,'commit':child,
            'files':[{'path':f['filename'],'status':f['status'],'gitBlob':f['sha']} for f in g['files']]}
def region(b,start,end):
    assert b.count(start)==1
    a=b.index(start); z=b.index(end,a)
    return b[a:z]
def save(name,value):
    p=E/name;b=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==b
    return {'path':str(p),**digest(b)}

started=time.monotonic()
pub=read_json(E/'complete-fixed-public-inputs-r1.private.json')
old=read_json(E/'complete-original-contract-inputs-r1.private.json')
delta=read_json(E/'complete-correction-inputs-r1.private.json')
entry=old['entry']; assert entry['task']=='1221305984023945'
assert len(pub['current'])==25 and len(old['originals'])==16 and len(pub['products'])==3
rows=[public_body(r,'current fixed public') for r in pub['current']]
assert sum(x['bytes'] for x in rows)==372872
rows += [public_body(r,'original fixed contract/source') for r in old['originals']]
rows += [public_body(r,'product fixed source') for r in pub['products']]
rows.append(public_body(pub['leaf'],'R1 readback leaf'))
rows += [public_body(r,'close correction fixed public') for r in delta['public']]
inverse=read_json(entry['inverse']['path'])
assert [len(c['operations']) for c in inverse['chains']]==[3,21]
chains=[]
for c in inverse['chains']:
    a=verify_metadata(c['before']['path'],c['before'])
    z=verify_metadata(c['after']['path'],c['after'])
    chains.append(literal_chain(a,z,c['operations'],c['path']))

correction=read_json(delta['inverse']['path'])
assert digest(read(delta['inverse']['path']))['sha256']==delta['inverse']['sha256']
before=verify_metadata(correction['before']['path'],correction['before'])
after=verify_metadata(correction['after']['path'],correction['after'])
expected_before='Button(tr("סגירה", "Close")) { dismiss() }'
expected_after='Button(tr("סגירה", "Close")) { retireSourceCitations(); dismiss() }'
assert correction['operation']=={'before':expected_before,'after':expected_after}
chains.append(literal_chain(before,after,[correction['operation']],'R1 to synchronous Close correction'))
assert after.count(expected_after.encode())==1 and expected_before.encode() not in after
entry2=read_json(delta['entry']['path'])
verify_metadata(delta['entry']['path'],delta['entry'])
assert entry2['current'][0]==entry['current'][0] and entry2['current'][2]==entry['current'][2]
assert entry2['protected']==entry['protected'] and entry2['originals']==entry['originals']
assert entry2['current'][1]['sha256']==digest(after)['sha256']

core_before=read(entry['originals'][0]['path'])
core_after=read(entry['current'][0]['path'])
regions=[]
for name,start,end in [
 ('original complete Input',b'    public struct Input:',b'    public enum Scope:'),
 ('original complete Row',b'    public struct Row:',b'    public let input: Input'),
 ('original navigation, witness and complete LoadState',b'    /// Call on a fresh, authorized projection',b'\x00')
]:
    if end==b'\x00':
        a=core_before[core_before.index(start):];z=core_after[core_after.index(start):]
    elif name=='original complete Row':
        a=core_before[core_before.index(start):core_before.index(b'\n    }\n',core_before.index(start))+7]
        z=core_after[core_after.index(start):core_after.index(b'\n    }\n',core_after.index(start))+7]
    else:a=region(core_before,start,end);z=region(core_after,start,end)
    assert a==z,name
    regions.append({'name':name,**digest(a),'completeBytesEqual':True})

methods=[]
for q in [entry['current'][2]]+[q for q in entry['protected'] if '/Tests/' in q['repositoryPath']]:
    b=read(q['path']);names=re.findall(rb'^    func (test[A-Za-z0-9_]+)\(',b,re.M)
    assert len(names)==len(set(names))
    methods.append({'path':q['repositoryPath'],**digest(b),'methodNames':[x.decode() for x in names],
                    'count':len(names),'execution':'NOT_RUN','wholeFileFixedGitVerified':True})
assert [m['count'] for m in methods]==[10,7,10,10]
assert sum(x['count'] for x in methods)==37

graphs=pub['graphs']; lineage=[]
join=graphs['join']
assert join['sha']=='dfa7e176109f4711636014e80719dd019902f658'
assert [x['sha'] for x in join['parents']]==entry['normalJoin']['parents']
assert join['tree']['sha']==entry['normalJoin']['tree']
jc=delta['joinCompare']
assert set(f['filename'] for f in jc['files'])==set(entry['normalJoin']['changedFromPrimary'])
lineage.append({'commit':join['sha'],'parents':[x['sha'] for x in join['parents']],
                'tree':join['tree']['sha'],'onlyInheritedCitationPaths':sorted(f['filename'] for f in jc['files'])})
lineage.append(compare_graph(graphs['product'],join['sha'],'5840c208ffb9843873ee7d39691ba602726413cd',
                             [q['repositoryPath'] for q in entry['current']]))
lineage.append(compare_graph(graphs['docs'],'5840c208ffb9843873ee7d39691ba602726413cd',
                             '37af35c6978341d3fd1e024b400f7d13dab96562',
                             [q['expected']['repositoryPath'] for q in pub['current'] if q['expected']['kind']=='docs']))
lineage.append(compare_graph(graphs['leaf'],'37af35c6978341d3fd1e024b400f7d13dab96562',
                             'ad29ac2b1c9865c82af581ae6ab2b195ed818062',[pub['leaf']['expected']['repositoryPath']]))
assert graphs['branch']['object']['sha']=='ad29ac2b1c9865c82af581ae6ab2b195ed818062'
lineage.append(compare_graph(delta['productCompare'],'ad29ac2b1c9865c82af581ae6ab2b195ed818062',
                             'db485932724f8ed3d724f91b7c260116c5e293a6',[entry['current'][1]['repositoryPath']]))
if 'docsCompare' in delta:
    lineage.append(compare_graph(delta['docsCompare'],'db485932724f8ed3d724f91b7c260116c5e293a6',
                                  delta['docsRef'],delta['docsPaths']))

r1view=before.decode();r2view=after.decode()
copy=r2view[r2view.index('    private func copySelectedSources('):r2view.index('    private func retireSourceCitations(')]
fence=copy[copy.index('                    try model.validateQuestionSourcesInput('):
           copy.index('                    _ = sourceCitations.completeCopy(request)')]
# Strip line comments so the explanatory "No await" comment is not mistaken for code.
assert not re.search(r'\bawait\b','\n'.join(x.split('//',1)[0] for x in fence.splitlines()))
assert 'sourceCopyID = nil' in r2view and 'sourceCopyTask?.cancel()' in r2view
citation_view=read(next(q['path'] for q in entry['protected'] if q['repositoryPath'].endswith('PinkhaResearchCitationReviewView.swift'))).decode()
assert 'Button(tr("סיום", "Done")) { retire(); dismiss() }' in citation_view
model=read(next(q['path'] for q in entry['protected'] if q['repositoryPath'].endswith('PinkhaResearchWorkspaceModel.swift'))).decode()
assert 'func copyCitationText(' in model and 'Container.shared.pasteboardHelper().setItems' in model
source_paths=[p for p in META if p.startswith(str(S)+'/')]
protected_before={p:META[p] for p in source_paths}
for p in source_paths:read(p)
assert protected_before=={p:META[p] for p in source_paths}
result={'schema':'independent-original-question-source-selection-mechanical-review-r1',
 'status':'PASS_SOURCE_MECHANICS_ONLY','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'productR1':'5840c208ffb9843873ee7d39691ba602726413cd',
 'correctedProduct':'db485932724f8ed3d724f91b7c260116c5e293a6',
 'completeFixedGitBodies':len(rows),'completeFixedGitBytes':sum(q['bytes'] for q in rows),
 'completeRows':rows,'wholeChains':chains,'operationCounts':[3,21,1],
 'originalRegions':regions,'fixtures':methods,'oldMethods':27,'newMethods':10,'allMethods':37,
 'normalCommitLineage':lineage,'originalStableBodies':len(source_paths),
 'originalStableBytes':sum(META[p]['bytes'] for p in source_paths),
 'protectedWholeBodies':list(protected_before.values()),
 'synchronousClipboardTail':{'noAwaitInFinalValidationAndClipboardCode':True,'body':digest(fence.encode())},
 'closeCorrection':{'r1GapRetained':True,'synchronousRetireBeforeDismiss':True,
                    'originalCitationDonePatternRetained':True,'onlyOneActionChanged':True},
 'swift':'NOT_RUN','app':'NOT_RUN','clipboard':'NOT_RUN','native':'NOT_RUN','mac':False,
 'performanceMeasured':False,'foreignRawIncluded':False,'publicSafe':True,
 'elapsedSeconds':round(time.monotonic()-started,6)}
proof=save('complete-original-source-mechanical-review-r1.json',result)
print(json.dumps({'proof':proof,'fixedBodies':len(rows),'fixedBytes':result['completeFixedGitBytes'],
                  'protected':len(source_paths),'operations':[3,21,1],'methods':37,
                  'elapsedSeconds':result['elapsedSeconds'],'swift':'NOT_RUN'}))
