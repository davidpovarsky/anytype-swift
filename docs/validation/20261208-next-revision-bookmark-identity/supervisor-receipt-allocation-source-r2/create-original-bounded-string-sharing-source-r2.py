from pathlib import Path
import ast,datetime,hashlib,json,os,re,stat,sys
def sha(b):return hashlib.sha256(b).hexdigest()


def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b


def info(p,b=None):
 p=Path(p);b=rd(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b)}


def write(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return info(p,b)


def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()


def funcs(t):
 lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}


def inverse(old,new,changes):
 now=new
 for op in reversed(changes):
  assert sha(now.encode())==op['afterSHA256']
  for p in reversed(op['newPositions']):
   assert now[p:p+len(op['new'])]==op['new']
   now=now[:p]+op['old']+now[p+len(op['new']):]
  assert sha(now.encode())==op['beforeSHA256']
 assert now==old


def replace(t,a,b,changes,expected=None):
 n=t.count(a);assert n>0 and (expected is None or n==expected),(a[:100],n,expected)
 ps=[m.start() for m in re.finditer(re.escape(a),t)];out=t.replace(a,b)
 changes.append({'old':a,'new':b,'count':n,'oldPositions':ps,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(ps)],'beforeSHA256':sha(t.encode()),'afterSHA256':sha(out.encode())})
 return out


def derivative(src,dst,maps,allowed_functions=()):
 old=rd(src).decode();new=old;steps=[]
 for a,b,count in maps:new=replace(new,a,b,steps,count)
 inverse(old,new,steps)
 if str(src).endswith('.py'):
  fo=funcs(old);fn=funcs(new);assert set(fo)==set(fn)
  changed=[k for k in fo if fo[k]!=fn[k]];assert set(changed)<=set(allowed_functions),(str(src),changed)
  functionProof.append({'original':str(src),'successor':str(dst),'changedFunctions':changed,'unchangedFunctionHashes':{k:sha(v.encode()) for k,v in fo.items() if k not in changed},'unchangedCount':len(fo)-len(changed),'functionCount':len(fo)})
  ast.parse(new)
 planned[Path(dst)]=new.encode();chains.append({'original':info(src),'output':info(dst,new.encode()),'operations':steps,'fullInverseExact':True})
 return new

c=json.loads(sys.argv[1]);B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');E=B/'engine-revision-bookmark-identity-preclaim-r1';D=E/'supervisor-receipt-allocation-source-r2';N=E/'native-retained-controls-r1';P=N/'baseline/actual-outcome-intake-r1/complete-raw-read-r1'
assert not D.exists();assert c['fresh']['namespaceExists'] is False and not c['fresh']['matchingProcessLines']
sources={
 N/'baseline/outer/remote_supervisor.py':'42648cfba6a2c65e0dac620f74b4d8c9e8d3b0710c9fe532cab0faabab294519',
 P/'decoded-private-originals-r1/026-receipt.json':'ab442b8639eb8d0484dd6269b7f91a44f606c31c5530cdde8e2eb7181808d7bf',
 P/'decoded-private-originals-r1/034-pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r1-20261208.json':'75d94a63fdc5f57ad284f9195bd00aaa0caa7562283640f8b0b85d1a9cf2cd6d',
 B/'anytypecore-four-fixture-cohort-preclaim/supervisor-receipt-memory-source-r1/control-original-supervisor-receipt-lifetime-r1.py':'ca645853d57e03bbd22b8322e57149a8a57c26b0704c0191bc2e467406e31931',
 B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-bookmark-baseline-r1.json':'a55a7c857ccde4d9db45fd6cd054c083bd10fc2ea345e4319d9570d55f9d6cbd'}
for p,h in sources.items():assert sha(rd(p))==h,(str(p),sha(rd(p)),h)
D.mkdir()
planned={};chains=[];functionProof=[]
out=D/'remote_supervisor.receipt-string-sharing.py'
derivative(N/'baseline/outer/remote_supervisor.py',out,[(c['old'],c['repl'],1)],allowed_functions=('reconcile',))
assert len(functionProof)==1 and functionProof[0]['unchangedCount']==11
assert planned[out].count(b'24*MIB')==rd(N/'baseline/outer/remote_supervisor.py').count(b'24*MIB')
rows=[write(p,b) for p,b in planned.items()]
author=write(D/'create-original-bounded-string-sharing-source-r2.py',Path(__file__).read_bytes())
observations=write(D/'actual-original-receipt-allocation-observations-r1.json',js({'schema':'pinkha.bookmark.supervisor-actual-allocation-observations/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freshOwnScope':c['fresh'],'exactOriginalPrefix':c['actualPrefix'],'initialUnboundedDictionaryStringExperiment':c['dictionaryStringsExperiment'],'initialUnboundedAllStringExperiment':c['allStringsExperiment'],'sourceDerivativeMeasured':False,'allOriginalMacFailuresRetained':True,'actualMacPeakBytes':31686656,'unchangedMacGuardBytes':24*1024**2,'newMacAcceptance':False,'nativeActions':0}))
after={str(p):sha(rd(p)) for p in sources};assert after=={str(p):h for p,h in sources.items()}
proof=write(D/'whole-original-supervisor-source-inverse-r2.json',js({'schema':'pinkha.bookmark.supervisor-bounded-string-sharing-source-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent_id':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','status':'SOURCE_ONLY_UNBOUND_NO_NATIVE','rootContinuation':'Original supervisor allocation/lifetime diagnosis and narrow source correction under the existing source64/256 allocation; no Mac or Native authority.','sourceRole':info(list(sources)[-1]),'chains':chains,'wholeFunctionProof':functionProof,'sourceOutput':rows,'author':author,'actualObservations':observations,'originalInputsUnchanged':after,'immutableStringCacheLimits':{'entries':8192,'valueObjectBytes':512*1024},'allOriginalReceiptFieldsAndTypesRetained':True,'allOriginalRuntimeGuardsUnchanged':True,'nativeInvocations':0,'Mac24MiBQualified':False,'originalArchiveCustodyQualificationUnchanged':True}))
print(json.dumps({'source':rows[0],'inverse':proof,'observations':observations,'author':author,'unchangedTopLevelHelpers':11,'changedFunction':'reconcile','nativeActions':0}))
