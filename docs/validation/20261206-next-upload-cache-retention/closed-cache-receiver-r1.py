#!/usr/bin/env python3
"""Bounded transport of TWO closed, owned Mac2 caches to a new root GCP phase.
No compiler, SDK mutation, credential change, source/cache deletion, or retirement.
A transport pass is NOT member/metadata restoration or encrypted cold custody.
"""
import argparse, base64, collections, datetime, hashlib, json, os, pathlib
import pwd, re, resource, selectors, shutil, signal, socket, stat, subprocess
import sys, tarfile, time, traceback

P = pathlib.Path
MIB, GIB = 1024**2, 1024**3
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
ROOT_RUN = "chat-244d5457ef784b1384cfaa7e4fc4d880"
SOURCE_AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
SOURCE_RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
BASE = P("/mnt/development/projects/evidence/pinkha-next-255b921a/closed-cache-retention")
MAC_EV = "/Users/m1/builds/pinkha-next-upload-255b921a/evidence"
SENDER = MAC_EV + "/closed-cache-stream-controller-r3.py"
SENDER_SHA = "59627ffe5bcfef20b052841f06200b3b979f48117e03fad9e8af2c6a0da8de61"
PLAN = MAC_EV + "/closed-cache-stream-plan-r3.json"
PLAN_SHA = "d8286aa213892b229d6366fb5a252492659729abd8d63eb107e0788814ddb536"
MAC_HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HOME_POLICY_SHA = "0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
SOURCE_MANIFEST_SHA = "4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
SOURCE_ROOTS = ["/Users/m1/caches/managed/derived/cdb7978a3a46d6dd87d9f957",
                "/Users/m1/caches/managed/packages/0d3530f4b5b78796325dfa38"]
DISK_BUDGET, MEMORY_BUDGET = 5*GIB, 512*MIB
METADATA_RESERVE = 32*MIB
TAR_LIMIT = DISK_BUDGET-METADATA_RESERVE
STDERR_LIMIT, PROBE_LIMIT = 4*MIB, 8*MIB
OVERALL_SECONDS, FIRST_BYTE_SECONDS = 1500, 240
POST_ARCHIVE_SECONDS, RATE_WINDOW = 180, 60
MIN_BYTES_PER_SECOND = 500_000
HANDSHAKE = b"PINKHA_CACHE_SOURCE_WRAPPER_V1 "
SSH_PREFIX = ["/usr/bin/sudo", "-n", "-u", "ubuntu", "-H", "/usr/bin/ssh", "-T",
              "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
              "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=15",
              "-o", "ServerAliveCountMax=3", "-o", "ControlMaster=no",
              "-o", "ControlPath=none", "-o", "ControlPersist=no",
              "scaleway-mac-2", "/usr/bin/python3", "-"]

parser = argparse.ArgumentParser()
parser.add_argument("--attempt", required=True)
parser.add_argument("--expected-controller-sha256", required=True)
args = parser.parse_args()
assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}", args.attempt)
assert re.fullmatch(r"[0-9a-f]{64}", args.expected_controller_sha256)
# No receiver-created path before exact host, effective identity and source pin.
assert sys.platform.startswith("linux") and socket.gethostname() == "development-server"
assert os.getuid() == os.geteuid() == 0
assert pwd.getpwnam("ubuntu").pw_uid != 0
assert P(__file__).stat().st_size <= 128*1024
with P(__file__).open("rb") as f:
    own_hash = hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else None
if own_hash is None:
    h = hashlib.sha256()
    with P(__file__).open("rb") as f:
        for chunk in iter(lambda:f.read(MIB), b""): h.update(chunk)
    own_hash = h.hexdigest()
assert own_hash == args.expected_controller_sha256
assert BASE.parent.is_dir() and BASE.parent.resolve() == BASE.parent
if BASE.exists():
    st = BASE.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not (st.st_mode & 0o022)
else:
    BASE.mkdir(mode=0o700)
