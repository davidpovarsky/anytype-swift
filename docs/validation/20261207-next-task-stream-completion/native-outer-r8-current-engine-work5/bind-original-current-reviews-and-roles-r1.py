from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib,sys
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
T=B/"task-stream-completion-preclaim"
N=T/"native-controller-r9-current-engine-work5"
O=T/"native-outer-r8-current-engine-work5"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"
RUN="chat-3c33b21eeb3f4aae90058dc1f3074308"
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


I=json.loads(sys.argv[1])
author_path=N/"create-original-taskstream-current-engine-source-r1.py"
author_body=rd(author_path,"90abebc4821e1a3ada1bd42db330924fde602d24bd32ddeafcf46f834788c339")
source_author_functions=funcs(author_body.decode());own_functions=funcs(Path(__file__).read_text())
assert set(own_functions)==set(source_author_functions) and len(own_functions)==9
assert all(own_functions[k]==source_author_functions[k] for k in own_functions)
controller_review_path=N/"root-controller-source-review-r9.json";outer_review_path=O/"root-whole-original-outer-source-review-r8.json"
controller_review=rd(controller_review_path,"d870b78bbef91b505b0da1aedc6afccb2b92ac66f5f2635ae54d1febec87087f")
outer_review=rd(outer_review_path,"e3c2bd503658160c26ede9fbf6d9860fb8a6e615c75775d9b9ab7006f0405eb0")
assert len(controller_review)==30041 and len(outer_review)==10099
assert json.loads(controller_review)["acceptedSource"] and not json.loads(controller_review)["NativeAuthorized"]
assert json.loads(outer_review)["acceptedSource"] and not json.loads(outer_review)["NativeAuthorized"]
role_path=B/"current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-atomic-candidate-r6-r1.json"
role_raw=rd(role_path,"e435fa5d80e40bc2132bffec7fa849a527b54dd5ba4acd93e01e51213149e602")
assert len(role_raw)==2112;authority=json.loads(role_raw)
roles={r["agent"]:r for r in authority["roles"]}
assert roles[AGENT]["diskMiB"]==64 and roles[AGENT]["memoryMiB"]==256
assert authority["sourceRolesMiB"]["engine"]==[64,256] and len(authority["nativeAllocations"])==1
assert authority["nativeAllocations"][0]["role"]=="atomic"
grant=rd(T/"root-current-engine-original-taskstream-source-continuation-20261208-r1.json","fb94363bf087bf38d4f259574a226d031dec4d5863e903aa99924eaaeef7da8c")
freeze_path=N/"complete-original-source-freeze-r1.json"
freeze=json.loads(rd(freeze_path,"e65ebee3a4b181e2a1bae5af7ed990e6300d22d60a83693553875f7a26cd1400"))
protected={r["path"]:r for r in freeze["protectedOriginals"]}
for directory in [N,O]:
 for path in directory.rglob("*"):
  if path.is_file():protected[str(path)]=info(path)
protected[str(role_path)]=info(role_path)
for path,row in protected.items():assert info(path)==row,path
assert len(freeze["protectedOriginals"])==80
for name in ["native-spec.execution-bound.json","gcp_launcher.review-bound.py","root-allocation.review-bound.template.json","launch-spec.review-bound.template.json","root-allocation.json","launch-spec.json","bind-original-current-reviews-and-roles-r1.py","complete-current-reviews-and-roles-binding-r1.json"]:
 assert not os.path.lexists(O/name),name
assert not os.path.lexists(B/"task-stream-native-execution/baseline-r5-20261208-0700")
assert I["freshGitHead"]=="0f59705eaf9712737279d1e37a5627c08e13de47"
assert I["freshScope"]["matchingProcesses"]==[] and all(I["freshScope"]["outputsAbsent"].values())
original_native=rd(N/"native-spec.json","4f69eecc27fbd153c51d68c742d02deb26006acb30953a77082c3c0d369e4965")
assert rd(O/"native-spec.json")==original_native
ns=json.loads(original_native);old_ns=copy.deepcopy(ns)
assert ns["controllerSHA256"]=="1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba"
for peer in ns["peers"]:
 r=roles[peer["agent_id"]]
 peer["diskBytes"]=r["diskMiB"]*1024**2;peer["memoryBytes"]=r["memoryMiB"]*1024**2
 peer["note"]="Exact current "+r["role"]+" floor "+str(r["diskMiB"])+"/"+str(r["memoryMiB"])+" MiB under Root e435fa5d; original same-role formula unchanged; no historical owner, lease or physical-byte release."
