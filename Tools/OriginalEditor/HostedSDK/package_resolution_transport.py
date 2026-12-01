"""Repeat one observed artifact transport failure inside the original 900 seconds.

The original Xcode resolver, committed lock, upstream URL/checksum, command
settlement, and all subsequent SDK acceptance predicates remain unchanged.
"""
import json
from pathlib import Path
import re
import time

from HostedRelease.release_contract import digest, require, timestamp, write

BUDGET_SECONDS = 900
FIRST = 'exact-package-resolution'
RETRY = 'exact-package-resolution-transport-retry-1'
LOCK = 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
ARTIFACT = {
    'identity': 'analytics-connector-ios',
    'location': 'https://github.com/amplitude/analytics-connector-ios.git',
    'revision': '4adbfe85486e6dcdcdca5fa9362097ffe5ec712b',
    'version': '1.3.1',
    'target': 'AnalyticsConnectorFramework',
    'url': 'https://github.com/amplitude/analytics-connector-ios/releases/download/v1.3.1/AnalyticsConnector.xcframework.zip',
    'checksum': 'e1817080261a7d156c43c5e79954a00917a2c5682bddf3a2ba9a498aa68f7c9f',
}
ERROR = 'Actual Release command failed or left an undrained child: ' + FIRST


def verified_transport_failure(arguments, root, evidence):
    """Admit only the complete, settled original HTTP 618 failure evidence."""
    evidence = Path(evidence)
    path = evidence / (FIRST + '.command.json')
    row = json.loads(path.read_bytes())
    require(row.get('command') == list(map(str, arguments))
            and row.get('cwd') == str(root)
            and row.get('timeout_seconds') == BUDGET_SECONDS
            and row.get('returncode') == 74 and row.get('timed_out') is False
            and row.get('owned_group_drained') is True
            and row.get('unexpected_children_after_parent_exit') is False
            and type(row.get('process_group')) is int and row['process_group'] > 0,
            'Resolution retry requires the exact settled original command')
    paths = {kind: evidence / (FIRST + '.' + kind + '.log')
             for kind in ('stdout', 'stderr')}
    require(all(digest(path) == row.get(kind + '_sha256')
                for kind, path in paths.items()),
            'Resolution retry evidence changed after original command settlement')
    stderr = paths['stderr'].read_text(encoding='utf-8')
    heading = 'xcodebuild: error: Could not resolve package dependencies:\n'
    require(stderr.count(heading) == 1, 'Not the one observed resolver transport failure')
    prefix, tail = stderr.split(heading)
    expected = ("failed downloading '" + ARTIFACT['url']
                + "' which is required by binary target '" + ARTIFACT['target']
                + "': badResponseStatusCode(618)")
    require([line.strip() for line in tail.strip().splitlines()] == [expected, 'fatalError']
            and re.search(r'(?mi)^\s*(?:xcodebuild:\s*)?(?:error:|fatalError\b)', prefix) is None,
            'Resolution retry cannot cover another URL, status or resolver error')
    return {'command_sha256': digest(path),
            'stdout_sha256': digest(paths['stdout']),
            'stderr_sha256': digest(paths['stderr']),
            'original_command': row}


def original_pin(root):
    path = Path(root) / LOCK
    value = json.loads(path.read_bytes())
    matches = [row for row in value['pins'] if row.get('identity') == ARTIFACT['identity']]
    require(matches == [{
        'identity': ARTIFACT['identity'], 'kind': 'remoteSourceControl',
        'location': ARTIFACT['location'],
        'state': {'revision': ARTIFACT['revision'], 'version': ARTIFACT['version']},
    }], 'Resolution retry requires the unchanged original AnalyticsConnector pin')
    return {'path': LOCK, 'sha256': digest(path), 'pin': matches[0]}


def resolve_packages(arguments, root, evidence, command, source_unchanged):
    """Keep the normal call exact; allow at most one same-command transport retry."""
    started = time.monotonic()
    try:
        return command(arguments, root, evidence, FIRST, BUDGET_SECONDS)
    except RuntimeError as first_error:
        if str(first_error) != ERROR:
            raise
        failure = verified_transport_failure(arguments, root, evidence)
        evidence = Path(evidence)
        path = evidence / 'package-resolution-transport-recovery.json'
        require(not path.exists()
                and not any((evidence / (RETRY + suffix)).exists()
                            for suffix in ('.command.json', '.stdout.log', '.stderr.log')),
                'Resolution recovery requires fresh separate evidence')
        recovery = {'schema': 'otzaria.original-package-resolution-transport/1',
                    'status': 'FAILED', 'started_at': timestamp(),
                    'original_budget_seconds': BUDGET_SECONDS,
                    'maximum_attempts': 2, 'first_failure': failure,
                    'artifact': ARTIFACT, 'retry_name': RETRY,
                    'sdk_acceptance_granted': False}
        write(path, recovery)
        try:
            require(source_unchanged(), 'Original source/lock changed before transport retry')
            recovery['original_package_lock'] = original_pin(root)
            remaining = int(BUDGET_SECONDS - (time.monotonic() - started))
            require(remaining > 0, 'Original package resolution budget is exhausted')
            recovery['remaining_timeout_seconds'] = remaining
            recovery['retry_started_at'] = timestamp()
            write(path, recovery)
            result = command(arguments, root, evidence, RETRY, remaining)
            require(time.monotonic() - started <= BUDGET_SECONDS,
                    'Original aggregate package resolution budget was exceeded')
            recovery['status'] = 'SAME_ORIGINAL_COMMAND_RESOLVED_AFTER_TRANSPORT_RETRY'
            return result
        except BaseException as error:
            recovery.update(error_type=type(error).__name__, error=str(error))
            raise
        finally:
            recovery['finished_at'] = timestamp()
            recovery['total_elapsed_seconds'] = time.monotonic() - started
            retry_receipt = evidence / (RETRY + '.command.json')
            if retry_receipt.exists():
                recovery['retry_command_sha256'] = digest(retry_receipt)
            write(path, recovery)
