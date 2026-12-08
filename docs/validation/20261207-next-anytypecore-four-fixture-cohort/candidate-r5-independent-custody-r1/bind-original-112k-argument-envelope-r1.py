from pathlib import Path
import ast,json,hashlib,datetime,os,stat,sys,re,base64,shlex
C=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1')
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

oldpath=C/'launch-current-originals-r1.template.py';newpath=C/'launch-current-originals-r1-112k.template.py'
old=rd(oldpath,'09d3ec2e997ec5bad05295f3a6276a2ba7d03ba603d7f818ab9e299ef89e3ff8').decode()
reader=rd(C/'read-current-originals-r1.py','3321b84f5d91a5902156624ca95da057c00e9a5fa363eb1970a4b2fd4716f0c7')
a='assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"'
b='assert len(argv[-1].encode())<=112*1024,"Bounded exact remote command argument"'
assert old.count(a)==1 and not os.path.lexists(newpath)
position=old.index(a);new=old.replace(a,b)
assert new[:position]+a+new[position+len(b):]==old
assert funcs(new)==funcs(old)
ast.parse(new)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(reader).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-core40-ended-r5-native-custody-read>','exec'))")
argument=shlex.join(['/usr/bin/python3','-c',remote])
assert len(argument.encode())==108817 and 96*1024<len(argument.encode())<=112*1024
out=wr(newpath,new.encode())
proof={'schema':'pinkha.core40.r5-original-custody-measured-argument-literal-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','authority':{'kind':'Explicit Root source-only collaboration instruction','rootAgent':'agent-47d24eb4e77347f6a89ad79ed46edd17','text':'Authorize the measured source-only transport envelope change from the original 96 KiB to 112 KiB (114,688 B) for the exact 108,817 B bound SSH argument. Keep the original launcher mechanism and all file/raw/output/RSS/deadline/identity guards unchanged; retain the 96 KiB proposal and add the literal inverse plus measured argument evidence. Publish and fully read back the complete derivative. This is a concrete transport binding, not Native/replay authorization.'},'original':row(oldpath),'output':out,'reader':row(C/'read-current-originals-r1.py'),'indexedWholeFileInverse':{'old':a,'new':b,'count':1,'oldPosition':position,'newPosition':position,'originalSHA256':sha(old.encode()),'outputSHA256':sha(new.encode()),'fullForwardAndReverseExact':True},'remoteCommandArgumentBytes':len(argument.encode()),'remoteCommandArgumentSHA256':sha(argument.encode()),'argumentIncludesTheCompleteOriginalSource':True,'readerBytes':len(reader),'previousBoundBytes':96*1024,'boundBytes':112*1024,'allThreeOriginalLauncherHelpersExact':{k:sha(v.encode()) for k,v in funcs(new).items()},'allOtherLauncherBytesExact':True,'currentSourceMiB':[64,256],'GCPSourceOnly':True,'MacActions':0,'NativeActions':0,'actualReadGrant':'UNBOUND','original96KiBProposalPreserved':True,'fileRawOutputRSSDeadlineIdentityGuardsUnchanged':True}
p=wr(C/'original-measured-112k-argument-binding-r1.json',js(proof))
author=wr(C/'bind-original-112k-argument-envelope-r1.py',Path(__file__).read_bytes())
print(json.dumps({'output':out,'proof':p,'author':author,'argumentBytes':len(argument.encode()),'argumentSHA256':sha(argument.encode()),'helpers':len(funcs(new))}))
