import ast,collections,datetime,hashlib,json,pathlib,re,sys,traceback
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-shared-documents-core18-native-preparation-r1'
Q=B/'research-shared-documents-core18-r2-binding-source-peer-r1'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def metadata(path,b=None):
 p=pathlib.Path(path);b=p.read_bytes() if b is None else b
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
cache={}
def pinned(m):
 p=pathlib.Path(m['path']);b=p.read_bytes()
 assert len(b)==m['bytes'] and sha(b)==m['sha256'],('full binding',str(p))
 if 'gitBlob' in m:assert blob(b)==m['gitBlob'],('Git blob',str(p))
 cache[str(p)]=b
 return b
def functions(b):
 t=ast.parse(b);lines=b.splitlines(keepends=True);result=[]
 for n in ast.walk(t):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   first=min([n.lineno]+[x.lineno for x in n.decorator_list])
   v=b''.join(lines[first-1:n.end_lineno])
   result.append((n.name,v))
 return result
def assignment(b,name):
 t=ast.parse(b);found=[]
 for n in t.body:
  if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets):found.append(n)
 assert len(found)==1,(name,len(found))
 return found[0]
def decoded_assignment(b,name):return ast.literal_eval(assignment(b,name).value)
def ast_without_assignments(b,names):
 t=ast.parse(b);t.body=[n for n in t.body if not(isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id in names for x in n.targets))]
 return ast.dump(t,include_attributes=False)
