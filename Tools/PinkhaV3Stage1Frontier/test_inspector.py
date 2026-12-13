"""Portable controls for the added Inspector adapter, never native acceptance.

Synthetic dictionaries below exercise a new join predicate only. They are not
written as producer results, actual product admissions or application fixtures.
Original product/Swift tests and the previous eight controller tests stay whole.
"""
import builtins
import copy
import dis
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import types
import unittest

import frontier
import inspector


class InspectorAdapterControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = frontier.load_api(Path(os.environ["PINKHA_CURRENT_UI_API"]).resolve())
        cls.originals = Path(os.environ["PINKHA_STAGE1_ORIGINALS"]).resolve()
        cls.recovery = Path(os.environ["PINKHA_CURRENT49D_ORIGINALS"]).resolve()
        cls.scope = frontier.load_scope()
        cls.pins = {row["path"]: row for row in cls.scope["originalAPIs"]}

    @classmethod
    def read(cls, path):
        raw = (cls.originals / path).read_bytes()
        pin = cls.pins[path]
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (pin["bytes"], pin["sha256"]):
            raise ValueError("Original controller source changed")
        return raw

    def test_all_six_original_methods_and_original_preparation_remain_required(self):
        wave = frontier.original_wave(self.read)
        selected = [method for lane in inspector.LANES
                    for method in inspector.validate_lane(self.scope, lane, wave)["selectors"]]
        self.assertEqual(len(selected), 6)
        self.assertEqual(len(set(selected)), 6)
        self.assertEqual(frontier.load_scope(), self.scope)
        for lane in inspector.LANES:
            changed = frontier.original_wave(self.read)
            changed.LANES[lane]["methods"].pop()
            with self.subTest(lane=lane), self.assertRaises(ValueError):
                inspector.validate_lane(self.scope, lane, changed)
        changed = copy.deepcopy(self.scope)
        changed["routes"].pop(selected[0])
        with self.assertRaises(ValueError):
            inspector.select(changed, "inspector")
        with self.assertRaises(ValueError):
            frontier.select(self.scope, "inspector")  # Historical map stays closed.

    def test_raw_original_receipts_and_even_empty_logs_cannot_be_omitted_or_changed(self):
        actual, refs = inspector.read_original_slices(self.api, self.recovery)
        self.assertEqual(set(actual), {"device", "simulator"})
        self.assertEqual(len(refs), 7)
        self.assertEqual(actual["device"]["log"], b"")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(self.recovery / "originals", root / "originals")
            shutil.copyfile(self.recovery / "CANONICAL-READBACK.json", root / "CANONICAL-READBACK.json")
            target = root / "originals/native-device/receipt.original.json"
            original = target.read_bytes()
            target.write_bytes(original + b" ")
            with self.assertRaises(ValueError):
                inspector.read_original_slices(self.api, root)
            target.write_bytes(original)
            empty = root / "originals/native-simulator/bind.original.log"
            empty.unlink()
            with self.assertRaises(ValueError):
                inspector.read_original_slices(self.api, root)

    def test_join_rejects_failed_build_changed_source_and_wrong_compiled_heart(self):
        # Deliberately small in-memory unit records, not an actual source inventory.
        entries = [{"path": name, "size": inspector.SOURCE_PINS[name][0],
                    "sha256": inspector.SOURCE_PINS[name][1]} for name in
                   (inspector.RUNTIME, inspector.MANIFEST, inspector.BRIDGE)]
        before = {"schema": "pinkha-v3-tracked-source-inventory-v1", "source": frontier.APP,
                  "entries": entries, "count": 3, "bytes": sum(row["size"] for row in entries)}
        row = {name: {"sha256": digit * 64} for name, digit in
               (("process", "1"), ("result", "2"), ("sourceBefore", "3"), ("sourceAfter", "4"))}
        result = {"source": frontier.APP, "exit": 0, "stopReason": None,
                  "sourceInventoryMatched": True, "sourceInventoryBeforeSHA": "3" * 64,
                  "sourceInventoryAfterSHA": "4" * 64, "sourceInventoryFiles": 3}
        producer = {"processSHA256": "1" * 64, "resultSHA256": "2" * 64, "terminalCode": 0,
                    "source": {"commit": frontier.APP, "managedFiles": 3,
                               "entriesSHA256": self.api.sha(json.dumps(entries, sort_keys=True).encode())}}
        proof = json.loads((self.recovery / "CURRENT-SOURCE-RUNTIME-IDENTITY-356a.json").read_bytes())
        heart = {name + "/Lib.framework/Lib": {"bytes": proof["slices"][kind]["binaryBytes"],
                  "sha256": proof["slices"][kind]["binarySHA256"]}
                 for kind, name in (("device", "ios-arm64"), ("simulator", "ios-arm64-simulator"))}
        api = types.SimpleNamespace(require=self.api.require, sha=self.api.sha,
                                    pinned=lambda value: value, decode=lambda value: value)
        admission = {"builds": {"app": row}, "dependencies": {"heart": {"before": heart, "after": heart}}}
        inspector.validate_compiled_identity_inputs(api, admission, producer, before, before, result, proof)
        for mutation in ("failed-build", "changed-source", "wrong-heart", "duplicate-source"):
            a, p, b, e, r = copy.deepcopy((admission, producer, before, before, result))
            if mutation == "failed-build": r["exit"] = 65
            if mutation == "changed-source": e["entries"][-1]["sha256"] = "0" * 64
            if mutation == "wrong-heart": a["dependencies"]["heart"]["before"]["ios-arm64/Lib.framework/Lib"]["sha256"] = "0" * 64
            if mutation == "duplicate-source": b["entries"][0] = b["entries"][1]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                inspector.validate_compiled_identity_inputs(api, a, p, b, e, r, proof)

    def test_original_observer_declarations_have_their_full_global_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            api = types.SimpleNamespace(**vars(self.api))
            api.tracked_bytes = lambda source, commit, path: (self.originals / path).read_bytes()
            consumer = types.SimpleNamespace(root=root, source=root, helpers={"run_ui27": types.SimpleNamespace()})
            observations = inspector.original_observers(api, consumer, self.read)
            functions = [observations.prelaunch, observations.continuity,
                         observations.prelaunch.__globals__["_combined_runtime_source"]]
            functions += [value for value in vars(consumer.helpers["run_ui27"]).values()
                          if isinstance(value, types.FunctionType)]
            for function in functions:
                names = {instruction.argval for instruction in dis.get_instructions(function)
                         if instruction.opname == "LOAD_GLOBAL"}
                with self.subTest(function=function.__name__):
                    self.assertFalse(names - set(function.__globals__) - set(vars(builtins)))


if __name__ == "__main__":
    unittest.main()
