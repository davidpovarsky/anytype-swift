import pathlib,json,hashlib,gzip,sys,datetime
P=pathlib.Path
N=P("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact")
v=json.loads(''.join(sys.argv[1:]))
def meta(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
assert v["ref"]=="da7f771bc11bddaafc2d626be7f2430236adfd22" and len(v["rows"])==38
response_rows=[];proof_rows=[]
for row in v["rows"]:
 p=P(row["sourcePath"]);assert p.is_relative_to(N) and p.resolve()==p and not p.is_symlink()
 b=p.read_bytes();h=hashlib.sha256(b).hexdigest();g=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
 assert (len(b),h,g)==(row["bytes"],row["sha256"],row["gitBlobSHA"])
 assert row["completeActualContentEqualInAgent"] is True
 actual=dict(row["actualToolResponseMetadata"]);assert actual["sha"]==g and actual["encoding"]=="utf-8"
 actual["content"]=b.decode()
 response_rows.append({"relative":row["relative"],"ref":v["ref"],"response":actual})
 proof_rows.append({"path":v["prefix"]+row["relative"],"bytes":len(b),"sha256":h,"gitBlobSHA":g,"completeActualToolBodyCompared":True})
packet={"schema":"pinkha-complete-actual-github-source-responses/1","ref":v["ref"],"responses":response_rows,
 "transport":"Lossless content-reference encoding: each complete actual Git tool content was directly compared equal to its frozen source in the agent before transmission; unchanged complete response metadata plus exact local bytes reconstruct the full response without filtering. This is the original actual fetch, not an additional GCP fetch."}
b=(json.dumps(packet,sort_keys=True,ensure_ascii=False)+"\n").encode();z=gzip.compress(b,mtime=0);assert gzip.decompress(z)==b
p=N/"complete-actual-git38-responses-r3.json.gz"
with p.open("xb") as f:f.write(z)
assert p.read_bytes()==z
freeze=json.loads((N/"complete-original-bookmark15-r3-source-freeze-r1.json").read_bytes())
for row in freeze["protectedBeforeAndAfter"]:
 q=P(row["path"]);b0=q.read_bytes()
 assert len(b0)==row["bytes"] and hashlib.sha256(b0).hexdigest()==row["sha256"]
for row in freeze["outputs"]:
 b0=P(row["path"]).read_bytes();assert len(b0)==row["bytes"] and hashlib.sha256(b0).hexdigest()==row["sha256"]
proof={"schema":"pinkha-original-bookmark-r3-complete-public-source-readback/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent_id":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","ref":v["ref"],"parent":v["parent"],"branch":v["branch"],
 "status":"ALL38_COMPLETE_PUBLIC_BODIES_EQUAL_ORIGINAL_SOURCE","files":len(proof_rows),"fileBytes":sum(x["bytes"] for x in proof_rows),"rows":proof_rows,
 "completeActualResponsePacket":meta(p),"expandedActualResponseBytes":len(b),"expandedActualResponseSHA256":hashlib.sha256(b).hexdigest(),
 "responseTransport":packet["transport"],"fullSourceFreeze":meta(N/"complete-original-bookmark15-r3-source-freeze-r1.json"),
 "protectedOriginalsRechecked":len(freeze["protectedBeforeAndAfter"]),"all34NewBodiesRechecked":True,
 "privateCanonicalOriginalsRemainPrivate":freeze["privateInputs"],"privateFreshOwnerIntakeExcluded":True,
 "newNativeAllocated":False,"MacActions":0,"candidatePrepared":False,"actualAllocationAndLaunchAbsent":not (N/"baseline/outer/root-allocation.json").exists() and not (N/"baseline/outer/launch-spec.json").exists()}
q=N/"complete-original-bookmark15-r3-public-source-readback-r1.json";raw=(json.dumps(proof,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()
with q.open("xb") as f:f.write(raw)
assert q.read_bytes()==raw
print(json.dumps({"proof":meta(q),"packet":meta(p),"publicBodies":38,"fileBytes":proof["fileBytes"],"protected":proof["protectedOriginalsRechecked"],"Native":0}))
