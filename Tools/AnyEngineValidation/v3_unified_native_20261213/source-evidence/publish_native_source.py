"""Commit only verified original Global P2P/LAN postimages on the real native parent."""
import hashlib,json,os,pathlib,subprocess,time
BARE='/mnt/development/projects/pinkha-noga-native-lan-49d39a71.git'
ROOT=pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
BASE='16c5d90bd3393dd19eac8e6f1a69875ea12e45d1'
BRANCH='refs/heads/codex/pinkha-v3-noga-unified-p2p-20261213'
OUT=ROOT/'native-publication01'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def git(*args,data=None,env=None):return subprocess.check_output(['git','--git-dir='+BARE,*args],input=data,env=env)
def tree(commit):
 out={}
 for line in git('ls-tree','-rz',commit).split(b'\0'):
  if not line:continue
  spec,name=line.split(b'\t',1);mode,typ,blob=spec.decode().split()
  assert typ=='blob'
  out[name.decode()]={'mode':mode,'blob':blob}
 return out
def put(name,raw):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
def main():
 OUT.mkdir()
 put('.storage-pin',b'Noga unified native source publication; preserve.\n')
 finalRaw=(ROOT/'feature-source04/FINAL-SOURCE.json').read_bytes()
 assert digest(finalRaw)=='d50ec9d5f923668be22ee054150ef194ca8229d19681d4c5ad6299ab04b25655'
 final=json.loads(finalRaw);assert final['pass'] and final['syntaxOnly']['exit']==0
 protocolRaw=(ROOT/'protocol-preservation01/stdout.json').read_bytes()
 assert digest(protocolRaw)=='69e566a99ec58a8f6a1dbe5e9f0017935aa84c7196a49a68a6021dbf75000672'
 assert json.loads(protocolRaw)['pass']
 baseline=json.loads((ROOT/'proto-original-baseline-attempt02/RESULT.json').read_text())
 assert baseline['generated_pass'] and baseline['baselineByteExact'] is False
 eqRaw=(ROOT/'proto-original-baseline-attempt02/SOURCE-EQUIVALENCE.json').read_bytes()
 assert digest(eqRaw)=='c8814d4a7fc5ba0438188401378788c496ee56270cd0046b4291f76a0240d018'
 assert json.loads(eqRaw)['sourceEquivalent']
 beforeRefs=git('show-ref');before=tree(BASE)
 assert not subprocess.run(['git','--git-dir='+BARE,'show-ref','--verify','--quiet',BRANCH]).returncode==0
 env=dict(os.environ,GIT_INDEX_FILE=str(OUT/'index'))
 git('read-tree',BASE,env=env)
 rows={}
 for name,row in final['postimages'].items():
  raw=(ROOT/'feature-source04/source'/name).read_bytes()
  assert len(raw)==row['bytes'] and digest(raw)==row['sha256']
  blob=git('hash-object','-w','--stdin',data=raw).decode().strip()
  assert blob==row['blob'] and row['mode'] in ('100644','100755')
  git('update-index','--add','--cacheinfo',row['mode'],blob,name,env=env)
  rows[name]={**row,'before':before.get(name)}
 newTree=git('write-tree',env=env).decode().strip()
 after=tree(newTree);assert set(before)<=set(after)
 changed={n for n in after if before.get(n)!=after[n]}
 assert changed==set(rows),(changed.symmetric_difference(rows))
 retained={n for n in before if n not in changed}
 assert all(after[n]==before[n] for n in retained)
 anyNames={n for n in before if n.startswith('any/')}
 witnesses={n for n in before if 'witness' in n.lower()}
 assert anyNames<=retained and witnesses<=retained
 assert {'go.work','go.work.sum','heart/docs/proto.md','sync/commonspace/object/acl/syncacl/witness_read.go'}<=retained
 identity=dict(env,GIT_AUTHOR_NAME='Noga',GIT_AUTHOR_EMAIL='noga@pinkha.local',GIT_COMMITTER_NAME='Noga',GIT_COMMITTER_EMAIL='noga@pinkha.local')
 message=b'Integrate original Global P2P into unified Heart and Any source\n\nCompose upstream PR3386 plus its refusal and race fixes with the existing\nHeart custom source, adopt the required original any-sync delta, and retain\nthe iOS Bonjour adapter. Regenerate protobuf through the original pinned\ngogo fork. Source protocol checks retain all 358 existing RPCs and add\nAccountGlobalP2PSet. Apple compilation, native ABI and LAN remain untested.\n'
 commit=git('commit-tree',newTree,'-p',BASE,data=message,env=identity).decode().strip()
 git('update-ref',BRANCH,commit,'0'*40)
 refsAfter=git('show-ref').splitlines()
 assert [x for x in refsAfter if not x.endswith(b' '+BRANCH.encode())]==beforeRefs.splitlines()
 assert git('rev-parse',BRANCH).decode().strip()==commit
 bundle=OUT/'Pinkha_Unified_Heart_Any_GlobalP2P.bundle'
 git('bundle','create',str(bundle),BRANCH,'^'+BASE)
 verify=subprocess.run(['git','--git-dir='+BARE,'bundle','verify',str(bundle)],capture_output=True,text=True)
 assert verify.returncode==0
 put('bundle-verification.log',(verify.stdout+verify.stderr).encode())
 put('native-source.patch',git('diff','--binary',BASE,commit))
 counts={k:sum(1 for n in after if n.startswith(k+'/')) for k in ('any','heart','sync')}
 counts['workspace']=sum(1 for n in after if '/' not in n)
 result={'schema':'pinkha-unified-native-source-publication-v1','parent':BASE,'commit':commit,'tree':newTree,
 'branch':BRANCH,'files':len(after),'componentCounts':counts,'changed':len(changed),'retained':len(retained),
 'additions':len(set(after)-set(before)),'deletions':0,'preservedAny':len(anyNames),'preservedWitnesses':len(witnesses),
 'allOtherRefsUnchanged':True,'commonAncestorWithUpstreamAsserted':False,
 'featureComparisonBase':'5ffd2854e89ccd723fee0106d8d2b6719f019481','feature':'5e5c5ab0c93df687d2781c7c4de0af2016ca8a36',
 'lateOriginalFixes':['840697460588f3d2cf43ec6d5b878bdcc6fa0b5c','0ba57a410ead5db57d3af4ed118f60392e84ea00'],
 'syncOriginalComparison':['5d71ccad5db77997df2d2426011ebae4e7600d98','cac06e198520da81c8c7c17a4a0cb4c4f1a74626'],
 'postimages':rows,'protocolPreservationSHA256':digest(protocolRaw),'baselineRawByteExact':False,
 'baselineSourceEquivalentSHA256':digest(eqRaw),'legacyGeneratedDocumentation':final['legacyGeneratedDocumentation'],
 'bundle':{'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':digest(bundle.read_bytes())},
 'scope':'Source composed and generated. Native Apple compilation/full ABI/LAN/runtime not run.',
 'producerSHA256':digest(pathlib.Path(__file__).read_bytes())}
 raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode();put('PUBLICATION.json',raw)
 print(json.dumps({k:v for k,v in result.items() if k!='postimages'}|{'receiptSHA256':digest(raw)}))
if __name__=='__main__':main()
