from pathlib import Path
import ast,datetime,hashlib,json,os,socket,stat
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim")
P=A/"baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3"
N=A/"candidate-r6-independent-custody-r1"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
b=AUTHOR.read_bytes();assert hashlib.sha256(b).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names=["sha","blob","ident","read","info","encoded","transform","functions","reviews"];t=b.decode()
selected=[ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==0
grant=N/"root-one-original-atomic-candidate-r6-custody-read-r1.json";gb=read(grant)
assert len(gb)==5313 and sha(gb)=="ff12cb8090e6fb90287099eef4ec4fff579c3392188a8d5483efb2d995eaa38f"
g=json.loads(gb)
assert g["schema"]=="pinkha.root-one-original-atomic-candidate-r6-custody-read/1"
assert g["automaticRetry"] is False and g["newNative"] is False and g["ownershipRelease"] is False and g["physicalDeletion"] is False
assert g["ownerAgent"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and g["ownerRun"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert g["actualNativeJob"]=="job_e9b8885e40b2" and g["actualRawReadJob"]=="job_ec138bf7534b"
assert g["sourceResourceMiB"]==[160,256] and g["originalBounds"]["proposedSentinelSeconds"]==570
p=N/"launch-current-originals-r1.template.py";old=read(p)
assert len(old)==11748 and sha(old)=="c4c877327d7c0b68d8f82b7e7e7855675bca64d97d9405727bf2376d984a1ecb"
new,lp=transform(p,old,[("UNBOUND_SEPARATE_ROOT_ATOMIC_CANDIDATE_R6_CUSTODY_R1_GRANT",sha(gb),1)])
assert functions(new)==functions(old) and len(functions(new))==3
ip=P/"authorized-one-custody-read-invocation-r3.template.py";inv=read(ip)
assert len(inv)==1963 and sha(inv)=="c6ba83563de58406e3c36039eaf44cb64f224f37ef30c28499419df1a7598a04"
ops=[
 ('P=pathlib.Path('+json.dumps(str(P))+')','P=pathlib.Path('+json.dumps(str(N))+')',1),
 ('"authorized-one-custody-read-invocation-r3.py"','"authorized-one-custody-read-invocation-r6.py"',1),
 ('"read-current-originals-r3.py"','"read-current-originals-r1.py"',1),
 ('"a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"','"8975cef6790125ba2706d1a001314b31401252f895c41b188e610794b52095c2"',1),
 ('"launch-current-originals-r3.py"','"launch-current-originals-r1.py"',2),
 ('"37a640d2fe5cb1cb68e997f9a41684df0be5016c401442addc8c9b13275ffae3"','"'+sha(new)+'"',1),
 ('"whole-original-bootstrap-receipt-inverse-r3.json"','"whole-original-candidate-custody-inverse-r1.json"',1),
 ('"3b2dc36a36c9455d59f3dd7c79acf06dd6ba00b38b3446882d416cf0d57e471b"','"a00a2e2e463c30ff78736a75891eb9c986d5520f47674388f1375ba6276c942e"',1),
 ('"root-one-original-atomic-r4-custody-read-r3.json"','"root-one-original-atomic-candidate-r6-custody-read-r1.json"',1),
 ('fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2',sha(gb),3),
 ('"root-one-read-invocation-intent-r3.json"','"root-one-read-invocation-intent-r6.json"',2),
 ('"job_ca713065e43d"','"job_e9b8885e40b2"',1)]
new_inv,iv=transform(ip,inv,ops);ast.parse(new);ast.parse(new_inv)
assert len(functions(new_inv))==len(functions(inv))==0
def normalized_literals(raw):
 t=ast.parse(raw)
 for n in ast.walk(t):
  if isinstance(n,ast.Constant) and isinstance(n.value,str):n.value="__LITERAL__"
 return ast.dump(t,include_attributes=False)
assert normalized_literals(new_inv)==normalized_literals(inv)
for name in ["execution","root-one-read-invocation-intent-r6.json","authorized-one-custody-read-invocation-r6.py","launch-current-originals-r1.py","authorized-one-custody-read-invocation-r6.template.py","root-grant-and-one-use-binding-r6.json","author-root-grant-one-use-binding-r6.py","one-use-custody-publication-input-r6.json"]:
 assert not os.path.lexists(N/name),name
reader=N/"read-current-originals-r1.py";rb=read(reader)
assert len(rb)==72220 and sha(rb)=="8975cef6790125ba2706d1a001314b31401252f895c41b188e610794b52095c2"
inverse=N/"whole-original-candidate-custody-inverse-r1.json";ib=read(inverse)
assert len(ib)==302994 and sha(ib)=="a00a2e2e463c30ff78736a75891eb9c986d5520f47674388f1375ba6276c942e"
copies=[]
for key in ["independentCompleteSourceReview","independentWholeInverseProof","currentRoleAuthority"]:
 row=g[key];src=Path(row["path"]);data=read(src)
 assert len(data)==row["bytes"] and sha(data)==row["sha256"]
 dest=N/"root-one-read-prerequisites-r6"/src.name
 copies.append((key,src,dest,data))
proof={"schema":"pinkha.atomic-candidate-r6-original-custody-exact-grant-and-one-use-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grant":info(grant,gb),"reader":info(reader,rb),"launcherWholeInverse":lp,"invokerWholeInverse":iv,"launcherFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()},"originalOneUseLifecycleASTExactExceptStringLiterals":True,"originalO_EXCLExecLifecycleUnchanged":True,"invokerParent":info(ip,inv),"sourceReadbackSHA256":"bc2913dfd1a3463c0eba011942290ee232b2358f8241f647b53fb6b89b3a137f","currentRoleAuthority":g["currentRoleAuthority"],"historicalF55InputUnchanged":True,"originalPeerSourceAndProof":{k:info(src,data) for k,src,dest,data in copies},"noInvocationYet":True,"automaticRetry":False,"NativeInvocations":0,"resourceRelease":False,"actual10NativePassAndPriorBaselineFailuresPreserved":True,"archiveAndWitnessSemanticQualificationPending":True}
outputs=[
("launch-current-originals-r1.py",new),
("authorized-one-custody-read-invocation-r6.template.py",new_inv),
("root-grant-and-one-use-binding-r6.json",encoded(proof)),
("author-root-grant-one-use-binding-r6.py",Path(__file__).read_bytes())]
(N/"root-one-read-prerequisites-r6").mkdir(mode=0o700)
for key,src,dest,data in copies:
 with dest.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
 assert read(src)==data==read(dest)
for name,body in outputs:
 q=N/name
 with q.open("xb") as f:f.write(body);f.flush();os.fsync(f.fileno())
 assert read(q)==body
assert read(p)==old and read(ip)==inv and read(reader)==rb and read(grant)==gb and read(inverse)==ib
rows=[info(N/name,body) for name,body in outputs]+[info(grant,gb)]+[info(dest,data) for key,src,dest,data in copies]
publication={"schema":"pinkha.atomic-candidate-r6-one-custody-read-publication-input/1","parentCommit":"6c554eebc4e7b57fa3f8f2bef8ef50b00117c8f9","rows":rows,"noInvocationYet":True,"NativeInvocations":0,"resourceRelease":False}
pi=N/"one-use-custody-publication-input-r6.json"
with pi.open("xb") as f:f.write(encoded(publication));f.flush();os.fsync(f.fileno())
print(json.dumps({"boundLauncher":info(N/"launch-current-originals-r1.py",new),"oneUseInvoker":info(N/"authorized-one-custody-read-invocation-r6.template.py",new_inv),"invokerFullSource":new_inv.decode(),"bindingProof":info(N/"root-grant-and-one-use-binding-r6.json"),"launcherOperations":1,"invokerOperations":len(ops),"noInvocationYet":True,"runtimeHelpersUnchanged":3,"publicationInput":info(pi),"publicationRows":rows+[info(pi)],"totalPublicationBytes":sum(x["bytes"] for x in rows)+len(read(pi))}))
