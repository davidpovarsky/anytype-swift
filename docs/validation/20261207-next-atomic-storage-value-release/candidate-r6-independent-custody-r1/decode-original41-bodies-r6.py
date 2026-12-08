from pathlib import Path
import base64,json,hashlib,datetime,os,re
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim")
N=A/"candidate-r6-independent-custody-r1"
Q=N/"actual-complete-readback-r6";Q.mkdir(mode=0o700)
F=Q/"decoded-original-bodies";F.mkdir(mode=0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":blob(b)}
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
rawp=N/"execution/stdout.txt";raw=rawp.read_bytes()
assert len(raw)==6366723 and sha(raw)=="cec1fbcf3d3b1c020a43deab2513afc6fdc58b3e8b48249eadb5e114fffa8c88"
v=json.loads(raw)
tr=N/"execution/receipt.json";trb=tr.read_bytes();assert sha(trb)=="e4ca208e1debb6d8950e19c10b0d50d22d84bf1acbbafe73d995d2d725e31bcc"
r=json.loads(trb);assert r["allLocalProcessesClosed"] and r["exit"]==0 and r["actualCustodyResult"]["custodyPass"]
assert v["custodyPass"] and v["all9949MembersIndependentlyReadAndMatched"] and v["all9949ManifestNodesCurrentlyExact"]
assert v["nativeAcceptance"] is True and v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
assert len(v["rawFiles"])==40 and v["rawCapturedBytes"]==746675 and len(v["captured22Witnesses"])==22
assert v["completeControlRegularFiles"]==337 and len(v["completeCurrentControlRows"])==345
assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] and not x["signalsSent"] for x in v["observations"])
assert len(v["locks"])==3 and all(x["free"] for x in v["locks"])
assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
bitem=v["firstPhysicalBootstrapReceipt"]
assert bitem["bytes"]==1798788 and bitem["sha256"]=="944aaeba862dd40542ccba27e3480bb1b87e7c10c4afdb580ded0815b13f9b8c"
items=dict(v["rawFiles"]);assert bitem["path"] not in items;items[bitem["path"]]=bitem
assert len(items)==41 and sum(x["bytes"] for x in items.values())==v["totalCapturedBytesIncludingBootstrap"]==2545463
OLD=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity")
OUT=OLD/"evidence/candidate-r6-controller-identity-20261208-f4487ab8"
rows=[];witnesses={};manifest=None
for index,(path,item) in enumerate(sorted(items.items())):
 p=Path(path);assert p.is_relative_to(OLD) and item["path"]==path
 b=base64.b64decode(item["base64"],validate=True)
 assert len(b)==item["bytes"] and sha(b)==item["sha256"]
 meta=v["completeCurrentControlRows"][p.relative_to(OLD).as_posix()]
 assert meta["type"]=="file" and meta["sha256"]==sha(b) and meta["size"]==len(b) and meta["uid"]==501
 name=f"{index:02d}-"+p.name;assert re.fullmatch("[A-Za-z0-9._-]+",name)
 q=F/name;local=put(q,b)
 row={"originalPath":path,"metadata":meta,"local":local,"firstPhysicalBootstrap":path==bitem["path"]}
 rows.append(row)
 if path in v["captured22Witnesses"]:
  assert item==v["captured22Witnesses"][path]
  w=json.loads(b);witnesses[p.name]={"path":path,"bytes":len(b),"sha256":sha(b),"body":w,"local":local}
  if p.name=="manifest.json":manifest=w
assert len(witnesses)==22 and sum(x["bytes"] for x in witnesses.values())==23016
assert witnesses["manifest.json"]["sha256"]=="1bae897a5ed356a51cab58da8e45fb6026724c7eda86ad2a1ff73208a3768e4e"
bootstrap=json.loads(base64.b64decode(bitem["base64"],validate=True))
assert bootstrap["status"]=="SAME_PID_SUPERVISOR_EXEC_INTENT" and len(bootstrap["files"])==15
assert bootstrap["payloadSHA256"]=="c03704c92ded52232c736e82d0b415e1cccb7b2ee594584b55e2893804f184c3"
intent=json.loads((N/"root-one-read-invocation-intent-r6.json").read_bytes())
localobs=[]
for label,pid,pgid in [("actual-one-use-launcher",intent["pid"],intent["pgid"]),("actual-ssh",r["pid"],r["pgid"])]:
 row={"label":label,"pid":pid,"pgid":pgid,"signalsSent":False}
 for k,n,group in [("pidAbsent",pid,False),("groupAbsent",pgid,True)]:
  try:(os.killpg if group else os.kill)(n,0);row[k]=False
  except ProcessLookupError:row[k]=True
  except PermissionError:row[k]=False
 localobs.append(row)
proof={"schema":"pinkha.atomic-candidate-r6-complete-original-custody-actual-readback/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"job":"job_a1fda887fc5f","fullOutput":info(rawp),"transport":info(tr),"full41Bodies":rows,"totalRawBodyBytes":2545463,"original40BodiesBytes":746675,"firstPhysicalBootstrapBody":next(x for x in rows if x["firstPhysicalBootstrap"]),"all22OriginalWitnessBodiesComplete":True,"witnessBytes":23016,"originalExportManifestSHA256":witnesses["manifest.json"]["sha256"],"fullArchiveAndLiveCustodyPass":True,"archive":v["archive"],"all198PriorRawBodiesReverified":v["all198RetainedRawBodiesReverified"],"all238BindingsVerified":v["all238OriginalBodiesReverified"],"completeControlNodes":345,"completeControlFiles":337,"readerPID":v["readerPID"],"readerPGID":v["readerPGID"],"readerIndependentAbsenceObserved":False,"readerSelfClosureLimitationPreserved":True,"original91NumericObservations":v["observations"],"originalThreeLocks":v["locks"],"independentGCPClosure":localobs,"actualNativeResult":{"counts":v["actualCases"]["counts"],"exit":0,"nativeAcceptance":True},"wrapperBudgetObservation":v["actualWrapperBudgetObservation"],"witnessSemanticsQualified":False,"baselineDisposition":"ROOT_ACCEPTED_QUALIFIED_FAILING_BASELINE_0397","candidateAcceptance":"PENDING_ROOT_AND_COMPLETE_WITNESS_SEMANTICS","candidateExecutionAuthorized":False,"NativeInvocations":0,"archiveCopiedToGCP":False,"resourceRelease":False,"priorBaselineFailuresPreserved":True,"priorCandidateBootstrapFailurePreserved":True}
pp=Q/"complete-original-41-body-readback-r6.json";put(pp,(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode())
wp=Q/"full22-witness-json-bodies-r6.json";put(wp,(json.dumps(witnesses,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"proof":info(pp),"fullWitnessBodies":info(wp),"firstBootstrapBody":proof["firstPhysicalBootstrapBody"],"GCPClosure":localobs,"witnessBodies":witnesses}))
