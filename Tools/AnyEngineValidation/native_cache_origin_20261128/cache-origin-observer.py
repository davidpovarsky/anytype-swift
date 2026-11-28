import os, stat, json, time
from pathlib import Path
def require(ok, message):
    if not ok: raise RuntimeError(message)
def ident(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]
def physical(path):
    current = Path('/')
    parts=[]
    for part in Path(path).parts[1:]:
        current /= part
        info = current.lstat()
        require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode), 'physical directory component '+str(current))
        parts.append({'path':str(current),'identity':ident(info)})
    return parts
require(os.geteuid()==0 and os.uname().nodename=='torah-social','Oracle host')
cache='/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
parts=physical(cache)
require(parts[-1]['identity']==[2064,168240,16832,0,0],'exact actual T2 cache origin')
root=Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127')
newpaths=[root/'runtime-attempt9',root/'swift-attempt2',Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127'),Path('/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127'),Path('/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1'),Path('/mnt/development/projects/evidence/pinkha-e-swift23-native97-t2cache-preparation-20261128-attempt1')]
outputs=[]
for p in newpaths:
    physical(str(p.parent))
    try: p.lstat()
    except FileNotFoundError: outputs.append({'path':str(p),'absent':True})
    else: raise RuntimeError('preserve existing output '+str(p))
mem=[]
with open('/proc/meminfo','r') as stream:
    for line in stream:
        if line.startswith('MemAvailable:'): mem.append(int(line.split()[1])*1024)
require(len(mem)==1,'one kernel memory value')
free={}
for path in ['/','/mnt/development']:
    s=os.statvfs(path); free[path]=s.f_bavail*s.f_frsize
print(json.dumps({'schema':'pinkha-e-new-cache-origin-and-fresh-namespaces-observation-v1','status':'PASS_OBSERVATION_NOT_RUNTIME_ADMISSION','observedUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'cache':{'path':cache,'owner':parts[-1]['identity'],'physicalParents':parts,'wholeContentsQualified':False,'oldECacheRelocationClaim':False},'freshOutputs':outputs,'freeBytes':free,'MemAvailableBytes':mem[0],'cacheEntriesRead':0,'cacheMutations':0,'mkdirCalls':0,'compilerInvocations':0,'nativeInvocations':0},sort_keys=True))
