#!/usr/bin/env python3
"""One frozen GCP -> Mac1 native cache-restore attempt; source-only until allocated.
Reads the existing verified archive. No retries, source-cache writes, deletion,
compiler, simulator, credentials, or cold-custody claim. SSH exit is not closure.
"""
import argparse, base64, datetime, hashlib, json, os, pathlib, pwd, re
import resource, selectors, shlex, shutil, signal, socket, stat, subprocess
import sys, time, traceback

P = pathlib.Path
MIB, GIB = 1024**2, 1024**3
EVIDENCE = P("/mnt/development/projects/evidence/pinkha-next-255b921a")
ARCHIVE = EVIDENCE/"closed-cache-retention/r1-20261206-1610/cache-complete.pax.tar"
ARCHIVE_BYTES = 4226498560
ARCHIVE_SHA = "4fd857535ca35ecedff06d909e4103c74746fc80da26955a7eadeb1c9b0e80d7"
INVENTORY_SHA = "4048f915aecb0ecaeb04ff37d4199cfbd8a8d549e35fd32713fecec5f9a4ae61"
BIRTH_SHA = "cf3413a69a39a4213855e4ed89cc616c4dcc795fcf86ed110b8cd0ee1a3b8cfe"
REMOTE_ROOT = "/Users/m1/builds/pinkha-next-root-cache-restore-255b921a"
REMOTE_HOST = "109bcd84-6a7a-475f-9c53-0cf427912d04"
HOME_POLICY_SHA = "5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
CONV = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-244d5457ef784b1384cfaa7e4fc4d880"
METADATA_BUDGET, MEMORY_BUDGET = 32*MIB, 256*MIB
STDOUT_LIMIT, STDERR_LIMIT, PROBE_LIMIT = 4*MIB, 4*MIB, 8*MIB
ACTIVE_SECONDS, CLEANUP_SECONDS, INPUT_SECONDS = 2250, 150, 900
HANDSHAKE = b"PINKHA_NATIVE_RESTORE_WRAPPER_V1 "
SSH = ["/usr/bin/sudo", "-n", "-u", "ubuntu", "-H", "/usr/bin/ssh", "-T",
       "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=6",
       "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
       "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ControlPersist=no",
       "scaleway-mac"]

