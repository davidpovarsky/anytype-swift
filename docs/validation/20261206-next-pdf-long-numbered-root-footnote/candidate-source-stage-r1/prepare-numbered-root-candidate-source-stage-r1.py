#!/usr/bin/env python3
"""Prepare, never execute, the original-reference-bound candidate source phase."""
import ast,hashlib,json,difflib
from pathlib import Path
P=Path(__file__).resolve().parent
old=(P/'original-reference-source-stage-r3/original-context-reference-source-stage-r3.py').read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='4dc7b1f2a4ad38ffb2e588caf45cef5c89daf91806e4715d08d16fe682f18d48'
data=json.loads((P/'numbered-candidate-stage-public-inputs.json').read_bytes())
assert data['source']=='e8ed840919ead3bd7b2cfe3e6f5b6c69aca93e84'
source=old;changes=[]
def replace(a,b):
 global source
 count=source.count(a);assert count>0,a
 source=source.replace(a,b);changes.append({'from':a,'to':b,'count':count})
replace('One isolated ORIGINAL reference source stage; no native, resolver or cache mutation.','One isolated original-reference-bound CANDIDATE source stage; no native, resolver or cache mutation.')
replace('pinkha-numbered-root-original-reference-source-stage','pinkha-numbered-root-candidate-source-stage')
replace("REPO=BASE/'original-context-reference'","REPO=BASE/'candidate-with-original-references'\nORIGINAL_REFERENCE=BASE/'original-context-reference'\nORIGINAL_REFERENCE_HEAD='0434644ea14d526e5e4583237deaa2022a9332f9'\nORIGINAL_PHASE=BASE/'original-context-reference-r1'\nWRITER='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift'")
replace('codex/chatgpt-wave15-next-pdf-numbered-root-original-context-20261206','codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207')
replace('ac53601c045a6397fe72853d0942fa7a7c8c024d',data['source'])
replace('065c3e893bdcf9765ab3890e5bb2236a33393aff','ea0e5a6933b84704b931cc100fdf966cc6fe8d07')
replace('original-context-reference-source-stage-r3','numbered-root-candidate-source-stage-r1')
replace('original-reference-source-r3.json','candidate-reference-source-r1.json')
replace('original-reference-source-mutation.lock','candidate-reference-source-mutation.lock')
replace('160*1024**2','SOURCE_DISK')
replace('START=time.monotonic(); DEADLINE=START+300;', 'SOURCE_DISK=512*1024**2\nSTART=time.monotonic(); DEADLINE=START+300;')
replace('new isolated source exceeds allocated160MiB','new isolated source exceeds allocated512MiB')
replace("spec['referenceCommit']","spec['candidateCommit']")
replace('pinkha-numbered-root-original-reference-source-inputs/1','pinkha-numbered-root-candidate-source-inputs/1')
replace("assert len(inputs['files'])==8","assert len(inputs['files'])==12 and len(inputs['referenceInputs'])==71\n assert sum(v['bytes'] for v in inputs['referenceInputs'].values())==239563156")
replace("'agent-30674a23edc04dc3b3771c6d255c64dd':(64*1024**2,256*1024**2)","'agent-30674a23edc04dc3b3771c6d255c64dd':(576*1024**2,1792*1024**2)")
replace("assert v.get('workspace') not in (str(BASE),str(BASELINE),str(REPO))","assert v.get('workspace') not in (str(BASE),str(BASELINE),str(REPO),str(ORIGINAL_REFERENCE))")
newhelpers='''def reference_source_snapshot():
 assert git('rev-parse','HEAD',where=ORIGINAL_REFERENCE).decode().strip()==ORIGINAL_REFERENCE_HEAD
 status=git('status','--porcelain=v1','-z','--untracked-files=all',where=ORIGINAL_REFERENCE);assert status==b''
 package=package_map(ORIGINAL_REFERENCE);assert len(package)==292
 original=json.loads((ORIGINAL_PHASE/'inputs-after.json').read_bytes())
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in package.items()}==original
 assert package[WRITER]['sha256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
 assert package[CONTEXT]['sha256']=='3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=ORIGINAL_REFERENCE).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=ORIGINAL_REFERENCE).decode().strip())/'config'
 return {'source':ORIGINAL_REFERENCE_HEAD,'status':base64.b64encode(status).decode(),'package':package,
  'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=ORIGINAL_REFERENCE).decode(),'indexSHA256':fs(index),'configSHA256':fs(config)}

def reference_inputs():
 rows=inputs['referenceInputs'];oldCount=newCount=0
 nativePath=ORIGINAL_PHASE/'result-controller.json'
 assert fs(nativePath)=='cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc'
 native=json.loads(nativePath.read_bytes());assert native['originalReferenceCaptureOnly'] and native['nativeAcceptance'] and native['passedMethods']==['testCaptureImmutableOriginalNumberedRootOracle']
 newNames=set()
 for name,row in sorted(rows.items()):
  safe_rel(name);path=P(row['sourcePath']);s=path.lstat()
  assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501 and path.resolve()==path
  assert s.st_size==row['bytes'] and stat.S_IMODE(s.st_mode)==row['mode']==420
  if row['alreadyTracked']:
   assert row['origin']=='PREVIOUS_QUALIFIED_STYLED_FOOTNOTE_ORACLE' and path==ROOT/name
   assert name.startswith('docs/validation/20261206-next-pdf-long-styled-footnote/')
   assert git('rev-parse',NEW+':'+name,where=ROOT).decode().strip()==row['gitBlob'];oldCount+=1
  else:
   assert row['origin']=='ACTUAL_ORIGINAL_REFERENCE_043_70a618'
   assert name==DOCS+path.name and path==ORIGINAL_PHASE/'artifacts'/path.name
   assert native['artifactFiles'][path.name]=={k:row[k] for k in ('bytes','mode','sha256')};newNames.add(path.name);newCount+=1
  hh=hashlib.sha256();gg=hashlib.sha1(('blob '+str(s.st_size)+'\\0').encode());count=0
  with path.open('rb') as f:
   for chunk in iter(lambda:f.read(65536),b''):budget();hh.update(chunk);gg.update(chunk);count+=len(chunk)
  assert count==row['bytes'] and hh.hexdigest()==row['sha256'] and gg.hexdigest()==row['gitBlob']
 assert oldCount==34 and newCount==37 and newNames==set(native['artifactFiles'])
 assert rows[DOCS+'numbered-root-original-oracle.json']['sha256']=='70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
 return rows

def copy_and_commit_original_references(rows):
 added=[]
 for name,row in sorted(rows.items()):
  p=REPO/safe_rel(name)
  if not row['alreadyTracked']:
   assert not os.path.lexists(p);sourcePath=P(row['sourcePath'])
   assert fs(sourcePath)==row['sha256']
   with sourcePath.open('rb') as src,p.open('xb') as dst:
    for chunk in iter(lambda:src.read(65536),b''):budget();dst.write(chunk)
   p.chmod(row['mode']);assert fs(sourcePath)==row['sha256'];added.append(name)
  s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501
  assert s.st_size==row['bytes'] and stat.S_IMODE(s.st_mode)==row['mode'] and fs(p)==row['sha256']
  assert stage_git('hash-object','-w','--',str(p)).decode().strip()==row['gitBlob']
 assert len(added)==37
 stage_git('add','--',*added)
 actual=stage_git('diff','--cached','--name-status','-z').decode().split('\\0');assert actual[-1]=='';actual=actual[:-1]
 assert len(actual)==74 and {actual[i+1] for i in range(0,len(actual),2)}==set(added) and all(actual[i]=='A' for i in range(0,len(actual),2))
 stage_git('commit','-m','test(pdf): retain exact original numbered-root reference inputs')
 return added

'''
replace("result={'schema':'pinkha-numbered-root-candidate-source-stage/1'",newhelpers+"result={'schema':'pinkha-numbered-root-candidate-source-stage/1'")
replace("rootBefore=snapshot(ROOT,root=True);baselineBefore=snapshot(BASELINE)","rootBefore=snapshot(ROOT,root=True);baselineBefore=snapshot(BASELINE)\n referenceBefore=reference_source_snapshot();references=reference_inputs()")
replace('for original in (BASELINE,ROOT):','for original in (BASELINE,ROOT,ORIGINAL_REFERENCE):')
replace("result.update(status='SOURCE_STAGE_RUNNING',rootBefore=rootBefore,baselineBefore=baselineBefore,baselinePackageBefore=baselinePackageBefore)","result.update(status='SOURCE_STAGE_RUNNING',rootBefore=rootBefore,baselineBefore=baselineBefore,baselinePackageBefore=baselinePackageBefore,originalReferenceBefore=referenceBefore,referenceInputs=references)")
replace(" assert CONTEXT in inputs['files']"," assert CONTEXT in inputs['files'] and WRITER in inputs['files']\n # Seed only this new object store from exact previously-qualified reference bytes.\n for name,row in sorted(references.items()):\n  if row['alreadyTracked']:\n   assert stage_git('hash-object','-w','--',row['sourcePath']).decode().strip()==row['gitBlob']")
replace("sparse='/Modules/PinkhaKit/\\n/'+DOCS+'context-source-r1/\\n/'+DOCS+'canonical-phase-accounting-r2.py\\n/'+DOCS+'canonical-phase-proof-inputs/\\n'","sparse='/Modules/PinkhaKit/\\n/'+DOCS+'context-source-r1/\\n/'+DOCS+'candidate-source-r1/\\n/'+DOCS+'candidate-real-oracle-r1/\\n/'+DOCS+'canonical-phase-accounting-r2.py\\n/'+DOCS+'canonical-phase-proof-inputs/\\n'+''.join('/'+name+'\\n' for name in sorted(references))")
replace("all(n in (FIXTURE,CONTEXT) or n.startswith(DOCS) for n in changed)","all(n in (WRITER,FIXTURE,CONTEXT) or n.startswith(DOCS) for n in changed)")
replace('if n not in (FIXTURE,CONTEXT):','if n not in (WRITER,FIXTURE,CONTEXT):')
replace(" assert fs(REPO/DOCS/'context-source-r1/original-numbered-root-reference-controller-r1.py')=='a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc'"," mergeHead=newHead;mergeParents=parents\n addedReferences=copy_and_commit_original_references(references)\n newHead=stage_git('rev-parse','HEAD').decode().strip();assert newHead!=mergeHead\n parents=stage_git('show','-s','--format=%P',newHead).decode().split();assert parents==[mergeHead]\n assert stage_git('status','--porcelain=v1','-z','--untracked-files=all')==b''\n assert package_map(REPO)==package\n finalChanged=stage_git('diff','--name-only',NEW,newHead).decode().splitlines()\n assert finalChanged and all(n in (WRITER,FIXTURE,CONTEXT) or n.startswith(DOCS) for n in finalChanged)\n for n,row in references.items():assert stage_git('rev-parse','HEAD:'+n).decode().strip()==row['gitBlob']")
replace("rootAfter=snapshot(ROOT,root=True);baselineAfter=snapshot(BASELINE);baselinePackageAfter=package_map(BASELINE)","rootAfter=snapshot(ROOT,root=True);baselineAfter=snapshot(BASELINE);baselinePackageAfter=package_map(BASELINE)\n referenceAfter=reference_source_snapshot();assert referenceAfter==referenceBefore and reference_inputs()==references")
replace("newSource=newHead,parents=parents,changedFromQualifiedRoot=changed,","newSource=newHead,parents=parents,mergeHead=mergeHead,mergeParents=mergeParents,changedFromQualifiedRoot=finalChanged,addedOriginalReferences=addedReferences,referenceCount=71,referenceBytes=239563156,originalReferenceAfter=referenceAfter,")
ast.parse(source)
recovered=source
for change in reversed(changes):
 assert recovered.count(change['to'])==change['count'],change['from']
 recovered=recovered.replace(change['to'],change['from'])
