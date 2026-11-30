from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
B = ROOT / "before"
A = ROOT / "after"

def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
def pin(path):
    b = path.read_bytes()
    return {"gitBlob": blob(b), "bytes": len(b), "sha256": sha(b)}

original = (B / "build_current.py").read_text()
s = original

def one(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:140])
    s = s.replace(old, new, 1)

def definition(name, body):
    tree = ast.parse(s)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    one(ast.get_source_segment(s, node), body.strip())

one('SDK_IMPORTER_SHA = "234f597c629da30045392f74e2b6d204f2bbc6349b70bdccd5562dc0db491fe2"',
    'SDK_IMPORTER_SHA = "61de77144b53886136569d916395f61a9fa6a5c9facb5e780f24c97e8c36ff25"')
one('COMMANDS = []', '''COMMANDS = []
APPLICATION = None
APPLICATION_HELPER_PATH = "Tools/PinkhaHostedAcceptance/application_inputs.py"
APPLICATION_HELPER_SHA = "''' + sha((A / "application_inputs.py").read_bytes()) + '''"


def load_application_inputs(request):
    path = SOURCE / APPLICATION_HELPER_PATH
    raw = read_regular(path)
    require(hashlib.sha256(raw).hexdigest() == APPLICATION_HELPER_SHA,
            "Exact original Application input reader required")
    namespace = {"__name__": "pinkha_application_inputs", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace["ApplicationInputs"](globals(), request)
''')
one('        MAIN56_INPUT_PATH: MAIN56_INPUT_SHA,\n',
    '        APPLICATION_HELPER_PATH: APPLICATION_HELPER_SHA,\n')
one('    sdk = json.loads((SOURCE / "Tools/Hanlin/source.json").read_bytes())\n',
    '    historical_sdk = json.loads((SOURCE / "Tools/Hanlin/source.json").read_bytes())\n    sdk = historical_sdk\n')
one('    return sdk\n\n\ndef download_artifact',
    '    return APPLICATION.verify_source()\n\n\ndef download_artifact')
one('"currentManifestPath": CURRENT_MANIFEST_PATH, "sdk": sdk,',
    '"currentManifestPath": CURRENT_MANIFEST_PATH, "historicalPackagesSource": sdk,\n        "applicationSource": APPLICATION.contract,')
definition('package_rows', '''def package_rows(raw):
    return APPLICATION.graph(raw)[1]''')
# The genuine Application graph is a distinct reader, not Main56 with an extra-pin exemption.
definition('validate_main56', '''def validate_application_graph(raw):
    return APPLICATION.graph(raw)''')
definition('stage_main56_seed', '''def stage_application_seed():
    return APPLICATION.stage_seed()''')
definition('finish_main56_resolution', '''def finish_application_resolution(seed, original_source):
    return APPLICATION.finish_resolution(seed, original_source)''')
definition('checkout_proof', '''def checkout_proof(stage):
    return APPLICATION.checkouts(stage)''')
one('''    marker = SOURCE / "Dependencies/Hanlin/.pinkha-source.json"
    require(sha(marker) == SDK_MARKER_SHA, "Canonical current SDK marker differs")
    run("sdk-check-" + stage, [sys.executable, str(SOURCE / "Tools/Hanlin/prepare_sdk.py"), "--check"], 90)''',
    '''    application_check = APPLICATION.verify(stage)''')
one('''        "main56CheckoutProof": dependency_proof,
        "nativeFiles": len(actual), "sdkMarkerSHA256": SDK_MARKER_SHA,''',
    '''        "applicationCheckoutProof": dependency_proof, "applicationCheck": application_check,
        "nativeFiles": len(actual), "sdkMarkerSHA256": hashlib.sha256(APPLICATION.marker_raw).hexdigest(),''')
one('"Original seed or genuine full Main56 resolution changed"', '"Original seed or genuine full Application resolution changed"')
one('checkout_path = EVIDENCE / ("main56-checkouts-" + checkout_stage + ".json")',
    'checkout_path = EVIDENCE / ("application-checkouts-" + checkout_stage + ".json")')
one('"Only the exact original Equatable1.4.1 Main56 pin may be approved"',
    '"Only the exact original Equatable1.4.1 pin in the genuine Application graph may be approved"')
one('global SOURCE, ROOT, EVIDENCE, APP_DERIVED, ENV, EXPECTED, INITIAL_FREE, DEADLINE',
    'global SOURCE, ROOT, EVIDENCE, APP_DERIVED, ENV, EXPECTED, INITIAL_FREE, DEADLINE, APPLICATION')
one('''                             "swiftOwnerOrigin", "moduleTrees", "sdkRevision", "sdkMarkerSHA256",
                             "appBuildAccepted", "releaseAccepted"}''',
    '''                             "swiftOwnerOrigin", "moduleTrees", "sdkRevision", "applicationInputsSHA256",
                             "sourceMode", "appBuildAccepted", "releaseAccepted"}''')
