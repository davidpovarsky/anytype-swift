#!/usr/bin/env python3
"""Independent read-only source verifier; no runtime source or control is executed."""
import ast, copy, datetime, hashlib, json, os, pathlib, re, stat
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1'
E=B/'engine-root-bookmark-r6-integration-source-peer-r1'
OLD=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing'
R=B/'root-bookmark-live-allocation-fix-r1/source-r1'
D=N/'candidate'; O=D/'outer'; OD=OLD/'candidate'; OO=OD/'outer'
seen={}
def sha(b): return hashlib.sha256(b).hexdigest()
def git(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def identity(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(p):
 p=P(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p,str(p)
 raw=p.read_bytes();t=p.lstat();assert identity(s)==identity(t) and len(raw)==s.st_size,str(p)
 info={'path':str(p),'bytes':len(raw),'sha256':sha(raw),'gitBlobSHA':git(raw)}
 if str(p) in seen: assert seen[str(p)][0]==info and seen[str(p)][1]==identity(s),str(p)
 else:seen[str(p)]=(info,identity(s))
 return raw
def meta(p):read(p);return seen[str(P(p))][0]
def bound(m):
 b=read(m['path']);assert len(b)==m['bytes'] and sha(b)==m['sha256'],m['path']
 if 'gitBlobSHA' in m:assert git(b)==m['gitBlobSHA'],m['path']
 return b
def data(p):return json.loads(read(p))
def enc(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def defs(raw):
 text=raw.decode();lines=text.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def repl(raw,before,after,count=None):
 a=before.encode() if isinstance(before,str) else before;b=after.encode() if isinstance(after,str) else after
 n=raw.count(a);assert n>0 and (count is None or n==count),(before,n,count)
 return raw.replace(a,b)
def assign(raw,name):
 tree=ast.parse(raw)
 hits=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(hits)==1,name
 return hits[0]
def val(raw,name):return ast.literal_eval(assign(raw,name).value)
def equal_expected(p,raw):
 actual=read(p);assert actual==raw,str(p)
 return meta(p)
entryraw=read(N/'SOURCE_ENTRY_R6.json')
assert len(entryraw)==17399 and sha(entryraw)=='c8d87fd100faab09e0b932114dd944d3cab297f2f9df88ab5f46ce1689eaf3a3'
fr=read(N/'complete-original-bookmark-candidate-r6-source-freeze-r1.json')
assert len(fr)==542824 and sha(fr)=='2df629724a08d6629b4423df29bc38df31cbbe3ca909f6c54c3d0130580fbd36'
f=json.loads(fr)
assert len(f['protectedBeforeAndAfter'])==44 and len(f['outputs'])==34
for m in f['protectedBeforeAndAfter']+f['outputs']:bound(m)
chains=[]
for chain in f['wholeForwardReverseChains']:
 before=bound(chain['origin']);after=bound(chain['target']);cur=before
 assert sha(before)==chain['beforeSHA256'] and sha(after)==chain['afterSHA256']
 for i,op in enumerate(chain['operations']):
  assert op['index']==i and isinstance(op['offset'],int)
  x=op['before'].encode();y=op['after'].encode();offset=op['offset']
  assert cur[offset:offset+len(x)]==x
  cur=cur[:offset]+y+cur[offset+len(x):]
 assert cur==after
 for op in reversed(chain['operations']):
  x=op['before'].encode();y=op['after'].encode();offset=op['offset']
  assert cur[offset:offset+len(y)]==y
  cur=cur[:offset]+x+cur[offset+len(y):]
 assert cur==before
 chains.append({'origin':meta(chain['origin']['path']),'target':meta(chain['target']['path']),'operations':len(chain['operations']),'wholeForwardAndReverse':True})
assert len(chains)==12
oldauthor=read(OLD/'create-original-bookmark15-candidate-nested-framing-controls-r5-r1.py')
author=read(N/'prepare-original-bookmark-candidate-r6-source-r1.py')
assert sha(oldauthor)=='0cc18c68d2876ea87651c0594ba637c8c3d403a9217386dbe8c416b7e8c639da'
assert defs(oldauthor)==defs(author) and len(defs(author))==9
oldnative=read(OD/'run_original_revision_bookmarks.py')
helper=read(R/'run_original_revision_bookmarks.py')
assert sha(oldnative)=='b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c'
assert sha(helper)=='2564ec02bfe500e8e515beac9a29810071152ff3ab91877c032e0f3c1565c7c2'
oldfn=defs(oldnative);helperfn=defs(helper)
assert set(oldfn)==set(helperfn) and len(oldfn)==36
assert {k for k in oldfn if oldfn[k]!=helperfn[k]}=={'allocated_owned_bytes'}
assert repl(helper,helperfn['allocated_owned_bytes'],oldfn['allocated_owned_bytes'],1)==oldnative
native=repl(helper,'candidate-r5','candidate-r6',3)
expected=[equal_expected(D/'run_original_revision_bookmarks.py',native)]
oldspec=data(OD/'native-spec.json');oldmanifest=data(OD/'inputs/original-component.json')
manifest=copy.deepcopy(oldmanifest)
manifest['nativeCommand']=[x.replace('candidate-r5','candidate-r6') if isinstance(x,str) else x for x in manifest['nativeCommand']]
runners=[x for x in manifest['files'] if x['relative']=='run-final.py'];assert len(runners)==1
oldrunner=next(x for x in oldmanifest['files'] if x['relative']=='run-final.py')
runners[0].update(bytes=len(native),sha256=sha(native),sha=git(native))
assert [x for x in manifest['files'] if x['relative']!='run-final.py']==[x for x in oldmanifest['files'] if x['relative']!='run-final.py']
assert len(manifest['files'])==5 and sum(x['bytes'] for x in manifest['files'])==82759 and oldspec['sourceBytes']==80840
mr=enc(manifest);expected.append(equal_expected(D/'inputs/original-component.json',mr))
for item in manifest['files']:
 body=read(D/'inputs/original-blobs'/item['sha'])
 assert len(body)==item['bytes'] and sha(body)==item['sha256'] and git(body)==item['sha']
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-role-floor-shared18-native-after-bookmark-failure-r1.json'
assert sha(read(role))=='6a41cb0b93087ebe38811588af3291355a02a9a4851e4f2966a908290321b266'
roledata=data(role)
assert roledata['rolesMiB']['engine']['source']==[64,256] and roledata['rolesMiB']['engine']['native']==[0,0]
assert roledata['rolesMiB']['pdf']['combined']==[2720,2304]
spec=copy.deepcopy(oldspec)
for k in ('attempt','control','work'):spec[k]=spec[k].replace('candidate-r5','candidate-r6')
spec.update(controllerSHA256=sha(native),componentManifestSHA256=sha(mr),sourceBytes=82759,currentRoleAuthority=meta(role))
input_rows=[];copied=[]
for row in oldspec['inputs']:
 nr=copy.deepcopy(row);orig=bound(dict(row,path=str(OD/'inputs'/row['path'])))
 if row['path']=='original-component.json':body=mr;nr.update(bytes=len(body),sha256=sha(body))
 elif row['path']=='original-blobs/'+oldrunner['sha']:
  body=native;assert orig==oldnative;nr.update(path='original-blobs/'+git(native),bytes=len(body),sha256=sha(body))
 else:body=orig;copied.append(row['path'])
 equal_expected(D/'inputs'/nr['path'],body);input_rows.append(nr)
assert len(input_rows)==23 and len(copied)==21
spec['inputs']=input_rows
for peer in spec['peers']:
 amounts=roledata['rolesMiB'][peer['label']]['combined'];peer.update(diskBytes=amounts[0]*1024**2,memoryBytes=amounts[1]*1024**2)
sr=enc(spec);expected.extend([equal_expected(D/'native-spec.json',sr),equal_expected(O/'native-spec.json',sr)])
oldsuper=read(OO/'remote_supervisor.py')
sup=repl(oldsuper,'candidate-r5','candidate-r6',3)
sup=repl(sup,oldspec['controllerSHA256'],sha(native),1)
sup=repl(sup,'v["sourceInputBytes"]==80840','v["sourceInputBytes"]==82759',1)
expected.append(equal_expected(O/'remote_supervisor.py',sup))
boot=repl(read(OO/'control_bootstrap.py'),'candidate-r5','candidate-r6')
boot=repl(boot,oldspec['controllerSHA256'],sha(native),1)
closure=repl(read(OO/'read_native_closure.py'),'candidate-r5','candidate-r6')
cancel=repl(read(OO/'cancel_native.py'),'candidate-r5','candidate-r6')
for name,body in [('control_bootstrap.py',boot),('read_native_closure.py',closure),('cancel_native.py',cancel)]:
 expected.append(equal_expected(O/name,body))
oldalloc=data(OO/'root-allocation.template.json')
allocation=copy.deepcopy(oldalloc);allocation['attempt']=allocation['attempt'].replace('candidate-r5','candidate-r6')
allocation.update(controllerSHA256=sha(native),specSHA256=sha(sr),supervisorSHA256=sha(sup))
expected.append(equal_expected(O/'root-allocation.template.json',enc(allocation)))
oldlaunch=data(OO/'launch-spec.template.json')
launch=copy.deepcopy(oldlaunch)
for k in ('attempt','control','workspace'):launch[k]=launch[k].replace('candidate-r5','candidate-r6')
launch['allocationGCPPath']=str(O/'root-allocation.json')
for label in ('controller','outer'):launch['reviewInputs'][label]['path']=launch['reviewInputs'][label]['path'].replace(str(OLD),str(N))
launch['reviewInputs']['current-held-peer-envelopes']={'path':str(role),'sha256':sha(read(role))}
review_origins=[
 ('original-candidate-r5-failure',B/'root-bookmark-r5-candidate-failure-independent-review-r1/root-complete-original-candidate15-r5-failure-disposition-r1.json','bf950df18e916a6d7fc742649c6b0bc1fcf9536ea8a8f5a38cfbfc05476f82b5'),
 ('original-allocation-helper-source-peer',B/'engine-original-bookmark-live-allocation-source-peer-r1/independent-original-allocation-source-review-r1.json','8ae5b63da3fbc1928a5ae3310e042980f8858f6951005dbb63e303c81f72ab0c'),
 ('original-allocation-helper-filesystem-controls',R/'original-allocation-filesystem-controls-r1.json','701b4e3dd38131a0c6ba98d6a2a9750f06e0a4a15287f21ed2423286575f64fa'),
 ('original-allocation-helper-peer-public-readback',R/'independent-peer-public-readback-r1.json','30fbb6a2ea52bfb7489a517336ad03f73a539fc80de8a1365a9051f9710f2743')]
for label,p,digest in review_origins:
 assert sha(read(p))==digest;launch['reviewInputs'][label]={'path':str(p),'sha256':digest}
launch.update(controllerSHA256=sha(native),nativeSpecSHA256=sha(sr),supervisorSHA256=sha(sup),bootstrapSHA256=sha(boot),cancelReaderSHA256=sha(cancel),closureReaderSHA256=sha(closure))
oldlauncher=read(OO/'gcp_launcher.template.py')
launcher=repl(oldlauncher,'candidate-r5','candidate-r6')
launcher=repl(launcher,str(OLD),str(N))
launcher=repl(launcher,str(OLD.relative_to(B)),str(N.relative_to(B)))
mapping=[
 (oldspec['controllerSHA256'],sha(native)),(sha(read(OD/'native-spec.json')),sha(sr)),(sha(oldsuper),sha(sup)),
 (sha(read(OO/'control_bootstrap.py')),sha(boot)),(sha(read(OO/'read_native_closure.py')),sha(closure)),(sha(read(OO/'cancel_native.py')),sha(cancel)),
 (oldspec['currentRoleAuthority']['path'],str(role)),(oldspec['currentRoleAuthority']['sha256'],sha(read(role)))]
for a,b in mapping:launcher=repl(launcher,a,b)
reviewsnode=assign(launcher,'expected_reviews')
before_literal=ast.get_source_segment(launcher.decode(),reviewsnode.value).encode()
after_literal=json.dumps(launch['reviewInputs'],sort_keys=True,separators=(',',':')).encode()
launcher=repl(launcher,before_literal,after_literal,1)
launch['launcherSHA256']=sha(launcher)
expected.extend([equal_expected(O/'gcp_launcher.template.py',launcher),equal_expected(O/'launch-spec.template.json',enc(launch))])
route=read(OO/'existing-ubuntu-mac1-route-r3.json');expected.append(equal_expected(O/'existing-ubuntu-mac1-route-r3.json',route))
assert launch['routeBindingSHA256']==sha(route)=='5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4'
for k,v in {'CONTROLLER_SHA':sha(native),'NATIVE_SPEC_SHA':sha(sr),'SUPERVISOR_SHA':sha(sup),'BOOTSTRAP_SHA':sha(boot),'CANCEL_SHA':sha(cancel),'SNAPSHOT_SHA':sha(closure)}.items():assert val(launcher,k)==v,k
assert val(launcher,'expected_reviews')==launch['reviewInputs']
groups=[]
for label,oldbody,newbody,changed,count in [
 ('native',oldnative,native,{'allocated_owned_bytes','validate_controls'},36),
 ('supervisor',oldsuper,sup,{'reconcile'},12),('bootstrap',read(OO/'control_bootstrap.py'),boot,set(),5),
 ('closure',read(OO/'read_native_closure.py'),closure,set(),5),('cancel',read(OO/'cancel_native.py'),cancel,set(),0),
 ('launcher',oldlauncher,launcher,set(),18)]:
 a=defs(oldbody);b=defs(newbody);assert set(a)==set(b) and len(a)==count
 actual={k for k in a if a[k]!=b[k]};assert actual==changed,(label,actual)
 groups.append({'group':label,'functions':count,'changedOnly':sorted(actual),'functionsFullByteSHA256':{k:{'before':sha(a[k]),'after':sha(b[k])} for k in a}})
assert defs(native)['allocated_owned_bytes']==helperfn['allocated_owned_bytes']
assert repl(defs(native)['validate_controls'],'candidate-r6','candidate-r5')==oldfn['validate_controls']
assert repl(defs(sup)['reconcile'],'v["sourceInputBytes"]==82759','v["sourceInputBytes"]==80840',1)==defs(oldsuper)['reconcile']
fixture=read(D/'inputs/original-blobs/7ce35aa213127bb63140ec07abf4f09b7a1fe517')
methods=re.findall(r'\bfunc\s+(test[A-Za-z0-9_]+)\s*\(',fixture.decode())
assert len(methods)==15 and methods==f['fixtureMethods'] and sha(fixture)=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
assert spec['methods']==manifest['methods']==allocation['methods']==15
assert spec['timeoutsSeconds']=={'cleanup':120,'native':180,'work':900}
assert spec['sourceDiskBytes']==launch['sourceDiskBytes']==64*1024**2
assert spec['sourceMemoryBytes']==launch['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==launch['nativeDiskBytes']==allocation['nativeDiskBytes']==2560*1024**2
assert spec['nativeMemoryBytes']==launch['nativeMemoryBytes']==allocation['nativeMemoryBytes']==2048*1024**2
assert manifest['nativeDeadlineSeconds']==180 and manifest['nativeCommand']==f['nativeCommand']
assert spec['sourceOnlyNativeAuthorized'] is False and spec['native']=='NOT_RUN' and spec['wholeAppAcceptance'] is False
assert allocation['authorized'] is False
assert allocation['candidateAuthorized'] is True and launch['candidateAuthorized'] is True
assert allocation['rootAuthorizationReference']==launch['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
assert launch['allocationSHA256']=='UNBOUND_ROOT_ALLOCATION_SHA256'
assert len(launch['reviewInputs'])==10 and launch['reviewInputs']['controller']['sha256']=='UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256'
assert launch['reviewInputs']['outer']['sha256']=='UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256'
assert launch['agent_id']==allocation['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert launch['run']==allocation['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert spec['baselineDisposition']==oldspec['baselineDisposition']==allocation['baselineDisposition']
assert spec['source']==oldspec['source']=='fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4'
for k,v in launch['reviewInputs'].items():
 if not v['sha256'].startswith('UNBOUND_'):assert sha(read(v['path']))==v['sha256'],k
for p in [O/'root-allocation.json',O/'launch-spec.json']:
 assert not os.path.lexists(p),str(p)
for m in f['privateInputs']:assert str(m['path']).startswith(str(D/'inputs/canonical-phase-proof-inputs')+'/')
assert len(f['privateInputs'])==3 and sum(m['bytes'] for m in f['privateInputs'])==48810
assert f['supervisorMemoryLimitBytes']==24*1024**2
assert b'MIB = 1024**2' in sup and b'"memoryBytes":24*MIB' in sup and b'if r["wrapperKernelMaxRSSBytes"]>24*MIB:' in sup
# Stable full reread of all source/evidence inputs; no runtime source is imported or executed.
for path,(m,oldid) in list(seen.items()):
 body=read(path);assert sha(body)==m['sha256'] and identity(P(path).lstat())==oldid
report={'schema':'engine-independent-original-bookmark-r6-source-mechanical-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewerAgent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','reviewerRun':'chat-3c33b21eeb3f4aae90058dc1f3074308',
 'status':'PASS_SOURCE_ONLY','entry':meta(N/'SOURCE_ENTRY_R6.json'),'freeze':meta(N/'complete-original-bookmark-candidate-r6-source-freeze-r1.json'),
 'completeStableBodyReads':len(seen),'completeStableBytes':sum(m['bytes'] for m,_ in seen.values()),
 'fullBodies':[m for m,_ in seen.values()],'protectedOriginals':44,'outputs':34,'wholeChains':chains,'independentlyExpectedBodies':expected,
 'unchangedOriginalCopiedInputs':copied,'functionGroups':groups,'nineOriginalAuthorHelpersByteExact':True,
 'exactReviewedHelper':meta(R/'run_original_revision_bookmarks.py'),'componentFiles':5,'componentBytes':82759,'originalComponentBytes':80840,'deltaBytes':1919,
 'fixtureMethods':methods,'fixtureSHA256':sha(fixture),'sourceOnlyMarkersPreserved':True,'candidateAuthorizedIsInertProfileMarker':True,
 'allActualAuthorityPathsAbsent':True,'retainedRuntimeOperator':allocation['agent_id'],'reviewInputCount':10,'reviewInputs':launch['reviewInputs'],
 'currentRole':meta(role),'currentPeers':spec['peers'],'originalSupervisorLimitBytes':24*1024**2,
 'nativeControlInvocations':0,'nativeOrMacActions':0,'retained22ControlsReexecuted':False,
 'privateCanonicalInputsNotIncluded':{'count':3,'bytes':48810},'actionableSourceDefects':[],
 'limitations':['Source-only integration; current controller/outer reviews and real grant/allocation remain unbound.',
 'Current PDF held quantities are historical as of 6a41; future dispatch must bind actual current roles after closure disposition.',
 'No fresh Native, whole-supervisor result, archive/live tree reread, or resource/ownership release is established.',
 'The scoped live helper uses original registered/unreaped child lifecycle and exact private scratch subtree; immutable/protected and closed scans remain strict.']}
out=E/'whole-original-bookmark-r6-source-mechanical-review-r2.json'
with out.open('xb') as w:w.write(enc(report))
print(json.dumps({'proof':{'path':str(out),'bytes':out.stat().st_size,'sha256':sha(out.read_bytes())},'stableFullBodies':len(seen),'stableBytes':report['completeStableBytes'],'chains':len(chains),'groups':[{k:v for k,v in g.items() if k!='functionsFullByteSHA256'} for g in groups],'status':report['status']}))
