"""Verify only the disjoint device/cancellation source; no Apple or network execution."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def require(value, message):
    if not value:
        raise RuntimeError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    area = root / 'build/ownership-recovery-source-controls'
    evidence = area / 'device-cancellation-execution-1'
    require(not evidence.exists(), 'Disjoint source controls already have their execution path')
    evidence.mkdir()
    result = {'schema': 'otzaria.disjoint-device-cancellation-source-controls/1', 'status': 'FAIL',
              'started_at': datetime.now(timezone.utc).isoformat(),
              'commands_are_synthetic': True, 'native_commands': 0, 'network_requests': 0,
              'device_export_fixtures_executed': False, 'sdk_acceptance': False,
              'logging_packet_fix_ownership': 'Separate live owner; root joins reviewed changes'}

    def git(*arguments):
        return subprocess.check_output(['git', '-C', str(root), *arguments])

    try:
        base = 'a0e6cdf60d56a71c0fad67bf53b5c1d0ce595803'
        donor = '42a130ead07fcfaf8707150da1f3169ae9c7489e'
        require(git('rev-parse', 'HEAD').decode().strip() == base, 'Disjoint source base changed')
        source_path = area / 'DISJOINT_DEVICE_COMPOSITION.json'
        source = json.loads(source_path.read_bytes())
        composition = json.loads((area / 'SOURCE_COMPOSITION.json').read_bytes())
        require(source['parent'] == base and len(source['files']) == 44
                and source['original_a0e_ownership_and_packet_controls_preserved'] is True,
                'Disjoint source composition differs')
        for name, pin in source['files'].items():
            raw = (root / name).read_bytes()
            require(len(raw) == pin['bytes'] and digest(raw) == pin['sha256'], 'Disjoint source bytes changed: ' + name)
        for name, pin in composition['device_additions'].items():
            raw = (root / name).read_bytes()
            require(raw == git('show', donor + ':' + name) and digest(raw) == pin['sha256'],
                    'Reviewed exact device donor file differs: ' + name)
        for name in composition['preserved_newer_remote_files']:
            require((root / name).read_bytes() == git('show', base + ':' + name),
                    'Newer remote source was replaced: ' + name)
        for name in ('Tools/OriginalEditor/HostedSDK/verify_hosted_framework_ownership.py',
                     'Tools/OriginalEditor/HostedRelease/release_ownership.py'):
            require((root / name).read_bytes() == git('show', base + ':' + name),
                    'Separate owner source was changed: ' + name)
        controller_path = root / 'Tools/OriginalEditor/hosted_sdk_job.py'
        require(controller_path.read_bytes() == git('show', donor + ':Tools/OriginalEditor/hosted_sdk_job.py'),
                'Reviewed device orchestration differs from its exact donor')

        def function_text(raw, name):
            text = raw.decode()
            node = next(node for node in ast.parse(text).body
                        if isinstance(node, ast.FunctionDef) and node.name == name)
            return ast.get_source_segment(text, node)

        require(function_text(controller_path.read_bytes(), 'retain_distribution_packet')
                == function_text(git('show', base + ':Tools/OriginalEditor/hosted_sdk_job.py'), 'retain_distribution_packet'),
                'Separate owner packet implementation was changed')
        helper_path = root / 'Tools/OriginalEditor/hosted_consumer_install.py'
        helper = helper_path.read_bytes()
        require(digest(helper) == '1d492296b00819a8e5b839990897479450ad0c0f837d592116acffe7f07ca8dc',
                'Reviewed cancellation helper differs')
        inverse = helper.decode()
        inverses = [
            ('    except InterruptedError:\n        raise\n    except Exception as failure:\n',
             '    except Exception as failure:\n'),
            ('            except InterruptedError:\n                raise\n            except Exception as diagnostic_failure:\n',
             '            except Exception as diagnostic_failure:\n'),
            ('        except InterruptedError:\n            raise\n        except BaseException:\n            pass\n',
             '        except BaseException:\n            pass\n')]
        for after, before in inverses:
            require(inverse.count(after) == 2, 'Actual signal-boundary inverse differs')
            inverse = inverse.replace(after, before)
        original_helper = git('show', base + ':Tools/OriginalEditor/hosted_consumer_install.py')
        require(inverse.encode() == original_helper
                and digest(original_helper) == '58fd9366b4c47bca78f63ed188d77a161479f4c3efab88c40a0c83c7dc48ef2e',
                'Cancellation adaptation changed original behavior beyond six rethrows')
        old_helper = evidence / 'hosted_consumer_install.a0e-original.py'
        old_helper.write_bytes(original_helper)
        test = root / 'Tools/OriginalEditor/HostedSDK/test_consumer_cancellation.py'
        runs = []
        cases = [('RED', old_helper, [
                    'ConsumerCancellation.test_install_signal_starts_no_diagnostic',
                    'ConsumerCancellation.test_boot_signal_starts_no_diagnostic'], 1, 2, 2),
                 ('GREEN', helper_path, [], 0, 7, 0)]
        for label, selected, extra, expected_code, count, failures in cases:
            command = [sys.executable, '-B', str(test), '--helper', str(selected),
                       '--evidence', str(evidence / (label + '.json')), *extra]
            execution = subprocess.run(command, capture_output=True, timeout=60)
            for kind in ('stdout', 'stderr'):
                with (evidence / (label + '.' + kind + '.log')).open('xb') as stream:
                    stream.write(getattr(execution, kind))
            receipt = json.loads((evidence / (label + '.json')).read_bytes())
            require(execution.returncode == expected_code and receipt['tests_run'] == count
                    and receipt['failures'] == failures and receipt['errors'] == receipt['skipped'] == 0,
                    'Cancellation regression did not exercise its expected behavior: ' + label)
            runs.append({'phase': label, 'exit_code': execution.returncode,
                         'receipt_sha256': digest((evidence / (label + '.json')).read_bytes()), **receipt})
        original_tests = []
        for name in ('test_consumer_install.py', 'test_consumer_boot.py'):
            path = root / 'Tools/OriginalEditor/HostedSDK' / name
            raw = path.read_bytes()
            require(raw == git('show', base + ':Tools/OriginalEditor/HostedSDK/' + name),
                    'Original control suite changed')
            execution = subprocess.run([sys.executable, '-B', str(path)], capture_output=True, timeout=90)
            label = name.removesuffix('.py')
            for kind in ('stdout', 'stderr'):
                with (evidence / (label + '.' + kind + '.log')).open('xb') as stream:
                    stream.write(getattr(execution, kind))
            log = execution.stderr.decode(errors='replace')
            require(execution.returncode == 0 and re.search(r'Ran 6 tests? in ', log)
                    and re.search(r'^OK\s*$', log, re.MULTILINE)
                    and 'skipped=' not in log, 'Unchanged original suite did not pass exactly six cases: ' + name)
            original_tests.append({'name': name, 'sha256': digest(raw), 'tests_run': 6,
                                   'exit_code': execution.returncode, 'stderr_sha256': digest(execution.stderr)})
        for name, pin in source['files'].items():
            require(digest((root / name).read_bytes()) == pin['sha256'], 'Source changed during controls')
        adaptation = json.loads((root / 'Tools/OriginalEditor/HostedSDK/CONTROL_ADAPTATION.json').read_bytes())
        result.update(status='PASS_DISJOINT_DEVICE_SOURCE_AND_CURRENT_CANCELLATION_CONTROLS',
                      parent_source=base, device_source=donor, source_composition_sha256=digest(source_path.read_bytes()),
                      files=source['files'], device_additions_verified=len(composition['device_additions']),
                      newer_remote_files_preserved=sorted(composition['preserved_newer_remote_files']),
                      original_control_inverses=len(adaptation['files']),
                      original_control_inverses_executed_by='unchanged test_consumer_install.py',
                      cancellation_rethrow_boundaries=6, cancellation_runs=runs,
                      unchanged_original_test_suites=original_tests, positive_control_count=19,
                      sources_unchanged=True, packet_and_ownership_changes_included=False)
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error))
        raise
    finally:
        result['finished_at'] = datetime.now(timezone.utc).isoformat()
        result['runner_sha256'] = digest(Path(__file__).read_bytes())
        path = evidence / 'RESULT.json'
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(result, sort_keys=True, indent=2) + '\n')
        print(json.dumps({'status': result['status'], 'bytes': path.stat().st_size,
                          'sha256': digest(path.read_bytes()), 'path': str(path), 'native_commands': 0}))


if __name__ == '__main__':
    main()
