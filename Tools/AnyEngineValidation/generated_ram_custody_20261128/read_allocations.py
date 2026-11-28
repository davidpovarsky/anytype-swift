import os,stat,json,time
from pathlib import Path
ROOTS=[('/run/pinkha-w1-structural-component-20261128-attempt1',[28,3044325,16832,0,0]),('/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate',[28,2997207,16832,0,0])]
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
if os.geteuid()!=0 or os.uname().nodename!='torah-social': raise RuntimeError('host authority')
results=[]
for rp,expected in ROOTS:
    p=Path(rp); before=p.lstat()
    if ident(before)[:5]!=expected or p.resolve()!=p: raise RuntimeError('root owner mismatch')
    stack=[(p,'')]; n=0; files=dirs=logical=allocated=0; groups={}; newest=0
    while stack:
        dp,rel=stack.pop(); ds=dp.lstat(); fd=os.open(dp,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
        try:
            if ident(os.fstat(fd))!=ident(ds): raise RuntimeError('directory race')
            with os.scandir(fd) as it: names=sorted(e.name for e in it)
            for name in names:
                child=dp/name; cr=(rel+'/' if rel else '')+name; s=child.lstat(); n+=1
                if n>12000 or s.st_dev!=before.st_dev: raise RuntimeError('bounded cohort')
                if stat.S_ISDIR(s.st_mode): dirs+=1; stack.append((child,cr))
                elif stat.S_ISREG(s.st_mode):
                    if s.st_nlink!=1: raise RuntimeError('shared hardlink')
                    files+=1; logical+=s.st_size; allocated+=s.st_blocks*512; newest=max(newest,s.st_mtime_ns)
                    key=cr.split('/')[0]; g=groups.setdefault(key,{'files':0,'logicalBytes':0,'allocatedBytes':0});g['files']+=1;g['logicalBytes']+=s.st_size;g['allocatedBytes']+=s.st_blocks*512
                else: raise RuntimeError('nonregular cohort member '+cr)
            if ident(os.fstat(fd))!=ident(ds): raise RuntimeError('directory mutation')
        finally: os.close(fd)
    if ident(p.lstat())!=ident(before): raise RuntimeError('root mutation')
    results.append({'root':rp,'rootIdentity':ident(before),'entries':n,'files':files,'directories':dirs,'logicalBytes':logical,'allocatedFileBytes':allocated,'newestMTimeNS':newest,'topLevelAllocation':groups})
mem={}
with open('/proc/meminfo') as f:
    for line in f:
        k,_,v=line.partition(':'); bits=v.split()
        if k in ('MemAvailable','MemFree','Shmem','SwapFree'): mem[k]=int(bits[0])*1024
print(json.dumps({'status':'READ_ONLY_GENERATED_RAM_COHORT_ALLOCATION','atUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'roots':results,'memoryBytes':mem,'fileContentsRead':0,'mutations':0,'processSignals':0},sort_keys=True))
