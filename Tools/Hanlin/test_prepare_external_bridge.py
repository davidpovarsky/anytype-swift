"""Read real Git objects and exercise staging against a partial installation fixture."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from application_source import git, physical_inventory
from prepare_external_bridge import BRIDGE, HOST, SOURCES, prepare

ROOT = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("PINKHA_HANLIN_ORIGINAL_SOURCE", ROOT.parent / "hanlin-ai"))
PICKER = Path("Packages/HanlinMiniAppsBridge/Sources/HanlinMiniAppsPicker/MiniAppPicker.swift")


@unittest.skipUnless(REPO.is_dir(), "Requires the original Hanlin repository")
class KtavimDerivedSDKTests(unittest.TestCase):
    def test_single_sdk_definition(self):
        from check_hanlin_graph import fixture, check, CORE, SUPPORT
        repo = REPO
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            base, target = root / "Dependencies/Hanlin", root / "Dependencies/Agents/Hanlin"
            fixture(repo, HOST, base)
            prepare(root, repo, {"revision": HOST, "inventory": physical_inventory(base, {})}, check=False)
            check(base, target)
            # An app may discover headers through either spelling of the original package.
            for path in (*base.rglob("*.modulemap"), base / SUPPORT / "HanlinNativeScriptCompatibility.m",
                         base / CORE / "HanlinBridgeOAuthClient.swift", base / "Package.swift"):
                self.assertTrue(path.samefile(target / path.relative_to(base)), path)
            changed = {p.name for p in (target / CORE).glob("*.swift") if not p.is_symlink()}
            self.assertEqual(changed, {"HanlinBridgeHTTPTransport.swift", "HanlinBridgeWire.swift",
                                       "HanlinExternalBridgeClient.swift", "HanlinExternalHostBridge.swift"})
            # Each bridge filename occurs exactly once in the only active source directory.
            self.assertEqual({p.name for p in (target / CORE).iterdir()}, {p.name for p in (base / CORE).iterdir()})
            duplicate = target / "duplicate.modulemap"
            duplicate.write_text("module NativeScriptEmbedder {}")
            with self.assertRaisesRegex(ValueError, "module NativeScriptEmbedder"):
                check(base, target)
            duplicate.unlink()
            extra = root / "extra"
            extra.mkdir()
            (extra / "Package.swift").write_text('        .target(name: "HanlinExternalBridge", dependencies: [])')
            with self.assertRaisesRegex(ValueError, "target HanlinExternalBridge"):
                check(base, target, extra)

    def test_project_and_original_sdk_share_both_revisions(self):
        contract = json.loads(Path(__file__).with_name("application-source.json").read_text())
        self.assertEqual(contract["revision"], HOST)
        sdk = git(REPO, "show", HOST + ":Package.swift").decode()
        lock = ROOT / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
        pins = {p["identity"]: p["state"]["revision"] for p in json.loads(lock.read_text())["pins"]}
        consumer = (ROOT / "Modules/PinkhaAnyHanlin/Package.swift").read_text()
        for dep in ("hanlin-streaming-markdown", "torahinspectorkit"):
            self.assertIn(pins[dep], sdk)
            self.assertIn(pins[dep], consumer)
        for path in ["Anytype.xcodeproj/project.pbxproj", "NativeApp/AnyNative.xcodeproj/project.pbxproj", "Modules/PinkhaAnyNative/Package.swift",
                     "Modules/PinkhaAnyUI/Package.swift", "Modules/PinkhaAnyHanlin/Package.swift"]:
            text = (ROOT / path).read_text()
            self.assertIn("Dependencies/Agents/Hanlin", text)
            self.assertNotIn("Dependencies/Hanlin", text)

    def test_preserves_original_host_and_rejects_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            base = root / "Dependencies/Hanlin"
            files = git(REPO, "ls-tree", "--name-only", HOST + ":" + str(SOURCES)).decode().splitlines()
            for path in [Path("Package.swift"), PICKER, *(SOURCES / name for name in files)]:
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_bytes(git(REPO, "show", f"{HOST}:{path}"))
            record = {"revision": HOST, "inventory": physical_inventory(base, {})}
            target = root / "Dependencies/Agents/Hanlin"
            prepare(root, REPO, record, check=False)
            prepare(root, REPO, record, check=True)
            self.assertIn("MiniAppPickerChrome", (target / PICKER).read_text())
            self.assertEqual((target / PICKER).read_bytes(), (base / PICKER).read_bytes())
            for name in files:
                path = SOURCES / name
                self.assertEqual((target / path).read_bytes(), git(REPO, "show", f"{BRIDGE}:{path}"))
            self.assertIn("HanlinAccountBridgeCredentials", (target / SOURCES / "HanlinBridgeHTTPTransport.swift").read_text())
            self.assertTrue((target / PICKER).samefile(base / PICKER))
            # Replace the alias itself. Writing through it would edit the installed host.
            picker = target / PICKER.parts[0] / PICKER.parts[1]
            self.assertTrue(picker.is_symlink())
            picker.unlink()
            picker.mkdir()
            with self.assertRaisesRegex(ValueError, "Unexpected changes"):
                prepare(root, REPO, record, check=True)
            self.assertEqual(physical_inventory(base, {}), record["inventory"])
            with self.assertRaisesRegex(ValueError, "Wrong host"):
                prepare(root, REPO, {"revision": BRIDGE}, check=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