phase = BASE / args.attempt
phase.mkdir(mode=0o700, exist_ok=False)
partial = phase / "cache-complete.pax.tar.partial"
final = phase / "cache-complete.pax.tar"
lease_path = phase / "receiver-lease.json"
receipt_path = phase / "receiver-receipt.json"
owner_path = phase / "owner.json"
remote_phase = MAC_EV + "/closed-cache-stream-" + args.attempt
remote_lease = "/Users/m1/.local/state/mac-storage/leases/pinkha-next-owned-cache-stream-255b921a-" + args.attempt + ".json"
env = dict(os.environ, LC_ALL="C")
started = time.monotonic()
hard_deadline = started+OVERALL_SECONDS
# Keep90s inside the1500s total for owned cleanup; active I/O stops earlier.
deadline = hard_deadline-90
children = []
tracked = {}
known_groups = set()
lease = None
receiver_exit = 125
stream_dispatched = False
remote_proof = None
remote_probe_attempted = False
r = {"schema":"pinkha.closed-cache-receiver/1", "attempt":args.attempt,
     "agent_id":ROOT_AGENT,"conversation_id":CONVERSATION,"run":ROOT_RUN,
     "status":"PREFLIGHT", "controller_sha256":own_hash,
     "host":{"hostname":socket.gethostname(),"uid":os.getuid(),"effective_uid":os.geteuid()},
     "sender":{"path":SENDER,"sha256":SENDER_SHA,"plan_path":PLAN,"plan_sha256":PLAN_SHA,
               "receipt_path":remote_phase+"/receipt.json","lease_path":remote_lease},
     "source_roots":SOURCE_ROOTS,"source_inventory_sha256":SOURCE_MANIFEST_SHA,
     "disk_budget":DISK_BUDGET,"archive_byte_limit":TAR_LIMIT,"metadata_reserve":METADATA_RESERVE,
     "memory_budget":MEMORY_BUDGET,"overall_deadline_seconds":OVERALL_SECONDS,
     "active_work_deadline_seconds":OVERALL_SECONDS-90,"cleanup_reserve_seconds":90,
     "first_byte_allowance_seconds":FIRST_BYTE_SECONDS,
     "source_postverify_allowance_seconds":POST_ARCHIVE_SECONDS,
     "minimum_rate_bytes_per_second":MIN_BYTES_PER_SECOND,"rate_window_seconds":RATE_WINDOW,
     "native_tests":0,"cache_retirement_authorized":False,
     "archive_members_and_metadata_validation":"NOT_RUN",
     "native_macos_restore":"NOT_RUN","encrypted_cold_put_get":"NOT_RUN",
     "signal_observations":[]}

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha_file(path, enforce_deadline=True):
    h=hashlib.sha256();total=0
    with P(path).open("rb") as f:
        for b in iter(lambda:f.read(MIB),b""):
            if enforce_deadline:remaining()
            h.update(b);total+=len(b)
    return {"bytes":total,"sha256":h.hexdigest()}

def exclusive_bytes(path,data):
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        view=memoryview(data)
        while view:
            n=os.write(fd,view);assert n>0;view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)

def put(path,value):
    tmp=P(path).with_name(P(path).name+".new")
    exclusive_bytes(tmp,(json.dumps(value,indent=2,sort_keys=True)+"\n").encode())
    os.replace(tmp,path)

def save():
    put(receipt_path,r)
    if lease is not None:put(lease_path,lease)

def remaining(limit=None):
    left=deadline-time.monotonic()
    if left<=0:raise TimeoutError("Overall1500s deadline")
    return min(left,limit) if limit is not None else left

def proc_stat(pid):
    try:
        raw=P("/proc")/str(pid)/"stat"
        text=raw.read_text()
    except FileNotFoundError:return None
    fields=text.rsplit(") ",1)[1].split()
    return {"pid":pid,"comm":text.split("(",1)[1].rsplit(") ",1)[0],
            "state":fields[0],"ppid":int(fields[1]),"pgid":int(fields[2]),
            "session":int(fields[3]),"start_ticks":int(fields[19])}

def group_closed(pgid):
    try:os.killpg(pgid,0);return False
    except ProcessLookupError:return True

def remember_descendants():
    rows={}
    for p in P("/proc").iterdir():
        if p.name.isdecimal():
            try:x=proc_stat(int(p.name))
            except (FileNotFoundError,ProcessLookupError):continue
            if x is not None:rows[x["pid"]]=x
    owned={pid for (pid,ticks),old in tracked.items()
           if pid in rows and rows[pid]["start_ticks"]==ticks}
    changed=True
    while changed:
        changed=False
        for pid,x in rows.items():
            if pid in owned:continue
            parent=rows.get(x["ppid"])
            if x["ppid"] in owned and parent is not None and x["start_ticks"]>=parent["start_ticks"]:
                owned.add(pid);tracked[(pid,x["start_ticks"])]=x
                known_groups.add(x["pgid"]);changed=True
    return rows

