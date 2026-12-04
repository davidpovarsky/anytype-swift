import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest

controller_path, ui_source_path = map(Path, sys.argv[1:3])
sys.path.insert(0, str(controller_path.parent))
sys.path.insert(0, str(controller_path.parent.parent / "PinkhaNativeDerived"))
spec = importlib.util.spec_from_file_location("actual_authoring_controller", controller_path)
controller = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = controller
spec.loader.exec_module(controller)

class AuthoringStartupLaneAgreement(unittest.TestCase):
    def test_original_ui_startup_accepts_exact_dispatched_lane(self):
        declarations = re.findall(r"allowedLanes:\s*(\[[^\]]*\])", ui_source_path.read_text())
        self.assertEqual(len(declarations), 1, "Exactly one original startup admission is expected")
        accepted_lanes = json.loads(declarations[0])
        for device in ("iphone", "ipad"):
            dispatched = controller.plan("authoring", device, "en")
            self.assertEqual(accepted_lanes, [dispatched["lane"]],
                             "Original UI startup and actual controller must agree on exactly one lane")
            self.assertEqual(dispatched["expected_preparation_executions"], 1)
            self.assertEqual(dispatched["expected_ui_executions"], 5)
            self.assertFalse(dispatched["release_accepted"])
            self.assertFalse(dispatched["full_matrix_accepted"])

result = unittest.TextTestRunner(verbosity=2).run(
    unittest.defaultTestLoader.loadTestsFromTestCase(AuthoringStartupLaneAgreement))
print(json.dumps({"scope": "Controller/UI source contract only; no App, preparation or native UI execution",
                  "tests": result.testsRun, "failures": len(result.failures),
                  "errors": len(result.errors), "skipped": len(result.skipped)}))
sys.exit(0 if result.wasSuccessful() else 1)
