#!/usr/bin/env python3
"""Authenticate and reuse only the completed original Swift generation.
No generator, compiler, subprocess, network or process probe is invoked here.
The original failed receipt remains literal; its ten closed commands are history.
"""
from __future__ import annotations
import hashlib, io, json, stat, zipfile
from pathlib import Path, PurePosixPath

SPEC_SHA = "5883ec4ecf61492ee95c369b80bc73d0a7a80031e33a7cf232fc3bf0864fb25f"
MIB = 1024**2

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def relative(value):
    need(isinstance(value,str) and value and not value.startswith("/")
         and "\\" not in value and "\0" not in value
         and all(x not in ("",".","..") for x in value.split("/")),
         "bounded original ZIP member")
    return PurePosixPath(value)

def hashed(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def same_pin(raw, pin):
    return len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"]

def member(z, name, maximum=16*MIB):
    relative(name)
    info=z.getinfo(name)
    need(not info.is_dir() and 0<=info.file_size<=maximum
         and not info.flag_bits&1 and not stat.S_ISLNK(info.external_attr>>16),
         "regular finite immutable ZIP member")
    raw=z.read(info)
    need(len(raw)==info.file_size,"complete original member")
    return raw

def load_spec(plan,host,api,budget):
    selected=plan["completedGeneration"]
    need(set(selected)=={"spec","archives"} and set(selected["archives"])=={"owner","swift"},
         "exact completed-generation input roles")
    reference=selected["spec"]
    need(reference["path"]==str(host["root"]/"inputs/swift-completed/completed-generation.json")
         and reference["sha256"]==SPEC_SHA,"fixed completed-generation specification")
    raw,fact=api["authenticated_reference"](reference,budget,128*1024)
    spec=json.loads(raw)
    need(spec["schema"]=="pinkha-completed-original-Swift-generation-v1"
         and spec["sourceGenerationInvocationsPermitted"]==0 and spec["priorFailureRelabelled"] is False
         and spec["sourceManifestSHA256"]==host["context"]["sourceManifestSHA256"]
         and spec["heartTree"]==host["binding"]["source"]["heartTree"],
         "same genuine current native and schema authority")
    return spec,[fact]

def compare_protected(name, old, fresh, spec):
    rows=[x for x in spec["formatting"] if x["path"]==name]
    need(len(rows)==1,"only the two frozen formatting observations")
    selected=rows[0]
    need(same_pin(old,selected["before"]) and same_pin(fresh,selected["generated"]),
         "exact whole current and actually generated protected bodies")
    restored=fresh
    need(len(selected["inverse"])==2,"exact two literal differences")
    for operation in selected["inverse"]:
        before=operation["before"].encode();after=operation["after"].encode()
        need(operation["occurrences"]==1 and restored.count(before)==1,
             "one exact original header or closing-brace line")
        restored=restored.replace(before,after,1)
    need(restored==old,"whole protected-source inverse")
    return "EXACT_PINNED_SOURCE_HEADER_AND_ONE_CLOSING_LINE_WHITESPACE"

def admit(host,plan,inputs,current,heart_inputs,staged,copied_tools,api,budget):
    spec,facts=load_spec(plan,host,api,budget)
    own={"path":str(Path(__file__)),"bytes":Path(__file__).stat().st_size,
         "sha256":api["COMPLETED_GENERATION_SHA"]}
    _,own_fact=api["authenticated_reference"](own,budget,64*1024);facts.append(own_fact)
    archives={};archive_refs={};indexes={}
    for role,expected in spec["archives"].items():
        reference=plan["completedGeneration"]["archives"][role]
        need(reference["path"]==str(host["root"]/"inputs"/relative(expected["relativePath"]))
             and all(reference[k]==expected["artifact"][k] for k in ("bytes","sha256")),
             "exact immutable original workflow artifact")
        raw,fact=api["authenticated_reference"](reference,budget,64*MIB)
        facts.append(fact);archive_refs[role]=reference
        z=zipfile.ZipFile(io.BytesIO(raw));archives[role]=z
        info=z.infolist()
        need(len(info)==expected["members"] and sum(x.file_size for x in info)==expected["expandedBytes"],
             "complete original artifact membership and logical bound")
        names=set();index=[]
        for item in info:
            budget.pulse();relative(item.filename)
            need(item.filename.startswith(spec["prefix"]) and item.filename not in names
                 and not item.flag_bits&1 and not stat.S_ISLNK(item.external_attr>>16)
                 and 0<=item.file_size<=16*MIB,"closed original artifact namespace")
            names.add(item.filename)
            if item.is_dir():
                index.append({"member":item.filename,"directory":True,"mode":item.external_attr>>16})
                continue
            h=hashlib.sha256();count=0
            with z.open(item) as stream:
                while True:
                    block=stream.read(MIB)
                    if not block:break
                    budget.pulse();count+=len(block);need(count<=item.file_size,"original member length")
                    h.update(block)
            need(count==item.file_size,"whole original artifact member")
            index.append({"member":item.filename,"bytes":count,"sha256":h.hexdigest(),
                          "mode":item.external_attr>>16})
        indexes[role]=api["write_json"](host["output"]/"completed-generation"/(role+"-members.json"),index)
    prefix=spec["prefix"];phase="phases/swift-generation/"
    z=archives["swift"];oz=archives["owner"]
    def old(relative_name):return member(z,prefix+relative_name)
    receipt_raw=old(spec["phaseReceipt"]["member"])
    need(same_pin(receipt_raw,spec["phaseReceipt"]),"literal original failed phase receipt")
    prior=json.loads(receipt_raw)
    need(prior["status"]=="FAIL" and prior["error"]==spec["phaseError"]
         and prior["allKnownGroupsClosed"] is True and prior["sourceGenerationInvoked"] is True
         and prior["sourcePromoted"] is False and prior["nativeCompilation"] is False
         and prior["InvocationNativeLink"] is False and prior["currentAppAcceptance"] is False
         and prior["sourceManifestSHA256"]==spec["sourceManifestSHA256"]
         and prior["sourceTree"]==spec["heartTree"] and prior["sourceCount"]==2809
         and prior["compilerToolBuilds"]==0 and prior["resolverInvocations"]==0,
         "genuine completed generation with preserved primary refusal")
    failure_raw=member(oz,prefix+spec["jobFailure"]["member"])
    need(same_pin(failure_raw,spec["jobFailure"]),"literal original outer failure")
    failure=json.loads(failure_raw)
    old_context_raw=member(oz,prefix+"context.json")
    old_binding_raw=member(oz,prefix+"binding.json")
    need(same_pin(old_context_raw,failure["context"]) and same_pin(old_binding_raw,failure["binding"]),
         "literal original outer context and binding references")
    old_context=json.loads(old_context_raw);old_binding=json.loads(old_binding_raw)
    need(failure["status"]=="FAIL" and failure["allKnownGroupsClosed"] is True
         and failure["workflowSourceCommit"]==spec["workflowSourceCommit"]
         and str(failure["runId"])==spec["runID"] and str(failure["runAttempt"])==spec["runAttempt"]
         and old_context["sourceManifestSHA256"]==spec["sourceManifestSHA256"]
         and old_context["runRoot"]==spec["root"]
         and old_context["workflowSourceCommit"]==spec["workflowSourceCommit"]
         and old_binding["source"]["manifest"]["sha256"]==spec["sourceManifestSHA256"]
         and old_binding["source"]["heartTree"]==spec["heartTree"]
         and failure["currentNativeTerminal"]["sha256"]==spec["phaseReceipt"]["sha256"],
         "original workflow source and same failed generation run")
    for role in ("originalCaller","originalBridge"):
        need(same_pin(old(spec[role]["member"]),spec[role]),"actual original phase controller body")
    need(hashlib.sha256(old("inputs/swift23/source-inputs.json")).hexdigest()==spec["originalInputsSHA256"]
         and api["sha"](api["read"](plan["originalInputs"]["path"],2*MIB))==spec["originalInputsSHA256"],
         "literal original source-input control remains exact")
    copied_originals={}
    for name,raw in (("phase-receipt.original.json",receipt_raw),("job-failure.original.json",failure_raw)):
        copied_originals[name]=api["put"](host["output"]/"completed-generation"/name,raw)
    def previous_reference(reference):
        prefix_path=spec["root"]+"/"
        need(reference["path"].startswith(prefix_path),"original reference confined to actual run")
        return reference["path"][len(prefix_path):]
    def prior_json(key):
        reference=prior[key];body=old(previous_reference(reference))
        need(same_pin(body,reference),"actual before-custody original: "+key)
        return json.loads(body)
    old_current=prior_json("currentConsumerBefore")
    old_table={x["relativePath"]:x for x in old_current}
    table={x["relativePath"]:x for x in current}
    need(len(old_table)==len(old_current)==len(table)==len(current)==712 and set(old_table)==set(table),
         "complete current712 immutable beforeimages")
    for name,row in old_table.items():
        fresh=table[name]
        raw=old(phase+"before-current/"+name)
        need(same_pin(raw,row["retained"]) and same_pin(raw,row["original"])
             and all(fresh["original"][k]==row["original"][k] for k in ("bytes","sha256"))
             and fresh["gitBlob"]==row["gitBlob"]
             and api["read"](fresh["retained"]["path"],16*MIB)==raw,
             "same whole beforeimage and Git identity: "+name)
    old_heart=prior_json("selectedHeartInputsBefore")
    heart={x["relativePath"]:x for x in heart_inputs}
    need(len(old_heart)==len(heart)==15,"original15 genuine Heart generator inputs")
    for row in old_heart:
        name=row["relativePath"];fresh=heart[name]
        body=old(phase+"candidate-heart/"+name)
        need(same_pin(body,row["reference"]) and same_pin(body,fresh["reference"])
             and all(fresh["sourceMapRow"][k]==row["sourceMapRow"][k]
                     for k in ("bytes","sha256","mode","gitBlob")),
             "same whole final schema input: "+name)
    old_staged=prior_json("stagedGeneratorInputsBefore")
    staged_table={x["relativePath"]:x for x in staged}
    need(len(old_staged)==len(staged_table)==23,"original23 staged inputs")
    staged_joins=[]
    for row in old_staged:
        name=row["relativePath"];fresh=staged_table[name]
        original_member=prefix+phase+"candidate-swift/"+name
        if original_member in z.namelist():
            old_body=member(z,original_member)
            need(same_pin(old_body,row["copy"]),"actual generator input body")
            new_body=api["read"](fresh["copy"]["path"],16*MIB)
            if old_body!=new_body:
                need(name in ("Modules/ProtobufMessages/sourcery.yml",
                              "Modules/ProtobufMessages/Scripts/Loc/sourcery.yml"),
                     "only two already-qualified cache-path relocations")
                before=(spec["root"]+"/"+phase.rstrip("/")+"/sourcery-cache").encode()
                after=(str(host["output"])+"/sourcery-cache").encode()
                need(old_body.count(before)==1 and old_body.replace(before,after)==new_body,
                     "one exact same-role Sourcery cache relocation")
            staged_joins.append({"path":name,"actualOldBodyRetained":True,
                                 "before":row["copy"],"after":fresh["copy"]})
        else:
            need(all(fresh["copy"][k]==row["copy"][k] for k in ("bytes","sha256")),
                 "whole original input identity from closed before record")
            staged_joins.append({"path":name,"actualOldBodyRetained":False,
                 "originalBeforeRecord":row["copy"],"freshOriginalBody":fresh["copy"],
                 "oldPostExecutionPhysicalMetadataClaimed":False})
    old_tools=prior_json("copiedToolsBefore")
    def tool_role(path,root):
        root=str(root)+"/";need(path.startswith(root),"owned tool role")
        return path[len(root):]
    old_tool_table={tool_role(x["reference"]["path"],spec["root"]+"/"+phase.rstrip("/")):x for x in old_tools}
    new_tool_table={tool_role(x["reference"]["path"],host["output"]):x for x in copied_tools}
    need(set(old_tool_table)==set(new_tool_table),"same actual generator and SwiftProtobuf module roles")
    for name,row in old_tool_table.items():
        need(all(row["reference"][k]==new_tool_table[name]["reference"][k] for k in ("bytes","sha256")),
             "exact accepted original tool/module: "+name)
    outcomes=[];groups=[]
    old_output=spec["root"]+"/"+phase.rstrip("/")
    for label in spec["completedLabels"]:
        root=phase+"commands/"+label+"/"
        blobs={name:old(root+name) for name in ("started.json","process-exit.json","result.json","original.log")}
        start=json.loads(blobs["started.json"]);exited=json.loads(blobs["process-exit.json"]);done=json.loads(blobs["result.json"])
        need(done["status"]=="PASS_COMMAND" and done["exitCode"]==0
             and done["ownedGroupObservationStatus"]=="ABSENT_ESRCH"
             and done["ownedGroupPresentAfterExit"] is False and not done["cleanupErrors"]
             and not done["termination"] and done["pgid"]==done["pid"]==start["pgid"]==exited["pgid"]
             and exited["exitCode"]==0 and start["argv"]==exited["argv"]==done["argv"]
             and same_pin(blobs["original.log"],{"bytes":done["logBytes"],"sha256":done["logSHA256"]})
             and same_pin(blobs["process-exit.json"],done["processExitReceipt"]),
             "complete literal closed command: "+label)
        if label in ("original-heart-raw-swift","original-swift-generation"):
            expected=next(x for x in inputs["generationCommands"] if x["label"]==label)
            def route(value):
                if value.startswith(old_output+"/") or value=="@"+old_output:
                    return value.replace(old_output,str(host["output"]),1)
                return value
            need([route(x) for x in done["argv"]]==expected["argv"]
                 and route(done["cwd"])==expected["cwd"]
                 and 0<done["timeoutSeconds"]<=expected["timeoutSeconds"],
                 "unchanged exact original generation command and source role")
        groups.append(done["pgid"])
        originals={}
        for name,body in blobs.items():
            originals[name]=api["put"](host["output"]/"completed-generation/commands"/label/name,body)
        outcomes.append({"label":label,"originals":originals,"actualOriginalOutcome":done,
                         "historicalGroupReprobed":False,"invokedInCurrentContinuation":False})
    need(len(groups)==len(set(groups))==10 and set(groups)==set(prior["ownedGroups"])==set(prior["absentGroups"]),
         "all ten original commands closed, no group omitted")
    proof={"schema":"pinkha-genuine-Swift-generation-predecessor-custody-v1",
       "generationRunID":spec["runID"],"generationRunAttempt":spec["runAttempt"],
       "generationWorkflowSourceCommit":spec["workflowSourceCommit"],"generationJobID":spec["jobID"],
       "sourceManifestSHA256":spec["sourceManifestSHA256"],"heartTree":spec["heartTree"],
       "originalArtifacts":archive_refs,"completeOriginalMemberIndexes":indexes,
       "literalOriginals":copied_originals,"originalCommandOutcomes":outcomes,
       "currentBeforeimagesRequalified":712,"HeartInputsRequalified":15,"stagedInputJoins":staged_joins,
       "acceptedToolAndModuleRolesRequalified":sorted(old_tool_table),
       "priorPhaseStatus":"FAIL","priorFailureRelabelled":False,"generatorInvocationsInCurrentContinuation":0,
       "sameRunGenerationClaimed":False,"oldPostExecutionPhysicalMetadataClaimedForMissingMembers":False}
    return {"spec":spec,"archives":archives,"facts":facts,"prior":prior,
            "proof":api["write_json"](host["output"]/"completed-generation/custody.json",proof)}

def import_completed_outputs(reuse,inputs,host,api,budget):
    z=reuse["archives"]["swift"];spec=reuse["spec"];prefix=spec["prefix"]+"phases/swift-generation/"
    selected=[]
    raw_names={Path(x["path"]).stem+".pb.swift" for x in inputs["rawProtos"]}
    found_raw=set();found_generated=set();copies=[]
    for item in z.infolist():
        name=item.filename
        if item.is_dir() or not name.startswith(prefix):continue
        local=name[len(prefix):];destination=None;role=None
        if local.startswith("candidate-heart/dist/ios/protobuf/"):
            leaf=local.removeprefix("candidate-heart/dist/ios/protobuf/")
            need(leaf in raw_names and "/" not in leaf,"exact nine original raw outputs")
            found_raw.add(leaf);role="raw";destination=host["output"]/relative(local)
        elif local.startswith("candidate-swift/Dependencies/Middleware/"):
            role="middleware";destination=host["output"]/relative(local)
        elif local.startswith("candidate-swift/"):
            within=local.removeprefix("candidate-swift/")
            if any(within==scope or within.startswith(scope+"/") for scope in inputs["outputsScopes"]):
                role="generated";destination=host["output"]/relative(local);found_generated.add(within)
        if destination is None:continue
        budget.pulse()
        body=member(z,name)
        mode=stat.S_IMODE(item.external_attr>>16)
        need(mode in (0o600,0o644),"original generated text file mode")
        reference=api["put"](destination,body,mode)
        copies.append({"role":role,"originalArtifactMember":name,"originalMode":mode,
                       "original":hashed(body),"copy":reference,"metadata":api["state"](destination)})
    need(found_raw==raw_names and len(found_raw)==9 and found_generated,
         "complete original raw and generated output roles")
    retained=api["write_json"](host["output"]/"completed-generation/output-copies.json",copies)
    raw_rows=api["bounded_output_files"](host["output"]/"candidate-heart/dist/ios/protobuf",budget,32)
    need(len(raw_rows)==9,"nine genuine raw Swift outputs reused")
    for archive in reuse["archives"].values():archive.close()
    return raw_rows,retained
