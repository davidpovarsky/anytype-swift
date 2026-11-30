"""Hosted boundary around the whole original mounted command and budget owners."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import time
import uuid
from hosted_context import require, physical, stable, write, sha, mac_memory, MIB, GIB, PROTECTED

# These are original source-derived maxima without the 2*N binary reads. The
# new route adds one bounded authentic ditto extraction and one owned-device
# observation. Every original method and command timeout remains unchanged.
PROFILE_BOUNDS = {
    "mounted-eight": {"fixedSeconds": 14190, "fixedCommands": 70, "methods": 8},
    "heart-files-and-isolation": {"fixedSeconds": 11190, "fixedCommands": 55, "methods": 5},
    "any-files-and-account-isolation": {"fixedSeconds": 6930, "fixedCommands": 40, "methods": 2},
}

def timing_admission(request):
    selected = PROFILE_BOUNDS[request["profile"]]
    p = request["resources"]
    binaries = request["qualifiedAppMachOInventory"]
    require(isinstance(binaries, dict) and 0 < len(binaries) <= 80,
            "The actual whole qualified App Mach-O inventory is unbound")
    for name, row in binaries.items():
        require(isinstance(name,str) and name and not name.startswith("/") and ".." not in Path(name).parts
                and type(row["bytes"]) is int and row["bytes"] >= 32
                and re.fullmatch(r"[0-9a-f]{64}",row["sha256"]), "Exact whole App binary rows required")
    child_seconds = selected["fixedSeconds"] + 180 * len(binaries) + 180 + 60
    commands = selected["fixedCommands"] + 2 * len(binaries) + 2
    # The unchanged owner polls its child once per second, then allows the
    # original finite 2.55-second group observation sequence and one wait.
    # Include five seconds per direct command plus the 26-second terminal
    # closure reservation; no successful-child timeout is consumed by these.
    owner_overhead = 5 * commands + 26
    total = child_seconds + owner_overhead + p["inputSeconds"] + p["controllerReserveSeconds"]
    require(total <= p["phaseSeconds"] and commands <= p["maximumDirectCommands"],
            "Complete original child-time envelope does not fit this hosted job; no timeout is shortened")
    return {"profile":request["profile"], "actualBoundBinaryCount":len(binaries),
            "declaredChildTimeoutSum":child_seconds, "directCommands":commands,
            "originalOwnerClosureAllowanceSeconds":owner_overhead,
            "inputSeconds":p["inputSeconds"],"controllerReserveSeconds":p["controllerReserveSeconds"],
            "totalAdmittedSeconds":total, "phaseSeconds":p["phaseSeconds"],
            "cleanupSeconds":600, "originalMaximumBinaryCount":80,
            "originalRuntimeTimeoutsChanged":False, "historicalScalewayCapacityClaimed":False}

def allocation_admission(request):
    basis = request["resources"]["allocationBasis"]
    names = {"originalPackedArtifacts", "wholeExpandedArtifactMembers", "completeAppProductsAndClone",
             "completeCompanionAndClone", "ownedSimulator", "allXCResultsAndAttachments",
             "allPrivateWitnesses", "checkoutsAndControls", "receiptsAndTransport"}
    require(set(basis)==names and all(type(n) is int and n>0 for n in basis.values()),
            "Every actual product allocation or explicit runtime cap must be bound")
    artifacts=request["inputs"]["artifacts"]
    require(set(artifacts)=={"appEvidence","appProducts","companionEvidence"},
            "Exactly the actual two App artifacts and original companion envelope are required")
    require(basis["originalPackedArtifacts"] >= sum(x["download"]["bytes"] for x in artifacts.values()),
            "All whole original ZIPs must fit")
    require(basis["wholeExpandedArtifactMembers"] >= sum(r.get("bytes",0) for x in artifacts.values() for r in x["members"]),
            "Complete retained artifact members must fit")
    product_rows=request["inputs"]["productTar"]["members"]
    companion_rows=request["inputs"]["companionZip"]["members"]
    require(isinstance(product_rows,list) and product_rows and isinstance(companion_rows,list) and companion_rows,
            "Whole actual inner App/UI tar and companion ZIP memberships remain unbound")
    def allocated_rows(rows):
        result=0
        named={row["name"]:row for row in rows if "name" in row}
        for row in rows:
            links=set()
            while row.get("kind")=="hardlink":
                link=row["linkname"]
                require(link in named and link not in links,"Actual product hardlink allocation target is invalid")
                links.add(link);row=named[link]
            size=row["bytes"]
            require(type(size) is int and size>=0,"Actual member sizes must be nonnegative")
            # Conservative 16-KiB allocation blocks, plus a metadata block per
            # member. Count every hardlink's full original target bytes too:
            # the original owner's st_blocks walk counts each named entry.
            # Both complete original products and their clones count.
            result+=((size+16383)//16384+1)*16384
        return result
    require(basis["wholeExpandedArtifactMembers"]>=sum(allocated_rows(x["members"]) for x in artifacts.values()),
            "All retained artifact members and their allocation metadata must fit")
    require(basis["completeAppProductsAndClone"]>=2*allocated_rows(product_rows)
            and basis["completeCompanionAndClone"]>=2*allocated_rows(companion_rows),
            "Whole actual products and their independent clones are not fully allocated")
    require(basis["checkoutsAndControls"] >= 64*MIB and basis["receiptsAndTransport"] >= 64*MIB,
            "Both literal checkouts and control/receipt space require explicit allowance")
    require(sum(basis.values())==request["resources"]["maximumOwnedBytes"], "Whole owned capacity arithmetic differs")
    require(request["resources"]["allocationStatus"]=="ROOT_BOUND_ACTUAL_PRODUCTS_AND_EXPLICIT_RUNTIME_CAPS",
            "Unqualified estimates cannot activate the hosted owner")
    return sum(basis.values())

class HostedBudget:
    def __init__(self, original):
        self.original=original
        self.cleanup_started=False
        self.blocked=None
        self.last_memory=0.0
        self.minimum_memory=None
    def __getattr__(self,name):
        return getattr(self.original,name)
    def begin_cleanup(self):
        if not self.cleanup_started:
            self.cleanup_started=True
            self.original.cleanup_deadline=min(self.original.cleanup_deadline,time.monotonic()+600)
            signal.setitimer(signal.ITIMER_REAL,max(0.01,self.original.cleanup_deadline-time.monotonic()))
    def pulse(self,label,cleanup=False):
        if cleanup:
            self.begin_cleanup()
        value=self.original.pulse(label,cleanup)
        if not cleanup and time.monotonic()-self.last_memory>=5:
            memory=mac_memory()
            self.last_memory=time.monotonic()
            self.minimum_memory=memory["availableBytes"] if self.minimum_memory is None else min(self.minimum_memory,memory["availableBytes"])
            require(memory["availableBytes"]>=256*MIB,"Hosted available memory dropped below the existing live floor")
        return value

class HostedCalls:
    def __init__(self, original, budget, root, fixture, methods, developer_directory):
        self.original,self.budget,self.root,self.fixture=original,budget,root,fixture
        self.methods=methods
        self.owned_uuid=None
        # 73bb deliberately names its original Mac Xcode path. The unchanged
        # owner object remains authoritative. Its exact hosted developer input
        # and one owned temporary directory are the only child-value changes.
        child_environment=self.original.commands.environment
        require(child_environment["DEVELOPER_DIR"]=="/Applications/Xcode.app/Contents/Developer"
                and isinstance(developer_directory,str) and developer_directory.startswith("/Applications/Xcode")
                and developer_directory.endswith(".app/Contents/Developer"),
                "Original child developer path or exact hosted binding differs")
        require(not any(name in ("GH_TOKEN","GITHUB_TOKEN","ACTIONS_RUNTIME_TOKEN","ACTIONS_ID_TOKEN_REQUEST_TOKEN")
                        or name.endswith(("_TOKEN","_PASSWORD","_SECRET")) for name in child_environment),
                "Transport credentials must be removed before the original child owner is constructed")
        before=dict(child_environment)
        temporary=physical(self.root/"tmp",True)
        require(temporary.stat().st_uid==os.getuid(),"Original children need an owned physical temporary root")
        child_environment["DEVELOPER_DIR"]=developer_directory
        child_environment["TMPDIR"]=str(temporary)
        changed={"DEVELOPER_DIR","TMPDIR"}
        require({k:v for k,v in child_environment.items() if k not in changed}
                =={k:v for k,v in before.items() if k not in changed},
                "No other original child environment value may change")
        self.environmentBinding={"changedKeys":sorted(changed),
                                 "originalValues":{key:before.get(key) for key in changed},
                                 "hostedValues":{key:child_environment[key] for key in changed},
                                 "otherValuesUnchanged":True,"temporaryRootIncludedInOwnedBudget":True,
                                 "credentialValuesRetained":False}
    def __getattr__(self,name):
        return getattr(self.original,name)
    def run(self,argv,label,timeout=120,*,checked=True,cleanup=False):
        argv=list(map(str,argv))
        unresolved=[g for g in self.commands.groups if g not in self.commands.absent_groups]
        require(not unresolved and self.budget.blocked is None,"No later child after unresolved original group ownership")
        if cleanup:
            self.budget.begin_cleanup()
        self.budget.pulse("hosted-owned-command:"+label,cleanup)
        end=self.budget.cleanup_deadline if cleanup else self.budget.deadline
        require(end-time.monotonic()>timeout+26,"Full unchanged command timeout and original closure interval do not fit")
        allowed=False
        if argv in (["xcodebuild","-version"],["swift","--version"]):
            allowed=label in ("xcode-version","swift-version") and timeout==60
        elif argv[:4]==["git","-C",str(self.fixture),"rev-parse"]:
            allowed=argv[4:]==["HEAD"] and label=="fixture-head"
        elif argv[:4]==["git","-C",str(self.fixture),"status"]:
            allowed=argv[4:]==["--porcelain=v1","--untracked-files=all"] and label=="fixture-status"
        elif argv[:4]==["git","-C",str(self.fixture),"show"]:
            allowed=len(argv)==5 and argv[4].startswith("HEAD:MiniApps/FileWorkshop/") and ".." not in argv[4]
        elif argv[:3]==["ditto","-x","-k"]:
            allowed=label=="companion-extract" and timeout==180 and len(argv)==5 and all(Path(x).is_relative_to(self.root) for x in argv[3:])
        elif argv[:2]==["cp","-cRp"]:
            allowed=len(argv)==4 and label in ("clone-app-derived","clone-ui-derived","clone-companion") and timeout==180 and all(Path(x).is_relative_to(self.root) for x in argv[2:])
        elif argv[:4]==["codesign","--verify","--deep","--strict"]:
            allowed=len(argv)==5 and re.fullmatch(r"signature-[0-4]",label) and Path(argv[4]).is_relative_to(self.root) and timeout==120
        elif argv[:2] in (["otool","-L"],["nm","-gU"]):
            allowed=len(argv)==3 and Path(argv[2]).is_relative_to(self.root/"app-derived") and label.startswith("boundary-original-")
        elif argv[:3]==["xcrun","simctl","list"]:
            allowed=argv[3:] in (["runtimes","--json"],["devices","--json"])
        elif argv[:3]==["xcrun","simctl","create"]:
            allowed=len(argv)==6 and label=="create-device" and argv[3].startswith("PinkhaHostedMini-") and timeout==120
        elif argv[:2]==["xcrun","simctl"] and len(argv)>=4:
            allowed=self.owned_uuid is not None and argv[3]==self.owned_uuid and argv[2] in ("boot","bootstatus","install","shutdown","get_app_container")
        elif argv[:2]==["xcodebuild","test-without-building"]:
            selected=[(name,target,method,seconds) for name,target,method,seconds in self.methods if label in (name+"-enumerate",name+"-test")]
            allowed=len(selected)==1 and "-xctestrun" in argv and "-destination" in argv and self.owned_uuid is not None and "platform=iOS Simulator,id="+self.owned_uuid in argv and "build" not in argv
        elif argv[:2]==["xcrun","xcresulttool"]:
            allowed=(argv[2:4] in (["get","test-results"],["export","attachments"])) and any(label in (row[0]+"-summary",row[0]+"-tests",row[0]+"-attachments") for row in self.methods)
        require(allowed,"Unselected hosted child command refused")
        try:
            return self.original.run(argv,label,timeout,checked=checked,cleanup=cleanup)
        finally:
            unresolved=[g for g in self.commands.groups if g not in self.commands.absent_groups]
            if unresolved:
                self.budget.blocked={"label":label,"groups":unresolved}

class Runtime:
    def __init__(self,request,context,root,budget,calls,fixture):
        self.request,self.context,self.root,self.budget,self.calls,self.fixture=request,context,root,budget,calls,fixture
        self.admitted_root=root
        self.fixture_before=None
    def begin_cleanup(self):
        self.budget.begin_cleanup()
    def verify_toolchain(self,xcode,swift,receipt):
        expected=self.request["toolchain"]
        require(xcode.decode().strip()==receipt["toolchain"]["xcode"].strip()==expected["xcode"]
                and swift.decode()==receipt["toolchain"]["swift"]==expected["swift"],
                "Actual hosted Xcode/Swift must equal the genuine current App producer")
        write(self.root/"evidence/hosted-toolchain.json",{"context":self.context,"xcode":xcode.decode(),"swift":swift.decode(),"historicalMacReceiptReused":False},self.budget.pulse)
    def verify_runtime(self,runtime):
        require(runtime==self.request["runtime"],"Current hosted runtime binding differs")
    def verify_binaries(self,app,paths,inventory):
        actual={p.relative_to(app).as_posix():{k:inventory[p.relative_to(app).as_posix()][k] for k in ("bytes","sha256")} for p in paths}
        require(actual==self.request["qualifiedAppMachOInventory"],"Whole observed binary set differs from timing admission")
        write(self.root/"evidence/actual-hosted-binary-time-join.json",{"binaries":actual,"timing":timing_admission(self.request)},self.budget.pulse)
    def verify_new_device(self,calls,udid,name,runtime,prior):
        require(udid not in prior and udid!=PROTECTED and self.calls.owned_uuid is None,"Only a newly created unowned UUID may be admitted")
        log,_=calls.run(["xcrun","simctl","list","devices","--json"],"owned-device-before-boot",60)
        rows=json.loads(Path(log).read_bytes())["devices"]
        matches=[x for key,values in rows.items() for x in values if x["udid"].upper()==udid and key==runtime["identifier"]]
        root=Path(self.context["home"])/"Library/Developer/CoreSimulator/Devices"/udid
        require(len(matches)==1 and matches[0]["name"]==name and matches[0]["state"]=="Shutdown"
                and physical(root,True).stat().st_uid==self.context["runnerUID"],"New same-owner simulator preboot identity was not established")
        self.calls.owned_uuid=udid
    def verify_checkout(self,admitted,phase):
        result={}
        for name,row in admitted["before"]["files"].items():
            path=self.fixture/name
            require(path.is_relative_to(self.fixture),"Original source path escaped exact checkout")
            stable(path,row,lambda label:self.budget.pulse(label,phase=="after-runtime"),max(row["bytes"],1),keep=False)
            result[name]={"bytes":row["bytes"],"sha256":row["sha256"]}
        if self.fixture_before is None:
            self.fixture_before=result
        else:
            require(result==self.fixture_before,"Whole original source checkout changed")
        write(self.root/"evidence"/("fixture-source-"+phase+".json"),{"commit":admitted["receipt"]["sourceCommit"],"rows":result,"sourceFiles":len(result)},lambda label:self.budget.pulse(label,phase=="after-runtime"))
