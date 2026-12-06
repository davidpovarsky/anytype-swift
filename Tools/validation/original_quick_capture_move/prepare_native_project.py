#!/usr/bin/env python3
"""Make an explicitly named consumer test project over the original source and sealed SDK."""
import argparse,hashlib,json,os,pathlib,plistlib,re,subprocess
ap=argparse.ArgumentParser();ap.add_argument("--output",required=True);args=ap.parse_args()
repo=pathlib.Path(__file__).resolve().parents[3];out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=False)
sdkbase=pathlib.Path("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work");dist=sdkbase/"distribution"
def run(a):return subprocess.check_output(a,text=True,timeout=30).strip()
def sha_file(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
 return h.hexdigest()
(out/"generation-progress.json").write_text(json.dumps({"phase":"started","pid":os.getpid()}))
p=sdkbase/"external-consumer/OriginalEditorConsumer.xcodeproj/project.pbxproj"
obj=json.loads(run(["plutil","-convert","json","-o","-",str(p)]))["objects"]
original=next(v["buildSettings"] for v in obj.values() if v.get("isa")=="XCBuildConfiguration" and "SWIFT_INCLUDE_PATHS" in v.get("buildSettings",{}))
def expand(s):return s.replace("$(PROJECT_DIR)",str(sdkbase/"external-consumer"))
pending=["Services","ProtobufMessages","AnytypeCore"];closure={}
while pending:
 name=pending.pop()
 if name in closure:continue
 binary=dist/"Frameworks"/(name+".framework")/name
 deps=[]
 for line in run(["otool","-L",str(binary)]).splitlines()[1:]:
  m=re.match(r"@rpath/([^/]+)\.framework/\1$",line.strip().split(" (")[0])
  if m and m.group(1)!=name:deps.append(m.group(1))
 (out/"generation-progress.json").write_text(json.dumps({"phase":"hashing-original-framework","framework":name,"pid":os.getpid()}))
 closure[name]={"dependencies":deps,"binary_sha256":sha_file(binary)}
 pending+=deps
assert len(closure)==13
objects={}
def uid(name):return hashlib.sha256(("pinkha-original-quick-move/"+name).encode()).hexdigest()[:24].upper()
def add(name,isa,**kw):i=uid(name);assert i not in objects;objects[i]={"isa":isa,**kw};return i
project=uid("project");main=uid("main-group");products=uid("products");model=uid("model-target");tests=uid("test-target")
sources=[
 ("draft","Anytype/Sources/ServiceLayer/QuickCapture/QuickCaptureDraft.swift"),
 ("existing19","AnyTypeTests/Services/QuickCaptureDraftTests.swift"),
 ("preservation30","AnyTypeTests/Services/QuickCaptureMovePreservationTests.swift")]
refs={}
inputmap={}
for name,path in sources:
 full=repo/path;assert full.is_file()
 inputmap[path]={"sha256":hashlib.sha256(full.read_bytes()).hexdigest(),"bytes":full.stat().st_size}
 refs[name]=add("source-"+name,"PBXFileReference",lastKnownFileType="sourcecode.swift",name=full.name,path=str(full),sourceTree="<absolute>")
modelproduct=add("model-product","PBXFileReference",explicitFileType="wrapper.framework",includeInIndex="0",path="OriginalQuickCaptureMoveValidation.framework",sourceTree="BUILT_PRODUCTS_DIR")
testproduct=add("tests-product","PBXFileReference",explicitFileType="wrapper.cfbundle",includeInIndex="0",path="OriginalQuickCaptureMoveTests.xctest",sourceTree="BUILT_PRODUCTS_DIR")
sdkrefs=[]
for n in sorted(closure):
 sdkrefs.append(add("sdk-"+n,"PBXFileReference",lastKnownFileType="wrapper.framework",name=n+".framework",path=str(dist/"Frameworks"/(n+".framework")),sourceTree="<absolute>"))
def buildfile(label,ref):return add("build-"+label,"PBXBuildFile",fileRef=ref)
def phase(label,isa,files,**kw):return add("phase-"+label,isa,buildActionMask="2147483647",files=files,runOnlyForDeploymentPostprocessing="0",**kw)
modelsrc=phase("model-sources","PBXSourcesBuildPhase",[buildfile("draft",refs["draft"])])
testsrc=phase("test-sources","PBXSourcesBuildPhase",[buildfile("test19",refs["existing19"]),buildfile("test30",refs["preservation30"])])
modelframeworks=phase("model-frameworks","PBXFrameworksBuildPhase",[buildfile("model-link-"+str(i),r) for i,r in enumerate(sdkrefs)])
testframeworks=phase("test-frameworks","PBXFrameworksBuildPhase",[buildfile("test-link-model",modelproduct)]+[buildfile("test-link-"+str(i),r) for i,r in enumerate(sdkrefs)])
# Copy the original sealed frameworks unchanged; no RemoveHeaders/CodeSignOnCopy rewriting.
embed=phase("test-embed-original-frameworks","PBXCopyFilesBuildPhase",[buildfile("embed-model",modelproduct)]+[buildfile("embed-"+str(i),r) for i,r in enumerate(sdkrefs)],dstPath="",dstSubfolderSpec="10",name="Embed unchanged original framework closure")
base={
 "SDKROOT":"iphonesimulator","SUPPORTED_PLATFORMS":"iphonesimulator","IPHONEOS_DEPLOYMENT_TARGET":"27.0","ARCHS":"arm64","ONLY_ACTIVE_ARCH":"YES",
 "SWIFT_VERSION":"5.0","SWIFT_STRICT_CONCURRENCY":"complete","SWIFT_OBJC_INTEROP_MODE":"objcxx","CLANG_CXX_LANGUAGE_STANDARD":"gnu++20","CLANG_CXX_LIBRARY":"libc++",
 "SWIFT_OPTIMIZATION_LEVEL":"-Onone","ENABLE_TESTABILITY":"YES","CLANG_ENABLE_MODULES":"YES","GENERATE_INFOPLIST_FILE":"YES",
 "CODE_SIGNING_ALLOWED":"YES","CODE_SIGNING_REQUIRED":"YES","CODE_SIGN_IDENTITY":"-","DEVELOPMENT_TEAM":"","CODE_SIGN_STYLE":"Automatic",
 "FRAMEWORK_SEARCH_PATHS":["$(inherited)",str(dist/"Frameworks")],"SWIFT_INCLUDE_PATHS":["$(inherited)",str(dist/"Modules")],
 "HEADER_SEARCH_PATHS":[expand(x) for x in original["HEADER_SEARCH_PATHS"]],"OTHER_SWIFT_FLAGS":[expand(x) for x in original["OTHER_SWIFT_FLAGS"]],
 "LD_RUNPATH_SEARCH_PATHS":["$(inherited)","@loader_path/Frameworks","@executable_path/Frameworks"],"TARGETED_DEVICE_FAMILY":"1,2","SKIP_INSTALL":"YES"
}
def config(name,values):
 c=add("config-"+name,"XCBuildConfiguration",buildSettings=values,name="Debug")
 return add("configs-"+name,"XCConfigurationList",buildConfigurations=[c],defaultConfigurationIsVisible="0",defaultConfigurationName="Debug")
projectcfg=config("project",{"SDKROOT":"iphonesimulator","IPHONEOS_DEPLOYMENT_TARGET":"27.0","SWIFT_VERSION":"5.0","CLANG_ENABLE_MODULES":"YES"})
modelcfg=config("model",{**base,"PRODUCT_NAME":"OriginalQuickCaptureMoveValidation","PRODUCT_BUNDLE_IDENTIFIER":"org.pinkha.acceptance.originalquickmove.model","DEFINES_MODULE":"YES","MACH_O_TYPE":"mh_dylib","INSTALL_PATH":"$(LOCAL_LIBRARY_DIR)/Frameworks"})
testcfg=config("tests",{**base,"PRODUCT_NAME":"OriginalQuickCaptureMoveTests","PRODUCT_BUNDLE_IDENTIFIER":"org.pinkha.acceptance.originalquickmove.tests","ALWAYS_EMBED_SWIFT_STANDARD_LIBRARIES":"NO"})
proxy=add("model-proxy","PBXContainerItemProxy",containerPortal=project,proxyType="1",remoteGlobalIDString=model,remoteInfo="OriginalQuickCaptureMoveValidation")
dependency=add("model-dependency","PBXTargetDependency",target=model,targetProxy=proxy)
objects[model]={"isa":"PBXNativeTarget","buildConfigurationList":modelcfg,"buildPhases":[modelsrc,modelframeworks],"buildRules":[],"dependencies":[],"name":"OriginalQuickCaptureMoveValidation","productName":"OriginalQuickCaptureMoveValidation","productReference":modelproduct,"productType":"com.apple.product-type.framework"}
objects[tests]={"isa":"PBXNativeTarget","buildConfigurationList":testcfg,"buildPhases":[testsrc,testframeworks,embed],"buildRules":[],"dependencies":[dependency],"name":"OriginalQuickCaptureMoveTests","productName":"OriginalQuickCaptureMoveTests","productReference":testproduct,"productType":"com.apple.product-type.bundle.unit-test"}
objects[products]={"isa":"PBXGroup","children":[modelproduct,testproduct],"name":"Products","sourceTree":"<group>"}
objects[main]={"isa":"PBXGroup","children":list(refs.values())+sdkrefs+[products],"sourceTree":"<group>"}
objects[project]={"isa":"PBXProject","attributes":{"BuildIndependentTargetsInParallel":"YES","LastUpgradeCheck":"2700"},"buildConfigurationList":projectcfg,"compatibilityVersion":"Xcode 14.0","developmentRegion":"en","hasScannedForEncodings":"0","knownRegions":["en","Base"],"mainGroup":main,"productRefGroup":products,"projectDirPath":"","projectRoot":"","targets":[model,tests]}
pbx={"archiveVersion":"1","classes":{},"objectVersion":"56","objects":objects,"rootObject":project}
proj=out/"OriginalQuickCaptureMoveValidation.xcodeproj";proj.mkdir();(proj/"project.pbxproj").write_bytes(plistlib.dumps(pbx,fmt=plistlib.FMT_XML,sort_keys=False))
scheme=proj/"xcshareddata/xcschemes";scheme.mkdir(parents=True)
reference=lambda i,name,product:f'<BuildableReference BuildableIdentifier="primary" BlueprintIdentifier="{i}" BuildableName="{product}" BlueprintName="{name}" ReferencedContainer="container:OriginalQuickCaptureMoveValidation.xcodeproj"/>'
mref=reference(model,"OriginalQuickCaptureMoveValidation","OriginalQuickCaptureMoveValidation.framework")
tref=reference(tests,"OriginalQuickCaptureMoveTests","OriginalQuickCaptureMoveTests.xctest")
xml=f'''<?xml version="1.0" encoding="UTF-8"?>
<Scheme LastUpgradeVersion="2700" version="1.3"><BuildAction parallelizeBuildables="NO" buildImplicitDependencies="YES"><BuildActionEntries><BuildActionEntry buildForTesting="YES" buildForRunning="YES" buildForProfiling="NO" buildForArchiving="NO" buildForAnalyzing="YES">{mref}</BuildActionEntry><BuildActionEntry buildForTesting="YES" buildForRunning="NO" buildForProfiling="NO" buildForArchiving="NO" buildForAnalyzing="YES">{tref}</BuildActionEntry></BuildActionEntries></BuildAction><TestAction buildConfiguration="Debug" selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB" selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB" shouldUseLaunchSchemeArgsEnv="YES"><Testables><TestableReference skipped="NO" parallelizable="NO">{tref}</TestableReference></Testables></TestAction><LaunchAction buildConfiguration="Debug" selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB" selectedLauncherIdentifier="Xcode.IDEFoundation.Launcher.LLDB" launchStyle="0" useCustomWorkingDirectory="NO" ignoresPersistentStateOnLaunch="NO" debugDocumentVersioning="YES" allowLocationSimulation="YES"/><AnalyzeAction buildConfiguration="Debug"/><ArchiveAction buildConfiguration="Debug" revealArchiveInOrganizer="NO"/></Scheme>
'''
(scheme/"OriginalQuickCaptureMoveValidation.xcscheme").write_text(xml)
manifest={"source_sha":run(["git","-C",str(repo),"rev-parse","HEAD"]),"sources":inputmap,"original_sdk_source":"f34d0ffecf613c1219ac5bab00ae2bde2ca03507","qualification_sha256":hashlib.sha256((dist/"QUALIFICATION.json").read_bytes()).hexdigest(),"framework_closure":closure,"project_sha256":hashlib.sha256((proj/"project.pbxproj").read_bytes()).hexdigest(),"scheme_sha256":hashlib.sha256(xml.encode()).hexdigest(),"scope":"Original helper49 only (30 new+19 original), real sealed SDK models; no App/service/UI/runtime/engine qualification"}
(out/"inputs.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps({"project":str(proj),"inputs":str(out/"inputs.json"),"frameworks":len(closure),"source_sha":manifest["source_sha"],"expected_tests":49}))
