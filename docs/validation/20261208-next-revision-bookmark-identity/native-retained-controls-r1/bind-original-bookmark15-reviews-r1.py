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
E=B/"engine-revision-bookmark-identity-preclaim-r1"
N=E/"native-retained-controls-r1"
C=N/"root-controller-source-review-r1.json"
O=N/"root-whole-outer-source-review-r1.json"
C_SHA="62117a874b0b13d2527a99b7a299c796cb95f6422808d1b2abc929f6fd744d3e"
O_SHA="05ca0386c7e1d89ea4b4cebecfd46cdf5116cc2111580af01791f699e5e0f9f2"
C_TOKEN="UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256"
O_TOKEN="UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256"
planned={};chains=[];functionProof=[]
origin=B/"anytypecore-four-fixture-cohort-preclaim/native-outer-r8-supervisor-memory-lifetime/create-original-reviewed-current-role-binding-r1.py"
assert sha(rd(origin))=="1f683e093e3d601e29f5a52c8b5140192a1d90d9debf25af8ef20abc9432f372"
assert funcs(rd(origin).decode())==funcs(rd(__file__).decode()) and len(funcs(rd(__file__).decode()))==9
freeze=N/"complete-original-retained-bookmark15-source-freeze-r1.json"
v=json.loads(rd(freeze,"14b6fee24b25e6df447fd64eccfa496f058b298f5c408ee54dca9fe88ba578c1"))
protected={x["path"]:x for x in v["allProtectedOriginalBodies"]+v["outputs"]}
for p in [freeze,C,O,N/"gcp-complete-source-binding-and-parser-controls-r1.json",N/"README.md"]:protected[str(p)]=info(p)
for row in protected.values():
 actual=info(row["path"])
 assert actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"]
for p,digest in [(C,C_SHA),(O,O_SHA)]:
 review=json.loads(rd(p,digest));assert review["rootAgent"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
 assert review["status"]=="SOURCE_CLEAR_REQUIRES_FINAL_PUBLIC_BINDING_AND_SEPARATE_ACTUAL_PHASE_ALLOCATION"
 assert review["nativeAllocated"] is False and review["actualSwiftRuns"]==0
profiles=[]
for name in ["baseline","candidate"]:
 d=N/name; outer=d/"outer"
 old_launcher=outer/"gcp_launcher.template.py";new_launcher=outer/"gcp_launcher.review-bound.py"
 new_alloc=outer/"root-allocation.review-bound.template.json";new_launch=outer/"launch-spec.review-bound.template.json"
 assert all(not os.path.lexists(p) for p in [new_launcher,new_alloc,new_launch,outer/"root-allocation.json",outer/"launch-spec.json"])
 derivative(old_launcher,new_launcher,[(C_TOKEN,C_SHA,1),(O_TOKEN,O_SHA,1)])
 derivative(outer/"root-allocation.template.json",new_alloc,[])
 derivative(outer/"launch-spec.template.json",new_launch,[(C_TOKEN,C_SHA,1),(O_TOKEN,O_SHA,1),(sha(rd(old_launcher)),sha(planned[new_launcher]),1)])
 allocation=json.loads(planned[new_alloc]);launch=json.loads(planned[new_launch])
 assert allocation["authorized"] is False and allocation["attempts"]==1
 assert launch["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT"
 assert allocation["candidateAuthorized"] is (name=="candidate") and launch["candidateAuthorized"] is (name=="candidate")
 assert allocation["rootAuthorizationReference"]==launch["rootAuthorizationReference"]=="UNBOUND_ROOT_NATIVE_GRANT_SHA256"
 assert launch["allocationSHA256"]=="UNBOUND_ROOT_ALLOCATION_SHA256"
 assert allocation["baselineDisposition"] is None
 assert funcs(rd(old_launcher).decode())==funcs(planned[new_launcher].decode())
 assert len(funcs(planned[new_launcher].decode()))==18
 assert launch["reviewInputs"]["controller"]=={"path":str(C),"sha256":C_SHA}
 assert launch["reviewInputs"]["outer"]=={"path":str(O),"sha256":O_SHA}
 for item in launch["reviewInputs"].values():assert sha(rd(item["path"]))==item["sha256"]
 assert launch["controllerSHA256"]==sha(rd(d/"run_original_revision_bookmarks.py"))
 assert launch["nativeSpecSHA256"]==sha(rd(d/"native-spec.json"))
 assert launch["launcherSHA256"]==sha(planned[new_launcher])
 profiles.append({"profile":name,"outputs":[info(p,planned[p]) for p in [new_launcher,new_alloc,new_launch]],
  "nativeSpec":info(d/"native-spec.json"),"controller":info(d/"run_original_revision_bookmarks.py"),
  "supervisor":info(outer/"remote_supervisor.py"),"all18RuntimeLauncherHelpersUnchanged":True,
  "actualAllocationAndLaunchAbsent":True,"actualAuthority":False,"candidateBaselineDisposition":None})
for p,b in planned.items():write(p,b)
for row in protected.values():
 actual=info(row["path"]);assert actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"]
proof={"schema":"pinkha.bookmark15-original-source-review-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "rootInstruction":"Bind exactly Root62117/05ca source reviews and strict dependent digests in distinct original review-bound source derivatives. No actual Native authority.",
 "controllerReview":info(C),"outerReview":info(O),"sourceFreeze":info(freeze),"originalNineHelperBinder":info(origin),"author":info(__file__),
 "allNinePureAuthorHelpersExact":True,"sixWholeFileIndexedInverses":chains,"functionGroups":functionProof,
 "allProtectedBodies":list(protected.values()),"profiles":profiles,
 "actualAllocationAndLaunchAbsent":True,"NativeAllocated":False,"MacActions":0,"SwiftRuns":0,
 "sourceEnvelopeMiB":[64,256],"currentOriginalNativeLimitSeconds":180,"original15MethodsAndFiveInputsUnchanged":True,
 "original24MiBSupervisorLimitUnchanged":True,"currentNativeGrant":"UNBOUND_ROOT_NATIVE_GRANT_SHA256"}
out=N/"complete-exact-original-review-binding-r1.json";write(out,js(proof))
print(json.dumps({"proof":info(out),"profiles":profiles,"protected":len(protected),"chains":len(chains),"NativeAllocated":False}))
