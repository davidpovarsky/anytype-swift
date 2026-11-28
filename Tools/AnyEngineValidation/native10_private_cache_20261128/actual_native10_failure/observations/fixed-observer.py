import os,sys,stat,time,json,hashlib,base64,resource,socket
resource.setrlimit(resource.RLIMIT_AS,(384*1024*1024,384*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU,(25,25))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
BEGIN=time.monotonic(); DEADLINE=BEGIN+28
ROOT='/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt10'
BUILD='/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127'
FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME
DFLAGS=FLAGS|os.O_DIRECTORY
LABELS=['unit-application','unit-clipboard','unit-core','unit-indexer','unit-service','unit-spaceindex','unit-spaceloader','compile-core-acceptance','compile-service-acceptance','fullspace-prepare','fullspace-cold','fullspace-read-wire','fullspace-failed-index-wire','native-run-prepare','native-run-cold','native-run-byte-copy']
def check():
    if time.monotonic()>=DEADLINE: raise RuntimeError('finite observation deadline')
def row(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns,s.st_blocks]
held=[]
def directory(path):
    fd=os.open('/',DFLAGS); held.append((fd,'/',row(os.fstat(fd))))
    accum=''
    for name in path.strip('/').split('/'):
        check(); accum+='/'+name
        fd=os.open(name,DFLAGS,dir_fd=fd); s=os.fstat(fd)
        if not stat.S_ISDIR(s.st_mode) or (accum in (ROOT,BUILD) and s.st_uid!=0): raise RuntimeError('owned directory ownership '+accum)
        held.append((fd,accum,row(s)))
    return fd
def read_fixed(rootfd,relative,maximum=1048576,expected=None):
    check(); parts=relative.split('/'); parent=rootfd; extra=[]
    try:
        for part in parts[:-1]:
            try: nxt=os.open(part,DFLAGS,dir_fd=parent)
            except FileNotFoundError: return {'path':relative,'exists':False}
            extra.append((nxt,row(os.fstat(nxt))));parent=nxt
        try: fd=os.open(parts[-1],FLAGS,dir_fd=parent)
        except FileNotFoundError: return {'path':relative,'exists':False}
        try:
            before=row(os.fstat(fd))
            if not stat.S_ISREG(before[2]) or before[3]!=0 or before[5]!=1 or before[6]>maximum: raise RuntimeError('bounded ordinary artifact '+relative)
            data=b''
            while len(data)<=maximum:
                check(); part=os.read(fd,min(65536,maximum+1-len(data)))
                if not part: break
                data+=part
            if len(data)!=before[6] or row(os.fstat(fd))!=before or row(os.stat(parts[-1],dir_fd=parent,follow_symlinks=False))!=before: raise RuntimeError('artifact changed '+relative)
        finally: os.close(fd)
        pin={'path':relative,'exists':True,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'metadata':before}
        if expected and (len(data),pin['sha256'])!=expected: raise RuntimeError('exact original artifact mismatch')
        if len(data)<=65536: pin['base64']=base64.b64encode(data).decode()
        else:
            doc=json.loads(data)
            keys=['status','errors','completionErrors','commands','actualTestEvents','retainedTestEvents','sampledBuildPeakBytes','sampledEvidencePeakBytes','sampledSharedCacheGrowthPeakBytes','commandResourceObservations','allOwnedGroupsPositivelyAbsent']
            pin['selectedFields']={k:doc[k] for k in keys if k in doc}
            pin['wholeBodyIncluded']=False
        return pin
    finally:
        for fd,before in reversed(extra):
            if row(os.fstat(fd))!=before: raise RuntimeError('artifact parent metadata changed')
            os.close(fd)
def inventory(rootfd):
    count=0; groups={}; largest=[]; special=[]; directory_rows=[]
    def walk(fd,relative):
        nonlocal count
        check(); before=row(os.fstat(fd))
        names=sorted(os.listdir(fd))
        for name in names:
            check(); rel=(relative+'/'+name).strip('/')
            s=os.stat(name,dir_fd=fd,follow_symlinks=False);count+=1
            if count>200000: raise RuntimeError('finite inventory entry cap')
            charged=max(s.st_size,s.st_blocks*512)
            parts=rel.split('/')
            for key in ['.',parts[0],'/'.join(parts[:2]) if len(parts)>1 else parts[0]]:
                if key in {'.',parts[0]} and key==parts[0] and parts[0]=='.': continue
            for key in set(['.',parts[0],'/'.join(parts[:2]) if len(parts)>1 else parts[0]]):
                g=groups.setdefault(key,{'entries':0,'chargedBytes':0,'allocatedBytes':0,'logicalBytes':0,'files':0,'directories':0,'other':0})
                g['entries']+=1;g['chargedBytes']+=charged;g['allocatedBytes']+=s.st_blocks*512;g['logicalBytes']+=s.st_size
                g['files' if stat.S_ISREG(s.st_mode) else 'directories' if stat.S_ISDIR(s.st_mode) else 'other']+=1
            if stat.S_ISDIR(s.st_mode):
                sub=os.open(name,DFLAGS,dir_fd=fd)
                try:
                    if row(os.fstat(sub))!=row(s): raise RuntimeError('directory identity changed')
                    walk(sub,rel)
                finally: os.close(sub)
            elif stat.S_ISREG(s.st_mode):
                largest.append({'path':rel,'chargedBytes':charged,'logicalBytes':s.st_size,'links':s.st_nlink})
                largest.sort(key=lambda x:x['chargedBytes'],reverse=True)
                del largest[12:]
            else:
                if len(special)<24: special.append({'path':rel,'metadata':row(s),'rdev':s.st_rdev})
        if row(os.fstat(fd))!=before: raise RuntimeError('inventory directory changed '+relative)
        directory_rows.append((relative,before))
    walk(rootfd,'')
    selected={k:v for k,v in groups.items() if '/' not in k or k.startswith('temporary/')}
    if len(selected)>100: raise RuntimeError('bounded group output')
    return {'entries':count,'groupTotals':selected,'largestFiles':largest,'specialEntriesFirst24':special,'specialTotal':groups.get('.',{}).get('other',0),'directoriesVerifiedUnchanged':len(directory_rows),'allDirectoryMetadataUnchanged':True,'payloadBytesRead':0}
if socket.gethostname()!='torah-social': raise RuntimeError('fixed Oracle host')
rfd=directory(ROOT);bfd=directory(BUILD)
artifact_names=['terminal-failure.json','progress.json','receipt.json']
artifact_names += ['commands/'+label+'/'+name for label in LABELS for name in ['started.json','result.json']]
artifacts=[]
for name in artifact_names:
    expected=(348,'d3206f596b0997c7e7bfab42aa6d02ed28ed744832f783ed4ed8c8a4466a22c0') if name=='terminal-failure.json' else None
    artifacts.append(read_fixed(rfd,name,expected=expected))
allocation=inventory(bfd)
root_entries=sorted(os.listdir(rfd))
for fd,path,before in held:
    if (row(os.fstat(fd)) if path in (ROOT,BUILD) else row(os.fstat(fd))[:5])!=(before if path in (ROOT,BUILD) else before[:5]): raise RuntimeError('fixed ancestor identity changed '+path)
out={'schema':'pinkha-native10-failure-fixed-artifact-and-allocation-observation-v1','status':'OBSERVED_NOT_NATIVE_ACCEPTANCE','root':ROOT,'build':BUILD,'fixedArtifactCount':len(artifacts),'artifacts':artifacts,'buildInventory':allocation,'rootImmediateNames':root_entries,'ancestors':[(p,r) for _,p,r in held],'ownedRootMetadataAndAncestorIdentityUnchanged':True,'noProcessProbe':True,'noCompilerOrTest':True,'noCachePayloadRead':True,'noWrites':True,'seconds':time.monotonic()-BEGIN}
encoded=json.dumps(out,sort_keys=True,allow_nan=False)
if len(encoded.encode())>160000: raise RuntimeError('bounded complete stdout')
print(encoded,flush=True)
for fd,_,_ in reversed(held): os.close(fd)
