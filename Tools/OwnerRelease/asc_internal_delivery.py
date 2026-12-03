#!/usr/bin/env python3
"""Inactive, exact-owner App Store Connect completion; no public release route.

This is new endpoint/receipt wiring. Authentication reuses the three whole
original ES256 definitions from the authenticated owner readiness controller.
No key/certificate/profile is created, copied, printed or placed in evidence.
Only a Root-activated request and the successful original upload receipt may
reach HTTP. Offline tests inject response fixtures and do not establish delivery.
"""
from __future__ import annotations
import argparse
import ast
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import shlex
import signal
import stat
import subprocess
import sys
import time
import types
import urllib.error
import urllib.parse
import urllib.request

sys.dont_write_bytecode=True
MIB=1024**2
AUTH_SHA="79770ca8f986ac8be3961f36c8a2c2612fd7811cf28c727e7c6713db562d053b"
AUTH_GIT="e15df46001d1696212419397b727285ccbb0ff79"
AUTH_NAMES={"auth_require","es256_der_to_jws","OriginalKeyES256"}
SUCCESS="PASS_OWNER_RELEASE_INTERNAL_TESTFLIGHT"
PENDING="PENDING_OWNER_RELEASE_INTERNAL_TESTFLIGHT"
UPLOAD_STATUS="UPLOAD_AND_STATUS_COMMANDS_EXIT0_ROOT_PROCESSING_QUALIFICATION_PENDING"
ORIGIN="https://api.appstoreconnect.apple.com"
LIMITS={"deadlineSeconds":600,"pollSeconds":15,"maxPolls":24,"maxHTTPRequests":128,
        "maxMutations":2,"responseBytes":2*MIB,"retainedResponseBytes":32*MIB}
INTERNAL_STATES={"PROCESSING","PROCESSING_EXCEPTION","MISSING_EXPORT_COMPLIANCE",
 "READY_FOR_BETA_TESTING","IN_BETA_TESTING","EXPIRED","IN_EXPORT_COMPLIANCE_REVIEW"}
BUILD_QUERY={"include":"app,preReleaseVersion,appEncryptionDeclaration",
 "fields[builds]":"version,uploadedDate,expired,processingState,usesNonExemptEncryption,app,preReleaseVersion,appEncryptionDeclaration",
 "fields[apps]":"bundleId","fields[preReleaseVersions]":"version,platform",
 "fields[appEncryptionDeclarations]":"appEncryptionDeclarationState"}
GROUP_QUERY={"include":"app","fields[betaGroups]":"name,isInternalGroup,publicLinkEnabled,hasAccessToAllBuilds,app",
             "fields[apps]":"bundleId"}
DECLARATION_ATTRIBUTES=("usesEncryption","exempt","containsProprietaryCryptography",
 "containsThirdPartyCryptography","availableOnFrenchStore","platform","appEncryptionDeclarationState")
DECLARATION_QUERY={"include":"app","fields[appEncryptionDeclarations]":",".join(DECLARATION_ATTRIBUTES)+",app",
                   "fields[apps]":"bundleId"}
STAT_FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")

def require(value,message):
    if not value: raise ValueError(message)

def resource_id(value):
    require(isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9-]{1,128}",value),"Exact opaque Apple resource ID required")
    return value

def utc(value):
    require(isinstance(value,str),"Original Apple timestamp required")
    parsed=dt.datetime.fromisoformat(value.replace("Z","+00:00"))
    require(parsed.tzinfo is not None,"Timestamp must include its time zone")
    return parsed.timestamp()

def whole(path,maximum=32*MIB):
    p=Path(path)
    require(p.is_absolute() and p.resolve(strict=True)==p,"Physical absolute input required")
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size<=maximum,"Bounded regular input required")
        with os.fdopen(fd,"rb",closefd=False) as stream: raw=stream.read(maximum+1)
        after=os.fstat(fd);named=p.lstat()
        require(len(raw)==before.st_size and all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in STAT_FIELDS),
                "Whole source/evidence changed while read")
    finally: os.close(fd)
    return raw

def ref(path,raw):
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def read_ref(row,maximum=32*MIB):
    require(isinstance(row,dict) and set(("path","bytes","sha256")).issubset(row),"Whole original reference required")
    raw=whole(row["path"],maximum)
    require(ref(row["path"],raw)=={k:row[k] for k in ("path","bytes","sha256")},"Original bytes/hash differ")
    return raw

def json_ref(row,maximum=32*MIB):
    return json.loads(read_ref(row,maximum))

def write(path,value):
    raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    p=Path(path);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with p.open("xb") as stream: stream.write(raw)
    return ref(p,raw)

def resource(document,kind,identifier=None):
    item=document.get("data")
    require(isinstance(item,dict) and item.get("type")==kind,"Apple resource type differs")
    resource_id(item.get("id"))
    if identifier is not None: require(item["id"]==identifier,"Apple resource ID differs")
    return item

