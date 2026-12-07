from pathlib import Path
import ast,base64,copy,difflib,hashlib,json,zlib,datetime
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-hebrew-punctuation-source-stage-r3'
S=B/'export-document-filename-source-r1'
N=B/'export-document-filename-core12-native-template-r1'
D=B/'export-document-filename-core12-source-stage-template-r1'
assert not D.exists()
def H(b):return hashlib.sha256(b.encode() if isinstance(b,str) else b).hexdigest()
def blob(b):
 b=b.encode() if isinstance(b,str) else b
 return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p,digest):
 b=p.read_bytes();assert H(b)==digest,(str(p),H(b));return b.decode()
def canon(v):return json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
oldSource=read(P/'hebrew-punctuation-source-stage-r3.py','384c2b715d529f9c3dbfd321eabd36601126219e91aa8e82f70f54f476f7439e')
oldSSH=read(P/'hebrew-punctuation-source-stage-r3-ssh.py','fcaabd381ca85860e3e708378ba757fbed085c37f8b2ce36f8f221a4b29e1683')
oldSpecText=read(P/'hebrew-punctuation-source-stage-r3-spec.json','e0eee8b0df1c3fad2d893e0c421c005d7234ee2d632198cc33b345e1508931b6')
oldPayloadText=read(P/'hebrew-punctuation-source-stage-r3-inputs.json','42e2277392bd568a74912f083bdcb93a99ca21320889a0369e51588d647fcb6e')
oldSpec=json.loads(oldSpecText);oldPayload=json.loads(oldPayloadText)
assert canon(oldSpec)==oldSpecText and canon(oldPayload)==oldPayloadText
native=json.loads(read(N/'document-filename-core12-r1-spec.json','eb0e70e7458d40a263582b25ca00c9ee90e0f6095f5d5b22a14ac7ca5e0c728f'))
root='83eac610282470663ef9ae493070ee4576f07d49';source=native['source'];parent='c4e644ee051470ceaecaa54d88cac51769b54ab5'
branch='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'
base=native['base'];repo=native['repository'];phase='document-filename-core12-source-stage-r1'
public=json.loads(read(S/'full-public-readback-r1.json','7f04fe28e5cb9bd75e3faded51d8df7a53920c4eff6431c4ad1026bacf571fb7'))
assert public['commit']==source and public['fileCount']==21 and public['totalBytes']==343176
ownFiles={}
for row in public['files']:
 p=S/'files'/row['path'];b=p.read_bytes()
 assert len(b)==row['bytes'] and H(b)==row['sha256'] and blob(b)==row['gitBlob']
 ownFiles[row['path']]={k:row[k] for k in ('bytes','sha256','gitBlob')}|{'content':b.decode()}
originalInputs=json.loads(read(S/'files/docs/validation/20261207-next-export-document-filename/source-inputs-r1.json','bcf018e86db079d5bddac771af43371f388abd628648b60839a65938de27985d'))
packageTree={row['path']:{'bytes':row['bytes'],'gitBlob':row['blob'],'gitMode':row['mode']} for row in originalInputs['packageInputs']}
assert len(packageTree)==298
ownProduct=set(native['sourceProductFiles'])
newPackage={name for name in ownProduct if name.startswith('Modules/PinkhaKit/')}
assert len(newPackage)==2 and not (newPackage & set(packageTree))
for name in newPackage:
 row=ownFiles[name];packageTree[name]={'bytes':row['bytes'],'gitBlob':row['gitBlob'],'gitMode':'100644'}
