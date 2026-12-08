#!/usr/bin/env python3
"""Bind only exact accepted Root source reviews using the existing original author helpers."""
import ast,datetime,hashlib,json,os,re,stat,subprocess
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
CONTROLLER_REVIEW=N/"root-controller-source-review-r1.json"
OUTER_REVIEW=O/"root-whole-outer-source-review-r1.json"
C_SHA="bb45bbe0357dc35cffb663650f178db5ee652737495c06409bd124de0bf1c03b"
O_SHA="794ef3f86be5344d1d9bc38d522d96d8e3b95425fcbf3efdbe12359dde189e4a"
C_TOKEN="UNBOUND_ROOT_CORE40_CANDIDATE_R6_SOURCE_REVIEW"
O_TOKEN="UNBOUND_ROOT_CORE40_CANDIDATE_R6_OUTER_REVIEW"
planned={};chains=[];functionProof=[]
parent=json.loads(rd(O/"complete-current-role-source-binding-r1.json","14de28ab66dfcedfb45aca90c4ff7d423181c9ad84120bced39cc6b4dca49eb8"))
protected={x["path"]:x for x in parent["protectedOriginals"]+parent["outputs"]}
for p in (O/"complete-current-role-source-binding-r1.json",O/"create-original-current-role-binding-r1.py",O/"current-role-source-binding-validation-r1.json",O/"full-current-role-and-root-review-public-readback-r1.json",CONTROLLER_REVIEW,OUTER_REVIEW):
 protected[str(p)]=info(p)
