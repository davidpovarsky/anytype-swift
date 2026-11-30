"""Five new offline receipt-boundary cases; synthetic records, no product credit.

These tests never start an app, simulator, native service, network or compiler.
They exercise only the new reader on a separately owned temporary namespace.
Actual XCTest/Bridge/native acceptance remains a different, unexecuted route.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import unittest
import uuid

import current_file_isolation_results as subject


class CurrentFileIsolationResultBoundaries(unittest.TestCase):
    def setUp(self):
        base = Path(os.environ["PINKHA_FILE_ISOLATION_TEST_ROOT"])
        self.assertTrue(base.is_absolute() and base.is_dir() and base.resolve() == base)
        self.root = base / ("file-boundary-" + uuid.uuid4().hex)
        self.root.mkdir()
        self.bridge = self.root / "bridge"
        self.data = self.root / "source"
        self.evidence = self.root / "evidence"
        for path in (self.bridge / "requests", self.bridge / "attachments", self.data, self.evidence):
            path.mkdir(parents=True)
        self.fixture = {"sourceSHA": "1" * 40, "runID": "unit-only-not-runtime"}
        self.bundle = "io.anytype.app"
        self.ids = [str(uuid.UUID(int=index + 1)) for index in range(8)]
        self.files = [b"First unit-only original file\n", "Second unit-only file שלום\n".encode()]
        self.hashes = [hashlib.sha256(value).hexdigest() for value in self.files]
        self.attachments = [str(uuid.UUID(int=101 + index)) for index in range(2)]
        for name, data in zip(self.attachments, self.files):
            (self.bridge / "attachments" / name).write_bytes(data)
        self.contents = [{"kind": "file", "attachmentID": name, "name": "document.txt"}
                         for name in self.attachments]
        self.records = {}
        for index, identifier in enumerate(self.ids):
            foreign = index in (2, 3)
            metadata = {"pinkha.engine": "any", "anytype.accountID": "B" if foreign else "A",
                "anytype.spaceID": "B-space" if foreign else "A-space",
                "anytype.blocks": '[{"id":"original","text":"unchanged"}]',
                "anytype.nativeVersion": "version-B" if foreign else "version-A"}
            inputs = [] if index in (0, 2, 3) else [self.contents[0 if index == 1 else (index - 4) % 2]]
            request = {"id": identifier, "appID": subject.APP_ID, "operation": "insert",
                "source": {"appID": self.bundle, "documentID": "B-document" if foreign else "A-document",
                           "documentText": "unit-only unchanged text", "metadata": metadata}, "inputs": inputs}
            result = {"requestID": identifier, "status": "success" if index < 2 else "cancelled",
                      "operation": "insert", "items": [self.contents[index]] if index < 2 else []}
            self.records[identifier] = {"request": request, "result": result, "acknowledged": True}
        self.receipts = []
        for index in range(2):
            request = self.records[self.ids[index]]["request"]
            journal = {"plan": {"completed": True, "requestID": request["id"], "insertedBlocks": {}},
                "nativeStoreID": "unit-only-store",
                "files": {"miniapps-result-0": {"fileID": "native-" + str(index), "bytes": len(self.files[index]),
                    "sha256": self.hashes[index], "name": "document.txt"}}}
            data = self.encode(journal)
            path = subject.journal_path(self.data, request, self.bundle)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            self.receipts.append({"wholeOriginalJSON": data.decode(), "sha256": self.digest(data)})
        pending = copy.deepcopy(self.records[self.ids[1]])
        pending["acknowledged"] = False
        pending_raw = self.encode(pending)
        self.report = {"status": "REAL_ANY_FILE_WORKSHOP_UI_PASS", **self.fixture,
            "manualOriginalAccountAndSpaceReopen": True, "actualColdCompanionReturn": True,
            "replayedCallbacks": 2, "syntheticRequests": 0, "syntheticResults": 0,
            "directNativeTestMutations": 0, "warmRequestID": self.ids[0], "coldRequestID": self.ids[1],
            "foreignReadRequestIDs": self.ids[2:4], "cancelledRequests": self.ids[4:],
            "firstSHA256": self.hashes[0], "secondSHA256": self.hashes[1],
            "nativeReceipts": self.receipts, "nativeFileIDs": ["native-0", "native-1"],
            "foreignPending": {"recordJSON": pending_raw.decode(), "recordSHA256": self.digest(pending_raw),
                "selectedAccountID": "B", "observedAt": 1.0},
            "unitFixtureOnly": True}

    def tearDown(self):
        shutil.rmtree(self.root)

    @staticmethod
    def encode(value):
        return (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode()

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def read(self, path, maximum):
        path = Path(path)
        self.assertTrue(path.is_file() and not path.is_symlink() and path.resolve() == path)
        data = path.read_bytes()
        self.assertLessEqual(len(data), maximum)
        return data

    def write(self, path, data):
        path = Path(path)
        self.assertTrue(path.is_relative_to(self.root))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
        return {"path": str(path), "bytes": len(data), "sha256": self.digest(data)}

    def verify(self):
        for identifier, row in self.records.items():
            (self.bridge / "requests" / (identifier + ".json")).write_bytes(self.encode(row))
        (self.bridge / "miniapps-any-file-workshop-report.json").write_bytes(self.encode(self.report))
        return subject.verify_any_files({"bridge": str(self.bridge)}, self.data, self.fixture, self.bundle,
            self.evidence, self.read, self.write, lambda path, row: self.write(path, self.encode(row)))

    def testWholeOriginalsAreRetainedWithoutNativeOperations(self):
        result = self.verify()
        self.assertEqual(result["actualFileSaves"], 2)
        self.assertEqual(result["actualOwnerFileReadAndCancels"], 4)
        self.assertEqual(result["actualForeignAccountReadAndCancels"], 2)
        self.assertEqual(result["nativeHTTPReadsPerformedByThisVerifier"], 0)
        self.assertFalse(result["sourceOrBridgeMutationPerformedByThisVerifier"])
        for reference in result["originals"].values():
            retained = reference["retained"]
            data = Path(retained["path"]).read_bytes()
            self.assertEqual((len(data), self.digest(data)), (retained["bytes"], retained["sha256"]))
            if "originalPath" in reference:
                self.assertEqual(data, Path(reference["originalPath"]).read_bytes())

    def testForeignAccountAcknowledgementIsRefused(self):
        pending = json.loads(self.report["foreignPending"]["recordJSON"])
        pending["acknowledged"] = True
        raw = self.encode(pending)
        self.report["foreignPending"].update(recordJSON=raw.decode(), recordSHA256=self.digest(raw))
        with self.assertRaisesRegex(ValueError, "foreign account consumed"):
            self.verify()

    def testChangedNativeReceiptBytesAreRefused(self):
        path = subject.journal_path(self.data, self.records[self.ids[0]]["request"], self.bundle)
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "on-disk native receipt differs"):
            self.verify()

    def testCancelledReadCannotCreateANativeMutationJournal(self):
        path = subject.journal_path(self.data, self.records[self.ids[4]]["request"], self.bundle)
        path.write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "cancelled file read created"):
            self.verify()

    def testChangedForeignNativeVersionIsRefused(self):
        self.records[self.ids[3]]["request"]["source"]["metadata"]["anytype.nativeVersion"] = "changed"
        with self.assertRaisesRegex(ValueError, "Foreign native text/blocks/version changed"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
