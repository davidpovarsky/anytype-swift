#!/usr/bin/env python3
"""Bounded App6 selected-original retention after Root's explicit Library metadata event."""
import os,stat,time,hashlib,json,zipfile,resource,zlib
from pathlib import Path
ROOT=Path('/workspace/scratch/ae335eba85e3/apple_release/app6-original-custody')
ZIP=ROOT/'app.evidence.original.zip'
INDEX=ROOT/'app.zip-members.original.json'
OUT=ROOT/'selected-originals'
EXPECTED='bd4e9b79fae752f7139491dd7a8b746651a6574b1cabc53d07dacc1fe110994a'
START=time.monotonic()
def require(v,s):
    if not v:raise ValueError(s)
def memory():
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith('MemAvailable:'):return int(line.split()[1])*1024
    raise ValueError('MemAvailable absent')
def checkpoint():
    require(time.monotonic()-START<40,'40s original source-read owner')
    require(os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize>=2281701376,'original live2GiB plus128MiB')
def meta(p):
    s=os.lstat(p)
    return {k:str(getattr(s,k)) for k in ['st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_atime_ns','st_mtime_ns','st_ctime_ns','st_blocks']}
def read(p,cap):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as f:b=f.read(cap+1)
    require(len(b)<=cap,'bounded original');return b
def digest(b):return hashlib.sha256(b).hexdigest()
admission={'freeBytes':os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,'requiredFreeBytes':2315255808,'memoryBytes':memory(),'requiredMemoryBytes':1073741824,'unix':time.time()}
require(admission['freeBytes']>=2315255808 and admission['memoryBytes']>=1073741824,'unchanged source-read numeric admission')
require(not OUT.exists(),'absent-only selected namespace')
before=meta(ZIP);require(int(before['st_uid'])==1000 and int(before['st_gid'])==1000 and int(before['st_nlink'])==1 and int(before['st_mode'])==stat.S_IFREG|0o600,'exact local archive owner/type/mode/link')
require(int(before['st_size'])==446535398,'archive length')
index_bytes=read(INDEX,262144);require(digest(index_bytes)=='52aa6438a7c39049a8e43decd4a8f019ffb1eee42b062157947e636b6e3d6f17','whole original member index')
rows={x['path']:x for x in json.loads(index_bytes)['members']}
names=['failure.json','admission.json','source-contract.json','current-module-trees.json','dependencies-after-resolve.json','main56-checkouts-after-resolve.json','main56-seed-staging.json','current-native-input-admission.json','current-generated-swift-admission.json','commands/resolve-current-main56/command.json','commands/resolve-current-main56/process-exit.json','commands/resolve-current-main56/result.json','commands/xcode-version/original.log','commands/swift-version/original.log']
require(sum(rows[p]['bytes'] for p in names)<=1048576,'selected logical cap')
fd=os.open(ZIP,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
blobs={}
with os.fdopen(fd,'rb') as f:
    h=hashlib.sha256()
    while True:
        checkpoint();b=f.read(1024*1024)
        if not b:break
        h.update(b)
    require(h.hexdigest()==EXPECTED,'whole archive after explicit Library metadata event')
    f.seek(0)
    with zipfile.ZipFile(f) as z:
        require(len(z.infolist())==758,'original member count')
        for p in names+['source-before.json','source-after-resolve.json']:
            checkpoint();r=rows[p];info=z.getinfo(p)
            require(info.file_size==r['bytes'] and info.CRC==r['CRC'] and info.external_attr>>16==r['mode'],'exact member metadata')
            b=z.read(info);require(len(b)==r['bytes'] and digest(b)==r['sha256'] and zlib.crc32(b)&0xffffffff==r['CRC'],'whole member CRC/hash')
            blobs[p]=b
require(meta(ZIP)==before,'current post-Library archive metadata unchanged during read')
proof={'schema':'pinkha-app6-selected-originals-after-library-custody-v1','admission':admission,'libraryEvent':'Root reported all6 originals Library upload and metadata complete; this is a new exact metadata observation, preserving the prior intake metadata literally.','archiveMetadataBefore':before,'archiveMetadataAfter':meta(ZIP),'archiveContentSHA256':EXPECTED,'root':str(OUT),'childrenStarted':0,'downloads':0,'sourceSnapshots':[],'files':[]}
targets=['AnyTypeTests/Pinkha/HanlinOriginalMessageProjectionTests.swift','AnyTypeTests/Pinkha/PinkhaBootstrapStateManagerTests.swift']
for p in ['source-before.json','source-after-resolve.json']:
    j=json.loads(blobs[p]);matches=[];work=[('$',j)];count=0
    while work:
        loc,v=work.pop();count+=1;require(count<100000,'bounded source snapshot walk')
        if isinstance(v,dict):
            for k,x in v.items():
                if any(t in str(k) for t in targets):matches.append({'locator':loc+'.'+str(k),'value':x})
                if isinstance(x,str) and any(t in x for t in targets):matches.append({'locator':loc+'.'+str(k),'value':x,'containingRow':v})
                elif isinstance(x,(dict,list)):work.append((loc+'.'+str(k),x))
        elif isinstance(v,list):
            for i,x in enumerate(v):
                if isinstance(x,str) and any(t in x for t in targets):matches.append({'locator':loc+'['+str(i)+']','value':x})
                elif isinstance(x,(dict,list)):work.append((loc+'['+str(i)+']',x))
    require(len(matches)<=16,'exact finite causal snapshot matches')
    proof['sourceSnapshots'].append({'original':rows[p],'keys':list(j) if isinstance(j,dict) else None,'causalMatches':matches,'wholeRead':True})
OUT.mkdir(mode=0o700)
retained=0
for p in names:
    checkpoint();b=blobs[p];target=OUT/p;target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    require(read(target,1048576)==b,'whole selected readback');retained+=len(b);proof['files'].append({**rows[p],'localPath':str(target),'localMode':0o600})
proof.update({'status':'PASS_EXACT_SELECTED_ORIGINALS_AND_SOURCE_SNAPSHOTS','retainedBytes':retained,'elapsedSeconds':time.monotonic()-START,'freeAfter':os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,'peakResidentBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024})
data=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode();require(len(data)<=262144,'proof cap')
fd=os.open(OUT/'custody.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'wb') as f:f.write(data)
print(json.dumps({'status':proof['status'],'files':len(names),'retainedBytes':retained,'sourceSnapshots':proof['sourceSnapshots'],'proof':{'path':str(OUT/'custody.json'),'bytes':len(data),'sha256':digest(data)},'elapsedSeconds':proof['elapsedSeconds'],'freeAfter':proof['freeAfter']}))
