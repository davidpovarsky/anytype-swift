#!/usr/bin/env python3
import pathlib,json,hashlib,base64,subprocess,re,datetime,ast
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-docx-original-property-order-native-preparation-r1'
G=E/'git-inputs-r1'
assert not G.exists()
G.mkdir()
REPO='repos/davidpovarsky/anytype-swift/'
phases={'baseline':'49030cddaa025a06b8bdab859d8b47a6a1a24708','candidate':'b27db2a5a0d45ee0822afc4ec23538b638730b0b'}
responses=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def d(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b),gitBlob=blob(b))
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 return d(p)
def dump(p,x):return put(p,(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def api(u):
 r=subprocess.run(['gh','api',REPO+u],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
 i=len(responses)
 raw=put(G/('response-%03d.json'%i),r.stdout)
 err=put(G/('response-%03d.stderr'%i),r.stderr)
 assert r.returncode==0 and not r.stderr,(u,r.returncode,r.stderr[:300])
 x=json.loads(r.stdout);responses.append({'request':u,'fullResponse':x,'retainedRaw':raw,'stderr':err});return x
shared=api('git/ref/heads/codex/chatgpt-wave15-next-qualified-cohort-20261205')
assert shared['object']['sha']=='83eac610282470663ef9ae493070ee4576f07d49'
actualProduct=api('git/commits/'+phases['candidate'])
assert [p['sha'] for p in actualProduct['parents']]==[phases['baseline']]
compare=api('compare/'+phases['baseline']+'...'+phases['candidate'])
writer='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift'
assert compare['ahead_by']==1 and compare['behind_by']==0
assert len(compare['files'])==1 and compare['files'][0]['filename']==writer and compare['files'][0]['status']=='modified'
oldStage=B/'pdf-original-callout-native10-preparation-r1/candidate/source-stage-bound-r1/source-full-package-freeze-r1.py'
node=next(n for n in ast.parse(oldStage.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
oldCFG=json.loads(ast.literal_eval(node.value.args[0]))
apps=oldCFG['apps'];contracts=list(oldCFG['contracts'])
assert len(apps)==3 and len(contracts)==6
fixturePaths=[
'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXPropertyOrderingTests.swift']
fullSourcePaths=[writer,'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift','Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportImage.swift','Modules/PinkhaKit/Package.swift',*fixturePaths,*apps,*contracts]
fullSourcePaths=list(dict.fromkeys(fullSourcePaths))
maps={};methodMaps={};contractRows=[];bodyRows=[];phaseBodies={}
for phase,source in phases.items():
 mods=api('contents/Modules?ref='+source)
 pk=next(x for x in mods if x['name']=='PinkhaKit');assert pk['type']=='dir'
 tree=api('git/trees/'+pk['sha']+'?recursive=1');assert tree['sha']==pk['sha'] and not tree['truncated']
 pkg=[]
 for x in tree['tree']:
  if x['type']=='tree':continue
  assert x['type']=='blob' and x['mode'] in ['100644','100755']
  pkg.append({'path':'Modules/PinkhaKit/'+x['path'],'mode':x['mode'],'oid':x['sha'],'bytes':x['size']})
 trackedByPath={r['path']:r for r in pkg}
 # The original image value model has a stable actual name; bind by the full package tree.
 imageMatches=[x['path'] for x in pkg if x['path'].endswith('/PinkhaDocumentExportImage.swift')]
 selected=[x for x in fullSourcePaths if x!='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportImage.swift' or imageMatches]
 bodies={}
 appRows=[]
 for p in selected:
  x=api('contents/'+p+'?ref='+source)
  assert x['type']=='file' and x['encoding']=='base64'
  b=base64.b64decode(x['content']);assert len(b)==x['size'] and blob(b)==x['sha']
  if p in trackedByPath:assert trackedByPath[p]['oid']==x['sha'] and trackedByPath[p]['bytes']==len(b)
  bodies[p]=b;bodyRows.append({'phase':phase,'repoPath':p,**put(G/phase/p,b)})
  if p in apps:appRows.append({'path':p,'mode':'100644','oid':x['sha'],'bytes':len(b)})
 tracked=sorted(pkg+appRows,key=lambda r:r['path'])
 assert len(tracked)==len({r['path'] for r in tracked}) and len(appRows)==3
 mapping={'schema':'pinkha-original-docx20-full-package-git-map/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,'source':source,'qualifiedSourceBase':shared['object']['sha'],'packageTree':pk['sha'],'packageTrees':[x for x in tree['tree'] if x['type']=='tree'],'nonTruncated':True,'trackedInputs':tracked,'wholePackageBlobs':len(pkg),'appGrammarFiles':3,'totalTrackedInputs':len(tracked),'totalLiteralBytes':sum(x['bytes'] for x in tracked),'originalAppConsumerBodies':[{'path':p,'bytes':len(bodies[p]),'sha256':sha(bodies[p]),'gitBlob':blob(bodies[p])} for p in apps],'Native':'NOT_RUN','physicalMacSourceFreeze':'UNBOUND'}
 maps[phase]={'data':mapping,'descriptor':dump(G/(phase+'-original-full-package-git-map-r1.json'),mapping)}
 fixtures=[];methods=[]
 for p in fixturePaths:
  b=bodies[p];names=sorted(re.findall(rb'^    func (test\w+)\(',b,re.M));assert len(names)==len(set(names))==10
  className=pathlib.Path(p).stem
  declared=re.findall(rb'\bfinal class (\w+)\s*:\s*XCTestCase',b);assert className.encode() in declared
  names=[className+'.'+n.decode() for n in names];methods+=names
  fixtures.append({'className':className,'repoPath':p,'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b),'methods':names})
 assert len(methods)==len(set(methods))==20
 method={'schema':'pinkha-original-docx20-method-map/1','phase':phase,'source':source,'fixtures':fixtures,'methods':sorted(methods),'count':20,'testSourceUnchanged':True,'baselineAndCandidateUseIdenticalFixtures':True,'expectedBaselinePass':None,'baselineOutcome':'NOT_RUN; preserve actual named failures and all original gates, do not invent a PASS requirement or expected failure count','candidateOutcome':'NOT_RUN; original exact20 counters and zero-failure suite plus all custody/lifecycle gates required','Native':'NOT_RUN','AppWordPDFDevice':'NOT_RUN'}
 methodMaps[phase]=dump(G/(phase+'-original-docx20-method-map-r1.json'),method)
 for p in contracts:
  b=bodies[p];contractRows.append({'phase':phase,'path':p,'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b),'ref':source})
 phaseBodies[phase]=bodies
baselineRows={x['path']:x for x in maps['baseline']['data']['trackedInputs']}
candidateRows={x['path']:x for x in maps['candidate']['data']['trackedInputs']}
assert set(baselineRows)==set(candidateRows)
changes=[{'path':p,'baseline':baselineRows[p],'candidate':candidateRows[p]} for p in sorted(baselineRows) if baselineRows[p]!=candidateRows[p]]
assert len(changes)==1 and changes[0]['path']==writer
for p in fixturePaths+apps+contracts:
 assert phaseBodies['baseline'][p]==phaseBodies['candidate'][p],p
golden=B/'root-source-question-study-original-peer-r1/root-one-original-callout-golden-literal-handoff-r1.json'
assert d(golden)['sha256']=='09ec1bf97f06b30e9841cc6703dc023361eae63de5240d9d91c7de00c18a74bd'
assert sha(phaseBodies['candidate'][fixturePaths[0]])=='df2142dc7090c5fadab40a7fe1d3fd94e273cbc3602cd1eda70535dcb2e17057'
assert sha(phaseBodies['candidate'][fixturePaths[1]])=='0008f8233db24db17f72eb2d829dd7eb6f34f5308f662100ed34c236cfd1e7c0'
cp=dump(G/'complete-six-original-docx-contracts-r1.json',{'schema':'pinkha-original-docx20-six-canonical-contexts/1','rows':contractRows,'countPerPhase':6,'boundary':'Complete original Callout UI/value contracts retained as supplementary provenance, not App or provider acceptance. The entire package is independently frozen.'})
proof=dump(G/'complete-original-two-phase-package-input-map-proof-r1.json',{'schema':'pinkha-original-docx20-full-package-source-mapping/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phases':phases,'maps':{k:v['descriptor'] for k,v in maps.items()},'methods':methodMaps,'canonicalContexts':cp,'onlyProductDifference':changes,'sameTrackedPathSet':True,'unchangedTrackedRows':len(baselineRows)-1,'all20FixtureBodiesIdentical':True,'rootOneGoldenLiteralAuthority':d(golden),'wholeKnownBodies':bodyRows,'noModuleOrTestSubset':True,'noDependencyOrTargetMutation':True,'expectedBaselinePass':None,'noMacStageOrNative':True})
packet=dump(G/'complete-fixed-current-package-and-app-public-responses-r1.json',{'schema':'pinkha-original-docx20-full-git-response-packet/1','responses':responses})
print(json.dumps({'proof':proof,'packet':packet,'maps':{k:v['descriptor'] for k,v in maps.items()},'methods':methodMaps,'contracts':cp,'counts':{k:{n:v['data'][n] for n in ['wholePackageBlobs','appGrammarFiles','totalTrackedInputs','totalLiteralBytes']} for k,v in maps.items()},'bodies':len(bodyRows),'Mac':False,'Native':False}))