for row in protected.values():assert info(row["path"])==row
assert info(CONTROLLER_REVIEW)["bytes"]==33868 and info(OUTER_REVIEW)["bytes"]==34219
for p,digest in ((CONTROLLER_REVIEW,C_SHA),(OUTER_REVIEW,O_SHA)):
 v=json.loads(rd(p,digest))
 assert v["rootAgent"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
 assert v["status"]=="SOURCE_ACCEPTED_PENDING_ONE_ACTUAL_NATIVE_GRANT"
 assert v["newNativeAuthorized"] is v["newNativeAllocated"] is v["scopeOwnershipReleased"] is False
 assert v["currentRoleAuthority"]["sha256"]=="c7b717495d780ed1360fb0db692d3ec5714fd9027eefba3ccb8a3e713df505bb"
 assert v["currentRoleSourceBinding"]["sha256"]==parent["sourceAuthor"]["sha256"] if False else v["currentRoleSourceBinding"]["sha256"]=="14de28ab66dfcedfb45aca90c4ff7d423181c9ad84120bced39cc6b4dca49eb8"
assert funcs(rd(O/"create-original-current-role-binding-r1.py").decode())==funcs(rd(__file__).decode())
assert len(funcs(rd(__file__).decode()))==9
outputs=[P/"native-spec.execution-bound.json",P/"gcp_launcher.review-bound.py",P/"root-allocation.review-bound.template.json",P/"launch-spec.review-bound.template.json"]
actual=[P/"root-allocation.json",P/"launch-spec.json",B/"anytypecore-cohort40-native-execution/core40-candidate-r6-20261208"]
assert all(not os.path.lexists(p) for p in outputs+actual)
ps=subprocess.run(["ps","-eo","pid,ppid,pgid,args"],capture_output=True,text=True,check=True)
matches=[line for line in ps.stdout.splitlines() if any(str(p) in line for p in outputs+actual)]
assert matches==[],matches
oldnative=rd(P/"native-spec.current-role.template.json","fccf6b366dadfe1c7e84aba0abf57e23f1fb1b5f594a780c0de7fda8505981e5")
derivative(P/"native-spec.current-role.template.json",outputs[0],[(C_TOKEN,C_SHA,1)])
native_sha=sha(planned[outputs[0]])
oldlauncher=rd(P/"gcp_launcher.current-role.template.py","2d7bd83a260bfb79271c56c30737cfbed4dfd8e18bde1850c99680efbc425b47")
derivative(P/"gcp_launcher.current-role.template.py",outputs[1],[
 ('NATIVE_SPEC_SHA="'+sha(oldnative)+'"','NATIVE_SPEC_SHA="'+native_sha+'"',1),(C_TOKEN,C_SHA,1),(O_TOKEN,O_SHA,1)])
derivative(P/"root-allocation.current-role.template.json",outputs[2],[
 (C_TOKEN,C_SHA,1),(sha(oldnative),native_sha,1)])
oldalloc=rd(P/"root-allocation.current-role.template.json")
derivative(P/"launch-spec.current-role.template.json",outputs[3],[
 (C_TOKEN,C_SHA,2),(O_TOKEN,O_SHA,1),(sha(oldnative),native_sha,1),
 (sha(oldalloc),sha(planned[outputs[2]]),1),(sha(oldlauncher),sha(planned[outputs[1]]),1)])
native=json.loads(planned[outputs[0]]);allocation=json.loads(planned[outputs[2]]);launch=json.loads(planned[outputs[3]])
original_native=json.loads(oldnative);expected_native=json.loads(oldnative);expected_native["sourceReview"]["newControllerReview"]=C_SHA
assert native==expected_native
assert native["resultPolicy"]["candidateAuthorized"] is allocation["authorized"] is allocation["candidateAuthorized"] is launch["candidateAuthorized"] is launch["nativeAllocation"] is False
assert native["executionBinding"]["NativeAuthorized"] is native["executionBinding"]["MacActionsAuthorized"] is False
assert allocation["rootAuthorizationReference"]==launch["rootAuthorizationReference"]=="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT"
assert native["baselineOutcomeDispositionSHA256"]==allocation["baselineOutcomeDispositionSHA256"]==launch["baselineOutcomeDispositionSHA256"]=="ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448"
assert native["controllerSHA256"]=="8709baa5013fbe6dab69e727edf06ea4c5331b8bd90be9131e45633dcea3cbae"
assert native["methods"]==40 and native["originalPackage"]["phaseFiles"]==72 and len(native["inputs"])==16
assert allocation["specSHA256"]==launch["nativeSpecSHA256"]==native_sha
assert launch["allocationSHA256"]==sha(planned[outputs[2]]) and launch["launcherSHA256"]==sha(planned[outputs[1]])
assert funcs(planned[outputs[1]].decode())==funcs(oldlauncher.decode()) and len(funcs(oldlauncher.decode()))==18
assert launch["peers"]==native["peers"]==json.loads(rd(P/"launch-spec.current-role.template.json"))["peers"]
historical=[]
for name,row in launch["reviewInputs"].items():
 assert info(row["path"])["sha256"]==row["sha256"]
 if name not in ("controller","whole-new-outer-review"):historical.append(info(row["path"]))
assert len(historical)==26
assert len(chains)==4 and all(x["fullInverseExact"] for x in chains)
for p,b in planned.items():write(p,b)
for row in protected.values():assert info(row["path"])==row
assert all(not os.path.lexists(p) for p in actual)
proof={
 "schema":"pinkha.core40-r6-exact-current-review-source-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "rootInstruction":"Bind exactly the two current Root source reviews and strict dependent hashes using the original binder. Actual allocation/launch paths remain absent pending one separate concrete Root Native grant.",
 "controllerReview":info(CONTROLLER_REVIEW),"outerReview":info(OUTER_REVIEW),
 "parentRoleBinding":info(O/"complete-current-role-source-binding-r1.json"),"completeCurrentRolePublicReadback":info(O/"full-current-role-and-root-review-public-readback-r1.json"),
 "originalAuthor":info(O/"create-original-current-role-binding-r1.py"),"author":info(__file__),
 "allNineOriginalAuthorHelpersByteExact":True,"fourFullForwardReverseChains":chains,"functionGroups":functionProof,
 "protectedOriginals":list(protected.values()),"outputs":[info(p) for p in planned],"historical26Reviews":historical,
 "currentSourceRoleAuthority":native["executionBinding"]["currentRoleAuthority"],
 "all18LauncherHelpersUnchanged":True,"controllerSupervisorBootstrapCancelClosureUnchanged":True,
 "exact72Files40Methods16InputsPreserved":True,"original24MiBGuardUnchanged":True,"e784SamplerUnchanged":True,
 "CCC44AcceptedFailedBaselineEligibilityPreserved":True,"comparativeBaselineQualified":False,
 "allNativeAndActualAuthorityFlagsRemainFalse":True,"currentRootSourceReviewsBound":True,"actualGrant":"UNBOUND_SEPARATE_ROOT_NATIVE_GRANT",
 "actualAllocationLaunchExecutionAbsent":True,"newNativeAllocated":False,"MacActions":0,"NativeActions":0,
 "sourceEnvelopeMiB":[64,256],"postChangeMac24MiBQualified":False,"sourceOnly":True}
out=O/"complete-exact-current-review-binding-r1.json";write(out,js(proof))
print(json.dumps({"proof":info(out),"outputs":proof["outputs"],"protected":len(protected),"historicalReviews":len(historical),"originalNineHelpers":True,"NativeActions":0}))
