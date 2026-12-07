from pathlib import Path
import ast,json,hashlib,stat,datetime,base64,re
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r2-module-lock';O=A/'native-outer-r3-module-lock-baseline-r2'
D=B/'pdf-core40-module-lock-successor-source-peer-r1'
assert not D.exists(),'new peer directory already exists'
D.mkdir()
def meta(p):
 p=Path(p);s=p.lstat();assert stat.S_ISREG(s.st_mode)and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert(s.st_dev,s.st_ino,s.st_mtime_ns,s.st_size)==(z.st_dev,z.st_ino,z.st_mtime_ns,z.st_size)
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def check(row):
 m=meta(row['path'])
 for k in ['bytes','sha256','gitBlob']:
  if k in row:assert m[k]==row[k],(row['path'],k,m[k],row[k])
 return m
def funcs(s):
 ls=s.splitlines(True)
 return{n.name:''.join(ls[n.lineno-1:n.end_lineno])for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
freeze=check({'path':str(N/'whole-source-inverse-and-control-freeze-r1.json'),'bytes':102346,'sha256':'261ee44f5d8d06dbf0e4d94c146acb2603afa466bc18eb426433e9ddfc1c444a'})
F=json.loads(Path(freeze['path']).read_bytes())
files=[check(r)for r in F['allNewFiles']]
assert len(files)==51 and sum(r['bytes']for r in files)==1195006
authority=check(F['authority']);rootfunc=check(F['function']);approved=Path(rootfunc['path']).read_text()
assert rootfunc['sha256']=='81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb'
rowresults=[]
for row in F['rows']:
 parent=check(row['parent']);child=check(row['successor'])
 before=Path(parent['path']).read_text();after=Path(child['path']).read_text()
 if row.get('wholeJSONInverseByteExact'):
  x=json.loads(before);y=json.loads(after)
  changed={k for k in x.keys()|y.keys()if x.get(k)!=y.get(k)}
  assert changed=={'attempt','work','control','controllerSHA256'}
  inverse=dict(y)
  for k in changed:inverse[k]=x[k]
  assert (json.dumps(inverse,sort_keys=True,indent=2)+'\n')==before
  rowresults.append({'parent':parent,'successor':child,'independentlyRestoredWholeParent':True,'changedJSONKeys':sorted(changed)})
 else:
  inverse=after
  for r in reversed(row['literalReplacements']):
   assert inverse.count(r['new'])==r['count'],(child['path'],r)
   inverse=inverse.replace(r['new'],r['old'])
  bf=funcs(before);af=funcs(after)
  assert bf.keys()==af.keys()
  if row['functionReplaced']:
   assert row['functionReplaced']=='allocated_owned_bytes'
   assert af['allocated_owned_bytes']==approved
   assert inverse.count(approved)==1
   inverse=inverse.replace(approved,bf['allocated_owned_bytes'],1)
   assert len(bf)==43
   assert all(bf[k]==af[k]for k in bf if k!='allocated_owned_bytes')
  else:assert bf==af,(child['path'],'nonliteral body change')
  assert inverse==before,child['path']
  rowresults.append({'parent':parent,'successor':child,'independentlyRestoredWholeParent':True,'literalReplacements':row['literalReplacements'],'wholeFunctionCount':len(bf),'unchangedFunctions':len(bf)-int(bool(row['functionReplaced'])),'changedFunction':row['functionReplaced']})
assert len(rowresults)==14
profileResults={};stale=[]
for cohort in ['baseline','candidate']:
 n=N/cohort;o=O/cohort;oldn=A/'native-controller-r1'/cohort;oldo=A/'native-outer-r2-control-path'/cohort
 spec=json.loads((n/'native-spec.json').read_bytes());alloc=json.loads((o/'root-allocation.template.json').read_bytes());launch=json.loads((o/'launch-spec.template.json').read_bytes())
 oldspec=json.loads((oldn/'native-spec.json').read_bytes());oldalloc=json.loads((oldn/'root-allocation.template.json').read_bytes());oldlaunch=json.loads((oldo/'launch-spec.template.json').read_bytes())
 assert spec['source']=={'baseline':'b766e38a3f84b359d59e992eb513fbce54ee0e54','candidate':'0af837576d9632f208adab56ce87892be64113cc'}[cohort]
 assert spec['expectedCases']==oldspec['expectedCases']and len(spec['expectedCases'])==40
 groups={}
 for case in spec['expectedCases']:
  name=case.split('/')[0];groups[name]=groups.get(name,0)+1
 assert len(groups)==4 and set(groups.values())=={10}and not any('Atomic' in s for s in groups)
 assert spec['inputs']==oldspec['inputs']and len(spec['inputs'])==15
 assert spec['originalPackage']==oldspec['originalPackage'] and spec['dependencies']==oldspec['dependencies']
 assert spec['originalPackage']['phaseFiles']==72 and spec['dependencies']['pins']==3 and spec['dependencies']['trackedEntries']==1028
 assert spec['peers']==oldspec['peers']==launch['peers']
 assert spec['timeoutsSeconds']==oldspec['timeoutsSeconds']
 assert alloc['authorized']is False and alloc['candidateAuthorized']is False and alloc['otherCohortAuthorized']is False and launch['nativeAllocation']is False and launch['candidateAuthorized']is False
 for obj in [alloc,launch]:
  assert obj['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'and obj['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
  assert obj['attempt']=='core40-'+cohort+'-r2-20261207'
  assert obj['rootSourceReviewSHA256']=='UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW'
  assert obj['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
  assert obj['controllerSHA256']==meta(n/'run_original_anytypecore_cohort.py')['sha256']
  assert obj['supervisorSHA256']==meta(o/'remote_supervisor.py')['sha256']
 assert alloc['specSHA256']==launch['nativeSpecSHA256']==meta(n/'native-spec.json')['sha256']
 assert launch['allocationSHA256']==meta(o/'root-allocation.template.json')['sha256']
 for k,name in [('launcherSHA256','gcp_launcher.template.py'),('bootstrapSHA256','control_bootstrap.py'),('cancelReaderSHA256','cancel_native.py'),('closureReaderSHA256','read_native_closure.py')]:
  assert launch[k]==meta(o/name)['sha256']
 for name in ['native-spec.json','root-allocation.template.json']:assert (n/name).read_bytes()==(o/name).read_bytes()
 assert launch['workspace']==spec['work']and launch['control']==spec['control']
 assert launch['allocationGCPPath']==str(o/'root-allocation.json')
 assert launch['gcpExecutionDirectory']==str(B/'anytypecore-cohort40-native-execution'/spec['attempt'])
 assert launch['reviewInputs']['controller']=={'path':str(N/'root-controller-source-review-r1.json'),'sha256':'UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW'}
 assert launch['reviewInputs']['whole-new-outer-review']=={'path':str(O/'root-whole-outer-source-review-r1.json'),'sha256':'UNBOUND_ROOT_CORE40_OUTER_REVIEW'}
 for k,v in oldlaunch['reviewInputs'].items():
  if k not in ['controller','whole-new-outer-review']:assert launch['reviewInputs'][k]==v,k
 oldhelpers=funcs((oldo/'gcp_launcher.review-bound.py').read_text());newhelpers=funcs((o/'gcp_launcher.template.py').read_text())
 assert len(oldhelpers)==18 and oldhelpers==newhelpers
 if cohort=='candidate':
  assert spec['baselineOutcomeDispositionSHA256']==alloc['baselineOutcomeDispositionSHA256']==launch['baselineOutcomeDispositionSHA256']=='UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION'
 for p in [n/'run_original_anytypecore_cohort.py',*list(o.glob('*.py'))]:
  t=p.read_text();ast.parse(t)
  for x in ['core40-'+cohort+'-r1-20261207','cohort40-'+cohort+'-r1-255b921a','cohort40-controls-255b921a/'+cohort+'-r1']:
   if x in t:stale.append({'path':str(p),'oldRuntimeLiteral':x})
 inputrows=[]
 for item in spec['inputs']:
  np=N/'inputs'/item['path'];op=A/'native-controller-r1/inputs'/item['path']
  assert np.read_bytes()==op.read_bytes()
  m=meta(np);assert m['bytes']==item['bytes']and m['sha256']==item['sha256'];inputrows.append(m)
 profile=F['profiles'][cohort];payload=[]
 for item in profile['prospectivePayload']:
  rel=item['path']
  p=N/rel if rel.startswith('inputs/') else n/'run_original_anytypecore_cohort.py'if rel=='run_original_anytypecore_cohort.py'else o/'root-allocation.template.json'if rel=='root-allocation.json'else o/rel
  m=meta(p);assert m['bytes']==item['bytes']and m['sha256']==item['sha256'];payload.append({'payloadPath':rel,**m})
 assert len(payload)==19 and sum(x['bytes']for x in payload)==profile['prospectivePayloadBytes']
 profileResults[cohort]={'source':spec['source'],'attempt':spec['attempt'],'work':spec['work'],'control':spec['control'],'spec':meta(n/'native-spec.json'),'allocation':meta(o/'root-allocation.template.json'),'launch':meta(o/'launch-spec.template.json'),'expected40ByFixture':groups,'unchangedInputs':inputrows,'payload':payload,'reviewBoundLauncher18FunctionsExact':True,'allOriginalPeerFloorsAndBoundsPreserved':True,'baselineDisposition':spec['baselineOutcomeDispositionSHA256'],'actualNativeAuthorized':False,'currentRootReviewAndGrantUNBOUND':True}
assert not stale
# Re-read full frozen evidence and all original parents after verification; no sender assertion substitutes for these reads.
afterFiles=[check(r)for r in F['allNewFiles']];assert files==afterFiles
for r in F['rows']:check(r['parent'])
assert meta(freeze['path'])==freeze
proof={'schema':'pinkha-independent-core40-module-lock-successor-mechanical-peer/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':json.loads((B/'pdf-export-r2-handoff-admission-r1/identity.json').read_bytes()),'status':'WHOLE_SOURCE_AND_BINDINGS_VERIFIED_SOURCE_ONLY','freeze':freeze,'sourceAuthority':authority,'approvedRootFunction':rootfunc,'all51FullBodies':files,'totalBytes':sum(x['bytes']for x in files),'wholeIndependentInverseRows':rowresults,'profiles':profileResults,'staleR1ExecutableLiterals':stale,'actualNativeRuns':0,'MacCommands':0,'productEdits':False,'oldEvidenceChanged':False,'allFrozenBytesAndParentsRechecked':True}
p=D/'whole-source-mechanical-review-r1.json'
with p.open('x')as f:json.dump(proof,f,sort_keys=True,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'proof':meta(p),'sourceFiles':len(files),'sourceBytes':sum(x['bytes']for x in files),'inverseRows':len(rowresults),'profiles':{k:{'payloadBytes':sum(x['bytes']for x in v['payload']),'helperCount':18,'methods':sum(v['expected40ByFixture'].values())}for k,v in profileResults.items()},'staleR1ExecutableLiterals':stale},ensure_ascii=False))
