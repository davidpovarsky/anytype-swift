from pathlib import Path
import json,hashlib,ast,base64,zlib,difflib,os,copy,datetime,sys
H=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim")
N=H/"cold-native-r2-bound-controls-r1"
M=H/"cold-control-materialization-r2-template-r1"
T=H/"cold-native-r2-bound-transport-r1"
for p in (N,M,T):assert not os.path.lexists(p),str(p)
SHA=lambda b:hashlib.sha256(b).hexdigest()
GIT=lambda b:hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def get(p,sha):
    b=p.read_bytes();assert SHA(b)==sha,str(p);return b
gp=H/"cold-native-r2-root-conditional-grant-r1/root-one-cold-native-allocation-r2.json"
gs="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
gb=get(gp,gs);grant=json.loads(gb)
supp=H/"cold-native-r2-root-conditional-grant-r1/root-native-transport-locator-supplement-r1.json"
suppb=get(supp,"6b27957d4593286888248fe81a8e3e4d8d728409fe8aa2ca847d0ff972f2ff67")
assert grant["currentAuthorization"]["MacNative"] is False and grant["currentAuthorization"]["MacSourceStage"] is False
assert json.loads(suppb)["additionalAllowedChange"]["literalAfter"]==str(T)
rp=H/"cold-native-r2-isolated-proposal-r1/run-heading-destination10-mac1-cold-r2.template.py"
sp=H/"cold-native-r2-isolated-proposal-r1/native-spec-cold-r2.template.json"
remoteP=H/"cold-native-r2-transport-template-r1/native-cold-r2-remote-dispatch.py"
nativeLaunchP=H/"cold-native-r2-transport-template-r1/launch-native-cold-r2.py"
stageP=H/"cold-control-materialization-r1-final/cold-controller-stage-r1.py"
stageLaunchP=H/"cold-control-materialization-r1-final/launch-cold-controller-stage-r1.py"
oldRunner=get(rp,"09f225c30bbe5fa04d7b3beff40ef6c262cf85b7ec8b62db265f073497a25b98")
oldSpec=get(sp,"fe05a2068b7496a384569709c58aa9e28c529f9ac256032264778e64f4fb8385")
oldRemote=get(remoteP,"82ee47ee1e4b840d4a39136ee02e32fd78d706dfabeeb65d90854747c4635104")
oldNativeLaunch=get(nativeLaunchP,"84bef3dd6b0d892940e39412573063233c50af680660a6429467f132991c9d16")
oldStage=get(stageP,"c9ad20dc9da68eb23b525d81ab4c6500435be699173b80c67a284e43da718a8d")
oldStageLaunch=get(stageLaunchP,"0b087aa8c2b9872fe4e7e7dcd382d76188c9210ffc4c82aadb5d2ae3c4714d9d")
stageUnbound="UNBOUND_ROOT_HEADING_COLD_R2_STAGE"
def functions(b):
    s=b.decode();return [(n.name,ast.get_source_segment(s,n)) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def segment(b,name):
    s=b.decode()
    ns=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    assert len(ns)==1,name
    return ast.get_source_segment(s,ns[0]),ns[0]
def transform(parent,parentPath,childPath,changes):
    b=parent;steps=[]
    for label,before,after,count in changes:
        x=before.encode();y=after.encode();assert b.count(x)==count,(label,b.count(x),count)
        oldhash=SHA(b);b=b.replace(x,y)
        steps.append({"label":label,"before":before,"after":after,"count":count,"beforeSHA256":oldhash,"afterSHA256":SHA(b)})
    back=b
    for step in reversed(steps):
        assert SHA(back)==step["afterSHA256"]
        y=step["after"].encode();x=step["before"].encode()
        assert back.count(y)==step["count"],step["label"]
        back=back.replace(y,x);assert SHA(back)==step["beforeSHA256"]
    assert back==parent
    assert functions(parent)==functions(b)
    return b,{"parentPath":str(parentPath),"parentBytes":len(parent),"parentSHA256":SHA(parent),"childPath":str(childPath),"childBytes":len(b),"childSHA256":SHA(b),"steps":steps,"wholeForwardAndReverseExact":True,"allFunctionBodiesExact":True,"functionCountIncludingNested":len(functions(b))}
runner,runnerInv=transform(oldRunner,rp,N/"run-heading-destination10-mac1-cold-r2.py",[
 ("single actual conditional grant","COLD_GRANT_SHA256=\"UNBOUND_ROOT_HEADING_COLD_NATIVE_R2\"","COLD_GRANT_SHA256=\""+gs+"\"",1)])
assert len(functions(runner))==35
spec=json.loads(oldSpec);serializer=None
for ascii_value in (False,True):
    for sort_value in (False,True):
        if (json.dumps(spec,ensure_ascii=ascii_value,sort_keys=sort_value,indent=2)+"\n").encode()==oldSpec:
            serializer={"ensure_ascii":ascii_value,"sort_keys":sort_value,"indent":2};break
    if serializer:break
assert serializer is not None
specOriginal=copy.deepcopy(spec);specChanges=[]
def update(keys,value):
    j=spec
    for k in keys[:-1]:j=j[k]
    before=j[keys[-1]]
    assert before!=value
    specChanges.append({"path":keys,"before":before,"after":value});j[keys[-1]]=value
update(["runner","bytes"],len(runner))
update(["runner","sha256"],SHA(runner))
update(["runner","gitBlob"],GIT(runner))
update(["coldGrant","state"],"CONDITIONALLY_BOUND_DISTINCT_COLD_R2_NOT_ACTIVATED")
update(["coldGrant","literal"],gs)
update(["reviewStateAtFreeze"],"Source-only conditional R2 grant 3b74a295 is bound. Separate exact source-stage grant, actual complete stage closure and explicit Root native activation remain required. No Mac stage or native invocation is authorized by this source binding. Original35 functions, all original source/resource/owner gates and frozen conservative peer floors remain unchanged.")
specBytes=(json.dumps(spec,**serializer)+"\n").encode()
reverse=copy.deepcopy(spec)
for change in reversed(specChanges):
    j=reverse
    for k in change["path"][:-1]:j=j[k]
    assert j[change["path"][-1]]==change["after"];j[change["path"][-1]]=change["before"]
assert reverse==specOriginal and (json.dumps(reverse,**serializer)+"\n").encode()==oldSpec
assert spec["executionAllowed"] is False and spec["coldGrant"]["beforeAnyMutation"] is False
assert spec["coldGrant"]["unboundLiteralBeforeAnyMutation"] is True and spec["coldGrant"]["boundActualGrantAfterEmptyOwnPhaseMkdir"] is True
assert spec["peerForecasts"]==specOriginal["peerForecasts"] and len(specChanges)==6
specInv={"parentPath":str(sp),"parentBytes":len(oldSpec),"parentSHA256":SHA(oldSpec),"childPath":str(N/"native-spec-cold-r2.json"),"childBytes":len(specBytes),"childSHA256":SHA(specBytes),"indexedChanges":specChanges,"rawSerializer":serializer,"wholeSemanticAndRawForwardReverseExact":True}
remote,remoteInv=transform(oldRemote,remoteP,T/"native-cold-r2-remote-dispatch.py",[
 ("native conditional grant","ROOT_REVIEW_SHA256=\"UNBOUND_ROOT_HEADING_COLD_NATIVE_R2\"","ROOT_REVIEW_SHA256=\""+gs+"\"",1),
 ("actual runner hash",SHA(oldRunner),SHA(runner),2),
 ("actual spec hash",SHA(oldSpec),SHA(specBytes),2)])
nativeLaunch,nativeLaunchInv=transform(oldNativeLaunch,nativeLaunchP,T/"launch-native-cold-r2.py",[
 ("native conditional grant","ROOT_COLD_GRANT_SHA256=\"UNBOUND_ROOT_HEADING_COLD_NATIVE_R2\"","ROOT_COLD_GRANT_SHA256=\""+gs+"\"",1),
 ("Root permitted create-only BASE",str(nativeLaunchP.parent),str(T),1),
 ("dependent remote hash",SHA(oldRemote),SHA(remote),1)])
assert len(functions(nativeLaunch))==4
controlSegment,controlNode=segment(oldStage,"CONTROL_FILES")
encoded=controlNode.value.args[0].args[0].args[0]
assert isinstance(encoded,ast.Constant) and isinstance(encoded.value,str)
oldControls=json.loads(zlib.decompress(base64.b64decode(encoded.value,validate=True)))
assert len(oldControls)==21
newControls=[];payloadProof=[]
for old in oldControls:
    item=copy.deepcopy(old);raw=base64.b64decode(item["contentBase64"],validate=True)
    assert len(raw)==item["bytes"] and SHA(raw)==item["sha256"] and GIT(raw)==item["gitBlob"] and item["mode"]==0o644
    newName=item["name"].replace("cold-r1-control-inputs/","cold-r2-control-inputs/")
    role="RETAINED_ORIGINAL_BYTES"
    if item["name"]=="run-heading-destination10-mac1-cold-r1.py":
        newName="run-heading-destination10-mac1-cold-r2.py";raw=runner;role="FINAL_BOUND_RUNNER"
    elif item["name"]=="native-spec-cold-r1.json":
        newName="native-spec-cold-r2.json";raw=specBytes;role="FINAL_BOUND_SPEC"
    elif item["name"]=="cold-r1-control-inputs/root-one-cold-native-allocation-r1.json":
        newName="cold-r2-control-inputs/root-one-cold-native-allocation-r2.json";raw=gb;role="GENUINE_DISTINCT_CONDITIONAL_R2_GRANT"
    else:assert raw==base64.b64decode(old["contentBase64"],validate=True)
    item.update(name=newName,bytes=len(raw),sha256=SHA(raw),gitBlob=GIT(raw),contentBase64=base64.b64encode(raw).decode())
    newControls.append(item)
    payloadProof.append({"oldName":old["name"],"newName":newName,"bytes":len(raw),"sha256":SHA(raw),"gitBlob":GIT(raw),"mode":item["mode"],"role":role,"originalBytes":old["bytes"],"originalSHA256":old["sha256"],"originalContentEqual":raw==base64.b64decode(old["contentBase64"],validate=True)})
assert len({x["name"] for x in newControls})==21
assert sum(x["originalContentEqual"] for x in payloadProof)==18
newControlSegment="CONTROL_FILES=json.loads(zlib.decompress(base64.b64decode("+repr(base64.b64encode(zlib.compress(json.dumps(newControls,sort_keys=True,separators=(",",":")).encode(),9)).decode())+")))"
oldExpected,expectedNode=segment(oldStage,"EXPECTED_COLD_PAYLOAD_NAMES")
newExpected="EXPECTED_COLD_PAYLOAD_NAMES=set("+repr(sorted(x["name"] for x in newControls))+")"
stageChanges=[
 ("unallocated distinct source-stage literal",'ROOT_STAGE_GRANT_SHA256="bea8b319d8d1cee21c6a9bb08afbe69f4bd9dd5f6c3e1656203d44e756a4f0da"','ROOT_STAGE_GRANT_SHA256="'+stageUnbound+'"',1),
 ("genuine R2 conditional native grant",'COLD_NATIVE_GRANT_SHA256="cbb6ae5fa5dd5a16a3ea438a2eaf72a483278457c9de3fc29976c3c92cbdfe2b"','COLD_NATIVE_GRANT_SHA256="'+gs+'"',1),
 ("exact21 payload with18 retained",controlSegment,newControlSegment,1),
 ("exact new21 destination names",oldExpected,newExpected,1),
 ("new source-stage receipt","receiptPath=pre/'cold-controller-stage-r1.json'","receiptPath=pre/'cold-controller-stage-r2.json'",1),
 ("new create-only payload directory","destination=nativeRoot/'cold-r1-control-inputs'","destination=nativeRoot/'cold-r2-control-inputs'",1),
 ("new create-only runner and spec siblings","newSiblingNames={'run-heading-destination10-mac1-cold-r1.py','native-spec-cold-r1.json'}","newSiblingNames={'run-heading-destination10-mac1-cold-r2.py','native-spec-cold-r2.json'}",1),
 ("new R2 runtime phase must stay absent","nativeRoot/'mac1-heading-destination-cold-r1'","nativeRoot/'mac1-heading-destination-cold-r2'",2),
 ("new genuine grant filename","destination.name+'/root-one-cold-native-allocation-r1.json'","destination.name+'/root-one-cold-native-allocation-r2.json'",1)]
stage,stageInv=transform(oldStage,stageP,M/"cold-controller-stage-r2.py",stageChanges)
assert len(functions(stage))==8
assert segment(stage,"CFG")[0]==segment(oldStage,"CFG")[0]
assert segment(stage,"ORIGINAL_SIX_CONTROLS")[0]==segment(oldStage,"ORIGINAL_SIX_CONTROLS")[0]
stageLaunch,stageLaunchInv=transform(oldStageLaunch,stageLaunchP,M/"launch-cold-controller-stage-r2.py",[
 ("unallocated distinct source-stage literal",'ROOT_STAGE_GRANT_SHA256="bea8b319d8d1cee21c6a9bb08afbe69f4bd9dd5f6c3e1656203d44e756a4f0da"','ROOT_STAGE_GRANT_SHA256="'+stageUnbound+'"',1),
 ("new create-only source-stage BASE",str(stageLaunchP.parent),str(M),1),
 ("new stage script filename",'SCRIPT=BASE/"cold-controller-stage-r1.py"','SCRIPT=BASE/"cold-controller-stage-r2.py"',1),
 ("dependent exact stage source hash",SHA(oldStage),SHA(stage),1),
 ("new transport receipt",'RECEIPT=BASE/"cold-controller-stage-r1-transport.json"','RECEIPT=BASE/"cold-controller-stage-r2-transport.json"',1),
 ("new transport stdout",'OUT=BASE/"cold-controller-stage-r1-stdout.bin"','OUT=BASE/"cold-controller-stage-r2-stdout.bin"',1),
 ("new transport stderr",'ERR=BASE/"cold-controller-stage-r1-stderr.bin"','ERR=BASE/"cold-controller-stage-r2-stderr.bin"',1),
 ("new staged directory","/heading-destination-native/cold-r1-control-inputs","/heading-destination-native/cold-r2-control-inputs",1)])
assert len(functions(stageLaunch))==4
assert stageUnbound.encode() in stage and stageUnbound.encode() in stageLaunch
for data in (runner,remote,nativeLaunch,stage,stageLaunch):ast.parse(data.decode())
files={}
def jsonfile(p,value):files[p]=(json.dumps(value,indent=2,ensure_ascii=True)+"\n").encode()
def diff(p,a,b,labelA,labelB):files[p]="".join(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),fromfile=labelA,tofile=labelB)).encode()
files[N/"run-heading-destination10-mac1-cold-r2.py"]=runner
files[N/"native-spec-cold-r2.json"]=specBytes
files[T/"native-cold-r2-remote-dispatch.py"]=remote
files[T/"launch-native-cold-r2.py"]=nativeLaunch
files[M/"cold-controller-stage-r2.py"]=stage
files[M/"launch-cold-controller-stage-r2.py"]=stageLaunch
jsonfile(N/"whole-r2-native-binding-inverse-r1.json",{"schema":"heading-cold-r2-conditional-native-binding-inverse/1","rootConditionalGrantSHA256":gs,"locatorSupplementSHA256":SHA(suppb),"runner":runnerInv,"spec":specInv,"nativeRemote":remoteInv,"nativeSSH":nativeLaunchInv,"MacAction":False,"sourceOnlyNotActivated":True})
jsonfile(M/"whole-r2-stage-inverse-r1.json",{"schema":"heading-cold-r2-create-only-stage-source-inverse/1","rootConditionalGrantSHA256":gs,"sourceStageGrant":stageUnbound,"stage":stageInv,"launcher":stageLaunchInv,"CFGByteExact":True,"originalSixControlBindingsByteExact":True,"MacAction":False})
jsonfile(M/"payload-bindings-r1.json",{"schema":"heading-cold-r2-exact21-payload-bindings/1","count":21,"decodedBytes":sum(x["bytes"] for x in newControls),"retainedOriginals":18,"replacements":3,"rows":payloadProof,"noMacMaterialization":True,"conditionalGrantNotNativeActivation":True})
diff(N/"runner-template-to-bound.diff",oldRunner,runner,"reviewed09f225","conditional-bound-r2")
diff(N/"spec-template-to-bound.diff",oldSpec,specBytes,"reviewedfe05","conditional-bound-r2")
diff(T/"remote-template-to-bound.diff",oldRemote,remote,"reviewed82ee","conditional-bound-r2")
diff(T/"launcher-template-to-bound.diff",oldNativeLaunch,nativeLaunch,"reviewed84bef","conditional-bound-r2")
diff(M/"launcher-parent-to-r2.diff",oldStageLaunch,stageLaunch,"actual0b087","r2-stage-unbound")
def readable_stage(b):
    text=b.decode()
    for name in ("CFG","CONTROL_FILES","EXPECTED_COLD_PAYLOAD_NAMES","ORIGINAL_SIX_CONTROLS"):
        value,node=segment(b,name)
        text=text.replace(value,name+" = <OMITTED_LITERAL_BOUND_BY_WHOLE_INVERSE>",1)
    return text.encode()
