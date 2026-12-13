"""Bind a8fed's actual SDK check to the unchanged c821/e1f2 history.

The original SDK installer ran on c821. The two later consumer checks are
separate, pinned executions; neither is an installer rerun or App acceptance.
The caller must first validate the actual terminal build-for-testing result.
"""
from pathlib import Path

APP = "a8fed5eafe7cf4095d087ed4ef913debdba51c3f"
UI = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
PREVIOUS_APP = "e1f2ad9c880860df873379aac8c264428bffcc95"
ORIGINAL_APP = "c821f0c60a640cb2f6e8771919edcc700461caa9"
SDK = "58a3ade7353cc083263124730e246560eeb14daa"
QUALIFICATION_SHA = "c89a95a67ead952e4b7a86a90f5fd97473dda3f8d103c1bcdf7991e0f36a7d32"
PREVIOUS_QUALIFICATION_SHA = "3b7844641e8558cbb07f18f7976abdff19ad271abb42c3159e47f9ff10490418"
ORIGINAL_QUALIFICATION_SHA = "e66e75a1c222a465fea2165076d140ebbdc26f3d975ff073e4d545a056391d86"
TRANSITION_SHA = "c8d942da790b340013a3dbe3287966d82756a057d75cfe791518f9b03716c7e8"
RETURN_SHA = "e6c8d25c95fb01ed82a7fdd49757819cfa859b9eb2655bf3fbab91c1b5d627a8"
PUBLICATION_SHA = "24ec543350b1c46379c1f22a312b5e70519a62972f5b48364e8ac862923d40be"
PREVIOUS_TRANSITION_SHA = "c6d13a9a41fe2e729726fc0a6490d02a9f8e5c3d037967dd84d48d594de651b5"
PREVIOUS_RETURN_SHA = "9aeae178d786038cd4247b9b57b9be8b29a1992b6d5eca7b09018d8ba0b09f70"
PREVIOUS_PUBLICATION_SHA = "5c82b77f6021d3b2bb57c4704b1365a0b729a3d5cefd73b1a2ffde7d085f6bac"
MARKER_SHA = "a410bcdb049db11dceff4e48d72783e1dce169ac7f51462eff27352d93a839f1"


