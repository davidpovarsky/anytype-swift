#!/usr/bin/env python3
"""Explicit hosted relocation of the frozen cf62 Swift generation inputs.
Original Mac receipts remain literal; current hosted custody is recorded separately.
No compiler, resolver, downloader, source activation or subprocess is implemented here.
"""
import copy,hashlib,importlib.util,json,os,platform,re,stat,sys,tarfile,time,zipfile
from pathlib import Path
MIB=1024**2
NATIVE_INPUTS_SHA="565c546496be63e4bd69730be6aaedac781da0034a765141dc68cc8065aab7f1"
MANIFEST_SHA="49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
MODES_SHA="3fd4ab804dbeaf0538deaa23a3bbe97b773edbca7d872461626628ea5e135239"
HEART_TREE="dad635461d6f3b178e34ce89ebae585b2fc45167"
ORIGINAL_INPUTS_SHA="31bec4d255db08119909bb8212ab91c1822314374358c99b24819fa102aa8ac3"
TRANSFER_SHA="d115af16c2e97df37daa357c6e1a393905f31e2615da0f2b86b55edc92b85683"
CUSTODY_SHA="b4068a581f2c30af7e185cc46f63832fb033fc8df08170612af4bfd124291837"
SPEC_SHA="77519e2296ed800b7812f60e9e6dcb5b647a4d4bc41fd9ea200c99f6dcf85577"
ASSET={"bytes":48967680,"sha256":"1b0d3cfa97bba57f2a77caed9b0c5a4f1baa263deb1667a133077086a6033c3a",
       "id":809856040,"releaseId":462644768,
       "name":"accepted-swiftprotobuf132-filesplit-universal.tar","draft":True,
       "releaseTag":"pinkha-current-swift-tools-20261129-1"}
FIELDS=("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns")
PHASE="swift-generation"
ORIGINAL_OUTPUT="/Users/m1/builds/pinkha-heart-current-b18-c489-cutover-storage17-swift-generation-20261129-1"

def need(ok,why):
    if not ok:raise RuntimeError(why)

def relative(value):
    need(isinstance(value,str) and value and not value.startswith("/") and "\\" not in value
         and "\0" not in value and all(x not in ("",".","..") for x in value.split("/")),
         "fixed relative hosted member")
    return Path(*value.split("/"))

def read_ref(ref,api,maximum=128*MIB):
    raw=api["read"](ref["path"],maximum)
    need(len(raw)==ref["bytes"] and hashlib.sha256(raw).hexdigest()==ref["sha256"],
         "whole hosted input reference differs")
    return raw