REMOTE_WRAPPER = r'''
import datetime,hashlib,json,os,pathlib,re,signal,socket,stat,subprocess,sys,time,traceback
P=pathlib.Path
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def file_hash(path,maximum=131072):
 p=P(path);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink() and p.resolve()==p and s.st_size<=maximum
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
 return hashlib.sha256(b).hexdigest(),b
assert sys.platform=="darwin" and socket.gethostname()==config["host"] and os.getuid()==os.geteuid()==501
root=P(config["root"]);s=root.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and not root.is_symlink() and root.resolve()==root
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()==config["home_policy_sha256"]
# Only this new wrapper changes its own session; no shared or foreign group is signalled.
try:os.setsid()
except PermissionError:assert os.getpgrp()==os.getpid(),"Wrapper process group is not dedicated"
assert os.getpgrp()==os.getpid()
path=P(config["wrapper_receipt"])
assert path.parent==root and not os.path.lexists(path)
record={"schema":"pinkha.native-restore-ssh-wrapper/1","attempt":config["attempt"],
 "agent_id":config["agent_id"],"conversation_id":config["conversation_id"],"run":config["run"],
 "plan_sha256":config["plan_sha256"],"controller_sha256":config["controller_sha256"],
 "spec_sha256":config["spec_sha256"],"root":config["root"],"hostname":socket.gethostname(),
 "uid":os.getuid(),"pid":os.getpid(),"pgid":os.getpgrp(),"state":"running","started":now(),
 "launch_intent":False,"controller_invoked":False,"child":None,"signals":[],
 "source_cache_mutation":False,"retirement_authorized":False}
def exclusive(path,data):
 fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:
  v=memoryview(data)
  while v:
   n=os.write(fd,v);assert n>0;v=v[n:]
  os.fsync(fd)
 finally:os.close(fd)
def save():
 tmp=path.with_name(path.name+".new")
 exclusive(tmp,(json.dumps(record,sort_keys=True,indent=2)+"\n").encode());os.replace(tmp,path)
exclusive(path,(json.dumps(record,sort_keys=True,indent=2)+"\n").encode())
print("PINKHA_NATIVE_RESTORE_WRAPPER_V1 "+json.dumps({k:record[k] for k in
 ["attempt","pid","pgid","hostname","uid","plan_sha256"]}),file=sys.stderr,flush=True)
child=None;result=125
def observed():
 if child is None:return None
 d={"pid":child.pid,"pgid":child.pid,"exit":child.poll(),"reaped":child.poll() is not None}
 for key,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(child.pid,0);d[key]="PRESENT"
  except ProcessLookupError:d[key]="ESRCH"
  except PermissionError:d[key]="EPERM"
 return d
def stop():
 actions=[]
 if child is not None and child.poll() is None:
  try:os.killpg(child.pid,signal.SIGTERM);actions.append("TERM_OWN_UNREAPED_CHILD_GROUP")
  except ProcessLookupError:actions.append("TERM_ESRCH")
  try:child.wait(timeout=10)
  except subprocess.TimeoutExpired:
   if child.poll() is None:
    try:os.killpg(child.pid,signal.SIGKILL);actions.append("KILL_OWN_UNREAPED_CHILD_GROUP")
    except ProcessLookupError:actions.append("KILL_ESRCH")
   try:child.wait(timeout=10)
   except subprocess.TimeoutExpired:actions.append("WAIT_TIMEOUT")
 return {"actions":actions,"observed":observed()}
def interrupted(signum,frame):
 record["signals"].append({"signal":signum,"at":now()})
 for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,signal.SIG_IGN)
 raise InterruptedError("Owned remote wrapper interrupted")
for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,interrupted)
try:
 ch,_=file_hash(config["controller"]);assert ch==config["controller_sha256"]
 sh,sb=file_hash(config["spec"]);assert sh==config["spec_sha256"]
 spec=json.loads(sb)
 assert spec["attempt"]==config["attempt"] and spec["archiveBytes"]==config["archive_bytes"]
 assert spec["archiveSHA256"]==config["archive_sha256"]
 assert spec["sourceInventorySHA256"]==config["inventory_sha256"] and spec["birthtimeSHA256"]==config["birth_sha256"]
 assert not os.path.lexists(config["phase"]) and not os.path.lexists(config["lease"])
 record["launch_intent"]=True;save()
 env=dict(os.environ,LC_ALL="C");env.pop("COPYFILE_DISABLE",None)
 child=subprocess.Popen(["/usr/bin/python3",config["controller"],"--spec",config["spec"],
  "--spec-sha256",config["spec_sha256"],"--controller-sha256",config["controller_sha256"]],
  stdin=sys.stdin.buffer,stdout=sys.stdout.buffer,stderr=sys.stderr.buffer,
  start_new_session=True,env=env)
 record["controller_invoked"]=True;record["child"]={"pid":child.pid,"pgid":child.pid};save()
 result=child.wait(timeout=config["remote_controller_seconds"])
 record["actual_controller_exit"]=result
except BaseException as error:
 record["error"]=repr(error);record["traceback"]=traceback.format_exc()
 record["cleanup"]=stop()
 if child is not None and child.poll() is not None:result=child.returncode
 elif child is None:result=2
finally:
 for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,signal.SIG_IGN)
 if child is not None and child.poll() is None:record["final_cleanup"]=stop()
 closed=observed()
 if child is not None and child.poll() is not None:record["actual_controller_exit"]=child.returncode
 closure=(closed is None and not record["controller_invoked"]) or (
  closed["reaped"] and closed["pidState"]==closed["groupState"]=="ESRCH")
 if not closure:result=125
 if result==0 and record.get("error"):result=1
 record.update(state="finished" if closure else "running",closure_pending=not closure,
  closure_state="verified" if closure else "pending",child_final=closed,
  finished=now() if closure else None,process_exit=result)
 save()
sys.exit(result if isinstance(result,int) and 0<=result<=255 else 1)
'''

