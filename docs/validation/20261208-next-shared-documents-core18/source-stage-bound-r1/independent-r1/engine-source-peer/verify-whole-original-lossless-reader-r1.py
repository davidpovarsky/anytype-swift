import pathlib,json,hashlib,stat,ast,textwrap,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'engine-shared-core18-lossless-reader-source-peer-r1'
I=B/'pdf-shared-documents-core18-native-preparation-r1/source-stage-bound-r1/independent-r1'
P=B/'pdf-original-callout-native10-preparation-r1/candidate/source-stage-bound-r1/independent-r1'
reads=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns)
 reads.append(dict(path=str(p),bytes=len(b),sha256=sha(b),gitBlob=blob(b)));return b
def check(b,m):
 assert len(b)==m['bytes'] and sha(b)==m['sha256'],m
 if m.get('gitBlob'):assert blob(b)==m['gitBlob']
def funcs(b):
 s=b.decode();lines=s.splitlines(keepends=True);r={}
 for n in ast.walk(ast.parse(s)):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   assert n.name not in r;r[n.name]=''.join(lines[n.lineno-1:n.end_lineno]).encode()
 return r
inv=json.loads(read(I/'whole-original-full-source-read-and-lossless-wire-inverse-r1.json'))
assert sha((I/'whole-original-full-source-read-and-lossless-wire-inverse-r1.json').read_bytes())=='9c220c7f8232bf75ed2358328f289ae440d7e2e549cfabcbf9f6c29813ff3ff9'
chains=[];functionRows=[];oldBodies=[];newBodies=[]
for i,c in enumerate(inv['chains']):
 old=read(c['original']['path']);new=read(c['candidate']['path']);check(old,c['original']);check(new,c['candidate'])
 oldBodies.append(old);newBodies.append(new);x=old.decode()
 assert len(c['operations'])==[13,8][i]
 for op in c['operations']:
  off=op['offset'];a=op['old'];z=op['new'];assert x[off:off+len(a)]==a
  x=x[:off]+z+x[off+len(a):]
 assert x.encode()==new
 for op in reversed(c['operations']):
  off=op['offset'];a=op['old'];z=op['new'];assert x[off:off+len(z)]==z
  x=x[:off]+a+x[off+len(z):]
 assert x.encode()==old
 f,g=funcs(old),funcs(new);assert f==g and len(f)==[2,4][i]
 functionRows.append(dict(kind=['reader','launcher'][i],count=len(f),functions=[dict(name=k,bytes=len(v),sha256=sha(v))for k,v in f.items()]))
 chains.append(dict(original=c['original'],candidate=c['candidate'],operations=len(c['operations']),wholeForwardEqual=True,wholeReverseEqual=True))
r,l=[x.decode()for x in newBodies]
assert sha(newBodies[0])=='488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0'
assert sha(newBodies[1])=='c00dd3bce7efc7a84414fb4f0bb665c50163280cac01c9ce3a4c86cf66e43af5'
readerOld=oldBodies[0].decode()
literalMap=[
 ('callout10-candidate','shared-documents-core18',4),
 ('b77cf4eecfd4e21b0fe6d501a974def950fea6bc','9585573de71ff804c0f8ac39e442761c23e2340a',1),
 ('e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d','0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8',1),
 ('63967f3d757e98fd7905d90458f328677c98531e05b2672947cf5c79bf6fffd1','154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a',1),
 ('==69604','==72138',1),('3577819','3670768',2),('"1221279543708837"','"1221293779665760"',1)]
