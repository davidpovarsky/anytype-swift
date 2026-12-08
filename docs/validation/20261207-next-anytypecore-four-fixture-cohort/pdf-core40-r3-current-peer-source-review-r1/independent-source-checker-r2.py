import pathlib,hashlib,json,ast,re,copy,datetime,os
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r3-current-pdf-identity'
O=A/'native-outer-r4-current-pdf-identity'
E=B/'pdf-core40-r3-current-peer-source-review-r1'
OLD='agent-ebb7b5e133444fe2b05edab1e3730b6d'
NEW='agent-8af61d3d52e94198b2d2a0e250635bbb'
def digest(b): return hashlib.sha256(b).hexdigest()
def ident(path):
 p=pathlib.Path(path);assert p.is_file() and not p.is_symlink(),str(p)
 b=p.read_bytes()
 return b,{'path':str(p),'bytes':len(b),'sha256':digest(b),'gitBlob':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def checked(meta):
 b,m=ident(meta['path'])
 for k in ['bytes','sha256','gitBlob']:
  if k in meta: assert m[k]==meta[k],(meta['path'],k,m[k],meta[k])
 return b,m
def funcs(raw):
 text=raw.decode();lines=text.splitlines(keepends=True);tree=ast.parse(text)
 out={}
 for n in tree.body:
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   start=min([n.lineno]+[d.lineno for d in n.decorator_list])-1
   out[n.name]=''.join(lines[start:n.end_lineno]).encode()
 return out
def literal_assignments(raw):
 out={};tree=ast.parse(raw.decode())
 for n in tree.body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   try:out[n.targets[0].id]=ast.literal_eval(n.value)
   except (ValueError,TypeError):pass
 return out
def replace_offsets(data,old,new,offsets):
 assert old and offsets==sorted(set(offsets))
 cursor=0;chunks=[]
 for pos in offsets:
  assert pos>=cursor and data[pos:pos+len(old)]==old,(pos,len(old))
  chunks.extend([data[cursor:pos],new]);cursor=pos+len(old)
 return b''.join(chunks)+data[cursor:]
freeze_bytes,freeze_meta=ident(N/'whole-source-inverse-and-control-freeze-r1.json')
assert len(freeze_bytes)==416149 and digest(freeze_bytes)=='dea91f559786babb4dd73f579de5f58742ee98a2a4fcfdd48a5e26109455187f'
freeze=json.loads(freeze_bytes)
assert len(freeze['completeWholeIndexedInverses'])==39
assert len(freeze['oldR2FullInventory'])==91 and len(freeze['allNewFiles'])==51
old_rows=[checked(r)[1] for r in freeze['oldR2FullInventory']]
new_rows=[checked(r)[1] for r in freeze['allNewFiles']]
inverses=[]
for chain in freeze['completeWholeIndexedInverses']:
 old,old_meta=checked(chain['parent']);new,new_meta=checked(chain['successor']);current=old
 step_rows=[]
 for step in chain['steps']:
  a=step['old'].encode();b=step['new'].encode();positions=step['oldByteOffsets'];new_positions=step['newByteOffsets']
  assert len(current)==step['beforeBytes'] and digest(current)==step['beforeSHA256']
  assert len(positions)==len(new_positions)==step['occurrences']
  expected_new=[p+i*(len(b)-len(a)) for i,p in enumerate(positions)]
  assert new_positions==expected_new
  updated=replace_offsets(current,a,b,positions)
  assert len(updated)==step['afterBytes'] and digest(updated)==step['afterSHA256']
  assert replace_offsets(updated,b,a,new_positions)==current
  current=updated
  step_rows.append({'oldBytes':len(a),'newBytes':len(b),'occurrences':len(positions),'beforeSHA256':step['beforeSHA256'],'afterSHA256':step['afterSHA256'],'forwardAndReverseExact':True})
 assert current==new
 for step in reversed(chain['steps']):
  current=replace_offsets(current,step['new'].encode(),step['old'].encode(),step['newByteOffsets'])
 assert current==old
 inverses.append({'parent':old_meta,'successor':new_meta,'steps':step_rows,'wholeForwardAndReverseExact':True})
groups=[]
for row in freeze['rows']:
 if not row['successor']['path'].endswith('.py'):continue
 before,_=checked(row['parent']);after,_=checked(row['successor'])
 a=funcs(before);b=funcs(after);assert set(a)==set(b)
 changed=[k for k in a if a[k]!=b[k]]
 if row['successor']['path'].endswith('/run_original_anytypecore_cohort.py'):
  assert len(a)==43 and changed==['validate_controls']
  assert a['validate_controls'].count(OLD.encode())==1 and b['validate_controls'].count(NEW.encode())==1
  assert a['validate_controls'].replace(OLD.encode(),NEW.encode())==b['validate_controls']
  profile=pathlib.Path(row['successor']['path']).parent.name
  expected=before
  pairs=[(OLD,NEW),
   ('/Users/m1/builds/pinkha-next-anytypecore-cohort40-'+profile+'-r2-255b921a','/Users/m1/builds/pinkha-next-anytypecore-cohort40-'+profile+'-r3-255b921a'),
   ('core40-'+profile+'-r2-20261207','core40-'+profile+'-r3-20261208'),
   ('/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/'+profile+'-r2','/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/'+profile+'-r3')]
  for x,y in pairs:
   assert expected.count(x.encode())==1,(profile,x)
   expected=expected.replace(x.encode(),y.encode())
  assert expected==after
  assert OLD.encode() not in after
 else:
  assert changed==[],(row['successor']['path'],changed)
  expected_counts={'remote_supervisor.py':12,'control_bootstrap.py':5,'read_native_closure.py':5,'cancel_native.py':0,'gcp_launcher.template.py':18}
  assert len(a)==expected_counts[pathlib.Path(row['successor']['path']).name]
 groups.append({'parent':row['parent'],'successor':row['successor'],'originalFunctionCount':len(a),'rawUnchangedFunctionCount':len(a)-len(changed),'changedFunctions':changed,'functionHashes':{k:{'parentBytes':len(a[k]),'successorBytes':len(b[k]),'parentSHA256':digest(a[k]),'successorSHA256':digest(b[k]),'rawEqual':a[k]==b[k]} for k in a}})
assert len(groups)==12
sampler,sampler_meta=checked(freeze['function'])
assert len(sampler)==5715 and digest(sampler)=='81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb'
for profile in ['baseline','candidate']:
 raw=(N/profile/'run_original_anytypecore_cohort.py').read_bytes()
 assert funcs(raw)['allocated_owned_bytes']==sampler
old_author,_=checked(freeze['originalAuthoringHelpers']['source'])
new_author,_=checked(freeze['authoringSource'])
for name in ['info','functions','stage','derive']:
 assert funcs(old_author)[name]==funcs(new_author)[name],name
profiles={}
for profile in ['baseline','candidate']:
 data=freeze['profiles'][profile]
 runtime={k:checked(data[k])[1] for k in ['nativeController','nativeSpec','launcher','launchSpec','allocation','supervisor','bootstrap','closure','cancel']}
 spec=json.loads((N/profile/'native-spec.json').read_text())
 oldspec=json.loads((A/'native-controller-r2-module-lock'/profile/'native-spec.json').read_text())
 allocation=json.loads((O/profile/'root-allocation.template.json').read_text())
 launch=json.loads((O/profile/'launch-spec.template.json').read_text())
 launchraw=(O/profile/'gcp_launcher.template.py').read_bytes()
 assert (O/profile/'native-spec.json').read_bytes()==(N/profile/'native-spec.json').read_bytes()
 assert (O/profile/'root-allocation.template.json').read_bytes()==(N/profile/'root-allocation.template.json').read_bytes()
 oldpeers=copy.deepcopy(oldspec['peers'])
 pdf=[r for r in oldpeers if r['label']=='pdf'];assert len(pdf)==1 and pdf[0]['agent_id']==OLD
 pdf[0]['agent_id']=NEW
 assert oldpeers==spec['peers']==launch['peers']
 assert (pdf[0]['diskBytes'],pdf[0]['memoryBytes'])==(1184*1024**2,1792*1024**2)
 changed_keys=sorted(k for k in spec if spec[k]!=oldspec[k])
 assert set(changed_keys)=={'attempt','control','controllerSHA256','peers','work'},changed_keys
 assert spec['controllerSHA256']==runtime['nativeController']['sha256']
 assert allocation['controllerSHA256']==launch['controllerSHA256']==runtime['nativeController']['sha256']
 assert allocation['specSHA256']==launch['nativeSpecSHA256']==runtime['nativeSpec']['sha256']
 assert allocation['supervisorSHA256']==launch['supervisorSHA256']==runtime['supervisor']['sha256']
 for field,name in [('launcherSHA256','launcher'),('allocationSHA256','allocation'),('bootstrapSHA256','bootstrap'),('cancelReaderSHA256','cancel'),('closureReaderSHA256','closure')]:
  assert launch[field]==runtime[name]['sha256'],(profile,field)
 literals=literal_assignments(launchraw)
 for field,name in [('CONTROLLER_SHA','nativeController'),('NATIVE_SPEC_SHA','nativeSpec'),('SUPERVISOR_SHA','supervisor'),('BOOTSTRAP_SHA','bootstrap'),('CANCEL_SHA','cancel'),('SNAPSHOT_SHA','closure')]:
  assert literals[field]==runtime[name]['sha256'],(profile,field)
 assert literals['CONTROL_ROOT']+'/'+profile+'-r3'==spec['control']==launch['control'] and literals['WORK']==spec['work']==launch['workspace'] and literals['SOURCE']==spec['source']==launch['source']
 assert ('control=CONTROL_ROOT+"/'+profile+'-r3";assert spec["control"]==control').encode() in launchraw
 assert 'native-controller-r3-current-pdf-identity' in launchraw.decode() and 'native-outer-r4-current-pdf-identity' in launchraw.decode()
 assert spec['cohort']==allocation['cohort']==launch['cohort']==profile
 assert spec['attempt']==allocation['attempt']==launch['attempt']=='core40-'+profile+'-r3-20261208'
 assert spec['source']==data['source'] and spec['methods']==allocation['methods']==launch['methods']==40
 assert spec['expectedCases']==oldspec['expectedCases'] and len(set(spec['expectedCases']))==40
 assert spec['inputs']==oldspec['inputs'] and len(spec['inputs'])==15
 input_rows=[]
 for item in spec['inputs']:
  raw,m=ident(N/'inputs'/item['path'])
  assert len(raw)==item['bytes'] and digest(raw)==item['sha256']
  assert raw==(A/'native-controller-r2-module-lock'/'inputs'/item['path']).read_bytes()
  input_rows.append(m)
 assert sum(x['bytes'] for x in input_rows)==722766
 assert allocation['authorized'] is False and launch['nativeAllocation'] is False
 assert allocation['candidateAuthorized'] is False and launch['candidateAuthorized'] is False and spec['resultPolicy']['candidateAuthorized'] is False
 assert allocation['otherCohortAuthorized'] is False and launch['automaticRetry'] is False
 assert allocation['rootAuthorizationReference']==launch['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 assert allocation['rootSourceReviewSHA256']==launch['rootSourceReviewSHA256']=='UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW'
 assert spec['sourceReview']['newControllerReview']=='UNBOUND_SEPARATE_ROOT_REVIEW_REQUIRED'
 assert launch['reviewInputs']['controller']['sha256']=='UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW'
 assert launch['reviewInputs']['whole-new-outer-review']['sha256']=='UNBOUND_ROOT_CORE40_OUTER_REVIEW'
 reviews=[]
 for label,entry in launch['reviewInputs'].items():
  if re.fullmatch('[0-9a-f]{64}',entry['sha256']):
   raw,m=ident(entry['path']);assert digest(raw)==entry['sha256'];reviews.append(dict(m,label=label))
  else:
   assert label in ['controller','whole-new-outer-review']
   reviews.append(dict(entry,label=label,currentTemplateBound=False,physicalFileExists=os.path.lexists(entry['path'])))
 assert len(reviews)==26
 disposition=spec['baselineOutcomeDispositionSHA256']
 assert disposition==allocation['baselineOutcomeDispositionSHA256']==launch['baselineOutcomeDispositionSHA256']
 assert disposition==('NOT_REQUIRED_FOR_FIRST_BASELINE' if profile=='baseline' else 'UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION')
 assert not os.path.lexists(N/'inputs'/'qualified-baseline-disposition.json')
 assert not os.path.lexists(O/profile/'qualified-baseline-disposition.json')
 prospective=[]
 for row in data['prospectivePayload']:
  path=row['path']
  if path.startswith('inputs/'): f=N/path
  elif path=='run_original_anytypecore_cohort.py':f=N/profile/path
  elif path=='root-allocation.json':f=O/profile/'root-allocation.template.json'
  else:f=O/profile/path
  raw,m=ident(f);assert len(raw)==row['bytes'] and digest(raw)==row['sha256'],path
  prospective.append(dict(m,payloadPath=path))
 assert len(prospective)==data['prospectivePayloadFiles']==19
 assert sum(x['bytes'] for x in prospective)==data['prospectivePayloadBytes']
 profiles[profile]={'runtimeBindings':runtime,'nativeSpecChangedKeys':changed_keys,'exactCurrentPDFPeer':pdf[0],'originalInputs':input_rows,'reviewInputs':reviews,'currentReviewsAndGrantUnbound':True,'candidateProfileMarkerAlsoFalse':True,'actualQualifiedBaselineDisposition':disposition,'qualifiedBaselineFileAbsent':True,'prospectivePayload':prospective,'prospectivePayloadBytes':sum(x['bytes'] for x in prospective)}
package=json.loads((N/'inputs'/'original-package-inputs.json').read_text())
assert len(package['originalBodies'])==68 and len(package['newIdenticalFixtures'])==4
base={r['path']:r['content'].encode() for r in package['originalBodies']}
fixture_rows=[];actual_cases=[]
for row in package['newIdenticalFixtures']:
 raw=row['content'].encode();assert len(raw)==row['bytes'] and digest(raw)==row['sha256']
 assert hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()==row['gitBlob']
 methods=re.findall(r'(?m)^\s*func (test\w+)\s*\(',row['content'])
 assert len(methods)==10 and set(methods)==set(row['methods'])
 actual_cases.extend(row['testClass']+'/'+name+'()' for name in methods)
 base[row['path']]=raw;fixture_rows.append({k:v for k,v in row.items() if k!='content'})
assert len(base)==72 and len(set(actual_cases))==40 and sorted(actual_cases)==sorted(package['expectedCases'])
candidate=dict(base)
for r in package['candidateReplacements']:
 assert candidate[r['path']]==r['old'].encode()
 candidate[r['path']]=r['new'].encode()
package_rows=[]
for profile,bodies in [('baseline',base),('candidate',candidate)]:
 expected=package[profile+'Files'];assert set(expected)==set(bodies) and len(bodies)==72
 for path,raw in bodies.items():
  e=expected[path];assert len(raw)==e['bytes'] and digest(raw)==e['sha256']
  assert hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()==e['gitBlob']
 assert sum(len(x) for x in bodies.values())==package[profile+'PackageBytes']
 package_rows.append({'profile':profile,'fileCount':72,'totalBytes':sum(len(x) for x in bodies.values()),'allEmbeddedWholeBodiesSHAAndGitExact':True})
deps=json.loads((N/'inputs'/'original-dependency-git-map.json').read_text())
assert set(deps['consumedPins'])==set(deps['dependencies'])=={'pulse','swift-log','swift-protobuf'}
assert sum(len(d['files']) for d in deps['dependencies'].values())==1028
assert all(len(d['files'])==d['fileCount'] for d in deps['dependencies'].values())
assert deps['trackedEntries']==1028 and deps['regularFiles']==1026 and deps['literalSymlinks']==2
assert deps['defaultProtocPreserved'] is True and deps['originalProtocArtifact']['environmentOptOutSet'] is False
app=json.loads((N/'inputs'/'original-App-Package.resolved').read_text());assert len(app['pins'])==80
pub=[]
for f in sorted((E/'public-readback-batches').glob('batch-*.json')):
 p=json.loads(f.read_text());pub.extend(dict(r,publicRef=p['ref']) for r in p['rows'])
assert len(pub)==64 and len({r['publicPath'] for r in pub})==64
assert sum(r['bytes'] for r in pub)==1818966
for row in pub:checked(row)
# Final fresh read of protected and new full bodies after every semantic check.
final=[checked(r)[1] for r in freeze['oldR2FullInventory']+freeze['allNewFiles']]
result={'schema':'pinkha.independent-core40-current-real-pdf-source-review/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewerAgent':'agent-8af61d3d52e94198b2d2a0e250635bbb','reviewerRun':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','producerSourceCommit':'4fa9b986d37098e08c29182e06f3b4c0bd04f403','producerDocsCommit':'9665a88981ed1e5f440c8b86a9191d76fa9ab4f5','freeze':freeze_meta,'all39WholeInverses':inverses,'all91ProtectedOriginals':old_rows,'all51NewSourceBodies':new_rows,'all12PythonFunctionGroups':groups,'sampler81807Exact':sampler_meta,'allFourOriginalAuthoringHelpersExact':True,'profiles':profiles,'originalPackageRows':package_rows,'allFourOriginalFixtures':fixture_rows,'actualSourceCaseNames':sorted(actual_cases),'dependencyPins':3,'dependencyEntries':1028,'dependencyRegularFiles':1026,'literalSymlinks':2,'originalAppPins':80,'completePublicBodies':pub,'publicBodyCount':64,'publicBytes':1818966,'finalProtectedAndNewRechecks':final,'sourceClear':True,'testsExecuted':0,'nativeRuns':0,'MacActions':0,'producerSourceChanged':False,'actualNativeAuthorization':False,'qualifiedActualBaseline':False,'noOldOwnershipOrLedgerRelease':True}
out=E/'independent-mechanical-source-review-r2.json';raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode();out.open('xb').write(raw)
print(json.dumps({'path':str(out),'bytes':len(raw),'sha256':digest(raw),'chains':39,'protected':91,'newSourceFiles':51,'functionGroups':12,'packageFilesPerProfile':72,'fixtureMethods':40,'inputs':15,'inputBytes':722766,'publicFiles':64,'publicBytes':1818966,'sourceClear':True,'nativeRuns':0}))