def main():
 invb=(E/'whole-original-shared18-actual-source-binding-r2.json').read_bytes()
 assert sha(invb)=='49e00da6089e50676056d0d172fdef8ff42c58ba8f149138df2decf8ca8d6b37'
 inv=json.loads(invb)
 report={'schema':'research-independent-original-core18-r2-mechanical-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'GCP-only full-byte data-binding review; no producer invocation or Mac operation','reviewer':'agent-30674a23edc04dc3b3771c6d255c64dd','run':'chat-b7578f4c020e43849da5337f9fd906ab','inverse':metadata(E/'whole-original-shared18-actual-source-binding-r2.json',invb),'chains':[]}
 for chain in inv['wholeChains']:
  old=pinned(chain['original']);new=pinned(chain['candidate']);work=old;steps=[]
  for op in chain['operations']:
   p=op['offset'];a=op['old'].encode();z=op['new'].encode()
   assert work[p:p+len(a)]==a,('forward exact span',chain['candidate']['path'],p)
   before=sha(work);work=work[:p]+z+work[p+len(a):]
   steps.append({'offset':p,'oldBytes':len(a),'oldSHA256':sha(a),'newBytes':len(z),'newSHA256':sha(z),'beforeSHA256':before,'afterSHA256':sha(work)})
  assert work==new,('whole forward',chain['candidate']['path'])
  reverse=new
  for op in reversed(chain['operations']):
   p=op['offset'];a=op['old'].encode();z=op['new'].encode()
   assert reverse[p:p+len(z)]==z,('inverse exact span',chain['candidate']['path'],p)
   reverse=reverse[:p]+a+reverse[p+len(z):]
  assert reverse==old,('whole inverse',chain['original']['path'])
  item={'original':chain['original'],'candidate':chain['candidate'],'operations':steps,'wholeForwardEqual':True,'wholeInverseEqual':True}
  if chain['candidate']['path'].endswith('.py'):
   f=functions(old);g=functions(new);assert f==g,('all complete function bodies',chain['candidate']['path'])
   item['functions']=[{'name':name,'bytes':len(body),'sha256':sha(body)} for name,body in f]
   item['allFunctionsByteExact']=True
  report['chains'].append(item)
 assert [len(c['operations']) for c in report['chains']]==[2,15,4,2]
 assert [len(report['chains'][i]['functions']) for i in [0,2,3]]==[35,0,4]
 originals=[]
 for m in inv['protectedOriginals']:pinned(m);originals.append(m)
 assert len(originals)==36 and sum(x['bytes'] for x in originals)==3757332
 report['protectedOriginals']=originals
 report['protectedCount']=len(originals);report['protectedBytes']=sum(x['bytes'] for x in originals)
 c=inv['wholeChains'];oldRunner=cache[c[0]['original']['path']];runner=cache[c[0]['candidate']['path']]
 oldSpec=json.loads(cache[c[1]['original']['path']]);spec=json.loads(cache[c[1]['candidate']['path']])
 remote=cache[c[2]['candidate']['path']];outer=cache[c[3]['candidate']['path']]
 assert ast_without_assignments(oldRunner,{'SOURCE_STAGE_BINDINGS','announced'})==ast_without_assignments(runner,{'SOURCE_STAGE_BINDINGS','announced'})
 changed=sorted(k for k in set(oldSpec)|set(spec) if oldSpec.get(k)!=spec.get(k))
 assert changed==sorted(inv['specChangedRootFields']) and len(changed)==15
 report['changedSpecFields']=changed
 report['allOtherRunnerASTAndSpecFieldsExact']=True
 assert spec['executionAllowed'] is False and spec['coldGrant']['state']=='UNBOUND' and spec['sourceAllocation']['nativeGrant']=='UNBOUND'
 for code,name in [(runner,'COLD_GRANT_SHA256'),(remote,'ROOT_REVIEW_SHA256'),(outer,'ROOT_COLD_GRANT_SHA256')]:
  assert decoded_assignment(code,name)=='UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT'
  # Existing top-level assertion immediately follows its grant literal; never execute the source.
  t=ast.parse(code);n=assignment(code,name);j=next(i for i,x in enumerate(t.body) if isinstance(x,ast.Assign) and x.lineno==n.lineno);assert isinstance(t.body[j+1],ast.Assert)
 assert decoded_assignment(runner,'SOURCE_STAGE_BINDINGS')==inv['actualSourceStageBindings']
 binds=decoded_assignment(runner,'SOURCE_STAGE_BINDINGS');qualified=spec['qualifiedSourceStage']
 for k,qk in [('freeze','physicalSourceFreeze'),('receipt','receipt'),('closure','independentClosure')]:assert binds[k]==qualified[qk]
 assert [binds['children'],binds['observations'],binds['closureChildrenField']]==[23,24,'historicalAll23ChildrenClosed']
 assert spec['runner']==c[0]['candidate']
 assert runner.count(c[0]['candidate']['sha256'].encode())==0
 assert remote.count(c[0]['candidate']['sha256'].encode())==2 and remote.count(c[1]['candidate']['sha256'].encode())==2
 assert outer.count(c[2]['candidate']['sha256'].encode())==1
 for name in ['COLD_PHASE_SECONDS','COLD_RESOLVE_SECONDS','COLD_TEST_SECONDS','COLD_DISK','COLD_BUILD_DISK_STOP','COLD_MEMORY']:
  assert ast.dump(assignment(runner,name).value)==ast.dump(assignment(oldRunner,name).value)
 assert [spec[k] for k in ['deadlineSeconds','resolveDeadlineSeconds','testDeadlineSeconds','incrementalDiskBytes','activeBuildDiskStopBytes','nativeMemoryBytes','jobs','dependencyFiles']]==[1200,180,600,2684354560,2147483648,2147483648,1,417]
 assert spec['dependency']=='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
 assert spec['command']==oldSpec['command'] and spec['grammar']==oldSpec['grammar'] and len(spec['grammar'])==3
 report['nativeGuardStatus']={'allThreeGrantGatesUnbound':True,'executionAllowed':False,'allOriginalFunctionsAndRemainingASTPreserved':True,'originalDeadlineResolveTestSeconds':[1200,180,600],'outerWaitAlarmSeconds':[1500,1530],'diskForecastBuildStopMemoryBytes':[2684354560,2147483648,2147483648],'dependencies':417,'dependency':spec['dependency'],'newRuntimeExecution':False}
 I=E/'source-stage-bound-r1/independent-r1'
 freeze=json.loads((E/'source-stage-bound-r1/native-source-freeze-r1.json').read_bytes())
 receipt=json.loads((I/'source-full-package-freeze-r1.json').read_bytes())
 closure=json.loads((I/'source-independent-closure-r1.json').read_bytes())
 bysha={m['sha256']:m for m in originals}
 for k in ['freeze','receipt','closure']:
  m=bysha[binds[k]['sha256']];assert m['bytes']==binds[k]['bytes']
 assert closure['sourceFreeze']==binds['freeze'] and closure['receipt']==binds['receipt'] and receipt['frozenSource']==binds['freeze']
 assert receipt['source']==freeze['source']==closure['source']==spec['source']=='9585573de71ff804c0f8ac39e442761c23e2340a'
 assert freeze['sourceManifest']==receipt['sourceManifest']
 assert freeze['sourceCount']==receipt['sourceCount']==closure['sourceInputs']==302
 assert freeze['sourceBytes']==receipt['sourceBytes']==closure['sourceBytes']==3670768
 assert freeze['sourceOnly'] is True and freeze['native']==0
 assert receipt['status']=='SOURCE_PREPARED' and receipt['sourcePrepared'] and receipt['allOwnedChildrenClosed'] and receipt['sourceOnly'] and receipt['nativeDispatched'] is False and receipt['cacheReadOrMutation'] is False
 assert len(receipt['steps'])==23
 for step in receipt['steps']:
  x=step['closure'];assert x['verified'] and x['reaped'] and x['pidState']==x['groupState']=='ESRCH'
 assert closure['historicalAll23ChildrenClosed'] and closure['allCurrentNumericObservationsAbsent'] and closure['allSourceAndContractBytesReverified'] and closure['oldPointersUnchanged']
 assert len(closure['currentNumericObservations'])==24 and len(closure['historicalChildren'])==23 and len(closure['locks'])==2
 for x in closure['currentNumericObservations']:assert x['pidState']==x['groupState']=='ESRCH' and x['groupMembers']==[] and x['notSignalAuthority']
 assert all(x['free'] for x in closure['locks'])
 assert closure['nativeDispatched'] is False and closure['grammarDispatched'] is False and closure['cacheReadOrMutation'] is False
 assert receipt['parentBefore']==receipt['parentAfter'] and receipt['parentPinBefore']==receipt['parentPinAfter']
 assert freeze['priorExcerptFindPointersBefore']==freeze['priorExcerptFindPointersAfter'] and len(freeze['priorExcerptFindPointersBefore'])==4
 gitmap=json.loads((E/'git-inputs-r1/candidate-original-full-package-git-map-r1.json').read_bytes())
 tracks={x['path']:x for x in gitmap['trackedInputs']}
 assert len(tracks)==len(freeze['sourceGitBindings'])==len(freeze['sourceManifest'])==302
 assert set(tracks)==set(freeze['sourceGitBindings'])==set(freeze['sourceManifest'])
 for name,g in tracks.items():
  a=freeze['sourceGitBindings'][name];m=freeze['sourceManifest'][name]
  assert g['oid']==a['gitBlob'] and g['mode']==a['gitMode'] and int(g['mode'],8)&0o777==a['filesystemMode']
  assert g['bytes']==a['literalBytes']==m['size'] and a['literalSHA256']==m['sha256'] and a['source']==spec['source']
 assert sum(x['size'] for x in freeze['sourceManifest'].values())==3670768
 contracts=json.loads((E/'git-inputs-r1/complete-six-original-shared-contracts-r1.json').read_bytes())['rows']
 assert len(contracts)==len(freeze['originalContracts'])==6
 for x in contracts:
  a=freeze['originalContracts'][x['path']]
  assert all(a[k]==x[k] for k in ['bytes','sha256','gitBlob','ref'])
 methods=json.loads((E/'git-inputs-r1/original-shared18-method-map-r1.json').read_bytes());names=[]
 for f in methods['fixtures']:
  p=E/'git-inputs-r1'/spec['source']/f['repoPath'];b=p.read_bytes()
  assert len(b)==f['bytes'] and sha(b)==f['sha256'] and blob(b)==f['gitBlob']
  actual=[f['className']+'.'+x for x in re.findall(r'^\s*func\s+(test\w+)\s*\(',b.decode(),re.M)]
  assert sorted(actual)==f['methods'] and len(actual)==len(set(actual));names.extend(actual)
 assert sorted(names)==methods['methods']==spec['expectedMethods'] and len(names)==len(set(names))==18
 assert len(methods['fixtures'][0]['methods'])==8 and len(methods['fixtures'][1]['methods'])==10
 testFiles=decoded_assignment(runner,'testFiles')
 assert testFiles==[(f['className'],f['repoPath'].removeprefix('Modules/PinkhaKit/'),len(f['methods'])) for f in methods['fixtures']]
 assert sorted(names)==spec['expectedMethods']
 assert spec['grammar']==freeze['grammarPaths']
 root=json.loads(pinned(inv['rootActualSourceAcceptance']))
 assert root['verdict']=='ORIGINAL_FULL_SOURCE_STAGE_AND_POSTSTAGE_CUSTODY_QUALIFIED'
 assert not root['NativeAuthorizedByThisReview'] and not root['productAcceptance']
 assert root['completeCurrentRawReceipt']['sha256']==binds['receipt']['sha256']
 assert root['sourceScope']['files']==302 and root['sourceScope']['fixtureMethods']==18
 assert root['closure']['MacOriginalNumericIdentities']==24 and root['closure']['historicalChildren']==23
 assert spec['sourceAllocation']['rootSourceAcceptance']==qualified['rootAcceptance']==inv['rootActualSourceAcceptance']
 report['actualBinding']={'values':binds,'qualifiedSourceStageExact':True,'rootDisposition':inv['rootActualSourceAcceptance'],'fullSourceMapsAndGitModes':302,'sourceBytes':3670768,'contracts':6,'oldPointers':4,'historicalChildren':23,'numericAbsences':24,'locks':2,'methodNames':sorted(names),'grammarPaths':spec['grammar'],'rawReceiptAndWireKeptPrivate':True,'independentMacObservationByThisReview':False,'readerSelfAbsence':'NOT_SEPARATELY_OBSERVED'}
 assert decoded_assignment(runner,'COLD_GRANT_SHA256')==spec['coldGrant']['literal']
 for k in ['currentContinuingBaselineHoldAuthority','currentPDFForecastAuthority','currentRoleForecastAuthority']:assert spec[k]==inv['currentSourceOnlyRole']
 latest=B/'current-native-role-dispositions-20261208-0724-r1/root-current-role-floor-bookmark15-r5-candidate-r1.json'
 latestb=latest.read_bytes();assert sha(latestb)=='7ac5cdf33873fc5f2f21ccbbbac0063e93f3cdfb5232f5f3f9d6bf7914e287dd'
 latestRole=json.loads(latestb)
 assert latestRole['rolesMiB']['research']['native']==[0,0] and latestRole['rolesMiB']['pdf']['native']==[0,0] and latestRole['rolesMiB']['engine']['native']==[2560,2048]
 report['resourceBoundary']={'boundInertSnapshot':inv['currentSourceOnlyRole'],'currentAtReview':metadata(latest,latestb),'currentRoleMiB':latestRole['rolesMiB'],'latestNotBoundIntoFrozenR2':True,'futureCore18NativeRequiresNewExactGrantAndThenCurrentRoles':True,'noResourceRelease':True}
 parts=sorted((Q/'fixed-public-parts.private').glob('*.part'))
 assert [p.name for p in parts]==['00.part','01.part','02.part','03.part']
 packetb=b''.join(p.read_bytes() for p in parts);assert len(packetb)==430475
 packet=json.loads(packetb);assert packet['commit']=='fc9d82bff00395b59792fdd120abb7bdfc7baa61' and len(packet['files'])==10
 public=[]
 for row in packet['files']:
  x=row['expected'];res=row['response'];b=res['content'].encode('utf-8')
  assert b==pathlib.Path(x['path']).read_bytes()
  assert len(b)==x['bytes'] and sha(b)==x['sha256'] and blob(b)==res['sha']==x['gitBlob']
  public.append({k:x[k] for k in ['repoPath','fixedCommit','bytes','sha256','gitBlob']})
 assert sum(x['bytes'] for x in public)==398730
 report['fullPublicReadback']={'commit':packet['commit'],'files':public,'count':10,'bytes':398730,'allWholeBytesAndGitBlobsEqual':True,'privatePacketSHA256':sha(packetb)}
 assert all(pathlib.Path(p).read_bytes()==b for p,b in cache.items())
 report['allInputBytesUnchangedAfterReview']=True
 report['outcome']='PASS_SOURCE_MECHANICAL_ONLY'
 packetpath=Q/'complete-independent-fixed-public-bodies-r1.private.json'
 with packetpath.open('xb') as f:f.write(packetb)
 report['privatePacket']=metadata(packetpath,packetb)
 out=Q/'whole-original-core18-r2-data-binding-mechanical-review-r1.json'
 result=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
 with out.open('xb') as f:f.write(result)
 print(json.dumps({'result':metadata(out,result),'operationCounts':[2,15,4,2],'functions':[35,0,4],'protectedFiles':36,'protectedBytes':3757332,'publicBodies':10,'publicBytes':398730,'sourceMaps':302,'methods':18,'allInputBytesUnchanged':True}))
if __name__=='__main__':
 try:main()
 except BaseException:
  diagnostic=traceback.format_exc()
  with (Q/'reviewer-checker-diagnostic-r3.txt').open('x') as f:f.write(diagnostic)
  print(diagnostic);raise
