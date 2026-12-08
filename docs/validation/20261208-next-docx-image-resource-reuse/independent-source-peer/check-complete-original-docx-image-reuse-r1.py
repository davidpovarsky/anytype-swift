from pathlib import Path
import json,hashlib,datetime,re
Q=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1")
def meta(path):
    p=Path(path); b=p.read_bytes()
    return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def put(path,blob):
    with Path(path).open('xb') as f:f.write(blob)
def jsonbytes(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
parts=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-000.txt\",\"bytes\":60012,\"sha256\":\"ede63f0a2a778745b1f1fac22d2c114ff66953012c916eab122745c334149469\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-001.txt\",\"bytes\":60085,\"sha256\":\"b47cb46d470560f63788f8f38759c89e3b5acde7008a96b6ef3e80fbc5b708b2\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-002.txt\",\"bytes\":60097,\"sha256\":\"d7088cd7aa03923603108ffef47d68e3d712502804ee7c025610ba9a798be785\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-003.txt\",\"bytes\":60000,\"sha256\":\"089be38a280bfc87d180ecd8eff2e6a17be6f9d4121b51fa1fbdeedfeffedeb4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-004.txt\",\"bytes\":60316,\"sha256\":\"a98ce31e04ea68097132964396a11668be63b1aa23603e524592e16d7f5ce766\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-005.txt\",\"bytes\":61568,\"sha256\":\"5a85819e3d9171485e8a9cadc0f8250ab962709b9ac2ad0e64f745de8466cc78\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-006.txt\",\"bytes\":60111,\"sha256\":\"540a12ed05380e60063661c89dc30554c5a94175089f1bb3c1af092d73e76003\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-007.txt\",\"bytes\":60063,\"sha256\":\"ad8364b63b54056ac2a4cc5f3e8335788f5b1c36182d829ee25d8d94f342039d\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-docx-native-image-resource-reuse-source-peer-r1/packet-parts-r1/part-008.txt\",\"bytes\":2951,\"sha256\":\"7624a69c95dfa6eeba335489eb82a9b531572ab6ba708da7b604dbe651c15b25\"}]")
raw=b''
for row in parts:
    b=Path(row['path']).read_bytes()
    assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
    raw+=b
packet=json.loads(raw)
assert len(packet['files'])==18
put(Q/'complete-independent-fixed-source-intake-r1.private.json',raw)
inputs=Q/'fixed-bodies-r1';inputs.mkdir()
checked=[]; bodies={}
for row in packet['files']:
    b=row['content'].encode('utf-8');path=inputs/(row['key']+'.txt');put(path,b)
    actual=meta(path); bodies[row['key']]=b
    assert actual['gitBlob']==row['reportedGitBlob'],row['key']
    if 'bytes' in row: assert actual['bytes']==row['bytes'],row['key']
    if 'sha256' in row: assert actual['sha256']==row['sha256'],row['key']
    if 'gitBlob' in row: assert actual['gitBlob']==row['gitBlob'],row['key']
    if 'path' in row:
        physical=Path(row['path']).read_bytes()
        assert physical==b,row['path']
    checked.append({**actual,'repoPath':row['repoPath'],'ref':row['ref'],'key':row['key'],'fullFixedGitBodyEqual':True,'retainedOriginalEqual':('path' in row)})
assert sum(x['bytes'] for x in checked[:10])==183911
inv=json.loads(bodies['publicDoc1']); cons=json.loads(bodies['publicDoc3'])
before={x['path']:meta(x['path']) for x in cons['protected']}
for row in cons['protected']:
    m=before[row['path']]
    assert all(m[k]==row[k] for k in ['bytes','sha256','gitBlob']),row['path']
for row in packet['files']:
    if 'path' in row: before[row['path']]=meta(row['path'])
assert bodies['originalWriter']==bodies['baselineWriter']
assert bodies['baselineFixture']==bodies['candidateFixture']
initial=bodies['baselineWriter']; final=bodies['candidateWriter']
forward=[];work=initial
for i,op in enumerate(inv['operations']):
    old=op['before'].encode();new=op['after'].encode()
    assert work.count(old)==op['occurrences']==1,(i,'forward')
    parent=hashlib.sha256(work).hexdigest(); work=work.replace(old,new,1)
    forward.append({'operation':i+1,'why':op['why'],'parentSHA256':parent,'childSHA256':hashlib.sha256(work).hexdigest(),'beforeBytes':len(old),'afterBytes':len(new),'exactOccurrences':1})
assert work==final
reverse=[]
for i,op in reversed(list(enumerate(inv['operations']))):
    old=op['before'].encode();new=op['after'].encode()
    assert work.count(new)==1,(i,'reverse')
    parent=hashlib.sha256(work).hexdigest();work=work.replace(new,old,1)
    reverse.append({'operation':i+1,'parentSHA256':parent,'childSHA256':hashlib.sha256(work).hexdigest()})
assert work==initial and len(forward)==3
def block(data,start,end=None):
    s=start.encode();assert data.count(s)==1,start
    begin=data.index(s)
    if end is None:return data[begin:]
    e=end.encode();assert data.count(e)==1,end
    finish=data.index(e,begin);assert finish>begin
    return data[begin:finish]
