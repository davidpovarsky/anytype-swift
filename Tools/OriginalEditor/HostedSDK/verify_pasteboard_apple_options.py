#!/usr/bin/env python3
"""Actual SDK27 typecheck of the exact original and corrected Foundation call."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hosted_compiler_source import AFTER, BEFORE, PATH, exact_file, verify
from local_execution import require
from pbx_source import loads


def compiler_context(root):
    """Bind the probe's C++ importer to the actual original framework settings."""
    profile = json.loads(exact_file(root, 'Tools/OriginalEditor/framework_profile.json'))
    raw = exact_file(root, 'Anytype.xcodeproj/project.pbxproj')
    project_sha = hashlib.sha256(raw).hexdigest()
    require(project_sha == profile['candidate_project_sha256'],
            'Apple probe project differs from the reviewed original framework')
    project = loads(raw.decode())
    objects = project['objects']
    target = objects[profile['framework_target_id']]
    require(target['isa'] == 'PBXNativeTarget' and target['name'] == 'AnytypeOriginalEditor',
            'Apple probe is not bound to the original framework target')
    settings = {}
    configuration_ids = []
    for owner in (objects[project['rootObject']], target):
        matches = [key for key in objects[owner['buildConfigurationList']]['buildConfigurations']
                   if objects[key]['name'] == 'Debug-Anytype']
        require(len(matches) == 1, 'Original Apple probe build configuration is absent or ambiguous')
        configuration_ids.extend(matches)
        settings.update(objects[matches[0]]['buildSettings'])
    required = {'SWIFT_VERSION': '5.0', 'SWIFT_OBJC_INTEROP_MODE': 'objcxx',
                'CLANG_CXX_LANGUAGE_STANDARD': 'gnu++20', 'IPHONEOS_DEPLOYMENT_TARGET': '27.0'}
    require({name: settings.get(name) for name in required} == required,
            'Apple probe must retain the actual original C++ importer and deployment settings')
    return {'project_sha256': project_sha, 'target_id': profile['framework_target_id'],
            'configuration': 'Debug-Anytype', 'configuration_ids': configuration_ids,
            'original_build_settings': required,
            'compiler_flags': ['-swift-version', '5', '-cxx-interoperability-mode=default',
                               '-Xcc', '-std=gnu++20'],
            'target': 'arm64-apple-ios27.0-simulator'}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    root, evidence = args.root.resolve(), args.evidence.resolve()
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64',
            'Foundation compatibility requires the actual Apple compiler')
    require(not evidence.exists(), 'Apple compiler correction evidence cannot be overwritten')
    baseline = Path(os.environ['OTZARIA_REVIEWED_SDK_BASELINE']).resolve()
    source = verify(root, baseline)
    context = compiler_context(root)
    sdk_version = subprocess.check_output(['xcrun', '--sdk', 'iphonesimulator', '--show-sdk-version'], text=True).strip()
    sdk_path = subprocess.check_output(['xcrun', '--sdk', 'iphonesimulator', '--show-sdk-path'], text=True).strip()
    xcode = subprocess.check_output(['xcodebuild', '-version'], text=True).strip()
    require(sdk_version == '27.0' and xcode == 'Xcode 27.0\nBuild version 27A266a',
            'Apple compiler correction requires the actual original SDK27 toolchain')
    evidence.mkdir(parents=True)
    result = {'schema': 'otzaria.pasteboard-read-options-apple-control/1', 'status': 'FAIL',
              'source': source, 'compiler_context': context,
              'sdk': sdk_version, 'sdk_path': sdk_path, 'xcode': xcode,
              'swift': subprocess.check_output(['xcrun', 'swiftc', '--version'], text=True).strip(),
              'started_unix': time.time(), 'commands': {}, 'native_tests_executed': 0,
              'full_sdk_accepted': False, 'editor_ui_accepted': False}
    try:
        for label, folder, literal in [('original', baseline, BEFORE), ('corrected', root, AFTER)]:
            raw = exact_file(folder, PATH)
            lines = [line.strip() for line in raw.decode().splitlines() if literal.decode() in line]
            require(len(lines) == 1, 'Exact original pasteboard call is absent or ambiguous')
            snippet = 'import Foundation\nfunc decodeBlockSlots(_ data: Data) -> [String]? {\n    ' + lines[0] + '\n    return blockSlots\n}\n'
            file = evidence / (label + '.swift')
            file.write_text(snippet)
            command = ['xcrun', 'swiftc', '-typecheck', *context['compiler_flags'], '-sdk', sdk_path,
                       '-target', context['target'],
                       '-module-cache-path', str(evidence / 'module-cache'), str(file)]
            completed = subprocess.run(command, capture_output=True, timeout=120)
            (evidence / (label + '.stdout.log')).write_bytes(completed.stdout)
            (evidence / (label + '.stderr.log')).write_bytes(completed.stderr)
            result['commands'][label] = {'command': command, 'returncode': completed.returncode,
                'source_sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                'stdout_sha256': hashlib.sha256(completed.stdout).hexdigest(),
                'stderr_sha256': hashlib.sha256(completed.stderr).hexdigest()}
            if label == 'original':
                require(completed.returncode != 0 and b"cannot convert value of type '[Any]'" in completed.stderr
                        and b'PropertyListSerialization.ReadOptions' in completed.stderr,
                        'Original empty-array call did not reproduce the genuine SDK type mismatch')
            else:
                require(completed.returncode == 0, 'Exact corrected original Foundation expression did not typecheck')
        result['status'] = 'PASS_ORIGINAL_RED_CORRECTED_GREEN_APPLE_SDK27'
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['finished_unix'] = time.time()
        (evidence / 'RESULT.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
        print(json.dumps(result))


if __name__ == '__main__':
    main()
