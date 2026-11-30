#!/usr/bin/env python3
"""Compose only the explicit inactive byte-transport source successor."""
from pathlib import Path
import copy
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaHostedMiniApps/"


def identity(body):
    raw = body.encode("utf-8")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def save(name, body):
    path = ROOT / "after" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    return identity(body)


def replace_once(body, before, after):
    assert body.count(before) == 1
    return body.replace(before, after, 1)


def main():
    inp = (ROOT / "before" / PREFIX / "hosted_inputs.py").read_text()
    assert identity(inp)["gitBlob"] == "5501fe1093696ee1a6b4f08d383c823dddc8a1a1"
    inp = replace_once(inp, "import copy\n", "import copy\nfrom datetime import datetime\n")
    fragment = (ROOT / "new_transport_functions.py.fragment").read_text()
    inp = replace_once(inp, "def download_artifact(role, row, origin):\n", fragment + "\ndef download_artifact(role, row, origin):\n")
    inp = replace_once(inp,
        '    require(row["url"] == expected_url, "Only the exact repository-specific original artifact is permitted")\n',
        '    require(row["url"] == expected_url, "Only the exact repository-specific original artifact is permitted")\n'
        '    if role == "companionEvidence" and origin.get("mode") == FILE_CAPABILITY_MODE:\n'
        '        return download_capability_artifact(row, origin)\n')
    inputs_pin = save(PREFIX + "hosted_inputs.py", inp)
    entry = (ROOT / "before" / PREFIX / "run_hosted_miniapps.py").read_text()
    assert identity(entry)["gitBlob"] == "a9514db224ad263022c3047e2acc61669ab705e4"
    entry = replace_once(entry,
        '    require(value["companionTransport"]["credentialAuthority"]=="ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"\n'
        '            and isinstance(value["companionTransport"]["credentialSourceReference"],dict),\n'
        '            "No existing qualified Hanlin artifact credential route has been bound")\n',
        '    inputs.transport_admission(value, require_secret=False)\n')
    entry = replace_once(entry,
        '    require(selected["companionTransport"]["credentialAuthority"]=="ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"\n'
        '            and isinstance(selected["companionTransport"]["credentialSourceReference"],dict)\n'
        '            and bool(os.environ.get("PINKHA_COMPANION_ACTIONS_READ_TOKEN")),\n'
        '            "Separate existing Hanlin artifact-read authority is unbound; no same-repository token fallback")\n',
        '    inputs.transport_admission(selected, require_secret=True)\n')
    entry_pin = save(PREFIX + "run_hosted_miniapps.py", entry)
    template = (ROOT / "before" / PREFIX / "registration/pinkha-current-miniapps.yml.inactive").read_text()
    assert identity(template)["gitBlob"] == "3544b683bcfb69a426c4834838fc10e2de845707"
    template = replace_once(template,
        '# This template is not a registered workflow. Root must qualify the complete\n'
        '# App/UI/companion inputs and an EXISTING Hanlin read-credential route before\n'
        '# installing it. No cross-repository secret binding is guessed or deployed here.\n',
        '# This separate template is inactive. Root must qualify the complete actual\n'
        '# App/UI/companion inputs and one fresh authenticated artifact-file capability,\n'
        '# then create the NEW dedicated secret before installing this workflow.\n'
        '# No secret exists or is created by this source proposal. The signed URL must\n'
        '# never be supplied as a workflow input, repository file, output or log.\n')
    template = replace_once(template,
        '          # PINKHA_COMPANION_ACTIONS_READ_TOKEN is deliberately NOT bound.\n'
        '          # A reviewed existing-authority/workflow follower is required first.\n',
        '          PINKHA_MINIAPPS_COMPANION_FILE_SECRET: ${{ secrets.PINKHA_MINIAPPS_COMPANION_FILE_SECRET }}\n')
    save(PREFIX + "registration/pinkha-current-miniapps-file-capability.yml.inactive", template)
    for path in sorted((ROOT / "before" / PREFIX / "profiles").glob("*.json")):
        value = json.loads(path.read_text())
        for name, pin in (("hosted_inputs.py", inputs_pin), ("run_hosted_miniapps.py", entry_pin)):
            value["controlFiles"][PREFIX + name].update(pin)
        save(PREFIX + "profiles/" + path.name, json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        if ".application-v1." not in path.name:
            continue
        scoped = copy.deepcopy(value)
        scoped["status"] = "INACTIVE_ACTUAL_PRODUCTS_FILE_CAPABILITY_AND_DEDICATED_SECRET_UNBOUND"
        scoped["companionTransport"] = {
            "mode": "scoped-connector-artifact-file-v1",
            "credentialAuthority": "ROOT_QUALIFIED_ONE_ARTIFACT_FILE_CAPABILITY",
            "credentialSourceReference": None,
            "credentialEnvironmentSlot": "PINKHA_MINIAPPS_COMPANION_FILE_SECRET",
            "workflowBinding": {"repository": "davidpovarsky/anytype-swift",
                "workflowPath": ".github/workflows/pinkha-current-miniapps.yml",
                "environmentSlot": "PINKHA_MINIAPPS_COMPANION_FILE_SECRET",
                "secretName": "PINKHA_MINIAPPS_COMPANION_FILE_SECRET", "publicWorkflowInputAllowed": False},
            "credentialDeploymentAuthorized": False, "sameRepositoryTokenFallbackAllowed": False,
            "capability": {"schema": "pinkha-single-artifact-file-capability-v1",
                "provider": "GITHUB_CONNECTOR_ARTIFACT_FILE_REFERENCE",
                "host": "sdmntprnortheu.oaiusercontent.com", "fileId": None, "fileName": None,
                "mimeType": None, "urlSHA256": None, "pathSHA256": None, "expiresAt": None,
                "capturedUnix": None, "artifact": {"repository": "davidpovarsky/hanlin-ai",
                    "artifactId": None, "runID": None, "attempt": None, "sourceCommit": None,
                    "bytes": None, "sha256": None}}}
        save(PREFIX + "profiles/" + path.name.replace(".application-v1.", ".application-v1.file-capability."),
             json.dumps(scoped, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"inputs": inputs_pin, "entry": entry_pin, "operationalFiles": 12,
                      "runtime": "NOT_RUN", "secretsCreated": 0}))


if __name__ == "__main__":
    main()
