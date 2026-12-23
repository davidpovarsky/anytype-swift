import hashlib
import json
from pathlib import Path
import plistlib
import tempfile
import unittest

from application_source import SEALED_MANIFESTS, restore_sealed_manifests

NAME = "Artifacts/Sample.xcframework/.artifact-manifest.json"


class SealedArtifactManifestTests(unittest.TestCase):
    """Without these files Xcode stops: "The signature ... cannot be verified"."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / NAME
        self.source = self.root / "manifests.json"

    def prepare(self, sealed: bytes | None, text: str):
        signature = self.path.parent / "_CodeSignature"
        signature.mkdir(parents=True)
        files = {} if sealed is None else {self.path.name: {"hash2": hashlib.sha256(sealed).digest()}}
        (signature / "CodeResources").write_bytes(plistlib.dumps({"files2": files}))
        self.source.write_text(json.dumps({NAME: text}))

    def test_missing_manifest_is_restored_when_the_signature_matches(self):
        self.prepare(b"original\n", "original\n")
        self.assertEqual(restore_sealed_manifests(self.root, self.source), [NAME])
        self.assertEqual(self.path.read_bytes(), b"original\n")
        self.assertEqual(restore_sealed_manifests(self.root, self.source), [])

    def test_bytes_that_differ_from_the_signature_are_never_written(self):
        self.prepare(b"original\n", "changed\n")
        with self.assertRaises(ValueError):
            restore_sealed_manifests(self.root, self.source)
        self.assertFalse(self.path.exists())

    def test_unsealed_or_edited_manifest_is_refused(self):
        self.prepare(None, "original\n")
        with self.assertRaises(ValueError):
            restore_sealed_manifests(self.root, self.source)
        self.path.write_bytes(b"edited\n")
        with self.assertRaises(ValueError):
            restore_sealed_manifests(self.root, self.source)

    def test_newer_archive_with_its_own_manifest_is_left_alone(self):
        self.prepare(b"newer\n", "older\n")
        self.path.write_bytes(b"newer\n")
        self.assertEqual(restore_sealed_manifests(self.root, self.source), [])
        self.assertEqual(self.path.read_bytes(), b"newer\n")

    def test_recorded_names_are_manifests(self):
        names = json.loads(SEALED_MANIFESTS.read_text())
        self.assertEqual(len(names), 10)
        self.assertTrue(all(n.endswith(".xcframework/.artifact-manifest.json") for n in names))


if __name__ == "__main__":
    unittest.main()
