#!/usr/bin/env python3
"""Read-only preflight of the actual three signed host app bundles.

No build, signing, profile installation, Keychain read/write or app launch occurs.
A successful preflight is eligibility evidence, not a cross-app runtime result.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import uuid

ROLES = ("pinkha", "notebook", "otzaria")
SCHEMA = "pinkha-managed-identity-signed-host-input/1"

class Refusal(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)

def require(value, code):
    if not value:
        raise Refusal(code)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()

def nonempty_strings(value, code):
    require(isinstance(value, list) and all(isinstance(x, str) and x for x in value), code)
    return value

def validate_configuration(value):
    require(isinstance(value, dict) and value.get("schema") == SCHEMA, "configuration_schema")
    require(isinstance(value.get("runID"), str), "run_id")
    try:
        run = uuid.UUID(value["runID"])
    except (ValueError, TypeError, AttributeError):
        raise Refusal("run_id")
    require(str(run) == value["runID"], "canonical_run_id_required")
    require(value.get("platform") in ("macOS", "iOS"), "physical_apple_platform_required")
    require(isinstance(value.get("expectedTeamID"), str)
            and re.fullmatch(r"[A-Z0-9]{10}", value["expectedTeamID"]), "explicit_existing_team_required")
    require(isinstance(value.get("accessGroup"), str)
            and re.fullmatch(r"[A-Za-z0-9._-]{1,180}", value["accessGroup"]), "explicit_access_group_required")
    hosts = value.get("hosts")
    require(isinstance(hosts, list) and len(hosts) in (3, 4), "exact_three_hosts_required")
    roles = [row.get("role") for row in hosts if isinstance(row, dict)]
    require(len(roles) == len(hosts) and len(set(roles)) == len(roles)
            and set(roles) == (set(ROLES) | ({"excludedReader"} if len(hosts) == 4 else set())),
            "distinct_host_roles_required")
    ids = []
    for row in hosts:
        require(isinstance(row.get("app"), str) and row["app"], "actual_app_path_required")
        require(isinstance(row.get("bundleID"), str)
                and re.fullmatch(r"[A-Za-z0-9._-]{1,256}", row["bundleID"]), "explicit_bundle_id_required")
        require(isinstance(row.get("sourceCommit"), str)
                and re.fullmatch(r"[0-9a-f]{40}", row["sourceCommit"]), "source_commit_required")
        ids.append(row["bundleID"])
    require(len(set(ids)) == len(ids), "distinct_actual_bundle_ids_required")
    return value

def signature_fields(data):
    result = {}
    for line in data.decode("utf-8", errors="strict").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            if key in ("Identifier", "TeamIdentifier", "CDHash", "Signature"):
                require(key not in result or result[key] == value, "ambiguous_signature_metadata")
                result[key] = value
    return result

def effective_groups(entitlements):
    keychain = nonempty_strings(entitlements.get("keychain-access-groups", []), "keychain_group_shape")
    app_groups = nonempty_strings(entitlements.get("com.apple.security.application-groups", []),
                                  "app_group_shape")
    application_id = entitlements.get("application-identifier",
                     entitlements.get("com.apple.application-identifier"))
    require(application_id is None or isinstance(application_id, str), "application_identifier_shape")
    # Apple includes registered App Groups directly in the keychain access list.
    # Never add or remove a Team ID prefix by assumption.
    return set(keychain + app_groups + ([application_id] if application_id else []))

def validate_observations(configuration, observations):
    expected = {row["role"]: row for row in configuration["hosts"]}
    require(len(observations) == len(expected)
            and {row["role"] for row in observations} == set(expected), "incomplete_signed_inventory")
    for row in observations:
        requested = expected[row["role"]]
        require(row.get("signatureVerified") is True, "signature_not_verified")
        require(row.get("bundleID") == requested["bundleID"]
                and row.get("codeSignIdentifier") == requested["bundleID"], "actual_bundle_id_mismatch")
        require(row.get("teamID") == configuration["expectedTeamID"], "actual_signing_team_mismatch")
        require(row.get("platform") == configuration["platform"], "actual_platform_mismatch")
        entitlements = row["entitlements"]
        signed_team = entitlements.get("com.apple.developer.team-identifier")
        require(signed_team is None or signed_team == row["teamID"], "signed_team_entitlement_mismatch")
        application_id = entitlements.get("application-identifier",
                         entitlements.get("com.apple.application-identifier"))
        require(application_id is None or application_id.endswith("." + row["bundleID"]),
                "signed_application_identifier_mismatch")
        groups = effective_groups(entitlements)
        require(not any("*" in group for group in groups), "unexpanded_signed_group_not_qualified")
        if row["role"] == "excludedReader":
            require(configuration["accessGroup"] not in groups, "excluded_reader_has_shared_group")
        else:
            require(configuration["accessGroup"] in groups, "shared_group_not_granted_to_host")

def run_readonly(argv, phase):
    try:
        result = subprocess.run(argv, capture_output=True, check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise Refusal(phase + "_unavailable")
    require(result.returncode == 0, phase + "_failed")
    return result

def decode_plist(data, phase):
    try:
        value = plistlib.loads(data)
    except (ValueError, plistlib.InvalidFileException, TypeError):
        raise Refusal(phase + "_malformed")
    require(isinstance(value, dict), phase + "_not_dictionary")
    return value

def profile_summary(app, expected_team):
    candidates = (app / "embedded.mobileprovision", app / "Contents" / "embedded.provisionprofile")
    existing = [path for path in candidates if path.is_file()]
    require(len(existing) <= 1, "ambiguous_embedded_profile")
    if not existing:
        return {"present": False}
    path = existing[0]
    raw_hash = file_digest(path)
    decoded = run_readonly(["/usr/bin/security", "cms", "-D", "-i", str(path)], "profile_decode")
    value = decode_plist(decoded.stdout, "profile")
    teams = nonempty_strings(value.get("TeamIdentifier", []), "profile_team_shape")
    require(expected_team in teams, "embedded_profile_team_mismatch")
    expires = value.get("ExpirationDate")
    require(isinstance(expires, datetime.datetime), "embedded_profile_expiry_missing")
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=datetime.timezone.utc)
    require(expires > datetime.datetime.now(datetime.timezone.utc), "embedded_profile_expired")
    require(file_digest(path) == raw_hash, "embedded_profile_changed_during_read")
    # Decode is recorded as decode, not an independent CMS trust decision.
    # Neither the full profile nor device lists/certificates are emitted.
    return {"present": True, "sha256": raw_hash, "uuid": value.get("UUID"),
            "teams": teams, "expiresUTC": expires.isoformat(), "observation": "decoded_only"}

def inspect_host(requested, configuration):
    app = Path(requested["app"]).expanduser().resolve(strict=True)
    require(app.is_dir() and app.suffix == ".app", "actual_app_bundle_required")
    info_paths = (app / "Contents" / "Info.plist", app / "Info.plist")
    candidates = [path for path in info_paths if path.is_file()]
    require(len(candidates) == 1, "unambiguous_bundle_info_required")
    info_path = candidates[0]
    raw_info = info_path.read_bytes()
    info = decode_plist(raw_info, "bundle_info")
    executable_name = info.get("CFBundleExecutable")
    require(isinstance(executable_name, str) and executable_name
            and Path(executable_name).name == executable_name, "bundle_executable_required")
    executable = ((app / "Contents" / "MacOS" / executable_name)
                  if info_path.parent.name == "Contents" else (app / executable_name)).resolve(strict=True)
    require(executable.is_file() and app in executable.parents, "executable_outside_bundle")
    executable_sha = file_digest(executable)
    platforms = nonempty_strings(info.get("CFBundleSupportedPlatforms", []), "bundle_platform_shape")
    expected_platform = "MacOSX" if configuration["platform"] == "macOS" else "iPhoneOS"
    require(platforms == [expected_platform], "actual_physical_platform_metadata_required")
    run_readonly(["/usr/bin/codesign", "--verify", "--strict", "--all-architectures", str(app)],
                 "codesign_verify")
    display = run_readonly(["/usr/bin/codesign", "--display", "--verbose=4", str(app)], "codesign_display")
    details_raw = display.stdout + display.stderr
    fields = signature_fields(details_raw)
    require(fields.get("Signature") != "adhoc"
            and re.fullmatch(r"[A-Z0-9]{10}", fields.get("TeamIdentifier", "")), "real_team_signature_required")
    ent = run_readonly(["/usr/bin/codesign", "--display", "--entitlements", ":-", str(app)],
                      "signed_entitlements")
    entitlements = decode_plist(ent.stdout, "signed_entitlements")
    allowed = ("keychain-access-groups", "com.apple.security.application-groups",
               "application-identifier", "com.apple.application-identifier",
               "com.apple.developer.team-identifier")
    selected = {key: entitlements[key] for key in allowed if key in entitlements}
    profile = profile_summary(app, configuration["expectedTeamID"])
    require(file_digest(executable) == executable_sha and info_path.read_bytes() == raw_info,
            "bundle_changed_during_preflight")
    # Verify once more after metadata collection. This does not replace the
    # actual host's launch-time check of its own executable bytes.
    run_readonly(["/usr/bin/codesign", "--verify", "--strict", "--all-architectures", str(app)],
                 "codesign_final_verify")
    return {"role": requested["role"], "bundleID": info.get("CFBundleIdentifier"),
            "codeSignIdentifier": fields.get("Identifier"), "teamID": fields.get("TeamIdentifier"),
            "platform": configuration["platform"], "bundlePath": str(app),
            "declaredSourceCommit": requested["sourceCommit"], "signatureVerified": True,
            "executableSHA256": executable_sha, "infoSHA256": digest(raw_info),
            "signedEntitlementsSHA256": digest(ent.stdout), "signatureDetailsSHA256": digest(details_raw),
            "cdHash": fields.get("CDHash"), "entitlements": selected, "profile": profile}

def write_fresh(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == data, "receipt_readback_mismatch")
    return digest(data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configuration", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    require(args.receipt.parent.is_dir() and not args.receipt.exists(), "fresh_receipt_path_required")
    result = {"schema": "pinkha-managed-identity-signed-host-preflight/1",
              "state": "REFUSED", "observations": [], "runtimeKeychainProbe": "NOT_RUN",
              "threeHostNativeRecovery": "NOT_RUN", "crossDeviceReplication": "NOT_RUN"}
    try:
        raw = args.configuration.read_bytes()
        require(len(raw) <= 32768, "configuration_too_large")
        configuration = validate_configuration(json.loads(raw))
        result.update(runID=configuration["runID"], inputSHA256=digest(raw),
                      accessGroup=configuration["accessGroup"], platform=configuration["platform"],
                      expectedTeamID=configuration["expectedTeamID"])
        require(sys.platform == "darwin", "apple_codesign_host_required")
        for requested in configuration["hosts"]:
            result["observations"].append(inspect_host(requested, configuration))
        validate_observations(configuration, result["observations"])
        result["state"] = "SIGNED_BUNDLES_ELIGIBLE"
    except Refusal as error:
        result["refusal"] = error.code
    except (OSError, ValueError, TypeError, KeyError):
        result["refusal"] = "input_or_platform_read_failed"
    result["recordedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt_sha = write_fresh(args.receipt, result)
    print(json.dumps({"state": result["state"], "receipt": str(args.receipt),
                      "sha256": receipt_sha, "runtimeKeychainProbe": "NOT_RUN"}))
    return 0 if result["state"] == "SIGNED_BUNDLES_ELIGIBLE" else 1

if __name__ == "__main__":
    raise SystemExit(main())