def admit(plan,controller,api):
    need(plan["hostedOwnerRequired"] is True and plan["outerOriginalLocksRequired"] is False,
         "explicit hosted owner replaces Mac lock namespace")
    context=json.loads(read_ref(plan["context"],api,2*MIB))
    binding=json.loads(read_ref(plan["nativeBinding"],api,2*MIB))
    root=Path(context["runRoot"]);controls=root/"swift-controls"
    need(Path(plan["context"]["path"])==root/"context.json" and Path(plan["nativeBinding"]["path"])==root/"binding.json"
         and Path(plan["relocationContract"]["path"])==root/"inputs/swift23/relocation-contract.json"
         and Path(plan["originalInputs"]["path"])==root/"inputs/swift23/source-inputs.json",
         "fixed current context, binding and Swift input paths")
    need(Path(controller)==controls/"run_current_swift.py"
         and Path(__file__)==controls/"hosted_swift_inputs.py",
         "exact hosted Swift control namespace")
    need(os.environ.get("GITHUB_ACTIONS")=="true"
         and context["runId"]==os.environ.get("GITHUB_RUN_ID")
         and context["runAttempt"]==os.environ.get("GITHUB_RUN_ATTEMPT")
         and context["job"]==os.environ.get("GITHUB_JOB")
         and context["workflowSourceCommit"]==os.environ.get("GITHUB_SHA")
         and context["runnerUID"]==os.getuid() and context["runnerGID"]==os.getgid()
         and context["platform"]==platform.system()=="Darwin"
         and context["architecture"]==platform.machine()=="arm64"
         and context["pythonExecutable"]==str(Path(sys.executable).resolve())
         and sys.version_info[:2]==(3,12)
         and context["developerDir"]=="/Applications/Xcode_27.app/Contents/Developer"
         and context["expectedXcodeVersion"]=="Xcode 27.0\nBuild version 27A266a",
         "actual original hosted runner and explicitly selected Xcode")
    need(context["sourceManifestSHA256"]==binding["source"]["manifest"]["sha256"]==MANIFEST_SHA
         and binding["source"]["modes"]["sha256"]==MODES_SHA
         and binding["source"]["heartTree"]==HEART_TREE
         and binding["readyToExecute"] is True
         and binding["workflowSourceCommit"]==context["workflowSourceCommit"]
         and binding["rootWindow"]==plan["rootGrant"],
         "same current native owner and complete source binding")
    need(context["runnerTempRoot"]==str(Path(os.environ["RUNNER_TEMP"]).resolve())
         and context["workspaceRoot"]==str(Path(os.environ["GITHUB_WORKSPACE"]).resolve())
         and root==Path(context["runnerTempRoot"])/("pinkha-current-native-"+MANIFEST_SHA[:12]+"-"
                    +context["runId"]+"-"+context["runAttempt"]),
         "actual immutable hosted run roots")
    for field,leaf in (("inputsRoot","inputs"),("sourceRoot","source"),("phasesRoot","phases"),("ownerDirectory","owner")):
        need(context[field]==str(root/leaf),"fixed current run role")
        api["physical"](root/leaf)
        observed=(root/leaf).lstat()
        need(stat.S_ISDIR(observed.st_mode) and observed.st_uid==os.getuid(),"physical current-owner role directory")
    native=api["module"](root/"controls/hosted_native_inputs.py","swift_current_native_source_inputs",NATIVE_INPUTS_SHA)
    owner=json.loads(native.read_ref(root,binding["ownerRef"],body=True,maximum=65536))
    need(owner["runId"]==context["runId"] and owner["runAttempt"]==context["runAttempt"]
         and owner["job"]==context["job"] and owner["workflowSourceCommit"]==context["workflowSourceCommit"]
         and owner["controllerPID"]==os.getpid() and owner["cancelInProgress"] is False
         and owner["rootWindow"]==plan["rootGrant"] and owner["sourceManifestSHA256"]==MANIFEST_SHA
         and owner["deadlineAt"]-owner["startedAt"]==20400
         and owner["startedAt"]<=time.time() and owner["deadlineAt"]-time.time()>=3005
         and owner["swiftPhaseOrder"]==[PHASE]
         and type(owner["nativeSequenceAfterSwift"]) is bool
         and owner["executionPhaseOrder"]==(["native-materialize",PHASE,"native-prepare","native-simulator","native-device","native-assemble"]
               if owner["nativeSequenceAfterSwift"] else ["native-materialize",PHASE]),
         "one current owner with full remaining original Swift phase")
    prior=root/"phases/native-materialize/phase-closure.json"
    need(Path(plan["materializationClosure"]["path"])==prior,"fixed actual materialization closure")
    closure=json.loads(read_ref(plan["materializationClosure"],api,16*MIB))
    need(closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
         and closure["bindingSHA256"]==plan["nativeBinding"]["sha256"]
         and closure["ownerRef"]==binding["ownerRef"] and closure["allKnownGroupsClosed"] is True
         and closure["firstFailure"] is None,"genuine same-run source materialization required")
    native.read_ref(root,{"relativePath":"phases/native-materialize/evidence/receipt.json",
        **{k:closure["producerReceipt"][k] for k in ("bytes","sha256","mode")}},maximum=8*MIB)
    raw_contract=read_ref(plan["relocationContract"],api,2*MIB);contract=json.loads(raw_contract)
    need(contract["schema"]=="pinkha-cf62-hosted-relocation-inputs-v1"
         and contract["originalInputsSHA256"]==ORIGINAL_INPUTS_SHA
         and contract["sourceManifestSHA256"]==MANIFEST_SHA and contract["heartTree"]==HEART_TREE
         and contract["asset"]==ASSET and contract["sourcePromotion"] is False
         and contract["compilerToolBuilds"]==0 and contract["resolverInvocations"]==0,
         "exact source-qualified hosted relocation contract")
    expected=root/"phases"/PHASE
    need(plan["outputRoot"]==str(expected) and not expected.exists() and not expected.is_symlink()
         and not (root/"owner"/(PHASE+".claim.json")).exists(),"single fresh hosted Swift phase")
    return {"context":context,"binding":binding,"owner":owner,"native":native,"contract":contract,
            "root":root,"control":root/"inputs/swift23","output":expected,
            "originalInputs":None,"api":api,"literalFacts":[],"sourceFacts":[]}

