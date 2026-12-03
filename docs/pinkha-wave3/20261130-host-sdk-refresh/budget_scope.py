import ast
import hashlib
import json
from pathlib import Path

r = Path(__file__).resolve().parent
b = r.parent


def ref(p):
    raw = Path(p).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'computedGitIdentity': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


paired_path = b / 'companion_run46417764890/originals/app-split-evidence/composition-paired.receipt.json'
paired = json.loads(paired_path.read_bytes())
observed = []
for row in paired['commands']:
    d = row.get('descendantClosure')
    if d:
        observed.append({'argv': row['argv'], 'seconds': row['finishedUnix'] - row['startedUnix'],
            'exitCode': row['exitCode'], 'knownGroupClosed': row['closed'],
            'witnessedClosed': d['closed'], 'failures': d['failures'],
            'retainedAccounting': d['processRecordAccounting'],
            'observedGroups': len(d['observedGroups']), 'events': d['events'], 'traceBytes': d['traceBytes'],
            'unusedCumulativeRecordsAtTerminal': 2048 - d['processRecordAccounting']['retainedTotal']})
assert len(observed) == 2
assert observed[0]['retainedAccounting']['retainedTotal'] == 794
assert observed[1]['retainedAccounting']['retainedTotal'] == 1917
source = (r / 'after/controller.py').read_text()
tree = ast.parse(source)
fn = {node.name: ast.get_source_segment(source, node).encode()
      for node in tree.body if isinstance(node, ast.FunctionDef)}
def pin(name):
    raw = fn[name]
    return {'name': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
value = {
    'schema': 'hanlin-host-refresh-existing-process-scope-v1', 'status': 'SOURCE_AND_ORIGINAL_EVIDENCE_ONLY',
    'sourceControllerGit': '64b05137e904c70b52528a0e3ab6f165e3b3b3cd',
    'unchangedMonitorGit': '28abb17f585261d6f3a46c894ed588755e4d0d8f',
    'cumulativeLimit': 2048, 'unclosedOwnedPlusUnresolvedProvisionalLimit': 512,
    'countingScope': 'One DescendantMonitor lifetime attached to one original owner.run command. No reset or eviction within that command.',
    'attachments': [
        {'phase': 'restore', 'label': 'current-original-host191', 'source': pin('refresh_host_support'),
         'covers': 'The entire unchanged fresh Host shell producer, including its genuine staging, prerequisites, Host199, packed Jitless and original verification.',
         'seconds': 3600, 'censusSharedWithPaired': False, 'currentRecordCount': None},
        {'phase': 'paired', 'label': 'original-xcode-package-resolution', 'source': pin('run_observed'),
         'covers': 'One original Xcode full resolver command; existing scope unchanged.',
         'censusSharedWithHostOrPairedRunner': False},
        {'phase': 'paired', 'label': 'original-current-cross-product3', 'source': pin('run_observed'),
         'covers': 'The entire original paired runner; Mini build, AI build and paired UI share this existing one census.',
         'seconds': 9000, 'censusResetAtMiniOrAIBoundary': False}],
    'prior19a': {
        'runID': '46417764890', 'sourceCommit': '19a2914573ae281f2cb41510abd78e4543d63734',
        'wholeReceipt': ref(paired_path),
        'durableOriginalArchive': {'artifactID': 15379873820, 'bytes': 243800365,
            'sha256': '5dd789ce145541622e758b3a39259b161952f8fa597686d81e663ee434c55fa0'},
        'member': 'app-split-evidence/composition-paired.receipt.json',
        'commands': observed,
        'risk': 'The original failed Mini build already retained1917 records, leaving131 under the unchanged cap before AI/UI. The repair does not claim a later whole paired run fits. If the actual cap is reached, retain the failure and actual built-product eligibility before a separately reviewed stage-isolation proposal.'},
    'priorFreshHost': {
        'runID': '46291525373', 'sourceCommit': '2aeabcff4035ae1c2b2171a884e977faea7005c5',
        'argv': ['bash', 'Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh'],
        'seconds': 465.0028500556946, 'timeoutSeconds': 3600,
        'pid': 13818, 'pgid': 13818, 'exitCode': 0, 'closed': True, 'signals': [],
        'descendantCensus': 'NOT_RECORDED_BY_THAT_ORIGINAL_OWNER',
        'current2048Adequacy': 'UNKNOWN_UNTIL_ACTUAL_OBSERVED_CURRENT_HOST_COMMAND'},
    'globalControls': {'directCallsPerRestore': 60, 'totalDirectCalls': 72,
        'originalPerOwnerCalls': 80, 'activeSeconds': 12480, 'jobMinutes': 210,
        'boundsOrMonitorSourceChanged': False},
    'noCrossCommandCountSum': True,
    'freshHostRuntime': 'NOT_RUN', 'newPairedRuntime': 'NOT_RUN',
    'referenceStorage': 'computedGitIdentity describes whole bytes only; standalone published originals are enumerated by their original custody index. This addendum does not claim that a large paired receipt was separately Git-published.'}
(r / 'budget-scope-addendum.json').write_text(json.dumps(value, indent=2) + '\n')
print(json.dumps({'status': value['status'], 'scopes': 3, 'originalPairedHeadroom': 131,
                  'newRuntime': 'NOT_RUN'}))
