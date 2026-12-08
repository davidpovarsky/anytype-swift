#!/usr/bin/env python3
"""Original indexed authoring mechanism; source role data only, no runtime import."""
import ast,datetime,hashlib,json,os,re,stat
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()


def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b


def info(p,b=None):
 p=Path(p);b=rd(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b)}


def write(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return info(p,b)


def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()


def funcs(t):
 lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}


def inverse(old,new,changes):
 now=new
 for op in reversed(changes):
  assert sha(now.encode())==op['afterSHA256']
  for p in reversed(op['newPositions']):
   assert now[p:p+len(op['new'])]==op['new']
   now=now[:p]+op['old']+now[p+len(op['new']):]
  assert sha(now.encode())==op['beforeSHA256']
 assert now==old


def replace(t,a,b,changes,expected=None):
 n=t.count(a);assert n>0 and (expected is None or n==expected),(a[:100],n,expected)
 ps=[m.start() for m in re.finditer(re.escape(a),t)];out=t.replace(a,b)
 changes.append({'old':a,'new':b,'count':n,'oldPositions':ps,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(ps)],'beforeSHA256':sha(t.encode()),'afterSHA256':sha(out.encode())})
 return out


def derivative(src,dst,maps,allowed_functions=()):
 old=rd(src).decode();new=old;steps=[]
 for a,b,count in maps:new=replace(new,a,b,steps,count)
 inverse(old,new,steps)
 if str(src).endswith('.py'):
  fo=funcs(old);fn=funcs(new);assert set(fo)==set(fn)
  changed=[k for k in fo if fo[k]!=fn[k]];assert set(changed)<=set(allowed_functions),(str(src),changed)
  functionProof.append({'original':str(src),'successor':str(dst),'changedFunctions':changed,'unchangedFunctionHashes':{k:sha(v.encode()) for k,v in fo.items() if k not in changed},'unchangedCount':len(fo)-len(changed),'functionCount':len(fo)})
  ast.parse(new)
 planned[Path(dst)]=new.encode();chains.append({'original':info(src),'output':info(dst,new.encode()),'operations':steps,'fullInverseExact':True})
 return new



B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim"
N=A/"native-controller-r7-supervisor-memory-lifetime"
O=A/"native-outer-r8-supervisor-memory-lifetime"
P=O/"candidate"
M=A/"supervisor-receipt-memory-source-r1"
ROLE=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-heading-r6-r1.json"
AUTH=O/"current-role-source-binding-authority-r1.json"
ROLE_SHA="c7b717495d780ed1360fb0db692d3ec5714fd9027eefba3ccb8a3e713df505bb"
MEMORY_SHA="355d0362498158d654162ae506bd79ea72d51122d918476ccbd48b83386ab761"
planned={};chains=[];functionProof=[]
freeze=json.loads(rd(N/"complete-original-candidate-r6-source-freeze-r1.json","078804fbe190c2a77621d9dbd8ded48a922e5e8c761594466706da2252f49857"))
protected={x["path"]:x for x in freeze["protectedOriginals"]+freeze["outputs"]}
for path in (N/"complete-original-candidate-r6-source-freeze-r1.json",N/"SOURCE_PROPOSAL.json",M/"root-complete-original-memory-source-review-r1.json",ROLE,AUTH):
 protected[str(path)]=info(path)
for row in protected.values():assert info(row["path"])==row
role=json.loads(rd(ROLE,ROLE_SHA));assert len(rd(ROLE))==2477
assert role["sourceRolesMiB"]=={"atomic":[160,256],"engine":[64,256],"research":[64,256],"root":[256,256]}
assert role["nativeAllocations"]==[] and role["ownershipReleased"] is role["physicalDeletionAuthorized"] is False
memory=json.loads(rd(M/"root-complete-original-memory-source-review-r1.json",MEMORY_SHA))
assert memory["mac24MiBAccepted"] is False and memory["macPeakAfterChange"] is None
assert memory["tracedBytesSaved"]==4403495 and memory["unchangedMacLimitBytes"]==24*1024**2
assert (memory["sourceChangesByRoot"],memory["nativeActions"])==(0,0)
for path in (P/"native-spec.execution-bound.json",P/"gcp_launcher.execution-bound.py",P/"root-allocation.json",P/"launch-spec.json",B/"anytypecore-cohort40-native-execution/core40-candidate-r6-20261208"):
 assert not os.path.lexists(path),str(path)