def claim(host,budget):
    budget.check(True)
    need(host["owner"]["deadlineAt"]-time.time()>=3000,"remaining whole owner before Swift claim")
    return host["api"]["write_json"](host["root"]/"owner"/(PHASE+".claim.json"),{
        "phase":PHASE,"runId":host["context"]["runId"],"runAttempt":host["context"]["runAttempt"],
        "job":host["context"]["job"],"ownerRef":host["binding"]["ownerRef"],
        "sourceManifestSHA256":MANIFEST_SHA,"maximumInvocations":1,"claimedAt":time.time(),
        "originalMacLocksUsed":False})

def static_reference(host,ref,budget=None):
    table=host["recordTable"]
    need(ref["path"] in table,"fixed original evidence alias required")
    item=table[ref["path"]]
    need(all(item[k]==ref[k] for k in ("bytes","sha256")),"whole original alias identity")
    path=host["control"]/relative(item["relativePath"])
    raw=host["api"]["read"](path,128*MIB)
    need(len(raw)==ref["bytes"] and hashlib.sha256(raw).hexdigest()==ref["sha256"],
         "literal original body changed after relocation")
    if budget:budget.pulse()
    return {"path":str(path),"bytes":len(raw),"sha256":ref["sha256"]}

def copy_selected(stream,size,digest,target,mode,api,budget):
    raw=bytearray()
    while True:
        budget.pulse();part=stream.read(MIB)
        if not part:break
        raw.extend(part);need(len(raw)<=size,"selected archive member exceeded exact length")
    need(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,"whole selected archive member")
    result=api["put"](target,raw,mode);budget.check(True);return result

def extract_accepted(host,archive,api,budget):
    contract=host["contract"]
    spec_raw=read_ref(static_reference(host,contract["spec"],budget),api,2*MIB)
    need(hashlib.sha256(spec_raw).hexdigest()==SPEC_SHA,"exact corrected transfer spec")
    spec=json.loads(spec_raw)
    transfer_raw=read_ref(static_reference(host,contract["transferReceipt"],budget),api,2*MIB)
    need(hashlib.sha256(transfer_raw).hexdigest()==TRANSFER_SHA,"literal actual transfer receipt")
    receipt=json.loads(transfer_raw)
    need(receipt["status"]=="PASS_EXACT_ACCEPTED_SWIFT_TOOLS_DRAFT_ASSET"
         and receipt["asset"]==ASSET and receipt["assetUploadAttempts"]==1
         and receipt["allKnownGroupsClosed"] is True and receipt["firstFailure"] is None
         and receipt["releaseRemainsDraft"] is True and receipt["wholeUploadReadback"] is True
         and receipt["allOriginalMetadataUnchanged"] is True
         and [x["role"] for x in receipt["requests"]]==["draft-before","accepted-tools-source",
             "upload-one-draft-asset","whole-uploaded-asset-readback","draft-after"]
         and all(x["returncode"]==0 and x["closureObserved"] is True and
                 x["allKnownGroupsClosed"] is True for x in receipt["requests"]),
         "one actual closed private draft asset and whole readback")
    raw,fact=api["authenticated_reference"](archive,budget,64*MIB)
    need(len(raw)==ASSET["bytes"] and hashlib.sha256(raw).hexdigest()==ASSET["sha256"],
         "whole accepted archive identity")
    host["literalFacts"].append(fact)
    table={x["archiveName"]:x for x in spec["files"]}
    need(len(table)==68 and len(spec["verifyInPlaceOnly"])==3,"exact accepted tool cohort")
    roots=host["output"]/"relocated-inputs/accepted-tools";files={};seen=set();custody=None
    with tarfile.open(archive["path"],mode="r:") as tar:
        members=tar.getmembers();need(len(members)==69,"exact accepted tar member count")
        for member in members:
            budget.pulse();relative(member.name)
            need(member.name not in seen and member.isfile() and not member.issym() and not member.islnk(),
                 "unique regular accepted member")
            seen.add(member.name);stream=tar.extractfile(member);need(stream is not None,"member stream")
            if member.name=="source-custody.original.json":
                need(member.size==85723 and member.mode==0o600,"literal accepted source custody size and mode")
                custody_ref=copy_selected(stream,85723,CUSTODY_SHA,roots/member.name,0o600,api,budget)
                custody=json.loads(read_ref(custody_ref,api,2*MIB));host["custodyRef"]=custody_ref
            else:
                need(member.name in table,"unselected accepted member")
                row=table[member.name]
                need(member.size==row["bytes"] and member.mode==row["mode"],"exact accepted member metadata")
                files[row["path"]]=copy_selected(stream,row["bytes"],row["sha256"],roots/relative(member.name),row["mode"],api,budget)
    need(seen==set(table)|{"source-custody.original.json"} and custody is not None,
         "complete accepted archive")
    need(custody["status"]=="PASS_68_ORIGINALS_AND_3_VERIFY_ONLY_NO_MUTATION"
         and custody["inventorySHA256"]==spec["originalInventorySHA256"]
         and custody["specSHA256"]==SPEC_SHA and custody["payloadFiles"]==68
         and custody["payloadBytes"]==48754938 and custody["verifyOnlyFiles"]==3
         and custody["sourceBefore"]==custody["sourceAfter"]
         and custody["allSourceMetadataUnchanged"] is True
         and custody["childrenStarted"]==custody["filesCreated"]==custody["sourceWrites"]==custody["compilerInvocations"]==0,
         "literal fresh Mac whole-body custody remains separate from hosted files")
    facts={x["path"]:x for x in custody["sourceBefore"]}
    need(len(facts)==71 and set(facts)=={x["path"] for x in spec["files"]+spec["verifyInPlaceOnly"]},
         "exact71 source custody membership")
    for row in spec["files"]+spec["verifyInPlaceOnly"]:
        fact=facts[row["path"]];metadata={k:int(v) for k,v in fact["metadata"].items()}
        need(all(fact[k]==row[k] for k in ("bytes","sha256","mode"))
             and set(metadata)==set(FIELDS) and stat.S_ISREG(metadata["st_mode"])
             and metadata["st_uid"]==501 and metadata["st_gid"]==20 and metadata["st_nlink"]==1
             and metadata["st_size"]==row["bytes"] and stat.S_IMODE(metadata["st_mode"])==row["mode"],
             "exact original Mac custody predicates")
    host.update(acceptedFiles=files,originalSourceFacts=facts,acceptedSpec=spec,
                verifyOnly={x["path"]:x for x in spec["verifyInPlaceOnly"]})
    host["literalFacts"].append(api["authenticated_reference"](host["custodyRef"],budget)[1])