one('request["schema"] == "pinkha-hosted-current-native-build-request-v2"',
    'request["schema"] == "pinkha-hosted-original-application-build-request-v1"')
one('''            and request["sdkRevision"] == SDK_PIN and request["sdkMarkerSHA256"] == SDK_MARKER_SHA''',
    '''            and request["sourceMode"] == "application-v1"
            and re.fullmatch(r"[0-9a-f]{40}", request["sdkRevision"] or "")
            and re.fullmatch(r"[0-9a-f]{64}", request["applicationInputsSHA256"] or "")''')
one('"Explicit fresh current source/product build request required"',
    '"Explicit fresh original Application source/product build request required"')
one('    sdk = verify_source_contract()\n',
    '    APPLICATION = load_application_inputs(request)\n    sdk = verify_source_contract()\n')
begin = s.index('    run("sdk-source-fetch",')
end = s.index('    verify_dependencies("before", expected_native, identity)', begin)
one(s[begin:end], '''    run("sdk-source-fetch", ["git", "--no-replace-objects", "-C", str(bare), "fetch", "--no-tags",
                             "--depth=1", sdk["repository"], sdk["revision"]], 600, GIB)
    APPLICATION.install(bare)
''')
one('resolver_seed = stage_main56_seed()', 'resolver_seed = stage_application_seed()')
one('run("resolve-current-main56",', 'run("resolve-original-application-graph",')
one('effective, main56_resolution = finish_main56_resolution(resolver_seed, before)',
    'effective, application_resolution = finish_application_resolution(resolver_seed, before)')
begin = s.index('    main56_resolution["checkoutProofs"] =')
end = s.index('    inventories = {}', begin)
one(s[begin:end], '''    application_resolution["checkoutProofs"] = {
        stage: file_ref(EVIDENCE / ("application-checkouts-" + stage + ".json"))
        for stage in ("after-resolve", "after-app", "after-ui")}
    application_resolution["sourceAfter"] = file_ref(EVIDENCE / "source-after-ui.json")
    application_resolution["status"] = "PASS_GENUINE_FULL_APPLICATION_RESOLUTION_AND_UNCHANGED_COMPILER_INPUTS"
    application_resolution_ref = write(EVIDENCE / "application-resolution.json", application_resolution)
    sdk_materialization = APPLICATION.finish_materialization()
''')
one('"status": "PASS_HOSTED_CURRENT_MAIN_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE",',
    '"status": "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE",\n        "sourceMode": "application-v1", "legacy1025ScopeClaimed": False, "historicalMain56Claimed": False,')
one('SOURCE / ".github/workflows/pinkha-current-native-build.yml"',
    'SOURCE / ".github/workflows/pinkha-application-build.yml"')
one('"main56Resolution": main56_resolution_ref,', '"applicationResolution": application_resolution_ref,')
one('"currentSDKMaterialization": sdk_materialization,', '"currentApplicationMaterialization": sdk_materialization,')
one('"nativeSourceManifestSHA256": MANIFEST_SHA, "sdkRevision": SDK_PIN,',
    '"nativeSourceManifestSHA256": MANIFEST_SHA, "sdkRevision": sdk["revision"],')
one('"sdkMarkerSHA256": SDK_MARKER_SHA, "lockSHA256": RESOLVED_LOCK_SHA,',
    '"sdkMarkerSHA256": hashlib.sha256(APPLICATION.marker_raw).hexdigest(), "lockSHA256": RESOLVED_LOCK_SHA,')
# Preserve the original owner deadline and allocation; document the new role rather than enlarging it.
one('"canonicalSDKAndSourcePackages": 5 * GIB,', '"originalApplicationSDKAndSourcePackagesShared": 5 * GIB,')
one('"basis": "Fresh runner:', '"applicationPhaseBudgets": {"originalInstallationSeconds": 1800, "fourOriginalChecksSecondsEach": 300,\n                                   "sharedSDKAndResolverAllowanceBytes": 5 * GIB, "overallCapUnchanged": True},\n        "basis": "Fresh runner:')
ast.parse(s)
(A / "build_application.py").write_text(s)

owner = (B / "installer_owner.original.py").read_text()
old = 'if label == "original-generator-generate":'
assert owner.count(old) == 1
owner = owner.replace(old, 'if label in ("original-application-install", "original-application-check-before",\n                                 "original-application-check-after-resolve", "original-application-check-after-app",\n                                 "original-application-check-after-ui"):', 1)
ast.parse(owner)
(A / "application_installer_owner.py").write_text(owner)
(A / "application_descendants.py").write_bytes((ROOT.parent / "monitor_cumulative1/darwin_owned_processes.py").read_bytes())
print(json.dumps({"builder": pin(A / "build_application.py"), "owner": pin(A / "application_installer_owner.py"),
                  "monitor": pin(A / "application_descendants.py")}, sort_keys=True))