def related(item,name,kind,nullable=False):
    relationship=item.get("relationships",{}).get(name)
    require(isinstance(relationship,dict) and "data" in relationship,"Requested relationship data absent")
    row=relationship["data"]
    if nullable and row is None: return None
    require(isinstance(row,dict) and row.get("type")==kind,"Apple relationship type differs")
    return resource_id(row.get("id"))

def included(document,kind,identifier):
    rows=[x for x in document.get("included",[]) if x.get("type")==kind and x.get("id")==identifier]
    require(len(rows)==1,"Exactly one requested included resource required")
    return rows[0]

def complete_collection(document,kind,maximum=200):
    rows=document.get("data")
    require(isinstance(rows,list) and len(rows)<=maximum and not document.get("links",{}).get("next"),
            "Complete bounded Apple collection required; pagination is not silently omitted")
    total=document.get("meta",{}).get("paging",{}).get("total")
    require(total is None or type(total) is int and total==len(rows),"Apple paging total differs")
    ids=[]
    for row in rows:
        require(row.get("type")==kind,"Apple collection resource type differs")
        ids.append(resource_id(row.get("id")))
    require(len(ids)==len(set(ids)),"Duplicate Apple resource ID")
    return rows

def selection(request):
    require(request.get("ready") is True and request.get("phase")=="asc-internal-delivery","Inactive internal-delivery request")
    asc=request["asc"];decision=request["ownerDecision"]
    require(decision.get("confirmed") is True and asc["bundleID"]==decision["bundleIDs"]["Anytype"],"Final Bundle decision differs")
    require(re.fullmatch(r"\d+",asc.get("appID","")),"Exact ASC app ID required")
    p=request.get("postUpload")
    require(isinstance(p,dict),"Explicit post-upload inputs required")
    auth=p.get("authorization",{})
    require(set(auth)=={"observeProcessing","associateExistingInternalGroup","applyExistingExportCompliance"}
            and auth["observeProcessing"] is True and auth["associateExistingInternalGroup"] is True
            and type(auth["applyExistingExportCompliance"]) is bool,"Separate internal-only authorizations required")
    require(p.get("publicOrExternalDelivery") is False and p.get("createAppleResources") is False,
            "No public/external delivery or resource creation")
    group=p.get("existingInternalGroup",{})
    resource_id(group.get("id"))
    require(isinstance(group.get("name"),str) and 0<len(group["name"])<=200 and group.get("appID")==asc["appID"],
            "Exact existing app-specific internal group required")
    compliance=p.get("exportCompliance",{})
    require(type(compliance.get("usesNonExemptEncryption")) is bool,"Explicit owner-qualified export classification required; no default")
    declaration=compliance.get("existingDeclarationID")
    if compliance["usesNonExemptEncryption"]:
        resource_id(declaration)
        require(set(compliance.get("declarationAttributes",{}))==set(DECLARATION_ATTRIBUTES)
                and compliance["declarationAttributes"]["appEncryptionDeclarationState"]=="APPROVED",
                "Exact existing approved declaration attributes required")
    else:
        require(declaration is None and compliance.get("declarationAttributes") is None,
                "Non-declaration classification must be explicit, not an invented declaration")
    if p.get("expectedBuildID") is not None: resource_id(p["expectedBuildID"])
    limits=p.get("limits")
    require(limits==LIMITS,"Exact reviewed post-upload time/count/retention bounds required")
    require(request["limits"]["processingSeconds"]>=LIMITS["deadlineSeconds"]+30,
            "Outer owner must retain processing and cleanup allowance")
    return {"appID":asc["appID"],"bundleID":asc["bundleID"],"version":request["version"],"build":request["build"],
            "group":{k:group[k] for k in ("id","name","appID")},"compliance":compliance,"authorization":auth,"expectedBuildID":p.get("expectedBuildID"),
            "limits":dict(limits),"source":request["source"],"releaseBindingSHA256":p["releaseBindingSHA256"]}