assert recovered==old
of={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
nf={n.name:ast.get_source_segment(source,n) for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
changed=[n for n in of if of[n]!=nf[n]];assert changed==['source_growth']
inputs={'schema':'pinkha-numbered-root-candidate-source-inputs/1','source':data['source'],'files':{},'referenceInputs':data['referenceMaterialization']['files']}
for v in data['files']:
 b=v['content'].encode();oid=hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest();assert oid==v['gitBlob']
 inputs['files'][v['path']]={'content':v['content'],'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':oid}
assert len(inputs['files'])==12
spec=json.loads((P/'original-reference-source-stage-r3/original-context-reference-source-stage-r3-spec.json').read_bytes())
spec['schema']='pinkha-numbered-root-candidate-source-stage-spec/1'
spec.pop('referenceCommit');spec['candidateCommit']=data['source'];spec['qualifiedRoot']='ea0e5a6933b84704b931cc100fdf966cc6fe8d07'
spec['repository']='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-with-original-references'
spec['branch']='codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207';spec['phase']='numbered-root-candidate-source-stage-r1';spec['sourceBytes']=512*1024**2
spec['protectedHashes']['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift']='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
spec['protectedHashes']['Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift']='743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
for peer in spec['peers']:
 if peer['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd':peer.update(diskBytes=576*1024**2,memoryBytes=1792*1024**2,scope='Conservative Study native512MiB/1.5GiB plus source64MiB/256MiB until actual closure')
mb='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/'
spec['previousEvidence'].update({mb+'original-context-reference-r1/result-controller.json':'cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc',mb+'original-context-reference-r1/binary-manifest.json':'af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf',mb+'coordination/original-context-reference-r1-independent-closure.json':'d7780f7178e3fc674599a696389ecc5abf32cceb4c7d7feb9323f855dd445c3a',mb+'coordination/original-context-reference-r1-full-custody-independent-closure.json':'0fa4d2b1e85fc5ad4295a308537f29ba19bde0ec69899f50da0a4f239780c016',mb+'coordination/original-context-reference-r1-full-seal-result.json':'4612c458023124979912d0ec69b48327d9260446e5dc251438209431a5c04a89',mb+'delivery/pinkha-pdf-numbered-root-original-reference-r1-20261207.tar.gz':'14173ef544b95aaa55973169009b056dd591be369ed18f440fe38a98d3bccf92',mb+'delivery/pinkha-pdf-numbered-root-original-reference-r1-manifest.json':'2fdfdcfe958bd360c07e5b120bde89a3ed5efb88f81922a331a3df322bc34193'})
for key in list(spec):
 if key.lower().startswith('nativebuilder'):del spec[key]
spec.pop('referenceNativeAllocationGranted',None)
spec['candidateNativeAllocationGranted']=False
spec['controllerSHA256']=hashlib.sha256(source.encode()).hexdigest()
inputBytes=(json.dumps(inputs,sort_keys=True,indent=2)+'\n').encode();spec['inputsSHA256']=hashlib.sha256(inputBytes).hexdigest()
spec['originalReferenceSource']='0434644ea14d526e5e4583237deaa2022a9332f9';spec['referenceCount']=71;spec['referenceBytes']=239563156
spec['referenceMapSHA256']='7677ffc511cf6053be42e7e20092fd0374c7be1a52c776b57ef15cc2693df1b6';spec['nativeAllocated']=False;spec['sourceAllocated']=False
specBytes=(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode()
oldssh=(P/'original-reference-source-stage-r3/original-context-reference-source-stage-r3-ssh.py').read_text();ssh=oldssh
pairs=[('One finite isolated original-reference Git source stage','One finite isolated candidate Git source stage'),('pdf-numbered-root-original-reference-source-stage-r3','pdf-numbered-root-candidate-source-preparation-r1'),('original-context-reference-source-stage-r3','numbered-root-candidate-source-stage-r1'),('source-stage-r3-transport','candidate-source-stage-r1-transport'),('pinkha-numbered-root-original-reference-source-ssh/1','pinkha-numbered-root-candidate-source-ssh/1'),('ac53601c045a6397fe72853d0942fa7a7c8c024d',data['source']),('4dc7b1f2a4ad38ffb2e588caf45cef5c89daf91806e4715d08d16fe682f18d48',spec['controllerSHA256']),('a8d4eb859afef150de1341262704f347f86c928e68302d2c0742494cf16df6be',hashlib.sha256(specBytes).hexdigest()),('15aff459e57727a9962fc0379ca0f772de394f2e99c82a9393540272facb4a49',spec['inputsSHA256']),('REFERENCE.stat().st_size==30124','REFERENCE.stat().st_size=='+str(len(source.encode()))),('SPEC.stat().st_size==13664','SPEC.stat().st_size=='+str(len(specBytes))),('PAYLOAD.stat().st_size==148190','PAYLOAD.stat().st_size=='+str(len(inputBytes)))]
sshChanges=[]
for a,b in pairs:
 assert a in ssh;sshChanges.append({'from':a,'to':b,'count':ssh.count(a)});ssh=ssh.replace(a,b)
ast.parse(ssh);back=ssh
for row in reversed(sshChanges):assert back.count(row['to'])==row['count'];back=back.replace(row['to'],row['from'])
assert back==oldssh
sf={n.name:ast.get_source_segment(oldssh,n) for n in ast.parse(oldssh).body if isinstance(n,ast.FunctionDef)}
sn={n.name:ast.get_source_segment(ssh,n) for n in ast.parse(ssh).body if isinstance(n,ast.FunctionDef)}
assert sf==sn and len(sf)==9
out=P/'numbered-root-candidate-source-stage-r1';out.mkdir();files=[]
for name,b in [('numbered-root-candidate-source-stage-r1.py',source.encode()),('numbered-root-candidate-source-stage-r1-spec.json',specBytes),('numbered-root-candidate-source-stage-r1-inputs.json',inputBytes),('numbered-root-candidate-source-stage-r1-ssh.py',ssh.encode())]:
 (out/name).write_bytes(b);files.append({'file':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
proof={'schema':'pinkha-numbered-root-candidate-source-stage-derivation/1','status':'SOURCE_ONLY_NOT_EXECUTED','originalStageSHA256':hashlib.sha256(old.encode()).hexdigest(),'fullInverseRestoresOriginal':True,'changedExistingFunctions':changed,'unchangedFunctions':[n for n in of if n not in changed],'addedFunctions':[n for n in nf if n not in of],'sshFunctionsUnchanged':list(sf),'replacementOperations':changes,'sshReplacementOperations':sshChanges,'files':files,'referenceCount':71,'referenceBytes':239563156,'nativeInvocations':0,'rootSnapshotRulesUnchanged':True,'baseline24SparseRulesUnchanged':True,'newSourceDiskBoundBytes':512*1024**2,'newSourceMemoryBoundBytes':512*1024**2,'rootQualified':'ea0e5a6933b84704b931cc100fdf966cc6fe8d07','nativeCacheAccess':False}
(out/'derivation.json').write_text(json.dumps(proof,sort_keys=True,indent=2)+'\n')
(out/'source.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),source.splitlines(True),fromfile='accepted-original-reference-source-stage-r3.py',tofile='proposed-numbered-root-candidate-source-stage-r1.py')))
(out/'ssh.diff').write_text(''.join(difflib.unified_diff(oldssh.splitlines(True),ssh.splitlines(True),fromfile='accepted-original-reference-source-stage-r3-ssh.py',tofile='proposed-numbered-root-candidate-source-stage-r1-ssh.py')))
print(json.dumps({k:v for k,v in proof.items() if k not in ('replacementOperations','sshReplacementOperations')},indent=2))
