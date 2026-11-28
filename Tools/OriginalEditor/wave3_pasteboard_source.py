"""Admit only the reviewed d609 pasteboard compatibility delta after Wave 1.

The historical Wave 1 validator and document remain byte-identical. Its original
checks are retained below with only the final current-tree comparison bound to
the exact, independently verified successor. No compiler or runtime credit is
granted by this source observation.
"""
import hashlib
import json
from pathlib import Path
import subprocess

from wave1_source import BASE, REVIEWED, RELATIVE, SCHEMA, PRODUCTS, FILES, ADDED
from wave1_source import require, git, validate_document

SUCCESSOR_SOURCE = 'd6090c03b9ac4e5760941e34f4c04478db4ae59f'
SUCCESSOR_PARENT = '1be970356c655bcef3688ddf1d129d5029bbc533'
SUCCESSOR_RELATIVE = 'Tools/OriginalEditor/Wave3/pasteboard_source_adoption.json'
SUCCESSOR_SCHEMA = 'anytype.original-wave3-pasteboard-source-adoption/1'
SUCCESSOR_DOCUMENT_SHA256 = 'd6731415ecd31a071451d542d50521084c721de921bc7f97c996df72ac5cf9d9'
EXACT_FILE = {'path': 'Anytype/Sources/ServiceLayer/Block/Pastboard/PasteboardHelper.swift', 'status': 'M', 'before_blob': '995df1ccf9a3131919d89bb398bed38594cb47f8', 'after_blob': 'e7d115cd681318953bc669a436b72a730114f7ea', 'before_bytes': 6258, 'after_bytes': 6271, 'before_sha256': '1edd18bf419c01fb88f72dcbca367e3417b2b8993394d1d0a3190dcb685b7eb0', 'after_sha256': '0eee42f7036e43d74d82088b2bd21696dc3b248f4430e4c9dfc887bbbc1a60d9'}
WAVE1_VALIDATOR_SHA256 = 'eeeeca52f20a1bf57f019072bdad2b840c4bcd83a7b36f40324554e4b1c12f32'
WAVE1_DOCUMENT_SHA256 = '1f62c61544863cec38562745c81061a9b923b3e0bdb3f1e1137fd9c8d108b534'

def _observe_wave1_after_exact_successor(root, binding, historical_trees=None):
    if binding is None:
        return None
    root = Path(root).resolve()
    document = root / RELATIVE
    require(document.is_file() and not document.is_symlink()
            and document.resolve() == document, "Missing or aliased Wave 1 source adoption")
    raw = document.read_bytes()
    value = json.loads(raw)
    rows = validate_document(value, binding)
    require(hashlib.sha256(raw).hexdigest() == binding["sha256"]
            and git(root, "hash-object", "--", RELATIVE)
                == git(root, "rev-parse", "HEAD:" + RELATIVE),
            "Committed Wave 1 source adoption differs")
    for older, newer in ((BASE, REVIEWED), (REVIEWED, "HEAD")):
        subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor",
                        older, newer], check=True, timeout=60)
    before = {p: git(root, "rev-parse", BASE + ":" + p) for p in PRODUCTS}
    after = {p: git(root, "rev-parse", REVIEWED + ":" + p) for p in PRODUCTS}
    require(before == value["base_product_trees"]
            and (historical_trees is None or before == historical_trees)
            and after == value["reviewed_product_trees"],
            "Wave 1 recorded product trees differ from actual Git objects")
    require(all(before[p] == after[p] for p in ("Anytype/Resources", "Dependencies/Middleware")),
            "Wave 1 continuation changed original resource or native middleware input")
    require(all(name.endswith(".swift") for name in FILES),
            "Wave 1 exact continuation must contain reviewed Swift only")
    require(git(root, "diff", "--name-status", BASE, REVIEWED, "--", *PRODUCTS).splitlines()
            == [("A" if name in ADDED else "M") + "\t" + name for name in FILES],
            "Wave 1 product delta is not the exact reviewed Swift change")
    require({p: git(root, "rev-parse", "HEAD:" + p) for p in PRODUCTS}
            == {p: git(root, "rev-parse", SUCCESSOR_SOURCE + ":" + p) for p in PRODUCTS},
            "Current product tree differs from the exact registered Wave 3 successor")
    require(not git(root, "status", "--porcelain", "--untracked-files=all", "--", *PRODUCTS),
            "Uncommitted or additional Wave 1 product source")
    for row in rows:
        name = row["path"]
        source = root / name
        require(source.is_file() and not source.is_symlink() and source.resolve() == source,
                "Missing or aliased Wave 1 source: " + name)
        data = source.read_bytes()
        require(row["before_blob"] == (None if name in ADDED else git(root, "rev-parse", BASE + ":" + name))
                and row["after_blob"] == git(root, "rev-parse", REVIEWED + ":" + name)
                and git(root, "hash-object", "--", name) == row["after_blob"]
                and len(data) == row["bytes"]
                and hashlib.sha256(data).hexdigest() == row["sha256"],
                "Current Wave 1 source bytes differ: " + name)
    return {"schema": SCHEMA, "base_source": BASE, "reviewed_source": REVIEWED,
            "adoption_sha256": binding["sha256"], "base_product_trees": before,
            "reviewed_product_trees": after, "all_changed_paths": list(FILES),
            "native_acceptance_reused_by_this_document": False,
            "sdk_compiler_and_runtime_acceptance": "NOT_GRANTED_BY_SOURCE_OBSERVATION"}


