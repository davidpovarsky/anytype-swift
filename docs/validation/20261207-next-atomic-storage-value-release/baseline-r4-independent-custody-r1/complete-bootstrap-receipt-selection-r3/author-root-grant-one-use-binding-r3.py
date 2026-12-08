from pathlib import Path
import ast,datetime,hashlib,json,os,socket,stat
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim");D=A/"baseline-r4-independent-custody-r1"
P=D/"complete-outer-log-selection-r2";N=D/"complete-bootstrap-receipt-selection-r3"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
b=AUTHOR.read_bytes();assert hashlib.sha256(b).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names=["sha","blob","ident","read","info","encoded","transform","functions","reviews"];t=b.decode()
selected=[ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==0
grant=N/"root-one-original-atomic-r4-custody-read-r3.json";gb=read(grant)
assert len(gb)==8253 and sha(gb)=="fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2"
g=json.loads(gb);assert g["authorized"] is True and g["attempts"]==1 and g["automaticRetry"] is False
assert g["agent"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and g["run"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert g["candidateExecutionAuthorized"] is False and g["resourceReleaseAuthorized"] is False
p=N/"launch-current-originals-r3.template.py";old=read(p);assert sha(old)=="7e0cdb645207f458f1602c69700a0a2b22d0dfd31fec36fd715898db5f63a51a"
new,lp=transform(p,old,[("UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R3_GRANT",sha(gb),1)])
assert functions(new)==functions(old) and len(functions(new))==3
ip=P/"authorized-one-custody-read-invocation-r2.template.py";inv=read(ip)
assert len(inv)==1958 and sha(inv)=="151a8781fdbc4faa8c01d56933323c4b4056fa7ade9e4cd796eeaf24650eadc3"
ops=[
 ('P=pathlib.Path('+json.dumps(str(P))+')','P=pathlib.Path('+json.dumps(str(N))+')',1),
 ('"authorized-one-custody-read-invocation-r2.py"','"authorized-one-custody-read-invocation-r3.py"',1),
 ('"read-current-originals-r2.py"','"read-current-originals-r3.py"',1),
 ('"06961bdb605e745926a704f54754cf2a602121faccaec766c187715e71cec1e2"','"a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"',1),
 ('"launch-current-originals-r2.py"','"launch-current-originals-r3.py"',2),
 ('"d0bbaaf3345981567a6101c579f7314192b3b06652c454b6fa204cc4fc3703a3"','"'+sha(new)+'"',1),
 ('"whole-original-three-file-selection-inverse-r2.json"','"whole-original-bootstrap-receipt-inverse-r3.json"',1),
 ('"d7d23e274e58488cf7b5ee28bc2634d89174f034f01d039c577123a645528e5d"','"3b2dc36a36c9455d59f3dd7c79acf06dd6ba00b38b3446882d416cf0d57e471b"',1),
 ('"root-one-original-atomic-r4-custody-read-r2.json"','"root-one-original-atomic-r4-custody-read-r3.json"',1),
 ('f365bf97a61e19bbfa515f16cac218d6b9a0056827139aec17a9a3fcc1af8da4',sha(gb),3),
 ('"root-one-read-invocation-intent-r2.json"','"root-one-read-invocation-intent-r3.json"',2)]
new_inv,iv=transform(ip,inv,ops);ast.parse(new);ast.parse(new_inv)
assert len(functions(new_inv))==len(functions(inv))==0
def normalized_literals(raw):
 t=ast.parse(raw)
 for n in ast.walk(t):
  if isinstance(n,ast.Constant) and isinstance(n.value,str):n.value="__LITERAL__"
 return ast.dump(t,include_attributes=False)
assert normalized_literals(new_inv)==normalized_literals(inv)
for name in ["execution","root-one-read-invocation-intent-r3.json","authorized-one-custody-read-invocation-r3.py","launch-current-originals-r3.py","authorized-one-custody-read-invocation-r3.template.py","root-grant-and-one-use-binding-r3.json"]:
 assert not os.path.lexists(N/name),name
reader=N/"read-current-originals-r3.py";rb=read(reader);assert len(rb)==71381 and sha(rb)=="a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"
proof={"schema":"pinkha.atomic-original-custody-r3-exact-grant-and-one-use-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grant":info(grant,gb),"reader":info(reader,rb),"launcherWholeInverse":lp,"invokerWholeInverse":iv,"launcherFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()},"originalOneUseLifecycleASTExactExceptStringLiterals":True,"originalO_EXCLExecLifecycleUnchanged":True,"invokerParent":info(ip,inv),"sourceReadbackSHA256":"4072b30aec30a78069f6d8c589417bccbf4caf37c1dae2ecd1774569e006a4b7","noInvocationYet":True,"automaticRetry":False,"NativeInvocations":0,"resourceRelease":False,"unknownPriorReaderPIDsPreserved":True}
for name,body in [("launch-current-originals-r3.py",new),("authorized-one-custody-read-invocation-r3.template.py",new_inv),("root-grant-and-one-use-binding-r3.json",encoded(proof))]:
 q=N/name
 with q.open("xb") as f:f.write(body);f.flush();os.fsync(f.fileno())
 assert read(q)==body
assert read(p)==old and read(ip)==inv and read(reader)==rb and read(grant)==gb
print(json.dumps({"boundLauncher":info(N/"launch-current-originals-r3.py",new),"oneUseInvoker":info(N/"authorized-one-custody-read-invocation-r3.template.py",new_inv),"bindingProof":info(N/"root-grant-and-one-use-binding-r3.json"),"launcherOperations":1,"invokerOperations":len(ops),"noInvocationYet":True,"runtimeHelpersUnchanged":3}))
