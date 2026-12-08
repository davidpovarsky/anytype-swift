from pathlib import Path
import base64,json,hashlib,datetime,os,re
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
N=A/"candidate-r5-independent-custody-r1"
Q=N/"actual-complete-readback-r1";Q.mkdir(mode=0o700)
F=Q/"decoded-original-bodies";F.mkdir(mode=0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":blob(b)}
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
rawp=N/"execution/stdout.txt";raw=rawp.read_bytes()
assert len(raw)==6774954 and sha(raw)=="a18603e7f8eacd8f0d5b662758e831445235d3b2022cf5308b7c7abb845bbebb"
v=json.loads(raw)
tr=N/"execution/receipt.json";trb=tr.read_bytes();assert sha(trb)=="c1b8608574faffd2dd4936dcfc22f1bdf72715599bfa83a2f320f529f0120e6e"
r=json.loads(trb);assert r["allLocalProcessesClosed"] and r["exit"]==0 and r["actualCustodyResult"]["custodyPass"]
assert v["custodyPass"] and v["all10091MembersIndependentlyReadAndMatched"] and v["all10091ManifestNodesCurrentlyExact"]
assert v["nativeAcceptance"] is True and v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
assert len(v["rawFiles"])==87 and v["rawCapturedBytes"]==987325 and len(v["captured64Witnesses"])==64
assert v["completeControlRegularFiles"]==452 and len(v["completeCurrentControlRows"])==460
assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] and not x["signalsSent"] for x in v["observations"])
assert len(v["locks"])==3 and all(x["free"] for x in v["locks"])
assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
bitem=v["firstPhysicalBootstrapReceipt"]
assert bitem["bytes"]==1715922 and bitem["sha256"]=="ed6b5fda9818f107758de069d1e87cfe69ab485cfdf442f115f9d89ec2381e36"
items=dict(v["rawFiles"]);assert bitem["path"] not in items;items[bitem["path"]]=bitem
assert len(items)==88 and sum(x["bytes"] for x in items.values())==v["totalCapturedBytesIncludingBootstrap"]==2703247
OLD=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5")
OUT=OLD/"evidence/core40-candidate-r5-20261208"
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
 if path in v["captured64Witnesses"]:
  assert item==v["captured64Witnesses"][path]
  w=b.decode("utf-8");witnesses[p.name]={"path":path,"bytes":len(b),"sha256":sha(b),"body":w,"format":"utf-8","local":local}
  if p.name=="manifest.json":manifest=json.loads(w)
assert len(witnesses)==64 and sum(x["bytes"] for x in witnesses.values())==47239
assert witnesses["manifest.json"]["sha256"]=="2222a0c328674e65609c47f1c1bc3d48b53b6703bdb1653186aa0a5b0d155754"
bootstrap=json.loads(base64.b64decode(bitem["base64"],validate=True))
assert bootstrap["status"]=="SAME_PID_SUPERVISOR_EXEC_INTENT" and len(bootstrap["files"])==20
assert bootstrap["payloadSHA256"]=="25f08323431db8f2161611b815edebeedc9d6a88dd3dcb76e7a277297581143e"
intent=json.loads((N/"root-one-custody-read-invocation-intent-r1.json").read_bytes())
localobs=[]
for label,pid,pgid in [("actual-one-use-launcher",intent["pid"],intent["pgid"]),("actual-ssh",r["pid"],r["pgid"])]:
 row={"label":label,"pid":pid,"pgid":pgid,"signalsSent":False}
 for k,n,group in [("pidAbsent",pid,False),("groupAbsent",pgid,True)]:
  try:(os.killpg if group else os.kill)(n,0);row[k]=False
  except ProcessLookupError:row[k]=True
  except PermissionError:row[k]=False
 localobs.append(row)
proof={"schema":"pinkha.core40-r5-complete-original-custody-actual-readback/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"job":"job_04c67a5e9c46","fullOutput":info(rawp),"transport":info(tr),"full88Bodies":rows,"totalRawBodyBytes":2703247,"original87BodiesBytes":987325,"firstPhysicalBootstrapBody":next(x for x in rows if x["firstPhysicalBootstrap"]),"all64OriginalWitnessBodiesComplete":True,"witnessBytes":47239,"originalExportManifestSHA256":witnesses["manifest.json"]["sha256"],"fullArchiveAndLiveCustodyPass":True,"archive":v["archive"],"all198PriorRawBodiesReverified":v["all198RetainedRawBodiesReverified"],"all285BindingsVerified":v["all285OriginalBodiesReverified"],"completeControlNodes":460,"completeControlFiles":452,"readerPID":v["readerPID"],"readerPGID":v["readerPGID"],"readerIndependentAbsenceObserved":False,"readerSelfClosureLimitationPreserved":True,"original91NumericObservations":v["observations"],"originalThreeLocks":v["locks"],"independentGCPClosure":localobs,"actualNativeResult":{"counts":v["actualCases"]["counts"],"exit":0,"nativeAcceptance":True},"wrapperBudgetFailure":v["actualWrapperBudgetFailure"],"witnessSemanticsQualified":False,"baselineDisposition":"ACCEPTED_FAILED_INCOMPLETE_FOR_INDEPENDENT_CANDIDATE_ONLY","comparativeBaselineQualified":False,"metadataRestorationQualified":False,"independentExtendedAttributesClaimed":False,"candidateExecutionAuthorized":False,"NativeInvocations":0,"archiveCopiedToGCP":False,"resourceRelease":False,"priorFailedReadsPreserved":[],"priorActualNativeFailuresPreserved":True,"actualNativeJob":"job_f1c47ee3e366","actualNativeOuterExit":1}
pp=Q/"complete-original-88-body-readback-r1.json";put(pp,(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode())
wp=Q/"full64-witness-utf8-bodies-r1.json";put(wp,(json.dumps(witnesses,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"proof":info(pp),"fullWitnessBodies":info(wp),"firstBootstrapBody":proof["firstPhysicalBootstrapBody"],"GCPClosure":localobs,"witnessCount":len(witnesses),"witnessBytes":sum(x["bytes"] for x in witnesses.values())}))
