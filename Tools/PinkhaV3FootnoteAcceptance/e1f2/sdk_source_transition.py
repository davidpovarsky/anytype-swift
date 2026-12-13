"""Bind e1f2's actual SDK consumer check to the unchanged c821 producer proof.

This is an explicit current-source qualification, not an installer rerun or an
App build acceptance. The caller must first validate the actual terminal BFT.
"""
from pathlib import Path

APP = "e1f2ad9c880860df873379aac8c264428bffcc95"
UI = "32017f43ab8b8c659c3834c63e5f04ddfeb47f80"
ORIGINAL_APP = "c821f0c60a640cb2f6e8771919edcc700461caa9"
SDK = "58a3ade7353cc083263124730e246560eeb14daa"
QUALIFICATION_SHA = "3b7844641e8558cbb07f18f7976abdff19ad271abb42c3159e47f9ff10490418"
ORIGINAL_QUALIFICATION_SHA = "e66e75a1c222a465fea2165076d140ebbdc26f3d975ff073e4d545a056391d86"
TRANSITION_SHA = "c6d13a9a41fe2e729726fc0a6490d02a9f8e5c3d037967dd84d48d594de651b5"
RETURN_SHA = "9aeae178d786038cd4247b9b57b9be8b29a1992b6d5eca7b09018d8ba0b09f70"
PUBLICATION_SHA = "5c82b77f6021d3b2bb57c4704b1365a0b729a3d5cefd73b1a2ffde7d085f6bac"
MARKER_SHA = "a410bcdb049db11dceff4e48d72783e1dce169ac7f51462eff27352d93a839f1"