def validate_successor_document(value, binding):
    require(binding == {"path": SUCCESSOR_RELATIVE, "sha256": SUCCESSOR_DOCUMENT_SHA256,
                        "reviewed_source": SUCCESSOR_SOURCE},
            "Unreviewed exact Wave 3 successor binding")
    require(set(value) == {"schema", "base_source", "immediate_parent", "reviewed_source",
                          "base_product_trees", "reviewed_product_trees", "files", "scope",
                          "native_acceptance_reused_by_this_document"}
            and value["schema"] == SUCCESSOR_SCHEMA and value["base_source"] == REVIEWED
            and value["immediate_parent"] == SUCCESSOR_PARENT
            and value["reviewed_source"] == SUCCESSOR_SOURCE
            and value["scope"] == "SOURCE_ONLY_CURRENT_SDK_QUALIFICATION_REQUIRED"
            and value["native_acceptance_reused_by_this_document"] is False,
            "Wave 3 successor source identity or acceptance scope differs")
    require(set(value["base_product_trees"]) == set(PRODUCTS)
            and set(value["reviewed_product_trees"]) == set(PRODUCTS)
            and value["files"] == [EXACT_FILE],
            "Wave 3 successor exact tree or file closure differs")
    return value["files"]


def observe(root, wave1_binding, binding):
    root = Path(root).resolve()
    # Preserve and authenticate the historical rules themselves, not just a count.
    for relative, expected in (("Tools/OriginalEditor/wave1_source.py", WAVE1_VALIDATOR_SHA256),
                               (RELATIVE, WAVE1_DOCUMENT_SHA256)):
        path = root / relative
        require(path.is_file() and not path.is_symlink() and path.resolve() == path,
                "Missing or aliased historical Wave 1 input")
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected
                and git(root, "hash-object", "--", relative) == git(root, "rev-parse", "HEAD:" + relative),
                "Historical Wave 1 validator or document changed")
    document = root / SUCCESSOR_RELATIVE
    require(document.is_file() and not document.is_symlink() and document.resolve() == document,
            "Missing or aliased Wave 3 source adoption")
    raw = document.read_bytes()
    value = json.loads(raw)
    validate_successor_document(value, binding)
    require(hashlib.sha256(raw).hexdigest() == SUCCESSOR_DOCUMENT_SHA256
            and git(root, "hash-object", "--", SUCCESSOR_RELATIVE)
                == git(root, "rev-parse", "HEAD:" + SUCCESSOR_RELATIVE),
            "Committed Wave 3 source adoption differs")
    for older, newer in ((REVIEWED, SUCCESSOR_PARENT), (SUCCESSOR_PARENT, SUCCESSOR_SOURCE),
                         (SUCCESSOR_SOURCE, "HEAD")):
        subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", older, newer],
                       check=True, timeout=60)
    require(git(root, "rev-parse", SUCCESSOR_SOURCE + "^") == SUCCESSOR_PARENT,
            "Wave 3 successor immediate parent differs")
    before = {p: git(root, "rev-parse", REVIEWED + ":" + p) for p in PRODUCTS}
    parent = {p: git(root, "rev-parse", SUCCESSOR_PARENT + ":" + p) for p in PRODUCTS}
    after = {p: git(root, "rev-parse", SUCCESSOR_SOURCE + ":" + p) for p in PRODUCTS}
    require(before == parent == value["base_product_trees"]
            and after == value["reviewed_product_trees"],
            "Wave 3 recorded product trees differ from actual Git objects")
    require(all(before[p] == after[p] for p in PRODUCTS if p != "Anytype/Sources"),
            "Wave 3 successor changed resources, Modules, framework or native middleware")
    name = EXACT_FILE["path"]
    require(git(root, "diff", "--name-status", REVIEWED, SUCCESSOR_SOURCE, "--", *PRODUCTS).splitlines()
            == ["M\t" + name], "Wave 3 successor product delta is not the exact reviewed file")
    require({p: git(root, "rev-parse", "HEAD:" + p) for p in PRODUCTS} == after,
            "Current product tree differs from the exact Wave 3 successor")
    require(not git(root, "status", "--porcelain", "--untracked-files=all", "--", *PRODUCTS),
            "Uncommitted or additional Wave 3 product source")
    path = root / name
    require(path.is_file() and not path.is_symlink() and path.resolve() == path,
            "Missing or aliased exact pasteboard source")
    original = subprocess.check_output(["git", "-C", str(root), "show", REVIEWED + ":" + name], timeout=60)
    actual = path.read_bytes()
    require(git(root, "rev-parse", REVIEWED + ":" + name) == EXACT_FILE["before_blob"]
            and git(root, "rev-parse", SUCCESSOR_SOURCE + ":" + name) == EXACT_FILE["after_blob"]
            and git(root, "hash-object", "--", name) == EXACT_FILE["after_blob"]
            and len(original) == EXACT_FILE["before_bytes"]
            and hashlib.sha256(original).hexdigest() == EXACT_FILE["before_sha256"]
            and len(actual) == EXACT_FILE["after_bytes"]
            and hashlib.sha256(actual).hexdigest() == EXACT_FILE["after_sha256"],
            "Current pasteboard bytes or before/after blobs differ")
    old = b"PropertyListSerialization.propertyList(from: data, format: nil)"
    new = b"PropertyListSerialization.propertyList(from: data, options: [], format: nil)"
    require(original.count(old) == 1 and actual == original.replace(old, new, 1),
            "Pasteboard source differs beyond the reviewed options argument")
    wave1 = _observe_wave1_after_exact_successor(root, wave1_binding)
    require(wave1["reviewed_product_trees"] == before,
            "Wave 3 successor does not follow the exact historical Wave 1 source")
    successor = {"schema": SUCCESSOR_SCHEMA, "base_source": REVIEWED,
                 "immediate_parent": SUCCESSOR_PARENT, "reviewed_source": SUCCESSOR_SOURCE,
                 "adoption_sha256": SUCCESSOR_DOCUMENT_SHA256, "base_product_trees": before,
                 "reviewed_product_trees": after, "all_changed_paths": [name],
                 "native_acceptance_reused_by_this_document": False,
                 "sdk_compiler_and_runtime_acceptance": "NOT_GRANTED_BY_SOURCE_OBSERVATION"}
    return wave1, successor