def register(label,p):
    children.append((label,p));known_groups.add(p.pid)
    x=proc_stat(p.pid)
    if x is not None:
        assert x["pgid"]==p.pid and x["session"]==p.pid
        tracked[(p.pid,x["start_ticks"])]=x
    r.setdefault("owned_ssh_roots",[]).append({"phase":label,"pid":p.pid,"pgid":p.pid,
        "start_ticks":x["start_ticks"] if x else None,"spawned_at":now()})
    lease.setdefault("owned_children",[]).append({"phase":label,"pid":p.pid,"pgid":p.pid})
    save()

def own_memory():
    # Linux ru_maxrss is KiB. Read only the actual tracked descendants.
    rows=remember_descendants();child_rss=0
    for (pid,ticks) in tracked:
        if pid not in rows or rows[pid]["start_ticks"]!=ticks:continue
        try:text=(P("/proc")/str(pid)/"status").read_text()
        except FileNotFoundError:continue
        m=re.search(r"^VmRSS:\s*(\d+)\s+kB$",text,re.MULTILINE)
        if m:child_rss+=int(m.group(1))*1024
    own=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024
    combined=own+child_rss
    r["memory_peak_conservative_bytes"]=max(r.get("memory_peak_conservative_bytes",0),combined)
    assert combined<=MEMORY_BUDGET,"Own receiver/SSH memory forecast exceeded"

def stop_owned(p):
    actions=[]
    if p.poll() is None:
        try:os.killpg(p.pid,signal.SIGTERM);actions.append("TERM_OWN_LIVE_PARENT_GROUP")
        except ProcessLookupError:actions.append("TERM_ESRCH")
        try:p.wait(timeout=min(8,max(0.1,deadline-time.monotonic())))
        except subprocess.TimeoutExpired:
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGKILL);actions.append("KILL_OWN_LIVE_PARENT_GROUP")
                except ProcessLookupError:actions.append("KILL_ESRCH")
            try:p.wait(timeout=8)
            except subprocess.TimeoutExpired:actions.append("WAIT_TIMEOUT")
    # Reaped-parent groups are never killed solely from old PIDs.
    return {"pid":p.pid,"exit":p.poll(),"group_closed":group_closed(p.pid),"actions":actions}

def closure():
    rows=remember_descendants()
    live=[x for (pid,ticks),x in tracked.items()
          if pid in rows and rows[pid]["start_ticks"]==ticks]
    roots=[{"phase":label,"pid":p.pid,"pgid":p.pid,"exit":p.poll(),
            "parent_reaped":p.poll() is not None,"group_closed":group_closed(p.pid)}
           for label,p in children]
    groups=[{"pgid":pgid,"closed":group_closed(pgid)} for pgid in sorted(known_groups)]
    return {"roots":roots,"observed_process_identities":list(tracked.values()),
            "observed_descendants_still_present":live,"groups":groups,
            "closed":all(x["parent_reaped"] and x["group_closed"] for x in roots)
                     and not live and all(x["closed"] for x in groups)}

def write_fd(fd,data):
    view=memoryview(data)
    while view:
        n=os.write(fd,view);assert n>0;view=view[n:]

