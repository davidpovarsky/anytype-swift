import pathlib,json,hashlib,ast,difflib,datetime,os
P=pathlib.Path;B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
R=B/'pdf-hebrew-punctuation-native-plan-r1';D=B/'pdf-hebrew-punctuation-native-plan-r2'
assert not os.path.lexists(D)
def h(b):return hashlib.sha256(b).hexdigest()
def pack(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def meta(n,b):return {'name':n,'bytes':len(b),'sha256':h(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def read(n,d):b=(R/n).read_bytes();assert h(b)==d,(n,h(b));return b
def defs(b):
 s=b.decode();lines=s.splitlines(keepends=True);return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def replace(source,old,new,operations,count=1):
 assert source.count(old)==count,(old[:100],source.count(old),count)
 operations.append({'old':old,'new':new,'count':count});return source.replace(old,new)
def inverse(source,operations):
 for row in reversed(operations):
  assert source.count(row['new'])==row['count'],row
  source=source.replace(row['new'],row['old'])
 return source
controllerName='hebrew-punctuation-baseline-controller-r1.py';specName='hebrew-punctuation-baseline-r1-spec.json'
wrapperName='run-hebrew-punctuation-baseline-r1.py';remoteName='hebrew-punctuation-baseline-r1-remote.py';sshName='hebrew-punctuation-baseline-r1-strict-ssh.py'
parent={
controllerName:read(controllerName,'ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da'),
specName:read(specName,'a73352f6fce35ece4b989ed27d36113aaaf19541eeeb72cc544972d8c8110d9a'),
wrapperName:read(wrapperName,'f6270b3fe784c0ee8f7dcef020c1b6344aa2146c5b92c789e975cdfce44732a2'),
remoteName:read(remoteName,'9441ddd93bba03dc00f186dc1d2219efabed6ddbf490ba04cd1b5541fc8fda39'),
sshName:read(sshName,'cd044775e43da97a4c20d370a08232dca836246c70b2a9bb750335b1919ce10d')}
originalSpecPath=B/'pdf-numbered-root-candidate-native-plan-r1/candidate-numbered-root-r1-spec.json'
originalSpecBytes=originalSpecPath.read_bytes();assert h(originalSpecBytes)=='68d3dd1b005cacb78deb1330fc967071a810d859833df63ed3373cb01fe00282'
originalSpec=json.loads(originalSpecBytes);assert all(set(x)=={'class','method'} for x in originalSpec['methodPairs'])
readerPath=B/'pdf-numbered-root-candidate-native-postflight-r1/candidate-native-independent-observer-r1.py'
readerBytes=readerPath.read_bytes();assert h(readerBytes)=='792044ed56d4f34c93c72ceec7fc6a0a8f0e54f3bfab2c9b7b80a3869270ce75'
readerDefs=defs(readerBytes);readerFunction=readerDefs['observed_methods']
assert "expected=[(x['class'],x['method']) for x in spec['methodPairs']]" in readerFunction
oldSpec=json.loads(parent[specName]);spec=json.loads(parent[specName]);oldPairs=spec['methodPairs']
assert len(oldPairs)==2 and all(type(x) is list and len(x)==2 for x in oldPairs)
newPairs=[{'class':c,'method':m} for c,m in oldPairs];spec['methodPairs']=newPairs
assert spec['filter']=='|'.join(x['class']+'/'+x['method'] for x in newPairs)
assert spec['methods']==[x['method'] for x in newPairs]
assert spec['classes']==list(dict.fromkeys(x['class'] for x in newPairs))
assert spec['executionBinding']['status']=='UNBOUND'
restored=json.loads(pack(spec));restored['methodPairs']=oldPairs
assert pack(restored)==parent[specName]
files={controllerName:parent[controllerName],specName:pack(spec)}
ops={}
wrapper=parent[wrapperName].decode();ops[wrapperName]=[]
wrapper=replace(wrapper,h(parent[specName]),h(files[specName]),ops[wrapperName])
files[wrapperName]=wrapper.encode()
remote=parent[remoteName].decode();ops[remoteName]=[]
remote=replace(remote,h(parent[specName]),h(files[specName]),ops[remoteName])
remote=replace(remote,h(parent[wrapperName]),h(files[wrapperName]),ops[remoteName])
files[remoteName]=remote.encode();assert len(files[remoteName])==len(parent[remoteName])
ssh=parent[sshName].decode();ops[sshName]=[]
for old,new in [(h(parent[specName]),h(files[specName])),(h(parent[wrapperName]),h(files[wrapperName])),(h(parent[remoteName]),h(files[remoteName])),("DIRECTORY=BASE/'pdf-hebrew-punctuation-native-plan-r1'","DIRECTORY=BASE/'pdf-hebrew-punctuation-native-plan-r2'")]:
 ssh=replace(ssh,old,new,ops[sshName])
files[sshName]=ssh.encode()
functionCounts={}
for n in [controllerName,wrapperName,remoteName,sshName]:
 ast.parse(files[n]);assert defs(files[n])==defs(parent[n]),n
 functionCounts[n]=len(defs(files[n]))
 if n in ops:assert inverse(files[n].decode(),ops[n]).encode()==parent[n]
assert h(files[controllerName])=='ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da'
proof={'schema':'pinkha-punctuation-native-method-pair-schema-correction/1','status':'SOURCE_ONLY_UNBOUND_R1_UNEXECUTED','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':spec['source'],'r1PublicCommit':'be2e409ba2f5ba229abda47c239c6df98d2929c4','r1Directory':str(R),'r2Directory':str(D),
 'finding':'R1 methodPairs used arrays; the actual accepted original outcome reader indexes class/method object keys. The native controller uses unchanged classes/methods/filter, so no native command had run or failed. Restore the original spec object schema before deriving or binding a reader.',
 'nativeInvocations':0,'macInvocations':0,'sourceFixtureOrControllerChange':False,'methodsAndFilterUnchanged':True,
 'specOnlyChangedKey':'methodPairs','oldPairs':oldPairs,'newPairs':newPairs,
 'specFullInverseVerified':True,'originalAcceptedSpec':{'path':str(originalSpecPath),'bytes':len(originalSpecBytes),'sha256':h(originalSpecBytes),'methodPairsShape':'list of class/method objects'},
 'actualAcceptedReader':{'path':str(readerPath),'bytes':len(readerBytes),'sha256':h(readerBytes),'function':'observed_methods','functionBytes':len(readerFunction.encode()),'functionSHA256':h(readerFunction.encode()),'exactContractLine':"expected=[(x['class'],x['method']) for x in spec['methodPairs']]"},
 'parents':[meta(n,b) for n,b in parent.items()],'children':[meta(n,b) for n,b in files.items()],
 'dependentHashAndGCPDirectoryOperations':ops,'allOldDefinitionBytesUnchanged':functionCounts,'wholeInverseForEveryChangedFile':True,
 'boundsAndResourceRowsUnchanged':True,'actualSourceFreezeAndQueueDispositions':'UNBOUND','productionAnd76ControlsAnd71References':'UNCHANGED'}
files['schema-correction-and-full-inverse-r1.json']=pack(proof)
files['actual-original-reader-contract-r1.py']=readerFunction.encode()
for n in [specName,wrapperName,remoteName,sshName]:
 label={'hebrew-punctuation-baseline-r1-spec.json':'spec','run-hebrew-punctuation-baseline-r1.py':'wrapper','hebrew-punctuation-baseline-r1-remote.py':'remote','hebrew-punctuation-baseline-r1-strict-ssh.py':'ssh'}[n]
 files['r1-to-r2-'+label+'.diff']=''.join(difflib.unified_diff(parent[n].decode().splitlines(True),files[n].decode().splitlines(True),fromfile='unexecuted-r1/'+n,tofile='unbound-r2/'+n)).encode()
audit=json.loads((R/'namespace-input-audit-r1.json').read_bytes())
audit['methods']=newPairs;audit['gcpControls']={k:str(D/P(v).name) for k,v in audit['gcpControls'].items()}
audit['schemaCorrectionProof']='schema-correction-and-full-inverse-r1.json'
audit['originalMethodPairsObjectSchemaPreserved']=True
files['namespace-input-audit-r2.json']=pack(audit)
files['PLAN.md']=((R/'PLAN.md').read_text()+"\n## R2 source-only schema correction\n\nR1 remains fully published and unexecuted. Only methodPairs returns to the original list of class/method objects, with dependent spec/wrapper/remote/SSH hashes and the local GCP control directory rebound. Native controller ff2d, all function bodies, methods/filter, production, fixtures, budgets, deadlines and UNBOUND guards are exact. No actual source or native outcome is supplied. The original accepted7920 reader contract and whole R2-to-R1 inverses are retained.\n").encode()
files['publication-manifest-r2.json']=pack({'schema':'pinkha-hebrew-punctuation-native-r2-publication/1','status':'UNBOUND_SOURCE_ONLY','files':[meta(n,b) for n,b in sorted(files.items())],'source':spec['source'],'nativeInvocations':0,'macInvocations':0})
D.mkdir()
for name,b in files.items():
 with (D/name).open('xb') as f:f.write(b)
generator=P(__file__).read_bytes()
with (D/'prepare-schema-correction-r2.py').open('xb') as f:f.write(generator)
print(json.dumps({'directory':str(D),'files':[meta(n,b)|{'path':str(D/n)} for n,b in sorted(files.items())],'generator':meta('prepare-schema-correction-r2.py',generator),'sameDefinitionCounts':functionCounts,'nativeInvocations':0,'macInvocations':0,'status':'UNBOUND_R2_SCHEMA_CORRECTION_SOURCE_READY'}))
