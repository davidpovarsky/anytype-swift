#!/usr/bin/env python3
"""Read existing local CMS with explicitly supplied, pinned V3 verifier bytes.

Invoked through the existing normal-m1 pinned SSH route. This program writes no
Mac file, signs nothing, and exports no CMS, certificate, key or environment.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import plistlib
import pwd
import resource
import subprocess
import sys
import types

sys.dont_write_bytecode = True
assert sys.version_info >= (3, 11)
assert pwd.getpwuid(os.getuid()).pw_name == "m1"
assert os.uname().nodename == "b9c3396a-d75c-4700-870e-9cb7387c97ae"
request = json.load(sys.stdin)
identity = request["profileVerifier"]
assert identity == {"kind": "associated-domains-scalar-wildcard-v1",
    "sha256": "63bbaa81f86fa5e67e16c552859b06fc1ecbbf46a7c9caafdebca3a9f90219b5",
    "originalContractsSHA256": "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"}
contracts = base64.b64decode(request["contractsSourceB64"], validate=True)
assert len(contracts) == 42225 and hashlib.sha256(contracts).hexdigest() == identity["sha256"]
K = types.ModuleType("selected_v3_profile_contracts_from_exact_stdin_bytes")
K.__file__ = "<exact-pinned-v3-release-contracts-stdin>"
exec(compile(contracts, K.__file__, "exec"), K.__dict__)
assert K.ORIGINAL_CONTRACTS_SHA256 == identity["originalContractsSHA256"]
assert K.PROFILE_VERIFIER_KIND == identity["kind"]
source = K.physical(request["sourceRoot"], directory=True)
original_path = source / "Tools/OwnerRelease/release_contracts.py"
original_before = K.file_ref(original_path, maximum=2*K.MIB)
assert original_before["sha256"] == identity["originalContractsSHA256"]
commands = []


def run(argv, name):
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0", PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(argv, capture_output=True, timeout=12, env=environment)
    commands.append({"name": name, "argv": argv, "exit": result.returncode,
        "stdout": {"bytes": len(result.stdout), "sha256": hashlib.sha256(result.stdout).hexdigest()},
        "stderr": {"bytes": len(result.stderr), "sha256": hashlib.sha256(result.stderr).hexdigest()}})
    return result


head = run(["/usr/bin/git", "-C", str(source), "rev-parse", "HEAD"], "source-head-before")
assert head.returncode == 0 and head.stdout.decode().strip() == request["source"]
owner = request["owner"]
assert set(owner["bundleIDs"]) == set(K.TARGETS)
observed = dt.datetime.now(dt.timezone.utc)
signing = run(["/usr/bin/security", "find-identity", "-v", "-p", "codesigning"], "existing-signing-identity")
profiles = {}
for target in K.TARGETS:
    expected = request["profiles"][target]
    cms = K.exact_ref(expected["installedCMS"], maximum=2*K.MIB)
    decoded = run(["/usr/bin/security", "cms", "-D", "-i", cms["path"]], "decode-existing-" + target)
    assert decoded.returncode == 0
    profile = plistlib.loads(decoded.stdout)
    row = {"source": request["source"], "profileVerifier": identity,
        "installedCMS": cms, "decodedPlistSHA256": hashlib.sha256(decoded.stdout).hexdigest(),
        "decoderExit": decoded.returncode, "actualEntitlements": profile["Entitlements"],
        "certificateSHA1": [hashlib.sha1(value).hexdigest().upper() for value in profile["DeveloperCertificates"]]}
    required = K.required_entitlements(owner, target)
    row["required"] = required
    row["deniedRequiredKeys"] = [key for key, value in required.items()
        if key not in profile["Entitlements"] or not K.permits_entitlement(key, profile["Entitlements"][key], value)]
    try:
        row["profileCheck"] = K.profile_check(profile, expected, owner, target, now=observed)
        row["status"] = "PASS_V3_PROFILE_CHECK"
    except ValueError as error:
        row["status"] = "FAIL_V3_PROFILE_CHECK"
        row["error"] = type(error).__name__ + ": " + str(error)
    assert K.exact_ref(cms, maximum=2*K.MIB) == cms
    profiles[target] = row
after = run(["/usr/bin/git", "-C", str(source), "rev-parse", "HEAD"], "source-head-after")
assert after.returncode == 0 and after.stdout == head.stdout
assert K.file_ref(original_path, maximum=2*K.MIB) == original_before
identity_present = signing.returncode == 0 and K.CERTIFICATE.encode() in signing.stdout
print(json.dumps({"schema": "pinkha-v3-current-apple-profile-qualification-v2",
    "observedAt": observed.isoformat(), "source": request["source"],
    "executionKind": "existing-pinned-SSH-normal-m1", "githubRunID": None,
    "profileVerifier": identity, "owner": owner, "profiles": profiles,
    "passed": identity_present and all(row["status"] == "PASS_V3_PROFILE_CHECK" for row in profiles.values()),
    "sourceFilesChanged": False, "profileMutation": False,
    "identityExit": signing.returncode, "expectedIdentityPresent": identity_present,
    "producerSHA256": request["producerSHA256"], "readOnly": True,
    "originalContracts": original_before,
    "verifierSourceDelivery": "exact source bytes over existing pinned SSH stdin",
    "commands": commands, "maximumRSSBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
    ensure_ascii=False, indent=2) + "\n")
