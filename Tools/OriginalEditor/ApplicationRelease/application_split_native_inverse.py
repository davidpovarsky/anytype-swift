"""Keep every original native seal predicate while binding the new source."""
import json
from pathlib import Path

from generate_split_native_profile import (PROFILE_NAME, ADDITIONAL_NAME, MANIFEST_NAME,
    PREFIX, derive, original_files, require)


def verify(root, contract):
    directory = Path(root) / PREFIX
    record = json.loads((directory / PROFILE_NAME).read_bytes())
    require(record['source_sha'] == contract['source']['sha']
            and Path(record['compiled_source_observation']['path'])
                == Path(contract['compiler']['evidence']) / 'source-before.json'
            and record['framework_acceptance'] is False,
            'Native binding does not belong to the new actual compiler source')
    additional = json.loads((directory / ADDITIONAL_NAME).read_bytes())
    expected, manifest = derive(original_files(root), record, additional)
    for name, raw in expected.items():
        require((directory / name).read_bytes() == raw,
                'Original native binding, byte profile or seal predicate changed: ' + name)
    return {'status': 'PASS_EXACT_ORIGINAL_NATIVE_PROFILE_ADAPTATION',
            'source_sha': record['source_sha'], 'hanlin_source': record['revision'],
            'manifest': MANIFEST_NAME, 'original_helpers_modified': False,
            'native_seal_predicates_modified': False, 'framework_acceptance': False}
