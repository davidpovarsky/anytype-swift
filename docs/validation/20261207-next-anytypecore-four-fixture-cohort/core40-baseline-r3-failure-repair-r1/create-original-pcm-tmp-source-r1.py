from pathlib import Path
import os,json,hashlib,stat,ast,datetime,difflib
R=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/core40-baseline-r3-failure-repair-r1')
OLD=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/core40-resolver-module-lock-fix-root-r1')
A=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim')
D=A/'native-outer-r4-current-pdf-identity/baseline'
C=A/'native-controller-r3-current-pdf-identity/baseline/run_original_anytypecore_cohort.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h=None):
 s=p.lstat();assert stat.S_ISREG(s.st_mode)and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if h is not None:assert sha(b)==h,(str(p),sha(b),h)
 return b
def info(p,b):return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def funcs(b):
 lines=b.decode().splitlines(keepends=True);tree=ast.parse(b)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode()for n in tree.body if isinstance(n,ast.FunctionDef)}
grant=read(R/'root-original-sampler-race-source-grant-r1.json','c17d1455d9a404b2a4703cb24074fae602924efd91cabc79c9197dbaef21d813')
g=json.loads(grant);assert g['sourceAuthorized']and not g['MacActionsAuthorized']and not g['nativeAuthorized']
assert g['owner_agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
original=read(OLD/'allocated_owned_bytes.module-lock-r2.py','81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb')
full=read(C,'6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5')
assert funcs(full)['allocated_owned_bytes']==original and full.count(original)==1
ops=[
('    module_cache = WORK/"cache/swift-modules"\n','    module_cache = WORK/"cache/swift-modules"\n    derived_module_cache = WORK/"cache/derived-data/ModuleCache.noindex"\n'),
('                        native_intermediate = native is not None and p.is_relative_to(volatile)\n',
'''                        # The actual native build may rename only this generated
                        # two-level PCM temporary leaf. Permanent PCM content and
                        # resolver/other phases retain their original strictness.
                        native_pcm_tmp = (native is not None
                            and p.is_relative_to(derived_module_cache)
                            and len(p.relative_to(derived_module_cache).parts)==2
                            and re.fullmatch(r"[A-Z0-9]{1,64}",p.parent.name) is not None
                            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,223}\\.pcm\\.tmp",p.name) is not None)
                        native_intermediate = native is not None and p.is_relative_to(volatile)
'''),
('                                or not (native_intermediate or module_lock)):\n','                                or not (native_intermediate or module_lock or native_pcm_tmp)):\n'),
('                               "generatedScope":"swift-module-lock" if module_lock else "build-intermediate"}\n',
'''                               "generatedScope":("derived-module-pcm-temporary" if native_pcm_tmp
                                                 else "swift-module-lock" if module_lock else "build-intermediate")}
'''),
('                        assert st.st_uid==501 and (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode))\n','                        assert st.st_uid==501 and (stat.S_ISREG(st.st_mode) or (not native_pcm_tmp and stat.S_ISLNK(st.st_mode)))\n')]
child=original;steps=[]
for old,new in ops:
 x=old.encode();y=new.encode();assert child.count(x)==1,(old,child.count(x))
 before=child;at=child.index(x);child=child[:at]+y+child[at+len(x):]
 steps.append({'offset':at,'before':old,'after':new,'oldBytes':len(x),'newBytes':len(y),'beforeSHA256':sha(before),'afterSHA256':sha(child)})
restored=child
for op in reversed(steps):
 at=op['offset'];y=op['after'].encode();x=op['before'].encode();assert restored[at:at+len(y)]==y
 restored=restored[:at]+x+restored[at+len(y):];assert sha(restored)==op['beforeSHA256']
assert restored==original
at=full.index(original);prototype=full[:at]+child+full[at+len(original):]
assert prototype[:at]==full[:at]and prototype[at+len(child):]==full[at+len(original):]
assert prototype[:at]+original+prototype[at+len(child):]==full
oldf=funcs(full);newf=funcs(prototype);assert set(oldf)==set(newf)and len(oldf)==43
assert funcs(child)['allocated_owned_bytes']==child
unchanged={k:sha(v)for k,v in oldf.items()if k!='allocated_owned_bytes'}
assert len(unchanged)==42 and all(newf[k]==oldf[k]for k in unchanged)
protected=json.loads(read(D/'actual-payload-double-read-r3.json','87c019293b68cc9f1339829cd7a92e59be613fe428779e11cbe80ffa92da8e1e'))['frozenProtectedBeforeAfter']
assert len(protected)==227
for row in protected:
 b=read(Path(row['path']),row['sha256']);assert len(b)==row['bytes']
for name in ('create-original-pcm-tmp-source-r1.py','allocated_owned_bytes.pcm-tmp-r1.py','baseline-controller-source-only-prototype-r1.py','single-function-pcm-tmp-r1.diff','source-proposal-and-whole-inverse-r1.json'):
 assert not os.path.lexists(R/name),name
def put(name,b):
 p=R/name
 with p.open('xb')as f:f.write(b)
 assert read(p)==b
 return info(p,b)
written=[]
written.append(put('create-original-pcm-tmp-source-r1.py',Path(__file__).read_bytes()))
written.append(put('allocated_owned_bytes.pcm-tmp-r1.py',child))
written.append(put('baseline-controller-source-only-prototype-r1.py',prototype))
diff=''.join(difflib.unified_diff(original.decode().splitlines(keepends=True),child.decode().splitlines(keepends=True),fromfile='original-81807-allocated_owned_bytes',tofile='pcm-tmp-original-native40-only')).encode()
written.append(put('single-function-pcm-tmp-r1.diff',diff))
for row in protected:
 b=read(Path(row['path']),row['sha256']);assert len(b)==row['bytes']
o={'schema':'pinkha.core40.original-native-pcm-temporary-source/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'FROZEN_SOURCE_ONLY_BOUNDARY_PROBES_PENDING','sourceAgent':g['owner_agent_id'],'sourceRun':g['owner_run'],'sourceGrant':info(R/'root-original-sampler-race-source-grant-r1.json',grant),'actualNativeFailureJob':'job_b33cbbcdaf89','actualFailureReceipt':{'path':str(A/'baseline-r3-actual-failure-observation-r1/original-receipt.json'),'bytes':68207,'sha256':'24054e768c32babf932f13d96c15b8a5bf4fb57e38b914040fd8917a7141f9b6'},'actualCauseBoundary':'Current native40 .pcm.tmp ENOENT path is outside old swift-modules .pcm.lock and Build/Intermediates scopes; complete original raw traceback remains pending, so no underlying compiler/test failure is inferred.','originalFunction':info(OLD/'allocated_owned_bytes.module-lock-r2.py',original),'originalController':info(C,full),'files':written,'wholeFunctionForwardReverseEqual':True,'literalChanges':steps,'wholeControllerInverse':{'offset':at,'oldBytes':len(original),'newBytes':len(child),'parentSHA256':sha(full),'childSHA256':sha(prototype),'oldFunctionSHA256':sha(original),'newFunctionSHA256':sha(child),'prefixSuffixUnchanged':True,'completeRoundTrip':True},'unchanged42Functions':unchanged,'all227ProtectedUnchanged':True,'nativeInvocations':0,'MacActions':0,'runtimeAcceptance':False,'actualCases':None,'nativeGrant':'UNBOUND','newScope':'Only original-native40 retained sole live Popen; owned derived-data/ModuleCache.noindex/<uppercase alnum key>/<bounded module name>.pcm.tmp ENOENT, enumerated file only, exact owner record and ordinary UID501 ancestors. Regular owned revival only for the new temporary scope.','preservedBounds':{'maxSweeps':2,'nodeBound':150000,'raceEvidenceBound':256,'allocatedByteAccounting':'st_blocks*512 and largest of observed sweeps unchanged','logicalAndOtherCapacityGuards':'All42 other functions and every existing guard unchanged; original allocated sampler had no logical-byte counter and none is removed or replaced.','finalizing':'strict','unknownOrMultipleChild':'strict','permanentPCM':'strict','sourceControlInputs':'strict','permissionErrors':'strict'},'originalProductSources':{'baseline':'b766e38a3f84b359d59e992eb513fbce54ee0e54','candidate':'0af837576d9632f208adab56ce87892be64113cc','sourceFiles':72,'methods':40,'pins':3,'dependencyEntries':1028,'modified':False},'futureNativeBoundary':'This prototype retains old consumed control literals solely to prove a one-function inverse. It is never a dispatch input. Any future attempt requires separately allocated fresh namespaces/current reviews/grant and complete actual prior custody.'}
written.append(put('source-proposal-and-whole-inverse-r1.json',(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()))
print(json.dumps({'files':written,'all42OtherFunctionsExact':True,'all227ProtectedUnchanged':True,'functionBytes':len(child),'functionSHA256':sha(child),'NativeInvocations':0,'MacActions':0},ensure_ascii=False))
