#!/usr/bin/env python3
"""Run the one native fragment-URL diagnostic after an explicit resource budget."""
import argparse, datetime, hashlib, json, os, pathlib, re, resource, shutil, signal, subprocess, sys
p=argparse.ArgumentParser()
p.add_argument("--output", required=True)
p.add_argument("--developer-dir", required=True)
p.add_argument("--disk-reserve-bytes", type=int, required=True)
p.add_argument("--memory-reserve-bytes", type=int, required=True)
p.add_argument("--process-reserve", type=int, required=True)
a=p.parse_args()
out=pathlib.Path(a.output).resolve()
assert not out.exists(), "Retain every previous phase"
out.mkdir(parents=True)
source=pathlib.Path(__file__).with_name("NativeOutlineURLProbe.swift")
env=dict(os.environ, DEVELOPER_DIR=a.developer_dir)
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(argv, timeout=15):
    r=subprocess.run(argv, capture_output=True, text=True, env=env, timeout=timeout)
    return {"argv":argv, "exit":r.returncode, "stdout":r.stdout, "stderr":r.stderr}
def save(name, value):
    (out/name).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
ps=read(["/bin/ps","-axo","uid=,pid=,comm=,args="])
memory=read(["/usr/bin/memory_pressure","-Q"])
hardware=read(["/usr/sbin/sysctl","-n","hw.memsize"])
percent=int(re.search(r"System-wide memory free percentage:\s*(\d+)%",memory["stdout"]).group(1))
available=int(hardware["stdout"].strip())*percent//100
uid_count=sum(x.split() and x.split()[0]==str(os.getuid()) for x in ps["stdout"].splitlines())
limit=resource.getrlimit(resource.RLIMIT_NPROC)[0]
free=shutil.disk_usage(out).free
input_hash=digest(source)
admission={"UTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"host":os.uname().nodename,
 "sourceSHA256":input_hash,"freeDiskBytes":free,"memoryAvailableEstimate":available,
 "uidProcesses":uid_count,"uidLimit":limit,"resources":{"diskReserve":a.disk_reserve_bytes,
 "memoryReserve":a.memory_reserve_bytes,"processReserve":a.process_reserve},
 "ps":ps,"memory":memory,"hardware":hardware,"nativeStarted":False}
save("admission.json",admission)
if ps["exit"] or memory["exit"] or hardware["exit"] or free<a.disk_reserve_bytes or available<a.memory_reserve_bytes or (limit>0 and uid_count+a.process_reserve>limit):
    print("NO_DISPATCH: concrete resource budget does not fit")
    sys.exit(2)
toolchain={name:read(argv) for name,argv in {
 "xcode":["/usr/bin/xcodebuild","-version"],
 "swift":["/usr/bin/xcrun","swiftc","--version"],
 "sdk":["/usr/bin/xcrun","--sdk","macosx","--show-sdk-path"]}.items()}
save("toolchain.json",toolchain)
assert all(x["exit"]==0 for x in toolchain.values())
sdk=toolchain["sdk"]["stdout"].strip()
headers={}
for name in ["CGPDFContext.h","CGPDFDocument.h"]:
    path=pathlib.Path(sdk)/"System/Library/Frameworks/CoreGraphics.framework/Versions/A/Headers"/name
    headers[name]={"path":str(path),"sha256":digest(path)}
    shutil.copy2(path,out/name)
save("headers.json",headers)
shutil.copy2(source,out/source.name)
cache=out/"module-cache"
cache.mkdir()
binary=out/"NativeOutlineURLProbe"
def execute(argv, name, timeout):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (out/(name+".log")).open("wb") as log:
        child=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        save(name+"-process.json",{"pid":child.pid,"startedUTC":start,"argv":argv})
        admission["nativeStarted"]=True
        save("admission.json",admission)
        try: code=child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid,signal.SIGTERM)
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
            code=124
    return {"argv":argv,"exit":code,"startedUTC":start,
      "endedUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "logSHA256":digest(out/(name+".log"))}
compile=execute(["/usr/bin/xcrun","swiftc","-j","1","-g","-sdk",sdk,
 "-module-cache-path",str(cache),str(source),"-o",str(binary)],"compile",120)
save("compile.json",compile)
runtime=None
if compile["exit"]==0:
    save("binary.json",{"sha256":digest(binary),"bytes":binary.stat().st_size})
    runtime=execute([str(binary),str(out/"artifacts")],"native",30)
    save("native.json",runtime)
assert digest(source)==input_hash, "Input changed during native operation"
save("result-envelope.json",{"compile":compile,"runtime":runtime,"sourceUnchanged":True,
 "diagnosticOnly":True,"productAcceptance":False})
print(json.dumps({"compileExit":compile["exit"],"nativeExit":runtime and runtime["exit"],"sourceSHA256":input_hash}))
sys.exit(compile["exit"] or (runtime and runtime["exit"]) or 0)