for a,z,n in literalMap:assert readerOld.count(a)==n;readerOld=readerOld.replace(a,z)
readerOld=readerOld.replace('import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal\n','import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,gzip\n')
assert r[:r.index('receiptRaw=rp.read_bytes()')]==readerOld[:readerOld.rindex('signal.alarm(0)')]
launcherOld=oldBodies[1].decode()
launcherMap=[(str(P),str(I),1),(sha(oldBodies[0]),sha(newBodies[0]),1),('callout10-candidate','shared-documents-core18',2),('b77cf4eecfd4e21b0fe6d501a974def950fea6bc','9585573de71ff804c0f8ac39e442761c23e2340a',1),('3577819','3670768',1)]
for a,z,n in launcherMap:assert launcherOld.count(a)==n;launcherOld=launcherOld.replace(a,z)
launcherOld=launcherOld.replace('import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback\n','import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback,zlib\n')
assert l[:l.index(' receiptBinding=proof["receipt"]')]==launcherOld[:launcherOld.index(' receiptRaw=base64.b64decode')]
assert l[l.index(' receiptTarget=BASE/'):] == launcherOld[launcherOld.index(' receiptTarget=BASE/'):]
for m in inv['protectedOriginals']:check(read(m['path']),m)
assert inv['originalBoundsSeconds']==[150,180,210,240] and inv['wireLimitBytes']==3145728
assert inv['originalSourceBudgetMiB']==[64,256] and inv['totalOwnSourceMiB']==[160,256]
transport=json.loads(read(I.parent/'source-full-package-freeze-r1-transport.json'))
summary=transport['remoteSummary']
assert transport['exitCode']==0 and transport['state']=='closed' and transport['transportClosure']['verified']
assert transport['nativeDispatched'] is False and summary['nativeDispatched'] is False
assert summary['controllerPID']==summary['controllerPGID']==72138 and summary['children']==23
assert summary['receiptBytes']==2421654 and summary['receiptSHA256']=='0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8'
for key in ['stdout','stderr']:
 b=read(transport[key]['path']);check(b,transport[key])
freeze=json.loads(read(I.parent/'native-source-freeze-r1.json'))
assert freeze['native']==0 and freeze['sourceOnly'] and freeze['source']=='9585573de71ff804c0f8ac39e442761c23e2340a'
assert freeze['sourceCount']==len(freeze['sourceManifest'])==len(freeze['sourceGitBindings'])==302
assert freeze['sourceBytes']==sum(v['size']for v in freeze['sourceManifest'].values())==3670768
assert freeze['originalContractsCount']==len(freeze['originalContracts'])==6
assert freeze['priorExcerptFindPointersBefore']==freeze['priorExcerptFindPointersAfter'] and len(freeze['priorExcerptFindPointersAfter'])==4
grant=json.loads(read(I.parent.parent/'root-one-original-shared18-source-stage-grant-r1.json'))
assert grant['operator']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and grant['nativeAuthorized'] is False and grant['attempts']==1 and grant['sentinelSeconds']==240
controls=json.loads(read(I/'actual-original-lossless-wire-codec-controls-r1.json'))
assert controls['passed']==26 and controls['failed']==0 and len(controls['cases'])==26
names=[x['case']for x in controls['cases']];assert len(names)==len(set(names))
assert sum(x['accepted']for x in controls['cases'])==1 and all(x['accepted']==x['expectedAccepted']for x in controls['cases'])
assert controls['sourceControlsNotCurrentShared18RawIntake'] and controls['MacRSSClaim'] is False
raw=read(controls['originalRetainedRaw']['path']);check(raw,controls['originalRetainedRaw'])
assert len(raw)==2187049 and sha(raw)=='e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d'
json.loads(raw) # complete retained original input parsed, no codec execution and no filtered receipt
positive=controls['cases'][0];assert positive['returnedBytes']==2187049 and positive['compressedBytes']==250752 and positive['allRawBytesAndFullOriginalValuesEqual']
negative=next(x for x in controls['cases']if x['case']=='reject_over_expansion_before_full_output_allocation')
assert negative['boundedMaxLengthProven'] and negative['returnedBytes']==len(raw)+1
def fragment(s,a,z):
 assert s.count(a)==s.count(z)==1;return textwrap.dedent(s[s.index(a):s.index(z)+len(z)])
