#!/usr/bin/python3
"""Qualify and preserve fixed original SDK787 metadata artifacts; no producer replay."""
import base64,hashlib,json,os,resource,signal,stat,sys,time,zlib
from pathlib import Path
ROOT=Path("/var/lib/pinkha-w1-structural-replay787-20261129-metadata1")
RETENTION=Path("/var/lib/pinkha-w1-structural-replay787-20261129-retention1")
PREP=Path("/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1")
ORIGINAL_JOB_RAW="{\"ok\":true,\"job\":{\"id\":\"job_af24dc6d185b\",\"type\":\"job_result\",\"source\":\"script_run@host_299cf75f6b338ecd\",\"severity\":\"info\",\"tool\":\"script_run\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"succeeded\",\"exit_code\":0,\"created_at\":1795915054.6798806,\"started_at\":\"2026-11-29T01:17:34.764653+00:00\",\"finished_at\":\"2026-11-29T01:17:53.491465+00:00\",\"duration_s\":18.73,\"error\":null,\"output_truncated\":false,\"timeout_s\":180,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"commands\\\": [{\\\"absenceObservedAtSeconds\\\": 14.117658316157758, \\\"argv\\\": [\\\"/usr/bin/python3\\\", \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module_cache_readonly.py\\\", \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1\\\", \\\"tests\\\"], \\\"cleanupErrors\\\": [], \\\"cwd\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/candidate\\\", \\\"exitCode\\\": 0, \\\"forcedCleanup\\\": false, \\\"logSHA256\\\": \\\"65a6c9e416fd950e7765dbcd2b7d42fd875f4dfcf7d12bcf4c3a1cbaa7c36127\\\", \\\"maximumAllocatedBytes\\\": 18415616, \\\"maximumEntries\\\": 1772, \\\"maximumSampledGroupRSSBytes\\\": 51281920, \\\"pgid\\\": 2638579, \\\"pid\\\": 2638579, \\\"processGroupAbsent\\\": true, \\\"seconds\\\": 14.11766055598855, \\\"signals\\\": [], \\\"stopReason\\\": null, \\\"unreapedLeaderDuringGroupCleanup\\\": true}, {\\\"absenceObservedAtSeconds\\\": 0.7304048240184784, \\\"argv\\\": [\\\"/usr/bin/python3\\\", \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module_cache_readonly.py\\\", \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1\\\", \\\"api\\\"], \\\"cleanupErrors\\\": [], \\\"cwd\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/candidate\\\", \\\"exitCode\\\": 0, \\\"forcedCleanup\\\": false, \\\"logSHA256\\\": \\\"a4ef8977075ad78a482f6aad349a5ac1f83984b8e41cc9ce9215018e99601f2d\\\", \\\"maximumAllocatedBytes\\\": 18522112, \\\"maximumEntries\\\": 1785, \\\"maximumSampledGroupRSSBytes\\\": 51281920, \\\"pgid\\\": 2639200, \\\"pid\\\": 2639200, \\\"processGroupAbsent\\\": true, \\\"seconds\\\": 0.7304065441712737, \\\"signals\\\": [], \\\"stopReason\\\": null, \\\"unreapedLeaderDuringGroupCleanup\\\": true}], \\\"controlInputAuditQualified\\\": true, \\\"controller\\\": {\\\"bytes\\\": 42537, \\\"sha256\\\": \\\"9cee9275495f0128365e42d5970b1d2d5173029c96fe4f7c9c168af0ea5ded3b\\\"}, \\\"dependencyDescriptionsQualified\\\": true, \\\"dependencyPackageCount\\\": 14, \\\"errors\\\": [], \\\"externalInputAuditQualified\\\": true, \\\"failureFallback\\\": null, \\\"moduleViewReceipts\\\": {\\\"api\\\": {\\\"bytes\\\": 4892, \\\"goExecutionClaim\\\": false, \\\"identity\\\": [2049, 2896119, 33152, 0, 0, 1, 4892, 1795915072414399716, 1795915072414752718, 1795915072414752718], \\\"isolatedNamespace\\\": {\\\"device\\\": 4, \\\"inode\\\": 4026532732}, \\\"originalNamespace\\\": {\\\"device\\\": 4, \\\"inode\\\": 4026531832}, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view-api-receipt.json\\\", \\\"sha256\\\": \\\"4b02fe972c14a1203f60ea0ab1a7ef7f772c8484dc573555758b23fbf2527e14\\\", \\\"sourceViewIdentity\\\": [2049, 529231, 16877, 0, 0], \\\"verifiedMount\\\": {\\\"fileSystemType\\\": \\\"ext4\\\", \\\"majorMinor\\\": \\\"8:1\\\", \\\"mountID\\\": 1092, \\\"mountPoint\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view\\\", \\\"mountSource\\\": \\\"/dev/sda1\\\", \\\"optionalFields\\\": [], \\\"options\\\": [\\\"noatime\\\", \\\"nodev\\\", \\\"noexec\\\", \\\"nosuid\\\", \\\"ro\\\"], \\\"parentID\\\": 274, \\\"raw\\\": \\\"1092 274 8:1 /root/go/pkg/mod /var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view ro,nosuid,nodev,noexec,noatime - ext4 /dev/sda1 rw,discard,errors=remount-ro,commit=30\\\", \\\"root\\\": \\\"/root/go/pkg/mod\\\", \\\"superOptions\\\": [\\\"commit=30\\\", \\\"discard\\\", \\\"errors=remount-ro\\\", \\\"rw\\\"]}}, \\\"tests\\\": {\\\"bytes\\\": 4983, \\\"goExecutionClaim\\\": false, \\\"identity\\\": [2049, 2895201, 33152, 0, 0, 1, 4983, 1795915058252312326, 1795915058252742009, 1795915058252742009], \\\"isolatedNamespace\\\": {\\\"device\\\": 4, \\\"inode\\\": 4026532732}, \\\"originalNamespace\\\": {\\\"device\\\": 4, \\\"inode\\\": 4026531832}, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view-tests-receipt.json\\\", \\\"sha256\\\": \\\"b6758139f6d79c756b87b3901090806b8da1879c62ef14c409ce518550c13e83\\\", \\\"sourceViewIdentity\\\": [2049, 529231, 16877, 0, 0], \\\"verifiedMount\\\": {\\\"fileSystemType\\\": \\\"ext4\\\", \\\"majorMinor\\\": \\\"8:1\\\", \\\"mountID\\\": 1092, \\\"mountPoint\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view\\\", \\\"mountSource\\\": \\\"/dev/sda1\\\", \\\"optionalFields\\\": [], \\\"options\\\": [\\\"noatime\\\", \\\"nodev\\\", \\\"noexec\\\", \\\"nosuid\\\", \\\"ro\\\"], \\\"parentID\\\": 274, \\\"raw\\\": \\\"1092 274 8:1 /root/go/pkg/mod /var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view ro,nosuid,nodev,noexec,noatime - ext4 /dev/sda1 rw,discard,errors=remount-ro,commit=30\\\", \\\"root\\\": \\\"/root/go/pkg/mod\\\", \\\"superOptions\\\": [\\\"commit=30\\\", \\\"discard\\\", \\\"errors=remount-ro\\\", \\\"rw\\\"]}}}, \\\"namespaceAfterFinalReceipts\\\": {\\\"allocatedBytes\\\": 18866176, \\\"entries\\\": 1788, \\\"includesFinalReceipts\\\": true}, \\\"namespaceCreated\\\": true, \\\"originalInputAuditQualified\\\": true, \\\"output\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1\\\", \\\"primary\\\": {\\\"allocationChargedBytes\\\": 180224, \\\"bytes\\\": 178382, \\\"cumulativeFinalReceiptCharge\\\": 180224, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/result.json\\\", \\\"reservedDirectoryAndMetadataBytes\\\": 65536, \\\"sha256\\\": \\\"eb96928fd2d5f41a1e6123c0410bc521bdc997131eda85c8bb9e31c83ce49ea9\\\"}, \\\"rawLogs\\\": [{\\\"bytes\\\": 164366, \\\"packageRecords\\\": 12, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-tests/original.log\\\", \\\"query\\\": \\\"tests\\\", \\\"sha256\\\": \\\"65a6c9e416fd950e7765dbcd2b7d42fd875f4dfcf7d12bcf4c3a1cbaa7c36127\\\"}, {\\\"bytes\\\": 23894, \\\"packageRecords\\\": 2, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-api/original.log\\\", \\\"query\\\": \\\"api\\\", \\\"sha256\\\": \\\"a4ef8977075ad78a482f6aad349a5ac1f83984b8e41cc9ce9215018e99601f2d\\\"}], \\\"readonlyModuleViewQualified\\\": true, \\\"resourcesAfterFinalReceipts\\\": {\\\"MemAvailableBytes\\\": 3334942720, \\\"developmentFreeBytes\\\": 1684844544, \\\"rootFreeBytes\\\": 1823694848}, \\\"seconds\\\": 18.581704994663596, \\\"sourcePacketSHA256\\\": \\\"f613d75b1da9c6131392c7b6654b0f9ede2cb196c55ec776f738cfb037a9ca9d\\\", \\\"stagedInputAuditQualified\\\": true, \\\"statistics\\\": {\\\"maximumAllocatedBytes\\\": 18866176, \\\"maximumEntries\\\": 1788, \\\"maximumSampledGroupRSSBytes\\\": 51281920}, \\\"status\\\": \\\"PASS_GO_DEPENDENCY_METADATA_ONLY\\\", \\\"terminalCandidate\\\": {\\\"allocationChargedBytes\\\": 4096, \\\"bytes\\\": 1055, \\\"cumulativeFinalReceiptCharge\\\": 184320, \\\"path\\\": \\\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/terminal-candidate.json\\\", \\\"reservedDirectoryAndMetadataBytes\\\": 65536, \\\"sha256\\\": \\\"86ef63fec2f6ee9eef35502d90977154119cc755b77149576e0c96d6649081ee\\\"}, \\\"terminalReceiptQualified\\\": true, \\\"testMethodsExecuted\\\": 0}\"}}"
ORIGINAL_JOB_SHA="e313221cdcb022514d08d49d6eb4a020b71311f6d0437bfee3c2572364e2ea2d"
PARENT_OWNER=[2049,83657,16877,0,0]
START=time.monotonic();END=START+20
META=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_blocks","st_atime_ns","st_mtime_ns","st_ctime_ns")
records=[];bodies={};checks=0;read_bytes=0;created=[]
resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(15,15))
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456));resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(4194304,4194304));os.umask(0o077)
def need(value,message):
 global checks
 checks+=1
 if not value:raise RuntimeError(message)