regions=[
('entry-and-complete-package','    public static func parts(', '    /// Preserve the projected native presentation'),
('callout-table-provenance-and-namespace','    /// Preserve the projected native presentation','    private struct Writer {'),
('writer-original-context-and-image-resource','    private struct Writer {','        var imagesByBlockID:'),
('rendering-and-full-paragraph','        /// Word coalesces adjacent same-style tables','        /// A native image remains'),
('native-image-renderer-and-all-tail-helpers','        /// Produce a separately labelled lossless display part',None)
]
unchanged=[]
for label,start,end in regions:
    a=block(initial,start,end);b=block(final,start,end);assert a==b,label
    unchanged.append({'name':label,'bytes':len(a),'sha256':hashlib.sha256(a).hexdigest(),'byteExact':True})
old_image=block(initial,'        private mutating func imageDrawing(', '        /// Produce a separately labelled lossless display part')
new_image=block(final,'        private mutating func imageDrawing(', '        /// Produce a separately labelled lossless display part')
assert old_image[:old_image.index(b'            let number =')]==new_image[:new_image.index(b'            // Drawing identity')]
prefix=new_image[:new_image.index(b'            // Drawing identity')]
unchanged.append({'name':'imageDrawing-cancellation-geometry-and-duplicate-block-guard','bytes':len(prefix),'sha256':hashlib.sha256(prefix).hexdigest(),'byteExact':True})
for body in (initial,final):
    assert body.count(b'Task.checkCancellation()')==12,body.count(b'Task.checkCancellation()')
methods=re.findall(rb'^    func (test\w+)\(',bodies['candidateFixture'],re.M)
assert len(methods)==9 and [x.decode() for x in methods]==cons['methods']
assert b'@testable import PinkhaKit' in bodies['candidateFixture']
assert b'PinkhaDOCXExport.parts(for:' in bodies['candidateFixture']
assert b'CGImageDestinationAddImage' in bodies['candidateFixture']
commits={x['key']:x['body'] for x in packet['commits']}
base=commits['baselineCommit']; cand=commits['commit']; docs=commits['docsCommit']
writer='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift'
fixture='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXImageResourceReuseTests.swift'
assert [x['sha'] for x in base['parents']]==['e7f0b77cfe25f7586ede07bed24c95381e3d44e2']
assert [(x['filename'],x['status']) for x in base['files']]==[(fixture,'added')]
assert [x['sha'] for x in cand['parents']]==[base['sha']]
assert [(x['filename'],x['status']) for x in cand['files']]==[(writer,'modified')]
assert [x['sha'] for x in docs['parents']]==[cand['sha']]
assert len(docs['files'])==6 and all(x['filename'].startswith('docs/validation/20261208-next-docx-image-resource-reuse/') and x['status']=='added' for x in docs['files'])
after={p:meta(p) for p in before};assert before==after
proof={
 'schema':'pinkha-research-independent-original-docx-image-reuse-mechanical/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewer':{'agent':'agent-30674a23edc04dc3b3771c6d255c64dd','run':'chat-b7578f4c020e43849da5337f9fd906ab'},
 'sourceOnly':True,'productChangedByReviewer':False,'macOrNativeInvoked':False,
 'publicProductAndDocsCount':10,'publicProductAndDocsBytes':183911,
 'additionalOriginalAndContractCount':8,'allFullBodies':checked,
 'allFullBodyBytes':sum(x['bytes'] for x in checked),
 'wholeForward':forward,'wholeReverse':reverse,'fullOriginalRecovered':True,
 'protectedWholeBodiesBefore':list(before.values()),'protectedWholeBodiesAfter':list(after.values()),'allProtectedUnchanged':True,
 'protectedRegions':unchanged,'taskCancellationCallCount':12,
 'onlyExistingFunctionChanged':'Writer.imageDrawing',
 'newStorage':'Writer.imagesByNativeObjectID: [Data: [ImageResource]], local to one Writer',
 'genuineFixtureMethods':[x.decode() for x in methods],'identicalBaselineCandidateFixture':True,
 'commitChain':[{'sha':c['sha'],'parents':[x['sha'] for x in c['parents']],'changedPaths':[{k:x[k] for k in ['filename','status','sha']} for x in c['files']]} for c in [base,cand,docs]],
 'existingTestConservation':'The fixture-only baseline adds only the new nine-method file; the candidate changes only the original DOCX writer; docs change only six documentation paths. Every preexisting test file, including original image/orientation/color/copy/whole-document tests, is unchanged by this complete commit chain.',
 'privateIntake':meta(Q/'complete-independent-fixed-source-intake-r1.private.json'),
 'execution':{'SwiftCompile':'NOT_RUN','Native':'NOT_RUN','AppWordPDFDevice':'NOT_RUN','Timing':'NOT_MEASURED'}
}
out=Q/'complete-original-docx-image-reuse-mechanical-review-r1.json';put(out,jsonbytes(proof))
print(json.dumps({'proof':meta(out),'fullBodies':len(checked),'fullBytes':sum(x['bytes'] for x in checked),'protectedOriginals':len(before),'inverseOperations':len(forward),'fixtureMethods':len(methods)},ensure_ascii=False))