ns["transport"]="Source-only distinct native-r5 controls, exact baseline-r5-20261208-0700 and create-only WORK5. Exact Root source reviews d870b78b/e3c2bd50 and current role authority e435fa5d are bound through the original launch inputs. Engine source64/256 only; no TaskStream Native grant. Failed WORK3/cache, all earlier failures and raw67fe remain unchanged."
assert {k for k in ns if ns[k]!=old_ns[k]}=={"peers","transport"}
assert (ns["methods"],ns["wholePackageFiles"],ns["dependencyFiles"])==(13,15,1067)
assert ns["inputs"]==old_ns["inputs"] and len(ns["inputs"])==32
assert ns["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT" and ns["native"]=="NOT_RUN_NEW_ISOLATED_BASELINE"
assert (ns["nativeDiskBytes"],ns["nativeMemoryBytes"],ns["sourceDiskBytes"],ns["sourceMemoryBytes"])==(2*1024**3,1536*1024**2,64*1024**2,256*1024**2)
planned={};chains=[];functionProof=[]
new_native=derivative(O/"native-spec.json",O/"native-spec.execution-bound.json",[(original_native.decode(),js(ns).decode(),1)])
native_sha=sha(new_native.encode())
old_launch_raw=rd(O/"launch-spec.template.json","08e8aa7d1f4165f0547f9a6b519f027ada61e5f15cc515f0b2cf05ca1e896692")
old_launch=json.loads(old_launch_raw);new_launch=copy.deepcopy(old_launch)
expected=copy.deepcopy(old_launch["reviewInputs"]);assert len(expected)==23
assert expected["controller"]["sha256"]=="UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256"
expected["controller"]["sha256"]=sha(controller_review)
expected["current-held-peer-envelopes"]={"path":str(role_path),"sha256":sha(role_raw)}
expected["current-outer"]={"path":str(outer_review_path),"sha256":sha(outer_review)}
assert len(expected)==24
historical_keys=set(old_launch["reviewInputs"])-{"controller","current-held-peer-envelopes","current-engine-source-succession"}
assert len(historical_keys)==20 and all(expected[k]==old_launch["reviewInputs"][k] for k in historical_keys)
review_rows=[]
for key,row in expected.items():
 b=rd(row["path"],row["sha256"]);assert len(b)<=1024**2
 review_rows.append({"key":key,**info(row["path"],b)})
old_launcher=rd(O/"gcp_launcher.template.py","675b798c5fb94851912b4d3a9d232a258530e983c2ab5740e1e3b19cb24fe8ba").decode()
old_line=next(l for l in old_launcher.splitlines() if l.startswith("expected_reviews="))
assert json.loads(old_line.split("=",1)[1])==old_launch["reviewInputs"]
new_line="expected_reviews="+json.dumps(expected,sort_keys=True,separators=(",",":"))
new_launcher=derivative(O/"gcp_launcher.template.py",O/"gcp_launcher.review-bound.py",[
 ('NATIVE_SPEC_SHA="'+sha(original_native)+'"','NATIVE_SPEC_SHA="'+native_sha+'"',1),
 (old_line,new_line,1),
 ('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.execution-bound.json"',2)
])
assert len(funcs(new_launcher))==18 and funcs(new_launcher)==funcs(old_launcher)
launcher_sha=sha(new_launcher.encode())
old_allocation_raw=rd(O/"root-allocation.template.json","c1f3867e7f3410078e62a8a8d6a15c061ae9801d372064d2a844b7c54f65512b")
old_allocation=json.loads(old_allocation_raw);allocation=copy.deepcopy(old_allocation);allocation["specSHA256"]=native_sha
assert {k for k in allocation if allocation[k]!=old_allocation[k]}=={"specSHA256"}
assert allocation["authorized"] is False and allocation["candidateAuthorized"] is False
assert allocation["rootAuthorizationReference"]=="UNBOUND_ROOT_NATIVE_GRANT_SHA256"
derivative(O/"root-allocation.template.json",O/"root-allocation.review-bound.template.json",[(old_allocation_raw.decode(),js(allocation).decode(),1)])
new_launch["nativeSpecSHA256"]=native_sha;new_launch["launcherSHA256"]=launcher_sha;new_launch["reviewInputs"]=expected
assert {k for k in new_launch if new_launch[k]!=old_launch[k]}=={"nativeSpecSHA256","launcherSHA256","reviewInputs"}
assert new_launch["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT" and new_launch["candidateAuthorized"] is False
assert new_launch["allocationSHA256"]=="UNBOUND_ROOT_ALLOCATION_SHA256" and new_launch["rootAuthorizationReference"]=="UNBOUND_ROOT_NATIVE_GRANT_SHA256"
derivative(O/"launch-spec.template.json",O/"launch-spec.review-bound.template.json",[(old_launch_raw.decode(),js(new_launch).decode(),1)])
assert len(planned)==4 and len(chains)==4
original_controller=rd(N/"run_original_task_stream_baseline.py","1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba")
consumer_rows=[]
for path,name,text in [(O/"control_bootstrap.py","CONTROL_SHA",rd(O/"control_bootstrap.py").decode()),(O/"remote_supervisor.py","CONTROLLER_SHA",rd(O/"remote_supervisor.py").decode()),(O/"gcp_launcher.review-bound.py","CONTROLLER_SHA",new_launcher)]:
 constants={t.id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign) and isinstance(n.value,ast.Constant) for t in n.targets if isinstance(t,ast.Name)}
 assert constants[name]==sha(original_controller)
 consumer_rows.append({"path":str(path),"constant":name,"value":constants[name]})
input_rows=[]
for row in ns["inputs"]:
 b=rd(N/"inputs"/row["path"],row["sha256"]);assert len(b)==row["bytes"];input_rows.append(info(N/"inputs"/row["path"],b))
assert sum(r["bytes"] for r in input_rows)==438240
fixture=rd(N/"inputs/original-blobs/d0795f9a938054f643db83d7fdc065bde28a0088","60855bf987f6ee752f496ff079aea8de5c69c2eb72b63ec30683a3b36f8b1ecb")
assert len(fixture)==19642 and len(re.findall(r"@Test\b",fixture.decode()))==13
baseline_payload_files={"run_original_task_stream_baseline.py":original_controller,"native-spec.json":new_native.encode(),"remote_supervisor.py":rd(O/"remote_supervisor.py")}
for row in ns["inputs"]:baseline_payload_files["inputs/"+row["path"]]=rd(N/"inputs"/row["path"])
assert len(baseline_payload_files)==35 and sum(len(b) for b in baseline_payload_files.values())<1024**2
# All producer/native runtime files stay frozen. Only four separate source derivatives are created.
author=write(O/"bind-original-current-reviews-and-roles-r1.py",Path(__file__).read_bytes())
outputs=[write(path,b) for path,b in planned.items()]
for path,row in protected.items():assert info(path)==row,path
assert not (O/"root-allocation.json").exists() and not (O/"launch-spec.json").exists()
proof={
 "schema":"pinkha.taskstream-original-current-review-and-role-source-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":AGENT,"run":RUN,"sourceOnly":True,"NativeInvocations":0,"MacActions":0,
 "currentSourceMiB":{"disk":64,"memory":256},"actualNativeGrant":"UNBOUND","candidateAuthorized":False,
 "originalSourceAuthority":info(T/"root-current-engine-original-taskstream-source-continuation-20261208-r1.json"),
 "rootControllerReview":info(controller_review_path),"rootWholeOuterReview":info(outer_review_path),
 "currentRoleAuthority":info(role_path),"currentRoleFloors":authority["roles"],
 "historicalRolesPreserved":freeze["currentFloorAuthority"],
 "originalFreeze":info(freeze_path),"originalController":info(N/"run_original_task_stream_baseline.py"),
 "sourceAuthor":author,"originalNineHelperAuthor":info(author_path),"allNineOriginalAuthorHelpersUnchanged":True,
 "fullForwardReverseChains":chains,"functionGroups":functionProof,"all18OriginalLauncherHelpersUnchanged":True,
 "allOriginalNativeRuntimeAndConsumerFilesUnchanged":True,"threeExecutableControllerConstants":consumer_rows,
 "protectedOriginals":list(protected.values()),"fullProtectedCount":len(protected),
 "fullCurrentReviewInputs":review_rows,"historical20ReviewsUnchanged":True,"all32OriginalInputs":input_rows,
 "wholePackageFiles":15,"dependencyFiles":1067,"originalFixture":{"bytes":len(fixture),"sha256":sha(fixture),"methods":13},
 "source":ns["source"],"candidateNotAuthorized":ns["candidateSourceNotAuthorized"],
 "originalNativeBudgetMiB":{"disk":2048,"memory":1536},"originalSourceBudgetMiB":{"disk":64,"memory":256},
 "originalTimeoutsSeconds":ns["timeoutsSeconds"],"originalOuterTotalSeconds":new_launch["outerTotalSeconds"],
 "currentManualRoleFloorsBoundWithoutDroppingUnknownCanonicalOwners":True,
 "futurePayload35FrozenFiles":[{"path":k,"bytes":len(b),"sha256":sha(b)} for k,b in baseline_payload_files.items()],
 "futurePayload35Bytes":sum(len(b) for b in baseline_payload_files.values()),
 "actualAllocationAndExecutionPathsAbsent":True,"outputs":outputs,"freshOwnership":I,
 "physicalOldFailuresUntouched":True,"originalWORK3Owner11417And3f0Preserved":True,"raw67feRetained":True,
 "resourceRelease":False,"NativeReadyForRootAllocationOnly":True
}
proof_row=write(O/"complete-current-reviews-and-roles-binding-r1.json",js(proof))
print(json.dumps({"outputs":outputs,"proof":proof_row,"author":author,"protected":len(protected),"allNineAuthorHelpersExact":True,"all18RuntimeHelpersExact":True,"reviewInputs":len(review_rows),"inputBytes":438240,"currentNativeGrant":"UNBOUND","currentEngineMiB":[64,256],"actualNativeInvocations":0}))
