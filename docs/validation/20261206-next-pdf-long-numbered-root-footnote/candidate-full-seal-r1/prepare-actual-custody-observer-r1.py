from pathlib import Path
import ast,base64,difflib,hashlib,json
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'pdf-numbered-root-candidate-full-seal-r1'
D=S/'postflight-r1'
D.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p,h):
 b=p.read_bytes();assert sha(b)==h,(str(p),sha(b));return b
def put(n,b):
 p=D/n
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
 return {'file':n,'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
transport=load(S/'full-seal-r1-transport.json','cae1a8ed45eedef3028fea7d52dc4578b2120c398484813ea781e7f3d32d7a94')
actual=json.loads(transport)
assert actual['status']=='SOURCE_RESULT_RETAINED' and actual['exitCode']==0 and actual['allOwnedTransportProcessesClosed'] is True
expected=actual['remoteSourceResult']
assert expected['status']=='CANDIDATE_FULL_PACKET_SEALED' and expected['active']==0 and expected['retired']==16 and expected['allOwnChildGroupsClosed'] is True
assert expected['nativeExecuted'] is False and expected['error'] is None
assert expected['receipt']=='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/candidate-numbered-root-r1-full-seal-result.json'
assert expected['sha256']=='28fa3ba886cf6243e4833d623e96a91aea509facc35f83b3a3c4552f0fe59286' and expected['bytes']==1130188
assert expected['sourceControllerPID']==expected['sourceControllerPGID']==92127
assert expected['packet']['sha256']=='1533dbbb4de6ecff7b4231b20ba30ed1b52331412779783d843c6bf81196aa01' and expected['packet']['bytes']==49812194
assert expected['manifest']['nodeCount']==1254 and expected['manifest']['regularFiles']==1105 and expected['manifest']['regularBytes']==553617112
template=load(S/'postflight-template-r2/candidate-full-custody-independent-observer-template-r2.py','9ad3a6f03fc3a7e202080f55e5cc30177887e13ac99f548eced353062087ef1f').decode()
tb=json.loads(load(S/'postflight-template-r2/source-binding.json','7a2a3f14d95559dc960673955226f4e4127bee3c570715a93dc017e84a042a2f'))
old='SEAL_EXPECTED=None';new='SEAL_EXPECTED='+repr(expected)
assert template.count(old)==1
observer=template.replace(old,new,1)
assert observer.replace(new,old,1)==template
ast.parse(observer)
parent=load(B/'pdf-numbered-root-candidate-native-postflight-r1/candidate-native-independent-observer-r1.py','792044ed56d4f34c93c72ceec7fc6a0a8f0e54f3bfab2c9b7b80a3869270ce75').decode()
inverse=observer.replace(new,old,1)
for change in reversed(tb['substitutions']):
 assert inverse.count(change['new'])==change['count'],change['old'][:100]
 inverse=inverse.replace(change['new'],change['old'],change['count'])
assert inverse==parent
def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
pf=funcs(parent);of=funcs(observer)
assert len(pf)==28 and all(of.get(n)==v for n,v in pf.items())
sealer=load(S/'candidate-full-seal-r2.py','b192fa80375edd56119101588e56cecc3d1dc88a4a5517d23dd86cec5576fb3e').decode()
assert of['node_rows']==funcs(sealer)['node_rows']
sshParent=load(B/'pdf-numbered-root-candidate-native-postflight-r1/candidate-native-independent-readback-r1-ssh.py','e92a73bbcabbee1e7e5a6ca4bea6caad69dff0d067bc05181ccad51a18464c10').decode()
ssh=sshParent
changes=[]
def replace(old,new):
 global ssh
 assert ssh.count(old)==1,old[:100]
 ssh=ssh.replace(old,new,1);changes.append({'old':old,'new':new,'count':1})
replace("BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-candidate-native-postflight-r1')","BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-candidate-full-seal-r1/postflight-r1')")
for suffix in ['stdout','stderr','stdin','transport.json']:
 replace("candidate-native-independent-readback-r1."+suffix,"candidate-full-custody-independent-readback-r1."+suffix)
replace("'schema':'pinkha-candidate-numbered-root-native-readback-transport/1'","'schema':'pinkha-candidate-numbered-root-full-custody-readback-transport/1'")
tree=ast.parse(ssh)
for n in tree.body:
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE_B64' for t in n.targets):
  oldb=ast.get_source_segment(ssh,n)
  assert base64.b64decode(ast.literal_eval(n.value))==parent.encode()
  break
else:raise AssertionError('REMOTE_B64 missing')
replace(oldb,'REMOTE_B64='+repr(base64.b64encode(observer.encode()).decode()))
replace("REMOTE_SHA='792044ed56d4f34c93c72ceec7fc6a0a8f0e54f3bfab2c9b7b80a3869270ce75'","REMOTE_SHA="+repr(sha(observer.encode())))
replace("value['status']=='ACTUAL_CANDIDATE_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED'","value['status']=='CANDIDATE_FULL_CUSTODY_AND_CLOSURE_VERIFIED'")
ast.parse(ssh)
back=ssh
for change in reversed(changes):
 assert back.count(change['new'])==1
 back=back.replace(change['new'],change['old'],1)
assert back==sshParent
sf=funcs(ssh);sp=funcs(sshParent)
assert len(sp)==9 and sf==sp
rows=[]
rows.append(put('candidate-full-custody-independent-observer-r1.py',observer.encode()))
rows.append(put('actual-seal-binding.diff',''.join(difflib.unified_diff(template.splitlines(True),observer.splitlines(True),fromfile='unbound-template9ad3',tofile='actual-seal28fa')).encode()))
rows.append(put('observer-from-native.diff',''.join(difflib.unified_diff(parent.splitlines(True),observer.splitlines(True),fromfile='actual-native7920',tofile='actual-full-custody')).encode()))
rows.append(put('candidate-full-custody-independent-readback-r1-ssh.py',ssh.encode()))
rows.append(put('strict-ssh-binding.diff',''.join(difflib.unified_diff(sshParent.splitlines(True),ssh.splitlines(True),fromfile='actual-native-readbacke92a',tofile='full-custody-readback')).encode()))
proof={'schema':'pinkha-candidate10-full-custody-observer-bound-source/1','status':'SOURCE_BOUND_TO_ACTUAL_SEAL_NOT_EXECUTED','actualTransport':{'path':str(S/'full-seal-r1-transport.json'),'bytes':len(transport),'sha256':sha(transport)},'actualSealExpected':expected,'unboundTemplateSHA256':sha(template.encode()),'observerParentSHA256':sha(parent.encode()),'templateSubstitutions':tb['substitutions'],'actualBindingSubstitution':{'old':old,'new':new,'count':1},'fullObserverInverseExact':True,'all28ParentFunctionsExact':True,'nodeRowsExactSealer':True,'rootRepositoryAccessed':False,'sshParentSHA256':sha(sshParent.encode()),'sshSubstitutions':changes,'fullSSHInverseExact':True,'all9SSHFunctionsExact':True,'bounds':{'remoteSeconds':120,'strictSSHSeconds':155,'memoryBytes':256*1024**2,'transportOutputBytesPerStream':4*1024**2,'uncompressedReadbackBytes':8*1024**2},'files':rows,'macInvocations':0,'nativeInvocations':0}
rows.append(put('source-binding.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()))
print(json.dumps({'directory':str(D),'files':rows,'all28ParentFunctionsExact':True,'all9SSHFunctionsExact':True,'fullObserverInverseExact':True,'fullSSHInverseExact':True,'macInvocations':0}))
