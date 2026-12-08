from pathlib import Path
import base64,json,hashlib,datetime,os,re
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim")
N=A/"baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3"
Q=N/"actual-complete-readback-r3";Q.mkdir(mode=0o700)
F=Q/"decoded-original-bodies";F.mkdir(mode=0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":blob(b)}
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
rawp=N/"execution/stdout.txt";raw=rawp.read_bytes()
assert len(raw)==7314839 and sha(raw)=="e013d4f835a8f5112f5cfc8dd5cd80cf140de5d239f1a0d4440ea4ead7cd3591"
v=json.loads(raw)
tr=N/"execution/receipt.json";trb=tr.read_bytes();assert sha(trb)=="dc8f1f4bae6dba67167e5e9715b07813799e186a29000b8ef64c9acf84f1c668"
r=json.loads(trb);assert r["allLocalProcessesClosed"] and r["exit"]==0 and r["actualCustodyResult"]["custodyPass"]
assert v["custodyPass"] and v["all11888MembersIndependentlyReadAndMatched"] and v["all11888ManifestNodesCurrentlyExact"]
assert v["nativeAcceptance"] is False and v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
assert len(v["rawFiles"])==39 and v["rawCapturedBytes"]==718799 and len(v["captured22Witnesses"])==22
assert v["completeControlRegularFiles"]==2276 and len(v["completeCurrentControlRows"])==2284
assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] and not x["signalsSent"] for x in v["observations"])
assert len(v["locks"])==3 and all(x["free"] for x in v["locks"])
assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
bitem=v["firstPhysicalBootstrapReceipt"]
assert bitem["bytes"]==1576469 and bitem["sha256"]=="07d584b5b58ec3cfd665cb27142377dc4e12d23d5e37d39cdccc71ddc5ef8bdc"
items=dict(v["rawFiles"]);assert bitem["path"] not in items;items[bitem["path"]]=bitem
assert len(items)==40 and sum(x["bytes"] for x in items.values())==v["totalCapturedBytesIncludingBootstrap"]==2295268
OLD=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp")
OUT=OLD/"evidence/baseline-r4-pcm-tmp-20261208-f4487ab8"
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
assert len(witnesses)==22 and sum(x["bytes"] for x in witnesses.values())==23032
assert witnesses["manifest.json"]["sha256"]=="c8be9daeb10abbf148761ada24bef9c3bba2250ed40179d83a070dcd186c088e"
bootstrap=json.loads(base64.b64decode(bitem["base64"],validate=True))
assert bootstrap["status"]=="SAME_PID_SUPERVISOR_EXEC_INTENT" and len(bootstrap["files"])==14
assert bootstrap["payloadSHA256"]=="5964f8d6b95555985b778894c58413c6e5ab10a9a7a3ff40c81dae8f0601e0cf"
intent=json.loads((N/"root-one-read-invocation-intent-r3.json").read_bytes())
localobs=[]
for label,pid,pgid in [("actual-one-use-launcher",intent["pid"],intent["pgid"]),("actual-ssh",r["pid"],r["pgid"])]:
 row={"label":label,"pid":pid,"pgid":pgid,"signalsSent":False}
 for k,n,group in [("pidAbsent",pid,False),("groupAbsent",pgid,True)]:
  try:(os.killpg if group else os.kill)(n,0);row[k]=False
  except ProcessLookupError:row[k]=True
  except PermissionError:row[k]=False
 localobs.append(row)
proof={"schema":"pinkha.atomic-r4-complete-original-custody-actual-readback/3","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"job":"job_9aba3958a88b","fullOutput":info(rawp),"transport":info(tr),"full40Bodies":rows,"totalRawBodyBytes":2295268,"original39BodiesBytes":718799,"firstPhysicalBootstrapBody":next(x for x in rows if x["firstPhysicalBootstrap"]),"all22OriginalWitnessBodiesComplete":True,"witnessBytes":23032,"originalExportManifestSHA256":witnesses["manifest.json"]["sha256"],"fullArchiveAndLiveCustodyPass":True,"archive":v["archive"],"all198PriorRawBodiesReverified":v["all198RetainedRawBodiesReverified"],"all237BindingsVerified":v["all237OriginalBodiesReverified"],"completeControlNodes":2284,"completeControlFiles":2276,"readerPID":v["readerPID"],"readerPGID":v["readerPGID"],"readerIndependentAbsenceObserved":False,"readerSelfClosureLimitationPreserved":True,"original91NumericObservations":v["observations"],"originalThreeLocks":v["locks"],"independentGCPClosure":localobs,"actualNativeResult":{"counts":v["actualCases"]["counts"],"exit":65,"nativeAcceptance":False},"wrapperBudgetFailure":v["actualWrapperBudgetFailure"],"witnessSemanticsQualified":False,"baselineDisposition":"PENDING_ROOT","candidateExecutionAuthorized":False,"NativeInvocations":0,"archiveCopiedToGCP":False,"resourceRelease":False,"priorFailedReadsPreserved":["job_8c22a7ca4bcf","job_fa408ed16e5f"]}
pp=Q/"complete-original-40-body-readback-r3.json";put(pp,(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode())
wp=Q/"full22-witness-json-bodies-r3.json";put(wp,(json.dumps(witnesses,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"proof":info(pp),"fullWitnessBodies":info(wp),"firstBootstrapBody":proof["firstPhysicalBootstrapBody"],"GCPClosure":localobs,"witnessBodies":witnesses}))
