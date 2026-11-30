"""Run five new pure Application input boundaries, once, without Darwin APIs."""
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import platform
import resource
import signal
import sys
import time
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "actual-pure-boundaries1"
OUTPUT.mkdir()
INPUTS = [ROOT / "after/application_inputs.py", ROOT / "after/build_application.py",
          ROOT / "after/application_installer_owner.py", ROOT / "after/application_descendants.py",
          ROOT / "after/application-inputs.json", ROOT / "before/current-main56-inputs.json",
          ROOT / "before/main56-original-seed.json", ROOT / "before/application-source.json",
          ROOT / "test_application_inputs.py", Path(__file__).resolve()]

def identity(path):
    b = path.read_bytes()
    st = path.stat()
    return {"path":str(path.relative_to(ROOT)), "bytes":len(b), "sha256":hashlib.sha256(b).hexdigest(),
            "gitBlob":hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest(),
            "metadata":{k:getattr(st,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}}

before = [identity(p) for p in INPUTS]
started = time.monotonic()
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_AS, (256*1024**2, 256*1024**2))
def timeout(sig, frame): raise TimeoutError("15-second pure test wall limit")
signal.signal(signal.SIGALRM, timeout)
signal.alarm(15)
parsed = []
for name in ("application_inputs.py", "build_application.py", "application_installer_owner.py", "application_descendants.py"):
    path = ROOT / "after" / name
    nodes = ast.parse(path.read_bytes(), filename=str(path))
    parsed.append({"name":name,"nodes":sum(1 for _ in ast.walk(nodes))})
spec = importlib.util.spec_from_file_location("new_application_boundaries", ROOT / "test_application_inputs.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
names = ["test_authored_seed_preserves_whole_original_nonpin_metadata",
         "test_complete_graph_rejects_extra_missing_duplicate_and_changed_remote",
         "test_whole_inventory_rejects_resource_mode_link_and_membership_drift",
         "test_inactive_inputs_stop_before_owner_import_or_filesystem_creation",
         "test_legacy_product_and_packages_marker_are_not_application_acceptance"]
suite = unittest.TestSuite(module.ApplicationInputBoundaries(name) for name in names)
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
signal.alarm(0)
after = [identity(p) for p in INPUTS]
assert before == after, "Exact test/source inputs changed"
body = log.getvalue().encode()
(OUTPUT / "original.log").write_bytes(body)
receipt = {"schema":"pinkha-application-input-boundaries-actual-v1", "status":"PASS" if result.wasSuccessful() else "FAIL",
    "selectors":names,"testsExecuted":result.testsRun,"errors":len(result.errors),"failures":len(result.failures),
    "elapsedSeconds":time.monotonic()-started,"python":sys.version,"platform":platform.platform(),
    "limits":{"wallSeconds":15,"cpuSeconds":10,"addressSpaceBytes":256*1024**2},
    "AST":parsed,"inputsBefore":before,"inputsAfter":after,
    "originalLog":{"path":"original.log","bytes":len(body),"sha256":hashlib.sha256(body).hexdigest()},
    "scope":"Five new pure source-admission predicates on local Linux; original Main56 is only an immutable test vector. No current Application dependency table is qualified.",
    "installerInvocations":0,"resolverInvocations":0,"DarwinAPIInvocations":0,"nativeOrAppBuilds":0,
    "runtimeAcceptance":False,"existingTestsReplayed":0}
(OUTPUT / "receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(body.decode(),end="")
print(json.dumps({k:receipt[k] for k in ("status","testsExecuted","elapsedSeconds","errors","failures","runtimeAcceptance")},sort_keys=True))
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 5 else 1)
