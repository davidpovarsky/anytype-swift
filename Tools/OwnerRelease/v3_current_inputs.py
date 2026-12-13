"""Source-only V3 input seam; this module is not an archive/sign/upload runner.

Current Debug products retain their original scope. The separate owner contract
check calls the whole original verifiers with their strict defaults. Neither
entry point grants Release qualification or changes an activation request.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import plistlib
import types

APP_COMMIT = "c821f0c60a640cb2f6e8771919edcc700461caa9"
UI_COMMIT = "c0480dad97545594ac4c92a7f2afd57c6e562b66"
SDK_COMMIT = "58a3ade7353cc083263124730e246560eeb14daa"
API_PATH = "Tools/PinkhaV3UIAcceptance/current_ui.py"
API_SHA256 = "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88"
CONTRACTS = "Tools/OwnerRelease/release_contracts.py"
CONTRACTS_SHA256 = "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
SIGNER = "Tools/MiniApps/owner_signing.py"
SIGNER_SHA256 = "9676deff98252a367a15c0bbcb27e335889d8834ca75b657ba391df9824a5b40"


def _require(value, message):
    if not value:
        raise ValueError(message)


def _module(value, path, expected, name):
    _require(hashlib.sha256(value).hexdigest() == expected,
             "Whole original control SHA differs: " + str(path))
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(value, str(path), "exec"), result.__dict__)
    return result


def _controls(app_source, api_path):
    source, path = Path(app_source), Path(api_path)
    _require(path.is_absolute() and path.resolve(strict=True) == path
             and path.is_file(), "Physical current UI API path required")
    value = path.read_bytes()
    current = _module(value, path, API_SHA256, "pinkha_v3_release_current_api")
    current.require_current_python()
    _require(source.is_absolute() and source.resolve(strict=True) == source
             and source.is_dir(), "Physical qualified App source required")
    _require(current.git(source, "rev-parse", "HEAD").decode().strip() == APP_COMMIT
             and not current.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
             "Original compiled App source must remain clean c821")
    _require(value == current.git(source, "show", UI_COMMIT + ":" + API_PATH),
             "Whole current API differs from its actual c048 Git object")
    modules, controls = {}, {"currentUI": {"path": str(path), "bytes": len(value),
                                           "sha256": API_SHA256}}
    for role, relative, expected in (("contracts", CONTRACTS, CONTRACTS_SHA256),
                                     ("signer", SIGNER, SIGNER_SHA256)):
        original = source / relative
        _require(original.resolve(strict=True) == original, "Aliased original Release control")
        data = current.raw(original, 2 * 1024**2)
        _require(data == current.git(source, "show", APP_COMMIT + ":" + relative),
                 "Original Release control differs from the compiled App source")
        modules[role] = _module(data, original, expected, "pinkha_v3_release_" + role)
        controls[role] = {"path": str(original), "bytes": len(data), "sha256": expected}
    return current, modules["contracts"], modules["signer"], controls


def admit_current_inputs(*, app_source, api_path, admission_ref, output_root):
    """Run unchanged current admission only; no simulator creation or tests.