REMOTE_SNAPSHOT = r'''
import base64,datetime,hashlib,json,os,pathlib,socket,stat
P=pathlib.Path
assert sys.platform=="darwin" and socket.gethostname()==config["host"] and os.getuid()==os.geteuid()==501
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()==config["home_policy_sha256"]
root=P(config["root"]);s=root.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and not root.is_symlink() and root.resolve()==root
out={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"hostname":socket.gethostname(),
 "uid":os.getuid(),"attempt":config["attempt"],"files":{},"processes":[]}
for key,maximum in [("wrapper_receipt",131072),("receipt",2097152),("lease",1048576)]:
 p=P(config[key])
 try:s=p.lstat()
 except FileNotFoundError:out["files"][key]={"present":False,"path":str(p)};continue
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink() and p.resolve()==p and s.st_size<=maximum
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
 out["files"][key]={"present":True,"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
  "base64":base64.b64encode(b).decode(),"value":json.loads(b)}
for key in ("controller","spec"):
 p=P(config[key]);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink() and p.resolve()==p and s.st_size<=131072
 b=p.read_bytes();out[key+"_sha256"]=hashlib.sha256(b).hexdigest()
 assert out[key+"_sha256"]==config[key+"_sha256"]
pids=set();groups=set()
def add(pid,pgid=None):
 assert type(pid) is int and pid>1;pids.add(pid)
 if pgid is not None:assert type(pgid) is int and pgid>1;groups.add(pgid)
wr=out["files"].get("wrapper_receipt",{}).get("value",{})
rr=out["files"].get("receipt",{}).get("value",{})
ll=out["files"].get("lease",{}).get("value",{})
if wr:
 add(wr["pid"],wr["pgid"])
 if wr.get("child"):add(wr["child"]["pid"],wr["child"]["pgid"])
if type(ll.get("pid")) is int:add(ll["pid"])
for x in rr.get("steps",[]):add(x["pid"],x["pgid"])
for x in rr.get("closures",[]):add(x["pid"],x["pgid"])
for x in ll.get("children",[]):add(x["pid"],x["pgid"])
for kind,numbers,fn in [("pid",pids,os.kill),("pgid",groups,os.killpg)]:
 for number in sorted(numbers):
  try:fn(number,0);status="PRESENT"
  except ProcessLookupError:status="ESRCH"
  except PermissionError:status="EPERM"
  except OSError as error:status="ERROR:"+str(error.errno)
  out["processes"].append({"kind":kind,"id":number,"state":status})
print(json.dumps(out))
'''

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def signature(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]
def exclusive(path,data):
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        view=memoryview(data)
        while view:
            count=os.write(fd,view);assert count>0;view=view[count:]
        os.fsync(fd)
    finally:os.close(fd)
def put(path,value):
    temp=path.with_name(path.name+".new")
    exclusive(temp,(json.dumps(value,sort_keys=True,indent=2)+"\n").encode());os.replace(temp,path)
def hash_small(path,maximum=128*1024):
    path=P(path);s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and path.resolve()==path and not path.is_symlink() and s.st_size<=maximum
    data=path.read_bytes();assert signature(s)==signature(path.lstat())
    return hashlib.sha256(data).hexdigest(),data
def proc_stat(pid):
    try:text=(P("/proc")/str(pid)/"stat").read_text()
    except (FileNotFoundError,ProcessLookupError):return None
    fields=text.rsplit(") ",1)[1].split()
    return {"pid":pid,"ppid":int(fields[1]),"pgid":int(fields[2]),
            "session":int(fields[3]),"start_ticks":int(fields[19]),"state":fields[0]}
