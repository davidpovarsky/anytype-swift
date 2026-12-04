import pathlib,subprocess,json,base64,hashlib,datetime,shlex
root=pathlib.Path("/mnt/development/projects/agent-workspaces/pinkha-completion-footnote-depth-20261204")
mirror="/mnt/development/projects/git-mirrors/anytype-swift.git"
core="/mnt/development/projects/git-mirrors/TorahInspectorKit.git"
def git(repo,*args): return subprocess.run(["git","-c","safe.directory="+repo,"--git-dir="+repo,*args],capture_output=True,check=True).stdout
base=subprocess.run(["git","-c","safe.directory="+str(root),"-C",str(root),"rev-parse","HEAD"],capture_output=True,text=True,check=True).stdout.strip()
assert base=="43adfbace9114b080439489523cbadf3d39510be"
files=[]
def add(target,data,**meta):
 files.append(dict(target=target,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),base64=base64.b64encode(data).decode(),**meta))
for path in payload["paths"]:
 data=git(mirror,"show",base+":"+path)
 add(path.removeprefix("Modules/PinkhaKit/"),data,repository="davidpovarsky/anytype-swift",sourcePath=path,sourceCommit=base,blob=git(mirror,"rev-parse",base+":"+path).decode().strip())
test="Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaFootnoteDisplayV1Tests.swift"
(root/test).write_text(payload["test"])
add("Tests/PinkhaKitTests/PinkhaFootnoteDisplayV1Tests.swift",payload["test"].encode(),repository="davidpovarsky/anytype-swift",sourcePath=test,sourceCommit="new scoped test on "+base,blob=subprocess.run(["git","-c","safe.directory="+str(root),"-C",str(root),"hash-object",test],capture_output=True,text=True,check=True).stdout.strip())
pin="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
for entry in payload["core"]:
 path=entry["path"].removeprefix("Upstream/");data=git(core,"show",pin+":"+path)
 assert hashlib.sha256(data).hexdigest()==entry["sha256"],path
 add(entry["path"],data,repository="davidpovarsky/TorahInspectorKit",sourcePath=path,sourceCommit=pin,blob=git(core,"rev-parse",pin+":"+path).decode().strip())
add("Package.swift",payload["package"].encode(),source="isolated component admission; no production manifest change")
add("run-baseline.py",payload["runner"].encode(),source="bounded own-process baseline monitor")
manifest={"base":base,"baseTree":git(mirror,"rev-parse",base+"^{tree}").decode().strip(),"files":files,"task":"1221156973080301","branch":"codex/pinkha-completion-footnote-depth-20261204","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat()}
evidence=root/"docs/acceptance/pinkha-completion-footnote-depth-20261204";evidence.mkdir(parents=True,exist_ok=True)
(evidence/"Package.swift").write_text(payload["package"])
(evidence/"run-baseline.py").write_text(payload["runner"])
(evidence/"ownership-preflight.json").write_text(json.dumps({"google":payload["googlePreflight"],"macRaw":payload["macPreflight"]},ensure_ascii=False,indent=2)+"\n")
r=subprocess.run(["ssh","-T","-oBatchMode=yes","-oStrictHostKeyChecking=yes","scaleway-mac-2","python3 -c "+shlex.quote("import pathlib,json,sys,base64,hashlib,subprocess,datetime,shutil,os\npayload=json.load(sys.stdin)\nroot=pathlib.Path(\"/Users/m1/builds/pinkha-completion-footnote-depth-f3d749a0\")\nassert not root.exists(),\"Existing own workspace: inspect job state; never relaunch blindly\"\nassert shutil.disk_usage(\"/Users/m1/builds\").free>8*1024**3\nps=subprocess.run([\"ps\",\"-axo\",\"pid,ppid,etime,rss,command\"],capture_output=True,text=True).stdout.splitlines()\njobs=[x for x in ps if any(t in x for t in [\"swift-frontend\",\"swift-test\",\"xcodebuild\",\"PinkhaKitPackageTests.xctest\"]) and \"python3 -c\" not in x]\nroot.mkdir()\nfor f in payload[\"files\"]:\n p=root/f[\"target\"];p.parent.mkdir(parents=True,exist_ok=True);data=base64.b64decode(f[\"base64\"]);assert hashlib.sha256(data).hexdigest()==f[\"sha256\"];p.write_bytes(data)\nmanifest={k:v for k,v in payload.items() if k!=\"files\"};manifest[\"files\"]=[{k:v for k,v in f.items() if k!=\"base64\"} for f in payload[\"files\"]];manifest[\"nativePreflight\"]={\"atUTC\":datetime.datetime.now(datetime.timezone.utc).isoformat(),\"jobs\":jobs,\"freeBytes\":shutil.disk_usage(root).free}\n(root/\"baseline-inputs.json\").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+\"\\n\")\n(root/\"baseline-launch.lock\").mkdir()\nwith (root/\"baseline-runner.log\").open(\"wb\") as log:\n p=subprocess.Popen([\"/usr/bin/python3\",str(root/\"run-baseline.py\")],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,cwd=root)\n(root/\"baseline-launch.json\").write_text(json.dumps({\"pid\":p.pid,\"atUTC\":datetime.datetime.now(datetime.timezone.utc).isoformat(),\"root\":str(root)}))\nprint(json.dumps({\"launchedPID\":p.pid,\"root\":str(root),\"files\":len(payload[\"files\"]),\"base\":payload[\"base\"],\"nativePreflight\":manifest[\"nativePreflight\"]},ensure_ascii=False))")],input=json.dumps(manifest),capture_output=True,text=True,timeout=30)
print(r.stdout);print(r.stderr);raise SystemExit(r.returncode)