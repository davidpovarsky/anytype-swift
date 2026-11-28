#!/usr/bin/env python3
"""Import-only C16 qualification correction and complete method admission.

The caller must first admit the unchanged published N64+queue+C16 union. This
module reads only fixed public assets through its supplied pinned reader. It
does not install source, launch processes, touch cache, open a native account,
or infer a resource/release grant. One first-DB deferred close is the sole
qualification-source change; production and all sixteen parent names remain.
"""
import json
from pathlib import Path
import re

SDK_PREFIX = '.runtime-artifacts/sdk-source/'
PATH = ".runtime-artifacts/sdk-source/internal/migrationintent/rendition_test.go"
BEFORE = json.loads("{\"gitBlob\":\"508f90840de6eb17daabbf5a1b6d11b3aa5dd4d9\",\"bytes\":10457,\"sha256\":\"6ba8070ead5e322d8ed4239bdefd6d7c9fae79d5ef3d3dc9d0a1ee6f79f6e52f\"}")
AFTER = json.loads("{\"bytes\":10477,\"sha256\":\"6bd0fc13f8e130823479cb6e81097a58ac6320042d8232135d79d5c437005bcc\",\"gitBlob\":\"a893fa0d590adb3a119f9503e32d98a9e9a50b67\"}")
OLD_QUAL = json.loads("{\"gitBlob\":\"8eec06322c734b760e5e5c1e956b24217e69f92e\",\"bytes\":377878,\"sha256\":\"9170a3c1e61d68241aa72019c327751703323d2003da90c1f47e1aa67ebb9ac9\"}")
OLD_SDK = json.loads("{\"gitBlob\":\"ce6d9d169d1da5121c0c71b49f5215c3c7c1af72\",\"bytes\":150411,\"sha256\":\"e82e95ddb4bc66303e5d0be3183dc4ad55bc8d4b1dc654116c164546254aad5c\"}")
ASSETS = json.loads("{\"METHOD_SELECTION.json\":{\"path\":\"METHOD_SELECTION.json\",\"gitBlob\":\"9641d369783b7a5189ba692c41e02f9dc6de16e7\",\"bytes\":21609,\"sha256\":\"89470b880535d80cecbf637abd9e302ec053e17a864b1b88929b3ddbe284b867\",\"mode\":384},\"maps/native-qualification-source.json\":{\"path\":\"maps/native-qualification-source.json\",\"gitBlob\":\"46799bd8d8b9720141483547cb613dc45cc75dc9\",\"bytes\":377878,\"sha256\":\"6e15091ff57b069006aaf983ff71d4518ccdc9fc798208e075ad888cbfda9f29\",\"mode\":384},\"maps/sdk-qualification-source.json\":{\"path\":\"maps/sdk-qualification-source.json\",\"gitBlob\":\"2a38268123de0d212d1dc0617400cf9b44143d49\",\"bytes\":150411,\"sha256\":\"bc4781e842fa18669fbcde2e09b59debeb2ff77d2b019ee2e22e8adac15b0307\",\"mode\":384},\"corrections/ledger-close/rendition_test.go\":{\"bytes\":10477,\"sha256\":\"6bd0fc13f8e130823479cb6e81097a58ac6320042d8232135d79d5c437005bcc\",\"gitBlob\":\"a893fa0d590adb3a119f9503e32d98a9e9a50b67\",\"mode\":384},\"corrections/ledger-close/proof.json\":{\"gitBlob\":\"4221dd5b4721f021a4676b2c452cc464849c5bb1\",\"bytes\":1932,\"sha256\":\"e526b640a010e789a92bf5b4d84357c6a4dadafe83d25e194064e4ea99d3b0ba\",\"mode\":384}}")
OLD_LITERAL = "\t\t\tdb, s := openTestStore(t, path)\n\t\t\toriginal := renditionLedgerOriginal(t, s)"
NEW_LITERAL = "\t\t\tdb, s := openTestStore(t, path)\n\t\t\tdefer db.Close()\n\t\t\toriginal := renditionLedgerOriginal(t, s)"
EXPECTED_PRODUCTION = {'bytes': 374407, 'sha256': 'bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805'}
EXPECTED_SDK_PRODUCTION = {'bytes': 149267, 'sha256': '8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d'}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def byte_row(row):
    return {key: row[key] for key in ('bytes', 'sha256')}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True)+'\n').encode()


def projected_sdk(value):
    return {kind: {name[len(SDK_PREFIX):]: row for name, row in value[kind].items()
                   if name.startswith(SDK_PREFIX)} for kind in ('files', 'modes')}