def validate(api, source, bft, process, terminal):
    """Return pinned current/previous qualification evidence, with no writes."""
    require, inputs = api.require, []

    def record(path, expected_sha, expected_bytes=None, *, parse_json=True):
        path = Path(path)
        require(path.is_absolute() and path.resolve() == path,
                "Unaliased actual source-transition record required")
        value = api.raw(path)
        require(api.sha(value) == expected_sha
                and (expected_bytes is None or len(value) == expected_bytes),
                "Current source-transition record differs: " + str(path))
        ref = {"path": str(path), "bytes": len(value), "sha256": expected_sha}
        inputs.append(ref)
        return (api.decode(value) if parse_json else value), ref

    qualification, qualification_ref = record(
        bft / "sdk-qualification-binding.json", QUALIFICATION_SHA, 55711)
    require(qualification.get("schema") == "pinkha-sdk58-current-qualification-v1"
            and qualification.get("qualificationType") ==
            "current-consumer-source-transition-with-original-sdk-producer"
            and qualification.get("source") == APP
            and qualification.get("sourceAtOriginalInstaller") == ORIGINAL_APP
            and qualification.get("sdkRevision") == SDK
            and qualification.get("originalInstallerRerun") is False
            and qualification.get("currentConsumerCheckPassed") is True,
            "Explicit current consumer qualification required; no historical relabeling")
    require(all(qualification.get(key) is True for key in (
        "originalInstallerPassed", "originalCheckPassed", "physicalReturnQualified",
        "sealedNativeMetadataQualified")), "Original SDK producer qualification incomplete")
    require(all(qualification.get(key) is False for key in (
        "fullAppBuildPassed", "nativeAcceptancePassed", "testFlightUploaded")),
        "SDK qualification must not imply App or distribution acceptance")
    original_ref = qualification["originalQualification"]
    original, observed_original = record(original_ref["path"], ORIGINAL_QUALIFICATION_SHA, 53854)
    require(original_ref == observed_original
            and original.get("source") == ORIGINAL_APP and original.get("sdkRevision") == SDK,
            "Exact unchanged c821 original SDK qualification required")
    require(all(qualification.get(key) == value for key, value in original.items()
                if key not in {"source", "receiptFiles"}),
            "Current consumer modified an original SDK producer claim")
    old_receipts, receipts = original["receiptFiles"], qualification["receiptFiles"]
    require(len(old_receipts) == 124 and len(receipts) == 128
            and receipts[:124] == old_receipts
            and len({row["path"] for row in receipts}) == len(receipts),
            "All 124 original receipt pins and four current check pins must be preserved")
    require(qualification.get("sdkMarkerSHA256") == MARKER_SHA
            and qualification.get("sdkInventoryFiles") == 27534,
            "Current qualification must retain the actually installed SDK inventory")

    transition_ref = qualification["currentConsumerSourceIntake"]
    transition, observed_transition = record(transition_ref["path"], TRANSITION_SHA, 4616)
    require(transition_ref == observed_transition, "Current consumer intake pin differs")
    copied_transition, _ = record(bft / "source-transition-binding.json", TRANSITION_SHA, 4616)
    require(copied_transition == transition, "BFT source-transition capture differs")
    intake_root = Path(transition_ref["path"]).parent
    returned, returned_ref = record(intake_root / "COMMANDS-RETURN.json", RETURN_SHA, 2839)
    publication, publication_ref = record(intake_root / "source-publication.json", PUBLICATION_SHA, 11331)
    require(transition.get("source") == APP and transition.get("sourceBefore") == ORIGINAL_APP
            and transition.get("phase") == "source-transition-and-original-sdk-check"
            and transition.get("buildEntered") is False
            and all(transition.get(key) is True for key in (
                "sourceTransitionPassed", "originalSDKCurrentCheckPassed", "originalSDKMarkerUnchanged",
                "originalSDKAndPackageManifestsUnchanged", "allPostimagesVerified"))
            and transition.get("sdkRevision") == SDK
            and transition.get("sdkMarkerSHA256") == MARKER_SHA,
            "Actual current source intake and original SDK check are incomplete")
    require(returned.get("source") == APP
            and returned.get("originalResultSHA256") == TRANSITION_SHA
            and returned.get("originalCommands") == transition["steps"]
            and returned.get("allObservedCommandGroupsReturned") is True
            and len(returned.get("observations", [])) == 2
            and all(row.get("rows") == [] for row in returned["observations"]),
            "Actual current source-intake physical return required")
    require(publication.get("schema") == "pinkha-v3-source-repair-integration-v1"
            and publication.get("commit") == APP and publication.get("previousSource") == ORIGINAL_APP
            and publication.get("originalSDKAndPackageManifestsUnchanged") is True
            and publication.get("originalApp174TestBodiesUnchanged") is True
            and transition.get("sourcePublicationSHA256") == PUBLICATION_SHA,
            "Exact current source publication required")
    paths = api.git(source, "diff", "--name-only", ORIGINAL_APP, APP).decode().splitlines()
    require(paths == transition["changedPaths"] == [row["path"] for row in publication["changes"]]
            and len(paths) == 16
            and all(not path.endswith(("Package.swift", "Package.resolved"))
                    and not path.startswith(("Tools/Hanlin/", "Dependencies/Hanlin/", "Dependencies/Middleware/"))
                    for path in paths), "Current source delta changed the SDK or package inputs")

    checks = [row for row in transition["steps"] if row.get("label") == "original-sdk-check"]
    require(len(checks) == 1 and checks[0].get("exit") == 0
            and checks[0].get("command") == [
                "/opt/homebrew/opt/python@3.12/libexec/bin/python3", "-B",
                str(source / "Tools/Hanlin/prepare_sdk.py"), "--mode", "application-v1", "--check"],
            "Actual original prepare_sdk --check on this consumer source required")
    _, stdout_ref = record(intake_root / "original-sdk-check.stdout",
                           checks[0]["stdoutSHA256"], 149, parse_json=False)
    stderr_path = intake_root / "original-sdk-check.stderr"
    stderr_raw = api.raw(stderr_path)
    stderr_ref = {"path": str(stderr_path), "bytes": len(stderr_raw), "sha256": api.sha(stderr_raw)}
    require(stderr_path.resolve() == stderr_path and stderr_raw == b""
            and stderr_ref["sha256"] == checks[0]["stderrSHA256"],
            "Original current SDK check stderr differs")
    inputs.append(stderr_ref)
    require(receipts[124:] == [transition_ref, publication_ref, stdout_ref, stderr_ref],
            "Current qualification's four added pins are not the actual source/check receipts")

    require(process.get("source") == terminal.get("source") == APP
            and process.get("sdkQualificationBindingSHA256") == QUALIFICATION_SHA
            and terminal.get("sourceTransitionBindingSHA256") == TRANSITION_SHA
            and terminal.get("sourceTransitionReturnSHA256") == RETURN_SHA
            and terminal.get("originalSDKQualificationSource") == ORIGINAL_APP
            and terminal.get("originalSDKQualificationSHA256") == ORIGINAL_QUALIFICATION_SHA
            and terminal.get("currentConsumerSDKQualificationSHA256") == QUALIFICATION_SHA
            and terminal.get("SDKQualificationReusedForSource") == APP,
            "Actual BFT must bind the current consumer transition and unchanged SDK producer")
    for ref in inputs:
        api.pinned(ref)
    return {
        "schema": "pinkha-v3-e1f2-sdk-source-binding-v1", "source": APP,
        "sourceAtOriginalInstaller": ORIGINAL_APP, "sdkRevision": SDK,
        "originalInstallerRerun": False, "qualification": qualification_ref,
        "originalQualification": original_ref, "sourceIntake": transition_ref,
        "sourceIntakeReturn": returned_ref, "sourcePublication": publication_ref,
        "inputs": inputs, "scope": "current SDK consumer reuse; no App or UI acceptance",
    }
