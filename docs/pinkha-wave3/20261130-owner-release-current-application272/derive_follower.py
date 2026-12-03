"""Pure source derivation only. Does not import or execute the candidate."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).parent
ORIGINAL = ROOT / "originals/run_owner_release.py"
OUTPUT = ROOT / "after/Tools/OwnerRelease"
OUTPUT.mkdir(parents=True, exist_ok=True)
before = ORIGINAL.read_text()
after = before
ops = []

def pin(raw):
    if isinstance(raw, str): raw = raw.encode()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def replace(old, new, purpose):
    global after
    assert after.count(old) == 1, (purpose, after.count(old))
    after = after.replace(old, new, 1)
    ops.append({"before": old, "after": new, "purpose": purpose})

helper = (ROOT / "release_application_inputs.py").read_bytes()
helper_pin = pin(helper)
asc_before = (ROOT / "originals/asc_internal_delivery.py").read_text()
asc_old = '    raw=json.dumps({k:request[k] for k in fields},sort_keys=True,separators=(",",":")).encode()\n'
asc_new = '    if request.get("sourceMode")=="application-v1":\n        fields+=("sourceMode","toolchain","releaseApplication","controls")\n' + asc_old
assert asc_before.count(asc_old) == 1
asc_after = asc_before.replace(asc_old, asc_new, 1)
asc_pin = pin(asc_after)
assert asc_after.replace(asc_new, asc_old, 1) == asc_before
ast.parse(asc_after)
replace('POST_UPLOAD_SHA="589b53bbecdd75466f7ea33afffe6b7802976d832622133d9c05601cadd1902c"\n',
        'POST_UPLOAD_SHA="' + asc_pin["sha256"] + '"\n',
        "Bind exact ASC Application-only phase-binding follower; legacy binding and API operations remain whole")
replace('XCODE="Xcode 27.0\\nBuild version 27A266a\\n"\n',
        'XCODE="Xcode 27.0\\nBuild version 27A266a\\n"\nAPPLICATION_RELEASE_SHA="' + helper_pin["sha256"] + '"\n',
        "Keep historical Xcode literal and pin one current Application input seam")
replace('        self.commands.environment.update(self.native_build_environment)\n',
'''        self.commands.environment.update(self.native_build_environment)
        self.application_mode=request.get("sourceMode")=="application-v1"
        if self.application_mode:
            require(os.environ.get("DEVELOPER_DIR")==request["toolchain"]["developerDir"],
                    "Explicit current Release parent developer selection required")
            self.commands.environment.update(DEVELOPER_DIR=request["toolchain"]["developerDir"],
                                             PYTHONDONTWRITEBYTECODE="1")
''', "Explicit current-only parent/child developer and no-bytecode environment")
replace('        if Path(str(argv[0])).name=="xcodebuild":\n',
'''        if self.application_mode:
            require(self.commands.environment.get("DEVELOPER_DIR")==self.application_module.TOOLCHAIN["developerDir"]
                    and self.commands.environment.get("PYTHONDONTWRITEBYTECODE")=="1",
                    "Current Release command environment changed")
        if Path(str(argv[0])).name=="xcodebuild":
''', "Retain fixed environment on every current-mode command")
replace('and set(self.commands.environment).issubset(BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)),',
        'and set(self.commands.environment).issubset(BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)\n'
        '                        |({"PYTHONDONTWRITEBYTECODE"} if self.application_mode else set())),',
        "Only current-mode no-bytecode environment key is added")
replace('    execution.run([sys.executable,importer,"--check"],label+"-sdk-check",90)\n',
'''    if execution.application_mode:
        execution.release_application.check_sdk(label)
    else:
        execution.run([sys.executable,importer,"--check"],label+"-sdk-check",90)
''', "Use original application-v1 --check on exact physical SDK; keep packages-v1 intact")
replace('''    admission=module(request["controls"]["currentProductAdmission"]["path"],ADMISSION_SHA,"release_existing_product_admission")
    raw_contract=request["qualifiedProducts"]["contract"]
    K.exact_ref(raw_contract,pulse)
    accepted=admission.admit(raw_contract["path"],raw_contract["sha256"],pulse)
''', '''    raw_contract=request["qualifiedProducts"]["contract"]
    K.exact_ref(raw_contract,pulse)
    if execution.application_mode:
        accepted=execution.application_module.admit(sys.modules[__name__],execution,request)
    else:
        admission=module(request["controls"]["currentProductAdmission"]["path"],ADMISSION_SHA,"release_existing_product_admission")
        accepted=admission.admit(raw_contract["path"],raw_contract["sha256"],pulse)
''', "Keep historical product gate, add exact Common Application-only input admission")
replace('''    require(current["files"][K.LOCK_PATH]["sha256"]==accepted["proof"]["main56"]["generatedLock"]["sha256"],
            "Genuine qualified Main56 output must already be committed before the fixed Release resolver")
''', '''    generated_lock=(accepted["proof"]["applicationResolution"]["generatedLock"] if execution.application_mode
                    else accepted["proof"]["main56"]["generatedLock"])
    require(current["files"][K.LOCK_PATH]["sha256"]==generated_lock["sha256"],
            "Genuine qualified resolver output must already be committed before the fixed Release resolver")
    if execution.application_mode:
        require(K.read(execution.source/K.LOCK_PATH,4*MIB,pulse)==execution.release_application.lock_raw,
                "Whole committed current Application resolver output differs")
''', "Explicit genuine Application lock branch, no Main56 relabel or authored seed")
old='''    resolution=accepted["custody"].json(accepted["receipt"]["main56Resolution"])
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
'''
new='''    if execution.application_mode:
        K.exact_ref(request["controls"]["appHelper"],pulse)
        execution.application_module.whole(K.read(request["controls"]["appHelper"]["path"],2*MIB,pulse),
                                           execution.application_module.HELPER)
        (execution.root/"dependency-work").mkdir(mode=0o700)
        proof.update(sourceMode="application-v1",historicalMain56Claimed=False,
                     originalProductReceipt=accepted["contract"]["app"]["receipt"],
                     currentApplicationInputDerivation=accepted["releaseInputDerivation"])
    else:
''' + ''.join('    '+line+'\n' for line in old.rstrip('\n').split('\n'))
replace(old,new,"Preserve whole Main56 setup only in legacy branch; call unchanged Application checkout method separately")
replace('''    require(version+"\\n"==XCODE,"Reviewed installed Xcode identity changed")
''', '''    expected_xcode=request["toolchain"]["xcodeVersion"] if execution.application_mode else XCODE
    require(version+"\\n"==expected_xcode,"Reviewed installed Xcode identity changed")
    if execution.application_mode:
        execution.release_application.actual_toolchain(version)
''', "Observe actual current 27.2/Swift6.4.2/physical tools/device SDK; preserve historical gate")
replace('''    allowed=BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)
''', '''    allowed=BASIC_ENVIRONMENT_KEYS|set(NATIVE_BUILD_ENVIRONMENT)|({"PYTHONDONTWRITEBYTECODE"} if execution.application_mode else set())
''', "Preserve current-only no-bytecode selector through effective settings read")
replace('''    raw=json.dumps({k:request[k] for k in fields},sort_keys=True,separators=(",",":")).encode()
''', '''    if request.get("sourceMode")=="application-v1":
        fields+=("sourceMode","toolchain","releaseApplication","controls")
    raw=json.dumps({k:request[k] for k in fields},sort_keys=True,separators=(",",":")).encode()
''', "Bind all Application source/toolchain/relocation/control identity across Release phases")
replace('''    profile_preflight=preflight(execution,request);receipt["profilePreflight"]=profile_preflight
''', '''    profile_preflight=preflight(execution,request);receipt["profilePreflight"]=profile_preflight
    if execution.application_mode:
        receipt.update(sourceMode="application-v1",historicalMain56Claimed=False,
                       applicationToolchain=execution.release_application.toolchain)
''', "Retain actual current Release toolchain separately from historical generation")
replace('''          "-onlyUsePackageVersionsFromResolvedFile"],"release-full56-resolve",request["limits"]["resolveSeconds"])
        lock=execution.source/K.LOCK_PATH
        require(K.file_ref(lock)["sha256"]==execution.app_helper.RESOLVED_LOCK_SHA,
                "Release resolver changed the actual qualified full56 lock; stop before compilation")
        execution.app_helper.checkout_proof("before-release")
        receipt["beforeReleaseCheckouts"]=K.file_ref(execution.app_helper.EVIDENCE/"main56-checkouts-before-release.json")
''', '''          "-onlyUsePackageVersionsFromResolvedFile"],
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
''', "Same fixed resolver argv; genuine 78/1 physical checkouts and existing precise public trust")
replace('''        execution.app_helper.checkout_proof("after-release")
        receipt["afterReleaseCheckouts"]=K.file_ref(execution.app_helper.EVIDENCE/"main56-checkouts-after-release.json")
''', '''        if execution.application_mode:
            receipt["afterReleaseCheckouts"]=execution.release_application.checkouts("after-app")
            receipt["packageApprovalsAfter"]=execution.release_application.public_approvals("after-archive")
        else:
            execution.app_helper.checkout_proof("after-release")
            receipt["afterReleaseCheckouts"]=K.file_ref(execution.app_helper.EVIDENCE/"main56-checkouts-after-release.json")
''', "Retain original post-archive whole graph check and current public-approval recheck")
replace('''    bound_native_environment(request)  # Refuse absent/different selectors before output/locks/children.
''', '''    bound_native_environment(request)  # Refuse absent/different selectors before output/locks/children.
    require(request.get("sourceMode","packages-v1") in ("packages-v1","application-v1"),"Explicit supported Release input mode")
    application_module=None
    if request.get("sourceMode")=="application-v1":
        application_module=module(Path(__file__).with_name("release_application_inputs.py"),APPLICATION_RELEASE_SHA,
                                  "owner_release_current_application_inputs")
        application_module.validate_request(request)
        require(os.environ.get("DEVELOPER_DIR")==request["toolchain"]["developerDir"],
                "Explicit current Release parent developer selection required before admission")
''', "Current-mode source/identity gate before output, locks or children")
replace('''    execution=Execution(owner,budget,root,source)
    execution.bind_environment(request)
''', '''    execution=Execution(owner,budget,root,source)
    execution.application_module=application_module
    execution.bind_environment(request)
''', "Bind exact helper without replacing original process owner")

assert after != before
reversed_body = after
for op in reversed(ops):
    assert reversed_body.count(op["after"]) == 1, op["purpose"]
    reversed_body = reversed_body.replace(op["after"], op["before"], 1)
assert reversed_body == before
ast.parse(after)
ast.parse(helper.decode())
(OUTPUT / "run_owner_release.py").write_text(after)
(OUTPUT / "release_application_inputs.py").write_bytes(helper)
(OUTPUT / "asc_internal_delivery.py").write_text(asc_after)
(ROOT / "full-source-inverse.json").write_text(json.dumps({
    "schema": "pinkha-owner-release-application-source-inverse-v1",
    "basisCommit": "9b2d9f1e49812fb3cbdb64fac7dd2d7cfd7148bd",
    "pairs": [{"path": "Tools/OwnerRelease/run_owner_release.py", "mode": "100644",
               "before": pin(before), "after": pin(after), "operations": ops},
              {"path": "Tools/OwnerRelease/asc_internal_delivery.py", "mode": "100644",
               "before": pin(asc_before), "after": asc_pin,
               "operations": [{"before": asc_old, "after": asc_new,
                  "purpose": "Exact matching Application-only binding fields; historical fifteen-field binding and every ASC operation unchanged"}]}],
    "additions": [{"path": "Tools/OwnerRelease/release_application_inputs.py", "mode": "100644", **helper_pin}],
    "qualification": {"forwardWhole": True, "reverseWhole": True,
                      "AST": "PASS_SOURCE_PARSE_ONLY", "candidateImports": 0, "runtime": "NOT_RUN"}
}, indent=2) + "\n")
print(json.dumps({"runner": pin(after), "helper": helper_pin, "asc": asc_pin, "splices": len(ops)+1}))
