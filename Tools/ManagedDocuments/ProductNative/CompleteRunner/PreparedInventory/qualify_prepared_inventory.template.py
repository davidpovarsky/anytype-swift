#!/usr/bin/env python3
"""Root-only post-terminal template; no actual qualification is supplied in source."""
import base64
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT_QUALIFICATION_AUTHORIZED = None
ACTUAL_JOB = None
TERMINAL_BASE64 = None
TERMINAL_BYTES = None
TERMINAL_SHA256 = None
RESULT_BYTES = None
RESULT_SHA256 = None
OBSERVER_BYTES = 17589
OBSERVER_SHA256 = '4a97774af7547632c0800e6f90fb3844e4f9aa31ba7dafa21ae59a8ab7dbe984'
ADMISSION_BYTES = None
ADMISSION_SHA256 = None

assert ROOT_QUALIFICATION_AUTHORIZED is True, 'source-template-has-no-qualification-authority'
assert sys.platform == 'darwin' and os.getuid() == os.geteuid() == 501 and not sys.flags.optimize
sys.dont_write_bytecode = True
os.umask(0o077)
STARTED = time.monotonic()
BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
INPUT = BASE / 'managed-complete-884-producer-input-r5'
OUTPUT = BASE / 'r5-prepared-inventory-r4-evidence'
NEW = INPUT / 'reuse-proofs/r4-preparation-current-inventory-r4.json'
OBSERVER = INPUT / 'root-controls/observe_prepared_inventory_r4.py'
ADMISSION = INPUT / 'root-controls/observe-prepared-inventory-r4.admission.json'


