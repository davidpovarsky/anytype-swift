import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'atomic-storage-release-preclaim'
O=A/'native-outer-r6-protoc-extraction-candidate';D=O/'candidate'
original_author=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
author_bytes=original_author.read_bytes();assert len(author_bytes)==43985 and hashlib.sha256(author_bytes).hexdigest()=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
names={'sha','blob','ident','read','info','encoded','transform','functions','reviews'}
tree=ast.parse(author_bytes);defs=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(original_author),'exec'),globals())
parent=A/'native-outer-r4-pcm-tmp-baseline/baseline/actual-sentinel-one-use-invoker-r4.py'
b=read(parent);assert len(b)==3409 and sha(b)=='d1fbbf09168614215b022d366b2c6ba52981b0e52599b95eebc0fbdc4c5428d7'
ops=json.loads("[[\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate\",1],[\"one-use-invocation-intent-r4.json\",\"one-use-invocation-intent-r6.json\",1],[\"51642812c3bf0dff13690ce1f319c16bb314a2388bfddb672964931d21d0ddd0\",\"5e54494f0f24fd1ac0181b8558fd262a5214429f365191c0631e92fec291a318\",2],[\"actual-native-public-full-readback-r4.json\",\"actual-native-public-full-readback-r6.json\",1],[\"2acb1f62f114bf0cadf1917b575d8e51591b17d5da6290b4aa5ed975d8f9cf6e\",\"22afc26e174634993b72364b310b87f26c82f753441cba39776a362a10eced69\",2],[\"root-one-original-atomic-baseline10-grant-r4.json\",\"root-one-original-atomic-candidate10-grant-r5.json\",1],[\"26f71a5f22ad07c4c48ae89cdc0b313aca3209e9e6fe3a513e167cf17d3b8aab\",\"66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000\",1],[\"c99cf3d4961c315dfbed417c41766103be30d3bfec6f064172db069c1e5e6f82\",\"62a428bdb5ab65712d06dfe4ffdb6c9a7ea1538b234775a8ec39fd296832153f\",1],[\"0f896d9ae6f1c849633452edbe91fb260bbcaf08836db6cbd6d2e8ff4fdced56\",\"17e7ddae1a6da26693b06a6878e8ef5453d59f1e0e4d0954ca7efc8a75dffc83\",2],[\"4adbc0560cab4380778ffa0222b6e03ffbe06abd89442a6ec0f1ee62bb597bb6\",\"023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc\",2],[\"gcp_launcher.review-bound.py\",\"gcp_launcher.current-role-r1.py\",2],[\"actual-control-payload-r4.json\",\"actual-control-payload-r6.json\",1],[\"5964f8d6b95555985b778894c58413c6e5ab10a9a7a3ff40c81dae8f0601e0cf\",\"99bd61560fe368811bc7c09f23ced1c1c1cc100131cd6841b533fd496bffd6dc\",1],[\"4d1f463f2fbceb64e7838eb8e1486af27fdb21ba\",\"cd7d14b128650f9a47b6968d459b19097d73eb60\",1],[\"len(proof['fresh14PayloadInputs'])==14\",\"len(proof['fresh15PayloadInputs'])==15\",1],[\"intent['candidateAuthorized'] is False\",\"intent['candidateAuthorized'] is True\",1],[\"one-use-dispatch-start-r4.json\",\"one-use-dispatch-start-r6.json\",1],[\"actual-sentinel-one-use-invoker-r4.py\",\"actual-sentinel-one-use-invoker-r6.py\",1]]")
child,chain=transform(parent,b,ops);assert functions(b)==functions(child) and len(functions(child))==1
rbp=D/'actual-native-public-full-readback-r6.json';rbb=read(rbp);assert len(rbb)==28758 and sha(rbb)=='22afc26e174634993b72364b310b87f26c82f753441cba39776a362a10eced69'
rb=json.loads(rbb);assert rb['publicCommit']=='cd7d14b128650f9a47b6968d459b19097d73eb60' and rb['allFullBodyAndGitBlobEqual'] is True
assert len(rb['fresh15PayloadInputs'])==15 and rb['nativeSubmissionYet'] is False and rb['candidateAuthorized'] is True
for row in rb['rows']:
 p=Path(row['source']['path']);assert len(read(p))==row['source']['bytes'] and sha(read(p))==row['source']['sha256'] and blob(read(p))==row['source']['gitBlob']
for p in [Path(json.loads(read(D/'one-use-invocation-intent-r6.json'))['gcpExecutionDirectory']),D/'one-use-dispatch-start-r6.json',D/'actual-sentinel-one-use-invoker-r6.py']:assert not os.path.lexists(p),str(p)
authorp=D/'create-original-one-use-invoker-r6.py';authorb=read(__file__)
invokerp=D/'sentinel-one-use-invoker-r6.py'
proof={'schema':'pinkha.atomic-r6-original-one-use-invoker-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':info(parent),'originalNineHelperAuthor':info(original_author),'exactOriginalFunctions':{k:sha(v)for k,v in functions(child).items()},'wholeForwardReverseInverse':chain,'literalOperationCount':len(ops),'child':info(invokerp,child),'actualControlReadback':info(rbp),'actualGrantSHA256':'66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000','originalExclusiveMarkerSourceCopyAndExecLifecycleUnchanged':True,'candidateFlagAnd15PayloadCountAreOriginalCandidateContract':True,'maximumInvocations':1,'automaticRetry':False,'NativeInvocations':0,'MacActions':0,'sourceBodiesRemainFrozen':True,'resourceCommitmentMiB':[2720,2304],'baselineRerunAuthorized':False}
outputs={invokerp:child,D/'one-use-invoker-r6.diff':''.join(difflib.unified_diff(b.decode().splitlines(True),child.decode().splitlines(True),fromfile=str(parent),tofile=str(invokerp))).encode(),D/'one-use-invoker-whole-source-inverse-r6.json':encoded(proof),authorp:authorb}
for p in outputs:assert not os.path.lexists(p),str(p)
for p,data in outputs.items():
 with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 assert read(p)==data
publication=[info(p)for p in outputs]+[info(rbp)]
index={'schema':'pinkha.atomic-r6-original-one-use-final-publication/1','parentCommit':'cd7d14b128650f9a47b6968d459b19097d73eb60','rows':publication,'fileCount':len(publication),'totalBytes':sum(x['bytes']for x in publication),'NativeInvocations':0}
ip=D/'final-one-use-publication-input-r6.json'
with ip.open('xb')as f:f.write(encoded(index));f.flush();os.fsync(f.fileno())
print(json.dumps({'invoker':info(invokerp),'fullSource':child.decode(),'proof':info(D/'one-use-invoker-whole-source-inverse-r6.json'),'publication':info(ip),'rows':publication,'totalIncludingIndex':sum(x['bytes']for x in publication)+len(read(ip)),'actualNativeInvocation':False}))
