"""Admit only the observed Apple-signed Xcode27.2 bitcode-strip successor.

The original device input/output and semantic pins are unchanged. This observes
the packaging tool; it grants no compiler, SDK, runtime or App Store acceptance.
"""
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICY = HERE / 'application-bitcode-strip-xcode272.json'
POLICY_SHA256 = '01220a54eea9627f05567051b35068f63ca0df80c84671a940a6b5e567941e87'


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_policy():
    require(POLICY.is_file() and not POLICY.is_symlink(), 'Missing reviewed Apple tool policy')
    raw = POLICY.read_bytes()
    require(digest(raw) == POLICY_SHA256, 'Reviewed Apple tool policy changed')
    value = json.loads(raw)
    require(value['schema'] == 'otzaria.apple-bitcode-strip-xcode272-tool/1'
            and value['new_native_acceptance'] is False
            and value['original_semantic_checks_unchanged'] is True,
            'Unreviewed Apple tool successor scope')
    observed = HERE / value['observation']['path']
    require(observed.is_file() and not observed.is_symlink()
            and digest(observed.read_bytes()) == value['observation']['sha256'],
            'Actual Apple transformation observation changed')
    proof = json.loads(observed.read_bytes())
    require(proof['status'] == 'PASS_EXACT_HISTORICAL_OUTPUT_AND_UNCHANGED_SEMANTIC_VERIFIER'
            and proof['actual_tool']['apple_requirement_verified'] is True
            and {key: proof['actual_tool'][key] for key in ('path', 'bytes', 'sha256')}
                == value['actual_tool']
            and proof['historical_tool'] == value['historical_tool']
            and proof['original_arm64'] == value['original_arm64']
            and proof['stripped_arm64'] == value['stripped_arm64']
            and proof['semantic_helper']['sha256'] == value['semantic_helper']['sha256']
            and proof['native_compiles'] == 0 and proof['sdk_or_app_acceptance'] is False,
            'Apple successor lacks its actual unchanged-output observation')
    return value


def validate_tool_identity(root, tool, tool_identity, packaging, evidence, command):
    # Preserve the original exact historical route without broadening it.
    if tool_identity == packaging['apple_bitcode_strip']:
        return None
    policy = read_policy()
    root, tool = Path(root), Path(tool)
    require(packaging['apple_bitcode_strip'] == policy['historical_tool']
            and packaging['original_arm64'] == policy['original_arm64']
            and packaging['stripped_arm64'] == policy['stripped_arm64'],
            'Apple successor cannot replace original input or output pins')
    require(str(tool) == policy['actual_tool']['path']
            and tool.resolve(strict=True) == tool and not tool.is_symlink()
            and tool_identity == {key: policy['actual_tool'][key] for key in ('bytes', 'sha256')}
            and {'bytes': tool.stat().st_size, 'sha256': digest(tool.read_bytes())} == tool_identity
            and os.environ.get('DEVELOPER_DIR') == policy['developer_dir'],
            'Apple successor tool/path/toolchain is not the reviewed actual installation')
    helper = root / policy['semantic_helper']['path']
    require(helper.is_file() and not helper.is_symlink()
            and digest(helper.read_bytes()) == policy['semantic_helper']['sha256'],
            'Original bitcode semantic verifier changed')
    xcode = command(['xcodebuild', '-version'], root, evidence,
                    'native-device-libssh2-reviewed-tool-xcode', 30).strip()
    require(xcode == policy['xcode'], 'Apple packaging toolchain version changed')
    command(['codesign', '--verify', '--strict', '-R', policy['apple_requirement'], str(tool)],
            root, evidence, 'native-device-libssh2-reviewed-tool-signature', 30)
    require({'bytes': tool.stat().st_size, 'sha256': digest(tool.read_bytes())} == tool_identity,
            'Apple tool changed during actual signature observation')
    return {'schema': policy['schema'], 'policy_sha256': POLICY_SHA256,
            'actual_transformation_observation_sha256': policy['observation']['sha256'],
            'historical_tool': policy['historical_tool'], 'actual_tool': policy['actual_tool'],
            'xcode': xcode, 'apple_requirement_verified': True,
            'original_input_and_output_pins_unchanged': True,
            'original_semantic_verifier_sha256': policy['semantic_helper']['sha256'],
            'new_native_acceptance': False}
