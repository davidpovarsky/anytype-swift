"""Fail closed if split dispatch changes an original compiler/runtime assertion."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from application_split_transport import require


def verify(root):
    from generate_split_dispatch import generate
    root = Path(root).resolve(strict=True)
    directory = root / 'Tools/OriginalEditor/ApplicationRelease'
    manifest = json.loads((directory / 'SPLIT_DISPATCH_INVERSE.json').read_bytes())
    require(manifest.get('schema') == 'otzaria.original-editor.split-dispatch-inverse/1'
            and manifest.get('original_source') == '4a8049283c41cd72d08f22b66b58f0c2066b0c02'
            and manifest.get('original_path') == 'Tools/OriginalEditor/ApplicationRelease/run_application_debug_requalification.py'
            and manifest.get('historical_frontends_modified') is False,
            'Unreviewed original split-dispatch base')
    raw = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), 'show',
        manifest['original_source'] + ':' + manifest['original_path']], timeout=60)
    require(hashlib.sha256(raw).hexdigest() == manifest['original_sha256']
            and (root / manifest['original_path']).read_bytes() == raw,
            'Historical original compiler frontend changed')
    with tempfile.TemporaryDirectory(prefix='otz-split-inverse-') as tmp:
        tmp = Path(tmp)
        original = tmp / 'original.py'
        original.write_bytes(raw)
        generated = tmp / 'generated'
        actual = generate(original, generated)
        require(actual == manifest, 'Split-dispatch inverse manifest changed')
        for name in ('run_application_split_compiler.py', 'run_application_split_consumer.py', 'run_application_split_finalize.py'):
            require((directory / name).read_bytes() == (generated / name).read_bytes(),
                    'An original compiler/consumer assertion changed in split dispatch: ' + name)
    return {'status': 'PASS_EXACT_ORIGINAL_SPLIT_DISPATCH', 'original_source': manifest['original_source'],
            'original_runtime_suffix_sha256': manifest['original_runtime_suffix_sha256'],
            'historical_frontends_modified': False, 'grants_native_acceptance': False}
