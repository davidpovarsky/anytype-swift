import os,stat,hashlib,json,time,signal,resource,errno
START=time.monotonic()
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU,(30,30))
def alarm(sig,frame):raise TimeoutError("45-second fixed RAM observation")
signal.signal(signal.SIGALRM,alarm);signal.alarm(45)
ROOT="/var/lib/pinkha-w1-files-queue-component-20261128-attempt1"
RAM="/run/pinkha-w1-files-queue-component-20261128-attempt1"
TARGETS=[{"path":"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/baseline","ownerTuple":[28,2997206,16832,0,0],"role":"fresh phase overlay cache upper"},{"path":"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate","ownerTuple":[28,2997207,16832,0,0],"role":"fresh phase overlay cache upper"},{"path":"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-work/baseline","ownerTuple":[28,2997208,16832,0,0],"role":"fresh phase overlay work directory"},{"path":"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-work/candidate","ownerTuple":[28,2997209,16832,0,0],"role":"fresh phase overlay work directory"},{"path":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work","ownerTuple":[28,2997205,16832,0,0],"role":"owned compiler work and temporary test directories"}]
CONTROLS=[["result.json",15175,"70dbb6b9987aff064b5acd29505d50cee910ad5f2dead14afc04e31947c35f7d"],["terminal-candidate.json",1454,"75a62d0856fad641f40415bb88ba3d1d2443152ec727b0b1d998d8686adc50bf"],["root-composite-qualification.json",12019,"9133d3220e1d59b06ccd741f4a1b77d66824c7630005b66f5b785d11a2dd7ada"]]
COPIES=[{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build1641546532/b001/_testmain.go","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/baseline-testmain.go","bytes":2191,"sha256":"9c89ab47bfedaa6097b3c796df7259c48d9a41ddbaa2dc0a1535cae5b947a3d5"},{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build1641546532/b132/importcfg","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/baseline-queue-importcfg.txt","bytes":2448,"sha256":"6e285234d832003d877a28a4a26defacf296fe2b8cea661c8d8832cd22a8665b"},{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build1641546532/b001/importcfg","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/baseline-test-main-importcfg.txt","bytes":716,"sha256":"935b3535b2802f871c92d4ac87ea41e717087ae341e194cae2dd954804056a7e"},{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build4275427059/b001/_testmain.go","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/candidate-testmain.go","bytes":2191,"sha256":"9c89ab47bfedaa6097b3c796df7259c48d9a41ddbaa2dc0a1535cae5b947a3d5"},{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build4275427059/b132/importcfg","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/candidate-queue-importcfg.txt","bytes":2448,"sha256":"5ad3ccdb0617214699fd49b14b70df0518ad91546a87ece2a3314e576c049581"},{"source":"/run/pinkha-w1-files-queue-component-20261128-attempt1/work/go-build4275427059/b001/importcfg","retained":"/var/lib/pinkha-w1-files-queue-component-20261128-attempt1/compiled-inputs/candidate-test-main-importcfg.txt","bytes":716,"sha256":"fdc0527e9822ce76393989373896a9d5b1ce0cb0806848d726f3814c86ccc8c5"}]
MAX_ENTRIES=16384;MAX_BYTES=640*1024*1024
DIR_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
FILE_FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
result={"schema":"pinkha-n-closed-queue-five-target-read-only-census-v1","status":"RUNNING","targets":[],"copyJoins":[],"controls":[],"errors":[],"children":0,"projectWrites":0,"deletions":0,"nativeCompilerTests":0,"sourceScope":"five exact private RAM targets plus six retained ROOT copies and three exact ROOT qualification controls; current process/mount metadata only"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def guard():
    if time.monotonic()-START>45:raise TimeoutError("fixed census deadline")
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def owner(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def exact_strings(v):return [str(x) for x in v]
def open_dir(path):
    need(path.startswith("/") and all(p not in ("",".","..") for p in path[1:].split("/")),"fixed physical components")
    fd=os.open("/",DIR_FLAGS)
    try:
        for p in path[1:].split("/"):
            guard();n=os.open(p,DIR_FLAGS,dir_fd=fd);os.close(fd);fd=n
        return fd
    except BaseException:
        os.close(fd);raise
def xattrs(fd):
    names=os.listxattr(fd);need(len(names)<=32,"bounded xattrs")
    out=[];total=0
    for name in sorted(names):
        guard();value=os.getxattr(fd,name);total+=len(value)+len(name.encode())
        need(total<=65536,"bounded xattr bytes")
        out.append([name,value.hex()])
    return out
def read_fixed(path,size,wanted):
    parent,name=path.rsplit("/",1);fd=open_dir(parent)
    try:
        ps=ident(os.fstat(fd));s=os.stat(name,dir_fd=fd,follow_symlinks=False)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==size,"fixed retained single-link file")
        f=os.open(name,FILE_FLAGS,dir_fd=fd)
        try:
            need(ident(os.fstat(f))==ident(s),"retained descriptor identity")
            chunks=[];remaining=size+1
            while remaining:
                guard();b=os.read(f,min(65536,remaining))
                if not b:break
                chunks.append(b);remaining-=len(b)
            raw=b"".join(chunks)
            need(len(raw)==size and hashlib.sha256(raw).hexdigest()==wanted,"retained exact whole bytes")
            need(ident(os.fstat(f))==ident(s),"retained file stable")
        finally:os.close(f)
        need(ident(os.stat(name,dir_fd=fd,follow_symlinks=False))==ident(s) and ident(os.fstat(fd))==ps,"retained named file/parent stable")
        return raw,ident(s)
    finally:os.close(fd)
records={};counts={"before":0,"after":0};initial_total=[0,0];after_seen=set()
def walk(fd,path,relative,depth,pass_name,target):
    guard();need(depth<=16,"depth16")
    s=os.fstat(fd);need(s.st_dev==28 and s.st_uid==0 and s.st_gid==0,"owned RAM device/owner")
    kind="directory" if stat.S_ISDIR(s.st_mode) else "file" if stat.S_ISREG(s.st_mode) else "unsupported"
    need(kind!="unsupported","no nonregular target entry")
    if kind=="file":need(s.st_nlink==1 and s.st_size<=MAX_BYTES,"single-link bounded target")
    row={"path":path,"relativePath":relative,"type":kind,"identityExact":exact_strings(ident(s)),"xattrs":xattrs(fd)}
    if pass_name=="before":
        initial_total[0]+=s.st_blocks*512;initial_total[1]+=s.st_size if kind=="file" else 0
        need(initial_total[0]<=MAX_BYTES and initial_total[1]<=MAX_BYTES,"original640MiB combined bound")
        if kind=="file":
            digest=hashlib.sha256();total=0;remaining=s.st_size+1
            while remaining:
                guard();b=os.read(fd,min(65536,remaining))
                if not b:break
                total+=len(b);remaining-=len(b);digest.update(b)
            need(total==s.st_size,"whole generated file finite read")
            row["sha256"]=digest.hexdigest()
        records[path]=row
        target["files" if kind=="file" else "directories"]+=1
        target["allocatedBytes"]+=s.st_blocks*512
        target["logicalFileBytes"]+=s.st_size if kind=="file" else 0
        for name,_ in row["xattrs"]:target["xattrNames"][name]=target["xattrNames"].get(name,0)+1
    else:
        need(path in records,"no newly appeared target path");old=records[path]
        need(all(row[k]==old[k] for k in ("path","relativePath","type","identityExact","xattrs")),"full target metadata/attrs unchanged")
        after_seen.add(path)
    if kind=="directory":
        names=[]
        with os.scandir(fd) as it:
            for entry in it:
                guard();counts[pass_name]+=1;need(counts[pass_name]<=MAX_ENTRIES,"incremental16384-entry bound")
                names.append(entry.name)
        for name in sorted(names):
            guard();child=os.stat(name,dir_fd=fd,follow_symlinks=False)
            need(stat.S_ISDIR(child.st_mode) or stat.S_ISREG(child.st_mode),"reject target alias/special entry")
            c=os.open(name,DIR_FLAGS if stat.S_ISDIR(child.st_mode) else FILE_FLAGS,dir_fd=fd)
            try:
                need(ident(os.fstat(c))==ident(child),"opened generated identity")
                walk(c,path+"/"+name,relative+"/"+name,depth+1,pass_name,target)
            finally:os.close(c)
            need(ident(os.stat(name,dir_fd=fd,follow_symlinks=False))==ident(child),"generated named entry stable")
    need(ident(os.fstat(fd))==ident(s) and xattrs(fd)==row["xattrs"],"generated descriptor/attrs stable")
def mount_ns():
    s=os.stat("/proc/self/ns/mnt");return {"device":s.st_dev,"inode":s.st_ino}
proc_bytes=[0]
def proc_read(path,cap):
    guard();fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        chunks=[];remaining=cap+1
        while remaining:
            guard();b=os.read(fd,min(65536,remaining))
            if not b:break
            chunks.append(b);remaining-=len(b)
        raw=b"".join(chunks);need(len(raw)<=cap,"bounded current metadata file")
        proc_bytes[0]+=len(raw);need(proc_bytes[0]<=32*1024*1024,"bounded current metadata aggregate")
        return raw
    finally:os.close(fd)
def process_birth(pid):
    raw=proc_read("/proc/"+str(pid)+"/stat",8192)
    tail=raw[raw.rfind(b")")+2:].split();need(len(tail)>19,"current stat schema")
    return tail[19]
def current_use():
    inodes={(int(r["identityExact"][0]),int(r["identityExact"][1])) for r in records.values()}
    inodes.add((28,2997202))
    wanted=(RAM,ROOT+"/cache-view")
    def path_hit(path):
        value=path.removesuffix(" (deleted)")
        return any(value==w or value.startswith(w+"/") for w in wanted)
    out={"complete":True,"pidsObserved":0,"fdEntries":0,"mapLines":0,"mountNamespaces":0,"vanishedProcesses":0,"missingMetadataLinks":0,"hits":[],"incomplete":[],"historicalPIDsReprobed":False}
    def hit(item):
        need(len(out["hits"])<64,"bounded matching-use output");out["hits"].append(item)
    pids=[];fd=os.open("/proc",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        with os.scandir(fd) as it:
            for e in it:
                guard()
                if e.name.isdigit():
                    need(len(pids)<1024,"bounded current PID census");pids.append(int(e.name))
    finally:os.close(fd)
    namespaces=set()
    for pid in sorted(pids):
        guard()
        try:
            birth=process_birth(pid);out["pidsObserved"]+=1
            for name in ("cwd","root","exe"):
                path="/proc/"+str(pid)+"/"+name
                try:
                    text=os.readlink(path);s=os.stat(path)
                except FileNotFoundError:
                    out["missingMetadataLinks"]+=1;continue
                if path_hit(text) or (s.st_dev,s.st_ino) in inodes:hit({"pid":pid,"kind":name,"path":text})
            fdir=os.open("/proc/"+str(pid)+"/fd",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                names=[]
                with os.scandir(fdir) as it:
                    for e in it:
                        guard();out["fdEntries"]+=1;need(out["fdEntries"]<=65536,"bounded current fd census")
                        if e.name.isdigit():names.append(e.name)
                for name in names:
                    guard()
                    try:
                        text=os.readlink(name,dir_fd=fdir);s=os.stat(name,dir_fd=fdir)
                    except FileNotFoundError:
                        out["missingMetadataLinks"]+=1;continue
                    if path_hit(text) or (s.st_dev,s.st_ino) in inodes:hit({"pid":pid,"kind":"fd","fd":name,"path":text})
            finally:os.close(fdir)
            for line in proc_read("/proc/"+str(pid)+"/maps",1024*1024).splitlines():
                out["mapLines"]+=1
                pieces=line.split(None,5)
                if len(pieces)<5:continue
                major,minor=pieces[3].split(b":",1);key=(os.makedev(int(major,16),int(minor,16)),int(pieces[4]))
                text=pieces[5].decode("utf-8","replace") if len(pieces)==6 else ""
                if key in inodes or path_hit(text):hit({"pid":pid,"kind":"mapping","path":text})
            ns=os.stat("/proc/"+str(pid)+"/ns/mnt");key=(ns.st_dev,ns.st_ino)
            if key not in namespaces:
                for line in proc_read("/proc/"+str(pid)+"/mountinfo",1024*1024).splitlines():
                    if RAM.encode() in line or (ROOT+"/cache-view").encode() in line:
                        hit({"pid":pid,"kind":"mount-reference","line":line[:1024].decode("utf-8","replace")})
                namespaces.add(key)
            need(process_birth(pid)==birth,"current PID identity changed")
        except (FileNotFoundError,ProcessLookupError):
            out["vanishedProcesses"]+=1
        except PermissionError as e:
            out["complete"]=False
            if len(out["incomplete"])<16:out["incomplete"].append({"pid":pid,"kind":"permission-denied"})
    out["mountNamespaces"]=len(namespaces);out["metadataBytes"]=proc_bytes[0]
    return out
try:
    need(mount_ns()=={"device":4,"inode":4026531832},"same parent namespace as qualified owner")
    result["parentMountNamespaceBefore"]=mount_ns()
    fd=open_dir(RAM)
    try:need(owner(os.fstat(fd))==[28,2997202,16832,0,0],"exact created RAM owner")
    finally:os.close(fd)
    fd=open_dir(ROOT)
    try:need(owner(os.fstat(fd))==[2049,2885671,16832,0,0],"exact retained ROOT owner")
    finally:os.close(fd)
    for name,size,sha in CONTROLS:
        raw,ident0=read_fixed(ROOT+"/"+name,size,sha)
        value=json.loads(raw)
        result["controls"].append({"path":ROOT+"/"+name,"bytes":size,"sha256":sha,"status":value.get("status"),"identityExact":exact_strings(ident0)})
        if name=="root-composite-qualification.json":
            need(value["status"]=="PASS_QUEUE_RETRY_TEN_AND_ORIGINAL_NEGATIVE_CONTROL" and value["independentRootChecks"]["actualExitCodes"]==[0,1,0,0],"exact qualified closed workload")
    for spec in TARGETS:
        fd=open_dir(spec["path"])
        try:
            need(owner(os.fstat(fd))==spec["ownerTuple"],"exact target owner tuple")
            counts["before"]+=1;need(counts["before"]<=MAX_ENTRIES,"target root census bound")
            row={"path":spec["path"],"role":spec["role"],"ownerTuple":spec["ownerTuple"],"files":0,"directories":0,"allocatedBytes":0,"logicalFileBytes":0,"xattrNames":{}}
            walk(fd,spec["path"],".",0,"before",row)
            digest=hashlib.sha256()
            for path in sorted(p for p in records if p==spec["path"] or p.startswith(spec["path"]+"/")):
                digest.update(json.dumps(records[path],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()+b"\n")
            row["fullLeafContentAndMetadataManifestSHA256"]=digest.hexdigest()
            result["targets"].append(row)
        finally:os.close(fd)
    for row in COPIES:
        source=records.get(row["source"]);need(source and source["type"]=="file" and int(source["identityExact"][6])==row["bytes"] and source["sha256"]==row["sha256"],"original generated proof pin")
        raw,ident0=read_fixed(row["retained"],row["bytes"],row["sha256"])
        result["copyJoins"].append(dict(row,exact=True,retainedIdentityExact=exact_strings(ident0)))
    result["currentUse"]=current_use()
    for spec in TARGETS:
        fd=open_dir(spec["path"])
        try:
            need(owner(os.fstat(fd))==spec["ownerTuple"],"target owner after current-use census")
            counts["after"]+=1;need(counts["after"]<=MAX_ENTRIES,"final root census bound")
            walk(fd,spec["path"],".",0,"after",{})
        finally:os.close(fd)
    need(after_seen==set(records) and counts["before"]==counts["after"],"complete final target identity/namespace closure")
    for c in result["controls"]:
        _,after=read_fixed(c["path"],c["bytes"],c["sha256"]);need(exact_strings(after)==c["identityExact"],"protected qualification source final")
    for c in result["copyJoins"]:
        _,after=read_fixed(c["retained"],c["bytes"],c["sha256"]);need(exact_strings(after)==c["retainedIdentityExact"],"retained proof copy final")
    result["parentMountNamespaceAfter"]=mount_ns();need(result["parentMountNamespaceBefore"]==result["parentMountNamespaceAfter"],"parent namespace stable")
    result["completeFinalTargetMetadataAndAttributesUnchanged"]=True
    result["totalFiles"]=sum(x["files"] for x in result["targets"]);result["totalDirectoriesIncludingFiveRoots"]=sum(x["directories"] for x in result["targets"])
    result["allocatedBytes"]=initial_total[0];result["logicalFileBytes"]=initial_total[1];result["targetEntries"]=counts["before"]
    result["status"]="PASS_READ_ONLY_CENSUS_NO_RETIREMENT" if result["currentUse"]["complete"] and not result["currentUse"]["hits"] else "OBSERVED_TARGETS_USE_NOT_CLEARED_NO_RETIREMENT"
except BaseException as e:
    result["status"]="FAIL_OR_PARTIAL_READ_ONLY_NO_RETIREMENT";result["errors"].append({"type":type(e).__name__,"message":str(e)})
finally:
    signal.alarm(0);result["seconds"]=round(time.monotonic()-START,6)
out=json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(",",":"))
need(len(out.encode())<=32768,"32KiB exact output cap")
print(out)
