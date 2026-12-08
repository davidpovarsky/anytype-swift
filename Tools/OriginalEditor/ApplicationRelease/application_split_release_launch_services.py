"""Read only the exact failed Release launch's service log window.

Reuse the original boot/install diagnostic command seam with narrower attribution.
No app launch, retry, reset, configuration change, acceptance or cause inference.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
import uuid

from application_split_release_consumer_failure_capture import (
    BUNDLE_ID, EXECUTABLE, instant, read_regular, require, validate_launch,
    validate_producer, write_new)

QUERY_TIMEOUT_SECONDS = 30
MAX_LAUNCH_WINDOW_SECONDS = 120


def launch_window(evidence, preflight, language, launch, actual, now):
    """Bind the two queries to the real terminal original command and producer."""
    evidence = Path(evidence)
    require(evidence.is_absolute() and evidence.resolve(strict=True) == evidence
            and evidence.is_dir(), 'Launch diagnostic evidence is absent or aliased')
    producer = {key: preflight.get(key) for key in ('source_sha', 'run_id', 'run_attempt')}
    validate_producer(producer)
    require(preflight.get('status') == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and language in {'en', 'he'}, 'Unexpected Release diagnostic preflight')
    owned = preflight['selected']['ipad']
    udid = owned.get('udid')
    require(isinstance(udid, str) and str(uuid.UUID(udid)).upper() == udid.upper()
            and owned.get('name') == 'OriginalEditor-Release-' + producer['run_id'] + '-ipad',
            'Launch service queries require the exact owned Release device')
    destination = evidence / 'consumer-failure-capture' / ('consumer-' + language)
    require(isinstance(launch, list) and len(launch) == 14
            and launch[3:5] == ['--stdout=' + str(destination / 'application.stdout.log'),
                                '--stderr=' + str(destination / 'application.stderr.log')],
            'Launch diagnostic stream identity differs')
    validate_launch(launch[:3] + launch[5:], language, udid)
    require(actual.get('command') == launch and type(actual.get('returncode')) is int
            and type(actual.get('timed_out')) is bool
            and actual.get('timeout_seconds') == 30
            and actual.get('owned_group_drained') is True,
            'Launch service capture lacks the exact drained terminal command')
    start, end = instant(actual['started_at']), instant(actual['finished_at'])
    require(0 <= end - start <= MAX_LAUNCH_WINDOW_SECONDS
            and end <= now and 0 <= now - end <= MAX_LAUNCH_WINDOW_SECONDS,
            'Launch service query is outside the bounded actual attempt')
    # Apple log show supports timezone-qualified --start/--end timestamps.
    # Round outwards only to the tool's whole-second form.
    fmt = lambda value: datetime.fromtimestamp(value, timezone.utc).strftime('%Y-%m-%d %H:%M:%S%z')
    return {'producer': producer, 'owned_udid': udid, 'bundle_id': BUNDLE_ID,
            'original_started_at': actual['started_at'], 'original_finished_at': actual['finished_at'],
            'query_start': fmt(math.floor(start)), 'query_end': fmt(math.ceil(end))}


def capture_launch_service_events(root, evidence, preflight, language, launch, command):
    """One bounded host query and one query inside only the owned simulator."""
    evidence = Path(evidence)
    label = 'consumer-' + language
    raw, _ = read_regular(evidence / (label + '-launch.command.json'), 65536)
    actual = json.loads(raw)
    window = launch_window(evidence, preflight, language, launch, actual, time.time())
    result = {'schema': 1, 'status': 'READ_ONLY_LAUNCH_SERVICE_DIAGNOSTICS',
              'runtime_authority': False, 'cause_established': False,
              'actual_launch_command_sha256': hashlib.sha256(raw).hexdigest(),
              'window': window, 'query_timeout_seconds': QUERY_TIMEOUT_SECONDS, 'captures': []}
    if actual['returncode'] == 0 and not actual['timed_out']:
        result['status'] = 'NOT_CAPTURED_ORIGINAL_LAUNCH_COMPLETED'
        write_new(evidence / (label + '-launch-service-diagnostics.json'), result)
        return result
    time_args = ['--style', 'json', '--info', '--debug',
                 '--start', window['query_start'], '--end', window['query_end']]
    host_predicate = ('(subsystem BEGINSWITH "com.apple.CoreSimulator") AND '
                      'eventMessage CONTAINS "' + window['owned_udid'] + '"')
    device_predicate = (
        '(process == "SpringBoard" OR process == "runningboardd" OR process == "launchd" OR '
        'subsystem BEGINSWITH "com.apple.FrontBoard" OR '
        'subsystem BEGINSWITH "com.apple.runningboard" OR '
        'subsystem BEGINSWITH "com.apple.LaunchServices") AND '
        '(eventMessage CONTAINS "' + BUNDLE_ID + '" OR eventMessage CONTAINS "' + EXECUTABLE + '")')
    queries = [
        (label + '-failure-host-events',
         ['log', 'show'] + time_args + ['--predicate', host_predicate]),
        (label + '-failure-device-launch-events',
         ['xcrun', 'simctl', 'spawn', window['owned_udid'], 'log', 'show']
         + time_args + ['--predicate', device_predicate]),
    ]
    for name, argv in queries:
        item = {'label': name, 'command': argv, 'timeout_seconds': QUERY_TIMEOUT_SECONDS}
        try:
            command(argv, root, evidence, name, QUERY_TIMEOUT_SECONDS)
            item['status'] = 'CAPTURED_NOT_CAUSE_OR_ACCEPTANCE'
        except Exception as error:
            item.update(status='CAPTURE_FAILED', error_type=type(error).__name__, error=str(error))
        result['captures'].append(item)
    write_new(evidence / (label + '-launch-service-diagnostics.json'), result)
    return result
