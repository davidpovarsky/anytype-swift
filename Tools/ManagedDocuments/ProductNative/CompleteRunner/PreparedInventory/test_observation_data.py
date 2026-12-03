"""Three new DATA-only checks; extract pure validation definitions, never controller main."""
import ast
import copy
import datetime
from pathlib import Path
import unittest

SOURCE = Path(__file__).with_name('observe_prepared_inventory.py')
text = SOURCE.read_text()
tree = ast.parse(text)
names = {'require', 'aware', 'validate_observation'}
chosen = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
assert {n.name for n in chosen} == names
base = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
root = Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3')
ns = {'Path': Path, 'datetime': datetime, 'ROOT': root, 'RETAINED': root/'slices/simulator-r4-failed',
      'MAXIMUM_SECONDS': 120, 'MAXIMUM_AGE_SECONDS': 900}
exec(compile(ast.Module(body=chosen, type_ignores=[]), str(SOURCE)+'#pure-data-only', 'exec'), ns)


def fixture():
    start = datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)
    stamp = lambda n: (start+datetime.timedelta(seconds=n)).isoformat()
    mapping = {'path': str(base/'managed-complete-884-producer-input-r5/reuse-proofs/root-r4-retention-mapping.json'),
               'bytes': 1, 'sha256': '1'*64}
    previous = {'path': str(base/'managed-complete-884-producer-input-r5/reuse-proofs/r4-preparation-current-inventory.json'),
                'bytes': 1, 'sha256': '2'*64}
    spec = {'locks': [{'path': str(i)} for i in range(3)], 'originalKnownProcessIdentityCount': 181,
            'producerCommit': '3'*40, 'nativeCommit': '4'*40, 'sourceManifestSHA256': '5'*64,
            'knownProofs': {'postFailureSource': {'sha256': '6'*64}},
            'historicalPreparedFiles': {}, 'originalEvidence': []}
    protected = {'originalEvidence': [], 'preparedFiles': {}}
    for i in range(41):
        old = {'member': 'original-'+str(i), 'sha256': '7'*64, 'bytes': i+1,
               'originalUID': 501, 'originalGID': 20, 'originalMode': '0600'}
        spec['originalEvidence'].append(old)
        protected['originalEvidence'].append({'member': old['member'], 'sha256': old['sha256'],
            'metadata': {'bytes': i+1, 'uid': 501, 'gid': 20, 'mode': 0o600, 'kind': 'file', 'nlink': 1,
                         'inode': i+100, 'mtimeNS': 1796271876740372964}})
    for i in range(25):
        name = 'prepared-'+str(i)
        old = {'path': str(root/name), 'bytes': i+1, 'sha256': '8'*64, 'uid': 501, 'mode': 0o600}
        spec['historicalPreparedFiles'][name] = old
        protected['preparedFiles'][name] = dict(old, gid=20, nlink=1)
    safety = {'handleScope': str(ns['RETAINED']), 'handleMode': 'EXACT_PATH_BATCHES_COMPLETE_SLICE',
              'knownOriginalIdentities': 181, 'matchingLiveIdentities': [],
              'completeMembershipAndIdentityFence': True, 'membershipBeforeSHA256': '9'*64,
              'membershipAfterSHA256': '9'*64, 'lsofExitCode': 1, 'stdoutBytes': 0, 'stderrBytes': 0,
              'handlePathCount': 32, 'fileCount': 30, 'directoryCountIncludingRoot': 2,
              'lsofBatches': [{'batch': 0, 'pathCount': 32, 'argvBytes': 4000, 'exitCode': 1,
                               'stdoutBytes': 0, 'stderrBytes': 0}]}
    r = {'schema': 'pro02-retained-preparation-observation-v1',
         'state': 'OBSERVED_RETAINED_PREPARATION_REQUIRES_ROOT_REVIEW', 'errors': [], 'controllerSignal': None,
         'retentionMapping': mapping, 'previousPreparedInventory': previous,
         'locksHeldThroughFinalReceipt': True, 'heldLocks': spec['locks'],
         'protectedBefore': copy.deepcopy(protected), 'protectedAfter': copy.deepcopy(protected),
         'sliceBefore': {'inode': 123}, 'sliceAfter': {'inode': 123},
         'beforeSafety': copy.deepcopy(safety), 'afterSafety': copy.deepcopy(safety),
         'startedUTC': stamp(0), 'finishedUTC': stamp(10), 'durationSeconds': 10,
         'preparedInventoryCandidate': {'schema': 'pinkha-r4-prepared-reuse-current-inventory-v1',
             'state': 'UNQUALIFIED_REQUIRES_ROOT_REVIEW', 'observedUTC': stamp(9), 'uid': 501, 'root': str(root),
             'producerCommit': spec['producerCommit'], 'nativeCommit': spec['nativeCommit'],
             'sourceManifestSHA256': spec['sourceManifestSHA256'], 'sourceAfterSHA256': '6'*64,
             'retentionMappingSHA256': mapping['sha256'], 'files': copy.deepcopy(protected['preparedFiles'])}}
    for key in ('mapInvocations', 'sourcePreparationInvocations', 'producerInvocations', 'compilerInvocations',
                'runtimeInvocations', 'unlinks', 'rmdirs', 'renames'):
        r[key] = 0
    for key in ('originalFailureRewritten', 'originalMappingRewritten', 'previousInventoryRewritten',
                'r5Admitted', 'nativeArtifactQualified', 'rootQualificationGranted'):
        r[key] = False
    return r, spec, mapping, previous, start.timestamp()+20