class TarBoundary:
    """Only framing/EOT, not a substitute for the later full member validation."""
    def __init__(self):
        self.header=bytearray();self.payload_remaining=0;self.zero_headers=0
        self.complete=False;self.complete_at=None;self.headers=0
    def feed(self,data):
        view=memoryview(data)
        while view:
            if self.complete:
                assert not bytes(view).strip(b"\0"),"Nonzero bytes after native tar EOT"
                return
            if self.payload_remaining:
                n=min(len(view),self.payload_remaining)
                self.payload_remaining-=n;view=view[n:];continue
            n=min(512-len(self.header),len(view));self.header.extend(view[:n]);view=view[n:]
            if len(self.header)<512:continue
            block=bytes(self.header);self.header.clear()
            if block==b"\0"*512:
                self.zero_headers+=1
                if self.zero_headers==2:
                    self.complete=True;self.complete_at=time.monotonic()
                continue
            assert self.zero_headers==0,"Single zero tar block followed by a new header"
            item=tarfile.TarInfo.frombuf(block,"utf-8","surrogateescape")
            assert 0<=item.size<=TAR_LIMIT,"Invalid tar physical member size"
            self.payload_remaining=((item.size+511)//512)*512;self.headers+=1

def source_wrapper():
    config={"attempt":args.attempt,"host":MAC_HOST,"sender":SENDER,"sender_sha256":SENDER_SHA,
            "plan":PLAN,"plan_sha256":PLAN_SHA,"phase":remote_phase,"lease":remote_lease}
    return "config="+repr(config)+"\n"+r'''
import pathlib,os,socket,sys,json,hashlib
P=pathlib.Path
assert socket.gethostname()==config["host"] and os.getuid()==os.geteuid()==501
print("PINKHA_CACHE_SOURCE_WRAPPER_V1 "+json.dumps({
    "attempt":config["attempt"],"pid":os.getpid(),"pgid":os.getpgrp(),
    "hostname":socket.gethostname(),"uid":os.getuid()}),file=sys.stderr,flush=True)
for key,expected in [("sender",config["sender_sha256"]),("plan",config["plan_sha256"])]:
    p=P(config[key]);assert p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024
    assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
assert not P(config["phase"]).exists() and not P(config["lease"]).exists()
os.execv("/usr/bin/python3",["/usr/bin/python3",config["sender"],"--attempt",config["attempt"],
                           "--expected-controller-sha256",config["sender_sha256"]])
'''

def parse_handshake(stderr):
    matches=[]
    for line in stderr.splitlines():
        if line.startswith(HANDSHAKE):
            v=json.loads(line[len(HANDSHAKE):])
            assert v["attempt"]==args.attempt and v["hostname"]==MAC_HOST and v["uid"]==501
            assert isinstance(v["pid"],int) and v["pid"]>1 and isinstance(v["pgid"],int) and v["pgid"]>1
            matches.append(v)
    assert len(matches)<=1,"Ambiguous source wrapper process identity"
    return matches[0] if matches else None

def stream():
    global stream_dispatched
    archive_fd=os.open(str(partial),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    err_fd=os.open(str(phase/"sender.stderr"),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    p=None;h=hashlib.sha256();count=0;stderr=bytearray();boundary=TarBoundary()
    samples=collections.deque();first=None;last_sample=0;last_monitor=0;last_save=0
    begin=time.monotonic();sel=selectors.DefaultSelector()
    try:
        p=subprocess.Popen(SSH_PREFIX,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,start_new_session=True)
        stream_dispatched=True;register("source-stream",p)
        payload=source_wrapper().encode();assert len(payload)<16*1024
        p.stdin.write(payload);p.stdin.close()
        for tag,f in [("archive",p.stdout),("stderr",p.stderr)]:
            os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,tag)
        while sel.get_map():
            remaining()
            for key,_ in sel.select(timeout=min(1,remaining())):
                b=os.read(key.fd,256*1024)
                if not b:sel.unregister(key.fileobj);key.fileobj.close();continue
                if key.data=="stderr":
                    assert len(stderr)+len(b)<=STDERR_LIMIT,"Source stderr finite bound exceeded"
                    write_fd(err_fd,b);stderr.extend(b)
                else:
                    t=time.monotonic()
                    if first is None:
                        first=t;samples.append((t,count));last_sample=t
                    assert count+len(b)<=TAR_LIMIT,"Five-GiB total staging bound exceeded"
                    boundary.feed(b);write_fd(archive_fd,b);h.update(b);count+=len(b)
            t=time.monotonic()
            if first is None:
                assert t-begin<=FIRST_BYTE_SECONDS,"No first byte within sender preverify allowance"
            elif not boundary.complete:
                if t-last_sample>=1:
                    samples.append((t,count));last_sample=t
                while len(samples)>1 and samples[1][0]<=t-RATE_WINDOW:samples.popleft()
                elapsed=t-samples[0][0]
                if elapsed>=RATE_WINDOW:
                    rate=(count-samples[0][1])/elapsed
                    r["last_window_bytes_per_second"]=rate
                    assert rate>=MIN_BYTES_PER_SECOND,"Native archive transfer below finite rate floor"
            else:
                assert t-boundary.complete_at<=POST_ARCHIVE_SECONDS,"Source postverify did not finish within allowance"
            if t-last_monitor>=1:
                own_memory();last_monitor=t
            if t-last_save>=5:
                r.update(status="RECEIVING",archive_bytes=count,stream_sha256_so_far=h.hexdigest(),
                         tar_eot_observed=boundary.complete)
                save();last_save=t
        code=p.wait(timeout=remaining(20))
        os.fsync(archive_fd);os.fsync(err_fd)
        r["source_stream"]={"ssh_pid":p.pid,"ssh_pgid":p.pid,"exit":code,
            "bytes":count,"sha256":h.hexdigest(),"elapsed_seconds":time.monotonic()-begin,
            "first_byte_delay_seconds":None if first is None else first-begin,
            "tar_headers_observed":boundary.headers,"tar_eot_observed":boundary.complete,
            "stderr_bytes":len(stderr),"stderr_sha256":hashlib.sha256(stderr).hexdigest(),
            "source_wrapper":parse_handshake(bytes(stderr))}
        save()
        assert code==0,"Actual source SSH/controller returned nonzero"
        assert count>1024 and boundary.complete and not boundary.header and not boundary.payload_remaining
        assert closure()["closed"],"Local source-stream process/group closure pending"
        return count,h.hexdigest()
    finally:
        if "source_stream" not in r:
            r["source_stream"]={"ssh_pid":p.pid if p else None,"exit":p.poll() if p else None,
                "bytes":count,"sha256":h.hexdigest(),"stderr_bytes":len(stderr),
                "stderr_sha256":hashlib.sha256(stderr).hexdigest(),
                "source_wrapper":parse_handshake(bytes(stderr)),
                "tar_eot_observed":boundary.complete}
        os.close(archive_fd);os.close(err_fd);sel.close()

def remote_snapshot_code():
    handshake=r.get("source_stream",{}).get("source_wrapper")
    config={"host":MAC_HOST,"attempt":args.attempt,"phase":remote_phase,
            "receipt":remote_phase+"/receipt.json","lease":remote_lease,
            "controller":SENDER,"controller_sha256":SENDER_SHA,"plan":PLAN,"plan_sha256":PLAN_SHA,
            "source_wrapper":handshake,"home_policy_sha256":HOME_POLICY_SHA}
    return "config="+repr(config)+"\n"+r'''
import pathlib,hashlib,json,os,socket,base64,datetime
P=pathlib.Path
assert socket.gethostname()==config["host"] and os.getuid()==os.geteuid()==501
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()==config["home_policy_sha256"]
out={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"hostname":socket.gethostname(),
     "uid":os.getuid(),"attempt":config["attempt"],"files":{},"processes":[]}
for key,maximum in [("receipt",2*1024*1024),("lease",1024*1024)]:
    p=P(config[key])
    try:st=p.lstat()
    except FileNotFoundError:out["files"][key]={"present":False};continue
    assert p.is_file() and not p.is_symlink() and p.parent.resolve()==p.parent
    assert st.st_uid==501 and st.st_size<=maximum
    b=p.read_bytes();after=p.lstat()
    assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    value=json.loads(b)
    out["files"][key]={"present":True,"path":str(p),"bytes":len(b),
        "sha256":hashlib.sha256(b).hexdigest(),"base64":base64.b64encode(b).decode(),"value":value}
for key in ["controller","plan"]:
    p=P(config[key]);assert p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024
    out[key+"_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
    assert out[key+"_sha256"]==config[key+"_sha256"]
pids=set();groups=set()
wrapper=config["source_wrapper"]
if wrapper:
    pids.add(wrapper["pid"]);groups.add(wrapper["pgid"])
rr=out["files"].get("receipt",{}).get("value",{})
ll=out["files"].get("lease",{}).get("value",{})
if isinstance(ll.get("pid"),int):pids.add(ll["pid"])
for x in rr.get("owned_processes",[]):
    assert isinstance(x.get("pid"),int) and x["pid"]>1
    pids.add(x["pid"]);groups.add(x.get("pgid",x["pid"]))
for pid in sorted(pids):
    try:os.kill(pid,0);present=True
    except ProcessLookupError:present=False
    out["processes"].append({"kind":"pid","id":pid,"present":present})
for pgid in sorted(groups):
    assert isinstance(pgid,int) and pgid>1
    try:os.killpg(pgid,0);present=True
    except ProcessLookupError:present=False
    out["processes"].append({"kind":"pgid","id":pgid,"present":present})
print(json.dumps(out))
'''

def probe_remote():
    global remote_probe_attempted
    assert not remote_probe_attempted, "One bounded independent source read per attempt"
    remote_probe_attempted=True
    p=subprocess.Popen(SSH_PREFIX,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE,start_new_session=True)
    register("source-receipt-read",p)
    try:
        out,err=p.communicate(remote_snapshot_code().encode(),timeout=remaining(60))
    except subprocess.TimeoutExpired as e:
        # Preserve the actual captured timeout output before any later review.
        out=e.output or b"";err=e.stderr or b""
        assert len(out)<=PROBE_LIMIT and len(err)<=STDERR_LIMIT
        exclusive_bytes(phase/"source-receipt-read.stdout",out)
        exclusive_bytes(phase/"source-receipt-read.stderr",err)
        r["source_receipt_read"]={"pid":p.pid,"pgid":p.pid,"timed_out":True,
            "stdout_bytes":len(out),"stdout_sha256":hashlib.sha256(out).hexdigest(),
            "stderr_bytes":len(err),"stderr_sha256":hashlib.sha256(err).hexdigest()}
        r["remote_probe_timeout_cleanup"]=stop_owned(p)
        save();raise
    assert len(out)<=PROBE_LIMIT and len(err)<=STDERR_LIMIT,"Remote receipt read exceeded finite bound"
    exclusive_bytes(phase/"source-receipt-read.stdout",out)
    exclusive_bytes(phase/"source-receipt-read.stderr",err)
    r["source_receipt_read"]={"pid":p.pid,"pgid":p.pid,"exit":p.returncode,
        "stdout_bytes":len(out),"stdout_sha256":hashlib.sha256(out).hexdigest(),
        "stderr_bytes":len(err),"stderr_sha256":hashlib.sha256(err).hexdigest()}
    save()
    assert p.returncode==0 and not err,"Actual source receipt/lease could not be independently read"
    v=json.loads(out);assert v["attempt"]==args.attempt and v["hostname"]==MAC_HOST and v["uid"]==501
    for key,output in [("receipt","source-receipt.json"),("lease","source-lease.json")]:
        f=v["files"][key]
        if not f["present"]:continue
        b=base64.b64decode(f["base64"],validate=True)
        assert len(b)==f["bytes"] and hashlib.sha256(b).hexdigest()==f["sha256"]
        assert json.loads(b)==f["value"]
        exclusive_bytes(phase/output,b)
    return v

def remote_closed(v):
    if v is None:return False
    f=v.get("files",{})
    if not f.get("receipt",{}).get("present"):return False
    rr=f["receipt"]["value"]
    if not (rr.get("attempt")==args.attempt and rr.get("agent_id")==SOURCE_AGENT and
            rr.get("conversation_id")==CONVERSATION and rr.get("controller_sha256")==SENDER_SHA and
            rr.get("source_roots")==SOURCE_ROOTS):
        return False
    wrapper=r.get("source_stream",{}).get("source_wrapper")
    if wrapper is None:return False
    # The observed controller SSH group must be absent independently. A shared
    # or otherwise present group is retained as unresolved; never signal it.
    if not any(x.get("kind")=="pgid" and x.get("id")==wrapper["pgid"] and
               x.get("present") is False for x in v.get("processes",[])):
        return False
    # A pinned sender can fail in preflight before creating a live source
    # lease. Its actual receipt plus observed wrapper/children absence proves
    # closure, never a successful transfer or cache retirement.
    if not f.get("lease",{}).get("present"):
        return (rr.get("controller_sha256")==SENDER_SHA and
            rr.get("attempt")==args.attempt and rr.get("agent_id")==SOURCE_AGENT and
            rr.get("conversation_id")==CONVERSATION and rr.get("source_roots")==SOURCE_ROOTS and
            rr.get("status")=="FAILED_RETAIN_SOURCE" and "tar_pid" not in rr and
            rr.get("all_owned_processes_closed") is True and
            r.get("source_stream",{}).get("source_wrapper") is not None and
            bool(v.get("processes")) and all(x.get("present") is False for x in v["processes"]) and
            all(x.get("parent_reaped") is True and x.get("group_closed") is True
                for x in rr.get("owned_processes",[])))
    ll=f["lease"]["value"]
    if not (ll.get("agent_id")==SOURCE_AGENT and ll.get("conversation_id")==CONVERSATION and
            ll.get("run")==SOURCE_RUN and ll.get("source_roots")==SOURCE_ROOTS):
        return False
    return (rr.get("all_owned_processes_closed") is True and ll.get("state")=="finished"
        and not ll.get("closure_pending",False) and bool(v.get("processes"))
        and all(x.get("present") is False for x in v["processes"])
        and all(x.get("parent_reaped") is True and x.get("group_closed") is True
                for x in rr.get("owned_processes",[]))
        and ll.get("owned_processes")==rr.get("owned_processes"))

def verify_source_pass(v):
    assert remote_closed(v),"Remote source closure not proved"
    assert v["files"]["lease"]["present"],"Successful source transfer requires actual finished lease"
    rr=v["files"]["receipt"]["value"];ll=v["files"]["lease"]["value"]
    assert rr["attempt"]==args.attempt and rr["agent_id"]==SOURCE_AGENT and rr["conversation_id"]==CONVERSATION
    assert rr["controller_sha256"]==SENDER_SHA and rr["source_roots"]==SOURCE_ROOTS
    assert rr["status"]=="SOURCE_UNCHANGED_TAR_SENT_RECEIVER_VERIFY_REQUIRED"
    assert rr["exit_code"]==rr["tar_exit"]==0 and rr["tar_stderr_bytes"]==0
    assert ll["agent_id"]==SOURCE_AGENT and ll["conversation_id"]==CONVERSATION and ll["run"]==SOURCE_RUN
    assert ll["source_roots"]==SOURCE_ROOTS and ll["exit_code"]==0
    assert ll["estimate_incremental_bytes"]==0 and ll["estimate_memory_bytes"]==256*MIB
    assert any(x["phase"]=="tar-stream" and x["pid"]==rr["tar_pid"]
               and x["exit"]==0 for x in rr["owned_processes"])
    for name in ["source_before","source_after"]:
        x=rr[name]
        assert x["manifest_sha256"]==SOURCE_MANIFEST_SHA and x["all_content_and_metadata_exact"] is True
        assert x["nodes"]==13026 and x["files"]==10090 and x["file_bytes"]==4203804903
        assert x["acl_entries"]==0
    assert rr["source_before"]["acl_stdout_sha256"]==rr["source_after"]["acl_stdout_sha256"]
    r["source_success_independently_read"]={
        "receipt_sha256":v["files"]["receipt"]["sha256"],"lease_sha256":v["files"]["lease"]["sha256"],
        "full_source_before_after_exact":True,"actual_owned_groups_closed":True}

def interrupted(signum,frame):
    r["signal_observations"].append({"signal":signum,"at":now()})
    for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,signal.SIG_IGN)
    raise InterruptedError("Receiver interrupted: "+str(signum))

for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,interrupted)
def hard_timeout(signum,frame):
    r["signal_observations"].append({"signal":signum,"at":now(),"limit":"1500s total"})
    raise TimeoutError("Hard1500s receiver deadline; retained lease requires independent reconciliation")