oldnative=json.loads(rd(P/"native-spec.json","27be5ade0cdfd6014f5cee58be9d14ed52c06efa0f0efb100a7f541eef190cbc"))
native=json.loads(rd(P/"native-spec.json"))
roles={x["agent"]:x for x in role["roles"]}
for peer in native["peers"]:
 current=roles[peer["agent_id"]]
 peer["diskBytes"]=current["diskMiB"]*1024**2;peer["memoryBytes"]=current["memoryMiB"]*1024**2
 if peer["label"]=="research":
  peer["note"]="Current original Research source64/256 under Rootc7b71749 after independently verified HeadingR6 terminal closure and ended forecast disposition3ad1bc57. Physical archives, caches, leases and historical ownership remain protected."
 elif peer["label"]=="pdf":
  peer["note"]="Current original PDF/Atomic source160/256 under Rootc7b71749 after independently verified AtomicR6 closure. Ended futureNative forecast retired only; all original physical evidence and ownership remain protected."
 else:
  assert peer["label"]=="root"
  peer["note"]="Current original Root source256/256 under Rootc7b71749; no ownership or physical artifact release."
native["executionBinding"]={
 "schema":"pinkha.core40-current-held-peer-source-binding/1",
 "sourceEditorAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","sourceEditorRun":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "sourceAuthority":info(AUTH),"currentRoleAuthority":info(ROLE),
 "acceptedOriginalMemorySourceReview":info(M/"root-complete-original-memory-source-review-r1.json"),
 "sourceOnlyDiskBytes":64*1024**2,"sourceOnlyMemoryBytes":256*1024**2,
 "MacActionsAuthorized":False,"NativeAuthorized":False,"actualNativeGrant":"UNBOUND_SEPARATE_ROOT_NATIVE_GRANT",
 "freshActualCapacityAndOwnershipRequired":True,"resourceReleaseAuthorized":False,
 "comparativeBaselineQualified":False,"currentMac24MiBMemoryAcceptance":False,
 "historical32_6875MiBPeakAndOuterExit1Preserved":True}