diff(M/"stage-body-parent-to-r2.diff",readable_stage(oldStage),readable_stage(stage),"actualc9ad-body-literals-omitted","r2-body-literals-omitted")
runtime=[{"path":str(p),"bytes":len(v),"sha256":SHA(v),"gitBlob":GIT(v)} for p,v in files.items() if p.suffix==".py" or p==N/"native-spec-cold-r2.json"]
proof={"schema":"heading-cold-r2-conditional-binding-complete-source-proof/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"state":"FINAL_NATIVE_SOURCE_CONDITIONAL_STAGE_SOURCE_UNBOUND_NO_MAC","rootConditionalGrant":{"path":str(gp),"bytes":len(gb),"sha256":gs},"locatorSupplement":{"path":str(supp),"bytes":len(suppb),"sha256":SHA(suppb)},"runtime":runtime,"wholeInverses":{"runnerSteps":1,"specIndexedFields":len(specChanges),"nativeRemoteSteps":len(remoteInv["steps"]),"nativeSSHSteps":len(nativeLaunchInv["steps"]),"stageSteps":len(stageInv["steps"]),"stageSSHSteps":len(stageLaunchInv["steps"]),"allForwardAndReverseWholeBytesExact":True},"functionBodiesUnchanged":{"nativeRunner":35,"nativeRemote":0,"nativeSSH":4,"sourceStageIncludingNestedAdmission":8,"sourceStageSSH":4},"CFGAndOriginalSixControlsByteExact":True,"payload":{"files":21,"bytes":sum(x["bytes"] for x in newControls),"retainedByteExactOriginals":18,"changedOnlyRunnerSpecGenuineGrant":True},"originalSourcesProtected":True,"sourceInputs":301,"originalContracts":13,"nativeCoreMethods":10,"AppGrammarFiles":3,"AppRuntimeTests":0,"runtimeBoundsUnchanged":{"native":1200,"resolve":180,"test":600,"nativeOuter":1500,"nativeAlarm":1530,"stage":150,"stageOuter":180,"stageAlarm":210},"currentResources":{"MacSourceMiB":[64,256],"MacNativeMiB":[0,0],"separateTemporaryGCPSourceMiB":[256,512]},"futureRequirements":["Exact Root stage grant binding and full fixed-ref readback before one source stage.","Actual successful source stage plus complete independent closure.","Separate explicit Root native activation, original current canonical admission and actual owner holds.","No retry of consumed R1 and no overwrite/reuse of original controls,phases,caches or Root refs."],"frozenConservativePeersUnchanged":True}
jsonfile(N/"source-binding-proof-r1.json",proof)
files[N/"source-binding-generator-r1.py"]=Path(sys.argv[0]).read_bytes()
for p in (N,M,T):p.mkdir(mode=0o755)
rows=[]
for p,b in files.items():
    assert not os.path.lexists(p)
    with p.open("xb") as f:f.write(b);os.fchmod(f.fileno(),0o644)
    assert p.read_bytes()==b
    rows.append({"path":str(p),"bytes":len(b),"sha256":SHA(b),"gitBlob":GIT(b)})
for p,expected in [(rp,SHA(oldRunner)),(sp,SHA(oldSpec)),(remoteP,SHA(oldRemote)),(nativeLaunchP,SHA(oldNativeLaunch)),(stageP,SHA(oldStage)),(stageLaunchP,SHA(oldStageLaunch))]:assert SHA(p.read_bytes())==expected
print(json.dumps({"files":rows,"runtime":runtime,"proofPath":str(N/"source-binding-proof-r1.json"),"sourceOnly":True,"MacInvocations":0,"payloadFiles":21,"payloadBytes":sum(x["bytes"] for x in newControls),"retainedPayloads":18,"functionBodiesExact":proof["functionBodiesUnchanged"]}))
