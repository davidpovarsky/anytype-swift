#!/usr/bin/env python3
"""Independent complete SharedDocuments source comparison. No Swift, product execution, Mac, or control rerun."""
import base64,datetime,hashlib,json,pathlib,re,subprocess
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'shared-documents-retry-preclaim-r1/source-r1'
O=S.parent/'original'
E=B/'pdf-shared-documents-retry-source-peer-r1'
read={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def data(p,expected=None):
 p=pathlib.Path(p);b=p.read_bytes();d={'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
 if expected:
  for k in ['bytes','sha256','gitBlob']:
   if k in expected:assert d[k]==expected[k],(str(p),k,d[k],expected[k])
 if str(p) in read:assert read[str(p)]==d,('changed',str(p))
 read[str(p)]=d;return b
def obj(p,expected=None):return json.loads(data(p,expected))
entry=obj(S/'source-review-entry-r1.json',{'bytes':8041,'sha256':'4f2b8b4b205fd67796b85a71dd05e6929f95f7575df58b7b0f4712ec40d590a3'})
receipt=obj(S/'complete-public-source-readback-r1.json',{'bytes':7826,'sha256':'fa1d867c6fc923f678bc444d25e2d896bf9ecc754d7c706914c5cdfa25ebebde'})
inv=obj(S/'docs/product-whole-inverse-r1.json',{'bytes':34704,'sha256':'348dfb551fcace4904f8edcbbbfa27e7feb06d6c5f1b26dfa3cabcdf8e7d97e7'})
original={r['repoPath']:data(r['path'],r) for r in entry['originalInputs']}
current={r['repoPath']:data(r['path'],r) for r in entry['currentSources']}
assert len(original)==8 and len(current)==3
for r in entry['sourceProofs']+[entry['sourceManifest']]:data(r['path'],r)
chains=[]
for f in inv['files']:
 a=data(f['parent']['path'],f['parent']);z=a
 expected=data(f['child']['path'],f['child']);steps=[]
 for i,op in enumerate(f['operations']):
  old=op['before'].encode();new=op['after'].encode()
  assert i==op['index'] and len(old)==op['beforeBytes'] and len(new)==op['afterBytes']
  assert sha(z)==op['parentSHA256'] and z.count(old)==1,(f['path'],i,'forward')
  z=z.replace(old,new,1)
  assert sha(z)==op['childSHA256']
  steps.append({'name':op['name'],'index':i,'bytes':len(z),'sha256':sha(z),'uniqueForward':True})
 assert z==expected,(f['path'],'complete-forward')
 for op in reversed(f['operations']):
  old=op['before'].encode();new=op['after'].encode()
  assert sha(z)==op['childSHA256'] and z.count(new)==1
  z=z.replace(new,old,1)
  assert sha(z)==op['parentSHA256']
 assert z==a,(f['path'],'complete-reverse')
 chains.append({'path':f['path'],'operations':len(f['operations']),'completeForwardAndReverse':True,'steps':steps})
assert sorted(x['operations'] for x in chains)==[2,4]
assert len(inv['newFiles'])==1
fixture=inv['newFiles'][0];newtests=data(fixture['path'],fixture)
assert fixture['content'].encode()==newtests and current[fixture['repoPath']]==newtests
C='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift'
V='Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift'
T='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift'
protected=[]
def equalregion(label,a,b):
 assert a==b,label
 protected.append({'name':label,'bytes':len(a),'sha256':sha(a),'allBytesEqual':True})
old=original[C];new=current[C]
marker=b'/// Both sides retain'
equalregion('complete original projection/Input/payload/exact target witness',old[:old.index(marker)],new[:new.index(marker)])
start=b'    public mutating func begin('
equalregion('original full-pair begin/current/complete/fail/cancel methods',
 old[old.index(start):old.index(b'    public mutating func discard(')],
 new[new.index(start):new.index(b'    public func canRetry(')])
start=b'    private mutating func finishIfTerminal()'
equalregion('original full terminal intersection constructor',old[old.index(start):],new[new.index(start):])
old=original[V];new=current[V]
start=b'    @ViewBuilder\n    private func sourceStatus('
equalregion('original View/body/pickers/lifetime barriers',old[:old.index(start)],new[:new.index(start)])
start=b'    private func beginRead()'
equalregion('original explicit full-pair read Task',old[old.index(start):old.index(b'    private func open(')],
 new[new.index(start):new.index(b'    private func retry(')])
start=b'    private func open('
equalregion('original fresh two-sided open/retire/coverage/limitations/error UI',old[old.index(start):],new[new.index(start):])
oldnames=re.findall(rb'^    func (test[A-Za-z0-9_]+)\(',original[T],re.M)
newnames=re.findall(rb'^    func (test[A-Za-z0-9_]+)\(',newtests,re.M)
assert len(oldnames)==8 and len(newnames)==10 and len(set(oldnames+newnames))==18
assert b'XCTSkip' not in newtests and b'#if' not in newtests
assert b'@testable import PinkhaKit' in newtests and b'import TorahInspectorCore' in newtests
# Compare all eight original complete fixed Git bodies and all eleven current complete fixed bodies.
responses=[];gitrows=[];commands=[]
def api(url):
 result=subprocess.run(['gh','api',url],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=False)
 commands.append({'request':url,'exitCode':result.returncode,'stdoutBytes':len(result.stdout),'stderrBytes':len(result.stderr),'completed':True})
 assert result.returncode==0 and not result.stderr,(url,result.returncode,result.stderr[:500])
 parsed=json.loads(result.stdout);responses.append({'request':url,'fullResponse':parsed});return parsed
for d in entry['originalInputs']:
 url='repos/davidpovarsky/anytype-swift/contents/'+d['repoPath']+'?ref=83eac610282470663ef9ae493070ee4576f07d49'
 r=api(url);b=base64.b64decode(r['content'])
 assert b==original[d['repoPath']] and r['sha']==blob(b)
 gitrows.append({'kind':'complete-original','path':d['repoPath'],'ref':'83eac610282470663ef9ae493070ee4576f07d49','bytes':len(b),'sha256':sha(b),'gitBlob':r['sha'],'fullBodyEqual':True})
for d in receipt['rows']:
 b=data(d['localPath'],d)
 r=api('repos/davidpovarsky/anytype-swift/contents/'+d['repoPath']+'?ref='+d['ref'])
 fetched=base64.b64decode(r['content'])
 assert fetched==b and r['sha']==blob(b)
 gitrows.append({'kind':'complete-current','path':d['repoPath'],'ref':d['ref'],'bytes':len(b),'sha256':sha(b),'gitBlob':r['sha'],'fullBodyEqual':True})
assert len(gitrows)==19 and sum(r['bytes'] for r in gitrows if r['kind']=='complete-current')==132236
prod=api('repos/davidpovarsky/anytype-swift/commits/9585573de71ff804c0f8ac39e442761c23e2340a')
assert [p['sha'] for p in prod['parents']]==['83eac610282470663ef9ae493070ee4576f07d49']
assert {f['filename'] for f in prod['files']}==set(current)
assert len(prod['files'])==3 and len({f['filename'] for f in prod['files']})==3
for f in prod['files']:
 assert f['sha']==blob(current[f['filename']])
 assert f['status']==('added' if f['filename']==fixture['repoPath'] else 'modified')
docs=api('repos/davidpovarsky/anytype-swift/commits/1d9d409b3be21ee1f0a619b2eb88264c8d3bf49d')
assert [p['sha'] for p in docs['parents']]==['9585573de71ff804c0f8ac39e442761c23e2340a']
assert len(docs['files'])==8 and all(f['filename'].startswith('docs/validation/20261208-next-shared-documents-retry/') and f['status']=='added' for f in docs['files'])
leaf=api('repos/davidpovarsky/anytype-swift/commits/e9b1004fe517f96cd92198b6bdf451c62ea76625')
assert [p['sha'] for p in leaf['parents']]==['1d9d409b3be21ee1f0a619b2eb88264c8d3bf49d']
assert len(leaf['files'])==1 and leaf['files'][0]['filename']=='docs/validation/20261208-next-shared-documents-retry/complete-public-source-readback-r1.json'
assert leaf['files'][0]['sha']==blob(data(S/'complete-public-source-readback-r1.json'))
ref=api('repos/davidpovarsky/anytype-swift/git/ref/heads/codex/chatgpt-wave15-next-shared-documents-retry-20261208')
assert ref['object']['sha']=='e9b1004fe517f96cd92198b6bdf451c62ea76625'
shared=api('repos/davidpovarsky/anytype-swift/git/ref/heads/codex/chatgpt-wave15-next-qualified-cohort-20261205')
assert shared['object']['sha']=='83eac610282470663ef9ae493070ee4576f07d49'
packet={'schema':'pinkha.independent-shared-retry-complete-public-response-packet/1','responses':responses}
pb=(json.dumps(packet,ensure_ascii=False,indent=2)+'\n').encode()
pp=E/'complete-fixed-original-and-current-public-response-bodies-r1.json'
with pp.open('xb') as f:f.write(pb)
authority=E/'fresh-original-source-ownership.private.json'
data(authority,{'bytes':10327,'sha256':'10b53be00d26c91e6bd01710fa4d2ed06bcb757eaaa1dbd1116292591335f34e'})
data(E/'fresh-original-task-ownership.private.json')
data(E/'retained-reviewer-read-diagnostics-r1.json')
for path,d in list(read.items()):
 b=pathlib.Path(path).read_bytes()
 assert len(b)==d['bytes'] and sha(b)==d['sha256'],('final-stability',path)
proof={'schema':'pinkha.independent-shared-documents-retry-full-source-mechanical-review/1',
 'createdAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed',
 'task':'1221293779665760','status':'MECHANICAL_SOURCE_PASS',
 'frozenProduct':'9585573de71ff804c0f8ac39e442761c23e2340a','currentDocs':'e9b1004fe517f96cd92198b6bdf451c62ea76625','sharedSource':'83eac610282470663ef9ae493070ee4576f07d49',
 'wholeInverseChains':chains,'completeProtectedRegions':protected,
 'originalInputs':entry['originalInputs'],'newFixture':{k:v for k,v in fixture.items() if k!='content'},
 'oldMethods':[x.decode() for x in oldnames],'newMethods':[x.decode() for x in newnames],
 'methodCounts':{'originalUnchanged':8,'new':10,'total':18,'execution':'NOT_RUN'},
 'originalFunctionsAndMethodsExecuted':False,'SwiftCompiler':'NOT_RUN','App':'NOT_RUN','mountedUI':'NOT_RUN','RTL':'NOT_RUN','device':'NOT_RUN','MacActions':0,
 'fixedPublicBodies':gitrows,'fixedPublicBodyCount':len(gitrows),'fixedPublicBodyBytes':sum(r['bytes'] for r in gitrows),
 'actualCommitScope':{'productExactlyThreeOwnedFiles':True,'productDirect83eChild':True,'docsExactlyEightAddedOwnSafeFiles':True,'readbackLeafExactlyOneOwnFile':True,'headUnchanged':True,'sharedHeadUnchanged':True},
 'fullPublicResponsePacket':{'path':str(pp),'bytes':len(pb),'sha256':sha(pb)},
 'completedGitReads':commands,'sourceInputsFullAndStable':list(read.values()),
 'privateAuthorityRawExcluded':True,'ownershipUnknownsRetained':True,
 'classification':'Own source hashes and exact complete public-body comparisons only; private authority/foreign raw contents excluded.'}
out=(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode();p=E/'whole-original-shared-retry-mechanical-review-r1.json'
with p.open('xb') as f:f.write(out)
print(json.dumps({'proof':{'path':str(p),'bytes':len(out),'sha256':sha(out)},'publicPacket':{'path':str(pp),'bytes':len(pb),'sha256':sha(pb)},'chains':len(chains),'operations':sum(x['operations'] for x in chains),'originalFiles':8,'newMethods':10,'oldMethods':8,'fullPublicBodies':len(gitrows),'fullPublicBytes':sum(x['bytes'] for x in gitrows),'inputs':len(read),'executedSwift':False,'Mac':0}))
