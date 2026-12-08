from pathlib import Path
import ast,json,hashlib,datetime,os,stat,sys,re
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
C=A/'baseline-r3-independent-custody-r1';Q=A/'baseline-r1-independent-custody-r1';P=A/'baseline-r3-actual-failure-observation-r1'
N=A/'native-controller-r3-current-pdf-identity';O=A/'native-outer-r4-current-pdf-identity';D=O/'baseline';R=B/'core40-baseline-r3-failure-repair-r1'
agent='agent-e5f3e53795564c35a8d9e0db3f7368b4';run='chat-3c33b21eeb3f4aae90058dc1f3074308'
def sha(b):return hashlib.sha256(b).hexdigest()
def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b
def row(p,b=None):
 p=Path(p);b=rd(p) if b is None else b
 return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def wr(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return row(p,b)
def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def funcs(t):
 ls=t.splitlines(keepends=True)
 return {x.name:''.join(ls[x.lineno-1:x.end_lineno]) for x in ast.parse(t).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
grant=R/'root-original-r4-source-continuation-r1.json';rd(grant,'627484eb2f2202bc2a7015ebb0ad8a0dac784a7b598b01b5695dcae94188b9d9')
assert not os.path.lexists(C)
matches=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(C).encode() in b:matches.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not matches
r=json.loads(rd(P/'raw/phase/receipt.json','206085bc4e8fdabd9b278c9eac3d3b58488fd93ac0d2e4c66ae8bf7efc141dc8'))
s=json.loads(rd(P/'raw/control/core40-baseline-r3-20261208-supervisor.json'))
recon=json.loads(rd(P/'complete-raw-reconstruction-r3.json','adb3181e2ff88e1ec42db64a333bb366e136f0f6344092322dcfeb35f7da7c22'))
m=json.loads(rd(P/'raw/phase/complete-manifest.json','67e83e61db7c3a74bab08009a00a2a17ca05fe860202e9a9c575689bddf75602'))
assert r['resolveExit']==0 and r['nativeDispatched'] is True and r['nativeExit']==-15 and r['tests_run'] is None and 'actualCases' not in r
assert len(r['commands'])==len(r['actualChildClosure'])==49
expected={}
for item in recon['files']:
 b=rd(item['gcpPath'],item['sha256']);assert len(b)==item['bytes'];expected[item['path']]=item['sha256']
oldmac='/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3'
extras={'run_original_anytypecore_cohort.py':N/'baseline/run_original_anytypecore_cohort.py','native-spec.json':D/'native-spec.execution-bound.json','remote_supervisor.py':D/'remote_supervisor.py','root-allocation.json':D/'root-allocation.json'}
for name,p in extras.items():expected[oldmac+'/'+name]=sha(rd(p))
assert len(expected)==119
cfg={'allocation':r['allocationSHA256'],'archive':r['completeCustody'],'controller':r['controllerSHA256'],'expected':expected,'readerPID':95090,'source':r['source'],'spec':r['specSHA256'],'labels':[x['label'] for x in r['commands']],'processPIDs':[s['wrapperPID'],r['controller_pid']]+[x['pid'] for x in r['commands']]}
assert cfg['processPIDs'][:2]==[75068,75075] and cfg['processPIDs'][-1]==75293
protected=[row(p) for root in (N,O,Q) for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
old=rd(Q/'read-current-originals-r1.py','98fe171c892416db603dc74ba46dc55795ccf9e88afd299ff5f08f537a9911ed').decode();t=old;ops=[]
def rep(a,b,n=1):
 global t
 assert t.count(a)==n,(a[:200],t.count(a),n)
 positions=[m.start() for m in re.finditer(re.escape(a),t)];before=sha(t.encode());t=t.replace(a,b);ops.append({'old':a,'new':b,'count':n,'oldPositions':positions,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(positions)],'beforeSHA256':before,'afterSHA256':sha(t.encode())})
line=next(x for x in t.splitlines() if x.startswith('CFG=json.loads('))
rep(line,'CFG=json.loads('+repr(json.dumps(cfg,separators=(',',':'),sort_keys=True))+')')
rep('baseline-r1','baseline-r3',5)
rep('core40-baseline-r3-20261207','core40-baseline-r3-20261208',2)
rep('agent-3f0aa566e5f5467cb3a39b8f30884658',agent)
rep('actual ended resolve-only failure','actual ended native-command sampler failure')
rep('r["resolveExit"]==-15','r["resolveExit"]==0')
rep('r["nativeDispatched"] is False and r.get("nativeExit") is None','r["nativeDispatched"] is True and r.get("nativeExit")==-15')
rep('r["tests_run"]==0','r["tests_run"] is None')
rep('cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm.lock','cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp')
rep('==15993','==75075',2);rep('==15981','==75068',2)
rep('labels=["read-"+str(i) for i in range(1,7)]+["original-xcode-help","original-resolve"]','labels=CFG["labels"]')
rep('len(r["actualChildClosure"])==8','len(r["actualChildClosure"])==49')
rep('pairs=[("actual-supervisor",15981,15981),("actual-controller",15993,15993)]','pairs=[("actual-supervisor",75068,75068),("actual-controller",75075,75075)]')
rep('assert [x[1] for x in pairs]==[15981,15993,15994,15995,15996,15997,15998,15999,16000,16001]','assert [x[1] for x in pairs]==CFG["processPIDs"]')
rep('resolve=r["commands"][-1]\nassert resolve["interruption"]==r["error"] and resolve["cleanup"]["signals"]==[15]\nassert resolve["cleanup"]["exit"]==resolve["exit"]==-15','native=r["commands"][-1]\nassert native["interruption"]==r["error"] and native["cleanup"]["signals"]==[15]\nassert native["cleanup"]["exit"]==native["exit"]==-15')
rep('=="original-resolve"','=="original-native40"')
rep('len(observations)==11','len(observations)==52')
rep('manifest["members"]==365','manifest["members"]==8688')
rep('manifest["nativeDispatched"] is False and manifest["nativeExit"] is None','manifest["nativeDispatched"] is True and manifest["nativeExit"]==-15')
rep('{"original-source":107,"original-private-cache":216,"frozen-controls":17,"raw-evidence":25}','{"original-source":110,"original-private-cache":8444,"frozen-controls":17,"raw-evidence":117}')
rep('len(rows)==365','len(rows)==8688')
rep('archive.stat().st_size==199590132','archive.stat().st_size==527172372')
rep('total==250726354','total==40363097723')
rep('"actualResolveExit":-15,"actualNativeDispatched":False,"actualNativeExit":None','"actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":-15')
rep('"actualTests":0','"actualTests":None')
rep('all365MembersIndependentlyReadAndMatched','all8688MembersIndependentlyReadAndMatched')
rep('all365ManifestNodesCurrentlyExact','all8688ManifestNodesCurrentlyExact')
rep('len(payload.encode())<=16*MIB','len(payload.encode())<=32*MIB')
reader=t
assert funcs(reader)==funcs(old),'All original 9 reader helpers must stay byte-exact'
ast.parse(reader);back=reader
for op in reversed(ops):
 assert sha(back.encode())==op['afterSHA256']
 for position in reversed(op['newPositions']):
  assert back[position:position+len(op['new'])]==op['new']
  back=back[:position]+op['old']+back[position+len(op['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==old
readerops=ops
oldlaunch=rd(Q/'launch-current-originals-r1.py','49a6decd31c9d8772182b6ba61e1582027298a9cf039c8fc8679bc96663dadce').decode();t=oldlaunch;ops=[]
rep(str(Q),str(C))
rep('98fe171c892416db603dc74ba46dc55795ccf9e88afd299ff5f08f537a9911ed',sha(reader.encode()))
rep('22051edfb3df11ca3ff988f7b3693239f193f0e6fd96681fca7ae2d14ac9b5bf','UNBOUND_SEPARATE_ROOT_INDEPENDENT_R3_CUSTODY_READ_GRANT')
rep('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-one-original-baseline-native-grant-r1.json',str(C/'root-one-original-r3-custody-read-grant-r1.json'))
rep('<exact-core40-ended-resolve-custody-read>','<exact-core40-ended-r3-native-custody-read>')
rep('<=16*1024**2','<=32*1024**2')
rep('all365MembersIndependentlyReadAndMatched','all8688MembersIndependentlyReadAndMatched',2)
rep('all365ManifestNodesCurrentlyExact','all8688ManifestNodesCurrentlyExact',2)
rep('385e43580355b29fe7bb41f10cb509b00a51db322edb0dd9c750d28606c98b02','e8677fe5822f0619ad06b05118d6bb635c1a4cd7ba8acaa303286152d1fa8c68')
rep('==199590132','==527172372');rep('==365','==8688');rep('==250726354','==40363097723')
rep('len(v["observations"])==11','len(v["observations"])==52')
rep('len(v["originalBindings"])==34','len(v["originalBindings"])==119')
rep('v["actualResolveExit"]==-15 and v["actualNativeExit"] is None and v["actualTests"]==0','v["actualResolveExit"]==0 and v["actualNativeExit"]==-15 and v["actualTests"] is None')
rep('v["actualNativeDispatched"] is False','v["actualNativeDispatched"] is True')
rep('d250f092242db8d669dd39bee86371eb6acb712b1774f8857f882e9b1ee87cd5',r['controllerSHA256'])
rep('4e0faec469c9e3b19f2fa70d8119a7dcde9faf57819b0a316cb576d4763544eb',r['specSHA256'])
rep('observationCount=11,originalSourceCount=72,originalBindingsCount=34','observationCount=52,originalSourceCount=72,originalBindingsCount=119')
launcher=t;assert funcs(launcher)==funcs(oldlaunch);ast.parse(launcher);back=launcher
for op in reversed(ops):
 assert sha(back.encode())==op['afterSHA256']
 for position in reversed(op['newPositions']):
  assert back[position:position+len(op['new'])]==op['new']
  back=back[:position]+op['old']+back[position+len(op['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==oldlaunch
assert len(reader.encode())*4//3+1000<=96*1024
rawpred=sum(x['size'] for x in m['trees']['raw-evidence'].values() if x['type']=='file')+sum((P/'raw/phase'/n).stat().st_size for n in ('receipt.json','complete-manifest.json','seal-readback.json'))+722766+sum(Path(x).stat().st_size for x in extras.values())+sum(x['bytes'] for x in recon['files'] if x['path'].startswith('/Users/m1/.local/state/') or x['path'].endswith('/.anytypecore-cohort40-owner.json') or x['path']==oldmac+'/'+r['attempt']+'-supervisor.json')
assert rawpred==12415759 and rawpred<12*1024**2
C.mkdir(mode=0o700)
sources=[wr(C/'read-current-originals-r1.py',reader.encode()),wr(C/'launch-current-originals-r1.template.py',launcher.encode())]
proof={'schema':'pinkha.core40.actual-r3-original-custody-source-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceGrant':row(grant),'agent':agent,'run':run,'sourceOnly':True,'NativeActions':0,'MacActions':0,'originals':[row(Q/'read-current-originals-r1.py'),row(Q/'launch-current-originals-r1.py')],'outputs':sources,'forwardReverseExact':True,'readerOperations':readerops,'launcherOperations':ops,'readerFunctionHashes':{k:sha(v.encode()) for k,v in funcs(reader).items()},'launcherFunctionHashes':{k:sha(v.encode()) for k,v in funcs(launcher).items()},'protected':protected,'actualBindings':cfg,'bindingSourceRawReconstruction':row(P/'complete-raw-reconstruction-r3.json'),'rawBytesPredictedFromOriginalManifestAndFullCurrentRecords':rawpred,'rawBoundBytes':12*1024**2,'perFileBoundBytes':8*1024**2,'outputBoundBytes':32*1024**2,'priorOutputBoundBytes':16*1024**2,'outputBoundRationale':'Actual base64 alone is 16554348 bytes; original complete current control and four-root inventory arrays add several MiB. No raw per-file/total, RSS, deadline or node-bound relaxation.','remoteSourceArgumentMaximumBytes':len(reader.encode())*4//3+1000,'remoteSourceArgumentBoundBytes':96*1024,'deadlinesSeconds':[450,480,510,540],'memoryBoundBytes':232*1024**2,'gcpBudgetsBytes':[64*1024**2,256*1024**2],'archiveRead':{'streamAllMembers':True,'extract':False,'copyToGCP':False,'expected':r['completeCustody']},'knownCurrentProcessIdentities':52,'originalProcessIdentityCount':51,'priorRawReaderPID':95090,'locks':3,'originalInputCount':15,'originalInputBytes':722766,'originalSourceCount':72,'originalSourceBytes':188829,'metadataBoundary':'Original producer POSIX/PAX metadata comparison unchanged, including only the original raw-evidence root historical mtime exception. Raw native_xattrs helper remains byte-exact but is not invoked by this original reader: no independent xattr or sparse-restoration qualification is claimed.','sourcePoliciesAndCurrentPeerHolds':'Unchanged; no Native execution, cache reuse, deletion or resource release.','actualRootReadGrant':'UNBOUND','newObserverClosure':'Reader starts no children and original local SSH reaper/absences retained; own future PID is not treated as an infinite reader-of-reader gate.'}
for x in protected:assert row(x['path'])==x,x['path']
p=wr(C/'whole-source-inverse-r1.json',js(proof))
proposal={k:proof[k] for k in ('schema','atUTC','sourceGrant','agent','run','sourceOnly','NativeActions','MacActions','outputs','rawBytesPredictedFromOriginalManifestAndFullCurrentRecords','rawBoundBytes','perFileBoundBytes','outputBoundBytes','priorOutputBoundBytes','outputBoundRationale','remoteSourceArgumentMaximumBytes','remoteSourceArgumentBoundBytes','deadlinesSeconds','memoryBoundBytes','gcpBudgetsBytes','archiveRead','knownCurrentProcessIdentities','originalProcessIdentityCount','priorRawReaderPID','locks','originalInputCount','originalInputBytes','originalSourceCount','originalSourceBytes','metadataBoundary','sourcePoliciesAndCurrentPeerHolds','actualRootReadGrant','newObserverClosure')}
proposal.update(inverse=p,protectedCount=len(protected),readerHelpersUnchanged=len(funcs(reader)),launcherHelpersUnchanged=len(funcs(launcher)))
z=wr(C/'source-proposal-r1.json',js(proposal))
print(json.dumps({'sources':sources,'inverse':p,'proposal':z,'readerOperations':len(readerops),'launcherOperations':len(ops),'readerHelpers':len(funcs(reader)),'launcherHelpers':len(funcs(launcher)),'protected':len(protected),'rawPredicted':rawpred,'remoteSourceMax':len(reader.encode())*4//3+1000}))
