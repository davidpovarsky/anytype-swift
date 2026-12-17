#!/usr/bin/env python3
"""INACTIVE owner Release archive/export and independently gated ASC orchestration.

Uses whole original73bb.Commands, original owner_signing.verify and existing
current App/native/Swift/SDK/companion admission. No credential/profile installer,
automatic signing, original Fastlane invocation or automatic retry is present.
The ready-false request shipped beside this source cannot execute.
"""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import resource
import shlex
import shutil
import signal
import stat
import sys
import time
import traceback
import types

sys.dont_write_bytecode=True
OWNER_SHA="73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
OWNER_SIGNING_SHA="9676deff98252a367a15c0bbcb27e335889d8834ca75b657ba391df9824a5b40"
ADMISSION_SHA="5aef29032549fb414997dc450c650887ffdbc0c807492afa72576f7754fd4486"
APP_HELPER_SHA="b4e08b799dd85e9761c53d1707d51ba434830152cd2ee04f435950b5e868899c"
CONTRACTS_SHA="73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
POST_UPLOAD_SHA="0b5ca37ee27a3621861db5753adbb00f389b7d957fac9a7198084c0038e923ed"
XCODE="Xcode 27.0\nBuild version 27A266a\n"
APPLICATION_RELEASE_SHA="12e5128b926870453fc34097185aa6d16d7c8e82d33deadaf0a40f44cfe45fb2"
LOCKS=("/Users/m1/caches/hanlin-two-wave-native-app.lock","/Users/m1/caches/.scaleway-cache-maintenance.lock")
MIB=1024**2
GIB=1024**3
NATIVE_BUILD_ENVIRONMENT={"PINKHA_ANY_NATIVE_ARTIFACT":"verified-unified-v1",
                          "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1":"1"}
BASIC_ENVIRONMENT_KEYS={"PATH","HOME","USER","LOGNAME","SHELL","LANG","LC_ALL","DEVELOPER_DIR","TMPDIR","GIT_OPTIONAL_LOCKS"}

def require(value,message):
    if not value: raise ValueError(message)

def bound_native_environment(request):
    values=request.get("nativeBuildEnvironment")
    require(type(values) is dict and values==NATIVE_BUILD_ENVIRONMENT,
            "Exact request-bound native shipping environment required")
    return dict(values)

def module(path,expected,name):
    path=Path(path)
    require(path.is_absolute() and path.resolve(strict=True)==path,"Physical reviewed control path")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size<=2*MIB,"Bounded regular reviewed control")
        with os.fdopen(fd,"rb",closefd=False) as stream: data=stream.read(2*MIB+1)
        after=os.fstat(fd);named=path.lstat()
        fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
        require(len(data)==before.st_size and all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in fields),
                "Reviewed control changed while read")
    finally: os.close(fd)
    require(hashlib.sha256(data).hexdigest()==expected,"Reviewed control whole SHA differs")
    # Execute only the exact bytes just hashed, never ask a loader to reread a
    # mutable path between verification and import.
    result=types.ModuleType(name);result.__file__=str(path)
    exec(compile(data,str(path),"exec"),result.__dict__)
    return result

def write(path,value):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as f: f.write(raw)
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def metadata(path):
    s=Path(path).lstat()
    return {name:getattr(s,name) for name in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}

class Budget:
    """Adds bounds through the original owner's live disk check; never lowers FLOOR."""
    def __init__(self,root,limits):
        self.root=Path(root);self.limits=limits;self.start=time.monotonic()
        self.deadline=self.start+limits["phaseSeconds"];self.minimum=None;self.last_scan=0;self.allocated=0
        self.disk=shutil.disk_usage
    def pulse(self,force=False):
        now=time.monotonic()
        require(now<self.deadline,"Release aggregate deadline")
        usage=self.disk(self.root)
        self.minimum=usage.free if self.minimum is None else min(self.minimum,usage.free)
        require(usage.free>=self.limits["liveFloorBytes"]+self.limits["concurrentReserveBytes"],"Release live floor plus concurrent reserve")
        if force or now-self.last_scan>=2:
            total=0;visited=0
            for parent,dirs,files in os.walk(self.root,followlinks=False):
                require(time.monotonic()<self.deadline,"Owned allocation scan deadline")
                total+=os.lstat(parent).st_blocks*512
                for name in dirs+files:
                    p=Path(parent)/name;s=p.lstat();visited+=1
                    require(visited<=1000000,"Owned allocation member bound")
                    if not stat.S_ISDIR(s.st_mode): total+=s.st_blocks*512
                    if stat.S_ISREG(s.st_mode):
                        limit=self.limits["maxLogBytes"] if p.name=="original.log" else self.limits["maxFileBytes"]
                        require(s.st_size<=limit,"Owned file/log size bound")
                require(total<=self.limits["ownedGrowthBytes"],"Owned Release allocation cap")
            self.allocated=total;self.last_scan=now
        return usage
    def disk_usage(self,path):
        self.pulse();return self.disk(path)
    def timeout(self,seconds):
        self.pulse();remaining=self.deadline-time.monotonic()
        require(remaining>35,"Insufficient bounded command and cleanup time")
        return min(seconds,remaining-30)

