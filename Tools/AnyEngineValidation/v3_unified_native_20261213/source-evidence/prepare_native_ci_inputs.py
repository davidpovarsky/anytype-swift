"""Prepare exact inputs for the original unified native materializer.
The source is a real Git commit. Historical manifests and receipts are retained.
"""
import copy,gzip,hashlib,io,json,os,pathlib,subprocess,tarfile
APP='/mnt/development/projects/pinkha-shira-v3-49d39a71.git'
NATIVE='/mnt/development/projects/pinkha-noga-native-lan-49d39a71.git'
COMMIT='de1ac2132439604a3e62fe141f8a1f781181afc5'
PARENT='16c5d90bd3393dd19eac8e6f1a69875ea12e45d1'
APP_BASE='4728c190ce6372abf673cd24cdbaf3549c01c282'
OLD='Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/'
ROOT=pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
OUT=ROOT/'native-ci-inputs01'
PREFIX='Tools/AnyEngineValidation/v3_unified_native_20261213'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def git(repo,*args):return subprocess.check_output(['git','--git-dir='+repo,*args])
def rawold(name):return git(APP,'show',APP_BASE+':'+OLD+name)
def rawjson(o):return (json.dumps(o,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode()
def put(name,b):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 os.chmod(p,0o600)
 return {'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def main():
 OUT.mkdir();put('.storage-pin',b'Noga original native producer successor inputs; preserve.\n')
 oldraw=rawold('current-manifest.json');assert sha(oldraw)=='49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35'
 old=json.loads(oldraw)
 omraw=rawold('current-modes.json');assert sha(omraw)=='3fd4ab804dbeaf0538deaa23a3bbe97b773edbca7d872461626628ea5e135239'
 oldmodes=json.loads(omraw)
 e305raw=(ROOT/'e305-manifest.original.json').read_bytes();assert sha(e305raw)=='e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07'
 e305=json.loads(e305raw)
 emraw=rawold('e305-source-modes.original.json');assert sha(emraw)=='085476669ffe0c059263780fbc0445d4ac17dbebd6a8f7467709f836c6f005e4'
 emodes=json.loads(emraw);assert set(emodes)==set(e305['files'])
 rows={}
 for line in git(NATIVE,'ls-tree','-rz',COMMIT).split(b'\0'):
  if not line:continue
  spec,path=line.split(b'\t',1);mode,typ,oid=spec.decode().split();assert typ=='blob' and mode in ('100644','100755')
  rows[path.decode()]={'mode':mode,'blob':oid}
 assert len(rows)==5199 and set(e305['files'])<=set(rows)
 nativeTree=git(NATIVE,'rev-parse',COMMIT+'^{tree}').decode().strip()
 files={};modes={};bodies={};objects={}
 process=subprocess.Popen(['git','--git-dir='+NATIVE,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 for name,row in sorted(rows.items()):
  process.stdin.write((row['blob']+'\n').encode());process.stdin.flush()
  header=process.stdout.readline().decode().split();assert header[0]==row['blob'] and header[1]=='blob'
  raw=process.stdout.read(int(header[2]));assert len(raw)==int(header[2]) and process.stdout.read(1)==b'\n' and blob(raw)==row['blob']
  files[name]={'bytes':len(raw),'sha256':sha(raw)}
  mode=oldmodes.get(name,int(row['mode'][-3:],8));assert mode in (0o600,0o644,0o700,0o755)
  assert bool(mode&0o111)==(row['mode']=='100755')
  modes[name]=mode;objects[name]=row
  if files[name]!=e305['files'].get(name) or mode!=emodes.get(name):bodies[name]=raw
 process.stdin.close();assert process.wait(timeout=5)==0
 counts={key:sum(n.startswith(key+'/') for n in files) for key in ('any','heart','sync')};counts['workspace']=2
 assert counts=={'any':1745,'heart':2871,'sync':581,'workspace':2}
 componentTrees={key:git(NATIVE,'rev-parse',COMMIT+':'+pre).decode().strip() for key,pre in {'heart':'heart','any':'any','sync':'sync','sdk':'any/.runtime-artifacts/sdk-source'}.items()}
 authority={'schema':'pinkha-v3-real-native-git-source-map-v1','nativeGitCommit':COMMIT,'nativeGitParent':PARENT,'nativeGitTree':nativeTree,'componentTrees':componentTrees,'componentCounts':counts,'files':files,'modes':modes,
 'commonAncestorWithUpstreamAsserted':False,'upstreamFeature':'5e5c5ab0c93df687d2781c7c4de0af2016ca8a36',
 'upstreamComparisonBase':'5ffd2854e89ccd723fee0106d8d2b6719f019481','lateOriginalFixes':['840697460588f3d2cf43ec6d5b878bdcc6fa0b5c','0ba57a410ead5db57d3af4ed118f60392e84ea00'],
 'syncUpstreamComparison':['5d71ccad5db77997df2d2426011ebae4e7600d98','cac06e198520da81c8c7c17a4a0cb4c4f1a74626'],
 'scope':'Exact committed source only; Apple compilation, binary ABI and runtime unqualified.'}
 ar=put('inputs/native-source-map.json',rawjson(authority));assert ar['bytes']<=2*1024**2
 composition={'schema':'pinkha-v3-unified-native-source-composition-v1','newNativeGitParent':PARENT,'newNativeGitCommit':COMMIT,
 'nativeGitTree':nativeTree,'componentTrees':componentTrees,'commonAncestorWithUpstreamAsserted':False,
 'e305ManifestSHA256':sha(e305raw),'predecessorManifestSHA256':sha(oldraw),'historicalComponentPins':old['sourcePins'],
 'nativeMapRepositoryPath':PREFIX+'/inputs/native-source-map.json','nativeMapGitBlob':ar['gitBlob'],'nativeMapSHA256':ar['sha256'],
 'upstreamFeature':authority['upstreamFeature'],'upstreamComparisonBase':authority['upstreamComparisonBase'],
 'lateOriginalFixes':authority['lateOriginalFixes'],'syncUpstreamComparison':authority['syncUpstreamComparison'],
 'protocolPreservationSHA256':'69e566a99ec58a8f6a1dbe5e9f0017935aa84c7196a49a68a6021dbf75000672',
 'sourcePublicationReceiptSHA256':'fbcbae40c1b8b0ce8127a4892960d99f66ba0e4a1f7f54494e38f1327d40c531'}
 keep=['deploymentTarget','gomobileModule','gomobileVersion','mobileGatewayContract','packages','purpose','schemaVersion','tags','toolchain']
 manifest={key:copy.deepcopy(old[key]) for key in keep}
 manifest.update(files=files,sourcePins={key:COMMIT for key in ('any','heart','sdk','sync')},runtimeBuildDate='2026-12-13',
  predecessorManifest={'commit':APP_BASE,'path':OLD+'current-manifest.json','bytes':len(oldraw),'sha256':sha(oldraw),'scope':'Historical source composition and prior facts; no acceptance inherited.'},
  currentColdNativeSourceComposition={'schema':'pinkha-v3-current-native-source-composition-v1','sourceAuthority':composition,
   'componentCounts':counts,'sourceFiles':len(files),'sourceBytes':sum(v['bytes'] for v in files.values()),
   'allE305PathsPreserved':True,'actualCurrentNativeProduct':None,'actualCurrentRuntimeAcceptance':None,
   'sourcePinsScope':'All four sourcePins identify the real unified Git commit and the corresponding component prefix, not an upstream tag.'})
 mr=put('inputs/current-manifest.json',rawjson(manifest));assert mr['bytes']<=2*1024**2
 mor=put('inputs/current-modes.json',rawjson(modes))
 delta={'schema':'pinkha-native-e305-to-current-delta-v1','beforeManifestSHA256':sha(e305raw),'afterManifestSHA256':mr['sha256'],'deleted':[],
  'sourceAuthority':composition,'files':{n:{'before':e305['files'].get(n),'after':files[n],'beforeMode':emodes.get(n),'mode':modes[n]} for n in sorted(bodies)}}
 dr=put('inputs/current-delta-index.json',rawjson(delta))
 tarPath=OUT/'inputs/current-delta.tar.gz'
 with tarPath.open('xb') as stream:
  with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0,filename='') as gz:
   with tarfile.open(fileobj=gz,mode='w',format=tarfile.PAX_FORMAT) as tar:
    for name,body in sorted(bodies.items()):
     info=tarfile.TarInfo(name);info.size=len(body);info.mode=modes[name];info.uid=info.gid=0;info.mtime=0;tar.addfile(info,io.BytesIO(body))
 os.chmod(tarPath,0o600)
 assert sum(len(x) for x in bodies.values())<=64*1024**2
 with tarfile.open(tarPath,'r:gz') as tar:
  members=tar.getmembers();assert len(members)==len(bodies)
  for member in members:assert member.isfile() and member.mode==modes[member.name] and tar.extractfile(member).read()==bodies[member.name]
 receipt={'schema':'pinkha-v3-native-ci-input-preparation-v1','nativeCommit':COMMIT,'nativeParent':PARENT,'nativeTree':nativeTree,'componentTrees':componentTrees,'componentCounts':counts,
 'authority':ar,'manifest':mr,'modes':mor,'deltaIndex':dr,
 'deltaArchive':{'bytes':tarPath.stat().st_size,'sha256':sha(tarPath.read_bytes()),'gitBlob':blob(tarPath.read_bytes())},
 'e305SourceFiles':len(e305['files']),'currentSourceFiles':len(files),'deltaFiles':len(bodies),'deltaUnpackedBytes':sum(len(b) for b in bodies.values()),
 'predecessorOriginalSourceMapSHA256':sha(oldraw),'e305OriginalManifestSHA256':sha(e305raw),'e305OriginalModesSHA256':sha(emraw),
 'mobileIdentityHashes':{n:files[n] for n in ('any/mobile/android/mobile.go','any/mobile/android/network_binding.go')},
 'state':'INPUTS_PREPARED_NOT_NATIVE_BUILT','producerSHA256':sha(pathlib.Path(__file__).read_bytes())}
 put('INPUTS.json',rawjson(receipt));print(json.dumps(receipt))
if __name__=='__main__':main()