def release_binding(request):
    fields=("source","ownerDecision","ownerDecisionReceipt","rootQualification","qualifiedProducts",
            "effectiveInputs","nativeBuildEnvironment","qualifiedSourceSnapshot","sdkImporter","exportOptions",
            "profiles","expectedEntitlements","version","build","certificateSHA1")
    if request.get("sourceMode")=="application-v1":
        fields+=("sourceMode","toolchain","releaseApplication","controls")
    raw=json.dumps({k:request[k] for k in fields},sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()

def parent_admission(document,request,request_ref,prior_ref):
    require(document.get("schema")=="pinkha-owner-post-upload-parent-admission-v1"
            and document.get("status")=="PASS_CURRENT_RELEASE_SOURCE_PROFILE_IPA_ADMISSION"
            and document.get("request")==request_ref and document.get("priorUpload")==prior_ref
            and document.get("releaseBindingSHA256")==release_binding(request),
            "Current parent source/profile/IPA admission required")
    expected=request["controls"]["releaseRunner"]
    require(all(document.get("runner",{}).get(k)==expected.get(k) for k in ("bytes","sha256")),
            "Parent admission belongs to another source-controlled runner")
    require(all(document.get("internalDeliveryControl",{}).get(k)==request["controls"]["internalDelivery"].get(k)
                for k in ("bytes","sha256")),"Parent names a different internal-delivery control")
    require(all(isinstance(document.get(k),dict) for k in
      ("sourceAdmission","profilePreflight","ipaVerification","ipaExtraction","internalDeliveryControl")),
      "Complete actual parent source/profile/IPA verification references required")
    return document

def original_altool(asc,arguments):
    fixed=["xcrun","altool"]+arguments+["--api-key",asc["apiKeyID"],"--api-issuer",asc["issuerID"],"--output-format","json"]
    return ["/bin/bash","-c",'set +x; source "$HOME/.config/apple-signing/env.sh"; exec '+shlex.join(fixed)]

def upload_facts(request,prior,old,absence,root_qualification,legal,group_qualification):
    selected=selection(request)
    require(prior.get("schema")=="pinkha-owner-release-phase-receipt-v1" and prior.get("phase")=="asc-upload"
            and prior.get("status")==UPLOAD_STATUS and prior.get("sourceUnchanged") is True
            and prior.get("cleanup",{}).get("status")=="PASS" and prior.get("knownGroupsClosed") is True,
            "Successful literal original upload and positive closure required")
    require(old.get("phase")=="asc-upload" and old.get("ready") is True
            and old.get("authorization",{}).get("ascValidation") is True
            and old.get("authorization",{}).get("testFlightUpload") is True
            and prior["bindingSHA256"]==selected["releaseBindingSHA256"]==release_binding(old)==release_binding(request),
            "Original upload Release binding differs")
    require(all(old["asc"][k]==request["asc"][k] for k in ("appID","bundleID","apiKeyID","issuerID"))
            and old["version"]==request["version"] and old["build"]==request["build"]
            and old["source"]==request["source"],"Original upload app/source/version/build/auth identity differs")
    rows=prior.get("commands",[])
    require(rows and all(row.get("invoked") is True and row.get("outcome",{}).get("status")=="PASS_COMMAND"
      and row["outcome"].get("exitCode")==0 and row["outcome"].get("ownedGroupObservationStatus")=="ABSENT_ESRCH"
      and not row["outcome"].get("cleanupErrors") for row in rows),"Original upload commands not fully closed/successful")
    upload=[row for row in rows if row["label"]=="asc-upload"];status=[row for row in rows if row["label"]=="asc-processing"]
    require(len(upload)==len(status)==1,"Exactly one original upload and status command required")
    upload,status=upload[0],status[0]
    require(upload["argv"]==original_altool(old["asc"],["--upload-package",prior["ipa"]["path"],"--wait"]),
            "Original upload did not name this exact IPA")
    require(status["argv"]==original_altool(old["asc"],["--build-status","--apple-id",old["asc"]["appID"],
        "--bundle-version",old["build"],"--bundle-short-version-string",old["version"],"--platform","ios","--wait"]),
            "Original status command selected another build")
    start=upload["outcome"]["startedAt"];finish=upload["outcome"]["finishedAt"];status_end=status["outcome"]["finishedAt"]
    require(all(type(v) in (int,float) for v in (start,finish,status_end))
            and start<=finish<=status["outcome"]["startedAt"]<=status_end
            and status_end-start<=old["limits"]["phaseSeconds"],"Original command chronology differs")
    require(absence.get("schema")=="pinkha-owner-asc-build-absence-v1" and absence.get("status")=="VERIFIED_ABSENT"
            and absence.get("openDelivery") is False and 0<=start-absence["observedAtUnix"]<=900,
            "Original pre-upload unique-build admission absent/stale")
    require(all(absence.get(k)==selected[k] for k in ("appID","bundleID","version","build")),"Original absence qualification identity differs")
    require(root_qualification.get("schema")=="pinkha-owner-internal-delivery-qualification-v1"
            and root_qualification.get("status")=="ROOT_QUALIFIED_FOR_INTERNAL_TESTFLIGHT"
            and root_qualification.get("releaseBindingSHA256")==selected["releaseBindingSHA256"]
            and root_qualification.get("sourceAcceptanceComplete") is True
            and root_qualification.get("minimumOSPerTargetQualified") is True
            and root_qualification.get("unmetGates")==[] and root_qualification.get("waivers")==[]
            and root_qualification.get("priorUpload")==request["priorPhase"]
            and root_qualification.get("ipa")==prior["ipa"],"Root source/minimum-OS/upload qualification required")
    require(all(root_qualification.get(k)==selected[k] for k in ("appID","bundleID","version","build")),"Root delivery identity differs")
    require(legal.get("schema")=="pinkha-owner-existing-export-compliance-qualification-v1"
            and legal.get("status")=="OWNER_APPROVED_EXISTING_CLASSIFICATION"
            and legal.get("appID")==selected["appID"] and legal.get("bundleID")==selected["bundleID"]
            and legal.get("sourceCommit")==selected["source"]["commit"] and legal.get("sourceTree")==selected["source"]["tree"]
            and legal.get("ipa")==prior["ipa"],"Explicit existing export-compliance decision must bind this exact source/IPA")
    require(all(legal.get(k)==selected["compliance"][k] for k in
      ("usesNonExemptEncryption","existingDeclarationID","declarationAttributes")),"Do not derive or substitute legal classification")
    require(group_qualification.get("schema")=="pinkha-owner-existing-internal-group-qualification-v1"
            and group_qualification.get("status")=="ROOT_CONFIRMED_EXISTING_INTERNAL_GROUP"
            and group_qualification.get("group")==selected["group"] and group_qualification.get("bundleID")==selected["bundleID"],
            "Existing app-specific internal-group owner selection required")
    return {**selected,"ipa":prior["ipa"],"uploadStartedAt":start,"uploadFinishedAt":finish,
            "originalStatusFinishedAt":status_end,"uploadedDateEarliest":start-60,"uploadedDateLatest":status_end+60,
            "bindingMethod":"whole IPA -> original successful upload argv -> original absence -> unique exact Apple app/version/build/uploadedDate",
            "appleServerIPASHA256Attested":False,"priorAggregateStatus":prior["status"]}

def validate_app(document,facts):
    app=resource(document,"apps",facts["appID"])
    require(app.get("attributes",{}).get("bundleId")==facts["bundleID"],"ASC app/final Bundle mismatch")
    return app

def validate_build(document,facts):
    build=resource(document,"builds",facts.get("selectedBuildID"))
    if facts.get("expectedBuildID") is not None: require(build["id"]==facts["expectedBuildID"],"Explicit expected build ID differs")
    attrs=build.get("attributes",{})
    require(attrs.get("version")==facts["build"] and attrs.get("expired") is False,"Build number/expiry differs")
    stamp=utc(attrs.get("uploadedDate"))
    require(facts["uploadedDateEarliest"]<=stamp<=facts["uploadedDateLatest"],"Remote build is outside original upload interval")
    require(related(build,"app","apps")==facts["appID"],"Build belongs to another app")
    app=included(document,"apps",facts["appID"])
    require(app.get("attributes",{}).get("bundleId")==facts["bundleID"],"Build's app Bundle differs")
    pre=related(build,"preReleaseVersion","preReleaseVersions")
    pre_row=included(document,"preReleaseVersions",pre)
    require(pre_row.get("attributes",{}).get("version")==facts["version"]
            and pre_row["attributes"].get("platform")=="IOS","Marketing version/platform differs")
    state=attrs.get("processingState")
    require(state in {"PROCESSING","FAILED","INVALID","VALID"},"Unknown Apple processing state")
    require(state not in {"FAILED","INVALID"},"Apple reported terminal build processing failure: "+str(state))
    actual=attrs.get("usesNonExemptEncryption")
    require(actual is None or type(actual) is bool,"Unexpected encryption classification type")
    related(build,"appEncryptionDeclaration","appEncryptionDeclarations",nullable=True)
    return build

def discover_build(document,facts):
    rows=complete_collection(document,"builds",200)
    require(len(rows)<=1,"Multiple builds match exact app/version/build; no automatic choice")
    if not rows: return None
    return validate_build({**document,"data":rows[0]},facts)

def validate_group(document,facts):
    group=resource(document,"betaGroups",facts["group"]["id"])
    attrs=group.get("attributes",{})
    require(attrs.get("name")==facts["group"]["name"] and attrs.get("isInternalGroup") is True
            and attrs.get("publicLinkEnabled") is False and type(attrs.get("hasAccessToAllBuilds")) is bool,
            "Exact existing internal-only, non-public group required")
    require(related(group,"app","apps")==facts["appID"],"Beta group belongs to another app")
    app=included(document,"apps",facts["appID"])
    require(app.get("attributes",{}).get("bundleId")==facts["bundleID"],"Group app Bundle differs")
    return {k:attrs[k] for k in ("name","isInternalGroup","publicLinkEnabled","hasAccessToAllBuilds")}

def validate_declaration(document,facts):
    selected=facts["compliance"]
    row=resource(document,"appEncryptionDeclarations",selected["existingDeclarationID"])
    require(related(row,"app","apps")==facts["appID"],"Export declaration belongs to another app")
    app=included(document,"apps",facts["appID"])
    require(app.get("attributes",{}).get("bundleId")==facts["bundleID"],"Declaration app Bundle differs")
    attrs=row.get("attributes",{})
    require({k:attrs.get(k) for k in DECLARATION_ATTRIBUTES}==selected["declarationAttributes"]
            and attrs.get("appEncryptionDeclarationState")=="APPROVED","Existing export declaration is not the exact approved decision")
    require(str(attrs.get("platform","")).upper()=="IOS","Existing declaration platform differs")
    require(all(type(attrs.get(k)) is bool for k in DECLARATION_ATTRIBUTES[:5]),"Existing declaration booleans absent")
    return row

def compliance_patch(build,facts):
    """No classification is inferred. Only the explicit existing decision may fill missing fields."""
    expected=facts["compliance"];actual=build["attributes"].get("usesNonExemptEncryption")
    require(actual is None or actual is expected["usesNonExemptEncryption"],"Existing Apple export classification conflicts; stop for owner review")
    existing=related(build,"appEncryptionDeclaration","appEncryptionDeclarations",nullable=True)
    require(existing in (None,expected["existingDeclarationID"]),"Existing Apple declaration conflicts; no replacement")
    data={"type":"builds","id":build["id"]}
    if actual is None: data["attributes"]={"usesNonExemptEncryption":expected["usesNonExemptEncryption"]}
    if expected["usesNonExemptEncryption"] and existing is None:
        data["relationships"]={"appEncryptionDeclaration":{"data":{"type":"appEncryptionDeclarations","id":expected["existingDeclarationID"]}}}
    if len(data)==2: return None
    require(facts["authorization"]["applyExistingExportCompliance"] is True,
            "Explicit authorization to apply the supplied existing export decision required")
    return {"data":data}

def check_compliance_readback(build,facts):
    require(build["attributes"].get("usesNonExemptEncryption") is facts["compliance"]["usesNonExemptEncryption"],
            "Apple export classification readback differs")
    require(related(build,"appEncryptionDeclaration","appEncryptionDeclarations",nullable=True)==facts["compliance"]["existingDeclarationID"],
            "Apple existing declaration readback differs")

def member_ids(document):
    return {row["id"] for row in complete_collection(document,"builds",200)}

def internal_state(document,facts):
    row=resource(document,"buildBetaDetails")
    require(related(row,"build","builds")==facts["selectedBuildID"],"Beta detail belongs to another build")
    state=row.get("attributes",{}).get("internalBuildState")
    require(state in INTERNAL_STATES,"Unknown internal beta state")
    require(state not in {"PROCESSING_EXCEPTION","EXPIRED"},"Terminal internal beta state: "+str(state))
    return state

def operation(facts,name,build_id=None,patch=None):
    """Closed endpoint set. No arbitrary URL, tester/group creation, review or public-release operation."""
    app=resource_id(facts["appID"]);group=resource_id(facts["group"]["id"])
    if name=="app": return "GET","/v1/apps/"+app,{"fields[apps]":"bundleId"},None,200
    if name=="discover":
        return "GET","/v1/builds",{**BUILD_QUERY,"filter[app]":app,"filter[version]":facts["build"],
                                  "filter[preReleaseVersion.version]":facts["version"],"limit":"200"},None,200
    if name=="group": return "GET","/v1/betaGroups/"+group,dict(GROUP_QUERY),None,200
    if name=="members": return "GET","/v1/betaGroups/"+group+"/relationships/builds",{"limit":"200"},None,200
    if name=="declaration":
        identifier=resource_id(facts["compliance"]["existingDeclarationID"])
        return "GET","/v1/appEncryptionDeclarations/"+identifier,dict(DECLARATION_QUERY),None,200
    identifier=resource_id(build_id)
    require(facts.get("selectedBuildID")==identifier,"Mutation/read must use the already-qualified unique build ID")
    if name=="build": return "GET","/v1/builds/"+identifier,dict(BUILD_QUERY),None,200
    if name=="detail":
        return "GET","/v1/builds/"+identifier+"/buildBetaDetail",{"include":"build","fields[buildBetaDetails]":"internalBuildState,build",
                                                                  "fields[builds]":"version"},None,200
    if name=="compliance":
        require(isinstance(patch,dict) and set(patch)=={"data"},"Exact supplied decision payload required")
        data=patch["data"];require(data.get("type")=="builds" and data.get("id")==identifier,"Compliance build differs")
        expected={"type":"builds","id":identifier}
        if "attributes" in data: expected["attributes"]={"usesNonExemptEncryption":facts["compliance"]["usesNonExemptEncryption"]}
        if "relationships" in data:
            require(facts["compliance"]["usesNonExemptEncryption"] is True,"No invented declaration")
            expected["relationships"]={"appEncryptionDeclaration":{"data":{"type":"appEncryptionDeclarations","id":facts["compliance"]["existingDeclarationID"]}}}
        require(data==expected and len(data)>2 and facts["authorization"]["applyExistingExportCompliance"] is True,
                "Only exact authorized existing export fields may change")
        return "PATCH","/v1/builds/"+identifier,{},patch,200
    if name=="associate":
        require(facts["authorization"]["associateExistingInternalGroup"] is True,"Internal-group association not authorized")
        return "POST","/v1/betaGroups/"+group+"/relationships/builds",{},{"data":[{"type":"builds","id":identifier}]},204
    raise ValueError("Operation is not part of internal-only delivery")

class PendingDelivery(Exception):
    pass

class Polls:
    def __init__(self,limits,clock=time.monotonic,sleep=time.sleep):
        self.limits=limits;self.clock=clock;self.sleep=sleep;self.deadline=clock()+limits["deadlineSeconds"];self.count=0
    def pulse(self):
        if self.clock()>=self.deadline: raise PendingDelivery("Bounded processing/readback deadline; no delivery PASS")
    def wait(self,reason):
        self.pulse()
        if self.count>=self.limits["maxPolls"] or self.deadline-self.clock()<=self.limits["pollSeconds"]+40:
            raise PendingDelivery(reason)
        self.count+=1;self.sleep(self.limits["pollSeconds"]);self.pulse()

def complete_delivery(api,facts,receipt,polls):
    receipt["binding"]=facts
    validate_app(api("app"),facts)
    group_before=validate_group(api("group"),facts);receipt["groupBefore"]=group_before
    receipt["buildsBefore"]=sorted(member_ids(api("members")))
    while True:
        polls.pulse();build=discover_build(api("discover"),facts)
        if build is not None and build["attributes"]["processingState"]=="VALID": break
        receipt["lastProcessingState"]=None if build is None else build["attributes"]["processingState"]
        polls.wait("PENDING_APPLE_BUILD_PROCESSING")
    facts["selectedBuildID"]=build["id"];receipt["selectedBuildID"]=build["id"]
    receipt["processingState"]="VALID";receipt["testFlightProcessingAccepted"]=True
    if facts["compliance"]["usesNonExemptEncryption"]:
        validate_declaration(api("declaration"),facts)
    patch=compliance_patch(build,facts)
    if patch is not None:
        receipt["complianceMutationNeeded"]=True
        api("compliance",build["id"],patch)
        # No automatic write retry, including a lost HTTP response.
        build=validate_build(api("build",build["id"]),facts)
        check_compliance_readback(build,facts)
    else:
        receipt["complianceMutationNeeded"]=False
        check_compliance_readback(build,facts)
    receipt["exportComplianceReadbackVerified"]=True
    # Revalidate the exact group immediately before its only allowed association.
    require(validate_group(api("group"),facts)==group_before,"Group changed during qualification")
    before=member_ids(api("members"))
    require(before==set(receipt["buildsBefore"]),"Group membership changed concurrently; no write")
    state=internal_state(api("detail",build["id"]),facts);receipt["lastInternalBuildState"]=state
    if state in {"PROCESSING","IN_EXPORT_COMPLIANCE_REVIEW","MISSING_EXPORT_COMPLIANCE"}:
        while state not in {"READY_FOR_BETA_TESTING","IN_BETA_TESTING"}:
            polls.wait("PENDING_APPLE_EXPORT_OR_INTERNAL_PROCESSING")
            current=validate_build(api("build",build["id"]),facts);check_compliance_readback(current,facts)
            state=internal_state(api("detail",build["id"]),facts);receipt["lastInternalBuildState"]=state
    if build["id"] not in before:
        api("associate",build["id"]);receipt["groupAssociationPerformed"]=True
    else: receipt["groupAssociationPerformed"]=False
    while True:
        polls.pulse()
        require(validate_group(api("group"),facts)==group_before,"Group identity/settings changed after association")
        members=member_ids(api("members"));expected=before|{build["id"]}
        require(before.issubset(members) and members.issubset(expected),"Readback lost/added unrelated group membership")
        current=validate_build(api("build",build["id"]),facts);check_compliance_readback(current,facts)
        require(current["attributes"]["processingState"]=="VALID","Build processing changed after association")
        state=internal_state(api("detail",build["id"]),facts)
        receipt["lastInternalBuildState"]=state;receipt["buildsAfter"]=sorted(members)
        if members==expected and state=="IN_BETA_TESTING": break
        polls.wait("PENDING_INTERNAL_GROUP_AVAILABILITY_READBACK")
    polls.pulse()
    receipt.update(status=SUCCESS,internalGroupAvailabilityVerified=True,
                   publicOrExternalDeliveryPerformed=False,testerInvitationsSent=False,
                   onDeviceRuntimeAcceptanceClaimed=False)
    return receipt

class Apple:
    def __init__(self,facts,root,polls,auth_type):
        self.facts=facts;self.root=root;self.polls=polls;self.auth=auth_type
        self.rows=[];self.total=0;self.mutations=[];self.used_mutations=set()
    def __call__(self,name,build_id=None,patch=None):
        self.polls.pulse()
        method,path,parameters,body,expected=operation(self.facts,name,build_id,patch)
        require(len(self.rows)<self.facts["limits"]["maxHTTPRequests"],"Exact Apple request cap exceeded")
        mutation=method!="GET"
        if mutation:
            require(name not in self.used_mutations and len(self.mutations)<self.facts["limits"]["maxMutations"],
                    "No automatic mutation retry or extra write")
            self.used_mutations.add(name)
        number=len(self.rows)+1
        entry={"operation":name,"method":method,"path":path,"parameters":parameters,"body":body,
               "startedAt":time.time(),"expectedHTTPStatus":expected,"mutation":mutation,"httpAttempted":False,"responseReceived":False}
        self.rows.append(entry)
        if mutation: self.mutations.append(entry)
        # Write-ahead request evidence distinguishes a lost response from no attempt.
        write(self.root/("%03d-%s.request.json"%(number,name)),entry)
        now=int(time.time())
        key_path=Path(os.environ["ASC_KEY_PATH"]).expanduser()
        key_info=key_path.lstat()
        require(stat.S_ISREG(key_info.st_mode) and key_info.st_uid==os.geteuid()
                and key_info.st_mode & 0o077==0 and key_info.st_size<=16384,"Existing protected key resource required")
        key=whole(key_path,16384)
        token=self.auth.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":now,"exp":now+600,"aud":"appstoreconnect-v1"},
                               key,algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
        del key
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,req,fp,code,msg,headers,newurl):
                return None
        url=ORIGIN+path+("?" + urllib.parse.urlencode(parameters) if parameters else "")
        raw_body=None if body is None else json.dumps(body,separators=(",",":")).encode()
        headers={"Authorization":"Bearer "+token,"Accept":"application/json"}
        if raw_body is not None: headers["Content-Type"]="application/json"
        request=urllib.request.Request(url,data=raw_body,headers=headers,method=method)
        response=None
        try:
            remaining=self.polls.deadline-self.polls.clock()
            require(remaining>1,"No bounded Apple response time remains")
            entry["httpAttempted"]=True
            write(self.root/("%03d-%s.attempt.json"%(number,name)),entry)
            try:
                response=urllib.request.build_opener(NoRedirect).open(request,timeout=min(30,remaining))
            except urllib.error.HTTPError as error:
                response=error
            with response:
                status=response.code
                raw=response.read(self.facts["limits"]["responseBytes"]+1)
            require(len(raw)<=self.facts["limits"]["responseBytes"],"Bounded Apple response exceeded")
            self.total+=len(raw)
            require(self.total<=self.facts["limits"]["retainedResponseBytes"],"Apple aggregate response cap exceeded")
            entry.update(responseReceived=True,httpStatus=status,finishedAt=time.time(),
                         response=write(self.root/("%03d-%s.response.original.json"%(number,name)),raw))
            write(self.root/("%03d-%s.result.json"%(number,name)),entry)
            require(status==expected,"Apple HTTP status differs: "+str(status)+"; no automatic retry")
            self.polls.pulse()
            if status==204:
                require(raw==b"","Unexpected body on Apple 204")
                return None
            return json.loads(raw)
        except BaseException as error:
            entry["terminalError"]={"type":type(error).__name__,
              "message":str(error) if isinstance(error,(ValueError,PendingDelivery)) else "Bounded Apple transport failed; no automatic write retry"}
            if "finishedAt" not in entry: entry["finishedAt"]=time.time()
            failure=self.root/("%03d-%s.failure.json"%(number,name))
            if not failure.exists(): write(failure,entry)
            raise
        finally:
            del token
            # Authorization/key material is never part of the retained request rows.