def extract_public(host,inputs,api,budget):
    pins=json.loads(read_ref(static_reference(host,inputs["originalToolPins"],budget),api,2*MIB))
    result={};archives={x["name"]:x for x in pins["archives"]}
    need(set(archives)=={"protoc","sourcery","swiftgen"},"three original public generator archives")
    for name in ("protoc","sourcery","swiftgen"):
        ref=host["assets"][name];pin=archives[name]
        need(ref["bytes"]==pin["bytes"] and ref["sha256"]==pin["sha256"],"original public archive pins")
        _,fact=api["authenticated_reference"](ref,budget,64*MIB);host["literalFacts"].append(fact)
        if name=="protoc":
            selected=[{"member":x["path"],"relativePath":x["path"].removeprefix(pin["extract_prefix"]),
                       "bytes":x["bytes"],"sha256":x["sha256"],
                       "mode":next(y["mode"] for y in inputs["protocBundle"]["members"]
                                   if y["relativePath"]==x["path"].removeprefix(pin["extract_prefix"]))}
                      for x in pin["members"]]
            need(len(selected)==17,"full17 original protoc members")
        else:
            original=next(x for x in inputs["originalToolBinaries"] if x["name"]==name)["binary"]
            selected=[{"member":pin["binary_member"],"relativePath":pin["binary_relative"],
                       "bytes":original["bytes"],"sha256":original["sha256"],"mode":0o755}]
        with zipfile.ZipFile(ref["path"]) as archive:
            infos=archive.infolist();need(len(infos)<=10000 and len({x.filename for x in infos})==len(infos),
                                        "finite original ZIP membership")
            byname={x.filename:x for x in infos}
            for row in selected:
                relative(row["member"]);relative(row["relativePath"])
                info=byname[row["member"]];kind=(info.external_attr>>16)&0o170000
                need(not info.is_dir() and kind in (0,stat.S_IFREG) and info.file_size==row["bytes"],
                     "selected original ZIP member is exact regular body")
                with archive.open(info) as stream:
                    ref=copy_selected(stream,row["bytes"],row["sha256"],
                        host["output"]/"relocated-inputs/public-tools"/name/relative(row["relativePath"]),
                        row["mode"],api,budget)
                result[(name,row["relativePath"])]=ref
    return result