def group_closed(number):
    try:os.killpg(number,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--plan","--spec",dest="plan",required=True);ap.add_argument("--plan-sha256","--spec-sha256",dest="plan_sha256",required=True)
    ap.add_argument("--expected-launcher-sha256",required=True);args=ap.parse_args()
    assert sys.platform.startswith("linux") and socket.gethostname()=="development-server"
    assert os.getuid()==os.geteuid()==0 and pwd.getpwnam("ubuntu").pw_uid!=0
    for value in (args.plan_sha256,args.expected_launcher_sha256):assert re.fullmatch(r"[0-9a-f]{64}",value)
    own,_=hash_small(__file__);assert own==args.expected_launcher_sha256
    plan_path=P(args.plan)
    assert plan_path.is_relative_to(EVIDENCE)
    plan_sha,raw=hash_small(plan_path);assert plan_sha==args.plan_sha256
    plan=json.loads(raw)
    assert plan["schema"]=="pinkha-original-cache-native-restore-spec/1"
    assert plan["remoteRoot"]==REMOTE_ROOT and plan["retirementAuthorized"] is False
    assert plan["privateColdPUTGET"]=="SEPARATE_REQUIRED_PHASE"
    assert re.fullmatch(r"[0-9a-f]{40}",plan["controllerSourceCommit"])
    attempt=plan["attempt"];assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,50}",attempt)
    assert plan["archivePath"]==str(ARCHIVE) and plan["archiveBytes"]==ARCHIVE_BYTES and plan["archiveSHA256"]==ARCHIVE_SHA
    assert plan["sourceInventorySHA256"]==INVENTORY_SHA and plan["birthtimeSHA256"]==BIRTH_SHA
    assert re.fullmatch(r"[0-9a-f]{64}",plan["controllerSHA256"])
    controller=P(plan["controllerPath"]);spec=P(plan["remoteSpecPath"])
    assert controller.is_absolute() and controller.is_relative_to(P(REMOTE_ROOT))
    assert controller.parent in (P(REMOTE_ROOT),P(REMOTE_ROOT)/"source-inputs")
    assert spec.parent==P(REMOTE_ROOT)/"source-inputs"
    for path in (controller,spec):assert ".." not in path.parts and "\x00" not in str(path)
    assert EVIDENCE.resolve()==EVIDENCE and stat.S_ISDIR(EVIDENCE.lstat().st_mode)
    parent=EVIDENCE/"closed-cache-native-restore-launches"
    if os.path.lexists(parent):
        s=parent.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==0 and parent.resolve()==parent and not s.st_mode&0o022
    else:parent.mkdir(mode=0o700)
    phase=parent/attempt;phase.mkdir(mode=0o700,exist_ok=False)
    receipt_path=phase/"receipt.json";lease_path=phase/"lease.json"
    started=time.monotonic();deadline=started+ACTIVE_SECONDS;hard_deadline=deadline+CLEANUP_SECONDS
    env=dict(os.environ,LC_ALL="C")
    config={"attempt":attempt,"host":REMOTE_HOST,"root":REMOTE_ROOT,
        "controller":str(controller),"controller_sha256":plan["controllerSHA256"],
        "spec":str(spec),"spec_sha256":plan_sha,
        "phase":REMOTE_ROOT+"/"+attempt,"receipt":REMOTE_ROOT+"/"+attempt+"/receipt.json",
        "lease":"/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-cache-restore-255b921a-"+attempt+".json",
        "wrapper_receipt":REMOTE_ROOT+"/launcher-"+attempt+".json",
        "plan_sha256":plan_sha,"home_policy_sha256":HOME_POLICY_SHA,
        "archive_bytes":ARCHIVE_BYTES,"archive_sha256":ARCHIVE_SHA,
        "inventory_sha256":INVENTORY_SHA,"birth_sha256":BIRTH_SHA,
        "agent_id":AGENT,"conversation_id":CONV,"run":RUN,"remote_controller_seconds":ACTIVE_SECONDS}
    r={"schema":"pinkha.closed-cache-native-restore-launcher/1","attempt":attempt,
       "agent_id":AGENT,"conversation_id":CONV,"run":RUN,"started":now(),
       "launcher_sha256":own,"plan_path":str(plan_path),"plan_sha256":plan_sha,
       "status":"PREFLIGHT","archive":{"path":str(ARCHIVE),"bytes":ARCHIVE_BYTES,"sha256":ARCHIVE_SHA},
       "remote":config,"own_disk_bytes":METADATA_BUDGET,"own_memory_bytes":MEMORY_BUDGET,
       "active_seconds":ACTIVE_SECONDS,"cleanup_seconds":CLEANUP_SECONDS,"input_seconds":INPUT_SECONDS,
       "source_cache_mutation":False,"cache_retirement_authorized":False,"private_cold_put_get":"NOT_RUN",
       "compiler_tests":0,"retransmission_attempts":0,"signals":[]}
    lease={"schema":"pinkha.closed-cache-native-restore-launch-lease/1","state":"running",
        "agent_id":AGENT,"conversation_id":CONV,"run":RUN,"workspace":str(phase),"pid":os.getpid(),
        "started":now(),"estimate_incremental_bytes":METADATA_BUDGET,"estimate_memory_bytes":MEMORY_BUDGET,
        "owned_children":[],"remote_closure":"NOT_STARTED","closure_pending":True}
    roots=[];tracked={};groups=set();remote=None;dispatched=False;stream=None;source_fd=None
    probe_attempted=False;process_exit=125;source_before=None
    def save():
        put(receipt_path,r);put(lease_path,lease)
    def remaining(cleanup=False,limit=None):
        n=(hard_deadline if cleanup else deadline)-time.monotonic()
        if n<=0:raise TimeoutError("Finite launcher deadline")
        return min(n,limit) if limit is not None else n
    def current_rows():
        rows={}
        for path in P("/proc").iterdir():
            if not path.name.isdecimal():continue
            try:x=proc_stat(int(path.name))
            except (FileNotFoundError,ProcessLookupError):continue
            if x is not None:rows[x["pid"]]=x
        owned={pid for pid,ticks in tracked if pid in rows and rows[pid]["start_ticks"]==ticks}
        change=True
        while change:
            change=False
            for pid,x in rows.items():
                if pid in owned:continue
                if x["ppid"] in owned and x["start_ticks"]>=rows[x["ppid"]]["start_ticks"]:
                    owned.add(pid);tracked[(pid,x["start_ticks"])]=x;groups.add(x["pgid"]);change=True
        return rows
    def register(label,process):
        roots.append((label,process));groups.add(process.pid)
        x=proc_stat(process.pid)
        if x is not None:
            assert x["pgid"]==x["session"]==process.pid
            tracked[(process.pid,x["start_ticks"])]=x
        row={"label":label,"pid":process.pid,"pgid":process.pid,"start_ticks":x["start_ticks"] if x else None,"started":now()}
        r.setdefault("owned_processes",[]).append(row);lease["owned_children"].append(row);save()
    def monitor():
        rows=current_rows();rss=0
        for (pid,ticks) in tracked:
            if pid not in rows or rows[pid]["start_ticks"]!=ticks:continue
            try:text=(P("/proc")/str(pid)/"status").read_text()
            except (FileNotFoundError,ProcessLookupError):continue
            m=re.search(r"^VmRSS:\s*(\d+)\s+kB$",text,re.MULTILINE)
            if m:rss+=int(m.group(1))*1024
        measured=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024+rss
        r["conservative_peak_memory_bytes"]=max(r.get("conservative_peak_memory_bytes",0),measured)
        assert measured<=MEMORY_BUDGET,"Own launcher/SSH memory forecast exceeded"
        assert shutil.disk_usage(phase).free>=MIB,"Metadata filesystem exhausted"
    def closure():
        rows=current_rows()
        live=[rows[pid] for pid,ticks in tracked if pid in rows and rows[pid]["start_ticks"]==ticks]
        result=[{"label":label,"pid":p.pid,"pgid":p.pid,"exit":p.poll(),
                 "reaped":p.poll() is not None,"group_closed":group_closed(p.pid)} for label,p in roots]
        gs=[{"pgid":g,"closed":group_closed(g)} for g in sorted(groups)]
        return {"roots":result,"tracked_identities":list(tracked.values()),"observed_still_present":live,
                "groups":gs,"closed":not live and all(x["reaped"] and x["group_closed"] for x in result) and all(x["closed"] for x in gs)}
    def stop_owned(process):
        actions=[]
        # The Popen handle proves the un-reaped process identity. Retired numeric
        # groups are never signalled merely because a group ID still exists.
        if process.poll() is None:
            try:os.killpg(process.pid,signal.SIGTERM);actions.append("TERM_OWN_UNREAPED_GROUP")
            except ProcessLookupError:actions.append("TERM_ESRCH")
            try:process.wait(timeout=remaining(True,8))
            except subprocess.TimeoutExpired:
                if process.poll() is None:
                    try:os.killpg(process.pid,signal.SIGKILL);actions.append("KILL_OWN_UNREAPED_GROUP")
                    except ProcessLookupError:actions.append("KILL_ESRCH")
                try:process.wait(timeout=remaining(True,8))
                except subprocess.TimeoutExpired:actions.append("WAIT_TIMEOUT")
        return {"pid":process.pid,"exit":process.poll(),"group_closed":group_closed(process.pid),"actions":actions}
    def ssh_argv(code):
        # No local shell. SSH's required remote command is one shlex-quoted
        # Python argv, with a base64 literal; no paths become executable syntax.
        encoded=base64.b64encode(code.encode()).decode()
        expression="import base64;exec(compile(base64.b64decode("+repr(encoded)+"),'<owned-restore-wrapper>','exec'))"
        return SSH+[shlex.join(["/usr/bin/python3","-c",expression])]
    def code_with_config(body):return "import sys\nconfig="+repr(config)+"\n"+body
    def interrupted(signum,frame):
        r["signals"].append({"signal":signum,"at":now()})
        for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,signal.SIG_IGN)
        raise InterruptedError("Owned launcher interrupted")
    for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,interrupted)
    save()
    def exchange(process,label,input_fd=None,small_input=None,cleanup=False,output_limit=STDOUT_LIMIT,max_seconds=None):
        nonlocal stream
        out_path=phase/(label+".stdout");err_path=phase/(label+".stderr")
        out_fd=os.open(str(out_path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        err_fd=os.open(str(err_path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        selector=selectors.DefaultSelector();counts={"stdout":0,"stderr":0};buffers={"stdout":bytearray(),"stderr":bytearray()}
        sent=0;digest=hashlib.sha256();pending=b"";offset=0;eof=False
        start=time.monotonic();last_monitor=0;last_save=0
        exchange_deadline=min(hard_deadline-25 if cleanup else deadline,start+max_seconds) if max_seconds else (hard_deadline-25 if cleanup else deadline)
        for pipe,kind in [(process.stdout,"stdout"),(process.stderr,"stderr")]:
            os.set_blocking(pipe.fileno(),False);selector.register(pipe,selectors.EVENT_READ,kind)
        if process.stdin is not None:
            os.set_blocking(process.stdin.fileno(),False);selector.register(process.stdin,selectors.EVENT_WRITE,"stdin")
        try:
            while selector.get_map():
                assert time.monotonic()<exchange_deadline,"Finite individual SSH exchange bound"
                remaining(cleanup)
                if input_fd is not None and process.stdin is not None and not process.stdin.closed:
                    assert time.monotonic()-start<INPUT_SECONDS,"Original900s archive input bound"
                for key,event in selector.select(min(0.25,remaining(cleanup))):
                    kind=key.data;pipe=key.fileobj
                    if kind=="stdin":
                        if offset==len(pending):
                            if input_fd is not None:pending=os.read(input_fd,MIB)
                            elif small_input is not None:pending=small_input;small_input=None
                            else:pending=b""
                            offset=0
                            if not pending:
                                eof=True;selector.unregister(pipe);pipe.close();continue
                        try:n=os.write(pipe.fileno(),pending[offset:])
                        except BlockingIOError:continue
                        assert n>0;digest.update(pending[offset:offset+n]);sent+=n;offset+=n
                        if input_fd is not None:assert sent<=ARCHIVE_BYTES
                    else:
                        try:data=os.read(pipe.fileno(),65536)
                        except BlockingIOError:continue
                        if not data:selector.unregister(pipe);pipe.close();continue
                        maximum=output_limit if kind=="stdout" else STDERR_LIMIT
                        if counts[kind]+len(data)>maximum:
                            r["output_bound_exceeded"]={"label":label,"stream":kind,"retained_bytes":counts[kind],
                               "additional_observed_bytes":len(data),"additional_sha256":hashlib.sha256(data).hexdigest()}
                            raise RuntimeError("Bounded raw "+kind+" exceeded; partial retained")
                        counts[kind]+=len(data)
                        fd=out_fd if kind=="stdout" else err_fd
                        view=memoryview(data)
                        while view:n=os.write(fd,view);assert n>0;view=view[n:]
                        buffers[kind].extend(data)
                t=time.monotonic()
                if t-last_monitor>=1:monitor();last_monitor=t
                if t-last_save>=5:
                    r["current_exchange"]={"label":label,"sent":sent,"sent_sha256":digest.hexdigest(),"output_bytes":dict(counts)}
                    save();last_save=t
            code=process.wait(timeout=remaining(cleanup,15))
            return bytes(buffers["stdout"]),bytes(buffers["stderr"]),code
        finally:
            for fd in (out_fd,err_fd):os.fsync(fd);os.close(fd)
            selector.close()
            observation={"label":label,"pid":process.pid,"pgid":process.pid,"exit":process.poll(),
               "sent_bytes":sent,"sent_sha256":digest.hexdigest(),"stdin_eof_sent":eof,
               "stdout_bytes":counts["stdout"],"stderr_bytes":counts["stderr"],
               "stdout_sha256":hashlib.sha256(buffers["stdout"]).hexdigest(),
               "stderr_sha256":hashlib.sha256(buffers["stderr"]).hexdigest(),
               "elapsed_seconds":time.monotonic()-start}
            r.setdefault("exchanges",[]).append(observation)
            if input_fd is not None:stream=observation;r["archive_stream"]=observation
            save()
    def remote_probe():
        nonlocal probe_attempted
        assert not probe_attempted,"One independent read; never retransmit"
        probe_attempted=True
        process=subprocess.Popen(SSH+["/usr/bin/python3","-"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE,env=env,start_new_session=True)
        register("independent-remote-receipt-read",process)
        out,err,code=exchange(process,"remote-readback",small_input=code_with_config(REMOTE_SNAPSHOT).encode(),
                              cleanup=True,output_limit=PROBE_LIMIT,max_seconds=60)
        assert code==0 and not err,"Independent actual remote receipt read failed"
        value=json.loads(out)
        assert value["hostname"]==REMOTE_HOST and value["uid"]==501 and value["attempt"]==attempt
        for key,item in value["files"].items():
            if not item["present"]:continue
            data=base64.b64decode(item["base64"],validate=True)
            assert len(data)==item["bytes"] and hashlib.sha256(data).hexdigest()==item["sha256"] and json.loads(data)==item["value"]
            exclusive(phase/("remote-"+key+".json"),data)
        return value
    def remote_closed(value):
        if value is None:return False
        files=value.get("files",{})
        if not files.get("wrapper_receipt",{}).get("present"):return False
        w=files["wrapper_receipt"]["value"]
        if not (w.get("schema")=="pinkha.native-restore-ssh-wrapper/1" and w.get("attempt")==attempt
            and w.get("agent_id")==AGENT and w.get("conversation_id")==CONV and w.get("run")==RUN
            and w.get("plan_sha256")==plan_sha and w.get("controller_sha256")==plan["controllerSHA256"]
            and w.get("spec_sha256")==plan_sha and w.get("root")==REMOTE_ROOT
            and w.get("hostname")==REMOTE_HOST and w.get("uid")==501 and w.get("pid")==w.get("pgid")
            and w.get("state")=="finished" and w.get("closure_pending") is False and w.get("closure_state")=="verified"):
            return False
        observations=value.get("processes",[])
        if not observations or not all(x.get("state")=="ESRCH" for x in observations):return False
        if not any(x["kind"]=="pgid" and x["id"]==w["pgid"] for x in observations):return False
        if not w.get("controller_invoked"):
            return w.get("child") is None and not w.get("launch_intent") and w.get("process_exit")!=0
        if not files.get("receipt",{}).get("present"):return False
        rr=files["receipt"]["value"]
        if not (rr.get("schema")=="pinkha-original-closed-cache-native-restoration-v1"
            and rr.get("attempt")==attempt and rr.get("agent_id")==AGENT and rr.get("conversation_id")==CONV
            and rr.get("controllerSHA256")==plan["controllerSHA256"] and rr.get("specSHA256")==plan_sha
            and rr.get("sourceInventorySHA256")==INVENTORY_SHA and rr.get("birthtimeSHA256")==BIRTH_SHA
            and rr.get("allActualChildrenClosed") is True and rr.get("processExit")==w.get("actual_controller_exit")
            and w.get("child_final",{}).get("reaped") is True
            and w["child_final"].get("pidState")==w["child_final"].get("groupState")=="ESRCH"):
            return False
        steps=rr.get("steps",[]);cs=rr.get("closures",[])
        if rr.get("actualChildCount")!=len(steps) or len(cs)!=len(steps):return False
        for step,c in zip(steps,cs):
            if not (step["pid"]==c["pid"] and step["pgid"]==c["pgid"] and c.get("reaped") is True
                    and c.get("pidState")==c.get("groupState")=="ESRCH"):return False
        if files.get("lease",{}).get("present"):
            ll=files["lease"]["value"]
            if not (ll.get("agent_id")==AGENT and ll.get("conversation_id")==CONV and ll.get("workspace")==config["phase"]
                and ll.get("pid")==w["child"]["pid"] and ll.get("state")=="finished"
                and ll.get("closure_pending") is False and ll.get("closure_state")=="verified"
                and ll.get("exit")==rr.get("processExit") and rr.get("lease")==config["lease"]):return False
            known={(x["pid"],x["pgid"],x["label"]) for x in steps}
            if any((x["pid"],x["pgid"],x["label"]) not in known for x in ll.get("children",[])):return False
        elif not (rr.get("lease") is None and rr.get("processExit")==2 and
                  rr.get("status")=="NO_DISPATCH_RESOURCE_OR_PREFLIGHT"):return False
        return True
    try:
        free=shutil.disk_usage(phase).free
        memory_text=P("/proc/meminfo").read_text()
        m=re.search(r"^MemAvailable:\s*(\d+)\s+kB$",memory_text,re.MULTILINE);assert m
        available=int(m.group(1))*1024
        r["gcp_admission"]={"free_disk_bytes":free,"required_metadata_bytes":METADATA_BUDGET,
          "available_memory_bytes":available,"required_memory_bytes":MEMORY_BUDGET+512*MIB,
          "shared_memory_margin_bytes":512*MIB,"process_count_is_not_a_gate":True}
        save();assert free>=METADATA_BUDGET and available>=MEMORY_BUDGET+512*MIB
        source_fd=os.open(str(ARCHIVE),os.O_RDONLY|os.O_NOFOLLOW);source_before=os.fstat(source_fd)
        assert stat.S_ISREG(source_before.st_mode) and source_before.st_uid==0 and source_before.st_size==ARCHIVE_BYTES
        assert ARCHIVE.resolve()==ARCHIVE and signature(ARCHIVE.lstat())==signature(source_before)
        h=hashlib.sha256();count=0;hash_deadline=min(deadline,time.monotonic()+180)
        while True:
            assert time.monotonic()<hash_deadline,"Finite original archive readback"
            data=os.read(source_fd,MIB)
            if not data:break
            h.update(data);count+=len(data)
        assert count==ARCHIVE_BYTES and h.hexdigest()==ARCHIVE_SHA and signature(os.fstat(source_fd))==signature(source_before)
        os.lseek(source_fd,0,os.SEEK_SET)
        r["source_before"]={"signature":signature(source_before),"bytes":count,"sha256":h.hexdigest(),"verified_at":now()}
        r["status"]="STREAMING_ONE_FROZEN_ARCHIVE";lease["remote_closure"]="UNKNOWN_AFTER_DISPATCH";save()
        process=subprocess.Popen(ssh_argv(code_with_config(REMOTE_WRAPPER)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE,env=env,start_new_session=True)
        dispatched=True;register("native-restore-stream",process)
        out,err,code=exchange(process,"native-restore-stream",input_fd=source_fd)
        r["actual_stream_ssh_exit"]=code
        assert stream["sent_bytes"]==ARCHIVE_BYTES and stream["sent_sha256"]==ARCHIVE_SHA and stream["stdin_eof_sent"]
        assert signature(os.fstat(source_fd))==signature(source_before)==signature(ARCHIVE.lstat())
        r["source_after"]={"signature":signature(os.fstat(source_fd)),"streamed_exact":True,"at":now()}
        assert closure()["closed"],"Local transfer process closure unresolved"
        remote=remote_probe();r["remote_closure_verified"]=remote_closed(remote)
        assert r["remote_closure_verified"],"Actual Mac receipt/lease/PID/group closure unresolved"
        rr=remote["files"]["receipt"]["value"]
        assert remote["files"]["lease"]["present"],"Native success requires actual finished restore lease"
        assert rr["processExit"]==code==0 and rr["status"]=="NATIVE_RESTORE_VERIFIED_PRIVATE_COLD_STILL_REQUIRED"
        assert all(rr["gates"].get(k) is True for k in ("transfer","tarMembers","nativeRestoration"))
        assert rr["gates"].get("privateColdPUTGET") is False and rr["retirementAuthorized"] is False
        assert rr["archive"]["path"]==config["phase"]+"/cache-complete.pax.tar"
        assert rr["archive"]["bytes"]==ARCHIVE_BYTES and rr["archive"]["sha256"]==ARCHIVE_SHA
        r["remote_receipt_sha256"]=remote["files"]["receipt"]["sha256"]
        r["status"]="NATIVE_RESTORE_AND_ACTUAL_CLOSURE_PASS_PRIVATE_COLD_PENDING";process_exit=0
    except BaseException as error:
        r["error"]=repr(error);r["traceback"]=traceback.format_exc()
        r["status"]="LOCAL_PREFLIGHT_FAILED" if not dispatched else "RESTORE_ATTEMPT_FAILED_OR_UNRESOLVED"
        process_exit=2 if not dispatched else 1
    finally:
        for s in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(s,signal.SIG_IGN)
        for label,p in roots:
            if p.stdin is not None and not p.stdin.closed:
                try:p.stdin.close()
                except (BrokenPipeError,OSError):pass
            try:r.setdefault("local_cleanup",[]).append({"label":label,**stop_owned(p)})
            except BaseException as error:r.setdefault("cleanup_errors",[]).append(repr(error))
        if dispatched and not probe_attempted:
            try:remote=remote_probe()
            except BaseException as error:r["remote_readback_error"]=repr(error)
        for label,p in roots:
            if p.poll() is None:
                try:r.setdefault("final_local_cleanup",[]).append({"label":label,**stop_owned(p)})
                except BaseException as error:r.setdefault("cleanup_errors",[]).append(repr(error))
        if source_fd is not None:
            try:
                final_signature=signature(os.fstat(source_fd));r["final_source_signature"]=final_signature
                r["source_unchanged_final"]=(source_before is not None and final_signature==signature(source_before)
                    and final_signature==signature(ARCHIVE.lstat()))
                if process_exit==0 and not r["source_unchanged_final"]:
                    process_exit=1;r["status"]="SOURCE_ARCHIVE_CHANGED_AFTER_TRANSFER"
            finally:os.close(source_fd)
        local=closure();remote_done=remote_closed(remote) if dispatched else True
        r["local_closure"]=local;r["remote_closure_verified"]=remote_done
        closed=local["closed"] and remote_done
        if not closed:
            r["outcome_before_closure"]=r["status"];r["status"]="CLOSURE_PENDING";process_exit=125
        elif process_exit!=0 and remote and remote["files"].get("receipt",{}).get("present"):
            inner=remote["files"]["receipt"]["value"].get("processExit")
            if type(inner) is int and 1<=inner<=255:process_exit=inner
        if process_exit==0 and r.get("error"):process_exit=1
        r.update(finished=now(),process_exit=process_exit,all_actual_local_and_remote_processes_closed=closed,
                 native_restore_pass=process_exit==0,private_cold_put_get="NOT_RUN",cache_retirement_authorized=False)
        lease.update(state="finished" if closed else "running",closure_pending=not closed,
                     closure_state="verified" if closed else "pending",remote_closure="VERIFIED" if remote_done else "UNKNOWN",
                     finished=now() if closed else None,exit_code=process_exit)
        save()
        receipt_sha=hashlib.sha256(receipt_path.read_bytes()).hexdigest()
        print(json.dumps({"status":r["status"],"process_exit":process_exit,"receipt":str(receipt_path),
                          "receipt_sha256":receipt_sha,"local_closed":local["closed"],"remote_closed":remote_done,
                          "private_cold_put_get":"NOT_RUN","cache_retirement_authorized":False}))
    return process_exit

if __name__=="__main__":
    sys.exit(main())
