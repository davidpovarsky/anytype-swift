"""Compare every original control function with its explicit local successor.

Identity metadata and the platform admission are the only permitted changes.
This is source evidence; it never executes a native phase.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
METADATA = {
    "producerSourceCommit":"workflowSourceCommit", "sameOwnedLocalRun":"sameHostedRun",
    "pinkha-current-local-native-phase-receipt-v1":"pinkha-current-hosted-native-phase-receipt-v1",
    "owned-local-apple-host":"genuine-github-actions", "actual_original_local_xcode27":"actual_original_hosted_xcode27",
    "pinkha-current-local-two-arm-native-products-v1":"pinkha-current-hosted-two-arm-native-products-v1",
    "pinkha-current-local-native-original-collection-v1":"pinkha-current-hosted-native-original-collection-v1",
    "/Applications/Xcode.app/Contents/Developer":"/Applications/Xcode_27.app/Contents/Developer",
    "exact_local_xcode27_developer_directory":"exact_original_hosted_xcode27_developer_directory",
    "actual_local_owner_uid":"actual_hosted_owner_uid",
    "native-cold-local-bounded-resource-policy-v1":"native-cold-hosted-bounded-resource-policy-v1",
    "whole_local_owner_deadline":"whole_hosted_owner_deadline",
}


class Metadata(ast.NodeTransformer):
    def visit_Constant(self, node):
        if isinstance(node.value, str) and node.value in METADATA:
            node.value = METADATA[node.value]
        return node


def definitions(tree):
    return {node.name: ast.dump(node, include_attributes=False) for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.ClassDef))}


def compare(original, current, name):
    before = definitions(ast.parse(original))
    # An identical original file is compared literally. Metadata normalization
    # applies only to the six explicitly changed local files.
    tree = ast.parse(current)
    if original != current:
        tree = Metadata().visit(tree)
    after = definitions(tree)
    changed = sorted(key for key in before if before[key] != after.get(key))
    added = sorted(set(after) - set(before))
    if changed != (["admit"] if name == "hosted_native_inputs.py" else []):
        raise ValueError("changed_original_product_or_build_function:" + name + ":" + repr(changed))
    if added != (["validate_local_lease"] if name == "hosted_native_inputs.py" else []):
        raise ValueError("unexpected_local_function:" + name + ":" + repr(added))
    return {"name":name, "original":{"bytes":len(original), "sha256":hashlib.sha256(original).hexdigest()},
            "current":{"bytes":len(current), "sha256":hashlib.sha256(current).hexdigest()},
            "byteExact":original == current, "originalFunctionCount":len(before),
            "functionsEqualAfterDeclaredIdentityMetadata":sorted(set(before)-set(changed)),
            "changedExecutableFunctionBodies":changed, "addedLocalAdmissionFunctions":added}


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--original-directory", type=Path)
    group.add_argument("--git-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    basis = json.loads((ROOT/"CI-BASIS.json").read_bytes())
    rows = []
    for name, pin in sorted(basis["controls"].items()):
        if args.git_dir:
            original = subprocess.check_output(["git", "--git-dir", str(args.git_dir), "show",
                basis["publicationCommit"] + ":Tools/AnyEngineValidation/v3_unified_native_20261213/controls/" + name])
        else:
            original = (args.original_directory/name).read_bytes()
        if len(original) != pin["bytes"] or hashlib.sha256(original).hexdigest() != pin["sha256"]:
            raise ValueError("original_source_pin:" + name)
        rows.append(compare(original, (ROOT/"controls"/name).read_bytes(), name))
    result = {"schema":"pinkha-native-local-source-conservation-v1", "originalCICommit":basis["publicationCommit"],
              "originalControlCount":13, "byteExactControls":sum(r["byteExact"] for r in rows),
              "declaredIdentityMetadataReplacements":METADATA, "controls":rows,
              "sourceConservation":"PASS", "AppleCompiler":"NOT_RUN", "Mac":"NOT_ENTERED"}
    with args.output.open("x") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"sourceConservation":"PASS", "controls":len(rows),
                      "byteExactControls":result["byteExactControls"]}))


if __name__ == "__main__":
    main()
