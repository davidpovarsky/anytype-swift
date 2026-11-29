#!/usr/bin/env python3
"""Guard regression fixtures only: no compiler or Release acceptance is granted."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    sys.path.insert(0, str(root / 'Tools/OriginalEditor'))
    sys.path.insert(0, str(root / 'Tools/OriginalEditor/HostedRelease'))
    from release_surface import verify_public_surface
    from framework_profile import TARGET
    raw = (root / 'Tools/OriginalEditor/public_host_contract.json').read_bytes()
    require_sha = 'e32e9a46b7c7cfca96f853819b7363c51c45f52903306e344595c49480c20bf3'
    assert hashlib.sha256(raw).hexdigest() == require_sha
    contract = json.loads(raw)
    symbols, debug = [], []
    for path, facade in contract['facades'].items():
        for components in facade['required']:
            symbol = {'accessLevel': 'public', 'pathComponents': components,
                'location': {'uri': (root / path).as_uri()},
                'identifier': {'precise': 's:' + str(len(TARGET)) + TARGET + '.GUARD_FIXTURE'},
                'spi': facade.get('scope') == 'DEBUG_SIMULATOR_SPI_ONLY'}
            (debug if symbol['spi'] else symbols).append(symbol)
    assert len(symbols) == 276 and len(debug) == 22
    graph = [{'module': {'name': TARGET}, 'symbols': symbols}]
    positive = verify_public_surface(graph, root, contract)
    assert positive['reviewed_host_and_spi_requirements_observed'] == 276
    assert positive['debug_qualification_requirements_absent'] == 22
    cases = [{'case': 'all_current_required_public_declarations', 'status': 'PASS_FIXTURE'}]
    mutations = []
    missing = copy.deepcopy(graph)
    missing[0]['symbols'] = [s for s in missing[0]['symbols'] if s['pathComponents'] !=
        ['AnytypeOriginalEditorAccountSession', 'discoverOriginalAnnotationCopies(sourceLifetime:sourceIsCurrent:)']]
    mutations.append(('missing_new_discovery_method', missing))
    leaked = copy.deepcopy(graph)
    leaked[0]['symbols'].append(debug[0])
    mutations.append(('debug_qualification_leaked', leaked))
    spi = copy.deepcopy(graph)
    spi[0]['symbols'][0]['spi'] = True
    mutations.append(('production_declaration_marked_spi', spi))
    constructor = copy.deepcopy(graph)
    declaration = copy.deepcopy(next(s for s in symbols if s['pathComponents'] == ['AnytypeOriginalAnnotationDiscoveredCopy']))
    declaration['pathComponents'] = ['AnytypeOriginalAnnotationDiscoveredCopy', 'init()']
    constructor[0]['symbols'].append(declaration)
    mutations.append(('unowned_discovery_constructor', constructor))
    for name, value in mutations:
        try:
            verify_public_surface(value, root, contract)
        except (RuntimeError, AssertionError, ValueError) as error:
            cases.append({'case': name, 'status': 'PASS_REJECTED', 'reason': str(error)})
        else:
            raise AssertionError('A malformed Release graph fixture was admitted: ' + name)
    result = {'schema': 'otzaria.hosted-release-guard-fixtures/1', 'status': 'PASS',
        'contract_sha256': require_sha, 'cases': cases, 'compiler_invocations': 0,
        'graphs_are_test_fixtures': True, 'native_acceptance': False, 'sdk_acceptance': False}
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
