"""Source-bound scheduling check; this never launches or qualifies native UI."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest


controller_path, original_import_root, ui_source_path = map(Path, sys.argv[1:4])
sys.path.insert(0, str(original_import_root))
spec = importlib.util.spec_from_file_location("original_authoring_controller_under_test", controller_path)
controller = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = controller
spec.loader.exec_module(controller)


class AuthoringSelectorAgreement(unittest.TestCase):
    def test_every_published_native_authoring_method_is_selected(self):
        source = ui_source_path.read_text(encoding="utf-8")
        declared = re.findall(r"^    func (test\w+)\(", source, flags=re.MULTILINE)
        self.assertIn("testReferenceRecognitionDisplaysOnlySelectionAndCancelsConsent", declared)
        self.assertEqual(len(declared), len(set(declared)))
        expected = ["PinkhaAuthoringAcceptanceUITests/" + method for method in declared]
        # The original controller explicitly limits these existing label-based
        # methods to English. This test does not widen that language admission.
        for device in ("iphone", "ipad"):
            with self.subTest(device=device):
                selection = controller.plan("authoring", device, "en")
                self.assertEqual(selection["methods"], expected)
                self.assertEqual(selection["expected_ui_executions"], len(declared))
                self.assertEqual(selection["preparation"], "SimulatorAcceptancePreparationTests/prepareRealUIFixture")
                self.assertEqual(selection["expected_preparation_executions"], 1)
                self.assertFalse(selection["full_matrix_accepted"])
                self.assertFalse(selection["release_accepted"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AuthoringSelectorAgreement)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps({"tests": result.testsRun, "failures": len(result.failures),
                      "errors": len(result.errors), "skipped": len(result.skipped),
                      "native_ui_executions": 0}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