def project_recovery(original,inputs,host):
    need(original["originalSwiftInputs"]==host["originalInputs"]["originalSwiftInputs"],
         "literal complete original23 recovery source identity")
    projected=copy.deepcopy(original);projected["originalSwiftInputs"]=inputs["originalSwiftInputs"]
    for key in ("owner","generator","pins","sourceIndex","copyCorrection"):
        projected[key]=static_reference(host,original[key])
    return projected

def prepare(host,original,plan,api,budget):
    host["originalInputs"]=copy.deepcopy(original)
    active=[plan["context"],plan["nativeBinding"],plan["materializationClosure"],plan["relocationContract"],
            plan["originalInputs"],api["row"](__file__),api["row"](host["root"]/"controls/owned73bb.py"),
            api["row"](host["root"]/"controls/hosted_native_inputs.py")]
    for ref in active:
        _,fact=api["authenticated_reference"](ref,budget,16*MIB);host["literalFacts"].append(fact)
    need(hashlib.sha256(read_ref(plan["originalInputs"],api,2*MIB)).hexdigest()==ORIGINAL_INPUTS_SHA,
         "literal cf62 original inputs")
    host["recordTable"]={x["originalPath"]:x for x in host["contract"]["originalRecords"]}
    need(len(host["recordTable"])==len(host["contract"]["originalRecords"]),"unique original relocation aliases")
    for item in host["recordTable"].values():
        ref={"path":item["originalPath"],"bytes":item["bytes"],"sha256":item["sha256"]}
        current=static_reference(host,ref,budget)
        _,fact=api["authenticated_reference"](current,budget,16*MIB);host["literalFacts"].append(fact)
    host["assets"]={k:{"path":str(host["root"]/"inputs"/relative(v["relativePath"])),
                      "bytes":v["bytes"],"sha256":v["sha256"]}
                    for k,v in plan["stagedArchives"].items()}
    need(set(host["assets"])=={"acceptedTools","protoc","sourcery","swiftgen"},"four exact staged Swift archives")
    extract_accepted(host,host["assets"]["acceptedTools"],api,budget)
    public=extract_public(host,original,api,budget)
    inputs=copy.deepcopy(original)
    for key in ("recoveryReceipt","recoveryInputs","recoveryToolInputs","originalToolPins",
                "actualGoGeneration","actualGoGenerationPredecessor","sourceMapQualification",
                "originalGenerator","originalOwner","previousAcceptedStandaloneCopyCorrection"):
        inputs[key]=static_reference(host,original[key],budget)
    need(original["acceptedStandaloneCopyCorrection"]==original["scriptVariants"][0]["after"]
         and original["previousAcceptedStandaloneCopyCorrection"]["bytes"]==1667
         and original["previousAcceptedStandaloneCopyCorrection"]["sha256"]=="b3289f969c693c0a2809c4525fbb0df9394aeac4eab988adbc7172f5b8811c92",
         "literal known pre-execution beforeimage mismatch preserved")
    inputs["acceptedStandaloneCopyCorrection"]=static_reference(host,original["previousAcceptedStandaloneCopyCorrection"],budget)
    source_facts=[]
    for source in inputs["originalSwiftInputs"]:
        before=copy.deepcopy(source)
        static=host["control"]/"swift-originals"/relative(source["path"])
        raw=api["read"](static,16*MIB);budget.pulse()
        need(len(raw)==source["bytes"] and hashlib.sha256(raw).hexdigest()==source["sha256"]
             and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==source["git_blob"],
             "original23 complete immutable Git bodies")
        source["copy"]=api["put"](host["output"]/"relocated-inputs/swift-originals"/relative(source["path"]),
                                 raw,source["sourceMode"])
        source["sourceUID"]=os.getuid();source["sourceGID"]=os.getgid()
        source_facts.append({"before":before,"after":copy.deepcopy(source),
                             "publication":api["row"](static)})
    for variant,old in zip(inputs["scriptVariants"],original["scriptVariants"]):
        variant["before"]=static_reference(host,old["before"],budget)
        variant["after"]=static_reference(host,old["after"],budget)
        if old["path"].endswith("sourcery.yml"):
            raw=read_ref(variant["after"],api,2*MIB)
            prior=(ORIGINAL_OUTPUT+"/sourcery-cache").encode();new=(str(host["output"])+"/sourcery-cache").encode()
            need(raw.count(prior)==1,"one fixed original Sourcery cache relocation")
            changed=raw.replace(prior,new)
            variant["after"]=api["put"](host["output"]/"relocated-inputs/variants"/relative(old["path"]),changed,old["mode"])
            need(changed.replace(new,prior)==raw,"whole Sourcery cache relocation inverse")
    raw_manifest,manifest,modes=host["native"].source_contract(host["context"],host["binding"],pulse=budget.pulse)
    selected={}
    for row in original["rawProtos"]+original["flatProtos"]+original["bundleJSON"]:
        path="heart/"+row["path"];value=manifest["files"][path]
        need(value=={"bytes":row["bytes"],"sha256":row["sha256"]} and modes[path]==row["mode"],
             "unchanged15 final Heart generator source inputs")
        if row["path"] in selected:need(selected[row["path"]]==row,"consistent original selected source")
        selected[row["path"]]=row
    need(len(selected)==15 and original["sourceTree"]==HEART_TREE and original["sourceCount"]==2809,
         "same authenticated2809 Heart source authority")
    rows=[]
    for name,ref in sorted(manifest["files"].items()):
        if not name.startswith("heart/"):continue
        path=name.removeprefix("heart/")
        current={"path":path,**ref,"mode":modes[name],"wholeBodyPath":str(Path(host["context"]["sourceRoot"])/name)}
        if path in selected:
            current["gitBlob"]=selected[path]["gitBlob"]
        rows.append(current)
    need(len(rows)==2809,"complete hosted Heart membership")
    mapping={"schema":"pinkha-hosted-Heart-original-schema-selection-v1","files":rows,
             "virtualTreeAfterGeneration":HEART_TREE,"fullNativeManifestSHA256":MANIFEST_SHA,
             "literalOriginalMapRef":original["sourceMap"],"actualMaterializationClosure":plan["materializationClosure"]}
    inputs["sourceMap"]=api["write_json"](host["output"]/"relocated-inputs/whole-heart-map.json",mapping)
    table={x["path"]:x for x in rows}
    for key in ("rawProtos","flatProtos","bundleJSON"):
        inputs[key]=[copy.deepcopy(table[x["path"]]) for x in original[key]]
    for x in inputs["currentProtectedRows"]:
        old=x["reference"];x["reference"]=static_reference(host,old,budget)
    inputs["currentConsumerSource"]["physicalSourceRoot"]=host["context"]["workspaceRoot"]
    inputs["currentConsumerSource"]["actualHostedWorkflowCommit"]=host["context"]["workflowSourceCommit"]
    inputs["currentConsumerSource"]["beforeimageCommitIsNotAProductCommit"]=True
    for x in inputs["protocBundle"]["members"]:x["path"]=public[("protoc",x["relativePath"])]["path"]
    inputs["protocBundle"]["root"]=str(host["output"]/"relocated-inputs/public-tools/protoc")
    for x in inputs["originalToolBinaries"]:x["binary"]=public[(x["name"],"bin/"+x["name"])]
    replacements=[]
    for key in ("generationCommands","generatedMessageTypecheck"):
        def relocate(v,path):
            if isinstance(v,list):return [relocate(x,path+[i]) for i,x in enumerate(v)]
            if isinstance(v,dict):return {k:relocate(x,path+[k]) for k,x in v.items()}
            if isinstance(v,str) and ORIGINAL_OUTPUT in v:
                need(v.count(ORIGINAL_OUTPUT)==1 and (v.startswith(ORIGINAL_OUTPUT+"/") or v.startswith("@"+ORIGINAL_OUTPUT+"/")),
                     "fixed generation root replacement only")
                result=v.replace(ORIGINAL_OUTPUT,str(host["output"]))
                replacements.append({"path":[key]+path,"before":v,"after":result});return result
            return v
        inputs[key]=relocate(original[key],[])
    proof={"schema":"pinkha-cf62-explicit-hosted-relocation-v1",
           "originalInputs":plan["originalInputs"],"transferReceiptSHA256":TRANSFER_SHA,
           "literalMacSourceCustody":host["custodyRef"],"currentHostedToolFiles":host["acceptedFiles"],
           "original23SourceRelocations":source_facts,"originalGeneratorArgvRootRelocations":replacements,
           "correctedBeforeimageField":{"before":original["acceptedStandaloneCopyCorrection"],
                "after":original["previousAcceptedStandaloneCopyCorrection"],"priorGenerationAccepted":False},
           "nativeManifestSHA256":MANIFEST_SHA,"HeartTree":HEART_TREE,
           "sourcePromotion":False,"compilerToolBuilds":0,"resolverInvocations":0}
    host["projectionRef"]=api["write_json"](host["output"]/"hosted-input-projection.json",inputs)
    host["proofRef"]=api["write_json"](host["output"]/"hosted-relocation-proof.json",proof)
    return inputs

