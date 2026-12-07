from pathlib import Path
import ast,base64,difflib,hashlib,json
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'pdf-numbered-root-candidate-full-seal-r1';D=S/'transfer-r1'
D.mkdir(exist_ok=False)
F=B/'pdf-numbered-root-candidate-final-r1';F.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(p,h):
 b=p.read_bytes();assert sha(b)==h,(str(p),sha(b));return b
def put(n,b):
 p=D/n
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
 return {'name':n,'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
tp=S/'postflight-r1/candidate-full-custody-independent-readback-r1.transport.json'
transport=json.loads(exact(tp,'b220fddeece36a15602a9f67a65c268baed2fe29e89f8b5c63d822658b7ba9be'))
assert transport['status']=='READBACK_CLOSED' and transport['exitCode']==0 and transport['allOwnedTransportProcessesClosed']
priorPath=S/'postflight-r1/readback/independent-closure.json'
prior=json.loads(exact(priorPath,'0b357f317fcf596ea39485acb1d76653a8b5fca444ae3a8aca88b051003b92cd'))
assert prior['status']=='CANDIDATE_FULL_CUSTODY_AND_CLOSURE_VERIFIED' and prior['allOwnObserverGroupsClosed']
assert prior['fullArchiveReadback']=={'allBytesAndMetadataExact':True,'currentPhaseAndMetadataTreesExact':True,'nodeCount':1254,'regularBytes':553617112,'regularFiles':1105}
sealTransport=json.loads(exact(S/'full-seal-r1-transport.json','cae1a8ed45eedef3028fea7d52dc4578b2120c398484813ea781e7f3d32d7a94'))
expected=sealTransport['remoteSourceResult']
assert expected['packet']==prior['packet']
P=B/'pdf-numbered-root-original-reference-full-seal-r1/transfer-r1'
parent=exact(P/'original-reference-packet-transfer-r1.py','5c0775340f8d216557a6f8ff62e6049ba2279891a91dc5e18eeab679215588c3').decode()
current=parent;changes=[]
def repl(old,new,count=1):
 global current
 assert current.count(old)==count,(old[:120],current.count(old))
 current=current.replace(old,new,count);changes.append({'old':old,'new':new,'count':count})
repl("REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/original-context-reference')","REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-with-original-references')")
repl("WORK=BASE/'original-context-reference-r1'","WORK=BASE/'candidate-numbered-root-r1'")
repl("BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-original-context-20261206'","BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207'")
repl("OLD='0434644ea14d526e5e4583237deaa2022a9332f9'","OLD='dd3724011258f5a8a748fee179ef511d71ecee02'")
repl("OUT=BASE/'coordination/original-context-reference-r1-packet-transfer-r1.json'","OUT=BASE/'coordination/candidate-numbered-root-r1-packet-transfer-r1.json'")
def assignment(source,name):
 for node in ast.parse(source).body:
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets):return ast.get_source_segment(source,node)
 raise AssertionError(name)