assert len(packageTree)==300
payload={'schema':'pinkha-document-filename-core12-source-inputs/1','source':source,'files':ownFiles,'packageTree':packageTree,'referenceInputs':oldPayload['referenceInputs']}
payloadText=canon(payload)
assert payload['referenceInputs']==oldPayload['referenceInputs'] and len(payload['referenceInputs'])==71
assert sum(v['bytes'] for v in payload['referenceInputs'].values())==239563156
spec=copy.deepcopy(oldSpec)
spec.update(schema='pinkha-document-filename-core12-source-stage-spec/1',candidateCommit=source,qualifiedRoot=root,
 branch=branch,repository=repo,phase=phase,expectedPackageCount=300,
 expectedPackageTreeSHA256=H(json.dumps(packageTree,sort_keys=True,separators=(',',':'))),
 inputsSHA256=H(payloadText),sourceAllocated=False,nativeAllocated=False,
 executionBinding={'status':'UNBOUND','source':source,'currentQualifiedRoot':root,'actualQueueBoundaryAndDisposition':None,'exactRootStageGrant':None,'sourceOutcome':None,'note':'Root has allocated Heading55a01f at preparation; no PDF source stage/native may run before the explicit later queue/grant. Larger current Research forecast is retained, not inferred released.','separateExactRootStageAllocationRequired':True},
 protectedHashes={k:v for k,v in oldSpec['protectedHashes'].items() if not k.endswith('/PinkhaPDFHebrewPunctuationTests.swift')},
 ownProductHashes={k:v['sha256'] for k,v in native['sourceProductFiles'].items()},
 expectedPublishedParents=[parent],
 sourceMode='NEW_PRIVATE_STORE_EXACT_PUBLISHED_COMMIT',
 currentNativeSource='546644d4984b371a4fe528d1060e59468e67bf81',
 currentNativeSourceCount=297,currentNativeManifestSHA256='33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722',
 currentNative38Scope='PUNCTUATION_RED2FAIL20_MANIFEST_ONLY_DURING_SOURCE_STAGE; all38 actual live/sealed members remain mandatory before separately allocated native cache use',
 retainedNumberedCandidateSource=oldSpec['acceptedCurrentSource'],retainedNumberedCandidateSourceCount=oldSpec['acceptedCurrentSourceCount'])
spec.pop('acceptedCurrentSource');spec.pop('acceptedCurrentSourceCount')
spec['sourceReviews']=copy.deepcopy(native['sourceReviewBindings'])
spec['sourceReviews']['nativeTemplatePublicReadback']={'path':str(N/'full-public-readback-r1.json'),'bytes':21229,'sha256':'b3e05b2c00ec4b0fa1d0d200049c14f668b6374773969af5ad8fa8557150da46'}
spec['sourceReviews']['sourceAllocation']={'path':str(B/'export-document-filename-preclaim-r1/root-source-allocation-r1.json'),'bytes':7740,'sha256':'53d68ff76a22376e2f4abb12a93e60f2b6c8dcc49c9949eea7354a3d3abfc9d8'}
spec['retainedActualDispositions']['punctuationFullPhysical']=native['sourceReviewBindings']['rootPunctuationPhysical']
spec['retainedActualDispositions']['punctuationEndedForecast']=native['sourceReviewBindings']['rootPunctuationEndedForecast']
for item in list(spec['sourceReviews'].values())+list(spec['retainedActualDispositions'].values()):
 b=Path(item['path']).read_bytes();assert len(b)==item['bytes'] and H(b)==item['sha256']