native_new=js(native).decode()
derivative(P/"native-spec.json",P/"native-spec.current-role.template.json",[(rd(P/"native-spec.json").decode(),native_new,1)])
native_sha=sha(planned[P/"native-spec.current-role.template.json"])
oldlauncher=rd(P/"gcp_launcher.template.py","3e35fc671612fba390750325649a0e9d3ad725a132554fd2a3f68d825ea4813a").decode()
launcher=derivative(P/"gcp_launcher.template.py",P/"gcp_launcher.current-role.template.py",[
 (oldnative["controllerSHA256"],oldnative["controllerSHA256"],1)
] if False else [
 ('NATIVE_SPEC_SHA="'+sha(rd(P/"native-spec.json"))+'"','NATIVE_SPEC_SHA="'+native_sha+'"',1),
 ('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.execution-bound.json"',2)
])
assert funcs(oldlauncher)==funcs(launcher) and len(funcs(launcher))==18
alloc=json.loads(rd(P/"root-allocation.template.json"))
assert alloc["authorized"] is alloc["candidateAuthorized"] is False
alloc["specSHA256"]=native_sha
alloc_new=js(alloc).decode()
derivative(P/"root-allocation.template.json",P/"root-allocation.current-role.template.json",[(rd(P/"root-allocation.template.json").decode(),alloc_new,1)])
launch=json.loads(rd(P/"launch-spec.template.json"))
assert launch["nativeAllocation"] is launch["candidateAuthorized"] is False
launch["nativeSpecSHA256"]=native_sha
launch["allocationSHA256"]=sha(planned[P/"root-allocation.current-role.template.json"])
launch["launcherSHA256"]=sha(planned[P/"gcp_launcher.current-role.template.py"])
launch["peers"]=native["peers"]
launch_new=js(launch).decode()
derivative(P/"launch-spec.template.json",P/"launch-spec.current-role.template.json",[(rd(P/"launch-spec.template.json").decode(),launch_new,1)])
# Verify all non-role data and runtime bodies against the frozen source.
expect_native={k:v for k,v in native.items() if k not in ("peers","executionBinding")}
assert expect_native=={k:v for k,v in oldnative.items() if k!="peers"}
assert native["sourceReview"]==oldnative["sourceReview"] and native["resultPolicy"]==oldnative["resultPolicy"]
assert native["resultPolicy"]["candidateAuthorized"] is False and native["methods"]==40
assert native["baselineOutcomeDispositionSHA256"]=="ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448"
assert len(native["inputs"])==16 and native["originalPackage"]["phaseFiles"]==72
assert alloc["rootSourceReviewSHA256"]=="UNBOUND_ROOT_CORE40_CANDIDATE_R6_SOURCE_REVIEW"
assert alloc["rootAuthorizationReference"]=="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT"
assert launch["reviewInputs"]==json.loads(rd(P/"launch-spec.template.json"))["reviewInputs"]
assert all(x["fullInverseExact"] for x in chains)
assert len(chains)==4 and len(planned)==4
assert all(not os.path.lexists(p) for p in planned)
for p,b in planned.items():write(p,b)
for row in protected.values():assert info(row["path"])==row
proof={
 "schema":"pinkha.core40-original-current-role-source-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "sourceAuthority":info(AUTH),"currentRoleAuthority":info(ROLE),"memorySourceAcceptance":info(M/"root-complete-original-memory-source-review-r1.json"),
 "parentSourceFreeze":info(N/"complete-original-candidate-r6-source-freeze-r1.json"),"sourceAuthor":info(__file__),
 "fourWholeForwardReverseChains":chains,"functionGroups":functionProof,
 "protectedOriginals":list(protected.values()),"outputs":[info(p) for p in planned],
 "currentPeers":native["peers"],"sourceEnvelopeMiB":[64,256],"newNativeAllocated":False,
 "all18OriginalLauncherHelpersByteExact":True,"nativeControllerAndAll43FunctionsUnchanged":True,
 "original24MiBGuardUnchanged":True,"same72Files40Methods16Inputs":True,"e784SamplerUnchanged":True,
 "CCC44IndependentEligibilityUnchanged":True,"comparativeBaselineQualified":False,
 "currentControllerAndOuterReviewHashes":"UNBOUND","actualGrant":"UNBOUND_SEPARATE_ROOT_NATIVE_GRANT",
 "allActualAllocationLaunchAndExecutionPathsAbsent":True,"sourceOnly":True,"MacActions":0,"NativeActions":0,
 "originalHistoricalFailuresRetained":True,"sourceChangeDoesNotQualifyMac24MiB":True,
 "roleOnlyFieldsChanged":["native-spec.peers","native-spec.executionBinding","launcher.NATIVE_SPEC_SHA","launcher.twoLocalNativeSpecFilenameLiterals","allocation.specSHA256","launch.nativeSpecSHA256","launch.launcherSHA256","launch.allocationSHA256","launch.peers"]}
proofpath=O/"complete-current-role-source-binding-r1.json"
write(proofpath,js(proof))
print(json.dumps({"proof":info(proofpath),"outputs":proof["outputs"],"protectedCount":len(protected),"wholeInverseChains":len(chains),"unchangedLauncherHelpers":18,"NativeActions":0,"actualGrant":"UNBOUND"},sort_keys=True))