def original_metadata(host,path):
    need(path in host["originalSourceFacts"],"literal original source metadata role")
    return {k:int(v) for k,v in host["originalSourceFacts"][path]["metadata"].items()}

def qualify_toolchain(observed,expected,host):
    need(observed["xcode"]==expected["xcode"]=="Xcode 27.0\nBuild version 27A266a\n"
         and observed["swift"]==expected["swift"],"exact original compiler identity; no module identity normalization")
    old=expected["target"];current=observed["target"]
    need(set(old)==set(current) and {k:v for k,v in old.items() if k!="paths"}
         =={k:v for k,v in current.items() if k!="paths"},"exact original compiler tag and target capabilities")
    oldroot="/Applications/Xcode.app/Contents/Developer"
    newroot=host["context"]["developerDir"]
    def relocate(v):
        if isinstance(v,list):return [relocate(x) for x in v]
        if isinstance(v,dict):return {k:relocate(x) for k,x in v.items()}
        if isinstance(v,str) and v.startswith(oldroot+"/"):return newroot+v[len(oldroot):]
        return v
    need(current["paths"]==relocate(old["paths"]),"only explicit selected Xcode installation path relocation")
    for value in current["paths"].values():
        for path in value if isinstance(value,list) else [value]:
            need(Path(path).is_absolute() and Path(path).exists(),"observed actual compiler runtime path")
    return {"compilerIdentityExact":True,"compilerRebuilt":False,"moduleIdentityRewritten":False,
            "beforeInstallation":oldroot,"actualInstallation":newroot,"actualTarget":current}