COMPOSED_SCHEMA = 'anytype.original-wave1-pasteboard-composed-source/1'


def compose_observations(root, historical, successor):
    """Join already admitted records without changing either historical segment.

    The original native donor reader consumes the current source projection in
    ``wave1_product``. Give that projection its own schema and both complete
    records, while independently checking their exact Git trees and path union.
    This function grants no ABI, compiler, runtime or resource acceptance.
    """
    root = Path(root).resolve()
    before = {p: git(root, 'rev-parse', BASE + ':' + p) for p in PRODUCTS}
    middle = {p: git(root, 'rev-parse', REVIEWED + ':' + p) for p in PRODUCTS}
    after = {p: git(root, 'rev-parse', SUCCESSOR_SOURCE + ':' + p) for p in PRODUCTS}
    expected_historical = {
        'schema': SCHEMA, 'base_source': BASE, 'reviewed_source': REVIEWED,
        'adoption_sha256': WAVE1_DOCUMENT_SHA256, 'base_product_trees': before,
        'reviewed_product_trees': middle, 'all_changed_paths': list(FILES),
        'native_acceptance_reused_by_this_document': False,
        'sdk_compiler_and_runtime_acceptance': 'NOT_GRANTED_BY_SOURCE_OBSERVATION'}
    expected_successor = {
        'schema': SUCCESSOR_SCHEMA, 'base_source': REVIEWED,
        'immediate_parent': SUCCESSOR_PARENT, 'reviewed_source': SUCCESSOR_SOURCE,
        'adoption_sha256': SUCCESSOR_DOCUMENT_SHA256, 'base_product_trees': middle,
        'reviewed_product_trees': after, 'all_changed_paths': [EXACT_FILE['path']],
        'native_acceptance_reused_by_this_document': False,
        'sdk_compiler_and_runtime_acceptance': 'NOT_GRANTED_BY_SOURCE_OBSERVATION'}
    require(historical == expected_historical,
            'Composed source has a different historical Wave 1 record')
    require(successor == expected_successor,
            'Composed source has a different exact pasteboard successor record')
    require(EXACT_FILE['path'] not in FILES,
            'Composed source segments overlap an original Wave 1 path')
    paths = sorted([*FILES, EXACT_FILE['path']])
    require(git(root, 'diff', '--name-status', BASE, SUCCESSOR_SOURCE,
                '--', *PRODUCTS).splitlines()
            == [('A' if name in ADDED else 'M') + '\t' + name for name in paths],
            'Composed source path union differs from the actual complete Git delta')
    require({p: git(root, 'rev-parse', 'HEAD:' + p) for p in PRODUCTS} == after,
            'Composed source current product trees differ from the exact successor')
    return {
        'schema': COMPOSED_SCHEMA, 'base_source': BASE,
        'reviewed_source': SUCCESSOR_SOURCE, 'base_product_trees': before,
        'reviewed_product_trees': after, 'all_changed_paths': paths,
        'adoption_chain': [
            {'path': RELATIVE, 'sha256': WAVE1_DOCUMENT_SHA256},
            {'path': SUCCESSOR_RELATIVE, 'sha256': SUCCESSOR_DOCUMENT_SHA256}],
        'segments': json.loads(json.dumps([historical, successor])),
        'native_acceptance_reused_by_this_document': False,
        'sdk_compiler_and_runtime_acceptance': 'NOT_GRANTED_BY_SOURCE_OBSERVATION'}
