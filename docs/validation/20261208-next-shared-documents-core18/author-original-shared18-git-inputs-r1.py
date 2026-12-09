#!/usr/bin/env python3
import pathlib,json,hashlib,base64,subprocess,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-shared-documents-core18-native-preparation-r1'
G=E/'git-inputs-r1'
assert not G.exists()
source='9585573de71ff804c0f8ac39e442761c23e2340a'
shared='83eac610282470663ef9ae493070ee4576f07d49'
responses=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def api(u):
 r=subprocess.run(['gh','api','repos/davidpovarsky/anytype-swift/'+u],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=False)
 assert r.returncode==0 and not r.stderr,(u,r.returncode,r.stderr[:300])
 x=json.loads(r.stdout);responses.append({'request':u,'fullResponse':x});return x
def d(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b),gitBlob=blob(b))
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 return d(p)
def dump(p,x):return put(p,(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
mods=api('contents/Modules?ref='+source)
pk=next(x for x in mods if x['name']=='PinkhaKit')
assert pk['type']=='dir'
tree=api('git/trees/'+pk['sha']+'?recursive=1')
assert tree['sha']==pk['sha'] and not tree['truncated']
pkg=[]
for x in tree['tree']:
 if x['type']=='tree':continue
 assert x['type']=='blob' and x['mode'] in ['100644','100755']
 pkg.append({'path':'Modules/PinkhaKit/'+x['path'],'mode':x['mode'],'oid':x['sha'],'bytes':x['size']})
apps=[
'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift',
'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift',
'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift']
appRows=[];bodies={}
for p in apps:
 x=api('contents/'+p+'?ref='+source);b=base64.b64decode(x['content']);assert blob(b)==x['sha'] and len(b)==x['size']
 bodies[p]=b;appRows.append({'path':p,'mode':'100644','oid':x['sha'],'bytes':len(b)})
tracked=sorted(pkg+appRows,key=lambda x:x['path'])
assert len(tracked)==len({x['path'] for x in tracked})
# Complete original source bodies are reused only after exact fixed-source blob validation.
entry=json.loads((B/'shared-documents-retry-preclaim-r1/source-r1/source-review-entry-r1.json').read_bytes())
for row in entry['originalInputs']+entry['currentSources']:
 p=row['repoPath']
 if p.startswith('docs/'):continue
 # Candidate source overrides its original preimage, never the other way around.
 b=pathlib.Path(row['path']).read_bytes();assert sha(b)==row['sha256'] and blob(b)==row['gitBlob']
 bodies[p]=b
trackedByPath={r['path']:r for r in tracked}
for p,b in bodies.items():
 assert p in trackedByPath and blob(b)==trackedByPath[p]['oid'] and len(b)==trackedByPath[p]['bytes'],p
contracts=[
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRelatedLoadState.swift',
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchModels.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift',
 *apps]
assert len(contracts)==6 and len(set(contracts))==6
oldMapPath=B/'pdf-original-callout-native10-preparation-r1/git-inputs-r1/candidate-original-full-package-git-map-r1.json'
oldMap=json.loads(oldMapPath.read_bytes());old={x['path']:x for x in oldMap['trackedInputs'] if x['path'].startswith('Modules/PinkhaKit/')}
new={x['path']:x for x in pkg}
changed=[{'path':p,'original':old[p],'current':new[p]} for p in sorted(set(old)&set(new)) if old[p]!=new[p]]
added=[new[p] for p in sorted(set(new)-set(old))]
removed=[old[p] for p in sorted(set(old)-set(new))]
assert {x['path'] for x in changed}=={
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift',
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift',
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift'}
assert {x['path'] for x in added}=={'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsRetryTests.swift'}
assert {x['path'] for x in removed}=={'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift'}
assert len(pkg)==299 and len(tracked)==302
testRows=[];allMethods=[]
for name,n in [('PinkhaResearchSharedDocumentsTests',8),('PinkhaResearchSharedDocumentsRetryTests',10)]:
 p='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/'+name+'.swift'
 b=bodies[p];names=sorted(re.findall(rb'^    func (test\w+)\(',b,re.M));assert len(names)==len(set(names))==n
 methods=[name+'.'+x.decode() for x in names];allMethods+=methods
 testRows.append({'className':name,'repoPath':p,'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b),'methods':methods})
assert len(allMethods)==len(set(allMethods))==18
G.mkdir()
bodyRows=[]
for p,b in sorted(bodies.items()):bodyRows.append({'repoPath':p,**put(G/source/p,b)})
mapping={'schema':'pinkha-original-shared-documents-core18-full-package-git-map/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':source,'qualifiedSourceBase':shared,'packageTree':pk['sha'],'packageTrees':[x for x in tree['tree'] if x['type']=='tree'],
 'nonTruncated':True,'trackedInputs':tracked,'wholePackageBlobs':len(pkg),'appGrammarFiles':len(apps),'totalTrackedInputs':len(tracked),
 'totalLiteralBytes':sum(x['bytes'] for x in tracked),'originalAppConsumerBodies':[{'path':p,'bytes':len(bodies[p]),'sha256':sha(bodies[p]),'gitBlob':blob(bodies[p])} for p in apps],
 'Native':'NOT_RUN','physicalMacSourceFreeze':'UNBOUND'}
mapDesc=dump(G/'candidate-original-full-package-git-map-r1.json',mapping)
contractRows=[{'path':p,'bytes':len(bodies[p]),'sha256':sha(bodies[p]),'gitBlob':blob(bodies[p]),'ref':source} for p in contracts]
contractDesc=dump(G/'complete-six-original-shared-contracts-r1.json',{'schema':'pinkha-original-shared-documents-six-canonical-contexts/1','source':source,'rows':contractRows,
 'boundary':'Three actual App consumers, two original Core value/lifetime contexts and unchanged eight-method fixture. Entire package/source set is independently frozen; these are additional provenance assertions, not a reduced package.'})
methodDesc=dump(G/'original-shared18-method-map-r1.json',{'schema':'pinkha-original-shared-documents-core18-method-map/1','source':source,'fixtures':testRows,'methods':sorted(allMethods),'count':18,'testSourceUnchanged':True,'candidateOnly':True,'baselineRequired':False,'baselineReason':'New retry APIs have no old-source equivalent. Execute all eight original and ten new unchanged methods together against the exact candidate; do not fabricate an old-API baseline or a compile-failure requirement.','Native':'NOT_RUN','AppProviderDevice':'NOT_RUN'})
proofDesc=dump(G/'complete-original-candidate-package-input-map-proof-r1.json',{'schema':'pinkha-original-shared-documents-full-package-source-mapping/1','source':source,'fullPackage':mapDesc,
 'originalOwnCalloutPackageMap':d(oldMapPath),'changedExistingOriginalPackageFiles':changed,'newOriginalFixture':added,'CalloutOnlyFixtureAbsentFromTargetCommit':removed,
 'commonPackageRowsUnchanged':len(set(old)&set(new))-len(changed),'selectedMethodMap':methodDesc,'canonicalContexts':contractDesc,
 'wholeKnownBodies':bodyRows,'noModuleOrTestSubset':True,'noDependencyOrTargetMutation':True,'noMacStageOrNative':True})
packetDesc=dump(G/'complete-fixed-current-package-and-app-public-responses-r1.json',{'schema':'pinkha-original-full-git-response-packet/1','source':source,'responses':responses})
print(json.dumps({'map':mapDesc,'contracts':contractDesc,'methods':methodDesc,'proof':proofDesc,'fullResponsePacket':packetDesc,'wholePackageBlobs':len(pkg),'totalTrackedInputs':len(tracked),'totalLiteralBytes':mapping['totalLiteralBytes'],'knownFullBodies':len(bodyRows),'commonPackageRowsUnchanged':len(set(old)&set(new))-len(changed),'Native':False}))