class Execution:
    def __init__(self,owner,budget,root,source):
        self.owner=owner;self.budget=budget;self.root=root;self.source=source
        owner.shutil=budget
        self.commands=owner.Commands(root/"commands",source)
        self.commands.environment.update(GIT_OPTIONAL_LOCKS="0",TMPDIR=str(root/"temporary"))
        self.rows=[]
        self.native_build_environment=None
    def bind_environment(self,request):
        self.native_build_environment=bound_native_environment(request)
        # Preserve the original owner toolchain/basic context, not inherited
        # credentials, acceptance fixtures or unselected package-graph switches.
        self.commands.environment={k:v for k,v in self.commands.environment.items() if k in BASIC_ENVIRONMENT_KEYS}
        self.commands.environment.update(self.native_build_environment)
        self.application_mode=request.get("sourceMode")=="application-v1"
        if self.application_mode:
            require(os.environ.get("DEVELOPER_DIR")==request["toolchain"]["developerDir"],
                    "Explicit current Release parent developer selection required")
            self.commands.environment.update(DEVELOPER_DIR=request["toolchain"]["developerDir"],
                                             PYTHONDONTWRITEBYTECODE="1")
    def run(self,argv,label,seconds,checked=True):
        require(len(self.rows)<self.budget.limits["maxCommands"],"Release direct Owner.run cap")
        require(label not in [x["label"] for x in self.rows],"Unique owned command labels")
        require(not any(x in argv for x in ("-allowProvisioningUpdates","-allowProvisioningDeviceRegistration")),
                "Automatic portal/profile mutations are forbidden")
        if self.application_mode:
            require(self.commands.environment.get("DEVELOPER_DIR")==self.application_module.TOOLCHAIN["developerDir"]
                    and self.commands.environment.get("PYTHONDONTWRITEBYTECODE")=="1",
                    "Current Release command environment changed")
        if Path(str(argv[0])).name=="xcodebuild":
            require(self.native_build_environment==NATIVE_BUILD_ENVIRONMENT
                    and {k:self.commands.environment.get(k) for k in NATIVE_BUILD_ENVIRONMENT}==self.native_build_environment
                    and set(self.commands.environment).issubset(BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)
                        |({"PYTHONDONTWRITEBYTECODE"} if self.application_mode else set())),
                    "Xcode command environment differs from exact request-bound native shipping inputs")
        entry={"label":label,"argv":list(map(str,argv)),"invoked":False,
               "nativeBuildEnvironment":dict(self.native_build_environment) if self.native_build_environment is not None else None}
        self.rows.append(entry)
        try:
            timeout=self.budget.timeout(seconds)
            entry["invoked"]=True
            log,row=self.commands.run([str(x) for x in argv],label,timeout,checked=False)
        except BaseException:
            directory=self.commands.root/label
            if (directory/"result.json").is_file():
                entry["originalResult"]=K.file_ref(directory/"result.json",8*MIB)
                entry["outcome"]=json.loads(K.read(directory/"result.json",8*MIB))
            if (directory/"original.log").is_file():
                entry["originalLog"]=K.file_ref(directory/"original.log",self.budget.limits["maxLogBytes"])
            raise
        entry.update(originalResult=K.file_ref(log.parent/"result.json",8*MIB),
                     originalLog=K.file_ref(log,self.budget.limits["maxLogBytes"]),outcome=row)
        require(row["ownedGroupObservationStatus"]=="ABSENT_ESRCH","Original positive child-group closure required")
        if checked: require(row["status"]=="PASS_COMMAND",label+" failed; original outcome/log preserved")
        return log,row
    def text(self,argv,label,seconds=60):
        log,row=self.run(argv,label,seconds)
        return K.read(log,8*MIB,self.budget.pulse).decode("utf-8").strip()

def closure(execution):
    result={"status":"PASS","groups":[],"historicalGroupsReprobed":False}
    for group in execution.commands.groups:
        if group in execution.commands.absent_groups:
            result["groups"].append({"pgid":group,"absentAtOriginalExit":True})
            continue
        try:
            present=execution.owner.Commands.present(group)
            result["groups"].append({"pgid":group,"present":present})
            if present: result["status"]="FAIL"
            else: execution.commands.absent_groups.add(group)
        except BaseException as e:
            result["status"]="FAIL";result["groups"].append({"pgid":group,"error":str(e)})
    return result

def source_snapshot(execution,request,label):
    source=execution.source;pulse=execution.budget.pulse
    head=execution.text(["git","-C",source,"rev-parse","HEAD"],label+"-head")
    tree=execution.text(["git","-C",source,"rev-parse","HEAD^{tree}"],label+"-tree")
    state=execution.text(["git","-C",source,"status","--porcelain=v1","--untracked-files=all"],label+"-status")
    require(head==request["source"]["commit"] and tree==request["source"]["tree"] and not state,
            "Exact clean committed Release source is required")
    log,_=execution.run(["git","-C",source,"ls-files","--stage","-z"],label+"-index",60)
    original=K.read(log,64*MIB,pulse);rows={}
    for value in original.split(b"\0"):
        if not value: continue
        meta,path=value.split(b"\t",1);mode,blob,stage=meta.decode().split();name=path.decode()
        K.relative(name);require(mode in ("100644","100755") and stage=="0","No unmerged/link/submodule source entry")
        actual=source/name;pin=K.file_ref(K.physical(actual),request["limits"]["maxFileBytes"],pulse)
        require(name not in rows,"Repeated source entry")
        git=hashlib.sha1()
        git.update(("blob "+str(pin["bytes"])+"\0").encode())
        with actual.open("rb") as f:
            while True:
                block=f.read(MIB)
                if not block: break
                pulse();git.update(block)
        require(git.hexdigest()==blob and (bool(actual.stat().st_mode&0o111)==(mode=="100755")),
                "Actual source differs from its whole Git blob/mode")
        rows[name]={"bytes":pin["bytes"],"sha256":pin["sha256"],"gitBlob":blob,"mode":mode}
    require(len(rows)==request["source"]["fileCount"] and len(rows)>1000,"Complete exact Release source count")
    snapshot={"head":head,"tree":tree,"status":state,"count":len(rows),"files":rows}
    return write(execution.root/(label+".json"),snapshot),snapshot

def source_input_maps(execution,request,label):
    """Same physical imported SDK/native/checkouts; no new resolver/materializer."""
    pulse=execution.budget.pulse;result={}
    for role,row in request["effectiveInputs"].items():
        expected=K.json_ref(row["inventory"],pulse,64*MIB)
        root=K.physical(row["root"],directory=True)
        require(root.is_relative_to(execution.source),
                "Effective imported inputs outside approved source")
        if role=="nativeXCFramework":
            require(root==execution.source/"Dependencies/Middleware/Lib.xcframework",
                    "Native input root differs from the original ProtobufMessages binaryTarget path")
        require(expected["schema"]=="pinkha-release-physical-inputs-v1" and expected["role"]==role,
                "Root-qualified physical input inventory required")
        require(set(expected)=={"schema","role","entries"},"Exact complete physical input map")
        actual=K.inventory_tree(root,request["limits"],pulse)
        require(actual==expected["entries"],"Actual complete "+role+" input content/modes differ")
        result[role]={"root":str(root),"inventory":row["inventory"],"entries":len(actual)}
    require(set(result)=={"nativeXCFramework","materializedSDK"},"Complete physical native and SDK joins required")
    importer=execution.source/"Tools/Hanlin/prepare_sdk.py"
    K.exact_ref(request["sdkImporter"],pulse)
    require(importer==Path(request["sdkImporter"]["path"]),"Original current importer path differs")
    if execution.application_mode:
        execution.release_application.check_sdk(label)
    else:
        execution.run([sys.executable,importer,"--check"],label+"-sdk-check",90)
    return write(execution.root/(label+"-effective-inputs.json"),result)

