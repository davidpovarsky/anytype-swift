import pathlib,subprocess,json,hashlib,os
root=pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
out=root/'feature-source04';src=out/'source';g='/mnt/development/projects/pinkha-noga-native-lan-49d39a71.git'
def rec(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
result={'steps':[],'pass':False}
try:
 for label,expected in [('refusal','5bb74347682a2022d61546a3f9dad859a3527d92e80fb765aaa7ef9992f4cf82'),('race','d39eadf4294be2e31354370bcb323ac2b09547d32a52ab3e42e4095fce49be51')]:
  p=out/(label+'-original.patch');assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
  for check in (True,False):
   cmd=['git','apply',*(['--check'] if check else []),str(p)]
   r=subprocess.run(cmd,cwd=src/'heart',capture_output=True)
   result['steps'].append({'argv':cmd,'cwd':str(src/'heart'),'exit':r.returncode,'stderr':r.stderr.decode()})
   assert r.returncode==0,r.stderr
 generated=root/'proto-original-candidate-attempt01'
 receipts=json.loads((generated/'RESULT.json').read_bytes())
 assert receipts['generated_pass']
 for rel,pin in receipts['outputs'].items():
  raw=(generated/'postimages'/rel).read_bytes();assert rec(raw)['sha256']==pin['sha256']
  path=src/'heart'/rel;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(raw)
  path.chmod(0o644)
 path=src/'heart/core/block/object/treemanager/treemanager.go'
 result['treeImportsBefore']=rec(path.read_bytes())
 gofmt='/mnt/development/projects/evidence/pinkha-shira-v3-49d39a71/noga-native-lan-toolchain/go/bin/gofmt'
 r=subprocess.run([gofmt,'-w',str(path)],capture_output=True);assert r.returncode==0,r.stderr
 result['treeImportsAfter']=rec(path.read_bytes())
 files=sorted(str(p) for p in src.rglob('*.go'))
 r=subprocess.run([gofmt,'-e','-l',*files],capture_output=True,timeout=30)
 (out/'gofmt-parse.stdout.log').write_bytes(r.stdout);(out/'gofmt-parse.stderr.log').write_bytes(r.stderr)
 result['syntaxOnly']={'exit':r.returncode,'files':len(files),'nonCanonicalFormatting':r.stdout.decode().splitlines(),'stderr':r.stderr.decode()}
 assert r.returncode==0,r.stderr
 records={}
 for p in sorted(src.rglob('*')):
  if p.is_file():
   raw=p.read_bytes();assert not any(line.startswith((b'<<<<<<< ',b'>>>>>>> ',b'||||||| ')) for line in raw.splitlines()),str(p)
   records[str(p.relative_to(src))]={**rec(raw),'mode':'100755' if p.stat().st_mode&0o111 else '100644'}
 result['postimages']=records
 result['legacyGeneratedDocumentation']={'path':'heart/docs/proto.md','disposition':'Retain original native reference byte-exact; full documentation generator not run in this source build. New canonical schema, generated Go API and original docs/AccountDeviceP2P.md carry the feature.'}
 result['pass']=True
except BaseException as e: result['error']=type(e).__name__+': '+str(e)
raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(out/'FINAL-SOURCE.json').write_bytes(raw)
print(json.dumps({'pass':result['pass'],'error':result.get('error'),'paths':len(result.get('postimages',{})),'syntaxOnly':result.get('syntaxOnly'),'receipt':rec(raw)}))
