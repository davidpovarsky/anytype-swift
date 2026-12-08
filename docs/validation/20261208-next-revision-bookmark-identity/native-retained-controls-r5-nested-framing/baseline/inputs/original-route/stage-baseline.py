import pathlib,subprocess,json,base64,hashlib,datetime,shlex
mirror="/mnt/development/projects/git-mirrors/anytype-swift.git";root=pathlib.Path("/mnt/development/projects/agent-workspaces/pinkha-completion-revision-bytes-20261204");branch="codex/pinkha-completion-revision-bytes-20261204"
def git(*a):return subprocess.run(["git","-c","safe.directory="+mirror,"--git-dir="+mirror,*a],capture_output=True,check=True).stdout
head=git("ls-remote","origin","refs/heads/codex/chatgpt-wave15-final-20261125").decode().split()[0];git("fetch","--no-tags","origin",head)
assert not root.exists();assert not git("branch","--list",branch).strip();git("worktree","add","-b",branch,str(root),head)
source="Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift"
protocol="Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchMetadataStore.swift"
test="Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift"
expected={source:"f7a0d934d0ee099c9eaaf021fa50f792bf52901c",protocol:"a4b6578643c063e13aa66a37c8d8fd97467bc6e5",test:"219732b01dc968b8ed2b83011f4dbc08a548db90"}
files=[]
def add(target,data,**meta):files.append(dict(target=target,base64=base64.b64encode(data).decode(),sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),**meta))
for path,blob in expected.items():
 assert git("rev-parse",head+":"+path).decode().strip()==blob,path
 data=git("show",head+":"+path)
 if path==test:
  original=data.decode();assert payload["test"].startswith(original.split("    private struct MetadataBudgetFixture")[0]);data=payload["test"].encode()
 if path in [source,test]:
  dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 target=path.removeprefix("Modules/PinkhaKit/")
 add(target,data,repository="davidpovarsky/anytype-swift",sourcePath=path,sourceCommit=head,originalBlob=blob,scopedTestChanged=path==test)
add("Package.swift",payload["package"].encode(),source="focused original component admission only")
add("run-baseline.py",payload["runner"].encode(),source="scoped baseline runner")
evidence=root/"docs/acceptance/pinkha-completion-revision-bytes-20261204";evidence.mkdir(parents=True)
(evidence/"Package.swift").write_text(payload["package"]);(evidence/"run-baseline.py").write_text(payload["runner"])
(evidence/"ownership-preflight.json").write_text(json.dumps({"google":payload["googlePreflight"],"mac":payload["macPreflight"],"asana":payload["asana"],"siblingRelease":"Engine sibling explicitly released complete bookmark source/test after integrated a97e capacity fix; current scope Research only."},ensure_ascii=False,indent=2)+"\n")
manifest={"base":head,"baseTree":git("rev-parse",head+"^{tree}").decode().strip(),"branch":branch,"task":payload["taskID"],"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"files":files}
print(json.dumps({"googleWorktree":str(root),"branch":branch,"base":head,"originalBlobs":expected}))
r=subprocess.run(["sudo","-n","/usr/bin/python3","/opt/project-heartbeat/heartbeat.py","--project","Anytype / Pinkha","--run","chat-a80d3335dc584e8cb2d96d573fec647f","--state","working","--stage","Original revision UTF8 comparison red baseline; depth acceptance published unchanged","--evidence","Task1221157205901761 exact f7a0/219 files clean06:20 + Mac06:21; sibling handoff. Two new original comparison methods; metadata/restore/UI untouched. Depth982919 onePASS no defect. Root PDF cache excluded.","--conversation-id","conv-f3d749a0fdc446039333e82411318dfe","--conversation-title","PINKHA-COMPLETION-PRO — remaining implementation","--agent-id","pinkha-completion-export-authoring","--agent-kind","chatgpt"],capture_output=True,text=True,check=True)
print(r.stdout)
r=subprocess.run(["ssh","-T","-oBatchMode=yes","-oStrictHostKeyChecking=yes","scaleway-mac-2","python3 -c "+shlex.quote("import pathlib,json,sys,base64,hashlib,datetime,subprocess,shutil\np=json.load(sys.stdin);root=pathlib.Path(\"/Users/m1/builds/pinkha-completion-revision-bytes-f3d749a0\")\nassert not root.exists(),\"Inspect prior own job before any retry\"\nps=subprocess.run([\"ps\",\"-axo\",\"pid,ppid,etime,rss,command\"],capture_output=True,text=True).stdout.splitlines()\njobs=[x[:700] for x in ps if any(t in x for t in [\"swift-test\",\"swift-frontend\",\"xcodebuild\",\"PinkhaKitPackageTests.xctest\"]) and \"python3 -c\" not in x]\nassert shutil.disk_usage(\"/Users/m1/builds\").free>8*1024**3\nroot.mkdir()\nfor f in p[\"files\"]:\n data=base64.b64decode(f[\"base64\"]);assert hashlib.sha256(data).hexdigest()==f[\"sha256\"];path=root/f[\"target\"];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)\nmanifest={k:v for k,v in p.items() if k!=\"files\"};manifest[\"files\"]=[{k:v for k,v in f.items() if k!=\"base64\"} for f in p[\"files\"]];manifest[\"preflight\"]={\"atUTC\":datetime.datetime.now(datetime.timezone.utc).isoformat(),\"jobs\":jobs,\"freeBytes\":shutil.disk_usage(root).free}\n(root/\"baseline-inputs.json\").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+\"\\n\")\n(root/\"baseline-launch.lock\").mkdir()\nwith (root/\"baseline-runner.log\").open(\"wb\") as log:\n process=subprocess.Popen([\"/usr/bin/python3\",str(root/\"run-baseline.py\")],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,cwd=root)\n(root/\"baseline-launch.json\").write_text(json.dumps({\"pid\":process.pid,\"atUTC\":datetime.datetime.now(datetime.timezone.utc).isoformat()}))\nprint(json.dumps({\"nativePID\":process.pid,\"root\":str(root),\"base\":p[\"base\"],\"files\":len(p[\"files\"]),\"nativePreflight\":manifest[\"preflight\"]},ensure_ascii=False))")],input=json.dumps(manifest),capture_output=True,text=True,timeout=30)
print(r.stdout);print(r.stderr);raise SystemExit(r.returncode)