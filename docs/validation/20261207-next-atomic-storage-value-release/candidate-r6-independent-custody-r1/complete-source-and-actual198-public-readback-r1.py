import pathlib,json,hashlib,sys,subprocess,datetime,os,base64,urllib.parse
A=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim')
N=A/'candidate-r6-independent-custody-r1';D=N/'source-and-raw-publication-r1/full-public-readback-r1'
D.mkdir(mode=0o700,parents=True,exist_ok=True)
COMMIT='4dc92fab6b85f5b4b20c00be195e2a2f1a65fe6e'
PARENT='28964aea7cceafeb2beec1b6da9d7018dfd37932'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def info(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b),gitBlob=blob(b))
def put(p,b):
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
def jb(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
ip=N/'source-and-complete-raw-publication-input-r1.json';ib=ip.read_bytes();assert sha(ib)=='9e3b5df9d47fa3e64957ab30f2adc30859bb81d02e7075d4377dead2219f1d13'
rows=[{k:x[k] for k in ['path','bytes','sha256']}|{'gitBlob':x['gitBlobSHA']} for x in json.loads(ib)['rows']]+[info(ip)]
assert len(rows)==36 and sum(x['bytes'] for x in rows)==5328902
start=int(sys.argv[1]);limit=int(sys.argv[2]);assert start>=0 and 1<=limit<=15
results=[]
for i in range(start,min(start+limit,len(rows))):
 row=rows[i];p=pathlib.Path(row['path']);expected=p.read_bytes();assert len(expected)==row['bytes'] and sha(expected)==row['sha256'] and blob(expected)==row['gitBlob']
 path=PREFIX+p.relative_to(A).as_posix();rp=D/(str(i).zfill(2)+'.receipt.json');rawp=D/(str(i).zfill(2)+'.github-response.json')
 blobp=D/(str(i).zfill(2)+'.github-blob-response.json')
 if rp.exists():
  r=json.loads(rp.read_bytes());assert r['source']==row and r['commit']==COMMIT and r['wholeBytesEqual']
  response=(blobp if blobp.exists() else rawp).read_bytes();v=json.loads(response);actual=base64.b64decode(v['content'],validate=False)
  assert actual==expected and v['sha']==row['gitBlob'];results.append(dict(index=i,reusedCompleteVerifiedRead=True));continue
 if rawp.exists():response=rawp.read_bytes()
 else:
  api='repos/davidpovarsky/anytype-swift/contents/'+urllib.parse.quote(path,safe='/')+'?ref='+COMMIT
  cp=subprocess.run(['gh','api',api],capture_output=True,timeout=15,env=dict(os.environ,GH_PROMPT_DISABLED='1',GIT_TERMINAL_PROMPT='0'))
  assert cp.returncode==0,(i,cp.returncode,cp.stderr.decode())
  response=cp.stdout;assert len(response)<=2*row['bytes']+65536;put(rawp,response)
 v=json.loads(response);assert v['sha']==row['gitBlob'] and v['path']==path
 if v['encoding']!='base64':
  assert v['encoding']=='none' and row['bytes']>1024**2
  if blobp.exists():response=blobp.read_bytes()
  else:
   cp=subprocess.run(['gh','api','repos/davidpovarsky/anytype-swift/git/blobs/'+row['gitBlob']],capture_output=True,timeout=20,env=dict(os.environ,GH_PROMPT_DISABLED='1',GIT_TERMINAL_PROMPT='0'))
   assert cp.returncode==0,(i,cp.returncode,cp.stderr.decode())
   response=cp.stdout;assert len(response)<=2*row['bytes']+65536;put(blobp,response)
  v=json.loads(response)
 assert v['encoding']=='base64';actual=base64.b64decode(v['content'],validate=False)
 assert actual==expected and len(actual)==row['bytes'] and sha(actual)==row['sha256'] and blob(actual)==v['sha']==row['gitBlob']
 r=dict(commit=COMMIT,publicPath=path,source=row,actualBytes=len(actual),actualSHA256=sha(actual),actualGitBlob=v['sha'],wholeBytesEqual=True,completeResponse=info(rawp),atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
 if blobp.exists():r['completeBlobResponse']=info(blobp)
 put(rp,jb(r));results.append(dict(index=i,bytes=len(actual),completeExact=True))
done=[p for p in D.glob('*.receipt.json')];proof=None
if len(done)==len(rows):
 complete=[json.loads((D/(str(i).zfill(2)+'.receipt.json')).read_bytes()) for i in range(len(rows))]
 for row in rows:
  p=pathlib.Path(row['path']);b=p.read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==row['gitBlob']
 cp=subprocess.run(['gh','api','repos/davidpovarsky/anytype-swift/compare/'+PARENT+'...'+COMMIT],capture_output=True,timeout=20,env=dict(os.environ,GH_PROMPT_DISABLED='1',GIT_TERMINAL_PROMPT='0'))
 assert cp.returncode==0,cp.stderr.decode()
 compare=json.loads(cp.stdout);assert compare['ahead_by']==1 and compare['behind_by']==0
 assert len(compare['files'])==36 and all(x['status']=='added' for x in compare['files'])
 assert {x['filename'] for x in compare['files']}=={x['publicPath'] for x in complete}
 cpfile=D/'complete-parent-compare.json'
 if cpfile.exists():assert cpfile.read_bytes()==cp.stdout
 else:put(cpfile,cp.stdout)
 v=dict(schema='pinkha.atomic-candidate-r6-original-custody-source-and-complete198-raw-public-readback/1',atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sourceCommit=COMMIT,parentCommit=PARENT,fileCount=36,totalBytes=5328902,allWholePublicBytesSHA256AndGitBlobsExact=True,files=complete,completeParentCompare=info(cpfile),only36AddedDocsPaths=True,productAndIdentical10FixturesUnchanged=True,allPriorFailureEvidenceRetained=True,MacActionsByThisReadback=0,NativeInvocationsByThisReadback=0,actualOriginalNativeJob='job_e9b8885e40b2',actualOriginalNativeCounts={'passed':10,'failed':0,'skipped':0},actualOriginalAllExits0AndBothHostClosure=True,independentRawReadExecuted=True,complete22WitnessContentQualified=False,independentArchiveLiveCustodyQualified=False,resourceRelease=False)
 import gzip
 gzrow=next(x for x in complete if x["publicPath"].endswith("/complete-original198-raw-envelope-r6.json.gz"))
 gzresponse=gzrow.get("completeBlobResponse",gzrow["completeResponse"])
 gzj=json.loads(pathlib.Path(gzresponse["path"]).read_bytes())
 gzbody=base64.b64decode(gzj["content"]);envb=gzip.decompress(gzbody)
 assert len(envb)==19572443 and sha(envb)=="6fee19f6226e96a945ca497d3de30f4abdb26d6510360c25af5f6b652e034ea3"
 env=json.loads(envb);rp=A/"candidate-r6-actual-result-observation-r1/complete-original-raw-readback-r6.json";rawproof=json.loads(rp.read_bytes())
 assert len(env["files"])==len(rawproof["rows"])==198 and env["totalRawBytes"]==14577247
 bypath={x["original"]["path"]:x for x in rawproof["rows"]}
 for rr in env["files"]:
  b=base64.b64decode(rr["base64"],validate=True);row=bypath[rr["path"]]
  assert len(b)==rr["bytes"]==row["local"]["bytes"] and sha(b)==rr["sha256"]==row["local"]["sha256"]
  assert b==pathlib.Path(row["local"]["path"]).read_bytes()
 v["wholePublicLosslessEnvelopeVerified"]=True;v["wholePublicDecodedRawFiles"]=198;v["wholePublicDecodedRawBytes"]=14577247
 v["actualRawReadJob"]="job_ec138bf7534b";v["custodyReaderExecutionAuthorized"]=False
 pp=N/'complete-source-and-actual198-public-readback-r1.json'
 if pp.exists():
  old=json.loads(pp.read_bytes());assert old['sourceCommit']==COMMIT and old['files']==complete
 else:put(pp,jb(v))
 proof=info(pp)
print(json.dumps(dict(batchStart=start,batchResults=results,completeFiles=len(done),totalFiles=36,proof=proof,MacActions=0,NativeInvocations=0)))
