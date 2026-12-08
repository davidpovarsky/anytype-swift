from pathlib import Path
import ast,json,hashlib,datetime,os,stat,sys,re
C=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1')
Q=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r3-independent-custody-r1')
def sha(b):return hashlib.sha256(b).hexdigest()
def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b
def row(p,b=None):
 p=Path(p);b=rd(p) if b is None else b
 return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def wr(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return row(p,b)
def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def funcs(t):
 ls=t.splitlines(keepends=True)
 return {x.name:''.join(ls[x.lineno-1:x.end_lineno]) for x in ast.parse(t).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}

grant=C/'root-one-original-core40-r5-custody-read-r1.json';grantsha='8841f287596c6c2835f3d579b1970f5d306864673a37af74315a7d56494f46ae'
g=json.loads(rd(grant,grantsha))
assert g['authorized'] is True and g['attempts']==1 and g['automaticRetry'] is False and g['newNative'] is False
assert g['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and g['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert g['sourceOnlyEnvelopeMiB']=={'disk':64,'memory':256} and g['sentinelTimeoutSeconds']==570
assert g['readBudgetsBytes']['commandArgument']==114688
review=C/'root-complete-original-core40-r5-custody-source-review-r1.json'
rd(review,'2e1ad3e4f13d7e5cfcff7c6e90fda5ab862ff3b74c5f8846268b797f1e2fced2')
rd(C/'read-current-originals-r1.py','3321b84f5d91a5902156624ca95da057c00e9a5fa363eb1970a4b2fd4716f0c7')
oldpath=C/'launch-current-originals-r1-112k.template.py';old=rd(oldpath,'802c26f7114cf7564f22ec9e40fa169bb0ccb67b3ca2950f6204766b018dfdd4').decode()
for name in ('launch-current-originals-r1.py','one-custody-read-invoker-r1.template.py','authorized-one-custody-read-invocation-r1.py','root-one-custody-read-invocation-intent-r1.json','execution','actual-one-read-binding-r1.json'):
 assert not os.path.lexists(C/name),name
t=old;ops=[]
def rep(a,b,n=1):
 global t
 assert t.count(a)==n,(a[:200],t.count(a),n)
 positions=[m.start() for m in re.finditer(re.escape(a),t)];before=sha(t.encode());t=t.replace(a,b);ops.append({'old':a,'new':b,'count':n,'oldPositions':positions,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(positions)],'beforeSHA256':before,'afterSHA256':sha(t.encode())})

rep('UNBOUND_SEPARATE_ROOT_CORE40_R5_CUSTODY_READ_GRANT',grantsha)
launcher=t;launcherops=ops
assert funcs(launcher)==funcs(old);ast.parse(launcher)
back=launcher
for op in reversed(ops):
 for p in reversed(op['newPositions']):assert back[p:p+len(op['new'])]==op['new'];back=back[:p]+op['old']+back[p+len(op['new']):]
assert back==old
oldinvpath=Q/'one-custody-read-invoker-r1.template.py';oldinv=rd(oldinvpath,'56d57cf91c7af8eeecb13553bc2ac2d630ce51d744e2c787f267ed9e28703293').decode();t=oldinv;ops=[]
for a,b in [
 (str(Q),str(C)),
 ('71e9c28404d64c8988ff4d0e96836c50f32b508bbaaf317afb40a4ca1442d749','3321b84f5d91a5902156624ca95da057c00e9a5fa363eb1970a4b2fd4716f0c7'),
 ('f15d6b16e06f8489c1f7ec38cf9b0ce829a96a628b112b2624b20d98eea673af',sha(launcher.encode())),
 ('f2407f9ccc8e638465b246b54a489567b2a01f208e4e575e25d12f07ca452aa9','4b2a12052462f63fabd2871a7b4b58f5cb4b8ff2c1daa60b3470740626b63317'),
 ('root-one-original-r3-custody-read-grant-r1.json','root-one-original-core40-r5-custody-read-r1.json'),
 ('faa2a1c11d15c9d6d51c89220aed9e7a41be7d9372de0e25593dc6812019fbd4',grantsha),
 ('job_b33cbbcdaf89','job_f1c47ee3e366'),
 ('AUTHORIZED_ORIGINAL_FAILURE_COMPLETE_CUSTODY_READ_ONLY','AUTHORIZED_ORIGINAL_CANDIDATE_COMPLETE_CUSTODY_READ_ONLY')]:
 assert t.count(a)>0
 rep(a,b,t.count(a))
invoker=t;assert funcs(invoker)==funcs(oldinv);ast.parse(invoker)
back=invoker
for op in reversed(ops):
 assert sha(back.encode())==op['afterSHA256']
 for p in reversed(op['newPositions']):assert back[p:p+len(op['new'])]==op['new'];back=back[:p]+op['old']+back[p+len(op['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==oldinv
assert 'with SELF.open("xb")' in invoker and 'with (P/"root-one-custody-read-invocation-intent-r1.json").open("x")' in invoker
assert 'os.execv(sys.executable' in invoker
out=[wr(C/'launch-current-originals-r1.py',launcher.encode()),wr(C/'one-custody-read-invoker-r1.template.py',invoker.encode())]
proof={'schema':'pinkha.core40.r5-original-custody-one-use-final-source-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rootGrant':row(grant),'rootSourceReview':row(review),'reader':row(C/'read-current-originals-r1.py'),'outputs':out,'originals':[row(oldpath),row(oldinvpath)],'launcherOperations':launcherops,'invokerOperations':ops,'allThreeLauncherHelpersExact':{k:sha(v.encode()) for k,v in funcs(launcher).items()},'wholeForwardReverseExact':True,'originalOneUseExclusiveIntentAndSelfBeforeExecUnchanged':True,'currentSourceMiB':[64,256],'actualMacActions':0,'actualNativeActions':0,'actualIntentAbsent':not os.path.lexists(C/'root-one-custody-read-invocation-intent-r1.json'),'actualSelfAbsent':not os.path.lexists(C/'authorized-one-custody-read-invocation-r1.py'),'actualOutputAbsent':not os.path.lexists(C/'execution'),'oneReadAuthorizedAfterCompletePublicationAndFullReadback':True,'automaticRetry':False}
p=wr(C/'actual-one-read-binding-r1.json',js(proof));author=wr(C/'bind-original-grant-and-one-use-invoker-r1.py',Path(__file__).read_bytes())
print(json.dumps({'outputs':out,'proof':p,'author':author,'launcherOperations':len(launcherops),'invokerOperations':len(ops),'actualMacActions':0,'actualNativeActions':0}))