for peer in spec['peers']:
 if peer['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd':
  peer.update(diskBytes=576*1024**2,memoryBytes=1792*1024**2,scope='CURRENT total held for Heading55a01f native512MiB/1536MiB plus source64MiB/256MiB; retain through actual complete closure/disposition. This PDF source-stage proposal remains UNBOUND and unallocated.')
 else:peer['scope']='Retained source-only observation; must freshly bind at allocation: '+peer['scope']
pr=native['previous']
for key,hashKey in [('receipt','receiptSHA256'),('manifest','manifestSHA256'),('nativeLog','nativeLogSHA256'),('sourceInputs','sourceInputsSHA256'),('reconciliation','reconciliationSHA256'),('nativeIndependentClosure','nativeIndependentClosureSHA256'),('completePacket','completePacketSHA256'),('archiveManifest','archiveManifestSHA256')]:
 spec['previousEvidence'][pr[key]]=pr[hashKey]
for item in pr['finishedLeases']:spec['previousEvidence'][item['path']]=item['sha256']
spec['sourceStageScope']={'GCPSourceOnlyCurrentDiskMiB':160,'GCPSourceOnlyCurrentMemoryMiB':256,'proposedMacStageDiskMiB':512,'proposedMacStageMemoryMiB':512,'temporaryStageReplacesMacSourceForecast':True,'native':0,'App':0,'queue':'AFTER_HEADING_ACTUAL_DISPOSITION_AND_SEPARATE_ROOT_GRANT','frozenSourceBranch':branch,'fixedSource':source,'App2':'MATERIALIZED_ORIGINAL_SOURCE_ONLY_NOT_COMPILED'}
opsByFile={}
def edits(text,label):
 original=text;ops=[]
 def rep(old,new,count=1):
  nonlocal text
  assert old!=new and text.count(old)==count,(label,'replacement',old[:100],text.count(old),count)
  for _ in range(count):
   at=text.index(old);before=H(text);text=text[:at]+new+text[at+len(old):]
   ops.append({'at':at,'old':old,'new':new,'beforeSHA256':before,'afterSHA256':H(text)})
 def finish():
  back=text
  for o in reversed(ops):
   assert H(back)==o['afterSHA256'] and back[o['at']:o['at']+len(o['new'])]==o['new']
   back=back[:o['at']]+o['old']+back[o['at']+len(o['new']):]
   assert H(back)==o['beforeSHA256']
  assert back==original
  opsByFile[label]={'parentSHA256':H(original),'candidateSHA256':H(text),'operations':ops,'wholeInverseExact':True}
  return text
 return rep,finish
rep,finish=edits(oldSource,'controller')
rep('"""Create one isolated frozen original punctuation baseline source; no native, resolver or cache mutation."""','"""Create one isolated original whole-PinkhaKit filename Core12 source; no native, resolver or cache mutation."""')
rep("'pinkha-hebrew-punctuation-source-stage-spec/1'","'pinkha-document-filename-core12-source-stage-spec/1'")
rep("REPO=BASE/'hebrew-punctuation-baseline'","REPO=BASE/'document-filename-core12'\nPUNCTUATION_SOURCE=BASE/'hebrew-punctuation-baseline'\nPUNCTUATION_HEAD='546644d4984b371a4fe528d1060e59468e67bf81'\nPUNCTUATION_PHASE=BASE/'hebrew-punctuation-baseline-r1'")
rep("BRANCH='codex/chatgpt-wave15-next-pdf-hebrew-punctuation-baseline-20261207'","BRANCH="+repr(branch))
rep("OLD='546644d4984b371a4fe528d1060e59468e67bf81'","OLD="+repr(source))
rep("NEW='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'","NEW="+repr(root))
rep("PUNCTUATION_DOCS='docs/validation/20261207-next-pdf-hebrew-punctuation/'","PRODUCT_DOCS='docs/validation/20261207-next-export-document-filename/'\nOWN_PRODUCT_FILES="+repr(sorted(ownProduct))+"\nPACKAGE_ADDITIONS="+repr(sorted(newPackage)))
rep('hebrew-punctuation-source-stage-r3','document-filename-core12-source-stage-r1',oldSource.count('hebrew-punctuation-source-stage-r3'))
rep('pinkha-next-pdf-255b921a-hebrew-punctuation-source-r3.json','pinkha-next-pdf-255b921a-document-filename-core12-source-r1.json')
rep("'pinkha-hebrew-punctuation-source-stage/1'","'pinkha-document-filename-core12-source-stage/1'")
rep("'pinkha-hebrew-punctuation-source-inputs/1'","'pinkha-document-filename-core12-source-inputs/1'")
rep("assert len(inputs['files'])==13 and len(inputs['referenceInputs'])==71","assert len(inputs['files'])==21 and len(inputs['referenceInputs'])==71")
rep("spec['expectedPackageCount']==297","spec['expectedPackageCount']==300")
rep("assert set(inputs['files'])=={PUNCTUATION}|{n for n in inputs['files'] if n.startswith(PUNCTUATION_DOCS)}","assert set(inputs['files'])==set(OWN_PRODUCT_FILES)|{n for n in inputs['files'] if n.startswith(PRODUCT_DOCS)}")
rep("str(ORIGINAL_REFERENCE),str(ACCEPTED_CANDIDATE))","str(ORIGINAL_REFERENCE),str(ACCEPTED_CANDIDATE),str(PUNCTUATION_SOURCE))")
rep("'agent-30674a23edc04dc3b3771c6d255c64dd':(64*1024**2,256*1024**2)","'agent-30674a23edc04dc3b3771c6d255c64dd':(576*1024**2,1792*1024**2)")
newFunction="""
def punctuation_source_snapshot():
 assert git('rev-parse','HEAD',where=PUNCTUATION_SOURCE).decode().strip()==PUNCTUATION_HEAD
 status=git('status','--porcelain=v1','-z','--untracked-files=all',where=PUNCTUATION_SOURCE);assert status==b''
 package=package_map(PUNCTUATION_SOURCE);assert len(package)==297
 originalPath=PUNCTUATION_PHASE/'inputs-after.json'
 assert fs(originalPath)=='1efebb138a4491baf147d6c49bce7b74d95b3c4cf5d01859e70f0002d5c2e0b4'
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in package.items()}==json.loads(originalPath.read_bytes())
 resultPath=PUNCTUATION_PHASE/'result-controller.json'
 assert fs(resultPath)=='f3b5c9507fcb3758751d7939e2dbab53cc83bf3303f78da6c29c54346c165000'
 prior=json.loads(resultPath.read_bytes())
 assert prior['source']==PUNCTUATION_HEAD and prior['inputCount']==297 and prior['dependencyCount']==417
 assert prior['nativeAcceptance'] is False and prior['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
 assert prior['ownedClosureVerified'] and prior['inputsStable'] and prior['dependencyStable']
 assert len(prior['artifactFiles'])==82 and prior['binary']['members']==38
 manifest=PUNCTUATION_PHASE/'binary-manifest.json'
 assert fs(manifest)=='33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722'
 assert len(json.loads(manifest.read_bytes()))==38
 assert package[PUNCTUATION]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'
 for name,digest in spec['protectedHashes'].items():assert package[name]['sha256']==digest
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=PUNCTUATION_SOURCE).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=PUNCTUATION_SOURCE).decode().strip())/'config'
 return {'source':PUNCTUATION_HEAD,'status':base64.b64encode(status).decode(),'package':package,
  'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=PUNCTUATION_SOURCE).decode(),
  'indexSHA256':fs(index),'configSHA256':fs(config),'nativeResultSHA256':fs(resultPath),
  'nativeManifestSHA256':fs(manifest),'nativeCacheMembersRead':False,
  'actualRedMethods':2,'actualAssertions':20,'physicalArtifactsRead':False}

"""
rep("def verify_tracked_references(rows):",newFunction+"def verify_tracked_references(rows):")
rep("referenceBefore=reference_source_snapshot();references=reference_inputs();acceptedBefore=accepted_candidate_snapshot()","referenceBefore=reference_source_snapshot();references=reference_inputs();acceptedBefore=accepted_candidate_snapshot();punctuationBefore=punctuation_source_snapshot()")
rep("for original in (BASELINE,ROOT,ORIGINAL_REFERENCE,ACCEPTED_CANDIDATE):","for original in (BASELINE,ROOT,ORIGINAL_REFERENCE,ACCEPTED_CANDIDATE,PUNCTUATION_SOURCE):")
rep('coordination/hebrew-punctuation-source-mutation.lock','coordination/document-filename-core12-source-mutation.lock')
rep("'pinkha-hebrew-punctuation-source-phase/1'","'pinkha-document-filename-core12-source-phase/1'")
rep("acceptedCandidateBefore=acceptedBefore,referenceInputs=references","acceptedCandidateBefore=acceptedBefore,punctuationBefore=punctuationBefore,referenceInputs=references")
rep("assert PUNCTUATION in inputs['files'] and WRITER not in inputs['files'] and CONTEXT not in inputs['files']","assert set(OWN_PRODUCT_FILES)<=set(inputs['files']) and WRITER not in inputs['files'] and CONTEXT not in inputs['files']")
rep("sparse='/Modules/PinkhaKit/\\n/'+PUNCTUATION_DOCS+'\\n/'+DOCS+'canonical-phase-accounting-r2.py\\n/'+DOCS+'canonical-phase-proof-inputs/\\n'+''.join('/'+name+'\\n' for name in sorted(references))","sparse='/Modules/PinkhaKit/\\n/'+PRODUCT_DOCS+'\\n/'+DOCS+'canonical-phase-accounting-r2.py\\n/'+DOCS+'canonical-phase-proof-inputs/\\n'+''.join('/'+name+'\\n' for name in sorted(set(references)|set(OWN_PRODUCT_FILES)))")
rep("# Source546644 is already a published direct child of the qualifiedCDD.\n # Freeze that exact immutable commit; no redundant merge, commit or public push.","# Source0852 is the exact published normal two-commit filename child of Root83eac.\n # Freeze that immutable product commit from its fixed own branch; no merge, commit or public push.")
rep("parents=stage_git('show','-s','--format=%P',newHead).decode().split();assert parents==[NEW]","parents=stage_git('show','-s','--format=%P',newHead).decode().split();assert parents==['c4e644ee051470ceaecaa54d88cac51769b54ab5']\n assert stage_git('show','-s','--format=%P',parents[0]).decode().split()==[NEW]")
rep("assert len(changed)==26 and all(changed[i]=='A' for i in range(0,len(changed),2))","assert len(changed)==42\n expectedChanges={n:('M' if n=='Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift' else 'A') for n in inputs['files']}\n assert {changed[i+1]:changed[i] for i in range(0,len(changed),2)}==expectedChanges")
rep("assert len(package)==297 and set(package)==set(rootPackageTree)|{PUNCTUATION}","assert len(rootPackageTree)==298 and len(package)==300 and set(package)==set(rootPackageTree)|set(PACKAGE_ADDITIONS)")
rep("if n!=PUNCTUATION:assert rootPackageTree[n]==row['gitBlob']","if n not in PACKAGE_ADDITIONS:assert rootPackageTree[n]==row['gitBlob']")
rep("for n,d in spec['protectedHashes'].items():assert package[n]['sha256']==d,(n,'frozen source')","for n,d in spec['protectedHashes'].items():assert package[n]['sha256']==d,(n,'frozen source')\n for n,d in spec['ownProductHashes'].items():assert fs(REPO/safe_rel(n))==d,(n,'exact own product source')")
rep("referenceAfter=reference_source_snapshot();acceptedAfter=accepted_candidate_snapshot()","referenceAfter=reference_source_snapshot();acceptedAfter=accepted_candidate_snapshot();punctuationAfter=punctuation_source_snapshot()")
rep("assert referenceAfter==referenceBefore and reference_inputs()==references and acceptedAfter==acceptedBefore","assert referenceAfter==referenceBefore and reference_inputs()==references and acceptedAfter==acceptedBefore and punctuationAfter==punctuationBefore")
rep("originalReferenceAfter=referenceAfter,acceptedCandidateAfter=acceptedAfter,publicRefMutation=False","originalReferenceAfter=referenceAfter,acceptedCandidateAfter=acceptedAfter,punctuationAfter=punctuationAfter,publicRefMutation=False")
newSource=finish();ast.parse(newSource)
spec['controllerSHA256']=H(newSource);specText=canon(spec)
rep,finish=edits(oldSSH,'ssh')
rep('"""One finite isolated punctuation baseline Git source stage; no native or cache mutation."""','"""One finite isolated original filename Core12 Git source stage; no native or cache mutation."""')
rep('pdf-hebrew-punctuation-source-stage-r3','export-document-filename-core12-source-stage-template-r1')
rep('hebrew-punctuation-source-stage-r3','document-filename-core12-source-stage-r1',oldSSH.count('hebrew-punctuation-source-stage-r3')-1)
rep('384c2b715d529f9c3dbfd321eabd36601126219e91aa8e82f70f54f476f7439e',H(newSource))
rep('e0eee8b0df1c3fad2d893e0c421c005d7234ee2d632198cc33b345e1508931b6',H(specText))
rep('42e2277392bd568a74912f083bdcb93a99ca21320889a0369e51588d647fcb6e',H(payloadText))
rep('pinkha-hebrew-punctuation-source-ssh/1','pinkha-document-filename-core12-source-ssh/1')
rep('546644d4984b371a4fe528d1060e59468e67bf81',source)
rep('REFERENCE.stat().st_size==38578','REFERENCE.stat().st_size=='+str(len(newSource.encode())))
rep('SPEC.stat().st_size==22646','SPEC.stat().st_size=='+str(len(specText.encode())))
rep('PAYLOAD.stat().st_size==470276','PAYLOAD.stat().st_size=='+str(len(payloadText.encode())))
newSSH=finish();ast.parse(newSSH)
def defs(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
a=defs(oldSource);b=defs(newSource);assert all(b[k]==v for k,v in a.items())
assert set(b)-set(a)=={'punctuation_source_snapshot'}
x=defs(oldSSH);y=defs(newSSH);assert x==y
def object_changes(old,new):
 return [{'key':k,'hadBefore':k in old,'before':old.get(k),'hasAfter':k in new,'after':new.get(k)} for k in sorted(old.keys()|new.keys()) if k not in old or k not in new or old[k]!=new[k]]
specChanges=object_changes(oldSpec,spec);back=copy.deepcopy(spec)
for c in reversed(specChanges):
 if c['hadBefore']:back[c['key']]=c['before']
 else:back.pop(c['key'],None)
assert canon(back)==oldSpecText
# A full bounded compressed copy preserves every byte of the original470276B payload.
parentPayloadEncoded=base64.b64encode(zlib.compress(oldPayloadText.encode(),9)).decode()
assert zlib.decompress(base64.b64decode(parentPayloadEncoded))==oldPayloadText.encode()
payloadInverse={'schema':'pinkha-filename-source-payload-full-inverse/1','parentBytes':len(oldPayloadText.encode()),'parentSHA256':H(oldPayloadText),'candidateBytes':len(payloadText.encode()),'candidateSHA256':H(payloadText),'parentWholeZlibBase64':parentPayloadEncoded,'unchangedReferenceInputs':True,'originalPackageRows':297,'candidatePackageRows':300,'candidatePublishedFiles':21,'candidatePublishedFileBytes':343176,'nativeInvocations':0}
plan="""# Original filename Core12 isolated source-stage proposal

SOURCE ONLY / UNBOUND. No Mac invocation or allocation follows from these files.

Target source is exact0852e47bc5894c28f8281c649c5c26557c207762 on a dedicated fixed own branch, codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207. The controls/evidence branch may advance independently; the fixed source branch must remain exactly0852. Its immediate parent is c4e644ee, whose immediate parent is qualified Root83eac610. The complete Root-to-source delta is exactly4 product/test files plus17 own docs; only the original adapter is modified, and it has the reviewed two-expression inverse.

The payload contains all21 complete published files343176B and a canonical300-path Git mode/blob/size package map. It normalizes the original source-inputs rows' blob field and the two newly added rows' gitBlob field to one gitBlob/gitMode schema. No byte/Git identity changes occur. All71 original references239563156B remain byte-identical, with original34/37 provenance, and all are already tracked by Root.

One new own Git directory only is proposed. It uses existing original object stores strictly as read-only alternates, performs explicit immutable fetch into the new store only, materializes only published own bytes/unchanged references, checks out the exact fixed source, and never merges, commits, pushes or mutates Root refs/index/config. It materializes genuine App2 source without compiling it. No resolver, native command, cache walk or device action is present.

All inherited26 functions plus TaskInfo and all9 SSH functions remain byte-exact. The new punctuation_source_snapshot checks actual297 original source bytes, refs/index/config, preserved red2FAIL20 receipt and its38-member manifest before/after. It does not read native cache members or claim physical artifact equality from that source snapshot. Existing original277 sparse24-pin whitelist,043 reference292,dd372 candidate294, fullRoot19/pins and34+37 reference checks remain unchanged. Current red packet92f8/full manifest6967 and original leases/receipts are retained as exact previousEvidence; no record is rewritten.

Mac source512MiB disk/512MiB aggregate RAM is PROPOSED, not allocated, bounded300s and strict SSH340s. Current GCP source remains160MiB/256MiB. Canonical77ffe, original4GiB disk floor/1.5GiB memory margin, foreign owner/device holds, masked spawn/reap and permanent retirement remain unchanged. Root256/256 and Engine64/256 source are retained; Research's actual Heading55a01f total576/1792 is retained through disposition. This proposal rejects UNBOUND before any Mac mutation or SSH child. Root must bind actual queue completion/current peers/head and grant one stage separately.

NativeCore12 remains the separate e412/eb0e/1d5b/b5b1/4004 UNBOUND template. Its current warm-cache prerequisite is actual punctuation546644 red2FAIL20/82/current38, with all38 real live+sealed identities checked at native preflight. A Heading phase in a different cache cannot qualify this cache. Actual source-stage output and independently verified closure must bind the native template later; no run or automatic retry is authorized.

Original AnytypeTests App2 baseline/candidate stays UNBOUND and requires its genuine original host/owner. No copied model/writer or alternate test target is introduced. All broad PDF/copy/color/App/save/ACK/device gates remain open.
"""
files={'document-filename-core12-source-stage-r1.py':newSource,'document-filename-core12-source-stage-r1-spec.json':specText,'document-filename-core12-source-stage-r1-inputs.json':payloadText,'document-filename-core12-source-stage-r1-ssh.py':newSSH,'PLAN.md':plan,
 'controller-and-ssh-inverse-r1.json':canon({'schema':'pinkha-filename-source-runtime-whole-inverse/1','actualParentDirectory':str(P),'files':opsByFile,'definitionProof':{'inheritedControllerDefinitions':len(a),'newDefinitions':['punctuation_source_snapshot'],'allInheritedControllerDefinitionsExact':True,'sshDefinitions':len(x),'allSSHDefinitionsExact':True},'nativeInvocations':0}),
 'spec-whole-inverse-r1.json':canon({'schema':'pinkha-filename-source-spec-whole-inverse/1','parentSHA256':H(oldSpecText),'candidateSHA256':H(specText),'changes':specChanges,'wholeInverseExact':True}),
 'payload-whole-inverse-r1.json':canon(payloadInverse)}
for label,old,new in [('source',oldSource,newSource),('spec',oldSpecText,specText),('ssh',oldSSH,newSSH)]:
 files[label+'.diff']=''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='actual-punctuation-source-r3/'+label,tofile='filename-core12-source-template/'+label))
