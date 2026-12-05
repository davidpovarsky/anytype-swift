#!/usr/bin/env python3
"""Exercise the actual immutable input seam without native compilation."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tempfile

def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ("validator", "original-proof", "sdk-source", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    api = runpy.run_path(str(Path(__file__).with_name("prepare_application_sdk.py")))
    results = []
    def check(name, call, expected=None):
        try:
            value = call()
            if expected is not None:
                raise AssertionError("A prohibited input was accepted")
            results.append({"case": name, "status": "PASS"})
            return value
        except ValueError as error:
            if expected is None or expected not in str(error):
                raise
            results.append({"case": name, "status": "PASS_REJECTED", "error": str(error)})
    original = (args.validator, args.original_proof, args.sdk_source)
    context = check("actual_original_public_source_and_complete_profile",
                    lambda: api["inputs"](*original))
    assert context[0]["revision"] == "50b69740252c519d46a46ec0e766b17cf25c8064"
    assert len(context[0]["products"]) == 15
    assert len(context[3]["inventory"]) == 27532
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="intake-controls-", dir=args.output.parent) as temp:
        folder = Path(temp)
        validator = folder / "altered-validator.py"
        validator.write_bytes(args.validator.read_bytes() + b"\n# changed\n")
        check("reject_altered_original_validator",
              lambda: api["inputs"](validator, args.original_proof, args.sdk_source),
              "Original source validator bytes differ")
        proof = folder / "altered-proof.json"
        proof.write_bytes(args.original_proof.read_bytes() + b"\n")
        check("reject_changed_complete_proof_bytes",
              lambda: api["inputs"](args.validator, proof, args.sdk_source),
              "Original source contract or complete proof differs")
        alias = folder / "aliased-sdk"
        alias.symlink_to(args.sdk_source, target_is_directory=True)
        check("reject_aliased_sdk_source",
              lambda: api["inputs"](args.validator, args.original_proof, alias),
              "An original intake input is aliased")
        altered_pin = dict(context[0])
        altered_pin["products"] = altered_pin["products"][:-1]
        pin = folder / "changed-products.json"
        pin.write_text(json.dumps(altered_pin))
        original_input = api["inputs"].__globals__["INPUT"]
        api["inputs"].__globals__["INPUT"] = pin
        try:
            check("reject_changed_selected_product_set",
                  lambda: api["inputs"](*original),
                  "Original application source/profile tuple differs")
        finally:
            api["inputs"].__globals__["INPUT"] = original_input
    receipt = {"status": "PASS", "passed": len(results), "failed": 0,
               "nativeBuilds": 0, "nativeEditorAcceptance": False,
               "scope": "ACTUAL_INPUT_AUTHENTICATION_AND_NEGATIVE_CONTROLS",
               "cases": results,
               "preparerSHA256": hashlib.sha256(
                   Path(__file__).with_name("prepare_application_sdk.py").read_bytes()).hexdigest()}
    args.output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, indent=2, sort_keys=True))
if __name__ == "__main__":
    main()
