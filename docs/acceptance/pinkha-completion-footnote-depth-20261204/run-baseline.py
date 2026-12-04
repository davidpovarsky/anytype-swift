import pathlib, subprocess, json, datetime, os, hashlib, time, signal
root=pathlib.Path("/Users/m1/builds/pinkha-completion-footnote-depth-f3d749a0")
env=os.environ.copy()
env["DEVELOPER_DIR"]="/Applications/Xcode_27.2.app/Contents/Developer"
env["SWIFTPM_MODULECACHE_OVERRIDE"]=str(root/".module-cache")
env["CLANG_MODULE_CACHE_PATH"]=str(root/".clang-module-cache")
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=json.loads((root/"baseline-inputs.json").read_text())
def current(): return {p["target"]:digest(root/p["target"]) for p in inputs["files"]}
before=current()
versions={name:subprocess.run(args,env=env,capture_output=True,text=True).stdout for name,args in [("xcode",["/usr/bin/xcodebuild","-version"]),("swift",["/usr/bin/xcrun","swift","--version"])]}
receipt={"startedUTC":utc(),"versions":versions,"DEVELOPER_DIR":env["DEVELOPER_DIR"],"sourceBase":inputs["base"],"depth":4096,"nativeBlocks":4097,"testTimeoutSeconds":45,"testRSSLimitBytes":768*1024*1024,"stackLimitChanged":False,"inputManifestSHA256":digest(root/"baseline-inputs.json")}
build=["/usr/bin/xcrun","swift","build","--build-tests","--package-path",str(root),"--scratch-path",str(root/".build"),"--jobs","2"]
receipt["buildCommand"]=build
with (root/"baseline-build.log").open("wb") as log:
    result=subprocess.run(build,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=180)
receipt["buildExitCode"]=result.returncode
receipt["buildLogSHA256"]=digest(root/"baseline-build.log")
if result.returncode==0:
    cmd=["/usr/bin/xcrun","swift","test","--skip-build","--package-path",str(root),"--scratch-path",str(root/".build"),"--filter","PinkhaFootnoteDisplayV1Tests/testProjectionPreservesDeepBodyTreeWithoutChangingNativeContent"]
    receipt["testCommand"]=cmd
    receipt["testStartedUTC"]=utc()
    with (root/"baseline.log").open("wb") as log:
        p=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        receipt["testPID"]=p.pid
        (root/"baseline-test-pid.json").write_text(json.dumps({"pid":p.pid,"atUTC":utc()}))
        started=time.monotonic(); peak=0; sampleCount=0; stopped=None
        while p.poll() is None:
            ps=subprocess.run(["ps","-axo","pid=,ppid=,rss="],capture_output=True,text=True).stdout.splitlines()
            rows=[]
            for line in ps:
                try: rows.append(tuple(map(int,line.split())))
                except ValueError: pass
            owned={p.pid}
            for unused in range(12):
                discovered={pid for pid,ppid,rss in rows if ppid in owned}
                if discovered.issubset(owned): break
                owned.update(discovered)
            total=sum(rss*1024 for pid,ppid,rss in rows if pid in owned)
            peak=max(peak,total);sampleCount+=1
            if total>768*1024*1024: stopped="owned test process tree exceeded 768 MiB RSS"
            elif time.monotonic()-started>45: stopped="owned test process exceeded 45 seconds"
            if stopped:
                os.killpg(p.pid,signal.SIGTERM)
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
                break
            time.sleep(0.05)
        receipt.update({"testExitCode":p.wait(),"testElapsedSeconds":time.monotonic()-started,"peakObservedOwnedRSSBytes":peak,"rssSamples":sampleCount,"monitorStoppedReason":stopped})
    receipt["testLogSHA256"]=digest(root/"baseline.log")
    receipt["testFinishedUTC"]=utc()
receipt["finishedUTC"]=utc()
receipt["inputsUnchanged"]=before==current()
(root/"baseline-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(receipt,ensure_ascii=False),flush=True)
