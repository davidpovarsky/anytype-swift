#!/usr/bin/env python3
"""Exercise the exact reviewed authentication function against owned filesystem fixtures."""
import ast, configparser, hashlib, io, json, os, shutil, signal, stat, sys, tempfile, time, unittest
from pathlib import Path
ROOT = Path(__file__).parent
BEFORE = (ROOT / "driver.before.py").read_bytes()
AFTER = (ROOT / "scriptwidget_lifetime_diagnostic.py").read_bytes()
assert len(BEFORE) == 38923 and hashlib.sha256(BEFORE).hexdigest() == "eb053469546838ba861238b21d904fb75245fbeb16533d51b748b1c1b380de34"
assert len(AFTER) == 43135 and hashlib.sha256(AFTER).hexdigest() == "69adc8e5cfc534df1f083ab0a47f53c041c03e13026b4b124c2dc46ac7f72408"
start = time.monotonic()
signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("30-second pure boundary test deadline")))
signal.alarm(30)
assert shutil.disk_usage(ROOT).free >= 512 * 1024**2
required = {"require", "digest", "blob", "metadata", "whole", "put", "json_put", "authenticated_checkout_origin"}
parsed = ast.parse(AFTER)
selected = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name in required]
assert {node.name for node in selected} == required
namespace = {"configparser": configparser, "hashlib": hashlib, "json": json, "os": os, "stat": stat, "Path": Path}
exec(compile(ast.Module(body=selected, type_ignores=[]), "exact-reviewed-authentication-functions", "exec"), namespace)
pin = {"identity": "package", "state": {"revision": "a" * 40}, "location": "https://github.com/example/package.git"}
class OriginChainBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="origin-boundary-", dir=ROOT)
        self.root = Path(self.temp.name)
        self.platform = self.root / "platform"
        self.checkout = self.platform / ".build/checkouts/package"
        self.mirror = self.platform / ".build/repositories/package-original"
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        (self.checkout / ".git/objects/info").mkdir(parents=True)
        (self.mirror / "objects").mkdir(parents=True)
        self.set_checkout_origin(str(self.mirror))
        (self.mirror / "config").write_text('[core]\n bare = true\n[remote "origin"]\n url = ' + pin["location"] + '\n')
        (self.checkout / ".git/objects/info/alternates").write_text(str(self.mirror / "objects") + "\n")
        namespace.update(PLATFORM=self.platform, EVIDENCE=self.evidence, RECEIPT={})
    def tearDown(self):
        self.temp.cleanup()
    def set_checkout_origin(self, origin):
        (self.checkout / ".git/config").write_text('[core]\n bare = false\n[remote "origin"]\n url = ' + origin + '\n')
    def evaluate(self):
        return namespace["authenticated_checkout_origin"](self.checkout, pin, 1)
    def observed(self):
        return json.loads((self.evidence / "checkout-01-origin.original.json").read_text())
    def rejects(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.evaluate()
        self.assertEqual(self.observed()["status"], "FAIL")
        self.assertEqual(len(namespace["RECEIPT"]["checkoutOriginObservations"]), 1)
    def test_direct_exact_remote_is_accepted(self):
        self.set_checkout_origin(pin["location"].removesuffix(".git"))
        self.evaluate()
        self.assertEqual(self.observed()["route"], "DIRECT_PINNED_REMOTE")
        self.assertEqual(self.observed()["status"], "PASS")
    def test_shared_exact_remote_and_object_chain_is_accepted(self):
        self.evaluate()
        value = self.observed()
        self.assertEqual(value["route"], "OWNED_SWIFTPM_SHARED_MIRROR")
        self.assertEqual(value["mirrorOrigin"], pin["location"])
        self.assertEqual(value["status"], "PASS")
        self.assertEqual(len(value["directories"]), 5)
    def test_absolute_outside_owned_repository_root_is_rejected(self):
        self.set_checkout_origin(str(self.root / "unrelated"))
        self.rejects()
    def test_other_network_remote_is_rejected(self):
        self.set_checkout_origin("https://github.com/example/other.git")
        self.rejects()
    def test_owned_mirror_with_wrong_upstream_is_rejected(self):
        (self.mirror / "config").write_text('[core]\n bare = true\n[remote "origin"]\n url = https://github.com/example/other.git\n')
        self.rejects()
    def test_shared_alternate_for_other_object_store_is_rejected(self):
        (self.checkout / ".git/objects/info/alternates").write_text(str(self.root / "other-objects") + "\n")
        self.rejects()
    def test_multiple_object_alternates_are_rejected(self):
        with (self.checkout / ".git/objects/info/alternates").open("a") as out:
            out.write(str(self.root / "other-objects") + "\n")
        self.rejects()
    def test_symlink_mirror_is_rejected(self):
        alias = self.mirror.with_name("package-symlink")
        alias.symlink_to(self.mirror, target_is_directory=True)
        self.set_checkout_origin(str(alias))
        self.rejects()
    def test_nonbare_mirror_is_rejected(self):
        (self.mirror / "config").write_text('[core]\n bare = false\n[remote "origin"]\n url = ' + pin["location"] + "\n")
        self.rejects()
    def test_configuration_include_cannot_override_origin(self):
        with (self.checkout / ".git/config").open("a") as out:
            out.write('[includeIf "gitdir:/tmp/"]\n path = /tmp/other-config\n')
        self.rejects()
original_nodes = {n.name: ast.get_source_segment(BEFORE.decode(), n) for n in ast.parse(BEFORE).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
after_nodes = {n.name: ast.get_source_segment(AFTER.decode(), n) for n in parsed.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
unchanged = [name for name, body in original_nodes.items() if body == after_nodes.get(name)]
assert len(original_nodes) == 21 and len(unchanged) == 20 and set(original_nodes)-set(unchanged) == {"authenticated_checkouts"}
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OriginChainBoundaryTests))
log_raw = log.getvalue().encode()
with (ROOT / "pure-tests.original.log").open("xb") as out: out.write(log_raw)
record = {"schema": "root-authenticated-swiftpm-origin-boundary-tests-v1", "status": "PASS" if result.wasSuccessful() else "FAIL",
          "testsRun": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
          "actualFunctionSourceSHA256": hashlib.sha256(AFTER).hexdigest(),
          "beforeSHA256": hashlib.sha256(BEFORE).hexdigest(), "unchangedOriginalDeclarations": unchanged,
          "allOtherOriginalDeclarationsExact": len(unchanged) == 20, "astParses": 2, "elapsedSeconds": time.monotonic()-start,
          "log": {"bytes": len(log_raw), "sha256": hashlib.sha256(log_raw).hexdigest()},
          "inputReadbackUnchanged": (ROOT/"driver.before.py").read_bytes()==BEFORE and (ROOT/"scriptwidget_lifetime_diagnostic.py").read_bytes()==AFTER,
          "processesSpawned": 0, "SwiftPMInvocations": 0, "compilerOrNativeRuntimeInvocations": 0,
          "scope": "Actual reviewed Python authentication function with owned temporary filesystem fixtures; not genuine macOS/SwiftPM or lifetime acceptance"}
with (ROOT / "pure-tests.receipt.json").open("x") as out: json.dump(record,out,indent=2);out.write("\n")
signal.alarm(0)
print(json.dumps(record))
sys.exit(0 if result.wasSuccessful() and record["inputReadbackUnchanged"] else 1)