encoder=fragment(r,'# BEGIN original lossless receipt wire encoding','# END original lossless receipt wire encoding')
decoder=fragment(l,' # BEGIN bounded original lossless receipt wire decoding',' # END bounded original lossless receipt wire decoding')
assert sha(encoder.encode())==controls['encoderExactSourceSHA256'] and sha(decoder.encode())==controls['decoderExactSourceSHA256']
assert 'zlib.decompressobj(wbits=31)' in decoder
assert 'receiptDecoder.decompress(receiptCompressed,receiptBinding["bytes"]+1)'in decoder
assert 'assert not receiptDecoder.unused_data and not receiptDecoder.unconsumed_tail'in decoder
assert 'assert len(receiptRaw)==receiptBinding["bytes"] and receiptDecoder.eof'in decoder
assert 'assert len(wire.encode("utf-8"))+1<=3*1024**2'in r
checksrc=read(I/'check-original-lossless-wire-codec-r1.py');assert sha(checksrc)=='35cb92fffcc8c8d380aa61e442e26c13646734b8f3899dc35636cac53753d998';ast.parse(checksrc)
assert not (I/'source-full-package-freeze-r1.json').exists()
future=[I/n for n in ['source-independent-read-r1-transport.json','source-independent-read-r1-stdout.bin','source-independent-read-r1-stderr.bin','source-independent-closure-r1.json']]
assert all(not p.exists() for p in future)
packet=json.loads(read(E/'actual-complete-fixed-public-bodies-r1.private.json'))
entry=next(x for x in packet if x['path'].endswith('/LOSSLESS_SOURCE_REVIEW_ENTRY_R1.json'));entry=json.loads(entry['response']['content'])
filePaths={pathlib.Path(m['path']).name:m['path']for m in entry['files']};filePaths['LOSSLESS_SOURCE_REVIEW_ENTRY_R1.json']=str(I/'LOSSLESS_SOURCE_REVIEW_ENTRY_R1.json')
public=[]
for x in packet:
 b=x['response']['content'].encode();assert x['response']['encoding']=='utf-8' and blob(b)==x['response']['sha']
 path=filePaths[pathlib.Path(x['path']).name];local=read(path);assert b==local
 public.append(dict(path=x['path'],localPath=path,bytes=len(b),sha256=sha(b),gitBlob=blob(b),fullBodyEqual=True))
assert len(public)==8 and sum(x['bytes']for x in public)==59571
for m in inv['protectedOriginals']:check(read(m['path']),m)
for c in inv['chains']:check(read(c['original']['path']),c['original']);check(read(c['candidate']['path']),c['candidate'])
proof=dict(schema='pinkha-engine-original-shared18-lossless-reader-independent-mechanical/1',atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),owner='agent-e5f3e53795564c35a8d9e0db3f7368b4',producerOwner='agent-8af61d3d52e94198b2d2a0e250635bbb',wholeChains=chains,unchangedFunctions=functionRows,readerIdentityLiteralMap=literalMap,launcherIdentityLiteralMap=launcherMap,allOtherPrefixAndSuffixBytesEqual=True,protectedOriginals=inv['protectedOriginals'],fullPublicBodies=public,publicCommit='c39f3f4ea7f8ab2cef69fddff289cf9bab9b099f',publicCount=8,publicBytes=59571,sourceCount=302,sourceBytes=3670768,contracts=6,oldPointers=4,ownHistoricalIdentities=24,parentAndBothLocksUnchanged=True,fullReceiptExpected=dict(bytes=2421654,sha256=summary['receiptSHA256'],physicallyReadOnGCP=False),priorAuthenticRaw=controls['originalRetainedRaw'],prior26ActualControlNames=names,producerActualControlsReusedWithoutRerun=True,encoderSHA256=sha(encoder.encode()),decoderSHA256=sha(decoder.encode()),decompressionMaximum='exactExpectedRawLengthPlusOne; original current binding2421654 required',wireBytes=3145728,limitsSeconds=[150,180,210,240],futureReadOutputsAbsent=True,NativeInvocations=0,MacInvocations=0,producerSourceEdits=0,newControlExecutions=0,fullStableReads=reads,verdict='SOURCE_MECHANICAL_CLEAR')
p=E/'whole-original-source-and-wire-mechanical-review-r1.json'
with p.open('x')as f:json.dump(proof,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n')
b=p.read_bytes();print(json.dumps(dict(path=str(p),bytes=len(b),sha256=sha(b),fullReadCount=len(reads),publicCount=8,publicBytes=59571,wholeOperations=[13,8],helpersExact=[2,4],sourceOnly=True)))