def validate(api, source, bft, process, terminal):
    """Return exact current/previous/original records without changing them."""
    require, inputs = api.require, []

    def record(path, expected_sha, expected_bytes, *, parse_json=True):
        path = Path(path)
        require(path.is_absolute() and path.resolve() == path,
                "Unaliased actual source-transition record required")
        value = api.raw(path)
        require(api.sha(value) == expected_sha and len(value) == expected_bytes,
                "Current source-transition record differs: " + str(path))
        ref = {"path": str(path), "bytes": len(value), "sha256": expected_sha}
        inputs.append(ref)
        return (api.decode(value) if parse_json else value), ref

    qualification, qualification_ref = record(
        bft / "sdk-qualification-binding.json", QUALIFICATION_SHA, 59102)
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
    previous_ref = qualification["previousConsumerQualification"]
    previous, observed_previous = record(previous_ref["path"], PREVIOUS_QUALIFICATION_SHA, 55711)
    require(original_ref == observed_original and previous_ref == observed_previous
            and original.get("source") == ORIGINAL_APP
            and previous.get("source") == PREVIOUS_APP
            and previous.get("originalQualification") == original_ref
            and previous.get("sourceAtOriginalInstaller") == ORIGINAL_APP
            and previous.get("sdkRevision") == original.get("sdkRevision") == SDK
            and previous.get("originalInstallerRerun") is False
            and previous.get("currentConsumerCheckPassed") is True,
            "Exact unchanged original and previous consumer qualifications required")
    require(all(previous.get(key) == qualification.get(key) == value
                for key, value in original.items() if key not in {"source", "receiptFiles"}),
            "A current consumer modified an original SDK producer claim")
    previous_changed_fields = {"source", "receiptFiles", "currentConsumerSourceIntake", "scopeNote"}
    require(all(qualification.get(key) == value for key, value in previous.items()
                if key not in previous_changed_fields),
            "Current qualification modified a retained previous consumer claim")
    original_receipts = original["receiptFiles"]
    previous_receipts, receipts = previous["receiptFiles"], qualification["receiptFiles"]
    require(len(original_receipts) == 124 and len(previous_receipts) == 128 and len(receipts) == 134
            and previous_receipts[:124] == original_receipts
            and receipts[:128] == previous_receipts
            and len({row["path"] for row in receipts}) == len(receipts),
            "All original, previous and current receipt pins must be preserved")
    require(qualification.get("sdkMarkerSHA256") == MARKER_SHA
            and qualification.get("sdkInventoryFiles") == 27534,
            "Current qualification must retain the actually installed SDK inventory")

    def checked_intake(ref, before, after, transition_sha, transition_bytes,
                       return_sha, return_bytes, publication_sha, publication_bytes,
                       publication_schema, count, forbidden_prefixes):
        transition, observed = record(ref["path"], transition_sha, transition_bytes)
        require(ref == observed, "Consumer intake pin differs")
        intake_root = Path(ref["path"]).parent
        returned, returned_ref = record(intake_root / "COMMANDS-RETURN.json", return_sha, return_bytes)
        publication, publication_ref = record(
            intake_root / "source-publication.json", publication_sha, publication_bytes)
        require(transition.get("source") == after and transition.get("sourceBefore") == before
                and transition.get("phase") == "source-transition-and-original-sdk-check"
                and transition.get("buildEntered") is False
                and all(transition.get(key) is True for key in (
                    "sourceTransitionPassed", "originalSDKCurrentCheckPassed", "originalSDKMarkerUnchanged",
                    "originalSDKAndPackageManifestsUnchanged", "allPostimagesVerified"))
                and transition.get("sdkRevision") == SDK
                and transition.get("sdkMarkerSHA256") == MARKER_SHA,
                "Actual source intake and original SDK check are incomplete")
        require(returned.get("source") == after
                and returned.get("originalResultSHA256") == transition_sha
                and returned.get("originalCommands") == transition["steps"]
                and returned.get("allObservedCommandGroupsReturned") is True
                and returned.get("providerSSHExitedNaturally") is True
                and len(returned.get("observations", [])) == 2
                and all(row.get("rows") == [] for row in returned["observations"]),
                "Actual source-intake physical return required")
        require(publication.get("schema") == publication_schema
                and publication.get("commit") == after and publication.get("previousSource") == before
                and publication.get("originalSDKAndPackageManifestsUnchanged") is True
                and transition.get("sourcePublicationSHA256") == publication_sha,
                "Exact consumer source publication required")
        paths = api.git(source, "diff", "--name-only", before, after).decode().splitlines()
        require(paths == transition["changedPaths"] == [row["path"] for row in publication["changes"]]
                and len(paths) == count
                and all(not path.endswith(("Package.swift", "Package.resolved"))
                        and not path.startswith(forbidden_prefixes) for path in paths),
                "Consumer source delta changed the SDK or package inputs")
        checks = [row for row in transition["steps"] if row.get("label") == "original-sdk-check"]
        require(len(checks) == 1 and checks[0].get("exit") == 0
                and checks[0].get("command") == [
                    "/opt/homebrew/opt/python@3.12/libexec/bin/python3", "-B",
                    str(source / "Tools/Hanlin/prepare_sdk.py"), "--mode", "application-v1", "--check"],
                "Actual original prepare_sdk --check on this consumer source required")
        _, stdout_ref = record(intake_root / "original-sdk-check.stdout",
                               checks[0]["stdoutSHA256"], 149, parse_json=False)
        stderr_raw, stderr_ref = record(intake_root / "original-sdk-check.stderr",
                                       checks[0]["stderrSHA256"], 0, parse_json=False)
        require(stderr_raw == b"", "Original consumer SDK check stderr differs")
        return transition, returned_ref, publication, publication_ref, stdout_ref, stderr_ref

    previous_intake_ref = previous["currentConsumerSourceIntake"]
    (previous_intake, previous_return_ref, previous_publication,
     previous_publication_ref, previous_stdout_ref, previous_stderr_ref) = checked_intake(
        previous_intake_ref, ORIGINAL_APP, PREVIOUS_APP, PREVIOUS_TRANSITION_SHA, 4616,
        PREVIOUS_RETURN_SHA, 2839, PREVIOUS_PUBLICATION_SHA, 11331,
        "pinkha-v3-source-repair-integration-v1", 16,
        ("Tools/Hanlin/", "Dependencies/Hanlin/", "Dependencies/Middleware/"))
    require(previous_publication.get("originalApp174TestBodiesUnchanged") is True
            and previous_receipts[124:] == [previous_intake_ref, previous_publication_ref,
                                          previous_stdout_ref, previous_stderr_ref],
            "Previous consumer's original four added pins or preserved tests differ")

    transition_ref = qualification["currentConsumerSourceIntake"]
    (transition, returned_ref, publication, publication_ref,
     stdout_ref, stderr_ref) = checked_intake(
        transition_ref, PREVIOUS_APP, APP, TRANSITION_SHA, 3956,
        RETURN_SHA, 2890, PUBLICATION_SHA, 1862,
        "pinkha-v3-source-publication-v1", 4, ("Modules/", "Tools/Hanlin/", "Dependencies/"))
    require(publication.get("modulesTreeUnchanged") is True
            and publication.get("originalTestBodiesPreserved") is True
            and transition.get("previousConsumerQualificationSHA256") == PREVIOUS_QUALIFICATION_SHA
            and transition.get("uiSourceFetched") == UI and transition.get("uiCommitPresent") is True
            and qualification.get("currentConsumerSourceIntakeReturn") == returned_ref,
            "Current source/previous qualification/UI join differs")
    copied_transition, _ = record(bft / "source-transition-binding.json", TRANSITION_SHA, 3956)
    require(copied_transition == transition, "BFT current source-transition capture differs")
    require(receipts[128:] == [previous_ref, transition_ref, returned_ref, publication_ref,
                              stdout_ref, stderr_ref],
            "Current qualification's six added pins are not the actual consumer/check receipts")
    require(qualification.get("consumerSourceTransitions") == [
        {"sourceBefore": ORIGINAL_APP, "source": PREVIOUS_APP,
         "qualification": previous_ref, "intake": previous_intake_ref},
        {"sourceBefore": PREVIOUS_APP, "source": APP, "intake": transition_ref,
         "return": returned_ref, "sourcePublication": publication_ref}],
        "The original and current consumer transitions must remain separately identified")

    require(process.get("source") == terminal.get("source") == APP
            and process.get("sdkQualificationBindingSHA256") == QUALIFICATION_SHA
            and process.get("previousConsumerSDKQualificationSHA256") == PREVIOUS_QUALIFICATION_SHA
            and terminal.get("sourceTransitionBindingSHA256") == TRANSITION_SHA
            and terminal.get("sourceTransitionReturnSHA256") == RETURN_SHA
            and terminal.get("originalSDKQualificationSource") == ORIGINAL_APP
            and terminal.get("originalSDKQualificationSHA256") == ORIGINAL_QUALIFICATION_SHA
            and terminal.get("previousConsumerSDKQualificationSHA256") == PREVIOUS_QUALIFICATION_SHA
            and terminal.get("currentConsumerSDKQualificationSHA256") == QUALIFICATION_SHA
            and terminal.get("SDKQualificationReusedForSource") == APP,
            "Actual BFT must bind both consumer transitions and the unchanged SDK producer")
    for ref in inputs:
        api.pinned(ref)
    return {
        "schema": "pinkha-v3-a8fed-sdk-source-binding-v1", "source": APP,
        "sourceAtOriginalInstaller": ORIGINAL_APP, "sdkRevision": SDK,
        "originalInstallerRerun": False, "qualification": qualification_ref,
        "originalQualification": original_ref, "previousConsumerQualification": previous_ref,
        "previousSourceIntake": previous_intake_ref, "previousSourceIntakeReturn": previous_return_ref,
        "previousSourcePublication": previous_publication_ref,
        "sourceIntake": transition_ref, "sourceIntakeReturn": returned_ref,
        "sourcePublication": publication_ref, "inputs": inputs,
        "scope": "current SDK consumer reuse; no App or UI acceptance",
    }
