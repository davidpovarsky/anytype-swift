import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'atomic-storage-release-preclaim'
O=A/'native-outer-r7-controller-identity-candidate';D=O/'candidate'
original_author=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
author_bytes=original_author.read_bytes();assert len(author_bytes)==43985 and hashlib.sha256(author_bytes).hexdigest()=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
names={'sha','blob','ident','read','info','encoded','transform','functions','reviews'}
tree=ast.parse(author_bytes);defs=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(original_author),'exec'),globals())
parent=A/'native-outer-r6-protoc-extraction-candidate/candidate/actual-sentinel-one-use-invoker-r6.py'
b=read(parent);assert len(b)==3427 and sha(b)=='5e9cb2192ccb0e028a7f7fd455dd4fa01d8d21718885c2f57a3075875a8f73b0'
ops=[["/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate","/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate",1],["one-use-invocation-intent-r6.json","one-use-invocation-intent-r7.json",1],["5e54494f0f24fd1ac0181b8558fd262a5214429f365191c0631e92fec291a318","2a5bd9f04c83c2537b6c3fe230e05efa603e9241af7a7de3198e683f4943876a",2],["actual-native-public-full-readback-r6.json","actual-native-public-full-readback-r7.json",1],["22afc26e174634993b72364b310b87f26c82f753441cba39776a362a10eced69","766a17c9be8e0540c4d7dfc1b9219da04bb3fdf583c6c6d0e7e506f2105d2c40",2],["root-one-original-atomic-candidate10-grant-r5.json","root-one-original-atomic-candidate10-grant-r6.json",1],["66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000","a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2",1],["62a428bdb5ab65712d06dfe4ffdb6c9a7ea1538b234775a8ec39fd296832153f","6d61a009b85ab3e74246c867753e080084e4ad1d8856f19e8347d9df11a2c335",1],["17e7ddae1a6da26693b06a6878e8ef5453d59f1e0e4d0954ca7efc8a75dffc83","fb399296bf1b8caec7ef30f65bbbc96fd023ef9f4b971f784bc7103907c0dabe",2],["023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc","4a705a85268b5297c04806df87188b7d121a75a24b074b79e32d1fbe7e79f5c7",2],["gcp_launcher.current-role-r1.py","gcp_launcher.review-bound.py",2],["actual-control-payload-r6.json","actual-control-payload-r7.json",1],["99bd61560fe368811bc7c09f23ced1c1c1cc100131cd6841b533fd496bffd6dc","c03704c92ded52232c736e82d0b415e1cccb7b2ee594584b55e2893804f184c3",1],["cd7d14b128650f9a47b6968d459b19097d73eb60","6e8b60a8e7624ffd6c4d15447adbf402e6b54b28",1],["one-use-dispatch-start-r6.json","one-use-dispatch-start-r7.json",1],["actual-sentinel-one-use-invoker-r6.py","actual-sentinel-one-use-invoker-r7.py",1]]
child,chain=transform(parent,b,ops);assert functions(b)==functions(child) and len(functions(child))==1
rbp=D/'actual-native-public-full-readback-r7.json';rbb=read(rbp);assert len(rbb)==30326 and sha(rbb)=='766a17c9be8e0540c4d7dfc1b9219da04bb3fdf583c6c6d0e7e506f2105d2c40'
rb=json.loads(rbb);assert rb['publicCommit']=='6e8b60a8e7624ffd6c4d15447adbf402e6b54b28' and rb['allFullBodyAndGitBlobEqual'] is True
assert len(rb['fresh15PayloadInputs'])==15 and rb['nativeSubmissionYet'] is False and rb['candidateAuthorized'] is True
for row in rb['rows']:
 p=Path(row['source']['path']);assert len(read(p))==row['source']['bytes'] and sha(read(p))==row['source']['sha256'] and blob(read(p))==row['source']['gitBlob']
for p in [Path(json.loads(read(D/'one-use-invocation-intent-r7.json'))['gcpExecutionDirectory']),D/'one-use-dispatch-start-r7.json',D/'actual-sentinel-one-use-invoker-r7.py']:assert not os.path.lexists(p),str(p)
authorp=D/'create-original-one-use-invoker-r7.py';authorb=read(__file__)
invokerp=D/'sentinel-one-use-invoker-r7.py'
proof={'schema':'pinkha.atomic-r7-original-one-use-invoker-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':info(parent),'originalNineHelperAuthor':info(original_author),'exactOriginalFunctions':{k:sha(v)for k,v in functions(child).items()},'wholeForwardReverseInverse':chain,'literalOperationCount':len(ops),'child':info(invokerp,child),'actualControlReadback':info(rbp),'actualGrantSHA256':'a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2','originalExclusiveMarkerSourceCopyAndExecLifecycleUnchanged':True,'candidateFlagAnd15PayloadCountAreOriginalCandidateContract':True,'maximumInvocations':1,'automaticRetry':False,'NativeInvocations':0,'MacActions':0,'sourceBodiesRemainFrozen':True,'resourceCommitmentMiB':[2720,2304],'baselineRerunAuthorized':False}
outputs={invokerp:child,D/'one-use-invoker-r7.diff':''.join(difflib.unified_diff(b.decode().splitlines(True),child.decode().splitlines(True),fromfile=str(parent),tofile=str(invokerp))).encode(),D/'one-use-invoker-whole-source-inverse-r7.json':encoded(proof),authorp:authorb}
for p in outputs:assert not os.path.lexists(p),str(p)
for p,data in outputs.items():
 with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 assert read(p)==data
publication=[info(p)for p in outputs]+[info(rbp)]
index={'schema':'pinkha.atomic-r7-original-one-use-final-publication/1','parentCommit':'6e8b60a8e7624ffd6c4d15447adbf402e6b54b28','rows':publication,'fileCount':len(publication),'totalBytes':sum(x['bytes']for x in publication),'NativeInvocations':0}
ip=D/'final-one-use-publication-input-r7.json'
with ip.open('xb')as f:f.write(encoded(index));f.flush();os.fsync(f.fileno())
print(json.dumps({'invoker':info(invokerp),'fullSource':child.decode(),'proof':info(D/'one-use-invoker-whole-source-inverse-r7.json'),'publication':info(ip),'rows':publication,'totalIncludingIndex':sum(x['bytes']for x in publication)+len(read(ip)),'actualNativeInvocation':False}))
