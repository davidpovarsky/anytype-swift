import pathlib,json,hashlib,stat,base64,zlib,re,datetime
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
E=B/"pdf-shared-documents-core18-native-preparation-r1"
W=E/"source-stage-bound-r1";I=W/"independent-r1";G=E/"git-inputs-r1"
R=B/"root-shared18-actual-source-custody-review-r1";R.mkdir(exist_ok=True)
seen={}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,expected=None):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat()
 assert(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 m={"path":str(p),"bytes":len(b),"sha256":sha(b)}
 if expected:
  for k in ["bytes","sha256"]:
   if k in expected:assert m[k]==expected[k],(str(p),k)
 seen[str(p)]=m
 return b
def js(p,expected=None):return json.loads(read(p,expected))
outcome=js(I/"complete-original-full-source-read-outcome-r1.json",{"bytes":6035,"sha256":"b1ab3c66cc95396242237d3968720d77ba0d3af27077d4ad081a9b4b407b689c"})
assert outcome["actualExit"]==0 and outcome["job"]=="job_c7eb55455505" and outcome["actualSeconds"]==3.67
for x in outcome["allOriginalBodies"]+[outcome[k] for k in ["gcpClosure","rootDisposition","sourceFreeze","sourceGrant"]]:read(x["path"],x)
raw=read(I/"source-full-package-freeze-r1.json",{"bytes":2421654,"sha256":"0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8"})
source=json.loads(raw)
freeze=js(W/"native-source-freeze-r1.json",{"bytes":188287,"sha256":"154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a"})
proofRaw=read(I/"source-independent-closure-r1.json",{"bytes":13549,"sha256":"cc99a84bd537b4174946e6717596ebc500bb305785b4dc1159f587beeb1b13ed"})
proof=json.loads(proofRaw)
transport=js(I/"source-independent-read-r1-transport.json")
assert transport["state"]=="closed" and transport["exitCode"]==0 and not transport.get("error") and transport["registeredBeforeUnmask"]
assert transport["remoteSourceSHA256"]=="488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0"
wire=read(transport["stdout"]["path"],transport["stdout"]);assert len(wire)==392534 and len(wire)<=3145728
assert read(transport["stderr"]["path"],transport["stderr"])==b""
value=json.loads(wire)
assert value["proof"]==proof and value["bytes"]==len(proofRaw) and value["sha256"]==sha(proofRaw)
assert(json.dumps(value["proof"],sort_keys=True,indent=2)+"\n").encode()==proofRaw
envelope=value["sourceReceiptGzip"]
assert set(envelope)=={"codec","rawBytes","rawSHA256","compressedBytes","compressedSHA256","base64"} and envelope["codec"]=="gzip"
assert type(envelope["rawBytes"])is int and envelope["rawBytes"]==len(raw) and envelope["rawSHA256"]==sha(raw)
compressed=base64.b64decode(envelope["base64"],validate=True)
assert len(compressed)==envelope["compressedBytes"]==286529 and sha(compressed)==envelope["compressedSHA256"]
decoder=zlib.decompressobj(wbits=31);decoded=decoder.decompress(compressed,len(raw)+1)
assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and decoded==raw
sourceCommit="9585573de71ff804c0f8ac39e442761c23e2340a"
assert source["source"]==freeze["source"]==proof["source"]==transport["source"]==sourceCommit
assert source["status"]=="SOURCE_PREPARED" and source["sourcePrepared"] and source["allOwnedChildrenClosed"]
assert source["sourceOnly"] and freeze["sourceOnly"] and freeze["native"]==0 and not source["nativeDispatched"] and not source["cacheReadOrMutation"]
assert source["controllerPID"]==source["controllerPGID"]==72138
assert source["sourceCount"]==freeze["sourceCount"]==proof["sourceInputs"]==302
assert source["sourceBytes"]==freeze["sourceBytes"]==proof["sourceBytes"]==3670768
assert source["sourceManifest"]==freeze["sourceManifest"] and len(freeze["sourceGitBindings"])==302
mapRaw=read(G/"candidate-original-full-package-git-map-r1.json",{"bytes":76682,"sha256":"cbf9096c65f04e83913bd827786df6614fbb71b20d6167e3e0cd5e5e29d99b6d"})
mapping=json.loads(mapRaw)
assert mapping["source"]==sourceCommit and mapping["nonTruncated"] and mapping["totalTrackedInputs"]==302
rows=mapping["trackedInputs"];assert len(rows)==302 and len({x["path"] for x in rows})==302
assert set(x["path"] for x in rows)==set(freeze["sourceManifest"])==set(freeze["sourceGitBindings"])
for row in rows:
 g=freeze["sourceGitBindings"][row["path"]];m=freeze["sourceManifest"][row["path"]]
 assert g["source"]==sourceCommit and g["gitBlob"]==row["oid"] and g["gitMode"]==row["mode"] and g["literalBytes"]==row["bytes"]
 if row["mode"]!="120000":
  assert g["literalBytes"]==m["size"] and g["literalSHA256"]==m["sha256"]
  assert g["filesystemMode"]==(0o755 if row["mode"]=="100755" else 0o644)
contracts=js(G/"complete-six-original-shared-contracts-r1.json")
assert len(contracts["rows"])==len(freeze["originalContracts"])==source["originalContractsCount"]==proof["originalContracts"]==6
for row in contracts["rows"]:
 a=freeze["originalContracts"][row["path"]]
 for k in ["bytes","sha256","gitBlob","ref"]:assert a[k]==row[k]
 b=read(G/sourceCommit/row["path"],row);assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
for p in sorted((G/sourceCommit).rglob("*")):
 if p.is_file():
  rel=str(p.relative_to(G/sourceCommit));g=freeze["sourceGitBindings"][rel];b=read(p)
  assert len(b)==g["literalBytes"] and sha(b)==g["literalSHA256"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==g["gitBlob"]
methodMap=js(G/"original-shared18-method-map-r1.json",{"bytes":5356,"sha256":"6012dd8c831be8af21c0ff7633661a3885fd7bf644f714c29d79a3728689be32"})
actualMethods=[]
assert methodMap["count"]==18 and not methodMap["baselineRequired"] and methodMap["candidateOnly"]
for x in methodMap["fixtures"]:
 b=read(G/sourceCommit/x["repoPath"],x);names=re.findall(r"^\s*func\s+(test\w+)\s*\(",b.decode(),re.M)
 actual=[x["className"]+"."+name for name in names];assert sorted(actual)==sorted(x["methods"]);actualMethods.extend(actual)
assert sorted(actualMethods)==sorted(methodMap["methods"]) and len(actualMethods)==18
assert source["parentBefore"]==source["parentAfter"]==proof["parentBeforeAndAfter"]=={"head":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","status":"?? .storage-pin\n"}
assert source["parentPinBefore"]==source["parentPinAfter"] and source["parentPinAfter"]["bytes"]==433 and source["parentPinAfter"]["sha256"]=="43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189"
assert freeze["priorExcerptFindPointersBefore"]==freeze["priorExcerptFindPointersAfter"] and len(freeze["priorExcerptFindPointersAfter"])==4
assert source["oldPointersUnchanged"] and proof["oldPointersUnchanged"] and proof["priorExcerptFindPointerCount"]==4
assert len(source["steps"])==23 and len(proof["historicalChildren"])==23
for x,y in zip(source["steps"],proof["historicalChildren"]):
 assert x["pid"]==y["pid"] and x["pgid"]==y["pgid"] and x["closure"]==y["closure"] and x["exitCode"]==0
 c=x["closure"];assert c["verified"] and c["reaped"] and c["signalAuthorityRetired"] and c["pidState"]==c["groupState"]=="ESRCH"
expected=[(72138,72138)]+[(x["pid"],x["pgid"]) for x in source["steps"]]
assert [(x["pid"],x["pgid"]) for x in proof["currentNumericObservations"]]==expected
assert len(expected)==24 and proof["allCurrentNumericObservationsAbsent"] and proof["currentNumericObservationsAuthorizeNoSignal"]
assert all(x["pidState"]==x["groupState"]=="ESRCH" and x["groupMembers"]==[] and x["notSignalAuthority"] for x in proof["currentNumericObservations"])
assert len(proof["locks"])==2 and all(x["free"] for x in proof["locks"])
assert not proof["nativeDispatched"] and not proof["grammarDispatched"] and not proof["cacheReadOrMutation"]
assert source["admission"]["freeDisk"]>=source["admission"]["requiredDisk"]
assert source["admission"]["availableMemory"]>=source["admission"]["requiredMemory"]
for p in [I/"original-full-reader-gcp-closure-r1.json",W/"source-stage-original-gcp-closure-r1.json"]:
 v=js(p);field="allAbsent" if p.parent==I else "allOriginalGCPNumericIdentitiesAbsent";assert v[field] is True and all(x["pidState"]==x["groupState"]=="ESRCH" for x in v["observations"])
stageTransport=js(W/"source-full-package-freeze-r1-transport.json",{"bytes":2808,"sha256":"afd1f4b336dd565178b638ca2fb1d7b7e3c8c30191d5c9e6351dfa1e245b04c5"})
assert stageTransport["exitCode"]==0 and stageTransport["transportClosure"]["verified"]
assert transport["transportClosure"]["verified"] and transport["transportClosure"]["reaped"]
for p,x in list(seen.items()):read(p,x)
review={"schema":"pinkha-root-shared18-complete-source-custody-independent-disposition/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","task":"1221293779665760","verdict":"ORIGINAL_FULL_SOURCE_STAGE_AND_POSTSTAGE_CUSTODY_QUALIFIED","source":sourceCommit,"fullOriginalInputs":list(seen.values()),"uniqueFullFiles":len(seen),"uniqueFullBytes":sum(x["bytes"] for x in seen.values()),"completeCurrentRawReceipt":seen[str(I/"source-full-package-freeze-r1.json")],"completeCurrentWire":seen[str(I/"source-independent-read-r1-stdout.bin")],"wire":{"rawBytes":len(raw),"compressedBytes":len(compressed),"wireBytes":len(wire),"unchangedWireCapBytes":3145728,"independentlyDecodedWholeRawExact":True,"wholeProofJSONAndBytesExact":True},"sourceScope":{"files":302,"bytes":3670768,"originalContracts":6,"all302FullGitModeBlobLiteralBindingsEqual":True,"originalGCPBodiesRead":8,"fixtureMethods":18,"originalTests":8,"newTests":10},"closure":{"historicalChildren":23,"MacOriginalNumericIdentities":24,"allAbsentAtOriginalRead":True,"locksFree":2,"originalGCPStageAndReaderGroupsClosed":True,"currentObservationAuthorizesNoSignal":True},"preservation":{"parentPointers":4,"originalParentBeforeAfterEqual":True,"parentStoragePinBytes":433,"cacheReadOrMutation":False,"sourceStageReplayed":False},"limits":{"actualMacCallsByReviewer":0,"actualNativeInvocations":0,"actualGrammarInvocations":0,"newControlSuiteExecutions":0,"parentGit":"HISTORICAL_SOURCE_PHASE_NOT_FRESH_GIT","remoteReaderSelfAbsence":"NOT_INDEPENDENTLY_OBSERVED","physicalMacBodies":"All302+6 full bodies independently reread by the original frozen Mac reader; this Root review fully reads and qualifies its complete raw receipt and all exact maps, without another Mac observer.","foreignResources":"Retained; no foreign lease, cached worktree, producer or process release.","native18":"NOT_RUN; separate Root grant and current original live admission required."},"classification":"Own disposition and exact hashes only; complete raw foreign canonical bodies remain private.","NativeAuthorizedByThisReview":False,"productAcceptance":False}
p=R/"root-complete-original-shared18-source-custody-disposition-r1.json";b=(json.dumps(review,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
with p.open("xb") as f:f.write(b)
print(json.dumps({"path":str(p),"bytes":len(b),"sha256":sha(b),"fullFiles":len(seen),"fullBytes":review["uniqueFullBytes"],"sourceFiles":302,"methods":18,"verdict":review["verdict"]}))
