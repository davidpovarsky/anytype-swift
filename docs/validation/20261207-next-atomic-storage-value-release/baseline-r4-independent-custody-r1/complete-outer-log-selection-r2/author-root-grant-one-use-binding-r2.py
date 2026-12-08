from pathlib import Path
import ast,base64,datetime,hashlib,json,os,socket,stat
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim")
D=A/"baseline-r4-independent-custody-r1";N=D/"complete-outer-log-selection-r2"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
ar=AUTHOR.read_bytes();assert hashlib.sha256(ar).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names=["sha","blob","ident","read","info","encoded","transform","functions","reviews"]
s=ar.decode();selected=[ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==0
grant=N/"root-one-original-atomic-r4-custody-read-r2.json";gb=read(grant)
assert len(gb)==6640 and sha(gb)=="f365bf97a61e19bbfa515f16cac218d6b9a0056827139aec17a9a3fcc1af8da4"
g=json.loads(gb);assert g["authorized"] is True and g["attempts"]==1 and g["automaticRetry"] is False
assert g["agent"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and g["run"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert g["candidateExecutionAuthorized"] is False and g["resourceReleaseAuthorized"] is False
p=N/"launch-current-originals-r2.template.py";old=read(p);assert sha(old)=="537c233ba088f518de68f7b5cbf12be93b6a569427c951aa885ef44132353459"
new,lp=transform(p,old,[("UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R2_GRANT",sha(gb),1)])
assert functions(new)==functions(old) and len(functions(new))==3
ip=D/"authorized-one-custody-read-invocation-r4.template.py";inv=read(ip)
assert len(inv)==1926
assert sha(inv)=="c6cbd1d03bdb21a4ae98af57f0334982898b43f5c3083ea62dc3b6253efa8dd4"
ops=[
 ('P=pathlib.Path('+json.dumps(str(D))+')','P=pathlib.Path('+json.dumps(str(N))+')',1),
 ('"authorized-one-custody-read-invocation-r1.py"','"authorized-one-custody-read-invocation-r2.py"',1),
 ('"read-current-originals-r1.py"','"read-current-originals-r2.py"',1),
 ('"94ea0fbbf0f40823fa2e770b32758465332bbdc507470d4fbf5a79c00f14ad66"','"06961bdb605e745926a704f54754cf2a602121faccaec766c187715e71cec1e2"',1),
 ('"launch-current-originals-r1.py"','"launch-current-originals-r2.py"',2),
 ('"b8da9fe2e43b50ab16b03c04336bb91b7687ad866791c50199a6b15d0216ddb4"','"'+sha(new)+'"',1),
 ('"whole-original-custody-reader-inverse-r1.json"','"whole-original-three-file-selection-inverse-r2.json"',1),
 ('"660fbdbf3ec1bd229cc8490e9b9b26d7a561abae88b508db83daba230508cc98"','"d7d23e274e58488cf7b5ee28bc2634d89174f034f01d039c577123a645528e5d"',1),
 ('"root-one-original-atomic-r4-custody-read-grant-r1.json"','"root-one-original-atomic-r4-custody-read-r2.json"',1),
 ('a42e50b6e69e8ba105e0f26d516d0e19d843b16dc73aa511312561650c28a153',sha(gb),3),
 ('"root-one-read-invocation-intent-r1.json"','"root-one-read-invocation-intent-r2.json"',2)]
new_inv,iv=transform(ip,inv,ops);ast.parse(new);ast.parse(new_inv)
assert len(functions(new_inv))==len(functions(inv))==0
# Literal-only invoker replacement leaves every original lifecycle statement.
def normalized_literals(raw):
 t=ast.parse(raw)
 for n in ast.walk(t):
  if isinstance(n,ast.Constant) and isinstance(n.value,str):n.value="__LITERAL__"
 return ast.dump(t,include_attributes=False)
assert normalized_literals(new_inv)==normalized_literals(inv)
for name in ["execution","root-one-read-invocation-intent-r2.json","authorized-one-custody-read-invocation-r2.py","launch-current-originals-r2.py","authorized-one-custody-read-invocation-r2.template.py","root-grant-and-one-use-binding-r2.json"]:
 assert not os.path.lexists(N/name),name
reader=N/"read-current-originals-r2.py";rb=read(reader);assert len(rb)==66996 and sha(rb)=="06961bdb605e745926a704f54754cf2a602121faccaec766c187715e71cec1e2"
proof={"schema":"pinkha.atomic-original-custody-r2-exact-grant-and-one-use-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grant":info(grant,gb),"reader":info(reader,rb),"launcherWholeInverse":lp,"invokerWholeInverse":iv,"launcherFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()},"originalOneUseLifecycleASTExactExceptStringLiterals":True,"originalO_EXCLExecLifecycleUnchanged":True,"invokerParent":info(ip,inv),"sourceReadbackSHA256":"6c9abb4c68919c0f8f42707aa6585bb7664f46bc11ce1d26f538541ddf224436","noInvocationYet":True,"automaticRetry":False,"NativeInvocations":0,"resourceRelease":False,"unknownPriorReaderPIDPreserved":True}
for name,body in [("launch-current-originals-r2.py",new),("authorized-one-custody-read-invocation-r2.template.py",new_inv),("root-grant-and-one-use-binding-r2.json",encoded(proof))]:
 q=N/name
 with q.open("xb") as f:f.write(body);f.flush();os.fsync(f.fileno())
 assert read(q)==body
assert read(p)==old and read(ip)==inv and read(reader)==rb and read(grant)==gb
print(json.dumps({"boundLauncher":info(N/"launch-current-originals-r2.py",new),"oneUseInvoker":info(N/"authorized-one-custody-read-invocation-r2.template.py",new_inv),"bindingProof":info(N/"root-grant-and-one-use-binding-r2.json"),"launcherOperations":1,"invokerOperations":len(ops),"noInvocationYet":True,"runtimeHelpersUnchanged":3}))