The caller must schedule this real Mac operation with a fresh protected output
namespace and the actual complete resource limits in admission_ref. It is not
an additional prerequisite for each of the four normal UI acceptance runs.
"""
    current, contracts, _, controls = _controls(app_source, api_path)
    source, root = Path(app_source), Path(output_root)
    admission_raw = current.pinned(admission_ref)
    admission = current.decode(admission_raw)
    _require(admission.get("sourceRoot") == str(source)
             and admission.get("sourceCommit") == APP_COMMIT
             and admission.get("uiSourceCommit") == UI_COMMIT,
             "Explicit actual current App/UI admission required")
    _require(root.is_absolute() and root.parent.resolve(strict=True) == root.parent
             and not root.exists() and not root.is_relative_to(source),
             "Fresh private output outside the original App source required")
    for kind, commit in (("app", APP_COMMIT), ("ui", UI_COMMIT)):
        row = admission["builds"][kind]
        observed = current.validate_terminal_build(current.decode(current.pinned(row["process"])),
            current.decode(current.pinned(row["result"])), commit=commit, kind=kind)
        _require(not root.is_relative_to(Path(observed["derivedData"])),
                 "Input seam must not write inside retained producer DerivedData")

    # This whole existing entry point includes both admit_build calls, actual
    # producer/source/environment/dependency joins, original descriptor binding,
    # private product integrity, codesign, original SDK --check, resource guards
    # and physical group closure. No helper body or success status is substituted.
    result = current.execute(admission, admission_raw, root, admission_only=True)
    _require(result.get("status") == "PASS_CURRENT_SOURCE_PRODUCTS_NOT_ACCEPTANCE"
             and result.get("releaseAccepted") is False
             and result.get("cleanupErrors") == []
             and result.get("ownedGroups", {}).get("status") == "PASS"
             and result.get("dependencies", {}).get("sdk", {}).get("revision") == SDK_COMMIT,
             "Original current input admission did not finish in its exact limited scope")
    result_path = root / "evidence/RESULT.json"
    result_ref = contracts.file_ref(contracts.physical(result_path), 64 * 1024**2)
    _require(contracts.json_ref(result_ref, maximum=64 * 1024**2) == result,
             "Original terminal current admission receipt differs")
    _require(current.pinned(admission_ref) == admission_raw,
             "Original current admission changed during the input check")
    for pin in controls.values():
        contracts.exact_ref(pin, maximum=2 * 1024**2)
    binding = {
        "schema": "pinkha-v3-owner-release-current-input-binding-v1",
        "status": "CURRENT_DEBUG_INPUTS_ADMITTED_RELEASE_NOT_QUALIFIED",
        "ready": False,
        "sourceCommit": APP_COMMIT,
        "uiSourceCommit": UI_COMMIT,
        "sdkRevision": SDK_COMMIT,
        "controls": controls,
        "originalAdmission": admission_ref,
        "originalCurrentResult": result_ref,
        "scope": "Debug-Anytype / iOS Simulator / input admission only",
        "sourceAcceptanceComplete": False,
        "archiveSigningAcceptance": False,
        "testFlightProcessingAccepted": False,
        "historicalCommonContractProduced": False,
        "remaining": ["actual current App and four UI acceptance qualification",
                      "original strict owner/profile/source-follower qualification",
                      "current 80-pin Release resolve/checkouts/approvals integration",
                      "original device archive/export/ASC verification"],
    }
    current.write(root / "evidence/v3-release-input-binding.json", binding)
    return binding


def check_original_owner_contract(*, app_source, api_path, request_ref, pulse=lambda: None):
    """Check actual owner request/declarations with original strict verifiers.

This does not run profile CMS/signature preflight, qualify source followers,
admit a product, archive, sign, export or upload. The unchanged owner runner must
still perform those operations after an explicit current input mode is added.
The shipped inactive request is rejected by original ready_request immediately.
"""
    current, contracts, signer, controls = _controls(app_source, api_path)
    request = contracts.ready_request(contracts.json_ref(request_ref, pulse))
    release_source = contracts.physical(request["source"]["root"], directory=True)
    _require(current.git(release_source, "rev-parse", "HEAD").decode().strip()
             == request["source"]["commit"]
             and current.git(release_source, "rev-parse", "HEAD^{tree}").decode().strip()
             == request["source"]["tree"]
             and not current.git(release_source, "status", "--porcelain", "--untracked-files=no").strip(),
             "Exact committed owner declaration source required")
    owner = signer.verify(release_source)  # strict require_profile_grants=True remains intact
    decision = request["ownerDecision"]
    _require(owner["team_id"] == decision["teamID"]
             and owner["bundle_ids"] == decision["bundleIDs"]
             and owner["native_app_group"] == decision["nativeAppGroup"]
             and owner["shared_app_group"] == decision["sharedAppGroup"]
             and owner["release_configuration"] == "Release-MiniAppsOwner",
             "Original owner declaration differs from the exact request")
    contracts.verify_source_entitlements(release_source, decision, request["expectedEntitlements"], pulse)
    contracts.exact_ref(request["exportOptions"], pulse, 4 * 1024**2)
    contracts.export_options_check(plistlib.loads(contracts.read(
        request["exportOptions"]["path"], 4 * 1024**2, pulse)), request)
    contracts.exact_ref(request_ref, pulse)
    for pin in controls.values():
        contracts.exact_ref(pin, pulse, 2 * 1024**2)
    return {"schema": "pinkha-v3-original-owner-contract-check-v1",
            "status": "ORIGINAL_DECLARATIONS_CHECKED_NOT_RELEASE_QUALIFIED",
            "ready": False, "request": request_ref, "controls": controls,
            "ownerDeclaration": owner, "sourceFollowersQualified": False,
            "profileCMSAndSignaturePreflight": "NOT_RUN",
            "archiveSigningAcceptance": False, "testFlightProcessingAccepted": False}