def admission(execution,request):
    pulse=execution.budget.pulse
    raw_contract=request["qualifiedProducts"]["contract"]
    K.exact_ref(raw_contract,pulse)
    if execution.application_mode:
        accepted=execution.application_module.admit(sys.modules[__name__],execution,request)
    else:
        admission=module(request["controls"]["currentProductAdmission"]["path"],ADMISSION_SHA,"release_existing_product_admission")
        accepted=admission.admit(raw_contract["path"],raw_contract["sha256"],pulse)
    require(accepted["proof"]["status"]=="ADMITTED_CURRENT_ORIGINAL_PRODUCTS_NO_RUNTIME_ACCEPTANCE",
            "Original complete current product input admission required")
    qualification=K.json_ref(request["rootQualification"],pulse,64*MIB)
    require(qualification["schema"]=="pinkha-owner-release-qualification-v1"
            and qualification["status"]=="QUALIFIED_FOR_OWNER_RELEASE"
            and qualification["productContractSHA256"]==raw_contract["sha256"]
            and qualification["qualifiedSourceCommit"]==accepted["receipt"]["sourceCommit"]
            and qualification["moduleTrees"]==accepted["proof"]["moduleTrees"]
            and qualification["sourceAcceptanceComplete"] is True
            and qualification["unmetGates"]==[] and qualification["waivers"]==[],
            "Root-qualified current source/native/SDK and actual acceptance are required")
    require(qualification["originalAcceptanceReceipts"],"Actual acceptance receipts required")
    for row in qualification["originalAcceptanceReceipts"]:
        K.exact_ref(row,pulse,64*MIB)
    require(qualification["releaseSource"]==request["source"]
            and qualification["effectiveInputs"]==request["effectiveInputs"]
            and qualification["nativeBuildEnvironment"]==bound_native_environment(request),
            "Exact Root Release source and complete physical inputs differ")
    source_ref,current=source_snapshot(execution,request,"source-before")
    selected={p:{k:r[k] for k in ("bytes","sha256")} for p,r in current["files"].items()}
    qualified=K.json_ref(request["qualifiedSourceSnapshot"],pulse,64*MIB)
    require(qualified["schema"]=="pinkha-release-qualified-complete-source-v1"
            and qualified["commit"]==accepted["receipt"]["sourceCommit"]
            and qualified["tree"]==accepted["receipt"]["sourceTree"]
            and qualified["count"]==len(qualified["files"])
            and qualification["qualifiedSourceSnapshot"]==request["qualifiedSourceSnapshot"],
            "Root-qualified full original source snapshot required; compiler suffix census is not the whole tree")
    before=qualified["files"]
    require(all(before.get(p)==r for p,r in accepted["effective"]["files"].items()),
            "Whole qualified effective source does not contain every original actual compiler input")
    K.validate_source_delta(before,selected,qualification["approvedReleaseSourceFollowers"])
    generated_lock=(accepted["proof"]["applicationResolution"]["generatedLock"] if execution.application_mode
                    else accepted["proof"]["main56"]["generatedLock"])
    require(current["files"][K.LOCK_PATH]["sha256"]==generated_lock["sha256"],
            "Genuine qualified resolver output must already be committed before the fixed Release resolver")
    if execution.application_mode:
        require(K.read(execution.source/K.LOCK_PATH,4*MIB,pulse)==execution.release_application.lock_raw,
                "Whole committed current Application resolver output differs")
    K.exact_ref(request["exportOptions"],pulse,4*MIB)
    K.export_options_check(plistlib.loads(K.read(request["exportOptions"]["path"],4*MIB,pulse)),request)
    signer=module(execution.source/"Tools/MiniApps/owner_signing.py",OWNER_SIGNING_SHA,"release_original_owner_signing")
    owner=signer.verify(execution.source)
    decision=request["ownerDecision"]
    require(owner["team_id"]==decision["teamID"] and owner["bundle_ids"]==decision["bundleIDs"]
            and owner["native_app_group"]==decision["nativeAppGroup"]
            and owner["shared_app_group"]==decision["sharedAppGroup"]
            and owner["release_configuration"]=="Release-MiniAppsOwner",
            "Actual original owner declaration differs from final decision")
    K.verify_source_entitlements(execution.source,decision,request["expectedEntitlements"],pulse)
    require(qualification["ownerDecisionSHA256"]==request["ownerDecisionReceipt"]["sha256"],
            "Root final Bundle decision linkage differs")
    K.exact_ref(request["ownerDecisionReceipt"],pulse)
    source_input_maps(execution,request,"before")
    proof={"schema":"pinkha-owner-release-input-admission-v1","qualifiedProductProof":accepted["proof"],
           "rootQualification":request["rootQualification"],"source":source_ref,"ownerDeclaration":owner,
           "nativeBuildEnvironment":bound_native_environment(request),
           "releaseSourceFollowers":qualification["approvedReleaseSourceFollowers"],"originalOwnerVerifier":"76d7873f015e8bc4f242a3499c8a7c27a1713066"}
    if execution.application_mode:
        K.exact_ref(request["controls"]["appHelper"],pulse)
        execution.application_module.whole(K.read(request["controls"]["appHelper"]["path"],2*MIB,pulse),
                                           execution.application_module.HELPER)
        (execution.root/"dependency-work").mkdir(mode=0o700)
        proof.update(sourceMode="application-v1",historicalMain56Claimed=False,
                     originalProductReceipt=accepted["contract"]["app"]["receipt"],
                     currentApplicationInputDerivation=accepted["releaseInputDerivation"])
    else:
        resolution=accepted["custody"].json(accepted["receipt"]["main56Resolution"])
        original_spec=accepted["custody"].json(resolution["approvedInputSpecification"])
        helper=module(request["controls"]["appHelper"]["path"],APP_HELPER_SHA,"release_original_full56_helper")
        helper.SOURCE=execution.source
        helper.APP_DERIVED=execution.root/"dependency-work"
        helper.EVIDENCE=execution.root/"original-main56"
        helper.MAIN56_INPUTS=original_spec
        helper.RESOLVED_LOCK_SHA=current["files"][K.LOCK_PATH]["sha256"]
        helper.DEADLINE=execution.budget.deadline
        # Original whole checkout_proof/package_rows/validate_main56/read_regular/
        # physical/remaining/write remain unchanged. Only original command transport
        # is bound to the same sole73bb owner, with original names/argv retained.
        helper.text_command=lambda name,argv: execution.text(argv,name,60)
        helper.APP_DERIVED.mkdir(mode=0o700)
        execution.app_helper=helper
    return write(execution.root/"input-admission.json",proof),current

