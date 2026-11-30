"""Focused source-only regressions for the current App input boundary.

These checks do not compile native/Swift products or confer application acceptance.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import stat
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


CURRENT = module(ROOT / "Tools/PinkhaHostedAcceptance/current_inputs.py", "current_app_inputs_under_test")
IDENTITY = module(ROOT / "Tools/PinkhaDualEngineRuntime/runtime_identity.py", "original_runtime_identity_under_test")
BUILDER = module(ROOT / "Tools/PinkhaHostedAcceptance/build_current.py", "current_app_caller_under_test")


class CurrentAppInputTests(unittest.TestCase):
    def test_original_identity_profile_follower_preserves_every_other_bridge_byte(self):
        helper = ROOT / "Tools/PinkhaDualEngineRuntime/runtime_identity.py"
        self.assertEqual(hashlib.sha256(helper.read_bytes()).hexdigest(), CURRENT.IDENTITY_SHA)
        current_manifest = (ROOT / CURRENT.MANIFEST_PATH).read_bytes()
        self.assertEqual(hashlib.sha256(current_manifest).hexdigest(), CURRENT.MANIFEST_SHA)
        original_manifest = (ROOT / "Tools/PinkhaDualEngineRuntime/source-permission-manifest.json").read_bytes()
        self.assertEqual(hashlib.sha256(original_manifest).hexdigest(),
                         "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07")
        selected = {"selection": "PRESERVE_CURRENT_WHOLE_BYTES"}
        expected = IDENTITY.identity(current_manifest, "2026-11-28")
        old_expected = IDENTITY.identity(original_manifest, "2026-11-28")
        actual = (ROOT / CURRENT.BRIDGE_PATH).read_bytes()
        before = IDENTITY.replacing_swift_profile(actual, old_expected)
        self.assertEqual(hashlib.sha256(before).hexdigest(), CURRENT.BRIDGE_BEFORE_SHA)
        after, followed = CURRENT.adopted_source_bytes(
            CURRENT.BRIDGE_PATH, selected, before, IDENTITY, expected)
        self.assertTrue(followed)
        self.assertEqual(after, actual)
        self.assertEqual(after, before.replace(old_expected["sourceManifestSHA256"].encode(),
                                              expected["sourceManifestSHA256"].encode(), 1))
        self.assertEqual(IDENTITY.replacing_swift_profile(after, old_expected), before)
        self.assertTrue(IDENTITY.qualify_consumer(after, expected)["profileComparedExactly"])
        with self.assertRaises(ValueError):
            CURRENT.adopted_source_bytes(CURRENT.BRIDGE_PATH, selected, before + b"\n", IDENTITY, expected)
        with self.assertRaises(ValueError):
            CURRENT.adopted_source_bytes(CURRENT.BRIDGE_PATH,
                {"selection": "GENUINE_ORIGINAL_GENERATOR"}, before, IDENTITY, expected)
        with self.assertRaises(ValueError):
            CURRENT.adopted_source_bytes(CURRENT.BRIDGE_PATH, selected, after, IDENTITY, expected)

    def test_original_member_mapping_refuses_aliases_and_escape(self):
        reader = object.__new__(CURRENT.OriginalArchive)
        reader.root = PurePosixPath("/original/pinkha-current-native-49d16088d173-123-1")
        def ref(path):
            return {"path": path, "bytes": 0, "sha256": hashlib.sha256(b"").hexdigest()}
        valid = str(reader.root / "phases/native-device/evidence/combined-gomobile-bind.log")
        self.assertEqual(reader.original_name(ref(valid)),
                         "phases/native-device/evidence/combined-gomobile-bind.log")
        for bad in (
            "/other/phases/native-device/evidence/combined-gomobile-bind.log",
            str(reader.root) + "/../receipt.json",
            str(reader.root) + "//receipt.json",
            "phases/native-device/evidence/combined-gomobile-bind.log",
            str(reader.root) + "\\receipt.json",
        ):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                reader.original_name(ref(bad))
        for bad in ("../receipt.json", "/receipt.json", "a//b", "a/./b", "a\\b", ""):
            with self.subTest(member=bad), self.assertRaises(ValueError):
                CURRENT.relative(bad)

    def test_whole_original_binding_accepts_real_empty_log_shape_and_refuses_drift(self):
        reference = {"path": "/original/combined-gomobile-bind.log", "bytes": 0,
                     "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}
        self.assertEqual(CURRENT.body_matches(b"", reference), b"")
        with self.assertRaises(ValueError):
            CURRENT.body_matches(b"\n", reference)
        with self.assertRaises(ValueError):
            CURRENT.body_matches(b"", dict(reference, bytes=1))
        with self.assertRaises(ValueError):
            CURRENT.body_matches(b"", dict(reference, sha256="0" * 64))


    def test_authored_main56_input_keeps_original_origin_and_rejects_unreviewed_graph(self):
        spec_raw = (ROOT / BUILDER.MAIN56_INPUT_PATH).read_bytes()
        self.assertEqual(hashlib.sha256(spec_raw).hexdigest(), BUILDER.MAIN56_INPUT_SHA)
        spec = json.loads(spec_raw)
        old = (ROOT / BUILDER.MAIN56_LOCK_PATH).read_bytes()
        self.assertEqual(hashlib.sha256(old).hexdigest(), spec["originalSeed"]["sha256"])
        authored = old
        for operation in spec["operations"]:
            before, after = operation["before"].encode(), operation["after"].encode()
            self.assertEqual(authored.count(before), 1)
            authored = authored.replace(before, after, 1)
        self.assertEqual(hashlib.sha256(authored).hexdigest(), spec["authoredInputSeed"]["sha256"])
        self.assertEqual(json.loads(authored)["originHash"], json.loads(old)["originHash"])
        before_rows = {row["identity"]: row for row in json.loads(old)["pins"]}
        after_rows = {row["identity"]: row for row in json.loads(authored)["pins"]}
        self.assertEqual(sorted(name for name in before_rows if before_rows[name] != after_rows[name]),
                         ["swift-asn1", "torahinspectorkit"])
        selected = BUILDER.MAIN56_INPUTS
        try:
            BUILDER.MAIN56_INPUTS = spec
            self.assertEqual(len(BUILDER.validate_main56(authored, approved=True)[1]), 56)
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(old, approved=True)
            drift = json.loads(authored)
            drift["pins"][0]["state"]["revision"] = "0" * 40
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(json.dumps(drift).encode(), approved=True)
            missing = json.loads(authored)
            missing["pins"].pop()
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(json.dumps(missing).encode(), approved=True)
            extra = json.loads(authored)
            extra["pins"].append(dict(extra["pins"][0], identity="unreviewed-dependency"))
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(json.dumps(extra).encode(), approved=True)
            duplicate = json.loads(authored)
            duplicate["pins"].append(dict(duplicate["pins"][0]))
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(json.dumps(duplicate).encode(), approved=True)
            remote = json.loads(authored)
            remote["pins"][0]["location"] = "https://example.invalid/other.git"
            with self.assertRaises(RuntimeError):
                BUILDER.validate_main56(json.dumps(remote).encode(), approved=True)
        finally:
            BUILDER.MAIN56_INPUTS = selected

    def test_nested_original_zip_preserves_bytes_and_refuses_symlink_or_case_alias(self):
        parent = os.environ.get("PINKHA_APP_INPUT_TEST_ROOT")
        self.assertTrue(parent and Path(parent).is_dir())
        previous_current = (CURRENT.API, CURRENT.SOURCE, CURRENT.EVIDENCE,
                            CURRENT.RETAINED_BYTES, CURRENT.INPUT_DEADLINE)
        previous_builder_deadline = BUILDER.DEADLINE
        try:
            with tempfile.TemporaryDirectory(prefix="original-zip-", dir=parent) as temporary:
                root = Path(temporary)
                evidence = root / "evidence"
                evidence.mkdir()
                BUILDER.DEADLINE = time.monotonic() + 30
                CURRENT.configure({
                    "SOURCE": ROOT, "ROOT": root, "EVIDENCE": evidence,
                    "FLOOR": BUILDER.FLOOR, "DEADLINE": BUILDER.DEADLINE,
                    "remaining": BUILDER.remaining, "physical": BUILDER.physical,
                    "sha": BUILDER.sha})
                payload = b"actual whole fixture payload\x00with unchanged bytes\n"
                path = root / "original.zip"
                def write_archive(entries):
                    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                        for name, mode, data in entries:
                            info = zipfile.ZipInfo(name)
                            info.create_system = 3
                            info.external_attr = mode << 16
                            archive.writestr(info, data)
                original_name = "pinkha-current-native-" + CURRENT.MANIFEST_SHA[:12] + "-123-1/"
                member = original_name + "phases/native-assemble/Lib.xcframework.zip"
                def origin():
                    raw = path.read_bytes()
                    return {"repository": "davidpovarsky/anytype-swift", "runId": "123", "runAttempt": "1",
                            "workflowSourceCommit": "1" * 40, "job": "fixture", "artifactId": 123,
                            "artifactName": "pinkha-current-heart-native-products-123-1",
                            "artifactBytes": len(raw), "artifactSHA256": hashlib.sha256(raw).hexdigest(),
                            "memberPrefix": original_name, "originalRunRoot": "/original/" + original_name[:-1]}
                write_archive([(member, stat.S_IFREG | 0o600, payload)])
                original_archive = path.read_bytes()
                original_origin = origin()
                nested = CURRENT.OriginalArchive("native-products", None, original_origin, embedded=original_archive)
                try:
                    self.assertEqual(nested.read("phases/native-assemble/Lib.xcframework.zip"), payload)
                    with self.assertRaises(ValueError):
                        CURRENT.OriginalArchive("native-products", None, original_origin, embedded=original_archive + b"drift")
                finally:
                    nested.zip.close()
                reader = CURRENT.OriginalArchive("native-products", path, original_origin)
                try:
                    reference = {"path": str(reader.root / "phases/native-assemble/Lib.xcframework.zip"),
                                 "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
                    target = reader.extract_one("phases/native-assemble/Lib.xcframework.zip", reference,
                                                evidence / "input-artifacts/Lib.xcframework.zip")
                    self.assertEqual(target.read_bytes(), payload)
                    self.assertEqual(path.read_bytes(), original_archive)
                    with self.assertRaises((ValueError, FileExistsError)):
                        reader.extract_one("phases/native-assemble/Lib.xcframework.zip", reference, target)
                finally:
                    reader.zip.close()
                write_archive([(member, stat.S_IFLNK | 0o777, b"../../outside")])
                with self.assertRaises(ValueError):
                    CURRENT.OriginalArchive("native-products", path, origin())
                write_archive([(member, stat.S_IFREG | 0o644, payload),
                               (member.replace("Lib.xcframework.zip", "lib.xcframework.zip"),
                                stat.S_IFREG | 0o644, payload)])
                with self.assertRaises(ValueError):
                    CURRENT.OriginalArchive("native-products", path, origin())
        finally:
            (CURRENT.API, CURRENT.SOURCE, CURRENT.EVIDENCE,
             CURRENT.RETAINED_BYTES, CURRENT.INPUT_DEADLINE) = previous_current
            BUILDER.DEADLINE = previous_builder_deadline



if __name__ == "__main__":
    unittest.main()