signal.signal(signal.SIGALRM,hard_timeout)
signal.setitimer(signal.ITIMER_REAL,max(0.001,hard_deadline-time.monotonic()))
exclusive_bytes(owner_path,(json.dumps({"schema":"pinkha.closed-cache-receiver-owner/1",
    "agent_id":ROOT_AGENT,"conversation_id":CONVERSATION,"run":ROOT_RUN,"attempt":args.attempt,
    "phase":str(phase),"controller_sha256":own_hash},sort_keys=True)+"\n").encode())
r["started_at"]=now();save()
try:
    meminfo=P("/proc/meminfo").read_text()
    m=re.search(r"^MemAvailable:\s*(\d+)\s+kB$",meminfo,re.MULTILINE);assert m
    available=int(m.group(1))*1024;free=shutil.disk_usage(BASE).free
    r["capacity_before"]={"at":now(),"free_disk":free,"available_memory":available,
                         "required_disk":DISK_BUDGET,"required_memory":MEMORY_BUDGET,
                         "mac_reservations":"Original10GiB App+4GiB OS remain held on Mac2; receiver never borrows them."}
    save()
    assert free>DISK_BUDGET and available>MEMORY_BUDGET,"NO_DISPATCH: actual GCP receiver resources do not fit"
    lease={"schema":"pinkha.closed-cache-receiver-lease/1","state":"running","pid":os.getpid(),
        "agent_id":ROOT_AGENT,"conversation_id":CONVERSATION,"run":ROOT_RUN,"started":now(),
        "workspace":str(phase),"estimate_incremental_bytes":DISK_BUDGET,
        "estimate_memory_bytes":MEMORY_BUDGET,"remote_lease":remote_lease,
        "retirement_authorized":False}
    save()
    count,digest=stream()
    remote_proof=probe_remote()
    verify_source_pass(remote_proof)
    assert closure()["closed"],"Local SSH source/probe groups remain unresolved"
    before=partial.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_nlink==1 and before.st_size==count
    r["readback"]=sha_file(partial)
    after=partial.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    assert r["readback"]=={"bytes":count,"sha256":digest}
    remaining();own_memory()
    # Atomic no-replace publication. The owned partial remains as a hardlink
    # to the SAME bytes, consumes no second payload allocation, and is never
    # mistaken for a second independent backup.
    os.link(partial,final,follow_symlinks=False)
    fs=final.lstat();assert (fs.st_dev,fs.st_ino)==(after.st_dev,after.st_ino) and fs.st_nlink==2
    directory_fd=os.open(str(phase),os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory_fd)
    finally:os.close(directory_fd)
    r["promotion"]={"path":str(final),"partial_retained":str(partial),
        "same_inode_hardlink":True,"independent_backup_copies":1,
        "bytes":count,"sha256":digest}
    r["status"]="TRANSPORT_AND_SOURCE_CLOSURE_PASS_RESTORE_AND_COLD_GATES_PENDING"
    receiver_exit=0
