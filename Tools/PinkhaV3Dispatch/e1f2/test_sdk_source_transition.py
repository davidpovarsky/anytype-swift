"""Portable rejection controls using preserved actual source-transition bytes.

The process/result dictionaries below are deliberately synthetic unit inputs.
They are never saved as producer receipts and establish no App/native outcome.
Run with --actual-input-root pointing to the preserved actual records and logs.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import types
import unittest

sys.dont_write_bytecode = True
import sdk_source_transition as transition

ACTUAL_ROOT = None
API = None
MAC_ROOT = Path("/Users/m1/builds/pinkha-shira-v3-49d39a71")
SOURCE = MAC_ROOT / "source"
BFT = MAC_ROOT / "bft-attempt14"


class ActualRecords:
    require = staticmethod(lambda value, message: None if value else
                           (_ for _ in ()).throw(ValueError(message)))
    sha = staticmethod(lambda value: hashlib.sha256(value).hexdigest())

    def __init__(self):
        self.records = {}
        for path in ACTUAL_ROOT.rglob("*"):
            if path.is_file():
                self.records[str(MAC_ROOT / path.relative_to(ACTUAL_ROOT))] = path.read_bytes()
        self.records[str(BFT / "sdk-qualification-binding.json")] = self.records[
            str(MAC_ROOT / "sdk58-qualification-e1f2.json")]
        self.records[str(BFT / "source-transition-binding.json")] = self.records[
            str(MAC_ROOT / "source-intake-bft14/RESULT.json")]
        self.paths = self.decode(self.records[str(MAC_ROOT / "source-intake-bft14/RESULT.json")])["changedPaths"]

    def raw(self, path):
        return self.records[str(path)]

    @staticmethod
    def decode(value):
        return API.decode(value)

    def pinned(self, row):
        self.require(set(row) == {"path", "bytes", "sha256"}, "Exact pin required")
        value = self.raw(row["path"])
        self.require(len(value) == row["bytes"] and self.sha(value) == row["sha256"], "Pin mismatch")
        return value

    def git(self, source, *args):
        self.require(source == SOURCE and args == (
            "diff", "--name-only", transition.ORIGINAL_APP, transition.APP), "Unexpected Git read")
        return ("\n".join(self.paths) + "\n").encode()


class SourceTransitionControls(unittest.TestCase):
    def setUp(self):
        self.api = ActualRecords()
        self.process = {"source": transition.APP,
                        "sdkQualificationBindingSHA256": transition.QUALIFICATION_SHA}
        self.terminal = {
            "source": transition.APP,
            "sourceTransitionBindingSHA256": transition.TRANSITION_SHA,
            "sourceTransitionReturnSHA256": transition.RETURN_SHA,
            "originalSDKQualificationSource": transition.ORIGINAL_APP,
            "originalSDKQualificationSHA256": transition.ORIGINAL_QUALIFICATION_SHA,
            "currentConsumerSDKQualificationSHA256": transition.QUALIFICATION_SHA,
            "SDKQualificationReusedForSource": transition.APP,
        }

    def testActualSDKTransitionRetainsOriginalSourceAndDoesNotClaimAppAcceptance(self):
        proof = transition.validate(self.api, SOURCE, BFT, self.process, self.terminal)
        self.assertEqual(proof["sourceAtOriginalInstaller"], transition.ORIGINAL_APP)
        self.assertFalse(proof["originalInstallerRerun"])
        self.assertEqual(proof["originalQualification"]["sha256"], transition.ORIGINAL_QUALIFICATION_SHA)
        self.assertIn("no App or UI acceptance", proof["scope"])

    def testHistoricalReceiptCannotSubstituteForCurrentConsumerQualification(self):
        target = str(BFT / "sdk-qualification-binding.json")
        old = self.api.records[str(MAC_ROOT / "sdk58-qualification-current.json")]
        for value in (old, old.replace(transition.ORIGINAL_APP.encode(), transition.APP.encode())):
            with self.subTest(relabelled=value != old):
                self.api.records[target] = value
                with self.assertRaises(ValueError):
                    transition.validate(self.api, SOURCE, BFT, self.process, self.terminal)

    def testMissingOrMismatchedProducerTransitionCannotBeSilentlyOmitted(self):
        for key in self.terminal:
            with self.subTest(key=key):
                bad = copy.deepcopy(self.terminal)
                bad.pop(key)
                with self.assertRaises(ValueError):
                    transition.validate(self.api, SOURCE, BFT, self.process, bad)
        bad_process = dict(self.process, sdkQualificationBindingSHA256=transition.ORIGINAL_QUALIFICATION_SHA)
        with self.assertRaises(ValueError):
            transition.validate(self.api, SOURCE, BFT, bad_process, self.terminal)

    def testCurrentGitDeltaCannotOmitOrAddAnInput(self):
        paths = list(self.api.paths)
        for current in (paths[:-1], [*paths, "Modules/Another/Package.swift"]):
            with self.subTest(paths=current):
                self.api.paths = current
                with self.assertRaises(ValueError):
                    transition.validate(self.api, SOURCE, BFT, self.process, self.terminal)


def main():
    global ACTUAL_ROOT, API
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actual-input-root", type=Path, required=True)
    parser.add_argument("--api", type=Path, required=True)
    args = parser.parse_args()
    ACTUAL_ROOT = args.actual_input_root
    raw = args.api.read_bytes()
    if hashlib.sha256(raw).hexdigest() != "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88":
        raise ValueError("Exact original current_ui decoder required")
    API = types.ModuleType("original_v3_decoder_control")
    API.__file__ = str(args.api)
    exec(compile(raw, str(args.api), "exec"), API.__dict__)
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(SourceTransitionControls))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
