import pathlib,subprocess,hashlib,json,os,datetime,shutil,sys
src=pathlib.Path("/Users/m1/builds/pinkha-final02-current-20261203/source")
own=pathlib.Path("/Users/m1/builds/pinkha-final02-original-renderer-23d3abb4-20261204")
derived=src/"PinkhaAnyOriginalEditorFinal02Rich23d3.xcodeproj"
expected="0ef04123d753fa1beab0931182d427620bb56e2a"
def git(args):
 r=subprocess.run(["git","-C",str(src)]+args,capture_output=True,text=True,timeout=15)
 if r.returncode:raise RuntimeError("git read failed: "+r.stderr[:500])
 return r.stdout
if git(["rev-parse","HEAD"]).strip()!=expected:raise RuntimeError("source head changed")
if git(["status","--porcelain","--untracked-files=no"]):raise RuntimeError("tracked source is not clean")
if own.exists() or derived.exists():raise RuntimeError("owned preparation path already exists")
guide=git(["ls-files","*PROJECT_AGENT_GUIDANCE.md"]).splitlines()
if guide:raise RuntimeError("unexpected unread project guidance")
binary=src/"Dependencies/ManagedCompleteMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib"
if not binary.is_file():raise RuntimeError("original exact rich native artifact missing")
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for block in iter(lambda:f.read(1048576),b""):h.update(block)
 return h.hexdigest()
binarySHA=sha(binary)
if binarySHA!="a0b9689630767a423397ad89115d95882223e62a6e77c25f8485ebf6457ef883":raise RuntimeError("exact7fa native binary mismatch")
protected=[
"Anytype.xcodeproj/project.pbxproj",
"Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved",
"Modules/PinkhaAnyUI/Package.resolved",
"Dependencies/Hanlin/Package.swift",
"Dependencies/Hanlin/.hanlin-sdk/installation.json",
"Tools/Hanlin/application-source.json",
"Tools/ManagedDocuments/OriginalRenderer/generate_framework_project.py",
"AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteNativeEditorTests.swift",
"AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteEditorTests.swift",
"AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteVectorCorpus.swift"]
def identities():
 return [{"path":p,"bytes":(src/p).stat().st_size,"sha256":sha(src/p)} for p in protected]
before=identities()
expectedLocks={"Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved":"3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9","Modules/PinkhaAnyUI/Package.resolved":"c0523ad4d743cd773e6042c967aae8e0fee27a8952e644e84cca22fc7b981d2e"}
for p,h in expectedLocks.items():
 if sha(src/p)!=h:raise RuntimeError("protected lock mismatch "+p)
own.mkdir();e=own/"evidence";e.mkdir()
argv=["/opt/homebrew/bin/python3.12",str(src/"Tools/ManagedDocuments/OriginalRenderer/generate_framework_project.py"),"--repo",str(src),"--source-commit",expected,"--project-name","PinkhaAnyOriginalEditorFinal02Rich23d3"]
for p in protected[-3:]:argv+=["--test-source",p]
env=os.environ.copy();env["DEVELOPER_DIR"]="/Applications/Xcode_27.2.app/Contents/Developer"
env["PINKHA_ANY_NATIVE_ARTIFACT"]="verified-unified-managed-complete-rich-v1"
env["PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE"]="1"
env["PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE"]="1"
if env.get("PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE") not in (None,"","0"):raise RuntimeError("incompatible structural fixture option inherited")
record={"schema":"pinkha-final02-canonical-renderer-preparation-v1","sourceCommit":expected,"sourceTree":git(["rev-parse","HEAD^{tree}"]).strip(),"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"environment":{"DEVELOPER_DIR":env["DEVELOPER_DIR"],"PINKHA_ANY_NATIVE_ARTIFACT":env["PINKHA_ANY_NATIVE_ARTIFACT"],"PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE":"1","PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE":"1","fabricatedCIIdentity":False},"before":before,"nativeBinary":{"path":str(binary),"bytes":binary.stat().st_size,"sha256":binarySHA,"inode":binary.stat().st_ino},"freeBytesBefore":shutil.disk_usage(src).free,"status":"RUNNING_ORIGINAL_GENERATOR","compilerInvocations":0,"nativeProducerInvocations":0,"testInvocations":0,"trackedStatusBefore":"","generatedSubtreeWasAbsent":True}
(e/"preparation-r1.json").write_text(json.dumps(record,indent=2)+"\n")
with (e/"generator-r1.stdout.log").open("xb") as out,(e/"generator-r1.stderr.log").open("xb") as err:
 try:r=subprocess.run(argv,cwd=src,env=env,stdout=out,stderr=err,timeout=90);code=r.returncode
 except subprocess.TimeoutExpired:code=124
record["exitCode"]=code;record["finishedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
record["after"]=identities();record["protectedInputsUnchanged"]=record["after"]==before
record["trackedStatusAfter"]=git(["status","--porcelain","--untracked-files=no"])
record["ownedGeneratedStatus"]=git(["status","--porcelain","--untracked-files=all","--",derived.name])
record["generatedFiles"]=[{"path":str(p.relative_to(src)),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(derived.rglob("*")) if p.is_file()] if derived.exists() else []
record["freeBytesAfter"]=shutil.disk_usage(src).free
record["status"]="PREPARED_NOT_BUILT" if code==0 and record["protectedInputsUnchanged"] and not record["trackedStatusAfter"] else "FAILED"
if (derived/"pro02-input.json").exists():
 m=json.loads((derived/"pro02-input.json").read_text())
 record["generatedManifest"]={k:m.get(k) for k in ["schema","sourceCommit","sourceCommitVerifiedAgainstGitHEAD","trackedWorktreeClean","module","testSources","requiredEnvironment","selectedNativeProfile","originalApplicationEntryIncluded","sourceBuildAccepted","originalRendererUIAccepted"]}
(e/"preparation-r1.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps({"receipt":str(e/"preparation-r1.json"),"receiptSHA256":sha(e/"preparation-r1.json"),"status":record["status"],"exitCode":code,"generatedFiles":record["generatedFiles"],"protectedInputsUnchanged":record["protectedInputsUnchanged"],"trackedStatusAfter":record["trackedStatusAfter"],"freeBytesAfter":record["freeBytesAfter"],"stdout":(e/"generator-r1.stdout.log").read_text()[-1600:],"stderr":(e/"generator-r1.stderr.log").read_text()[-1600:]}))
sys.exit(0 if record["status"]=="PREPARED_NOT_BUILT" else 1)
