import pathlib,json,hashlib,ast,difflib,datetime
p=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-preclaim');old=p/'native-transport-template-r1';out=p/'native-transport-template-r2-pointer-types'
parent=(old/'native-r1-remote-dispatch.py').read_text();assert hashlib.sha256(parent.encode()).hexdigest()=='3be007dafff1ac4da640ef167875096b8e481c1d59c838daf22dc4206754b408'
remote=parent;ops=[]
for a,b in [('run-source-study10-mac1-r1.py','run-source-study10-mac1-r2-pointer-types.py'),('native-spec-r1.json','native-spec-r2-pointer-types.json'),('2b0a9ac56f3696f1287f1205536e27816d5c09a3c81e1802d6aa9885ffcb557e','8cf9eb12ef11348c9ec57a39cb67d3be4803d8c5778e6f6a5ab19d50d8bdd262'),('9c75ee3c729cef495dfd91ef3956fd43f771029d93fa80a30a176fed34fee374','ead7ede942581ebca473e388a2861c4f7dc748213048f8d525db6c86bb060608')]:
 assert remote.count(a)==1;ops.append({'before':a,'after':b,'count':1});remote=remote.replace(a,b,1)
ast.parse(remote);back=remote
for op in reversed(ops):assert back.count(op['after'])==1;back=back.replace(op['after'],op['before'],1)
assert back==parent and 'UNBOUND_SOURCE_STUDY_NATIVE_GRANT' in remote
launcherParent=(old/'launch-native-r1.py').read_text();assert hashlib.sha256(launcherParent.encode()).hexdigest()=='b0e6625a62b8b9ddf75dbebf476c43b1d157536aa229dad56ff3a1bb97df3a17'
launcher=launcherParent;lop=[]
for a,b in [('/source-study-preclaim/native-transport-template-r1','/source-study-preclaim/native-transport-template-r2-pointer-types'),('3be007dafff1ac4da640ef167875096b8e481c1d59c838daf22dc4206754b408',hashlib.sha256(remote.encode()).hexdigest())]:
 assert launcher.count(a)==1;lop.append({'before':a,'after':b,'count':1});launcher=launcher.replace(a,b,1)
ast.parse(launcher)
def funcs(text):return {n.name:ast.get_source_segment(text,n) for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef)}
assert funcs(launcher)==funcs(launcherParent) and len(funcs(launcher))==4
back=launcher
for op in reversed(lop):assert back.count(op['after'])==1;back=back.replace(op['after'],op['before'],1)
assert back==launcherParent
out.mkdir(exist_ok=False)
files={'native-r1-remote-dispatch.py':remote,'launch-native-r1.py':launcher,'native-transport-inverse-r2-pointer-types.json':json.dumps({'remote':ops,'launcher':lop},sort_keys=True,indent=2)+'\n','native-remote-dispatch-r2-pointer-types.diff':''.join(difflib.unified_diff(parent.splitlines(True),remote.splitlines(True),fromfile='unbound-prior-template',tofile='unbound-pointer-types-template')),'launch-native-r2-pointer-types.diff':''.join(difflib.unified_diff(launcherParent.splitlines(True),launcher.splitlines(True),fromfile='unbound-prior-launcher',tofile='unbound-pointer-types-launcher'))}
rows=[]
for name,text in files.items():
 q=out/name
 with q.open('x') as f:f.write(text)
 raw=q.read_bytes();rows.append({'name':name,'path':str(q),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
proof={'schema':'pinkha-source-study-native-transport-template/2','preparedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':'22302a3bc44717d13f1d65f14658fd886d0a40a8','executionAllowed':False,'grantBinding':'UNBOUND_SOURCE_STUDY_NATIVE_GRANT','failClosedBeforeMacReadsOrWrites':True,'runnerSHA256':'8cf9eb12ef11348c9ec57a39cb67d3be4803d8c5778e6f6a5ab19d50d8bdd262','specSHA256':'ead7ede942581ebca473e388a2861c4f7dc748213048f8d525db6c86bb060608','parentRemoteSHA256':hashlib.sha256(parent.encode()).hexdigest(),'parentLauncherSHA256':hashlib.sha256(launcherParent.encode()).hexdigest(),'bothFullInversesExact':True,'allFourLauncherFunctionsByteExact':list(funcs(launcher)),'fileBackedStdin':True,'nativeDeadlineSeconds':420,'outerWaitSeconds':720,'outerAlarmSeconds':750,'actualRemoteClosureRequiresSeparateReadback':True,'nativeAttempts':1,'macAction':False,'files':rows}
q=out/'native-transport-template-proof-r2-pointer-types.json'
with q.open('x') as f:json.dump(proof,f,sort_keys=True,indent=2);f.write('\n')
raw=q.read_bytes();rows.append({'name':q.name,'path':str(q),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
print(json.dumps({'files':rows,'executionAllowed':False,'fullInversesExact':True}))
