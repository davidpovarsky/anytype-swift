"""Focused offline boundaries. These fixtures are not signed product acceptance."""
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import stat
import struct
import sys
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock

HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
K=load("release_contracts_under_test",HERE/"release_contracts.py")
R=load("release_runner_under_test",HERE/"run_owner_release.py")
R.K=K

def fixture_decision():
    return {"confirmed":True,"teamID":K.TEAM,
     "bundleIDs":{"Anytype":"example.owner.app","AnytypeShareExtension":"example.owner.app.share",
                  "AnytypeNotificationServiceExtension":"example.owner.app.notification",
                  "AnytypeWidgetExtension":"example.owner.app.widget"},
     "nativeAppGroup":"group.io.anytype.app.NA6HPWARQ2","sharedAppGroup":"group.com.itorah.shared"}

def fixture_request():
    decision=fixture_decision()
    return {"schema":K.SCHEMA,"ready":True,"phase":"archive-export",
     "authorization":{"archive":True,"export":True,"ascValidation":False,"testFlightUpload":False},
     "ownerDecision":decision,"source":{"commit":"1"*40,"tree":"2"*40},
     "certificateSHA1":K.CERTIFICATE,"version":"1.2.3","build":"17",
     "profiles":{t:{"qualified":True,"installed":True,"kind":"IOS_APP_STORE","bundleID":decision["bundleIDs"][t],
        "uuid":"00000000-0000-0000-0000-"+str(i).zfill(12),"name":"Fixture "+t,"multicastQualified":False}
        for i,t in enumerate(K.TARGETS)},
     "limits":dict(K.DEFAULT_LIMITS),"signingSession":"existing-pinned-ssh-m1","profileMutation":False,
     "sourceMutation":False,"automaticProvisioning":False,"automaticVersioning":False}

def fixture_profile(owner,target):
    return {"UUID":"00000000-0000-0000-0000-000000000000","Name":"Fixture "+target,
     "TeamIdentifier":[K.TEAM],"Platform":["iOS"],
     "CreationDate":dt.datetime(2026,1,1,tzinfo=dt.timezone.utc),
     "ExpirationDate":dt.datetime(2027,1,1,tzinfo=dt.timezone.utc),
     "Entitlements":K.required_entitlements(owner,target),"DeveloperCertificates":[]}

def zip_member(z,name,data=b"",mode=stat.S_IFREG|0o644):
    info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=mode<<16
    z.writestr(info,data)

def macho_fixture(platform=2,cpu=0x0100000c):
    commands=struct.pack("<6I",0x32,24,platform,0x1b0000,0x1b0000,0)
    commands+=struct.pack("<2I",0x1b,24)+bytes(range(16))
    offset=32+len(commands)+16
    commands+=struct.pack("<4I",0x1d,16,offset,16)
    return b"\xcf\xfa\xed\xfe"+struct.pack("<7I",cpu,0,2,3,len(commands),0,0)+commands+b"0"*16

