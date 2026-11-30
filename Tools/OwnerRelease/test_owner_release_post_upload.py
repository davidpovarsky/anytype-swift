#!/usr/bin/env python3
"""NEW offline post-upload boundaries only; fixture responses are not Apple acceptance.

No key/environment/profile is read, HTTP sent, signing/upload performed or
previous 12+5 source tests replayed. Fake time advances the production bounded
poller without sleeping. The production bounds and endpoints remain unchanged.
"""
from __future__ import annotations
import copy
import datetime as dt
import unittest
import asc_internal_delivery as P

def pointer(name,raw=b"fixture"):
    import hashlib
    return {"path":"/fixture/"+name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def prepared():
    request={"ready":True,"phase":"asc-internal-delivery",
      "source":{"root":"/fixture/source","commit":"a"*40,"tree":"b"*40,"fileCount":3},
      "ownerDecision":{"confirmed":True,"bundleIDs":{"Anytype":"example.owner.app"}},
      "ownerDecisionReceipt":pointer("owner"),"rootQualification":pointer("source-qualified"),
      "qualifiedProducts":{"contract":pointer("products")},"effectiveInputs":{"fixture":"explicit"},
      "nativeBuildEnvironment":{"PINKHA_ANY_NATIVE_ARTIFACT":"verified-unified-v1","PINKHA_NATIVE_T2_AUTHORIZED_READ_V1":"1"},
      "qualifiedSourceSnapshot":pointer("snapshot"),"sdkImporter":pointer("importer"),
      "exportOptions":pointer("options"),"profiles":{"fixture":"not a profile"},
      "expectedEntitlements":{"fixture":"not an entitlement"},"version":"2.3.4","build":"81",
      "certificateSHA1":"C"*40,"asc":{"appID":"1234","bundleID":"example.owner.app","apiKeyID":"A"*10,
        "issuerID":"11111111-2222-3333-4444-555555555555","duplicateBuildQualification":pointer("absence")},
      "limits":{"processingSeconds":630,"phaseSeconds":10800},
      "authorization":{"archive":False,"export":False,"ascValidation":True,"testFlightUpload":False},
      "controls":{"releaseRunner":{"bytes":10,"sha256":"d"*64},"internalDelivery":pointer("internalDeliveryControl")},
      "priorPhase":pointer("upload-receipt")}
    request["postUpload"]={"authorization":{"observeProcessing":True,"associateExistingInternalGroup":True,
        "applyExistingExportCompliance":True},"publicOrExternalDelivery":False,"createAppleResources":False,
      "releaseBindingSHA256":None,"expectedBuildID":None,"rootQualification":pointer("delivery-qualified"),
      "existingInternalGroup":{"id":"group-1","name":"Owner Internal","appID":"1234","qualification":pointer("group-qualified")},
      "exportCompliance":{"usesNonExemptEncryption":False,"existingDeclarationID":None,
        "declarationAttributes":None,"qualification":pointer("legal-qualified")},"limits":dict(P.LIMITS)}
    request["postUpload"]["releaseBindingSHA256"]=P.release_binding(request)
    old=copy.deepcopy(request);old["phase"]="asc-upload";old["authorization"]["testFlightUpload"]=True
    ipa=pointer("original.ipa",b"whole IPA fixture")
    start=2000000000.0
    commands=[]
    for label,argv,a,b in [
      ("asc-upload",P.original_altool(old["asc"],["--upload-package",ipa["path"],"--wait"]),start,start+15),
      ("asc-processing",P.original_altool(old["asc"],["--build-status","--apple-id","1234","--bundle-version","81",
        "--bundle-short-version-string","2.3.4","--platform","ios","--wait"]),start+16,start+25)]:
        outcome={"status":"PASS_COMMAND","exitCode":0,"ownedGroupObservationStatus":"ABSENT_ESRCH",
                 "cleanupErrors":[],"startedAt":a,"finishedAt":b}
        commands.append({"label":label,"argv":argv,"invoked":True,"outcome":outcome,
                         "originalResult":pointer(label+"-result"),"originalLog":pointer(label+"-log")})
    prior={"schema":"pinkha-owner-release-phase-receipt-v1","phase":"asc-upload","status":P.UPLOAD_STATUS,
      "sourceUnchanged":True,"cleanup":{"status":"PASS"},"knownGroupsClosed":True,"bindingSHA256":P.release_binding(old),
      "commands":commands,"ipa":ipa,"request":pointer("old-request")}
    absence={"schema":"pinkha-owner-asc-build-absence-v1","status":"VERIFIED_ABSENT","openDelivery":False,
      "appID":"1234","bundleID":"example.owner.app","version":"2.3.4","build":"81","observedAtUnix":start-5,
      "originalAppleResponse":pointer("absence-api")}
    qualification={"schema":"pinkha-owner-internal-delivery-qualification-v1","status":"ROOT_QUALIFIED_FOR_INTERNAL_TESTFLIGHT",
      "releaseBindingSHA256":P.release_binding(request),"sourceAcceptanceComplete":True,"minimumOSPerTargetQualified":True,
      "unmetGates":[],"waivers":[],"priorUpload":request["priorPhase"],"ipa":ipa,
      "appID":"1234","bundleID":"example.owner.app","version":"2.3.4","build":"81"}
    legal={"schema":"pinkha-owner-existing-export-compliance-qualification-v1","status":"OWNER_APPROVED_EXISTING_CLASSIFICATION",
      "appID":"1234","bundleID":"example.owner.app","sourceCommit":"a"*40,"sourceTree":"b"*40,"ipa":ipa,
      "usesNonExemptEncryption":False,"existingDeclarationID":None,"declarationAttributes":None,
      "decisionEvidence":pointer("owner-legal-decision")}
    group={"schema":"pinkha-owner-existing-internal-group-qualification-v1","status":"ROOT_CONFIRMED_EXISTING_INTERNAL_GROUP",
      "group":{"id":"group-1","name":"Owner Internal","appID":"1234"},"bundleID":"example.owner.app",
      "originalAppleResponse":pointer("original-group")}
    return request,prior,old,absence,qualification,legal,group

def facts_from(bundle):
    return P.upload_facts(*bundle)

def stamp(value):
    return dt.datetime.fromtimestamp(value,dt.timezone.utc).isoformat()

def app_document(facts):
    return {"data":{"type":"apps","id":facts["appID"],"attributes":{"bundleId":facts["bundleID"]}}}

def build_document(facts,classification=False,state="VALID",declaration=None):
    return {"data":{"type":"builds","id":"build-81","attributes":{"version":facts["build"],"expired":False,
      "uploadedDate":stamp(facts["uploadStartedAt"]+5),"processingState":state,"usesNonExemptEncryption":classification},
      "relationships":{"app":{"data":{"type":"apps","id":facts["appID"]}},
        "preReleaseVersion":{"data":{"type":"preReleaseVersions","id":"version-234"}},
        "appEncryptionDeclaration":{"data":None if declaration is None else {"type":"appEncryptionDeclarations","id":declaration}}}},
      "included":[app_document(facts)["data"],{"type":"preReleaseVersions","id":"version-234",
        "attributes":{"version":facts["version"],"platform":"IOS"}}]}

def group_document(facts):
    return {"data":{"type":"betaGroups","id":facts["group"]["id"],
      "attributes":{"name":facts["group"]["name"],"isInternalGroup":True,"publicLinkEnabled":False,"hasAccessToAllBuilds":False},
      "relationships":{"app":{"data":{"type":"apps","id":facts["appID"]}}}},
      "included":[app_document(facts)["data"]]}

def members_document(values):
    return {"data":[{"type":"builds","id":x} for x in sorted(values)],
            "links":{"next":None},"meta":{"paging":{"total":len(values)}}}

def declaration_attributes():
    return {"usesEncryption":True,"exempt":False,"containsProprietaryCryptography":False,
      "containsThirdPartyCryptography":True,"availableOnFrenchStore":True,"platform":"ios",
      "appEncryptionDeclarationState":"APPROVED"}

def declaration_document(facts):
    return {"data":{"type":"appEncryptionDeclarations","id":facts["compliance"]["existingDeclarationID"],
      "attributes":dict(facts["compliance"]["declarationAttributes"]),
      "relationships":{"app":{"data":{"type":"apps","id":facts["appID"]}}}},
      "included":[app_document(facts)["data"]]}

class Clock:
    def __init__(self): self.value=0.0
    def now(self): return self.value
    def sleep(self,seconds): self.value+=seconds

class FixtureApple:
    def __init__(self,facts):
        self.facts=facts;self.calls=[];self.members={"older-build"};self.classification=False
        self.declaration=None;self.group=group_document(facts);self.states=["VALID"]
        self.after_group_state="IN_BETA_TESTING";self.before_group_state="READY_FOR_BETA_TESTING"
        self.lost_mutation=None;self.preserve_association=True;self.did_associate=False
    def __call__(self,name,build_id=None,patch=None):
        method,path,parameters,body,expected=P.operation(self.facts,name,build_id,patch)
        self.calls.append({"name":name,"method":method,"path":path,"body":body})
        if name==self.lost_mutation:
            raise ConnectionError("offline fixture: response lost after one mutation attempt")
        if name=="app": return app_document(self.facts)
        if name=="group": return copy.deepcopy(self.group)
        if name=="members": return members_document(self.members)
        if name=="discover":
            state=self.states.pop(0) if len(self.states)>1 else self.states[0]
            result=build_document(self.facts,self.classification,state,self.declaration)
            result["data"]=[result["data"]];return result
        if name=="build": return build_document(self.facts,self.classification,"VALID",self.declaration)
        if name=="declaration": return declaration_document(self.facts)
        if name=="compliance":
            data=patch["data"]
            if "attributes" in data: self.classification=data["attributes"]["usesNonExemptEncryption"]
            if "relationships" in data: self.declaration=data["relationships"]["appEncryptionDeclaration"]["data"]["id"]
            return self("build",build_id)
        if name=="associate":
            self.did_associate=True
            if self.preserve_association: self.members.add(build_id)
            return None
        if name=="detail":
            state=self.after_group_state if self.did_associate or build_id in self.members else self.before_group_state
            return {"data":{"type":"buildBetaDetails","id":"detail-81","attributes":{"internalBuildState":state},
               "relationships":{"build":{"data":{"type":"builds","id":build_id}}}}}
        raise AssertionError("Unexpected fixture operation")

def run_fixture(facts,api):
    receipt={"status":"FAIL","testFlightProcessingAccepted":False,"internalGroupAvailabilityVerified":False}
    clock=Clock();polls=P.Polls(dict(P.LIMITS),clock.now,clock.sleep)
    try: P.complete_delivery(api,facts,receipt,polls)
    except P.PendingDelivery as error: receipt.update(status=P.PENDING,pendingReason=str(error))
    return receipt,polls

class PostUploadBoundaries(unittest.TestCase):
    def test_inactive_missing_legal_and_unconfirmed_owner_refuse(self):
        base=prepared()[0]
        for edit in (
          lambda r:r.update(ready=False),
          lambda r:r["ownerDecision"].update(confirmed=False),
          lambda r:r["postUpload"]["exportCompliance"].update(usesNonExemptEncryption=None),
          lambda r:r["postUpload"].update(publicOrExternalDelivery=True),
          lambda r:r["postUpload"].update(createAppleResources=True),
          lambda r:r["postUpload"]["authorization"].update(associateExistingInternalGroup=False)):
            with self.subTest(edit=edit):
                changed=copy.deepcopy(base);edit(changed)
                with self.assertRaises(ValueError): P.selection(changed)

    def test_original_upload_exact_ipa_identity_and_closure_are_required(self):
        base=prepared();self.assertFalse(facts_from(base)["appleServerIPASHA256Attested"])
        for mutate in (
          lambda b:b[1]["commands"][0]["argv"].__setitem__(2,"another IPA command"),
          lambda b:b[1].update(status="FAIL"),
          lambda b:b[1]["cleanup"].update(status="FAIL"),
          lambda b:b[2]["asc"].update(appID="9999"),
          lambda b:b[0].update(build="82"),
          lambda b:b[3].update(observedAtUnix=0),
          lambda b:b[4].update(minimumOSPerTargetQualified=False),
          lambda b:b[5].update(ipa=pointer("different.ipa"))):
            with self.subTest(mutate=mutate):
                changed=copy.deepcopy(base);mutate(changed)
                with self.assertRaises((ValueError,KeyError)): facts_from(changed)

    def test_actual_parent_source_profile_and_runner_proof_are_mandatory(self):
        request,prior,*_=prepared()
        parent={"schema":"pinkha-owner-post-upload-parent-admission-v1",
          "status":"PASS_CURRENT_RELEASE_SOURCE_PROFILE_IPA_ADMISSION","request":pointer("active"),
          "priorUpload":request["priorPhase"],"releaseBindingSHA256":P.release_binding(request),
          "runner":{"bytes":10,"sha256":"d"*64}}
        for key in ("sourceAdmission","profilePreflight","ipaVerification","ipaExtraction","internalDeliveryControl"):
            parent[key]=pointer(key)
        self.assertEqual(P.parent_admission(parent,request,pointer("active"),request["priorPhase"]),parent)
        for key in ("profilePreflight","sourceAdmission","ipaVerification"):
            changed=copy.deepcopy(parent);changed.pop(key)
            with self.assertRaises(ValueError): P.parent_admission(changed,request,pointer("active"),request["priorPhase"])
        changed=copy.deepcopy(parent);changed["runner"]["sha256"]="e"*64
        with self.assertRaises(ValueError): P.parent_admission(changed,request,pointer("active"),request["priorPhase"])

    def test_unique_build_checks_app_bundle_version_platform_and_upload_interval(self):
        facts=facts_from(prepared());good=build_document(facts)
        self.assertEqual(P.validate_build(good,facts)["id"],"build-81")
        for edit in (
          lambda d:d["data"]["attributes"].update(version="82"),
          lambda d:d["data"]["attributes"].update(uploadedDate=stamp(facts["uploadStartedAt"]-1000)),
          lambda d:d["data"]["relationships"]["app"]["data"].update(id="wrong-app"),
          lambda d:d["included"][0]["attributes"].update(bundleId="other.bundle"),
          lambda d:d["included"][1]["attributes"].update(version="3.0"),
          lambda d:d["included"][1]["attributes"].update(platform="MAC_OS")):
            changed=copy.deepcopy(good);edit(changed)
            with self.assertRaises(ValueError): P.validate_build(changed,facts)
        duplicate={**good,"data":[good["data"],{**good["data"],"id":"build-duplicate"}]}
        with self.assertRaises(ValueError): P.discover_build(duplicate,facts)
        incomplete={**good,"data":[good["data"]],"links":{"next":"https://api.appstoreconnect.apple.com/next"}}
        with self.assertRaises(ValueError): P.discover_build(incomplete,facts)

    def test_processing_failure_and_pending_never_associate(self):
        for state in ("FAILED","INVALID"):
            facts=facts_from(prepared());api=FixtureApple(facts);api.states=[state]
            with self.assertRaises(ValueError): run_fixture(facts,api)
            self.assertFalse(any(x["method"]!="GET" for x in api.calls))
        facts=facts_from(prepared());api=FixtureApple(facts);api.states=["PROCESSING"]
        receipt,polls=run_fixture(facts,api)
        self.assertEqual(receipt["status"],P.PENDING);self.assertFalse(receipt["internalGroupAvailabilityVerified"])
        self.assertLessEqual(polls.count,P.LIMITS["maxPolls"])
        self.assertFalse(any(x["method"]!="GET" for x in api.calls))

    def test_explicit_classification_fills_only_missing_value_and_conflict_refuses(self):
        facts=facts_from(prepared());missing=build_document(facts,None)["data"]
        patch=P.compliance_patch(missing,facts)
        self.assertEqual(patch,{"data":{"type":"builds","id":"build-81","attributes":{"usesNonExemptEncryption":False}}})
        self.assertIsNone(P.compliance_patch(build_document(facts,False)["data"],facts))
        with self.assertRaises(ValueError): P.compliance_patch(build_document(facts,True)["data"],facts)
        facts["authorization"]["applyExistingExportCompliance"]=False
        with self.assertRaises(ValueError): P.compliance_patch(missing,facts)

    def test_only_exact_existing_approved_app_declaration_can_be_associated(self):
        bundle=prepared()
        attrs=declaration_attributes()
        bundle[0]["postUpload"]["exportCompliance"].update(usesNonExemptEncryption=True,existingDeclarationID="decl-1",declarationAttributes=attrs)
        bundle[5].update(usesNonExemptEncryption=True,existingDeclarationID="decl-1",declarationAttributes=attrs)
        facts=facts_from(bundle);document=declaration_document(facts)
        self.assertEqual(P.validate_declaration(document,facts)["id"],"decl-1")
        for edit in (
          lambda d:d["data"]["attributes"].update(appEncryptionDeclarationState="IN_REVIEW"),
          lambda d:d["data"]["attributes"].update(containsThirdPartyCryptography=False),
          lambda d:d["data"]["relationships"]["app"]["data"].update(id="different-app")):
            changed=copy.deepcopy(document);edit(changed)
            with self.assertRaises(ValueError): P.validate_declaration(changed,facts)
        with self.assertRaises(ValueError): P.compliance_patch(build_document(facts,True,declaration="decl-other")["data"],facts)
        patch=P.compliance_patch(build_document(facts,True)["data"],facts)
        self.assertEqual(set(patch["data"]),{"type","id","relationships"})

    def test_external_public_or_other_app_group_is_refused_before_mutation(self):
        for edit in (
          lambda d:d["data"]["attributes"].update(isInternalGroup=False),
          lambda d:d["data"]["attributes"].update(publicLinkEnabled=True),
          lambda d:d["data"]["attributes"].update(name="Another internal group"),
          lambda d:d["data"]["relationships"]["app"]["data"].update(id="other-app")):
            facts=facts_from(prepared());api=FixtureApple(facts);edit(api.group)
            with self.assertRaises(ValueError): run_fixture(facts,api)
            self.assertFalse(any(x["method"]!="GET" for x in api.calls))

    def test_internal_success_uses_one_existing_group_and_retains_older_build(self):
        facts=facts_from(prepared());api=FixtureApple(facts);api.classification=None;api.states=["PROCESSING","VALID"]
        receipt,polls=run_fixture(facts,api)
        self.assertEqual(receipt["status"],P.SUCCESS)
        self.assertTrue(receipt["testFlightProcessingAccepted"]);self.assertTrue(receipt["internalGroupAvailabilityVerified"])
        self.assertEqual(receipt["buildsAfter"],["build-81","older-build"])
        writes=[x for x in api.calls if x["method"]!="GET"]
        self.assertEqual([x["name"] for x in writes],["compliance","associate"])
        self.assertEqual(writes[1]["body"],{"data":[{"type":"builds","id":"build-81"}]})
        self.assertFalse(receipt["publicOrExternalDeliveryPerformed"]);self.assertFalse(receipt["onDeviceRuntimeAcceptanceClaimed"])

    def test_missing_association_or_ready_only_readback_stays_pending_without_write_retry(self):
        for cause in ("missing-membership","ready-only"):
            facts=facts_from(prepared());api=FixtureApple(facts)
            if cause=="missing-membership": api.preserve_association=False
            else: api.after_group_state="READY_FOR_BETA_TESTING"
            receipt,polls=run_fixture(facts,api)
            self.assertEqual(receipt["status"],P.PENDING)
            self.assertFalse(receipt["internalGroupAvailabilityVerified"])
            self.assertEqual(len([x for x in api.calls if x["name"]=="associate"]),1)
        facts=facts_from(prepared());api=FixtureApple(facts);api.members.add("build-81")
        receipt,_=run_fixture(facts,api)
        self.assertEqual(receipt["status"],P.SUCCESS);self.assertFalse(receipt["groupAssociationPerformed"])

    def test_lost_mutation_response_is_not_automatically_retried(self):
        for name in ("compliance","associate"):
            facts=facts_from(prepared());api=FixtureApple(facts);api.classification=None;api.lost_mutation=name
            with self.assertRaises(ConnectionError): run_fixture(facts,api)
            self.assertEqual(len([x for x in api.calls if x["name"]==name]),1)
            if name=="compliance": self.assertFalse(any(x["name"]=="associate" for x in api.calls))

    def test_closed_operation_set_rejects_public_or_unselected_payloads(self):
        facts=facts_from(prepared());facts["selectedBuildID"]="build-81"
        for name in ("create-app","create-group","invite-testers","public-link","beta-review","app-store-release","delete-build"):
            with self.assertRaises(ValueError): P.operation(facts,name,"build-81")
        with self.assertRaises(ValueError): P.operation(facts,"associate","other-build")
        for data in (
          {"type":"builds","id":"build-81","attributes":{"expired":True}},
          {"type":"builds","id":"build-81","attributes":{"usesNonExemptEncryption":True}},
          {"type":"builds","id":"other-build","attributes":{"usesNonExemptEncryption":False}}):
            with self.assertRaises(ValueError): P.operation(facts,"compliance","build-81",{"data":data})

if __name__=="__main__":
    unittest.main()