repl(assignment(current,'SEAL_EXPECTED'),'SEAL_EXPECTED='+repr(expected))
nativeExpected=ast.literal_eval(next(n.value for n in ast.parse(exact(S/'postflight-r1/candidate-full-custody-independent-observer-r1.py','dc54d64e7d4ad72a0e5377a69fe2f00b7fc052566bbad61f327e3da3e7693ddf').decode()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED' for t in n.targets)))
repl(assignment(current,'EXPECTED'),'EXPECTED='+repr(nativeExpected))
repl("'schema':'pinkha-original-reference-exact-packet-transfer/1'","'schema':'pinkha-candidate-numbered-root-exact-packet-transfer/1'")
repl("previous=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/original-context-reference-r1-full-custody-independent-closure.json')","previous=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/candidate-numbered-root-r1-full-custody-independent-closure.json')")
repl("original=j(previous,'0fa4d2b1e85fc5ad4295a308537f29ba19bde0ec69899f50da0a4f239780c016')","original=j(previous,'0b357f317fcf596ea39485acb1d76653a8b5fca444ae3a8aca88b051003b92cd')")
repl("original['status']=='ORIGINAL_REFERENCE_FULL_CUSTODY_AND_CLOSURE_VERIFIED'","original['status']=='CANDIDATE_FULL_CUSTODY_AND_CLOSURE_VERIFIED'")
ast.parse(current)
def inverse(s,ops):
 for op in reversed(ops):
  assert s.count(op['new'])==op['count'],op['new'][:100]
  s=s.replace(op['new'],op['old'],op['count'])
 return s
assert inverse(current,changes)==parent
def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
assert funcs(parent)==funcs(current) and len(funcs(current))==24
sshParent=exact(P/'original-reference-packet-transfer-r1-ssh.py','9b13dcef2aacb5c5f95b3cb21ec47494a4bc9927dab5b2690de74ce773e50251').decode()
ssh=sshParent;sshChanges=[]
def sr(old,new,count=1):
 global ssh
 assert ssh.count(old)==count,(old[:100],ssh.count(old))
 ssh=ssh.replace(old,new,count);sshChanges.append({'old':old,'new':new,'count':count})
sr("BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-original-reference-full-seal-r1/transfer-r1')","BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-candidate-full-seal-r1/transfer-r1')")
sr("FINAL=BASE.parent.parent/'pdf-numbered-root-original-reference-final-r1'","FINAL=BASE.parent.parent/'pdf-numbered-root-candidate-final-r1'")
sr("OUT=FINAL/'pinkha-pdf-numbered-root-original-reference-r1-20261207.tar.gz'","OUT=FINAL/'pinkha-pdf-numbered-root-candidate-r1-20261207.tar.gz'")
for suffix in ['stderr','stdin','transport.json']:sr('reference-packet-transfer-r1.'+suffix,'candidate-packet-transfer-r1.'+suffix)
sr("'schema':'pinkha-original-reference-packet-transfer-transport/1'","'schema':'pinkha-candidate-numbered-root-packet-transfer-transport/1'")
sr(assignment(ssh,'REMOTE_B64'),'REMOTE_B64='+repr(base64.b64encode(current.encode()).decode()))
sr("REMOTE_SHA='5c0775340f8d216557a6f8ff62e6049ba2279891a91dc5e18eeab679215588c3'","REMOTE_SHA="+repr(sha(current.encode())))
sr('22637132','49812194',3)
sr("'14173ef544b95aaa55973169009b056dd591be369ed18f440fe38a98d3bccf92'","'1533dbbb4de6ecff7b4231b20ba30ed1b52331412779783d843c6bf81196aa01'")
sr("'2fdfdcfe958bd360c07e5b120bde89a3ed5efb88f81922a331a3df322bc34193'","'4b0f5c34284e70070761d18952e83dce07ebdc583b0b03c1dfb536ca6bde1df2'")
sr('len(seen)==1037','len(seen)==1254')
sr("manifest['regularFiles']==895 and manifest['regularBytes']==187384731","manifest['regularFiles']==1105 and manifest['regularBytes']==553617112")
sr("'regularFiles':895,'regularBytes':187384731","'regularFiles':1105,'regularBytes':553617112")
ast.parse(ssh);assert inverse(ssh,sshChanges)==sshParent
assert funcs(ssh)==funcs(sshParent) and len(funcs(ssh))==9
rows=[
put('candidate-packet-transfer-r1.py',current.encode()),
put('remote-source.diff',''.join(difflib.unified_diff(parent.splitlines(True),current.splitlines(True),fromfile='actual-reference-transfer5c077',tofile='actual-candidate-transfer')).encode()),
put('candidate-packet-transfer-r1-ssh.py',ssh.encode()),
put('strict-ssh-binding.diff',''.join(difflib.unified_diff(sshParent.splitlines(True),ssh.splitlines(True),fromfile='actual-reference-ssh9b13',tofile='actual-candidate-ssh')).encode())
]
proof={'schema':'pinkha-candidate10-exact-packet-transfer-source/1','status':'SOURCE_ONLY_NOT_EXECUTED','remoteParentSHA256':sha(parent.encode()),'remoteSubstitutions':changes,'remoteInverseExact':True,'all24RemoteFunctionsExact':True,'sshParentSHA256':sha(sshParent.encode()),'sshSubstitutions':sshChanges,'sshInverseExact':True,'all9SSHFunctionsExact':True,'actualIndependentCustody':{'path':str(priorPath),'sha256':'0b357f317fcf596ea39485acb1d76653a8b5fca444ae3a8aca88b051003b92cd'},'actualCustodyTransportSHA256':'b220fddeece36a15602a9f67a65c268baed2fe29e89f8b5c63d822658b7ba9be','actualSealExpected':expected,'finalDirectory':str(F),'rootRepositoryRead':False,'newNativeOrArchiveInvocation':False,'nativeInvocations':0,'macInvocations':0,'bounds':{'remoteSeconds':120,'strictSSHSeconds':155,'memoryBytes':256*1024**2,'packetExactBytes':49812194},'files':rows}
rows.append(put('source-binding.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()))
print(json.dumps({'directory':str(D),'files':rows,'fullInverseExact':True,'all24RemoteAnd9SSHFunctionsExact':True,'macInvocations':0}))