files['namespace-input-audit-r1.json']=canon({'schema':'pinkha-filename-source-namespace-audit/1','status':'UNBOUND_SOURCE_ONLY','source':source,'parents':[parent],'qualifiedRoot':root,'fixedSourceBranch':branch,'repository':repo,'publishedFileCount':21,'publishedFileBytes':343176,'expectedChanges':{n:('M' if n=='Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift' else 'A') for n in ownFiles},'packageTreeSHA256':spec['expectedPackageTreeSHA256'],'packageCount':300,'references':71,'referenceBytes':239563156,'sourceReviews':spec['sourceReviews'],'oldSparsePinRulesUnchanged':True,'nativeCacheMembersRead':False,'nativeInvocations':0,'actualSourceOutcome':None,'stageGrant':None,'nativeGrant':None})
D.mkdir()
rows=[]
for name,text in files.items():
 b=text.encode()
 with (D/name).open('xb') as f:f.write(b)
 rows.append({'name':name,'bytes':len(b),'sha256':H(b),'gitBlob':blob(b)})
b=canon({'schema':'pinkha-filename-source-stage-publication-inputs/1','directory':str(D),'source':source,'files':rows,'status':'SOURCE_ONLY_UNBOUND'}).encode()
with (D/'publication-manifest-r1.json').open('xb') as f:f.write(b)
print(json.dumps({'directory':str(D),'files':rows,'controllerOperations':len(opsByFile['controller']['operations']),'sshOperations':len(opsByFile['ssh']['operations']),'specChangedFields':len(specChanges),'definitionCounts':{'inherited':len(a),'new':1,'ssh':len(x)},'payloadBytes':len(payloadText.encode()),'originalPayloadCompressedBytes':len(parentPayloadEncoded),'nativeInvocations':0}))