class ChangedInputData(unittest.TestCase):
    def test_genuine_new_observation_keeps_original_mapping_and_nanoseconds(self):
        args = fixture()
        before = copy.deepcopy(args)
        value = ns['validate_observation'](*args)
        self.assertEqual(value, args[0]['preparedInventoryCandidate'])
        self.assertEqual(args, before)
        self.assertEqual(args[0]['protectedAfter']['originalEvidence'][0]['metadata']['mtimeNS'], 1796271876740372964)

    def test_expiry_future_and_out_of_interval_are_refused(self):
        for change in ('expired', 'future', 'before-observation-start'):
            with self.subTest(change=change):
                args = list(fixture())
                if change == 'expired':
                    args[-1] += 900
                elif change == 'future':
                    args[-1] -= 20
                else:
                    args[0]['preparedInventoryCandidate']['observedUTC'] = '1999-12-31T23:59:59+00:00'
                with self.assertRaises(RuntimeError): ns['validate_observation'](*args)

    def test_file_identity_mapping_and_execution_drift_are_refused(self):
        for change in ('prepared-hash', 'original-hash', 'identity', 'mapping', 'handle-gap', 'mutation', 'failed-terminal-state'):
            with self.subTest(change=change):
                args = list(fixture()); r = args[0]
                if change == 'prepared-hash':
                    r['preparedInventoryCandidate']['files']['prepared-0']['sha256'] = '0'*64
                    for key in ('protectedBefore', 'protectedAfter'):
                        r[key]['preparedFiles']['prepared-0']['sha256'] = '0'*64
                elif change == 'original-hash':
                    for key in ('protectedBefore', 'protectedAfter'):
                        r[key]['originalEvidence'][0]['sha256'] = '0'*64
                elif change == 'identity': r['protectedAfter']['originalEvidence'][0]['metadata']['inode'] += 1
                elif change == 'mapping': r['preparedInventoryCandidate']['retentionMappingSHA256'] = '0'*64
                elif change == 'handle-gap': r['afterSafety']['lsofBatches'][0]['pathCount'] = 31
                elif change == 'mutation': r['renames'] = 1
                else: r['state'] = 'FAIL_RETAINED_NO_RETRY'
                with self.assertRaises(RuntimeError): ns['validate_observation'](*args)


if __name__ == '__main__':
    unittest.main(verbosity=2)
