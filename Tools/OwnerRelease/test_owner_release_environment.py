"""Offline owner release command and native environment tests."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from test_owner_release_boundaries import K, R, fixture_request


def native_request():
    value=fixture_request()
    value["nativeBuildEnvironment"]=dict(R.NATIVE_BUILD_ENVIRONMENT)
    return value


def environment_fixture():
    return {"PATH":"/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "DEVELOPER_DIR":"/Applications/Xcode.app/Contents/Developer",
            "HOME":"/Users/fixture", "USER":"fixture", "LANG":"en_US.UTF-8",
            "GH_TOKEN":"not-a-credential-fixture", "GITHUB_TOKEN":"not-a-credential-fixture",
            "APPLE_API_PRIVATE_KEY":"not-a-key-fixture",
            "PINKHA_ANY_NATIVE_ARTIFACT":"verified-v1",
            "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1":"0",
            "PINKHA_ANY_AUTHORIZED_READ_ACCEPTANCE":"candidate-v10",
            "PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE":"1",
            "PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1":"unselected-fixture"}


def settings_fixture(request):
    rows=[]
    for target in K.TARGETS:
        rows.append({"target":target,"buildSettings":{
            "CONFIGURATION":"Release-MiniAppsOwner",
            "PRODUCT_BUNDLE_IDENTIFIER":request["ownerDecision"]["bundleIDs"][target],
            "DEVELOPMENT_TEAM":K.TEAM,"CODE_SIGN_STYLE":"Manual",
            "MARKETING_VERSION":request["version"],"CURRENT_PROJECT_VERSION":request["build"],
            "IPHONEOS_DEPLOYMENT_TARGET":K.DEPLOYMENT_TARGETS[target],
            "PROVISIONING_PROFILE_SPECIFIER":request["profiles"][target]["uuid"],
            "CODE_SIGN_IDENTITY":K.CERTIFICATE,"SDK_NAME":"iphoneos27.0",
            "CODE_SIGN_ENTITLEMENTS":K.SOURCE_ENTITLEMENTS.get(target,""),
            "SWIFT_ACTIVE_COMPILATION_CONDITIONS":"RELEASE_ANYTYPE "+" ".join(K.PINKHA_FLAGS),
            "TARGETED_DEVICE_FAMILY":"1,2"}})
    return rows


def fixture_owner(ambient,settings=()):
    class FixtureCommands:
        def __init__(self,root,cwd):
            self.root=Path(root);self.root.mkdir()
            self.environment=dict(ambient);self.groups=[];self.absent_groups=set();self.calls=[]
        def run(self,argv,label,timeout,checked=False):
            self.calls.append({"argv":list(argv),"label":label,"environment":dict(self.environment)})
            directory=self.root/label;directory.mkdir()
            log=directory/"original.log"
            data=json.dumps(settings).encode() if label=="effective-release-settings" else b"Offline transport fixture only\n"
            log.write_bytes(data)
            result={"status":"PASS_COMMAND","exitCode":0,"ownedGroupObservationStatus":"ABSENT_ESRCH",
                    "fixtureOnlyNoChild":True}
            (directory/"result.json").write_text(json.dumps(result))
            return log,result
    return SimpleNamespace(Commands=FixtureCommands)


def fixture_execution(root,source,request=None):
    budget=SimpleNamespace(limits=K.DEFAULT_LIMITS,timeout=lambda value:value,pulse=lambda:None)
    owner=fixture_owner(environment_fixture(),settings_fixture(request) if request else ())
    execution=R.Execution(owner,budget,root,source)
    if request is not None: execution.bind_environment(request)
    return execution


class ReleaseEnvironmentTests(unittest.TestCase):
    def test_missing_or_different_request_pair_refuses_before_output_or_owner_import(self):
        good=native_request()
        self.assertEqual(R.bound_native_environment(good),R.NATIVE_BUILD_ENVIRONMENT)
        invalid=[None,{},{"PINKHA_ANY_NATIVE_ARTIFACT":"verified-unified-v1"},
                 {"PINKHA_NATIVE_T2_AUTHORIZED_READ_V1":"1"},
                 {**R.NATIVE_BUILD_ENVIRONMENT,"PINKHA_ANY_NATIVE_ARTIFACT":"/some/framework/path"},
                 {**R.NATIVE_BUILD_ENVIRONMENT,"PINKHA_NATIVE_T2_AUTHORIZED_READ_V1":"0"},
                 {**R.NATIVE_BUILD_ENVIRONMENT,"PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE":"1"}]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);request_path=root/"request.json";output=root/"must-not-exist"
            for value in invalid:
                with self.subTest(value=value):
                    request=copy.deepcopy(good);request["outputRoot"]=str(output)
                    if value is None: request.pop("nativeBuildEnvironment")
                    else: request["nativeBuildEnvironment"]=value
                    data=json.dumps(request).encode();request_path.write_bytes(data)
                    argv=["run_owner_release.py","--request",str(request_path),
                          "--request-sha256",hashlib.sha256(data).hexdigest()]
                    with mock.patch.object(sys,"argv",argv),mock.patch.object(R,"module",return_value=K) as loader, \
                         mock.patch.dict(os.environ,R.NATIVE_BUILD_ENVIRONMENT), \
                         self.assertRaisesRegex(ValueError,"Exact request-bound native shipping"):
                        R.main()
                    self.assertEqual(loader.call_count,1)
                    self.assertEqual(loader.call_args.args[2],"owner_release_contracts")
                    self.assertFalse(output.exists())

    def test_bound_environment_excludes_credentials_and_acceptance_switches(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);request=native_request()
            execution=fixture_execution(root,root,request)
            actual=execution.commands.environment
            self.assertEqual({k:actual[k] for k in R.NATIVE_BUILD_ENVIRONMENT},R.NATIVE_BUILD_ENVIRONMENT)
            self.assertTrue(set(actual).issubset(R.BASIC_ENVIRONMENT_KEYS|set(R.NATIVE_BUILD_ENVIRONMENT)))
            for key in ("PATH","HOME","USER","LANG","DEVELOPER_DIR"):
                self.assertEqual(actual[key],environment_fixture()[key])
            self.assertEqual(actual["GIT_OPTIONAL_LOCKS"],"0")
            self.assertEqual(actual["TMPDIR"],str(root/"temporary"))
            for key in ("GH_TOKEN","GITHUB_TOKEN","APPLE_API_PRIVATE_KEY",
                        "PINKHA_ANY_AUTHORIZED_READ_ACCEPTANCE","PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE",
                        "PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1"):
                self.assertNotIn(key,actual)
            self.assertEqual(request["nativeBuildEnvironment"],R.NATIVE_BUILD_ENVIRONMENT)
            self.assertEqual(execution.commands.calls,[])

    def test_original_resolve_settings_and_archive_routes_share_exact_bound_environment(self):
        class StopAfterObservedArchive(Exception): pass
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/"source";source.mkdir();request=native_request()
            lock=source/K.LOCK_PATH;lock.parent.mkdir(parents=True);lock.write_bytes(b"Whole generated-lock fixture\n")
            execution=fixture_execution(root,source,request)
            evidence=root/"original-main56";evidence.mkdir()
            def checkouts(name):
                R.write(evidence/("main56-checkouts-"+name+".json"),{"fixture":True,"checkpoint":name})
            execution.app_helper=SimpleNamespace(RESOLVED_LOCK_SHA=hashlib.sha256(lock.read_bytes()).hexdigest(),
                                                EVIDENCE=evidence,checkout_proof=checkouts)
            original_read=K.read
            def controlled_read(path,*args,**kwargs):
                if Path(path)==root/"Anytype.xcarchive/Info.plist":
                    raise StopAfterObservedArchive("All three source routes observed without creating any archive")
                return original_read(path,*args,**kwargs)
            original_environment=execution.commands.environment
            with mock.patch.object(R,"admission",return_value=({"fixture":True},{})), \
                 mock.patch.object(R,"preflight",return_value={"fixture":True}), \
                 mock.patch.object(K,"read",side_effect=controlled_read), \
                 self.assertRaisesRegex(StopAfterObservedArchive,"All three source routes"):
                R.run_phase(execution,request,{})
            calls=execution.commands.calls
            self.assertEqual([row["label"] for row in calls],
                             ["release-full56-resolve","effective-release-settings","archive"])
            self.assertEqual(calls[0]["argv"],["xcodebuild","-resolvePackageDependencies","-project",
                str(source/"Anytype.xcodeproj"),"-scheme","Anytype","-clonedSourcePackagesDirPath",
                str(root/"dependency-work/SourcePackages"),"-onlyUsePackageVersionsFromResolvedFile"])
            project = ["xcodebuild", "-project", str(source / "Anytype.xcodeproj")]
            shared_options = [
                "-configuration", "Release-MiniAppsOwner", "-sdk", "iphoneos",
                "-clonedSourcePackagesDirPath", str(root / "dependency-work/SourcePackages"),
                "-disableAutomaticPackageResolution", "-onlyUsePackageVersionsFromResolvedFile",
                "-hideShellScriptEnvironment",
                "DEVELOPMENT_TEAM=" + K.TEAM, "CODE_SIGN_STYLE=Manual", "CODE_SIGN_IDENTITY=" + K.CERTIFICATE,
                "MARKETING_VERSION=1.2.3", "CURRENT_PROJECT_VERSION=17", "ARCHS=arm64", "ONLY_ACTIVE_ARCH=NO",
                "PINKHA_OWNER_APP_PROFILE=00000000-0000-0000-0000-000000000000",
                "PINKHA_OWNER_SHARE_PROFILE=00000000-0000-0000-0000-000000000001",
                "PINKHA_OWNER_NOTIFICATION_PROFILE=00000000-0000-0000-0000-000000000002",
                "PINKHA_OWNER_WIDGET_PROFILE=00000000-0000-0000-0000-000000000003",
            ]
            self.assertEqual(calls[1]["argv"], project + [
                "-target", "Anytype", "-target", "AnytypeShareExtension",
                "-target", "AnytypeNotificationServiceExtension", "-target", "AnytypeWidgetExtension",
                *shared_options,
                f"OBJROOT={root / 'settings-work/intermediates'}", f"SYMROOT={root / 'settings-work/products'}",
                f"SHARED_PRECOMPS_DIR={root / 'settings-work/precompiled'}", "-showBuildSettings", "-json",
            ])
            self.assertEqual(calls[2]["argv"], project + [
                "-scheme", "Anytype", "-destination", "generic/platform=iOS",
                "-derivedDataPath", str(root / "derived"), "-archivePath", str(root / "Anytype.xcarchive"),
                "-resultBundlePath", str(root / "archive.xcresult"), *shared_options, "archive",
            ])
            for row in calls:
                self.assertEqual({key:row["environment"][key] for key in R.NATIVE_BUILD_ENVIRONMENT},
                                 R.NATIVE_BUILD_ENVIRONMENT)
                self.assertTrue(set(row["environment"]).issubset(R.BASIC_ENVIRONMENT_KEYS|set(R.NATIVE_BUILD_ENVIRONMENT)))
            self.assertEqual([row["nativeBuildEnvironment"] for row in execution.rows],
                             [R.NATIVE_BUILD_ENVIRONMENT]*3)
            self.assertIs(execution.commands.environment,original_environment)
            self.assertFalse((root/"Anytype.xcarchive").exists())

    def test_duplicate_profile_uuid_refuses_before_xcodebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request = native_request()
            request["profiles"]["Anytype"]["uuid"] = "00000000-0000-0000-0000-00000000000A"
            request["profiles"]["AnytypeShareExtension"]["uuid"] = request["profiles"]["Anytype"]["uuid"].lower()
            execution = fixture_execution(root, root, request)
            for command in (R.build_settings, R.archive_command):
                with self.assertRaisesRegex(ValueError, "distinct provisioning profile UUID"):
                    command(execution, request)
            self.assertEqual(execution.commands.calls, [])

    def test_unbound_or_mutated_xcode_environment_refuses_before_owner_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);execution=fixture_execution(root,root)
            # Select the package route while leaving native environment binding absent.
            execution.application_mode=False
            for argv in (["xcodebuild","-resolvePackageDependencies"],
                         ["/usr/bin/xcodebuild","-showBuildSettings","-json"],
                         ["xcodebuild","archive"]):
                with self.subTest(argv=argv),self.assertRaisesRegex(ValueError,"Xcode command environment differs"):
                    execution.run(argv,"unbound",1)
            self.assertEqual(execution.commands.calls,[])
            for mutation in ("missing","different","fixture","secret"):
                execution.bind_environment(native_request())
                if mutation=="missing": execution.commands.environment.pop("PINKHA_ANY_NATIVE_ARTIFACT")
                elif mutation=="different": execution.commands.environment["PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"]="0"
                elif mutation=="fixture": execution.commands.environment["PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE"]="1"
                else: execution.commands.environment["GH_TOKEN"]="not-a-credential-fixture"
                with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,"Xcode command environment differs"):
                    execution.run(["xcodebuild","archive"],"mutated",1)
            self.assertEqual(execution.commands.calls,[])
            self.assertEqual(execution.rows,[])

    def test_native_inventory_must_use_original_manifest_lib_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/"source";source.mkdir()
            wrong=source/"different/Lib.xcframework";wrong.mkdir(parents=True)
            proper=source/"Dependencies/Middleware/Lib.xcframework";proper.mkdir(parents=True)
            sdk=source/"Dependencies/Hanlin";sdk.mkdir()
            importer=source/"Tools/Hanlin/prepare_sdk.py";importer.parent.mkdir(parents=True)
            importer.write_bytes(b"# Offline importer identity fixture; never executed\n")
            request={"effectiveInputs":{
                "nativeXCFramework":{"root":str(wrong),"inventory":{"roleFixture":"nativeXCFramework"}},
                "materializedSDK":{"root":str(sdk),"inventory":{"roleFixture":"materializedSDK"}}},
                "sdkImporter":K.file_ref(importer)}
            execution=SimpleNamespace(source=source,root=root,application_mode=False,
                                      budget=SimpleNamespace(pulse=lambda:None),run=mock.Mock())
            request["limits"]=dict(K.DEFAULT_LIMITS)
            def inventory_input(row,*args):
                return {"schema":"pinkha-release-physical-inputs-v1","role":row["roleFixture"],"entries":{}}
            with mock.patch.object(K,"json_ref",side_effect=inventory_input), \
                 mock.patch.object(K,"inventory_tree",return_value={}) as inventory:
                with self.assertRaisesRegex(ValueError,"original ProtobufMessages binaryTarget path"):
                    R.source_input_maps(execution,request,"wrong")
                inventory.assert_not_called();execution.run.assert_not_called()
                request["effectiveInputs"]["nativeXCFramework"]["root"]=str(proper)
                ref=R.source_input_maps(execution,request,"correct")
                proof=json.loads(Path(ref["path"]).read_bytes())
                self.assertEqual(proof["nativeXCFramework"]["root"],str(proper))
                self.assertEqual(inventory.call_count,2)
                execution.run.assert_called_once_with([sys.executable,importer,"--check"],"correct-sdk-check",90)


if __name__=="__main__":
    unittest.main(verbosity=2)