def load_original_auth(row):
    raw=read_ref(row,64*1024)
    require(hashlib.sha256(raw).hexdigest()==AUTH_SHA and row.get("gitBlob")==AUTH_GIT,"Whole original owner ES256 source differs")
    tree=ast.parse(raw.decode("utf-8"))
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in AUTH_NAMES]
    require({n.name for n in nodes}==AUTH_NAMES and len(nodes)==3,"Original auth definitions incomplete")
    namespace=dict(globals())
    exec(compile(ast.Module(body=nodes,type_ignores=[]),row["path"],"exec"),namespace)
    return namespace["OriginalKeyES256"],raw

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--request",required=True,type=Path);parser.add_argument("--request-sha256",required=True)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--parent-admission",required=True,type=Path);parser.add_argument("--parent-admission-sha256",required=True)
    args=parser.parse_args()
    raw=whole(args.request);require(hashlib.sha256(raw).hexdigest()==args.request_sha256,"Exact activated request differs")
    request=json.loads(raw);selected=selection(request)  # No files, credentials or HTTP before this refusal.
    root=args.output;require(root.is_absolute() and not root.exists() and root.parent.resolve(strict=True)==root.parent,
                             "Fresh exact child evidence root required")
    require(root.name=="asc-internal-delivery","Fixed child evidence namespace required")
    require(os.geteuid()==501 and os.environ["APPLE_TEAM_ID"]=="NA6HPWARQ2"
            and os.environ["ASC_KEY_ID"]==request["asc"]["apiKeyID"]
            and os.environ["ASC_ISSUER_ID"]==request["asc"]["issuerID"],"Existing owner team/key/issuer differs")
    os.umask(0o077);root.mkdir(mode=0o700)
    receipt={"schema":"pinkha-owner-asc-internal-delivery-receipt-v1","status":"FAIL","startedAt":time.time(),
             "testFlightProcessingAccepted":False,"internalGroupAvailabilityVerified":False,
             "publicOrExternalDeliveryPerformed":False,"newAppleResources":0,"ipaServerSHA256Attested":False}
    api=None;polls=Polls(selected["limits"]);auth=None
    old_handlers={}
    def cancelled(signum,frame):
        raise KeyboardInterrupt("Original owned internal-delivery group cancelled")
    try:
        for signum in (signal.SIGTERM,signal.SIGINT): old_handlers[signum]=signal.signal(signum,cancelled)
        receipt["request"]=write(root/"request.original.json",raw)
        parent_raw=whole(args.parent_admission,8*MIB)
        require(hashlib.sha256(parent_raw).hexdigest()==args.parent_admission_sha256,"Exact parent admission differs")
        parent=parent_admission(json.loads(parent_raw),request,ref(args.request,raw),request["priorPhase"])
        require(args.parent_admission==root.parent/"post-upload.parent-admission.json","Parent evidence namespace differs")
        receipt["parentAdmission"]=write(root/"parent-admission.original.json",parent_raw)
        for name in ("sourceAdmission","profilePreflight","ipaVerification","ipaExtraction","internalDeliveryControl","runner"):
            read_ref(parent[name],64*MIB)
        prior=json_ref(request["priorPhase"],64*MIB);old=json_ref(prior["request"])
        require(parent["ipa"]==prior["ipa"],"Parent and original uploaded IPA identity differ")
        # Parent rehashes the whole IPA and all commands. Child rejoins every small original.
        for row in prior["commands"]:
            require(json_ref(row["originalResult"],8*MIB)==row["outcome"],"Original owner result differs")
        absence=json_ref(old["asc"]["duplicateBuildQualification"],8*MIB)
        p=request["postUpload"]
        original_rows={"prior-upload":request["priorPhase"],"prior-request":prior["request"],
          "absence":old["asc"]["duplicateBuildQualification"],"absence-apple":absence["originalAppleResponse"],
          "root-delivery-qualification":p["rootQualification"],
          "existing-legal-qualification":p["exportCompliance"]["qualification"],
          "existing-group-qualification":p["existingInternalGroup"]["qualification"]}
        legal=json_ref(p["exportCompliance"]["qualification"],8*MIB)
        group_qualification=json_ref(p["existingInternalGroup"]["qualification"],8*MIB)
        original_rows["existing-legal-decision"]=legal["decisionEvidence"]
        original_rows["existing-group-apple"]=group_qualification["originalAppleResponse"]
        receipt["originals"]={}
        for name,row in original_rows.items():
            body=read_ref(row,64*MIB)
            receipt["originals"][name]={"input":row,"retained":write(root/(name+".original.json"),body)}
        facts=upload_facts(request,prior,old,absence,json_ref(p["rootQualification"],8*MIB),legal,group_qualification)
        auth,auth_body=load_original_auth(request["controls"]["originalASCAuth"])
        receipt["originalAuthSource"]=write(root/"original-owner-ES256-source.py",auth_body)
        api=Apple(facts,root/"apple",polls,auth)
        complete_delivery(api,facts,receipt,polls)
    except PendingDelivery as error:
        receipt.update(status=PENDING,pendingReason=str(error))
    except BaseException as error:
        receipt.update(status="FAIL",firstFailure={"type":type(error).__name__,
          "message":str(error) if isinstance(error,(ValueError,KeyboardInterrupt)) else "Exact post-upload input/API operation failed; originals retained"})
    finally:
        for signum,handler in old_handlers.items(): signal.signal(signum,handler)
        receipt["finishedAt"]=time.time();receipt["polls"]=polls.count
        receipt["requests"]=[] if api is None else api.rows
        receipt["mutationAttempts"]=[] if api is None else api.mutations
        receipt["authInvocations"]=0 if auth is None else auth.calls
        receipt["authChildOwnership"]="Original openssl children inherit the single original73bb-owned worker group; outer owner proves closure."
        receipt["mutationMayRequireReadOnlyReconciliation"]=any(x.get("httpAttempted") and (not x.get("responseReceived") or x.get("httpStatus")!=x["expectedHTTPStatus"])
                                                               for x in receipt["mutationAttempts"])
        result=write(root/"receipt.json",receipt)
        print(json.dumps({"status":receipt["status"],"receipt":result,
          "testFlightProcessingAccepted":receipt["testFlightProcessingAccepted"],
          "internalGroupAvailabilityVerified":receipt["internalGroupAvailabilityVerified"]}),flush=True)
    return 0 if receipt["status"]==SUCCESS else (2 if receipt["status"]==PENDING else 1)

if __name__=="__main__":
    raise SystemExit(main())
