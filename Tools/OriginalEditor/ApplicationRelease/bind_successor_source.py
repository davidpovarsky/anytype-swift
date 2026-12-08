"""Intake a complete genuine Hanlin tuple into the original Anytype source route.

All inputs must exist and authenticate through the original SDK preparer before
this can finish. No product implementation, dependency lock or native ABI scope
is changed. The caller commits/reviews the concrete result before native work.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

SOURCE_BASE = 'f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
OLD_SDK = '50b69740252c519d46a46ec0e766b17cf25c8064'
OLD_BRANCH = 'otz/original-editor-application50b-82e3b3e5'
NEW_BRANCH = 'otz/original-editor-app-successor-475cf768'
SCOPE_BASE = '04e0ab2c916542597a40f3a84669cee7fc44d529'
EQUAL_SCOPES = ('Anytype/Resources', 'Dependencies/Middleware', 'Modules/ProtobufMessages',
    'OriginalEditorFramework', 'Tools/OriginalEditor/ABIPinnedWrapper',
    'Tools/OriginalEditor/build_current_import_abi.py', 'Tools/OriginalEditor/fresh_swift_input.py',
    'Tools/OriginalEditor/import_abi_input.py', 'Tools/OriginalEditor/reused_abi_history.py',
    'Tools/PinkhaNativeDerived')


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def git(root, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args], timeout=120).strip()


def regular(path):
    path = Path(path)
    require(path.is_absolute() and path.is_file() and not path.is_symlink()
            and path.resolve(strict=True) == path, 'Missing or aliased original tuple input')
    return path.read_bytes()


def replace_once(raw, before, after):
    require(raw.count(before.encode()) == 1, 'Original source binding has an ambiguous edit')
    return raw.replace(before.encode(), after.encode(), 1)


def prepare(args):
    root, evidence, sdk = args.root, args.evidence, args.sdk_source
    require(root.is_absolute() and root.resolve(strict=True) == root and not root.is_symlink()
            and git(root, 'rev-parse', 'HEAD').decode() == SOURCE_BASE
            and git(root, 'branch', '--show-current').decode() == NEW_BRANCH
            and not git(root, 'status', '--porcelain') and not evidence.exists(),
            'Source intake requires its exact clean independently owned new checkout')
    require(re.fullmatch('[0-9a-f]{40}', args.validator_revision), 'Unreviewed validator revision')
    contract_raw, proof_raw, validator_raw = map(regular, (args.contract, args.proof, args.validator))
    contract, proof = json.loads(contract_raw), json.loads(proof_raw)
    revision = git(sdk, 'rev-parse', 'HEAD').decode()
    tree = git(sdk, 'rev-parse', 'HEAD^{tree}').decode()
    require(revision != OLD_SDK and not git(sdk, 'diff', '--name-only', 'HEAD')
            and revision == contract['revision'] == proof['revision']
            and tree == contract['tree'] == proof['tree']
            and proof['contractSHA256'] == sha(contract_raw)
            and proof['nativeAcceptance'] is False and proof['originalAppAdmission'] is False
            and isinstance(proof['inventory'], dict) and len(proof['inventory']) > 0,
            'Only the actual complete new source/native inventory may be bound')
    validator_root = args.validator.parents[2]
    validator_path = 'Scripts/CI/hanlin_application_source.py'
    require(args.validator == validator_root / validator_path
            and git(validator_root, 'show', args.validator_revision + ':' + validator_path) == validator_raw.strip(),
            'Original source validator differs from its reviewed Git blob')
    names = [
        'Tools/Hanlin/application-sdk50b.inputs.json',
        'Tools/Hanlin/application-sdk50b.lock.json',
        'Tools/Hanlin/application-sdk50b.source-contract.json',
        'Tools/OriginalEditor/ApplicationSDK50b/source-transition.json',
        'Tools/OriginalEditor/ApplicationSDK50b/project-composition.json',
        'Tools/OriginalEditor/application_source_transition.py',
        'Tools/OriginalEditor/application_local_execution.py',
        'Tools/OriginalEditor/application_control_adaptation.py',
        'Tools/OriginalEditor/ApplicationSDK50b/CONTROL_ADAPTATION.json',
    ]
    old = {name: regular(root / name) for name in names}
    new = copy.deepcopy(old)
    pin = json.loads(old[names[0]])
    require(pin['revision'] == OLD_SDK and pin['products'] == contract['products'] == proof['products']
            and len(pin['products']) == 15 and pin['nativeEditorAcceptance'] is False
            and pin['fullApplicationAcceptance'] is False,
            'The same complete original15 product selection must remain')
    catalog = regular(sdk / 'docs/native-artifacts.json')
    installer = regular(sdk / 'Scripts/SDK/install.py')
    require(git(sdk, 'show', revision + ':docs/native-artifacts.json') == catalog.strip()
            and git(sdk, 'show', revision + ':Scripts/SDK/install.py') == installer.strip(),
            'Original catalog or installer is not its new source Git blob')
    pin.update(revision=revision, tree=tree, sourceContractSHA256=sha(contract_raw),
               originalApplicationProofSHA256=sha(proof_raw), nativeCatalogSHA256=sha(catalog),
               originalInstallerSHA256=sha(installer))
    pin['sourceValidator'].update(commit=args.validator_revision, sha256=sha(validator_raw))
    new[names[0]], new[names[1]], new[names[2]] = encoded(pin), encoded({'revision': revision, 'products': pin['products']}), contract_raw
    transition = json.loads(old[names[3]])
    require(transition['hanlin_source'] == OLD_SDK and transition['package_pin_count'] == 79,
            'Original source composition differs')
    transition['hanlin_source'] = revision
    new[names[3]] = encoded(transition)
    composition = json.loads(old[names[4]])
    require(composition['sdkSource'] == OLD_SDK and composition['SDKModified'] is False,
            'Original project dependency composition differs')
    composition['sdkSource'] = revision
    new[names[4]] = encoded(composition)
    source = replace_once(old[names[5]], 'BRANCH = "' + OLD_BRANCH + '"', 'BRANCH = "' + NEW_BRANCH + '"')
    source = replace_once(source, 'SDK = "' + OLD_SDK + '"', 'SDK = "' + revision + '"')
    source = replace_once(source, '== 27532,', '== ' + str(len(proof['inventory'])) + ',')
    new[names[5]] = source
    old_branch = "LOCAL_BRANCHES = ('" + OLD_BRANCH + "',)"
    new_branch = "LOCAL_BRANCHES = ('" + NEW_BRANCH + "',)"
    new[names[6]] = replace_once(old[names[6]], old_branch, new_branch)
    new[names[7]] = replace_once(old[names[7]], 'BRANCH="' + OLD_BRANCH + '"', 'BRANCH="' + NEW_BRANCH + '"')
    adaptation = json.loads(old[names[8]])
    require(adaptation['branch'] == OLD_BRANCH and len(adaptation['files']) == 4,
            'Original four control inverses differ')
    adaptation['branch'] = NEW_BRANCH
    row = adaptation['files'][names[6]]
    edits = [edit for edit in row['edits'] if edit['after'] == old_branch]
    require(len(edits) == 1, 'Ambiguous original local branch adaptation')
    edits[0]['after'] = new_branch
    row['adapted_sha256'] = sha(new[names[6]])
    new[names[8]] = encoded(adaptation)
    scopes = {}
    for scope in EQUAL_SCOPES:
        before_scope = git(root, 'rev-parse', SCOPE_BASE + ':' + scope).decode()
        current = git(root, 'rev-parse', 'HEAD:' + scope).decode()
        require(before_scope == current and not git(root, 'diff', '--name-only', 'HEAD', '--', scope),
                'Original native ABI scope differs: ' + scope)
        scopes[scope] = current
    evidence.mkdir(parents=True, exist_ok=False)
    for name, raw in old.items():
        retained = evidence / 'original-inputs' / name
        retained.parent.mkdir(parents=True, exist_ok=True)
        retained.write_bytes(raw)
    result = {'status': 'FAIL', 'source_base': SOURCE_BASE, 'source_branch': NEW_BRANCH,
        'source_root': str(root), 'hanlin_source': revision, 'hanlin_tree': tree,
        'complete_inventory_entries': len(proof['inventory']), 'original15_products': pin['products'],
        'original10_abi_scopes_equal': scopes, 'sdk_qualified': False,
        'inputs': {str(p): {'bytes': len(raw), 'sha256': sha(raw)} for p, raw in
                   [(args.contract, contract_raw), (args.proof, proof_raw), (args.validator, validator_raw)]},
        'changes': {name: {'before_sha256': sha(old[name]), 'after_sha256': sha(new[name])}
                    for name in names if old[name] != new[name]}}
    try:
        for name, raw in new.items():
            require(regular(root / name) == old[name], 'Source changed during tuple binding')
            (root / name).write_bytes(raw)
        sys.path[:0] = [str(root / 'Tools/Hanlin'), str(args.validator.parent), str(root / 'Tools/OriginalEditor')]
        original = runpy.run_path(str(root / 'Tools/Hanlin/prepare_application_sdk.py'))
        original['inputs'](args.validator, args.proof, sdk)
        inverse = runpy.run_path(str(root / 'Tools/OriginalEditor/application_control_adaptation.py'))['verify'](root)
        require(set(git(root, 'diff', '--name-only', 'HEAD').decode().splitlines()) == set(result['changes']),
                'Source changes exceed the explicit original input tuple')
        result.update(status='ORIGINAL_TUPLE_AND_FOUR_CONTROL_INVERSES_PASS_NOT_COMMITTED', control_inverse=inverse)
        return result
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error))
        raise
    finally:
        (evidence / 'RESULT.json').write_bytes(encoded(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    for name in ('root', 'evidence', 'sdk-source', 'contract', 'proof', 'validator'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--validator-revision', required=True)
    print(json.dumps(prepare(parser.parse_args()), indent=2))
