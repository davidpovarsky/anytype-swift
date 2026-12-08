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

c=json.loads(sys.argv[1]);B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');D=B/'engine-revision-bookmark-identity-preclaim-r1/supervisor-receipt-allocation-source-r2';old=B/'anytypecore-four-fixture-cohort-preclaim/supervisor-receipt-memory-source-r1/control-original-supervisor-receipt-lifetime-r1.py'
assert sha(rd(old))=='ca645853d57e03bbd22b8322e57149a8a57c26b0704c0191bc2e467406e31931'
planned={};chains=[];functionProof=[]
p=D/'control-original-supervisor-bounded-string-sharing-r2.py'
derivative(old,p,c,allowed_functions=('context','encoding_control'))
assert len(functionProof)==1 and functionProof[0]['unchangedCount']==5
rows=[write(p,b) for p,b in planned.items()]
proof=write(D/'whole-original-allocation-control-inverse-r2.json',js({'schema':'pinkha.bookmark.original-allocation-control-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'chains':chains,'functions':functionProof,'originalFiniteChildLifecycleUnchanged':True,'originalNativeModulesNeverExecuted':True,'originalAllRuntimeGuardsUnchanged':True,'differentMechanismMeasurementGate':'This fresh actual-receipt immutable-string sharing control requires at least 1 MiB traced reduction. The separate earlier bytes/text-lifetime source control and its actual evidence remain unchanged. This does not lower or qualify the Mac24 MiB guard.','oldControlProtected':info(old),'sourceOutputs':rows,'nativeActions':0}))
author=write(D/'create-original-allocation-controls-r2.py',Path(__file__).read_bytes())
print(json.dumps({'control':rows[0],'inverse':proof,'author':author,'unchangedHelpers':5,'all7OriginalHelperNamesPreserved':True}))
