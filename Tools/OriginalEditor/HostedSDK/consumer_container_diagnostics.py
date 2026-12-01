"""Read only the exact failed original consumer-container query's log window.

The unchanged 30-second query and its failure remain authoritative. This adds
failure evidence before launch capture exists; it establishes no runtime remedy.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
import uuid

from consumer_failure_capture import (
    BUNDLE_ID, EXECUTABLE, instant, read_regular, require, validate_producer, write_new)

QUERY_TIMEOUT_SECONDS = 30
MAX_QUERY_WINDOW_SECONDS = 120


def container_window(root, evidence, preflight, udid, bundle_id, kind, actual, now):
    """Bind diagnostics to the original terminal command and actual producer."""
    root, evidence = Path(root), Path(evidence)
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir()
            and evidence.is_absolute() and evidence.resolve(strict=True) == evidence
            and evidence.is_dir(), 'Container diagnostic paths are absent or aliased')
    producer = {key: preflight.get(key) for key in ('source_sha', 'run_id', 'run_attempt')}
    validate_producer(producer)
    require(preflight.get('status') == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and kind in {'app', 'data'} and bundle_id == BUNDLE_ID,
            'Unexpected original container diagnostic context')
    owned = preflight['selected']['ipad']
    require(isinstance(udid, str) and str(uuid.UUID(udid)).upper() == udid.upper()
            and owned.get('udid') == udid
            and owned.get('name') == 'Pinkha-UI27-' + producer['run_id'] + '-ipad',
            'Container diagnostics require the exact owned original device')
    argv = ['xcrun', 'simctl', 'get_app_container', udid, BUNDLE_ID, kind]
    require(actual.get('command') == argv and actual.get('cwd') == str(root)
            and type(actual.get('returncode')) is int
            and type(actual.get('timed_out')) is bool
            and actual.get('timeout_seconds') == 30
            and (actual['returncode'] != 0 or actual['timed_out']),
            'Container diagnostics require the failed terminal original query')
    start, end = instant(actual['started_at']), instant(actual['finished_at'])
    require(0 <= end - start <= MAX_QUERY_WINDOW_SECONDS
            and end <= now and 0 <= now - end <= MAX_QUERY_WINDOW_SECONDS,
            'Container diagnostic query is outside the bounded actual attempt')
    label = 'actual-consumer-' + kind + '-container'
    for stream in ('stdout', 'stderr'):
        raw, _ = read_regular(evidence / (label + '.' + stream + '.log'), 8 * 1024**2)
        require(hashlib.sha256(raw).hexdigest() == actual.get(stream + '_sha256'),
                'Container diagnostic stream differs from the original command')
    # Preserve the real timestamps; round outwards only for log show's
    # documented timezone-qualified whole-second --start/--end form.
    fmt = lambda value: datetime.fromtimestamp(value, timezone.utc).strftime('%Y-%m-%d %H:%M:%S%z')
    return {'producer': producer, 'owned_udid': udid, 'bundle_id': BUNDLE_ID, 'container_kind': kind,
            'original_started_at': actual['started_at'], 'original_finished_at': actual['finished_at'],
            'query_start': fmt(math.floor(start)), 'query_end': fmt(math.ceil(end))}


def capture_container_failure(root, evidence, preflight, udid, bundle_id, kind, command):
    """Two bounded read-only queries; never retry a query or launch an app."""
    evidence = Path(evidence)
    require(kind in {'app', 'data'}, 'Unknown original container query kind')
    label = 'actual-consumer-' + kind + '-container'
    raw, _ = read_regular(evidence / (label + '.command.json'), 65536)
    actual = json.loads(raw)
    window = container_window(root, evidence, preflight, udid, bundle_id, kind, actual, time.time())
    result = {'schema': 1, 'status': 'READ_ONLY_CONTAINER_QUERY_DIAGNOSTICS',
              'runtime_authority': False, 'cause_established': False,
              'actual_query_command_sha256': hashlib.sha256(raw).hexdigest(),
              'window': window, 'query_timeout_seconds': QUERY_TIMEOUT_SECONDS, 'captures': []}
    time_args = ['--style', 'json', '--info', '--debug',
                 '--start', window['query_start'], '--end', window['query_end']]
    host_predicate = ('(subsystem BEGINSWITH "com.apple.CoreSimulator") AND '
                      'eventMessage CONTAINS "' + udid + '"')
    # The queried simulator and original app identifiers bound this short
    # window without guessing which service caused the container-query failure.
    device_predicate = ('eventMessage CONTAINS "' + BUNDLE_ID + '" OR '
                        'eventMessage CONTAINS "' + EXECUTABLE + '"')
    queries = [
        (label + '-failure-host-events',
         ['log', 'show'] + time_args + ['--predicate', host_predicate]),
        (label + '-failure-device-events',
         ['xcrun', 'simctl', 'spawn', udid, 'log', 'show']
         + time_args + ['--predicate', device_predicate]),
    ]
    destination = evidence / (label + '-diagnostics.json')
    require(not destination.exists() and not destination.is_symlink(),
            'Container diagnostic receipt already exists')
    for name, _ in queries:
        for suffix in ('.command.json', '.stdout.log', '.stderr.log'):
            path = evidence / (name + suffix)
            require(not path.exists() and not path.is_symlink(),
                    'Container diagnostic command evidence already exists')
    for name, argv in queries:
        item = {'label': name, 'command': argv, 'timeout_seconds': QUERY_TIMEOUT_SECONDS}
        try:
            command(argv, root, evidence, name, QUERY_TIMEOUT_SECONDS)
            item['status'] = 'CAPTURED_NOT_CAUSE_OR_ACCEPTANCE'
        except InterruptedError:
            raise
        except Exception as error:
            item.update(status='CAPTURE_FAILED', error_type=type(error).__name__, error=str(error))
        result['captures'].append(item)
    write_new(destination, result)
    return result