def preflight(execution,request):
    pulse=execution.budget.pulse;root=execution.root
    require(platform.system()=="Darwin" and platform.machine()=="arm64" and os.getuid()==501 and os.getgid()==20,
            "Existing Apple Silicon normal m1 environment required")
    require(os.environ.get("SSH_CONNECTION") and request["signingSession"]=="existing-pinned-ssh-m1",
            "Actual previously qualified pinned-SSH signing session required; no direct Sentinel signing")
    version=execution.text(["xcodebuild","-version"],"xcode-version")
    expected_xcode=request["toolchain"]["xcodeVersion"] if execution.application_mode else XCODE
    require(version+"\n"==expected_xcode,"Reviewed installed Xcode identity changed")
    if execution.application_mode:
        execution.release_application.actual_toolchain(version)
    helplog,_=execution.run(["xcodebuild","-help"],"xcode-help",60)
    helptext=K.read(helplog,2*MIB,pulse).decode()
    for text in ("app-store-connect","provisioningProfiles","signingCertificate","-disableAutomaticPackageResolution",
                 "-onlyUsePackageVersionsFromResolvedFile","-exportOptionsPlist","-archivePath"):
        require(text in helptext,"Actual installed archive/export interface missing: "+text)
    for name in ("env.sh","unlock.sh"):
        p=Path("/Users/m1/.config/apple-signing")/name
        meta=metadata(p)
        require(stat.S_ISREG(meta["st_mode"]) and meta["st_uid"]==501
                and not meta["st_mode"]&0o022,"Existing protected signing helper required")
    # Fixed original helper sequence. No tracing, credential values or key export.
    shell='set +x; source "$HOME/.config/apple-signing/env.sh"; "$HOME/.config/apple-signing/unlock.sh"; exec /usr/bin/security find-identity -v -p codesigning'
    log,_=execution.run(["/bin/bash","-c",shell],"existing-signing-session",60)
    identity=K.read(log,2*MIB,pulse).decode()
    require(K.CERTIFICATE in identity and "Apple Distribution:" in identity and "CSSMERR" not in identity,
            "Existing valid Apple Distribution identity not available")
    result={}
    for index,target in enumerate(K.TARGETS):
        row=request["profiles"][target]
        K.exact_ref(row["installedCMS"],pulse,2*MIB)
        allowed=("/Users/m1/Library/MobileDevice/Provisioning Profiles/",
                 "/Users/m1/Library/Developer/Xcode/UserData/Provisioning Profiles/")
        require(any(row["installedCMS"]["path"].startswith(p) for p in allowed),"Profile must already be in an original installation location")
        K.exact_ref(row["qualification"],pulse,16*MIB)
        output=root/"private-profile-plists"/(str(index)+".plist");output.parent.mkdir(mode=0o700,exist_ok=True)
        execution.run(["security","cms","-D","-i",row["installedCMS"]["path"],"-o",output],"profile-"+str(index),30)
        profile=plistlib.loads(K.read(output,2*MIB,pulse))
        result[target]=K.profile_check(profile,row,request["ownerDecision"],target)
    return write(root/"profile-preflight-summary.json",result)

def release_build_options(execution, request):
    profile_variables = {
        "Anytype": "PINKHA_OWNER_APP_PROFILE",
        "AnytypeShareExtension": "PINKHA_OWNER_SHARE_PROFILE",
        "AnytypeNotificationServiceExtension": "PINKHA_OWNER_NOTIFICATION_PROFILE",
        "AnytypeWidgetExtension": "PINKHA_OWNER_WIDGET_PROFILE",
    }
    profile_uuids = {target: request["profiles"][target]["uuid"] for target in K.TARGETS}
    require(len({uuid.lower() for uuid in profile_uuids.values()}) == len(K.TARGETS),
            "Each owner target requires a distinct provisioning profile UUID")
    profile_overrides = [f"{profile_variables[target]}={uuid}" for target, uuid in profile_uuids.items()]
    return [
        "-configuration", "Release-MiniAppsOwner", "-sdk", "iphoneos",
        "-clonedSourcePackagesDirPath", execution.root / "dependency-work/SourcePackages",
        "-disableAutomaticPackageResolution", "-onlyUsePackageVersionsFromResolvedFile",
        "-hideShellScriptEnvironment",
        "DEVELOPMENT_TEAM=" + K.TEAM, "CODE_SIGN_STYLE=Manual", "CODE_SIGN_IDENTITY=" + K.CERTIFICATE,
        "MARKETING_VERSION=" + request["version"], "CURRENT_PROJECT_VERSION=" + request["build"],
        "ARCHS=arm64", "ONLY_ACTIVE_ARCH=NO", *profile_overrides,
    ]


def archive_command(execution, request):
    root = execution.root
    return [
        "xcodebuild", "-project", execution.source / "Anytype.xcodeproj", "-scheme", "Anytype",
        "-destination", "generic/platform=iOS", "-derivedDataPath", root / "derived",
        "-archivePath", root / "Anytype.xcarchive", "-resultBundlePath", root / "archive.xcresult",
        *release_build_options(execution, request), "archive",
    ]

def build_settings(execution,request):
    # The scheme query can omit embedded extension settings. Target mode queries
    # every signed bundle and requires its own output roots instead of DerivedData.
    targets = [arg for target in K.TARGETS for arg in ("-target", target)]
    settings_root = execution.root / "settings-work"
    argv = [
        "xcodebuild", "-project", execution.source / "Anytype.xcodeproj", *targets,
        *release_build_options(execution, request),
        f"OBJROOT={settings_root / 'intermediates'}", f"SYMROOT={settings_root / 'products'}",
        f"SHARED_PRECOMPS_DIR={settings_root / 'precompiled'}", "-showBuildSettings", "-json",
    ]
    original_environment=execution.commands.environment
    allowed=BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)|({"PYTHONDONTWRITEBYTECODE"} if execution.application_mode else set())
    execution.commands.environment={k:v for k,v in original_environment.items() if k in allowed}
    try: log,_=execution.run(argv,"effective-release-settings",120)
    finally: execution.commands.environment=original_environment
    value=K.build_settings_check(K.build_settings_from_log(K.read(log,16*MIB,execution.budget.pulse)),request)
    return write(execution.root/"effective-release-settings.json",value)