def read(path, size, digest):
    assert time.monotonic() - STARTED < 20 and type(size) is int and 0 < size <= 8 * (1 << 20)
    st = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(st.st_mode) and st.st_uid == 501
    assert st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == 0o600 and st.st_size == size
    data = path.read_bytes()
    after = path.lstat()
    assert (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) == (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    assert len(data) == size and hashlib.sha256(data).hexdigest() == digest
    return data


def read_pin(pin):
    assert set(pin) == {'path', 'bytes', 'sha256'}
    return json.loads(read(Path(pin['path']), pin['bytes'], pin['sha256']))


def write(path, body):
    assert time.monotonic() - STARTED < 20 and len(body) <= 65536
    assert path.parent.resolve() == path.parent and path.parent.stat().st_uid == 501
    assert not path.parent.stat().st_mode & 0o077
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'wb') as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    pin = {'path': str(path), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
    assert read(path, pin['bytes'], pin['sha256']) == body
    return pin


observer_raw = read(OBSERVER, OBSERVER_BYTES, OBSERVER_SHA256)
assert not os.path.lexists(NEW) and not os.path.lexists(OUTPUT / 'actual-terminal.json')
assert type(TERMINAL_BYTES) is int and 0 < TERMINAL_BYTES <= 65536 and len(TERMINAL_BASE64) <= 90000
terminal_raw = base64.b64decode(TERMINAL_BASE64, validate=True)
assert len(terminal_raw) == TERMINAL_BYTES and hashlib.sha256(terminal_raw).hexdigest() == TERMINAL_SHA256
terminal = json.loads(terminal_raw)
tool = terminal.get('structuredContent', terminal)
job = tool['job']
assert tool['ok'] is True and job['id'] == ACTUAL_JOB and job['status'] == 'succeeded'
assert job['exit_code'] == 0 and job['error'] is None and job['output_truncated'] is False
pin = {'path': str(OUTPUT / 'result.json'), 'bytes': RESULT_BYTES, 'sha256': RESULT_SHA256}
outer = json.loads(job['output'])
assert outer == {'state': 'OBSERVED_RETAINED_PREPARATION_REQUIRES_ROOT_REVIEW', 'result': pin, 'rootQualificationGranted': False}
result = read_pin(pin)
admission_pin = {'path': str(ADMISSION), 'bytes': ADMISSION_BYTES, 'sha256': ADMISSION_SHA256}
admission = read_pin(admission_pin)
assert admission['schema'] == 'pro02-retained-preparation-observation-admission-v1'
assert admission['state'] == 'ROOT_ADMITTED_ONE_RETAINED_PREPARATION_OBSERVATION'
assert result['admission'] == admission_pin
assert admission['observer'] == result['observer'] == {
    'path': str(OBSERVER), 'bytes': OBSERVER_BYTES, 'sha256': OBSERVER_SHA256}
spec = read_pin(admission['sourceSpec'])
assert admission['sourceSpec'] == result['sourceSpec'] == {
    'path': str(BASE / 'r4-compiler-tmp-control-v3/source-spec.json'), 'bytes': 35838,
    'sha256': '76913217bfbe61f73d68bd0d058067a2ae9e2e2be26b574b36f74e1e5fc361a0'}
for role in ('rootSourceReview', 'independentSourceReview'):
    read_pin(admission[role])
mapping = read_pin(admission['retentionMapping'])
previous = read_pin(admission['previousPreparedInventory'])
assert admission['retentionMapping']['path'] == str(INPUT / 'reuse-proofs/root-r4-retention-mapping.json')
assert admission['previousPreparedInventory']['path'] == str(INPUT / 'reuse-proofs/r4-preparation-current-inventory-r3.json')
assert mapping['state'] == 'ROOT_QUALIFIED_R4_RETENTION_MAPPING' and mapping['actualExitCode'] == 0
assert previous['state'] == 'ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY'
assert previous['retentionMappingSHA256'] == admission['retentionMapping']['sha256']
assert result['previousObservedUTC'] == previous['observedUTC']
module_spec = importlib.util.spec_from_file_location('exact_inventory_data_validation_only', OBSERVER)
module = importlib.util.module_from_spec(module_spec)
exec(compile(observer_raw, str(OBSERVER), 'exec'), module.__dict__)
# Import defines only constants/functions; neither main nor load_donor is called.
candidate = module.validate_observation(result, spec, admission['retentionMapping'], admission['previousPreparedInventory'], time.time())
assert module.aware(admission['createdUTC']) <= module.aware(result['startedUTC'])
assert module.aware(result['finishedUTC']) <= module.aware(admission['expiresUTC'])
assert result['retainedSliceFullyChargedInRoot'] is True and result['fullNativeSourceReverified'] is False
qualified = datetime.datetime.now(datetime.timezone.utc).isoformat()
terminal_pin = write(OUTPUT / 'actual-terminal.json', terminal_raw)
final = dict(candidate, state='ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY',
    actualObservationResult=pin, actualTerminal=terminal_pin, actualJob=ACTUAL_JOB,
    actualExitCode=0, qualifiedUTC=qualified, observationKind='READ_ONLY_RETAINED_SLICE_REOBSERVATION',
    previousPreparedInventory=admission['previousPreparedInventory'],
    rootSourceReview=admission['rootSourceReview'], independentSourceReview=admission['independentSourceReview'],
    r5Admitted=False, nativeArtifactQualified=False)
assert final['observedUTC'] == candidate['observedUTC'] and final['files'] == candidate['files']
assert final['retentionMappingSHA256'] == admission['retentionMapping']['sha256']
assert 0 <= time.time() - module.aware(final['observedUTC']) <= 900
new_pin = write(NEW, (json.dumps(final, sort_keys=True, indent=2) + '\n').encode())
assert read_pin(admission['retentionMapping']) == mapping and read_pin(admission['previousPreparedInventory']) == previous
print(json.dumps({'state': 'ROOT_QUALIFIED_FRESH_RETAINED_PREPARATION_ONLY', 'preparationInventory': new_pin,
    'observedUTC': candidate['observedUTC'], 'retentionMapping': admission['retentionMapping'],
    'previousPreparedInventory': admission['previousPreparedInventory'], 'actualJob': ACTUAL_JOB,
    'r5Admitted': False, 'nativeArtifactQualified': False, 'mappingRewritten': False}))