def admit(admitted, asset_root, pin, identity, result):
    asset_root = Path(asset_root)
    raw = {}
    for name, row in ASSETS.items():
        require(name and not name.startswith('/') and '..' not in Path(name).parts,
                'closed fixed C16 qualification asset')
        body = pin(asset_root/name, row['sha256'], row['bytes'], mode=row['mode'])
        require(identity(body) == byte_row(row), 'whole exact C16 asset')
        raw[name] = body
    prior = admitted['candidate']
    production = admitted['production']
    require(set(prior) == set(production) == {'files', 'modes'} and
            set(prior['files']) == set(prior['modes']) and len(prior['files']) == 1670 and
            len(production['files']) == 1656 and
            identity(canonical(prior)) == byte_row(OLD_QUAL) and
            identity(canonical(projected_sdk(prior))) == byte_row(OLD_SDK) and
            identity(canonical(production)) == EXPECTED_PRODUCTION and
            identity(canonical(projected_sdk(production))) == EXPECTED_SDK_PRODUCTION,
            'the exact entire frozen union must precede the C-only test correction')
    before_raw = admitted['overlay'][PATH]
    after_raw = raw['corrections/ledger-close/rendition_test.go']
    require(identity(before_raw) == byte_row(BEFORE) and identity(after_raw) == byte_row(AFTER) and
            prior['files'][PATH] == byte_row(BEFORE) and prior['modes'][PATH] == 0o600 and
            PATH not in production['files'] and PATH not in production['modes'],
            'unchanged production and exact qualification-only predecessor')
    old = OLD_LITERAL.encode()
    new = NEW_LITERAL.encode()
    require(before_raw.count(old) == 1 and after_raw.count(new) == 1 and
            before_raw.replace(old, new, 1) == after_raw and
            after_raw.replace(new, old, 1) == before_raw,
            'one entire forward and inverse fixture cleanup edit, with all other bytes exact')
    expected = json.loads(json.dumps(prior))
    expected['files'][PATH] = byte_row(AFTER)
    candidate = json.loads(raw['maps/native-qualification-source.json'])
    sdk = json.loads(raw['maps/sdk-qualification-source.json'])
    require(candidate == expected and projected_sdk(candidate) == sdk and
            len(candidate['files']) == 1670 and len(sdk['files']) == 766,
            'one-row full-map forward and entire SDK projection')
    inverse = json.loads(json.dumps(candidate))
    inverse['files'][PATH] = byte_row(BEFORE)
    require(inverse == prior and identity(canonical(inverse)) == byte_row(OLD_QUAL) and
            identity(canonical(projected_sdk(inverse))) == byte_row(OLD_SDK),
            'whole original native/SDK map inverse, not a changed-row-only comparison')
    overlay = dict(admitted['overlay'])
    overlay[PATH] = after_raw
    require(set(overlay) == set(admitted['overlay']) and
            all(identity(body) == candidate['files'][name] for name, body in overlay.items()),
            'complete final overlay identities with no new production/path adoption')

    selected = json.loads(raw['METHOD_SELECTION.json'])
    require(selected['schema'] == 'pinkha-c-native-rendition16-runtime-selection-v1' and
            selected['status'] == 'SOURCE_ONLY_NOT_RUN' and
            selected['parents'] == 16 and selected['children'] == 101 and
            selected['runPassEvents'] == 117 and len(selected['groups']) == 4,
            'exact source-only C16 parent/child selection')
    expected_counts = [(4, 15), (4, 24), (4, 10), (4, 52)]
    expected_packages = [
        ('private-ledger', '.runtime-artifacts/sdk-source', './internal/migrationintent',
         'github.com/anyproto/any-sync-sdk/internal/migrationintent'),
        ('signed-native-guard', '.runtime-artifacts/sdk-source', './internal/commitguard',
         'github.com/anyproto/any-sync-sdk/internal/commitguard'),
        ('real-native-and-peer', '.', './internal/pinkha/migrationnative',
         'github.com/anyproto/any/internal/pinkha/migrationnative'),
        ('bound-http', '.', './internal/server', 'github.com/anyproto/any/internal/server')]
    seen, parent_names = set(), set()
    for group, counts, package in zip(selected['groups'], expected_counts, expected_packages):
        require(tuple(group[key] for key in ('kind', 'root', 'package', 'packageImport')) == package and
                (group['parents'], group['children']) == counts and
                candidate['files'][group['path']] == byte_row(group['source']),
                'each selected current source and its exact package attribution')
        body = overlay[group['path']]
        require(identity(body) == byte_row(group['source']), 'complete selected Go body')
        names = re.findall(r'^func (Test[^ (]+)\(t \*testing\.T\)', body.decode('utf-8'), re.M)
        parents = group['selectedTopLevelMethods']
        require(names == parents and len(parents) == 4 and
                group['runRegex'] == '^('+'|'.join(parents)+')$',
                'all and only four declared top-level methods in each new test file')
        tests = []
        for parent in parents:
            require(parent not in parent_names, 'disjoint C parents')
            parent_names.add(parent)
            tests.append(parent)
            tests.extend(parent+'/'+child for child in selected['subcases'].get(parent, ()))
        require(tests == group['expectedTests'] and len(tests) == len(set(tests)) == sum(counts),
                'complete finite named children under exact parents')
        for name in tests:
            key = (group['packageImport'], name)
            require(key not in seen, 'no duplicate selected event')
            seen.add(key)
    require(len(parent_names) == 16 and len(seen) == 117 and
            selected['requirements']['oldMethodsSelected'] == [] and
            selected['requirements']['queue10Reexecuted'] ==
                selected['requirements']['native64Selected'] == 0,
            'C117 events are not E117, N64 or accepted queue10 replay')
    proof = {
        'schema': 'pinkha-c-native16-qualification-correction-admission-v1',
        'originalPublishedUnionUnchanged': True,
        'changedQualificationPath': PATH, 'before': BEFORE, 'after': AFTER,
        'wholeSourceForwardAndInverse': True, 'wholeNativeAndSDKMapInverse': True,
        'productionMapUnchanged': True, 'sourceFiles': 1670, 'sdkSourceFiles': 766,
        'productionFiles': 1656, 'sdkProductionFiles': 761,
        'selectedParents': 16, 'selectedChildren': 101, 'selectedEvents': 117,
        'newEventsExecutedByAdmission': 0, 'assets': ASSETS}
    result['renditionQualificationCorrection'] = proof
    result['renditionSourceSelection'] = selected
    manifest = {
        'schema': 'pinkha-c-native16-corrected-qualification-source-manifest-v1',
        'status': 'SOURCE_COMPOSED_REQUIRES_ACTUAL_C16_QUALIFICATION',
        'publishedUnionManifest': admitted['manifest'], 'qualificationCorrection': proof}
    return dict(admitted, candidate=candidate, overlay=overlay, manifest=manifest,
                renditionSelection=selected)