def verify_bundle(execution,request,app,phase):
    pulse=execution.budget.pulse;root=execution.root
    identities=K.bundle_identity(app,request,pulse)
    inventory=K.code_inventory(app,request["limits"],pulse)
    minimum_proof=K.binary_minimum_os_check(app,identities,inventory,pulse)
    primary={str(Path(row["executable"]).relative_to(app)):str(Path(row["path"]).relative_to(app)) for row in identities.values()}
    for rel in inventory["codeBundles"]:
        p=Path(app)/rel
        if p.suffix==".framework":
            info_path=p/"Info.plist"
            require(info_path.resolve(strict=True).is_relative_to(app),"Framework Info.plist escaped app")
            info=plistlib.loads(K.read(info_path,4*MIB,pulse))
            executable=info.get("CFBundleExecutable")
            K.relative(executable)
            actual=(p/executable).resolve(strict=True)
            require(actual.is_relative_to(app) and actual.is_file(),"Framework binary escaped app")
            primary[str(actual.relative_to(app))]=rel
    objects={}
    for rel,arches in inventory["binaries"].items():
        obj=primary.get(rel,rel)
        require(obj not in objects,"Ambiguous binary ownership")
        objects[obj]={"binary":rel,"architectures":arches}
    require(set(primary)<=set(inventory["binaries"]),"Every bundle executable must be a genuine admitted binary")
    require(len(objects)<=request["limits"]["maxCodeObjects"],"Signature object count")
    reports={};requirement='anchor apple generic and certificate leaf[subject.OU] = "'+K.TEAM+'"'
    for index,(relative,row) in enumerate(sorted(objects.items())):
        code=Path(app) if relative=="." else Path(app)/relative
        base=phase+"-code-"+str(index)
        execution.run(["codesign","--verify","--strict","-R="+requirement,code],base+"-verify",60)
        directory=root/"signature-originals"/phase/str(index);directory.mkdir(parents=True,mode=0o700)
        prefix=directory/"certificate"
        log,_=execution.run(["codesign","--display","--verbose=4","--entitlements","-","--xml",
                             "--extract-certificates="+str(prefix),code],base+"-display",60)
        cert=K.read(str(prefix)+"0",MIB,pulse)
        require(hashlib.sha1(cert).hexdigest().upper()==K.CERTIFICATE,"Actual embedded leaf certificate differs")
        signed=K.plist_from_display(K.read(log,4*MIB,pulse),allow_empty=True)
        target=next((t for t,x in identities.items() if Path(x["path"])==code),None)
        profile_summary=None
        if target is not None:
            embedded=code/"embedded.mobileprovision";record=request["profiles"][target]
            original=K.file_ref(embedded,2*MIB,pulse)
            require(original["sha256"]==record["installedCMS"]["sha256"]
                    and original["bytes"]==record["installedCMS"]["bytes"],
                    "Archive/export embedded profile differs from exact target mapping")
            decoded=directory/"embedded-profile.plist"
            execution.run(["security","cms","-D","-i",embedded,"-o",decoded],base+"-profile",30)
            profile=plistlib.loads(K.read(decoded,2*MIB,pulse))
            profile_summary=K.profile_check(profile,record,request["ownerDecision"],target)
            K.entitlement_check(signed,profile,request["expectedEntitlements"][target],request["ownerDecision"],target)
        else:
            require(not signed,"Embedded frameworks/libraries must not introduce independent entitlements")
        reports[relative]={**row,"signatureVerified":True,"certificateSHA1":K.CERTIFICATE,
                           "signedEntitlements":signed,"profile":profile_summary}
    require(K.code_inventory(app,request["limits"],pulse)==inventory,"Signed bundle changed during independent verification")
    proof={"schema":"pinkha-owner-release-bundle-verification-v1","phase":phase,
           "mainBundle":request["ownerDecision"]["bundleIDs"]["Anytype"],
           "version":request["version"],"build":request["build"],
           "targets":{t:{"bundleID":x["info"]["CFBundleIdentifier"],"executable":x["executable"]} for t,x in identities.items()},
           "codeObjects":reports,"completeInventory":inventory,"allEmbeddedCodeVerified":True,
           "perTargetMinimumOS":minimum_proof}
    return write(root/(phase+"-bundle-verification.json"),proof),proof