def guard():need(time.monotonic()<END,"finite retention deadline")
def alarm(_n,_f):raise TimeoutError("finite retention alarm")
def full(s):return [getattr(s,k) for k in META]
def owner(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def parse(raw):
 def unique(pairs):
  result={}
  for k,v in pairs:
   need(k not in result,"unique JSON keys");result[k]=v
  return result
 def reject(token):raise ValueError("nonfinite JSON "+token)
 return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
def read(path,maximum,pin=None,retain=True):
 global read_bytes
 guard();path=Path(path);need(path.resolve(strict=True)==path,"fixed physical input")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=maximum,"bounded ordinary input")
  parts=[];n=0
  while n<=s.st_size:
   guard();p=os.read(fd,min(65536,s.st_size+1-n))
   if not p:break
   n+=len(p);parts.append(p);read_bytes+=len(p);need(read_bytes<=8388608,"aggregate retained read bound")
  raw=b"".join(parts);need(n==s.st_size and full(s)==full(os.fstat(fd))==full(path.lstat()),"whole stable NOATIME read")
  if pin is not None:need(pin["path"]==str(path) and pin["bytes"]==n and pin["sha256"]==sha(raw),"exact original declared artifact")
  row={"path":str(path),"bytes":n,"sha256":sha(raw),"gitBlob":git(raw),"metadata":full(s)}
  if retain:
   need(path.is_relative_to(ROOT) and len(records)<12 and str(path) not in bodies,"closed retained artifact set")
   records.append(row);bodies[str(path)]=raw
  return raw,row
 finally:os.close(fd)
