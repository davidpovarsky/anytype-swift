"""New source-boundary checks for the current original Mini8 family admission.

No App, companion, compiler, simulator, network or accepted runtime method runs.
The three original producer controls are whole primary inputs, not fabricated
product receipts. Root supplies their exact staged bytes from validation-plan.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
INPUTS = HERE / "tests" / "inputs"


def whole(name, expected_bytes, expected_sha):
    body = (INPUTS / name).read_bytes()
    if len(body) != expected_bytes or hashlib.sha256(body).hexdigest() != expected_sha:
        raise AssertionError("Whole original source fixture differs: " + name)
    return body


class SourceCustody:
    def __init__(self, bodies):
        self.bodies = bodies

    def read(self, ref, maximum=16 * 1024**2):
        body = self.bodies[ref["fixtureName"]]
        if len(body) > maximum:
            raise AssertionError("Original source fixture exceeds its bound")
        return body

    def local(self, ref):
        return INPUTS / ref["fixtureName"]


class CurrentMini8FamilySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = HERE / "current_mounted_admission.py"
        body = source.read_bytes()
        if len(body) != 70508 or hashlib.sha256(body).hexdigest() != "9d0b284f22f20157c4348387994f276daab0d4960c03adb500f542960219c9d2":
            raise AssertionError("Selected exact consumer source differs")
        module = importlib.util.module_from_spec(importlib.util.spec_from_file_location("mini8_family_subject", source))
        exec(compile(body, str(source), "exec"), module.__dict__)
        cls.subject = module
        cls.bodies = {
            "approved-b6d1.json": whole("approved-b6d1.json", 1473281, "b1dc5236ad9c81bb522ab889a462c58beb2fac57487b97cf7c342a1dbbc8c6e9"),
            "executed-c12d.json": whole("executed-c12d.json", 1473280, "15b65b5a2394a6f871121c3e5d87b278bc5369e83793eb65fb404e3c2ee71719"),
            "helper-b2dae.py": whole("helper-b2dae.py", 73198, "b03c6279122efe2ea31968dbee4e84f446a0b3c967b10a99f201b3e0f79f2386"),
        }
        cls.spec = json.loads(cls.bodies["approved-b6d1.json"])

    def inputs(self):
        previous = self.spec["preparationEvidenceReuse"]["fixtureFamilyCorrection"]["source"]
        current = copy.deepcopy(previous)
        current.update(commit="4f1be30b4ee52e1d7836eea87464cf082382a4bf",
                       tree="f687db1e43d11a1fcdbff7a527b7c4ee0e8f30cf",
                       parent=previous["commit"], familyPredecessor=copy.deepcopy(previous))
        cfg = {
            "source": {"commit": current["commit"], "tree": current["tree"]},
            "approvedCompositionSpecification": {"fixtureName": "approved-b6d1.json"},
            "executedCompositionSpecification": {
                "fixtureName": "executed-c12d.json", "sourceCommit": current["commit"]},
            "preparationSourceHelper": {"fixtureName": "helper-b2dae.py"},
        }
        return SourceCustody(dict(self.bodies)), cfg, {"source": current}

    def test_exact_family_join_preserves_original_failures_without_product_claim(self):
        custody, cfg, binding = self.inputs()
        approved, join, fixture, history, executed = self.subject.companion_repository_selection(custody, cfg, binding)
        self.assertEqual(approved, self.spec)
        self.assertEqual((join["files"], join["unchangedRepositoryRows"], join["changedRepositoryRows"]), (1025, 1024, 1))
        self.assertFalse(join["full1025EqualityClaimed"])
        self.assertEqual(fixture["before"]["gitBlob"], "452f09f4218ca93ac9ae171ff63a94fb7506f56b")
        self.assertEqual(join["previousSelected"]["gitBlob"], "e9f4db13c30d165bd6d7dfe37e7ff4594586d9ff")
        self.assertEqual(fixture["after"]["gitBlob"], "7f0dfe0752bd86acb5286c75bcfd3df2cb2e2b06")
        self.assertEqual(join["compiledFamily"], "systemLarge")
        self.assertEqual((history["lifetimePasses"], history["lifetimeFailures"]), (0, 5))
        family = history["familyPredecessor"]
        self.assertEqual((family["actualOutcomes"]["methodsPassed"], family["actualOutcomes"]["methodsFailed"]), (1, 4))
        self.assertFalse(family["queuedPassReused"])
        self.assertFalse(family["currentAcceptanceDerivedFromHistoricalFailure"])
        self.assertFalse(family["actualOutcomes"]["companionBuilt"])
        self.assertEqual(executed["gitBlob"], "c12d720103449bb5335e746a6f1a2f8029bd8c03")

    def test_historical_aa992_cannot_be_relabelled_current_family(self):
        custody, cfg, binding = self.inputs()
        binding["source"] = copy.deepcopy(self.spec["preparationEvidenceReuse"]["fixtureFamilyCorrection"]["source"])
        with self.assertRaises(ValueError):
            self.subject.companion_repository_selection(custody, cfg, binding)

    def test_wrong_immediate_parent_refuses_current_source(self):
        custody, cfg, binding = self.inputs()
        binding["source"]["parent"] = "63bc8aa918cae7bf3ec0b6d2e6a868564afe39e5"
        with self.assertRaises(ValueError):
            self.subject.companion_repository_selection(custody, cfg, binding)

    def test_executed_spec_requires_exact_one_boolean_successor(self):
        custody, cfg, binding = self.inputs()
        custody.bodies["executed-c12d.json"] = custody.bodies["approved-b6d1.json"]
        with self.assertRaises(ValueError):
            self.subject.companion_repository_selection(custody, cfg, binding)

    def test_changed_producer_helper_is_not_imported(self):
        custody, cfg, binding = self.inputs()
        custody.bodies["helper-b2dae.py"] += b"\nraise RuntimeError('must not execute changed helper')\n"
        with self.assertRaises(ValueError):
            self.subject.companion_repository_selection(custody, cfg, binding)


if __name__ == "__main__":
    unittest.main()