class ReleaseBoundaryTests(unittest.TestCase):
    def test_inactive_request_refuses_before_output_or_owner_import(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/"pinkha-owner-release-should-not-exist"
            request=root/"inactive.json"
            request.write_text(json.dumps({"schema":K.SCHEMA,"ready":False,"outputRoot":str(out)}))
            args=["run_owner_release.py","--request",str(request),"--request-sha256",hashlib.sha256(request.read_bytes()).hexdigest()]
            with mock.patch.object(sys,"argv",args),self.assertRaisesRegex(ValueError,"Inactive Release"):
                R.main()
            self.assertFalse(out.exists())

    def test_separate_authorization_profile_and_resource_gates(self):
        request=fixture_request();self.assertIs(K.ready_request(request),request)
        # Dictionary order cannot choose the main Bundle.
        request["ownerDecision"]["bundleIDs"]=dict(reversed(list(request["ownerDecision"]["bundleIDs"].items())))
        self.assertIs(K.ready_request(request),request)
        for mutate,text in (
            (lambda q:q["profiles"]["Anytype"].update(multicastQualified=True),"Multicast"),
            (lambda q:q["ownerDecision"].update(teamID="BAD"),"four-target"),
            (lambda q:q["ownerDecision"]["bundleIDs"].update(AnytypeWidgetExtension="other.app"),"Extensions"),
            (lambda q:q.update(certificateSHA1="0"*40),"Distribution"),
            (lambda q:q["authorization"].update(archive=False),"archive/export"),
            (lambda q:q.update(automaticProvisioning=True),"No source"),
            (lambda q:q["limits"].update(liveFloorBytes=K.GIB),"Original live floor")):
            bad=copy.deepcopy(request);mutate(bad)
            with self.assertRaisesRegex(ValueError,text): K.ready_request(bad)

    def test_missing_aps_expired_and_debug_profiles_are_refused(self):
        owner=fixture_decision();request=fixture_request();row=request["profiles"]["Anytype"]
        now=dt.datetime(2026,11,30,tzinfo=dt.timezone.utc)
        p=fixture_profile(owner,"Anytype");del p["Entitlements"]["aps-environment"]
        with self.assertRaisesRegex(ValueError,"grant all required"): K.profile_check(p,row,owner,"Anytype",now)
        p=fixture_profile(owner,"Anytype");p["ExpirationDate"]=dt.datetime(2026,1,2,tzinfo=dt.timezone.utc)
        with self.assertRaisesRegex(ValueError,"not currently valid"): K.profile_check(p,row,owner,"Anytype",now)
        p=fixture_profile(owner,"Anytype");p["Entitlements"]["get-task-allow"]=True
        with self.assertRaisesRegex(ValueError,"grant all required"): K.profile_check(p,row,owner,"Anytype",now)
        p=fixture_profile(owner,"Anytype");p["ProvisionedDevices"]=["synthetic-device"]
        with self.assertRaisesRegex(ValueError,"App Store distribution"): K.profile_check(p,row,owner,"Anytype",now)

    def test_effective_entitlements_preserve_groups_aps_and_profile_allowlist(self):
        owner=fixture_decision();expected=K.required_entitlements(owner,"Anytype")
        expected["keychain-access-groups"]=[K.TEAM+".example.owner.app"]
        profile={"Entitlements":copy.deepcopy(expected)}
        profile["Entitlements"]["keychain-access-groups"]=[K.TEAM+".*"]
        profile["Entitlements"]["com.apple.developer.associated-domains"]=["*"]
        self.assertEqual(K.entitlement_check(expected,profile,expected,owner,"Anytype"),expected)
        for key,value in (("aps-environment","development"),("com.apple.security.application-groups",[owner["nativeAppGroup"]])):
            broken=copy.deepcopy(expected);broken[key]=value
            with self.assertRaises(ValueError): K.entitlement_check(broken,profile,broken,owner,"Anytype")
        extra=copy.deepcopy(expected);extra["com.apple.developer.healthkit"]=True
        with self.assertRaisesRegex(ValueError,"not allowed"): K.entitlement_check(extra,profile,extra,owner,"Anytype")

    def test_manual_export_refuses_template_upload_or_missing_extension(self):
        q=fixture_request()
        good={"method":"app-store-connect","teamID":K.TEAM,"destination":"export",
         "signingStyle":"manual","signingCertificate":K.CERTIFICATE,"manageAppVersionAndBuildNumber":False,
         "provisioningProfiles":{q["ownerDecision"]["bundleIDs"][t]:q["profiles"][t]["uuid"] for t in K.TARGETS}}
        self.assertEqual(K.export_options_check(good,q),good)
        for key,value in (("teamID","MyTeam"),("destination","upload"),("signingStyle","automatic"),("manageAppVersionAndBuildNumber",True)):
            bad=copy.deepcopy(good);bad[key]=value
            with self.assertRaisesRegex(ValueError,"Exact local/manual"): K.export_options_check(bad,q)
        bad=copy.deepcopy(good);bad["provisioningProfiles"].pop(q["ownerDecision"]["bundleIDs"]["AnytypeWidgetExtension"])
        with self.assertRaises(ValueError): K.export_options_check(bad,q)

    def test_safe_ipa_extract_preserves_regular_bytes_modes_and_internal_link(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ipa=root/"fixture.ipa"
            with zipfile.ZipFile(ipa,"w") as z:
                zip_member(z,"Payload/",mode=stat.S_IFDIR|0o755)
                zip_member(z,"Payload/Fixture.app/",mode=stat.S_IFDIR|0o755)
                zip_member(z,"Payload/Fixture.app/Fixture",b"fixture-only-not-a-product",stat.S_IFREG|0o755)
                zip_member(z,"Payload/Fixture.app/current",b"Fixture",stat.S_IFLNK|0o777)
            result=K.safe_ipa_extract(ipa,root/"unpacked",K.DEFAULT_LIMITS)
            app=Path(result["app"])
            self.assertEqual((app/"Fixture").read_bytes(),b"fixture-only-not-a-product")
            self.assertEqual(stat.S_IMODE((app/"Fixture").stat().st_mode),0o755)
            self.assertEqual(os.readlink(app/"current"),"Fixture")
            self.assertEqual(result["members"],4)

    def test_ipa_traversal_case_collision_and_symlink_parent_are_refused(self):
        cases=[
            [("../outside",b"x",stat.S_IFREG|0o644)],
            [("Payload/A.app/a",b"x",stat.S_IFREG|0o644),("Payload/A.app/A",b"y",stat.S_IFREG|0o644)],
            [("Payload/A.app/link",b"target",stat.S_IFLNK|0o777),("Payload/A.app/link/child",b"x",stat.S_IFREG|0o644)],
            [("Payload/A.app/link",b"../../../outside",stat.S_IFLNK|0o777)]]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for index,entries in enumerate(cases):
                ipa=root/(str(index)+".ipa")
                with zipfile.ZipFile(ipa,"w") as z:
                    for row in entries: zip_member(z,*row)
                with self.assertRaises(ValueError): K.safe_ipa_extract(ipa,root/("out"+str(index)),K.DEFAULT_LIMITS)
            self.assertFalse((root/"outside").exists())

    def test_macho_requires_device_arm64_and_complete_signature_command(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"binary"
            path.write_bytes(macho_fixture())
            rows=K.macho(path)
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]["platform"],2)
            self.assertEqual(rows[0]["uuid"],bytes(range(16)).hex())
            path.write_bytes(macho_fixture(platform=7))
            with self.assertRaisesRegex(ValueError,"device platform"): K.macho(path)
            path.write_bytes(macho_fixture(cpu=0x01000007))
            with self.assertRaisesRegex(ValueError,"Device ARM64"): K.macho(path)
            path.write_bytes(macho_fixture()[:-1])
            with self.assertRaisesRegex(ValueError,"signature outside"): K.macho(path)
        # Synthetic headers only: no signature authenticity/product credit.

    def test_source_follower_cannot_hide_shipping_changes_as_evidence(self):
        before={"Modules/A/File.swift":{"bytes":1,"sha256":"a"}}
        after={"Modules/A/File.swift":{"bytes":2,"sha256":"b"}}
        for category in ("owner-release-evidence","owner-signing-configuration","owner-release-control"):
            approved={"Modules/A/File.swift":{"before":before["Modules/A/File.swift"],"after":after["Modules/A/File.swift"],
                                             "classification":category}}
            with self.assertRaisesRegex(ValueError,"Shipping implementation"): K.validate_source_delta(before,after,approved)
        path="Config/Signing/AnytypeOwnerRelease.entitlements";new={path:{"bytes":702,"sha256":"x"}}
        self.assertEqual(K.validate_source_delta({},new,{path:{"before":None,"after":new[path],
                                      "classification":"owner-signing-configuration"}}),[path])

    def test_failed_original_command_is_recorded_before_terminal_raise(self):
        class FixtureCommands:
            def __init__(self,root,cwd):
                self.root=Path(root);self.root.mkdir()
                self.environment={};self.groups=[];self.absent_groups=set()
            def run(self,argv,label,timeout,checked=False):
                directory=self.root/label;directory.mkdir()
                log=directory/"original.log";log.write_bytes(b"literal fixture failure\n")
                result={"status":"FAIL_COMMAND","exitCode":17,"ownedGroupObservationStatus":"ABSENT_ESRCH"}
                (directory/"result.json").write_text(json.dumps(result))
                return log,result
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            budget=SimpleNamespace(limits=K.DEFAULT_LIMITS,timeout=lambda x:x,pulse=lambda:None)
            owner=SimpleNamespace(Commands=FixtureCommands)
            execution=R.Execution(owner,budget,root,root)
            execution.bind_environment({"nativeBuildEnvironment":dict(R.NATIVE_BUILD_ENVIRONMENT)})
            with self.assertRaisesRegex(ValueError,"original outcome/log preserved"):
                execution.run(["fixture-no-child"],"fixture-failure",1)
            self.assertEqual(execution.rows[0]["outcome"]["exitCode"],17)
            self.assertEqual(Path(execution.rows[0]["originalLog"]["path"]).read_bytes(),b"literal fixture failure\n")

    def test_build_settings_require_all_four_profiles_and_release_flags(self):
        q=fixture_request();rows=[]
        for target in K.TARGETS:
            settings={"CONFIGURATION":"Release-MiniAppsOwner","PRODUCT_BUNDLE_IDENTIFIER":q["ownerDecision"]["bundleIDs"][target],
             "DEVELOPMENT_TEAM":K.TEAM,"CODE_SIGN_STYLE":"Manual","MARKETING_VERSION":q["version"],"CURRENT_PROJECT_VERSION":q["build"],
             "PROVISIONING_PROFILE_SPECIFIER":q["profiles"][target]["uuid"],"CODE_SIGN_IDENTITY":K.CERTIFICATE,
             "SDK_NAME":"iphoneos27.0","IPHONEOS_DEPLOYMENT_TARGET":K.DEPLOYMENT_TARGETS[target],
             "CODE_SIGN_ENTITLEMENTS":K.SOURCE_ENTITLEMENTS.get(target,""),
             "SWIFT_ACTIVE_COMPILATION_CONDITIONS":"RELEASE_ANYTYPE "+" ".join(K.PINKHA_FLAGS),"TARGETED_DEVICE_FAMILY":"1,2"}
            rows.append({"target":target,"buildSettings":settings})
        log=b"Read-only Xcode settings fixture\n"+json.dumps(rows).encode()+b"\n"
        self.assertEqual(set(K.build_settings_check(K.build_settings_from_log(log),q)),set(K.TARGETS))
        bad=copy.deepcopy(rows);bad[0]["buildSettings"]["SWIFT_ACTIVE_COMPILATION_CONDITIONS"]="RELEASE_ANYTYPE"
        with self.assertRaisesRegex(ValueError,"omitted original"): K.build_settings_check(bad,q)
        bad=copy.deepcopy(rows);bad[-1]["buildSettings"]["PROVISIONING_PROFILE_SPECIFIER"]=""
        with self.assertRaisesRegex(ValueError,"explicit UUID"): K.build_settings_check(bad,q)
        for target_index in range(len(rows)):
            bad=copy.deepcopy(rows);bad[target_index]["buildSettings"]["IPHONEOS_DEPLOYMENT_TARGET"]="99.0"
            with self.assertRaisesRegex(ValueError,"target settings differ"): K.build_settings_check(bad,q)

    def test_multicast_absent_even_if_review_and_profile_allow_it(self):
        owner=fixture_decision()
        for target in K.TARGETS:
            clean=K.required_entitlements(owner,target)
            self.assertNotIn(K.MULTICAST,clean)
            for value in (True,False):
                bad={**clean,K.MULTICAST:value}
                for signed,expected in ((bad,bad),(bad,clean),(clean,bad)):
                    with self.subTest(target=target,value=value),self.assertRaisesRegex(ValueError,"Multicast"):
                        K.entitlement_check(signed,{"Entitlements":bad},expected,owner,target)

    def test_release_entitlement_copy_only_known_differences(self):
        q=fixture_request();owner=q["ownerDecision"]
        values={"aps-environment":"development","com.apple.developer.networking.multicast":True,
          "com.apple.developer.usernotifications.communication":True,
          "com.apple.developer.associated-domains":["applinks:invite-stage.any.coop","applinks:invite.any.coop"],
          "com.apple.security.application-groups":["group.com.davidpovarsky.itorah","$(PINKHA_NATIVE_APP_GROUP)","group.com.itorah.shared"]}
        expected={t:K.required_entitlements(owner,t) for t in K.TARGETS}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/"Config/Signing";folder.mkdir(parents=True)
            (folder/"AnytypeOwner.entitlements").write_bytes(plistlib.dumps(values))
            release=copy.deepcopy(values);release["aps-environment"]="production"
            del release[K.MULTICAST]
            release["com.apple.security.application-groups"].pop(0)
            (folder/"AnytypeOwnerRelease.entitlements").write_bytes(plistlib.dumps(release))
            for target,name in K.SOURCE_ENTITLEMENTS.items():
                if target=="Anytype": continue
                (root/name).write_bytes(plistlib.dumps({"com.apple.security.application-groups":["$(PINKHA_NATIVE_APP_GROUP)"]}))
            self.assertTrue(K.verify_source_entitlements(root,owner,expected))
            for record in (values,release):
                record["keychain-access-groups"]=["NA6HPWARQ2.example.owner.app",
                    "NA6HPWARQ2.com.itorah.shared.credentials"]
            (folder/"AnytypeOwner.entitlements").write_bytes(plistlib.dumps(values))
            (folder/"AnytypeOwnerRelease.entitlements").write_bytes(plistlib.dumps(release))
            with self.assertRaisesRegex(ValueError,"Original entitlement"):
                K.verify_source_entitlements(root,owner,expected)
            expected["Anytype"]["keychain-access-groups"]=[K.TEAM+".example.owner.app",
                K.TEAM+".com.itorah.shared.credentials"]
            self.assertTrue(K.verify_source_entitlements(root,owner,expected))
            for target in K.TARGETS:
                bad=copy.deepcopy(expected);bad[target][K.MULTICAST]=False
                with self.assertRaisesRegex(ValueError,"Multicast"):
                    K.verify_source_entitlements(root,owner,bad)
            for name in K.SOURCE_ENTITLEMENTS.values():
                path=root/name;original=path.read_bytes()
                for value in (True,False):
                    path.write_bytes(plistlib.dumps({**plistlib.loads(original),K.MULTICAST:value}))
                    with self.assertRaises(ValueError): K.verify_source_entitlements(root,owner,expected)
                path.write_bytes(original)
            for change in ({"aps-environment":"development"},
                           {"com.apple.security.application-groups":values["com.apple.security.application-groups"]},
                           {"com.apple.security.application-groups":["group.unreviewed"]},
                           {"keychain-access-groups":[]}):
                (folder/"AnytypeOwnerRelease.entitlements").write_bytes(plistlib.dumps({**release,**change}))
                with self.assertRaisesRegex(ValueError,"Unexpected Release"):
                    K.verify_source_entitlements(root,owner,expected)

if __name__=="__main__":
    unittest.main(verbosity=2)