def disk():
 guard();v=os.statvfs("/");free=v.f_bavail*v.f_frsize
 need(free>=1073741824+4194304,"metadata live floor plus separate retention reserve")
 return free
def write_new(path,raw):
 guard();disk();need(path.parent==RETENTION and len(raw)<=4194304,"bounded owned retention output")
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600);created.append(str(path))
 try:
  view=memoryview(raw)
  while view:
   guard();n=os.write(fd,view);need(n>0,"retention write progress");view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)
def closed(row):
 return row.get("exitCode")==0 and row.get("processGroupAbsent") is True and row.get("forcedCleanup") is False and row.get("signals")==[] and row.get("cleanupErrors")==[] and row.get("stopReason") is None and not row.get("originalError") and not row.get("retentionError")
def metadata_objects(raw,maximum):
 text=raw.decode("utf-8");decoder=json.JSONDecoder();position=0;rows=[]
 while position<len(text):
  guard()
  while position<len(text) and text[position].isspace():position+=1
  if position==len(text):break
  row,position=decoder.raw_decode(text,position)
  need(type(row) is dict and len(rows)<maximum and not row.get("Error") and not row.get("DepsErrors") and not row.get("Incomplete"),"bounded complete package record")
  rows.append(row)
 return rows
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,20)
result={"schema":"pinkha-sdk787-original-artifact-retention-v1","status":"FAIL_RETAINED_METADATA_QUALIFICATION","created":created,"producerInvocations":0,"compilerInvocations":0,"testMethodsExecuted":0,"children":0}
try:
 need(sys.flags.optimize==0 and os.geteuid()==0 and os.uname().nodename=="torah-social","exact unoptimized Oracle reader")
 need(sha(ORIGINAL_JOB_RAW.encode())==ORIGINAL_JOB_SHA,"whole original job bytes")
 envelope=parse(ORIGINAL_JOB_RAW.encode());job=envelope["job"];stdout=parse(job["output"].encode())
 need(envelope["ok"] is True and job["id"]=="job_af24dc6d185b" and job["host"]=="host_299cf75f6b338ecd" and job["source"]=="script_run@host_299cf75f6b338ecd" and job["status"]=="succeeded" and type(job["exit_code"]) is int and job["exit_code"]==0 and job["output_truncated"] is False and job["error"] is None and job["timeout_s"]==180 and len(job["output"].splitlines())==1,"actual succeeded original nontruncated job")
 flags=("originalInputAuditQualified","stagedInputAuditQualified","controlInputAuditQualified","readonlyModuleViewQualified","externalInputAuditQualified","dependencyDescriptionsQualified")
 need(stdout["status"]=="PASS_GO_DEPENDENCY_METADATA_ONLY" and stdout["terminalReceiptQualified"] is True and stdout["namespaceCreated"] is True and stdout["errors"]==[] and all(stdout[k] is True for k in flags) and stdout["testMethodsExecuted"]==0 and stdout["output"]==str(ROOT),"actual final metadata-only outcome")
 need(owner(ROOT.parent.lstat())==PARENT_OWNER and ROOT.resolve(strict=True)==ROOT,"fixed original namespace parent")
 root_owner=owner(ROOT.lstat())
 need(root_owner[0]==2049 and root_owner[2:]==[16832,0,0],"actual private original namespace")
 raw,primary_row=read(ROOT/"result.json",393216,stdout["primary"]);primary=parse(raw)
 raw,terminal_row=read(ROOT/"terminal-candidate.json",32768,stdout["terminalCandidate"]);terminal=parse(raw)
 need(primary["status"]=="PROVISIONAL_NO_ACCEPTANCE" and primary["computedOutcome"]=="PASS_GO_DEPENDENCY_METADATA_ONLY" and primary["errors"]==[] and primary["namespaceOwnedIdentity"]==root_owner and all(primary[k] is True for k in flags),"original provisional primary and actual source audits")
 need(terminal["status"]=="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE" and terminal["terminalReceiptQualified"] is False and terminal["requiresExactSuccessfulControllerStdout"] is True and terminal["computedOutcome"]==stdout["status"] and terminal["primary"]["bytes"]==primary_row["bytes"] and terminal["primary"]["sha256"]==primary_row["sha256"] and terminal["primary"]["path"]==primary_row["path"],"terminal original primary join")
 need(stdout["controller"]==primary["controller"]==terminal["controller"]=={"bytes":42537,"sha256":"9cee9275495f0128365e42d5970b1d2d5173029c96fe4f7c9c168af0ea5ded3b"},"exact executing current controller")
 need(primary["parentMountNamespaceBefore"]==primary["parentMountNamespaceAfter"] and primary["moduleCacheBefore"]==[2049,529231,16877,0,0],"parent namespace and original module owner")
 packet_raw,packet_row=read(PREP/"source-packet.json",2097152,{"path":str(PREP/"source-packet.json"),"bytes":1035015,"sha256":"f613d75b1da9c6131392c7b6654b0f9ede2cb196c55ec776f738cfb037a9ca9d"},False)
 packet=parse(packet_raw)
 need(stdout["sourcePacketSHA256"]==primary["sourcePacketSHA256"]==sha(packet_raw),"whole current packet input")
 raw,audit_row=read(ROOT/"source-inputs-before.json",2097152,primary["sourceInputBefore"]);audit=parse(raw)
 need(len(audit["originals"])==753 and len(audit["staged"])==787 and len(packet["originals"])==753,"original753 and staged787 exact counts")
 originals={x["path"]:x for x in audit["originals"]}
 need(len(originals)==753,"unique original inputs")
 for row in packet["originals"]:
  observed=originals.get(row["path"]);need(observed is not None and observed["bytes"]==row["bytes"] and observed["sha256"]==row["sha256"] and len(observed["identity"])==10,"every original source pin")
 expected={x["relativePath"]:{"bytes":x["bytes"],"sha256":x["sha256"]} for x in packet["originals"] if "relativePath" in x}
 for row in packet["sourceComposition"]["actions"]:expected[row["path"]]={"bytes":row["after"]["bytes"],"sha256":row["after"]["sha256"]}
 staged={x["path"]:x for x in audit["staged"]}
 need(len(expected)==len(staged)==787 and sum(x["bytes"] for x in expected.values())==7223830 and set(staged)=={str(ROOT/"candidate"/x) for x in expected},"whole current SDK787 source membership")
 for relative,pin in expected.items():
  observed=staged[str(ROOT/"candidate"/relative)];need(observed["bytes"]==pin["bytes"] and observed["sha256"]==pin["sha256"] and len(observed["identity"])==10,"every staged source pin")
 need({k:audit["externalReadonlyInputs"][0][k] for k in ("path","bytes","sha256")}=={k:packet_row[k] for k in ("path","bytes","sha256")},"external packet audit source")
 need(audit["selectedParents"]==packet["selection"]["parents"] and len(audit["selectedParents"])==14 and audit["allOtherSDKTestsUnselected"] is True and audit["compilationOrTestAcceptance"] is False,"future-only14+8 selection")
 raw,summary_row=read(ROOT/"dependency-summary.json",1048576);summary=parse(raw)
 need(summary==primary["dependencySummary"],"complete retained dependency summary")
 packages=[]
 need(len(primary["commands"])==len(stdout["commands"])==2 and primary["commands"]==stdout["commands"] and all(closed(x) for x in stdout["commands"]),"two actual normal group closures")
 for index,query in enumerate(packet["queryPlan"]):
  phase=query["name"];command=stdout["commands"][index];directory=ROOT/"commands"/("go-list-"+phase)
  raw,_=read(directory/"started.json",16384);began=parse(raw)
  raw,_=read(directory/"result.json",16384);ended=parse(raw)
  need(ended==command and began["pid"]==command["pid"]==command["pgid"] and began["argv"]==command["argv"]==["/usr/bin/python3",str(ROOT/"module_cache_readonly.py"),str(ROOT),phase] and began["cwd"]==command["cwd"]==str(ROOT/"candidate"),"exact original started/result command lineage")
  log_pin=stdout["rawLogs"][index];need(log_pin["query"]==phase,"ordered original query logs")
  raw,_=read(directory/"original.log",8388608,log_pin);rows=metadata_objects(raw,64)
  need(len(rows)==log_pin["packageRecords"] and sha(raw)==command["logSHA256"],"complete actual query record/log count")
  packages.extend(rows)
  mount_pin=stdout["moduleViewReceipts"][phase];raw,_=read(ROOT/("module-cache-view-"+phase+"-receipt.json"),16384,mount_pin);mount=parse(raw)
  need(mount["status"]=="READY_READONLY_MODULE_VIEW_NOT_GO_EXECUTION" and mount["goExecutionClaim"] is False and mount["argv"]==[packet["goRoot"]+"/bin/go"]+query["argv"] and mount["originalNamespace"]==primary["parentMountNamespaceBefore"] and mount["isolatedNamespace"]!=mount["originalNamespace"] and mount["sourceBefore"]==mount["sourceAfter"] and mount["sourceExpectedIdentity"]==primary["moduleCacheBefore"],"actual original read-only module receipt")
  need(set(mount["requiredMountOptions"])=={"ro","nosuid","nodev","noexec","noatime"} and mount["viewSTReadonly"] is True and mount["sourceViewIdentityEqual"] is True and mount["noChildBeforeExec"] is True and mount["noCleanupOrDeletion"] is True,"positive narrow mount boundary")
 need(len(packages)==14 and summary["freshPackageRecords"]==14 and summary["retainedPackageRecords"]==594 and summary["externalDependencyBytesQualified"] is False and summary["compilerToolClosureQualified"] is False,"actual14 refreshed descriptions only")
 by_name={r["ImportPath"]:r for r in packages};need(len(by_name)==14 and sorted(by_name)==summary["freshImportIdentities"],"complete fresh exact identity set")
 for target in packet["targetPackages"]:
  name=target["importPath"];row=by_name[name]
  names=[x for key in ("GoFiles","TestGoFiles","XTestGoFiles","IgnoredGoFiles") for x in row.get(key,[])]
  wanted={Path(path).name for path in expected if str(Path(path).parent)==target["relative"] and path.endswith(".go")}
  need(row["Dir"]==str(ROOT/"candidate"/target["relative"]) and len(names)==len(set(names)) and set(names)==wanted and not row.get("CgoFiles") and not row.get("InvalidGoFiles"),"fresh target complete actual Go membership")
 retained_pin=packet["retainedMetadata"]["physicalLog"]
 retained_raw,_=read(retained_pin["path"],8388608,retained_pin,False)
 retained=metadata_objects(retained_raw,594)
 need(len(retained)==594,"actual original594 retained records")
 previous={r["ImportPath"]:r for r in retained};need(len(previous)==594,"unique retained import identities")
 union=dict(previous);union.update(by_name)
 pending=list(by_name);queued=set(by_name);seen=set();edges=0;reused=[];cgo=[]
 changed={str(Path(p).parent) for p in packet["sourceComposition"]["changedSince767"] if p.endswith(".go")}
 old_sdk=packet["retainedMetadata"]["oldRoot"]+"/candidate/"
 while pending:
  guard();name=pending.pop()
  if name in seen:continue
  need(name in union and len(seen)<1024,"complete bounded graph identity");seen.add(name);r=union[name]
  if name not in by_name:
   directory=r.get("Dir","")
   need(not (directory.startswith(old_sdk) and directory[len(old_sdk):] in changed),"changed SDK dependency must have fresh description")
   canonical=(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode()
   reused.append({"importPath":name,"canonicalDescriptionSHA256":sha(canonical)})
  if r.get("CgoFiles"):cgo.append(name)
  mapping=r.get("ImportMap",{});need(type(mapping) is dict and len(mapping)<=4096,"finite import map")
  dependencies=r.get("Imports",[])+r.get("Deps",[])
  need(type(dependencies) is list and len(dependencies)<=8192 and all(type(x) is str for x in dependencies),"finite import/dependency lists")
  edges+=len(dependencies);need(edges<=131072,"bounded actual dependency edges")
  for dependency in dependencies:
   resolved=mapping.get(dependency,dependency)
   if resolved=="C":
    need(bool(r.get("CgoFiles")),"C import requires actual declared Cgo files");continue
   need(resolved in union,"unresolved actual dependency identity")
   if resolved not in queued:
    need(len(queued)<1024,"bounded dependency worklist");queued.add(resolved);pending.append(resolved)
 need(sorted(reused,key=lambda x:x["importPath"])==summary["reusedDescriptions"] and len(seen)==summary["reachablePackageCount"] and len(reused)==summary["reusedDescriptionCount"] and sorted(cgo)==summary["packagesWithCgo"],"independent complete fresh+retained reachable description closure")
 module_keys={(union[name]["Module"].get("Path"),union[name]["Module"].get("Version")) for name in seen if union[name].get("Module")}
 need(module_keys=={(m.get("Path"),m.get("Version")) for m in summary["reachableModules"]},"complete reachable module identity set")
 need(union["github.com/klauspost/compress/s2"]["Module"]["Version"]=="v1.20.3","exact retained S2 module version")
 need(len(records)==12 and sum(x["bytes"] for x in records)<=4194304,"finite exact retained artifact packet")
 for row in records:need(full(Path(row["path"]).lstat())==row["metadata"],"all captured original full11 metadata still exact")
 need(owner(ROOT.lstat())==root_owner and owner(ROOT.parent.lstat())==PARENT_OWNER,"original namespace owner preserved")
 r=stdout["resourcesAfterFinalReceipts"];n=stdout["namespaceAfterFinalReceipts"]
 need(r["rootFreeBytes"]>=1073741824 and r["MemAvailableBytes"]>=1073741824 and n["allocatedBytes"]<=67108864 and n["entries"]<=4096 and stdout["statistics"]["maximumSampledGroupRSSBytes"]<=536870912,"actual original unchanged finite resource gates")
 qualification={"schema":"pinkha-sdk787-original-metadata-qualification-v1","status":"PASS_ORIGINAL_METADATA_ONLY","originalJob":"job_af24dc6d185b","jobSeconds":job["duration_s"],"currentController":stdout["controller"],"sourcePacketSHA256":sha(packet_raw),"originalInputs":753,"stagedInputs":787,"stagedBytes":7223830,"controlInputs":7,"externalInputs":2,"freshPackageRecords":14,"retainedPackageRecords":594,"reachablePackageCount":summary["reachablePackageCount"],"reusedDescriptionCount":summary["reusedDescriptionCount"],"reachableModuleCount":len(summary["reachableModules"]),"commands":2,"commandsNormallyClosed":True,"acceptedTestsReplayed":False,"testMethodsExecuted":0,"dependencyBytesQualified":False,"compilerToolClosureQualified":False,"resourceObservations":r,"namespaceObservations":n,"statistics":stdout["statistics"],"futureSelectedParents":14,"futureSelectedChildren":8,"nativeSwiftAppleProjectionActivationAcceptance":False,"originalsPreserved":True,"independentChecks":checks}
 bundle={"schema":"pinkha-sdk787-whole-original-artifact-bundle-v1","qualification":qualification,"files":[{**row,"relativePath":str(Path(row["path"]).relative_to(ROOT)),"body":bodies[row["path"]].decode("utf-8")} for row in records]}
 bundle_raw=(json.dumps(bundle,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")
 need(len(bundle_raw)<=4194304,"finite whole original bundle")
 packed=zlib.compress(bundle_raw,9);need(len(packed)<=1048576,"finite lossless compressed bundle")
 need(zlib.decompress(packed)==bundle_raw,"exact in-memory lossless transport roundtrip")
 disk();need(not os.path.lexists(RETENTION) and RETENTION.parent==ROOT.parent and owner(ROOT.parent.lstat())==PARENT_OWNER,"fresh separate retention namespace")
 os.mkdir(RETENTION,0o700);created.append(str(RETENTION));retention_owner=owner(RETENTION.lstat())
 write_new(RETENTION/"originals.json.zlib",packed)
 bundle_pin={"path":str(RETENTION/"originals.json.zlib"),"bytes":len(packed),"sha256":sha(packed)}
 actual,bundle_row=read(RETENTION/"originals.json.zlib",1048576,bundle_pin,False);need(actual==packed,"whole retained compressed readback")
 manifest={"schema":"pinkha-sdk787-retained-original-manifest-v1","originalRoot":str(ROOT),"originalRootOwner":root_owner,"retentionRootOwner":retention_owner,"originalJobSHA256":ORIGINAL_JOB_SHA,"bundle":bundle_row,"uncompressedBytes":len(bundle_raw),"uncompressedSHA256":sha(bundle_raw),"files":records,"qualification":qualification}
 manifest_raw=(json.dumps(manifest,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
 write_new(RETENTION/"manifest.json",manifest_raw)
 fd=os.open(RETENTION,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:os.fsync(fd)
 finally:os.close(fd)
 need(sorted(os.listdir(RETENTION))==["manifest.json","originals.json.zlib"] and owner(RETENTION.lstat())==retention_owner,"exact separate owned retention membership")
 for row in records:need(full(Path(row["path"]).lstat())==row["metadata"],"original metadata remains exact after retention")
 need(sum(p.lstat().st_blocks*512 for p in [RETENTION,RETENTION/"manifest.json",RETENTION/"originals.json.zlib"])<=4194304,"whole separate retention allocation cap")
 chunk=packed[:32768]
 result.update(status="PASS_ORIGINAL_METADATA_CAPTURE_ONLY",qualification=qualification,bundle=bundle_row,uncompressedBytes=len(bundle_raw),uncompressedSHA256=sha(bundle_raw),manifest={"path":str(RETENTION/"manifest.json"),"bytes":len(manifest_raw),"sha256":sha(manifest_raw),"gitBlob":git(manifest_raw)},artifactCount=len(records),artifactBytes=sum(x["bytes"] for x in records),retentionRootOwner=retention_owner,chunk={"offset":0,"bytes":len(chunk),"sha256":sha(chunk),"base64":base64.b64encode(chunk).decode("ascii")},rootFreeAfter=disk())
except BaseException as exc:
 result.update(errorType=type(exc).__name__,error=str(exc),partialOutputsPreserved=True)
result.update(seconds=time.monotonic()-START,checks=checks,readBytes=read_bytes)
guard();encoded=json.dumps(result,sort_keys=True);need(len(encoded.encode())<=65536,"bounded complete transport stdout")
print(encoded,flush=True);signal.setitimer(signal.ITIMER_REAL,0)
if result["status"]!="PASS_ORIGINAL_METADATA_CAPTURE_ONLY":raise SystemExit(1)
