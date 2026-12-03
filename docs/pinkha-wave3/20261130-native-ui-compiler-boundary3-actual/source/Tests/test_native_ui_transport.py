"""Three new offline producer-boundary checks; never a build/runtime suite."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))
import native_ui_build as B
import native_ui_context as N


class NativeUITransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owned = Path(os.environ["PINKHA_NATIVE_UI_TEST_ROOT"])
        cls.owned.mkdir(mode=0o700, parents=False, exist_ok=False)
        owner_path = Path(os.environ["PINKHA_NATIVE_UI_ORIGINAL_OWNER"])
        original = owner_path.read_bytes()
        if hashlib.sha256(original).hexdigest() != "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a":
            raise ValueError("Exact original73bb inventory source is required")
        spec = importlib.util.spec_from_file_location("native_ui_test_original73bb", owner_path)
        cls.owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.owner)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=self.owned)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def products(self):
        products = self.root / "products"
        products.mkdir(mode=0o755)
        (products / "Runner.app").mkdir(mode=0o755)
        (products / "Runner.app/Runner").write_bytes(b"offline-original-content\0\x01\x02")
        (products / "Runner.app/Runner").chmod(0o755)
        (products / "Runner.app/current").symlink_to("Runner")
        (products / "fixture.xctestrun").write_bytes(b"source-only-descriptor-fixture")
        (products / "fixture.xctestrun").chmod(0o644)
        return products

    def output(self):
        output = self.root / "native-ui"
        output.mkdir(mode=0o700)
        (output / "evidence").mkdir(mode=0o700)
        return output

    def test_one_family_archive_preserves_real_inventory_and_retained_headers(self):
        products, output = self.products(), self.output()
        before = self.owner.inventory(products)
        archive, proof_ref = B.pack_products(products, output, before, self.owner, lambda _: None)
        proof = json.loads(Path(proof_ref["path"]).read_bytes())
        self.assertEqual(Path(archive["path"]).read_bytes()[:2], b"\x1f\x8b")
        self.assertEqual(proof["productFamilyCount"], 1)
        self.assertEqual(proof["applicationProductFamiliesPacked"], 0)
        self.assertEqual(proof["prefix"], "native-ui/derived/Build/Products")
        self.assertEqual({row["name"] for row in proof["members"]},
                         {proof["prefix"], *(proof["prefix"] + "/" + name for name in before)})
        self.assertEqual(self.owner.inventory(products), before)
        copied_link = next(row for row in proof["members"] if row["name"].endswith("/current"))
        self.assertEqual((copied_link["kind"], copied_link["linkname"]), ("symlink", "Runner"))
        self.assertTrue(proof["wholeContentsVerified"])

    def test_new_archive_refuses_a_link_outside_its_exact_product_family(self):
        products, output = self.products(), self.output()
        before = self.owner.inventory(products)
        external = self.root / "outside"
        external.write_bytes(b"must-not-be-packaged")
        (products / "Runner.app/current").unlink()
        (products / "Runner.app/current").symlink_to("../../outside")
        before["Runner.app/current"]["target"] = "../../outside"
        with self.assertRaisesRegex(ValueError, "escaped"):
            B.pack_products(products, output, before, self.owner, lambda _: None)
        self.assertFalse((output / "evidence/product-archive-members.json").exists())
        self.assertEqual(external.read_bytes(), b"must-not-be-packaged")

    def test_new_allocation_envelope_keeps_complete_inputs_and_original_compiler_cap(self):
        artifacts = {role: {"download": {"bytes": size, "sha256": str(number)*64},
                           "members": [{"bytes": size*2}]}
                     for number, (role, size) in enumerate((("appEvidence", 200), ("appProducts", 300)), 1)}
        basis = {"originalPackedArtifacts": 500, "originalExpandedMembers": 1000,
                 "completeApplicationProducts": 4096, "sourceAndControlCap": N.GIB,
                 "receiptAndTransportCap": 64*N.MIB, "nativeUICompilerAndArchiveCap": 512*N.MIB}
        request = {"inputs": {"artifacts": artifacts},
            "resources": {"allocationBasis": basis, "maximumOwnedBytes": sum(basis.values()), "compilerGrowthBytes": 512*N.MIB},
            "allocationEvidence": {"artifactIdentities": {role: row["download"] for role, row in artifacts.items()},
                "completeProductCopies": 1, "retainedOwnedSimulatorCount": 0,
                "observedCompleteProductsAllocatedBytes": 4096, "productAllocationOriginal": {"fixture": True}}}
        self.assertEqual(N.allocation_envelope(request), sum(basis.values()))
        request["resources"]["allocationBasis"]["originalExpandedMembers"] = 999
        request["resources"]["maximumOwnedBytes"] -= 1
        with self.assertRaisesRegex(ValueError, "expanded"):
            N.allocation_envelope(request)
        request["resources"]["allocationBasis"]["originalExpandedMembers"] = 1000
        request["resources"]["allocationBasis"]["nativeUICompilerAndArchiveCap"] += 1
        request["resources"]["maximumOwnedBytes"] += 2
        with self.assertRaisesRegex(ValueError, "512MiB"):
            N.allocation_envelope(request)


if __name__ == "__main__":
    unittest.main()