except BaseException as e:
    r.update(status="FAILED_RETAIN_PARTIAL_AND_SOURCE",error=repr(e),traceback=traceback.format_exc())
finally:
    for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,signal.SIG_IGN)
    r["cleanup"]=[]
    for label,p in children:
        if p.poll() is None:
            try:r["cleanup"].append({"phase":label,**stop_owned(p)})
            except BaseException as e:r["cleanup"].append({"phase":label,"error":repr(e)})
    if stream_dispatched and not remote_probe_attempted and time.monotonic()<deadline:
        try:remote_proof=probe_remote()
        except BaseException as e:r["remote_failure_reconciliation_error"]=repr(e)
    local=closure()
    remote_is_closed=(not stream_dispatched) or remote_closed(remote_proof)
    r["local_owned_closure"]=local;r["remote_closure_proved"]=remote_is_closed
    r["finished_at"]=now();r["elapsed_seconds"]=time.monotonic()-started
    all_closed=local["closed"] and remote_is_closed
    if not all_closed:r["status"]="CLOSURE_PENDING";receiver_exit=125
    if lease is not None:
        lease.update(local_owned_closure=local,remote_closure_proved=remote_is_closed,
                     exit_code=receiver_exit)
        if all_closed:lease.update(state="finished",finished=now())
        else:lease.update(state="running",phase="CLOSURE_PENDING",closure_pending=True)
    r["receiver_exit_code"]=receiver_exit;save()
    signal.setitimer(signal.ITIMER_REAL,0)
    print(json.dumps({"receipt":str(receipt_path),"receipt_sha256":sha_file(receipt_path,enforce_deadline=False)["sha256"],
        "lease":str(lease_path) if lease is not None else None,"status":r["status"],
        "receiver_exit_code":receiver_exit,"local_groups_closed":local["closed"],
        "remote_closure_proved":remote_is_closed,"archive":r.get("promotion"),
        "retirement_authorized":False}),flush=True)
sys.exit(receiver_exit)