def admit_original_products(inputs,plan,budget,host,api):
    records=[]
    def original(ref,maximum=16*1024**2):
        need(ref["path"] in host["acceptedFiles"],"exact transferred original payload reference")
        current=host["acceptedFiles"][ref["path"]]
        need(all(current[k]==ref[k] for k in ("bytes","sha256")),"literal original payload identity")
        raw,fact=api["authenticated_reference"](current,budget,maximum);records.append(fact);return raw
    def verified_only(ref):
        need(ref["path"] in host["verifyOnly"],"exact three verification-only roles")
        observed=host["originalSourceFacts"][ref["path"]]
        need(all(observed[k]==ref[k] for k in ("bytes","sha256")),"actual transfer source rehash evidence")
        current,fact=api["authenticated_reference"](host["custodyRef"],budget);records.append(fact)
    def historical_metadata(path):
        return original_metadata(host,path)
    pb=json.loads(original(inputs['actualSwiftProtobuf']['receipt']))
    pr=json.loads(original(inputs['actualSwiftProtobuf']['rootReceipt']))
    need(pb['status']=='PASS_ORIGINAL_SWIFTPROTOBUF_PRODUCT_QUALIFICATION'
         and pb['allKnownGroupsClosed'] is True and pr['controllerInvocations']==1
         and pr['controllerExitCode']==0 and pr['allKnownGroupsClosed'] is True
         and pr['locksMetadataPreserved'] is True and pr['locksReleased']==2,
         'genuine closed original SwiftProtobuf product qualification required')
    need(pr['originalTerminal']==inputs['actualSwiftProtobuf']['receipt']
         and pr['controllerSHA256']==inputs['actualSwiftProtobuf']['controllerSHA256'],
         'SwiftProtobuf original owner/terminal binding differs')
    need(pb['products']==inputs['actualSwiftProtobuf']['products']
         and pb['sourceCommit']=='c6fe6442e6a64250495669325044052e113e990c'
         and pb['sourceTree']=='8df09ebe5814bb680ea10d7804d833e5decd0a82'
         and pb['originalInputsUnchanged'] is True and pb['originalRecordsUnchanged'] is True,
         'original SwiftProtobuf source and custody required')
    products=json.loads(original(pb['products']))
    need(products['actualVersion']==inputs['actualSwiftProtobuf']['expectedVersion']
         and products['plugin']==inputs['actualSwiftProtobuf']['expectedPlugin']
         and products['sourceCommit']==pb['sourceCommit'] and products['sourceTree']==pb['sourceTree'],
         'actual original SwiftProtobuf product identity differs')
    original(products['plugin'],128*1024**2)
    need(historical_metadata(products['plugin']['path'])==products['pluginMetadata'],'original plugin physical identity changed')
    expected_modules=inputs['actualSwiftProtobuf']['expectedModule']
    need(len(products['module'])==len(expected_modules)==1,'exact original SwiftProtobuf module cohort required')
    for x,wanted in zip(products['module'],expected_modules):
        need({k:x['original'][k] for k in ('path','bytes','sha256')}==wanted['original']
             and x['retained']==wanted['retained'],'module consumer identity differs')
        original(x['original']);verified_only(x['retained'])
        need(historical_metadata(x['original']['path'])==x['original']['metadata'],'original SwiftProtobuf module changed')
    for name in ('recoveredSource','stagedSource','sourceInputs','productCustody','predecessorCustody'):
        before=pb[name+'Before'];after=pb[name+'After']
        need(original(before,8*1024**2)==original(after,8*1024**2),'accepted SwiftProtobuf before/after evidence differs')
    for x in pb['reusedOriginalCommands']:
        for name in ('started.json','process-exit.json','result.json','original.log'):original(x[name])
    original(products['literalQualifierFailure']);original(products['versionLog'])
    fs=json.loads(original(inputs['actualFileSplit']['receipt']))
    fr=json.loads(original(inputs['actualFileSplit']['rootReceipt']))
    need(fs['status']=='PASS_ORIGINAL_UNIVERSAL_FILESPLIT_BUILD'
         and fs['allKnownGroupsClosed'] is True and fs['originalUniversalBuildCompleted'] is True
         and fs['originalInputsUnchanged'] is True and fs['originalResolverReused'] is True
         and fs['resolverInvoked'] is False and fs['testsInvoked'] is False,
         'genuine closed original universal FileSplit required')
    need(fr['controllerInvocations']==1 and fr['controllerExitCode']==0
         and fr['controllerSHA256']==inputs['actualFileSplit']['controllerSHA256']
         and fr['originalTerminal']==inputs['actualFileSplit']['receipt']
         and fr['allKnownGroupsClosed'] is True and fr['locksMetadataPreserved'] is True
         and fr['locksReleased']==2,'exact original FileSplit owner/terminal binding differs')
    need(fs['products']==inputs['actualFileSplit']['products']
         and fs['priorFailedReceipt']==inputs['actualFileSplit']['priorFailure'],
         'FileSplit actual products or literal prior failure binding differs')
    fproducts=json.loads(original(fs['products']))
    need(set(fproducts['architectures'])=={'arm64','x86_64'} and len(fproducts['architectures'])==2
         and fproducts['backend']=='native' and fproducts['singleArchitectureCompilations']==2
         and fproducts['genuineLipoAssembly'] is True,'both original FileSplit architectures and genuine lipo required')
    original(fproducts['consumerPath'],128*1024**2)
    need(fproducts['consumerPath']==inputs['actualFileSplit']['consumerPath'],'selected FileSplit consumer differs')
    for thin in fproducts['thinProducts']:
        verified_only(thin['binary'])
        need(historical_metadata(thin['binary']['path'])==thin['metadata'],'original thin FileSplit product changed')
        original(thin['architecturesLog']);original(thin['binPathLog'])
    need({x['architecture'] for x in fproducts['thinProducts']}=={'arm64','x86_64'},'two thin originals required')
    original(fproducts['architecturesLog']);original(fs['priorFailedReceipt'])
    for name in ('sourceInputs','recoveredSources','stagedSource','nativeBackend','thinProducts','priorOriginals'):
        need(original(fs[name+'Before'],8*1024**2)==original(fs[name+'After'],8*1024**2),
             'accepted FileSplit before/after evidence differs: '+name)
    need(fs['restoredOriginalTest']['copy']==fs['restoredOriginalTestAfter']['copy']
         and fs['restoredOriginalTest']['metadata']==fs['restoredOriginalTestAfter']['metadata'],
         'original restored test custody differs')
    original(fs['restoredOriginalTestAfter']['copy'])
    need(pb['toolchain']==fs['toolchain']==inputs['expectedToolchain'],
         'both genuine tool builds must share the original installed toolchain')
    module=products["module"][0]["original"]
    runtime_products={"plugin":host["acceptedFiles"][products["plugin"]["path"]],
                      "module":[{"retained":host["acceptedFiles"][module["path"]]}]}
    runtime_filesplit={"consumerPath":host["acceptedFiles"][fproducts["consumerPath"]["path"]]}
    host["literalAcceptedProducts"]={"swiftProtobuf":products,"fileSplit":fproducts}
    host["currentHostedProductRefs"]={"swiftProtobuf":runtime_products,"fileSplit":runtime_filesplit}
    return runtime_products,runtime_filesplit,records
