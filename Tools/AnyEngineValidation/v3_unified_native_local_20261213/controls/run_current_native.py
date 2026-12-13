#!/usr/bin/env python3
"""Execute one fixed phase of the published current-source local native route.

Original 73bb owns every child. Source, graphs, tools and products are tied to
one run; all receipts remain component/build evidence, not App acceptance.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import stat
import sys
import tarfile
import time
import zipfile

sys.dont_write_bytecode = True
GIB,MIB=1024**3,1024**2
CONTROL=Path(__file__).resolve().parent
OWNER_SHA="73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
IDENTITY_SHA="3aa481a9ba9813bf3c5bf1963fbafe6cc1a7b4ba005ff1a200f35df026a64c0f"
DEPENDENCIES_SHA="0c817669ad5c5868d3ad81ce9e8e19d5b308591a1763781b6ed3960cefb1811d"
GATEWAY_SHA="99e24a1af934b56212f56fa235b87d1b64bce0936c367b94f4cc26beb9155f5a"
FIXED_CONTROLS={
    "run_current_native.py","hosted_native_inputs.py","current_native_graph.py",
    "runtime18_commands.py","native_resource_budget.py","runtime_go.py",
    "runtime_identity.py","native_dependencies.py","native_gateway.py","owned73bb.py",
    "collect_current_originals.py","assemble_current_native.py","native_abi.py",
}
EXTRA_EXPORTS=(
    "ServiceAnnotationSchemaRegister","ServiceAnnotationImport","ServiceAnnotationImportCancel",
    "ServicePinkhaTorahOperationsAppend","ServicePinkhaTorahOperationsReadTarget",
    "ServicePinkhaTorahCutoverSourceRead","ServicePinkhaTorahCutoverRead",
    "ServicePinkhaTorahCutoverAppend","ServicePinkhaTorahCutoverImport",
    "ServicePinkhaTorahCutoverAssociationAppend",
)
ORIGINAL_EXPORTS=(
    "ServicePinkhaCaptureLoadedAccountSource","ServicePinkhaCancelLoadedAccountSourceCapture",
    "ServicePinkhaValidateLoadedAccountSourceCapture","ServicePinkhaReleaseLoadedAccountSourceCapture",
    "ServicePinkhaTorahAuthorizedOperationRead","ServicePinkhaSemanticAnchorCapture",
    "MobileStartWithResult","MobileStartBoundWithResult","MobileStopNow","MobileVersion",
)

def require(value, why):
    if not value:
        raise ValueError(why)

def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for part in iter(lambda: stream.read(1024**2), b""):
            result.update(part)
    return result.hexdigest()

def write(path, value):
    with Path(path).open("x") as stream:
        os.chmod(path, 0o600)
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())

def generated_swift_entry(root):
    generated = root / "generated-entry.swift"
    generated.write_text("import Foundation\nimport Lib\n"
        "func checkGeneratedEntries() throws {\n"
        "  let version: String = Lib.MobileVersion()\n"
        "  let result = Lib.MobileStartWithResult(\"\", \"\", \"\", \"\", \"\", \"\", \"\")\n"
        "  if let result { let _: Int32 = result.code; let _: String = result.address; let _: String = result.message }\n"
        "  let bound = Lib.MobileStartBoundWithResult(\"\", \"\", \"\", \"\", \"\", \"\", \"\")\n"
        "  if let bound { let _: Int32 = bound.code; let _: String = bound.address; let _: String = bound.message; let _: String = bound.networkID }\n"
        "  var nativeError: NSError?\n  let _: Bool = Lib.MobileStop(&nativeError)\n  Lib.MobileStopNow()\n"
        "  let capture: Data? = Lib.ServicePinkhaCaptureLoadedAccountSource(\"\", \"\", \"\", \"\", \"\", &nativeError)\n"
        "  let _: Bool = Lib.ServicePinkhaCancelLoadedAccountSourceCapture(\"\", \"\")\n"
        "  let _: Bool = Lib.ServicePinkhaValidateLoadedAccountSourceCapture(\"\", \"\", \"\", &nativeError)\n"
        "  let _: Bool = Lib.ServicePinkhaReleaseLoadedAccountSourceCapture(\"\", \"\")\n"
        "  let _ = Lib.ServicePinkhaTorahAuthorizedOperationRead\n"
        "  let _ = Lib.ServicePinkhaSemanticAnchorCapture\n"
        "  _ = version; _ = capture\n}\n")
    return generated


def bootstrap(binding_path,binding_sha):
    require(sys.flags.isolated==1 and sys.version_info[:2]==(3,12),"isolated_python312_invocation")
    require(re.fullmatch(r"[0-9a-f]{64}",binding_sha) and binding_path.resolve()==binding_path
            and stat.S_ISREG(binding_path.lstat().st_mode) and binding_path.stat().st_size<=2*MIB,
            "bounded_physical_runtime_binding")
    raw=binding_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==binding_sha,"runtime_binding_whole_pin")
    binding=json.loads(raw)
    require(set(binding["controls"])==FIXED_CONTROLS
            and set(binding["requiredControlNames"])==FIXED_CONTROLS,"complete_fixed_control_boundary")
    for name,row in binding["controls"].items():
        path=CONTROL/name
        require(row["relativePath"]==name and path.resolve()==path and path.is_file()
                and path.stat().st_uid==os.getuid() and path.stat().st_nlink==1
                and path.stat().st_size==row["bytes"] and stat.S_IMODE(path.stat().st_mode)==row["mode"]
                and digest(path)==row["sha256"],"whole_published_control:"+name)
    for name,sha in (("owned73bb.py",OWNER_SHA),("runtime_identity.py",IDENTITY_SHA),
                     ("native_dependencies.py",DEPENDENCIES_SHA),("native_gateway.py",GATEWAY_SHA),
                     ("native_abi.py","3e3d88ddf0983a94b3b4a2b66d43f03ed6112498fe8ed604aae5b7b77393b85f")):
        require(binding["controls"][name]["sha256"]==sha,"whole_selected_helper:"+name)
    sys.path.insert(0,str(CONTROL))

def directories(root,names):
    for name in names:
        path=root/name
        path.mkdir(mode=0o700,parents=True,exist_ok=False)

def current_source(context,binding,budget,extras=None):
    raw,manifest,modes=I.source_contract(context,binding,budget.check_live)
    I.verify_source(Path(context["sourceRoot"]),manifest,modes,
                    context["sourceManifestSHA256"],extras,budget.check_live)
    return raw,manifest,modes

def go_extract(context,binding,root,budget):
    ref=I.read_ref(Path(context["inputsRoot"]),binding["goArchive"],pulse=budget.check_live)
    require(ref["bytes"]==I.GO_ARCHIVE_BYTES and ref["sha256"]==I.GO_ARCHIVE_SHA,
            "exact_official_go1274_darwin_arm64_archive")
    toolchain=Path(context["runRoot"])/"toolchain"
    toolchain.mkdir(mode=0o700)
    seen=set()
    total=0
    with tarfile.open(ref["path"],"r:gz") as tar:
        for member in tar:
            budget.check_live()
            name=member.name.rstrip("/")
            path=I.relative(name)
            require(path.parts[0]=="go" and name not in seen and len(seen)<50000
                    and (member.isdir() or member.isfile()),"official_go_archive_safe_member")
            seen.add(name)
            target=toolchain/path
            if member.isdir():
                target.mkdir(mode=0o700,parents=True,exist_ok=True)
                continue
            total+=member.size
            require(0<=member.size<=256*MIB and total<=512*MIB,"bounded_official_go_expansion")
            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            require(target.parent.resolve()==target.parent and member.mode&0o777 in (0o644,0o755),
                    "official_go_member_mode")
            fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,member.mode&0o777)
            with tar.extractfile(member) as src,os.fdopen(fd,"wb") as dst:
                count=0
                while True:
                    budget.check_live()
                    chunk=src.read(MIB)
                    if not chunk:
                        break
                    count+=len(chunk)
                    require(count<=member.size,"go_archive_stream_limit")
                    dst.write(chunk)
                require(count==member.size,"go_archive_complete_file")
                dst.flush()
                os.fsync(dst.fileno())
            target.chmod(member.mode&0o777)
    require(I.file_ref(ref["path"],pulse=budget.check_live)==ref,"official_go_archive_unchanged")
    executable=toolchain/"go/bin/go"
    result=I.file_ref(executable,pulse=budget.check_live)
    require(result["mode"]==0o755,"actual_go_executable")
    return {"archive":ref,"executable":result,"extractedFilesAndDirectories":len(seen),
            "logicalExtractedBytes":total}

def environment_for(context,root,prepare,go):
    runroot=Path(context["runRoot"])
    source=Path(context["sourceRoot"])
    tools=prepare/"tools"
    temp=root/"tmp"
    env=dict(os.environ)
    for token in ("GH_TOKEN","GITHUB_TOKEN"):
        env.pop(token,None)
    env.update({
        "GOROOT":str(go.parent.parent),"GOTOOLCHAIN":"local","CGO_ENABLED":"1",
        "GOWORK":str(prepare/"workspace/go.work"),"GOBIN":str(tools),
        "TMPDIR":str(temp),"GOTMPDIR":str(temp),
        "PINKHA_DUAL_REAL_GO":str(go),"PINKHA_DUAL_SOURCE":str(source),
        "PINKHA_DUAL_BUILD":str(root),"PINKHA_DUAL_MANIFEST":context["sourceManifestSHA256"],
        "PINKHA_DUAL_GRAPH":str(prepare/"evidence/module-graph.jsonstream"),
        "PINKHA_DUAL_GENERATED_AUDIT":str(root/"evidence/generated-modules"),
        "PINKHA_DUAL_GENERATED_POLICY":str(root/"generated-runtime-policy.json"),
        "GOPATH":str(prepare/"go-state"),"GOCACHE":str(runroot/"caches/go-build"),
        "GOMODCACHE":str(runroot/"caches/go-mod"),
        "GOFLAGS":"-mod=readonly -p=2","GOMAXPROCS":str(os.cpu_count() or 1),"GOMEMLIMIT":"2GiB",
        "GOSUMDB":"sum.golang.org","GOPROXY":"https://proxy.golang.org,direct",
        "GOPRIVATE":"","GONOSUMDB":"","GONOPROXY":"","GOINSECURE":"","GOENV":"off",
        "DEVELOPER_DIR":context["developerDir"],
        "CLANG_MODULE_CACHE_PATH":str(root/"clang-module-cache"),
        "SWIFT_MODULECACHE_PATH":str(root/"swift-module-cache"),
        "PATH":str(tools)+":"+str(go.parent)+":/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
    })
    return env

def toolchain(run,go,environment,context):
    versions={}
    versions["go"]=run([go,"version"],"go-version",environment=environment,timeout=30).read_text().strip()
    require(versions["go"]=="go version go1.27.4 darwin/arm64","pinned_actual_go1274")
    versions["xcode"]=run(["xcodebuild","-version"],"xcode-version",environment=environment,timeout=30).read_text().strip()
    require(versions["xcode"]==context["expectedXcodeVersion"],"actual_original_local_xcode27")
    for sdk in ("iphoneos","iphonesimulator"):
        versions[sdk]=run(["xcrun","--sdk",sdk,"--show-sdk-version"],sdk+"-version",
                          environment=environment,timeout=30).read_text().strip()
        require(versions[sdk]==context["sdkIdentities"][sdk]["version"]=="27.0",
                "actual_current_native_sdk_version")
        versions[sdk+"Build"]=run(["xcrun","--sdk",sdk,"--show-sdk-build-version"],sdk+"-build",
                                  environment=environment,timeout=30).read_text().strip()
        require(versions[sdk+"Build"]==context["sdkIdentities"][sdk]["buildVersion"],
                "actual_current_native_sdk_build")
    return versions

def current_bridge_policy(context,root,prepared):
    value={
        "schema":"pinkha-current-generated-native-bridge-v1","buildRoot":str(root),
        "sourceRoot":context["sourceRoot"],"sourceManifestSHA256":context["sourceManifestSHA256"],
        "goExecutable":prepared["goToolchain"]["executable"],
        "authentication":prepared["moduleAuthentication"],
        "moduleGraph":prepared["moduleGraph"],
        "privateWorkspaceSum":prepared["workspaceSum"],
    }
    ref=I.write_json(root/"generated-runtime-policy.json",value)
    return ref

def preparation_products(context,binding,root,run,budget,receipt):
    raw,manifest,modes=current_source(context,binding,budget)
    source=Path(context["sourceRoot"])
    directories(root,("tools","tmp","workspace","go-state","swift-module-cache","clang-module-cache"))
    cache=Path(context["runRoot"])/"caches"
    directories(cache,("go-build","go-mod"))
    go_proof=go_extract(context,binding,root,budget)
    go=Path(go_proof["executable"]["path"])
    workspace=root/"workspace"
    roots=[source/name for name in ("sync","heart","any","any/.runtime-artifacts/sdk-source")]
    text="go 1.27.4\n\nuse (\n"+"".join("\t"+str(path)+"\n" for path in roots)+")\n"
    I.write_bytes(workspace/"go.work",text.encode(),0o644)
    I.copy_ref(source/"go.work.sum",workspace/"go.work.sum",pulse=budget.check_live)
    env=environment_for(context,root,root,go)
    receipt["toolchain"]=toolchain(run,go,env,context)
    dependency=I.read_ref(Path(context["inputsRoot"]),binding["nativeDependenciesArchive"],pulse=budget.check_live)
    require(dependency["sha256"]==I.DEPENDENCY_ARCHIVE_SHA,"original_authenticated_tantivy_closure")
    I.copy_ref(Path(dependency["path"]),root/"native-dependencies.tar.gz",pulse=budget.check_live)
    extras,dependency_proof=ND.prepare(root,source,run,env)
    current_source(context,binding,budget,extras)
    authentication=G.authenticate(root,source,workspace,go,env,run,budget.check_live)
    current_source(context,binding,budget,extras)
    prepared={
        "schema":"pinkha-current-native-preparation-products-v1",
        "sourceManifestSHA256":context["sourceManifestSHA256"],"ownerRef":binding["ownerRef"],
        "goToolchain":go_proof,"moduleAuthentication":I.file_ref(root/"evidence/module-authentication.json"),
        "moduleGraph":authentication["moduleGraph"],
        "workspace":I.file_ref(workspace/"go.work"),"workspaceSum":I.file_ref(workspace/"go.work.sum"),
        "nativeFiles":extras,"nativeDependencies":dependency_proof,
    }
    policy=current_bridge_policy(context,root,prepared)
    env["PINKHA_DUAL_GENERATED_POLICY_SHA256"]=policy["sha256"]
    launcher=(CONTROL/"runtime_go.py").read_bytes()
    require(launcher.startswith(b"#!/usr/bin/env python3\n"),"original_launcher_first_line")
    python=context["pythonExecutable"]
    require(not any(c.isspace() for c in python) and "\0" not in python and len(python)<240,
            "exact_single_executable_shebang")
    rendered=("#!"+python+"\n").encode()+launcher.split(b"\n",1)[1]
    I.write_bytes(root/"tools/go",rendered,0o755)
    prepared["generatedLauncher"]={
        "template":binding["controls"]["runtime_go.py"],"instantiated":I.file_ref(root/"tools/go"),
        "onlyFirstLinePythonRoutingChanged":True,"pythonExecutable":python,
    }
    run([go,"install","golang.org/x/mobile/cmd/gomobile","golang.org/x/mobile/cmd/gobind"],
        "install-bind-tools",source,env,600)
    run([root/"tools/gomobile","init"],"gomobile-init",source,env,300)
    gateway=NG.qualify(root,source,manifest,context["sourceManifestSHA256"],"simulator",
                       run,env,go,reuse_fixture=False)
    prepared["gateway"]=I.file_ref(root/"mobile-gateway-receipt.json")
    prepared["gatewayBinary"]=I.file_ref(root/"mobile-gateway.test",pulse=budget.check_live)
    prepared["tools"]={name:I.file_ref(root/"tools"/name,pulse=budget.check_live)
                       for name in ("go","gomobile","gobind")}
    require(gateway["status"]==NG.STATUS and gateway["testsExecuted"]==3
            and gateway["cases"]=={n:"pass" for n in NG.CASES},"original_gateway_methods_required")
    G.verify_preparation_authentication(Path(prepared["moduleAuthentication"]["path"]),
        prepared["moduleAuthentication"]["sha256"],source,cache/"go-mod",budget.check_live)
    require(I.file_ref(workspace/"go.work")==prepared["workspace"]
            and I.file_ref(workspace/"go.work.sum")==prepared["workspaceSum"],
            "private_workspace_identity_after_original_preparation")
    current_source(context,binding,budget,extras)
    prepared["sourceModes"]=modes
    prepared["currentGatewayMethodsExecuted"]=3
    prepared["historicalGraphReused"]=False
    prepared["nativeLibraryBuilds"]=0
    I.write_json(root/"preparation-products.json",prepared)
    return {"preparationProducts":I.file_ref(root/"preparation-products.json"),
            "nativeDependencies":dependency_proof,"mobileGatewayQualification":gateway,
            "actualModuleGraphSHA256":prepared["moduleGraph"]["sha256"],
            "sourceUnchanged":True,"sourceFilesVerified":len(manifest["files"]),
            "independentGoRuntimeCount":None,"nativeLibraryBuildInvocations":0}

def read_prepared(context,binding,budget):
    prepare=Path(context["phasesRoot"])/"native-prepare"
    closure=I.decode((prepare/"phase-closure.json").read_bytes())
    require(closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
            and closure["bindingSHA256"]==binding["_bindingSHA256"],"actual_preparation_collection_closed")
    ref=closure["phaseProducts"]
    require(ref["path"]==str(prepare/"preparation-products.json")
            and I.file_ref(ref["path"],pulse=budget.check_live)==ref,"whole_current_preparation_products")
    prepared=I.decode(Path(ref["path"]).read_bytes())
    require(prepared["sourceManifestSHA256"]==context["sourceManifestSHA256"]
            and prepared["ownerRef"]==binding["ownerRef"],"same_run_preparation_source")
    for ref in (prepared["goToolchain"]["executable"],prepared["moduleGraph"],prepared["workspace"],
                prepared["workspaceSum"],prepared["gateway"],prepared["gatewayBinary"],
                *prepared["tools"].values()):
        require(I.file_ref(ref["path"],pulse=budget.check_live)==ref,"current_preparation_custody")
    G.verify_preparation_authentication(Path(prepared["moduleAuthentication"]["path"]),
        prepared["moduleAuthentication"]["sha256"],Path(context["sourceRoot"]),
        Path(context["runRoot"])/"caches/go-mod",budget.check_live)
    gateway=I.decode(Path(prepared["gateway"]["path"]).read_bytes())
    require(gateway["status"]==NG.STATUS and gateway["sourceManifestSHA256"]==context["sourceManifestSHA256"]
            and gateway["cases"]=={n:"pass" for n in NG.CASES} and gateway["testsExecuted"]==3
            and gateway["skippedTests"]==0,"same_run_actual_gateway_three_pass")
    relative=I.relative(gateway["originalLogPath"])
    require(relative.parts==("evidence","mobile-gateway-original-json.log"),"current_original_gateway_log_role")
    log=prepare/relative
    require(I.file_ref(log,pulse=budget.check_live)["sha256"]==gateway["originalLogSHA256"],
            "current_gateway_log_whole")
    events=[I.decode(line) for line in log.read_text().splitlines() if line.strip()]
    require(all(x.get("Package")==NG.PACKAGE for x in events)
            and not any(x.get("Action") in ("fail","skip") for x in events)
            and {x["Test"]:x["Action"] for x in events
                 if "Test" in x and x.get("Action") in ("pass","fail","skip")}
                =={n:"pass" for n in NG.CASES}
            and sum(x.get("Action")=="pass" and "Test" not in x for x in events)==1,
            "all_original_gateway_outcomes")
    return prepare,prepared,gateway

def generated_current_entry(root):
    original=generated_swift_entry(root)
    before=original.read_text()
    marker="  _ = version; _ = capture\n"
    require(before.count(marker)==1,"one_original_swift_entry_extension_point")
    additions="".join("  let _ = Lib."+name+"\n" for name in EXTRA_EXPORTS)
    current=root/"generated-current-entry.swift"
    I.write_bytes(current,before.replace(marker,additions+marker).encode(),0o600)
    require(current.read_text().replace(additions,"",1)==before,"whole_original_swift_entry_inverse")
    return current,{"original":I.file_ref(original),"current":I.file_ref(current),
                    "addedCurrentExports":list(EXTRA_EXPORTS),"wholeOriginalPreserved":True}

def build_slice(context,binding,root,run,budget,receipt,kind):
    prepare,prepared,gateway=read_prepared(context,binding,budget)
    raw,manifest,modes=current_source(context,binding,budget,prepared["nativeFiles"])
    source=Path(context["sourceRoot"])
    directories(root,("tmp","swift-module-cache","clang-module-cache"))
    go=Path(prepared["goToolchain"]["executable"]["path"])
    env=environment_for(context,root,prepare,go)
    policy=current_bridge_policy(context,root,prepared)
    env["PINKHA_DUAL_GENERATED_POLICY_SHA256"]=policy["sha256"]
    receipt["toolchain"]=toolchain(run,go,env,context)
    runtime=RI.identity(raw,manifest["runtimeBuildDate"])
    output=root/"Lib.xcframework"
    target="iossimulator/arm64" if kind=="simulator" else "ios/arm64"
    run([prepare/"tools/gomobile","bind","-tags"," ".join(manifest["tags"]),
         "-ldflags",RI.linker_flags(runtime),"-target="+target,
         "-iosversion="+manifest["deploymentTarget"],"-o",output,*manifest["packages"]],
        "combined-gomobile-bind",source,env,3600)
    receipt["actualBindRuntimeIdentity"]=RI.qualify_bind_command(
        (root/"evidence/combined-gomobile-bind.command.json").read_bytes(),raw,runtime,kind)
    current_source(context,binding,budget,prepared["nativeFiles"])
    info=plistlib.loads((output/"Info.plist").read_bytes())
    libraries=info["AvailableLibraries"]
    require(len(libraries)==1 and all(x["SupportedArchitectures"]==["arm64"]
            and x["SupportedPlatform"]=="ios" for x in libraries)
            and {x.get("SupportedPlatformVariant","device") for x in libraries}=={kind},
            "exact_original_single_arm64_platform")
    artifacts={}
    for library in libraries:
        directory=output/library["LibraryIdentifier"]/library["LibraryPath"]
        binary=directory/"Lib"
        require(binary.is_file(),"combined_binary_missing")
        raw_sha=digest(binary)
        platform_name="ios-arm64-sim" if kind=="simulator" else "ios-arm64"
        packed=root/("Lib-with-tantivy-"+platform_name+".a")
        run(["xcrun","libtool","-static","-o",packed,binary,
             source/"heart/deps/libs"/platform_name/"libtantivy_go.a"],
            "tantivy-repack-"+platform_name,environment=env,timeout=180)
        shutil.copyfile(packed,binary)
        symbol_log=run(["xcrun","nm","--no-llvm-bc","-gU",binary],
                       "symbols-"+library["LibraryIdentifier"],environment=env,timeout=120)
        symbols=symbol_log.read_text()
        for symbol in (*ORIGINAL_EXPORTS,*EXTRA_EXPORTS):
            require("_"+symbol in symbols,"actual_combined_export_missing:"+symbol)
        for symbol in ("_crosscall2","__cgo_wait_runtime_init_done"):
            matches=[line for line in symbols.splitlines() if line.split() and line.split()[-1]==symbol]
            require(len(matches)==1,"one_original_go_runtime_symbol:"+symbol)
        artifacts[library["LibraryIdentifier"]]={"rawGoArchiveSHA256":raw_sha,
            "binarySHA256":digest(binary),"binaryBytes":binary.stat().st_size,
            "tantivyPlatform":platform_name,"originalSymbolsLogSHA256":digest(symbol_log)}
    generated,generated_proof=generated_current_entry(root)
    sdk_name="iphonesimulator" if kind=="simulator" else "iphoneos"
    swift_target="arm64-apple-ios27.0"+("-simulator" if kind=="simulator" else "")
    sdk=run(["xcrun","--sdk",sdk_name,"--show-sdk-path"],"slice-sdk-path",
            environment=env,timeout=30).read_text().strip()
    require(Path(sdk).is_dir() and Path(sdk).resolve().is_relative_to(Path(context["developerDir"]).resolve()),
            "actual_sdk_inside_selected_xcode")
    run(["xcrun","swiftc","-typecheck","-target",swift_target,"-sdk",sdk,
         "-F",output/libraries[0]["LibraryIdentifier"],"-module-cache-path",root/"swift-module-cache",generated],
        "generated-actual-swift-entry-typecheck",environment=env,timeout=180)
    public_abi=NABI.qualify(context,binding,root,directory,run,env,sdk,swift_target,budget,symbols)
    current_source(context,binding,budget,prepared["nativeFiles"])
    verify=run([go,"mod","verify"],"verify-current-module-cache-after-bind",source,env,300)
    require(verify.read_text().strip()=="all modules verified","actual_same_run_module_cache_after_bind")
    read_prepared(context,binding,budget)
    files=A.inventory(output)
    I.write_json(root/"framework-files.json",files)
    archive=root/"Lib.xcframework.zip"
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as zipped:
        for name in files:
            budget.check_live()
            path=output/I.relative(name)
            zipped.write(path,str(path.relative_to(root)))
    require(A.inventory(output)==files,"framework_unchanged_after_archive")
    receipt.update(
        runtimeIdentity=runtime,runtimeIdentityHelperSHA256=IDENTITY_SHA,publicABI=public_abi,
        fullAnyRuntimeVersion=runtime["anyRuntimeVersion"],sourcePins=manifest["sourcePins"],
        heartRuntimeVersion=runtime["heartVersion"],anyRuntimeVersion=runtime["anyVersion"],
        slicePhase=kind,slices=artifacts,nativeLibraryBuildInvocations=1,sourceUnchanged=True,
        sourceFilesVerified=len(manifest["files"]),independentGoRuntimeCount=1,
        nativeDependencies=prepared["nativeDependencies"],generatedSwiftEntryCheckSHA256=digest(generated),
        generatedSwiftEntryProof=generated_proof,frameworkInventorySHA256=digest(root/"framework-files.json"),
        archiveSHA256=digest(archive),archiveBytes=archive.stat().st_size,
        actualModuleGraphSHA256=prepared["moduleGraph"]["sha256"],
        currentPreparationReceiptSHA256=digest(prepare/"evidence/receipt.json"),
        mobileGatewayQualification={"status":NG.STATUS,"testsExecutedNow":0,"reusedActualMethods":3,
            "sourceManifestSHA256":context["sourceManifestSHA256"],
            "originalReceiptSHA256":prepared["gateway"]["sha256"],
            "originalLogSHA256":gateway["originalLogSHA256"],"sameOwnedLocalRun":True},
        currentNativeHTTPAcceptance=False,x86_64SimulatorBuilt=False,generatedInvocationLinked=False,
    )
    return {}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--context",type=Path,required=True)
    p.add_argument("--context-sha",required=True)
    p.add_argument("--binding",type=Path,required=True)
    p.add_argument("--binding-sha",required=True)
    p.add_argument("--phase",choices=("native-materialize","native-prepare","native-simulator",
                                     "native-device","native-assemble"),required=True)
    args=p.parse_args()
    bootstrap(args.binding,args.binding_sha)
    global I,G,R,C,RI,ND,NG,A,K,NABI
    I=importlib.import_module("hosted_native_inputs")
    G=importlib.import_module("current_native_graph")
    R=importlib.import_module("native_resource_budget")
    C=importlib.import_module("runtime18_commands")
    RI=importlib.import_module("runtime_identity")
    ND=importlib.import_module("native_dependencies")
    NG=importlib.import_module("native_gateway")
    A=importlib.import_module("assemble_current_native")
    NABI=importlib.import_module("native_abi")
    K=importlib.import_module("collect_current_originals")
    context,binding,root,predecessor=I.admit(args.context,args.context_sha,args.binding,args.binding_sha,args.phase,CONTROL)
    binding["_bindingSHA256"]=args.binding_sha
    binding["_bindingPath"]=str(args.binding)
    context["_contextPath"]=str(args.context)
    receipt={
        "status":"FAIL","schema":"pinkha-current-local-native-phase-receipt-v1",
        "executionKind":"owned-local-apple-host","runId":context["runId"],"runAttempt":context["runAttempt"],
        "job":context["job"],"controllerCommit":context["producerSourceCommit"],
        "controllerSHA256":digest(Path(__file__)),"anytypeConsumerCommit":context["anytypeConsumerCommit"],
        "sourceManifestSHA256":context["sourceManifestSHA256"],"bindingSHA256":args.binding_sha,
        "contextSHA256":args.context_sha,"ownerRef":binding["ownerRef"],"phase":args.phase,
        "commands":[],"ownedGroups":[],"positivelyAbsentGroups":[],"allKnownGroupsClosed":True,
        "firstFailure":None,"secondaryErrors":[],"applicationAcceptanceClaimed":False,
        "currentNativeHTTPAcceptance":False,"x86_64SimulatorBuilt":False,"generatedInvocationLinked":False,
        "nativeBehaviorBasis":{"commit":"ef17d6a634f3d5aede5d46c17f6508a054339f8d",
            "producerSHA256":"8716942b411c3525993d2e969f0d8307ba3a5133ccdf9f734ebc9f2847d3acfa",
            "commandOwnerSHA256":OWNER_SHA},
        "startedAt":time.time(),"predecessorReceipt":predecessor["receipt"] if predecessor else None,
        "retainedHistoricalHTTPProofIsCurrentAcceptance":False,
        "sourcePreservationScope":"CURRENT_COMPLETE_SOURCE_AND_GENUINE_SAME_RUN_PRODUCTS",
    }
    policy=R.configure(context,args.phase,context["sourceManifestSHA256"])
    phase_plan={"phase":args.phase,"resourcePolicy":policy,"minimumFreeBytesBeforeNative":24*GIB,
                "concurrentGrowthReserveBytes":512*MIB,"reservedGrowthBytes":10*GIB}
    owner=None
    budget=None
    failure=None
    try:
        owner=C.NativeCommands(root/"evidence",root,receipt,context["developerDir"])
        budget=R.NativeResourceBudget(phase_plan,binding,root,receipt)
        owner.attach_resources(budget)
        if predecessor:
            K.verify(predecessor["closure"]["collection"],
                Path(predecessor["receipt"]["path"]).parent.parent,context,budget)
        def run(argv,name,cwd=root,environment=None,timeout=3600):
            return owner.run(argv,name,cwd,environment,timeout)
        if args.phase=="native-materialize":
            receipt.update(I.materialize(context,binding,root,budget))
        elif args.phase=="native-prepare":
            receipt.update(preparation_products(context,binding,root,run,budget,receipt))
        elif args.phase in ("native-simulator","native-device"):
            receipt.update(build_slice(context,binding,root,run,budget,receipt,args.phase.removeprefix("native-")))
        else:
            receipt.update(A.assemble(context,binding,root,run,budget,receipt))
        require(receipt["allKnownGroupsClosed"] is True and receipt["firstFailure"] is None,
                "all_original_native_children_closed")
        budget.check(force=True)
        receipt["status"]=I.STATUS[args.phase]
    except BaseException as exc:
        failure=exc
        first={"type":type(exc).__name__,"message":str(exc)}
        if receipt["firstFailure"] is None:
            receipt["firstFailure"]=first
        else:
            receipt["secondaryErrors"].append({"phase":"native-caller",**first})
        receipt.update(status="FAIL",failure=receipt["firstFailure"])
    finally:
        if owner is not None:
            try:
                owner.release_resources()
            except BaseException as exc:
                value={"type":type(exc).__name__,"message":str(exc)}
                if receipt["firstFailure"] is None:
                    receipt["firstFailure"]=value
                else:
                    receipt["secondaryErrors"].append({"phase":"native-resource-restore",**value})
                receipt.update(status="FAIL",failure=receipt["firstFailure"])
                failure=failure or exc
        receipt["finishedAt"]=time.time()
        receipt["freeBytesAfter"]=shutil.disk_usage(Path(context["runRoot"])).free
        I.write_json(root/"evidence/receipt.json",receipt)
        print(json.dumps({k:receipt.get(k) for k in ("status","phase","sourceManifestSHA256",
             "archiveSHA256","firstFailure","secondaryErrors","allKnownGroupsClosed")}),flush=True)
    if failure is not None:
        raise failure
    require(budget is not None,"actual_phase_budget_required")
    # This bounded zero-child tail preserves the actual same-run originals.
    # A collection failure leaves the producer receipt literal and blocks the
    # next phase because no PASS phase-closure record is written.
    closure={"status":"FAIL_NATIVE_ORIGINAL_COLLECTION","phase":args.phase,
             "bindingSHA256":args.binding_sha,"ownerRef":binding["ownerRef"],
             "producerReceipt":I.file_ref(root/"evidence/receipt.json")}
    try:
        collected=K.collect(context,binding,root,receipt,budget)
        budget.check(force=True)
        closure.update(status="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION",
                       collection=collected,allKnownGroupsClosed=True,firstFailure=None,
                       resourceAfterCollection=budget.record,
                       phaseProducts=I.file_ref(root/"preparation-products.json")
                            if args.phase=="native-prepare" else (
                                I.file_ref(root/"assembly-products.json") if args.phase=="native-assemble" else None))
    except BaseException as exc:
        closure["firstFailure"]={"type":type(exc).__name__,"message":str(exc)}
        raise
    finally:
        I.write_json(root/"phase-closure.json",closure)

if __name__=="__main__":
    main()