def binding(request):
    fields=("source","ownerDecision","ownerDecisionReceipt","rootQualification","qualifiedProducts",
            "effectiveInputs","nativeBuildEnvironment","qualifiedSourceSnapshot","sdkImporter","exportOptions","profiles","expectedEntitlements","version","build","certificateSHA1")
    if request.get("sourceMode")=="application-v1":
        fields+=("sourceMode","toolchain","releaseApplication","controls")
    raw=json.dumps({k:request[k] for k in fields},sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()

def qualify_prior(execution,request):
    prior=K.json_ref(request["priorPhase"],execution.budget.pulse,64*MIB)
    required=("PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA" if request["phase"]=="asc-validation" else
              "UPLOAD_AND_STATUS_COMMANDS_EXIT0_ROOT_PROCESSING_QUALIFICATION_PENDING" if request["phase"]=="asc-internal-delivery"
              else "PASS_OWNER_RELEASE_ASC_VALIDATION")
    require(prior["status"]==required and prior["bindingSHA256"]==binding(request)
            and prior["cleanup"]["status"]=="PASS" and prior["sourceUnchanged"] is True,
            "Original successful previous phase and identical Release binding required")
    K.exact_ref(prior["request"],execution.budget.pulse)
    old=K.json_ref(prior["request"],execution.budget.pulse)
    require(binding(old)==binding(request),"Previous request identity differs")
    require(prior["commands"],"Original previous phase commands required")
    for row in prior["commands"]:
        actual=K.json_ref(row["originalResult"],execution.budget.pulse,8*MIB)
        require(actual==row["outcome"] and actual["exitCode"]==0 and actual["status"]=="PASS_COMMAND"
                and actual["ownedGroupObservationStatus"]=="ABSENT_ESRCH" and not actual["cleanupErrors"],
                "Previous original process outcome not accepted")
        K.exact_ref(row["originalLog"],execution.budget.pulse,request["limits"]["maxLogBytes"])
    K.exact_ref(prior["ipa"],execution.budget.pulse,request["limits"]["maxArchiveBytes"])
    return prior

def asc_command(request,argv):
    asc=request["asc"]
    fixed=["xcrun","altool"]+list(map(str,argv))+["--api-key",asc["apiKeyID"],"--api-issuer",asc["issuerID"],
                                               "--output-format","json"]
    # Only identifiers enter this fixed argv. The existing environment points the
    # original tool to its protected private key; its contents are never read.
    return ["/bin/bash","-c",'set +x; source "$HOME/.config/apple-signing/env.sh"; exec '+shlex.join(fixed)]


def complete_internal_delivery(execution,request,receipt,prior):
    original=Path(__file__).with_name("asc_internal_delivery.py")
    post=module(original,POST_UPLOAD_SHA,"owner_exact_internal_delivery")
    require(request["postUpload"]["releaseBindingSHA256"]==binding(request),"Post-upload Release binding differs")
    # Verify the new semantic/identity gates before sourcing the existing private environment.
    old=K.json_ref(prior["request"],execution.budget.pulse)
    p=request["postUpload"]
    absence=K.json_ref(old["asc"]["duplicateBuildQualification"],execution.budget.pulse)
    legal=K.json_ref(p["exportCompliance"]["qualification"],execution.budget.pulse)
    group=K.json_ref(p["existingInternalGroup"]["qualification"],execution.budget.pulse)
    post.upload_facts(request,prior,old,absence,K.json_ref(p["rootQualification"],execution.budget.pulse),legal,group)
    for row in (absence["originalAppleResponse"],legal["decisionEvidence"],group["originalAppleResponse"],
                request["controls"]["originalASCAuth"]):
        K.exact_ref(row,execution.budget.pulse,32*MIB)
    raw=K.read(original,2*MIB,execution.budget.pulse)
    require(hashlib.sha256(raw).hexdigest()==POST_UPLOAD_SHA,"Internal-delivery control changed")
    control=write(execution.root/"asc_internal_delivery.original.py",raw)
    receipt["internalDeliveryControl"]=control
    target=execution.root/"asc-internal-delivery"
    parent=write(execution.root/"post-upload.parent-admission.json",{
      "schema":"pinkha-owner-post-upload-parent-admission-v1","status":"PASS_CURRENT_RELEASE_SOURCE_PROFILE_IPA_ADMISSION",
      "request":receipt["request"],"priorUpload":request["priorPhase"],"ipa":prior["ipa"],"releaseBindingSHA256":binding(request),
      "runner":receipt["controller"],"sourceAdmission":receipt["admission"],"profilePreflight":receipt["profilePreflight"],
      "ipaVerification":receipt["ipaVerification"],"ipaExtraction":receipt["ipaExtraction"],"internalDeliveryControl":control})
    post.parent_admission(K.json_ref(parent,execution.budget.pulse),request,receipt["request"],request["priorPhase"])
    receipt["postUploadParentAdmission"]=parent
    command=["/opt/homebrew/opt/python@3.12/bin/python3.12","-B",control["path"],
             "--request",receipt["request"]["path"],"--request-sha256",receipt["request"]["sha256"],"--output",str(target),
             "--parent-admission",parent["path"],"--parent-admission-sha256",parent["sha256"]]
    # Same existing owner environment and auth key. No credential is printed, relocated or passed in argv.
    argv=["/bin/bash","-c",'set +x; source "$HOME/.config/apple-signing/env.sh"; exec '+shlex.join(command)]
    log,result=execution.run(argv,"asc-internal-delivery",request["limits"]["processingSeconds"],checked=False)
    receipt["internalDelivery"]=K.file_ref(target/"receipt.json",64*MIB,execution.budget.pulse)
    actual=K.json_ref(receipt["internalDelivery"],execution.budget.pulse,64*MIB)
    require(actual["schema"]=="pinkha-owner-asc-internal-delivery-receipt-v1"
            and actual["request"]["sha256"]==receipt["request"]["sha256"],
            "Original internal-delivery receipt identity differs")
    receipt["testFlightProcessingAccepted"]=actual["testFlightProcessingAccepted"]
    receipt["internalGroupAvailabilityVerified"]=actual["internalGroupAvailabilityVerified"]
    receipt["publicAppStoreSubmission"]=False
    if actual["status"] in (post.SUCCESS,post.PENDING):
        require(actual["binding"]["releaseBindingSHA256"]==binding(request),"Internal-delivery binding differs")
    if actual["status"]==post.SUCCESS:
        require(result["exitCode"]==0 and result["status"]=="PASS_COMMAND"
                and actual["internalGroupAvailabilityVerified"] is True
                and actual["publicOrExternalDeliveryPerformed"] is False,"Genuine internal delivery did not close successfully")
        receipt["status"]=post.SUCCESS
    elif actual["status"]==post.PENDING:
        require(result["exitCode"]==2 and actual["internalGroupAvailabilityVerified"] is False,
                "Pending Apple state must retain its literal non-successful outcome")
        receipt["status"]=post.PENDING
    else:
        raise ValueError("Original internal-delivery phase failed; whole receipt/commands retained")

def run_phase(execution,request,receipt):
    admission_ref,before=admission(execution,request);receipt["admission"]=admission_ref
    profile_preflight=preflight(execution,request);receipt["profilePreflight"]=profile_preflight
    if execution.application_mode:
        receipt.update(sourceMode="application-v1",historicalMain56Claimed=False,
                       applicationToolchain=execution.release_application.toolchain)
    if request["phase"]=="archive-export":
        require(not (execution.root/"Anytype.xcarchive").exists(),"Fresh archive only; no overwrite/retry")
        execution.run(["xcodebuild","-resolvePackageDependencies","-project",execution.source/"Anytype.xcodeproj",
          "-scheme","Anytype","-clonedSourcePackagesDirPath",execution.root/"dependency-work/SourcePackages",
          "-onlyUsePackageVersionsFromResolvedFile"],
          "release-application-resolve" if execution.application_mode else "release-full56-resolve",request["limits"]["resolveSeconds"])
        lock=execution.source/K.LOCK_PATH
        lock_sha=execution.release_application.resolved_lock_sha if execution.application_mode else execution.app_helper.RESOLVED_LOCK_SHA
        require(K.file_ref(lock)["sha256"]==lock_sha,
                "Release resolver changed the actual qualified lock; stop before compilation")
        if execution.application_mode:
            receipt["beforeReleaseCheckouts"]=execution.release_application.checkouts("after-resolve")
            receipt["packageApprovalsBefore"]=execution.release_application.public_approvals("before-archive")
        else:
            execution.app_helper.checkout_proof("before-release")
            receipt["beforeReleaseCheckouts"]=K.file_ref(execution.app_helper.EVIDENCE/"main56-checkouts-before-release.json")
        receipt["effectiveBuildSettings"]=build_settings(execution,request)
        execution.run(archive_command(execution,request),"archive",request["limits"]["archiveSeconds"])
        if execution.application_mode:
            receipt["afterReleaseCheckouts"]=execution.release_application.checkouts("after-app")
            receipt["packageApprovalsAfter"]=execution.release_application.public_approvals("after-archive")
        else:
            execution.app_helper.checkout_proof("after-release")
            receipt["afterReleaseCheckouts"]=K.file_ref(execution.app_helper.EVIDENCE/"main56-checkouts-after-release.json")
        archive=execution.root/"Anytype.xcarchive"
        info=plistlib.loads(K.read(archive/"Info.plist",4*MIB,execution.budget.pulse))
        properties=info["ApplicationProperties"]
        require(properties["CFBundleIdentifier"]==request["ownerDecision"]["bundleIDs"]["Anytype"]
                and properties["CFBundleShortVersionString"]==request["version"]
                and properties["CFBundleVersion"]==request["build"],"Archive identity/version/build differs")
        application=archive/"Products"/K.relative(properties["ApplicationPath"])
        K.physical(application,directory=True)
        require(application.is_relative_to(archive/"Products/Applications"),"Archive application escaped original Products")
        receipt["archiveVerification"],archive_proof=verify_bundle(execution,request,application,"archive")
        receipt["archiveInventory"]=write(execution.root/"archive-inventory.json",K.inventory_tree(archive,request["limits"],execution.budget.pulse))
        execution.run(["xcodebuild","-exportArchive","-archivePath",archive,"-exportPath",execution.root/"export",
                       "-exportOptionsPlist",request["exportOptions"]["path"]],"export",request["limits"]["exportSeconds"])
        ipas=list((execution.root/"export").glob("*.ipa"));require(len(ipas)==1,"One actual exported IPA required")
        ipa=ipas[0];receipt["ipa"]=K.file_ref(ipa,request["limits"]["maxArchiveBytes"],execution.budget.pulse)
    else:
        prior=qualify_prior(execution,request);receipt["priorPhase"]=request["priorPhase"]
        receipt["ipa"]=prior["ipa"];ipa=Path(prior["ipa"]["path"])
    extracted=K.safe_ipa_extract(ipa,execution.root/"verified-ipa",request["limits"],execution.budget.pulse)
    receipt["ipaExtraction"]=write(execution.root/"ipa-member-inventory.json",extracted)
    receipt["ipaVerification"],ipa_proof=verify_bundle(execution,request,Path(extracted["app"]),"ipa")
    if request["phase"]=="archive-export":
        require(set(archive_proof["codeObjects"])==set(ipa_proof["codeObjects"]),"Export lost/added embedded code")
        for path,row in archive_proof["codeObjects"].items():
            other=ipa_proof["codeObjects"][path]
            require(row["architectures"]==other["architectures"]
                    and row["signedEntitlements"]==other["signedEntitlements"],
                    "Export changed binary UUID/platform or effective entitlements")
        receipt["status"]="PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA"
    elif request["phase"]=="asc-validation":
        execution.run(asc_command(request,["--validate-app",ipa]),"asc-validate",request["limits"]["validationSeconds"])
        receipt["status"]="PASS_OWNER_RELEASE_ASC_VALIDATION"
    elif request["phase"]=="asc-internal-delivery":
        complete_internal_delivery(execution,request,receipt,prior)
    else:
        absent=K.json_ref(request["asc"]["duplicateBuildQualification"],execution.budget.pulse,8*MIB)
        require(absent["schema"]=="pinkha-owner-asc-build-absence-v1" and absent["status"]=="VERIFIED_ABSENT"
                and absent["bundleID"]==request["ownerDecision"]["bundleIDs"]["Anytype"]
                and absent["appID"]==request["asc"]["appID"] and absent["version"]==request["version"]
                and absent["build"]==request["build"] and absent["openDelivery"] is False
                and 0<=time.time()-absent["observedAtUnix"]<=900,"Fresh exact no-duplicate owner qualification required")
        K.exact_ref(absent["originalAppleResponse"],execution.budget.pulse,8*MIB)
        execution.run(asc_command(request,["--upload-package",ipa,"--wait"]),"asc-upload",request["limits"]["uploadSeconds"])
        execution.run(asc_command(request,["--build-status","--apple-id",request["asc"]["appID"],
          "--bundle-version",request["build"],"--bundle-short-version-string",request["version"],
          "--platform","ios","--wait"]),"asc-processing",request["limits"]["processingSeconds"])
        receipt["status"]="UPLOAD_AND_STATUS_COMMANDS_EXIT0_ROOT_PROCESSING_QUALIFICATION_PENDING"
        receipt["testFlightProcessingAccepted"]=False
    after_ref,after=source_snapshot(execution,request,"source-after")
    require(before==after,"Archive/export/ASC phase modified tracked source")
    receipt["sourceAfter"]=after_ref;receipt["sourceUnchanged"]=True
    receipt["effectiveInputsAfter"]=source_input_maps(execution,request,"after")
    receipt["ipaAfter"]=K.file_ref(ipa,request["limits"]["maxArchiveBytes"],execution.budget.pulse)
    require(receipt["ipaAfter"]==receipt["ipa"],"Original exported IPA changed during validation")
    return receipt

def main():
    global K
    parser=argparse.ArgumentParser()
    parser.add_argument("--request",required=True,type=Path);parser.add_argument("--request-sha256",required=True)
    args=parser.parse_args()
    K=module(Path(__file__).with_name("release_contracts.py"),CONTRACTS_SHA,"owner_release_contracts")
    original=K.read(K.physical(args.request),32*MIB)
    require(hashlib.sha256(original).hexdigest()==args.request_sha256,"Pinned activation request differs")
    request=K.ready_request(json.loads(original))  # Refuses the shipped inactive request before output/locks/children.
    bound_native_environment(request)  # Refuse absent/different selectors before output/locks/children.
    require(request.get("sourceMode","packages-v1") in ("packages-v1","application-v1"),"Explicit supported Release input mode")
    application_module=None
    if request.get("sourceMode")=="application-v1":
        application_module=module(Path(__file__).with_name("release_application_inputs.py"),APPLICATION_RELEASE_SHA,
                                  "owner_release_current_application_inputs")
        application_module.validate_request(request)
        require(os.environ.get("DEVELOPER_DIR")==request["toolchain"]["developerDir"],
                "Explicit current Release parent developer selection required before admission")
    if request["phase"]=="asc-internal-delivery":
        post=module(Path(__file__).with_name("asc_internal_delivery.py"),POST_UPLOAD_SHA,"owner_internal_delivery_admission")
        post.selection(request)
        require(request["postUpload"]["releaseBindingSHA256"]==binding(request),"Exact prior upload/source binding required")
    source=K.physical(request["source"]["root"],directory=True)
    root=Path(request["outputRoot"]);require(root.is_absolute() and not root.exists(),"Fresh exact output namespace required")
    require(root.parent.resolve(strict=True)==root.parent and root.name.startswith("pinkha-owner-release-"),"Owned output prefix required")
    limits=request["limits"];fresh=shutil.disk_usage(root.parent).free
    admission_bytes=limits["liveFloorBytes"]+limits["concurrentReserveBytes"]+limits["ownedGrowthBytes"]
    print(json.dumps({"phase":"before-admission","freeBytes":fresh,"required":admission_bytes,
                      "ownedGrowthCap":limits["ownedGrowthBytes"],"ready":True}),flush=True)
    require(fresh>=admission_bytes,"Actual next Release phase does not fit its reviewed bound")
    os.umask(0o077);root.mkdir(mode=0o700);(root/"temporary").mkdir(mode=0o700)
    budget=Budget(root,limits);owner=module(request["controls"]["owner"]["path"],OWNER_SHA,"owner_release_original73bb")
    execution=Execution(owner,budget,root,source)
    execution.application_module=application_module
    execution.bind_environment(request)
    receipt={"schema":"pinkha-owner-release-phase-receipt-v1","status":"FAIL","phase":request["phase"],
             "bindingSHA256":binding(request),"archiveSigningAcceptance":False,"testFlightProcessingAccepted":False,
             "publicAppStoreSubmission":False,"sourceUnchanged":False,"commands":[]}
    receipt["request"]=write(root/"request.original.json",original)
    receipt["controller"]=write(root/"run_owner_release.original.py",K.read(Path(__file__),2*MIB))
    receipt["contracts"]=write(root/"release_contracts.original.py",K.read(Path(__file__).with_name("release_contracts.py"),2*MIB))
    locks=[]
    def cancelled(signum,frame):
        execution.commands.cancelled=True
        raise KeyboardInterrupt("Owned Release phase cancelled: "+str(signum))
    old_handlers={s:signal.signal(s,cancelled) for s in (signal.SIGTERM,signal.SIGINT)}
    # Whole archive/IPA files need their explicit file bound. Log bound is sampled
    # by Budget inside original73bb's loop. No compiler memory cap is fabricated.
    resource.setrlimit(resource.RLIMIT_FSIZE,(limits["maxFileBytes"],limits["maxFileBytes"]))
    try:
        for name in LOCKS:
            p=Path(name);before=metadata(p)
            require(stat.S_ISREG(before["st_mode"]) and before["st_uid"]==501 and before["st_gid"]==20
                    and before["st_size"]==0,"Original lock identity/shape required")
            fd=os.open(p,os.O_RDWR|getattr(os,"O_NOFOLLOW",0))
            try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BaseException: os.close(fd);raise
            locks.append((p,fd,before))
        run_phase(execution,request,receipt)
    except BaseException as e:
        receipt["status"]="FAIL"
        receipt["firstFailure"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
    finally:
        receipt["commands"]=execution.rows
        receipt["cleanup"]=closure(execution)
        receipt["locks"]=[]
        for p,fd,before in reversed(locks):
            try:
                after=metadata(p);require(before==after,"Existing lock metadata changed")
                receipt["locks"].append({"path":str(p),"before":before,"after":after,"unchanged":True})
            except BaseException as e:
                receipt["cleanup"]["status"]="FAIL";receipt["locks"].append({"path":str(p),"error":str(e)})
            finally: fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
        for sig,handler in old_handlers.items(): signal.signal(sig,handler)
        if receipt["cleanup"]["status"]!="PASS": receipt["status"]="FAIL"
        receipt["knownGroupsClosed"]=receipt["cleanup"]["status"]=="PASS"
        receipt["durationSeconds"]=time.monotonic()-budget.start
        receipt["minimumFreeBytes"]=budget.minimum;receipt["lastOwnedAllocatedBytes"]=budget.allocated
        receipt["freeBytesAfter"]=shutil.disk_usage(root).free
        try:
            receipt["terminalResolvedLockOriginal"]=write(root/"terminal-resolved-lock.original.json",
                                                         K.read(source/K.LOCK_PATH,4*MIB))
        except BaseException as e:
            receipt["terminalResolvedLockRetentionError"]={"type":type(e).__name__,"message":str(e)}
            if receipt["status"]!="FAIL": receipt["status"]="FAIL_TERMINAL_LOCK_RETENTION"
        receipt["archiveSigningAcceptance"]=receipt["status"]=="PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA"
        receipt["allArtifactsRetained"]=True
        original_ref=write(root/"receipt.json",receipt)
        print(json.dumps({"status":receipt["status"],"receipt":original_ref,"knownGroupsClosed":receipt["knownGroupsClosed"]}),flush=True)
    return 0 if receipt["status"] in ("PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA","PASS_OWNER_RELEASE_ASC_VALIDATION",
        "UPLOAD_AND_STATUS_COMMANDS_EXIT0_ROOT_PROCESSING_QUALIFICATION_PENDING","PASS_OWNER_RELEASE_INTERNAL_TESTFLIGHT") else 1

if __name__=="__main__":
    raise SystemExit(main())
