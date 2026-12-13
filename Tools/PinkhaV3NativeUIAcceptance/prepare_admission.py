#!/usr/bin/env python3
"""Compose a new NativeApp invocation from actual V3 producer evidence.

The existing Stage1 admission supplies only the unchanged App/dependency pins and
toolchain. Its Stage1 test selection, startup fixture and UI producer are never
substituted for NativeApp inputs. Neither historical receipt is edited.
"""
from pathlib import Path
import argparse
import copy
import sys
sys.dont_write_bytecode = True
import native_ui as native
current = native.current


def main():
    current.require_current_python()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-admission", type=Path, required=True)
    parser.add_argument("--base-admission-sha256", required=True)
    parser.add_argument("--native-ui-build", type=Path, required=True)
    parser.add_argument("--ui-source", required=True)
    parser.add_argument("--stage", choices=sorted(native.reviewed_selectors()), required=True)
    parser.add_argument("--appearance", choices=("light", "dark"), required=True)
    parser.add_argument("--resource-limits", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base_raw = current.raw(args.base_admission)
    current.require(current.sha(base_raw) == args.base_admission_sha256, "original base admission changed")
    base = current.decode(base_raw)
    current.require(base.get("schema") == "pinkha-combined-host-acceptance-admission-v1"
                    and base.get("producerKind") == "PINKHA_SHIRA_V3", "actual V3 App admission required")
    app = base["builds"]["app"]
    current.validate_terminal_build(current.decode(current.pinned(app["process"])), current.decode(current.pinned(app["result"])),
                                    commit=base["sourceCommit"], kind="app")
    root = args.native_ui_build
    current.require(root.is_absolute() and root.resolve() == root, "unaliased actual NativeApp UI build required")
    process, result = (current.decode(current.raw(root / name)) for name in ("process.json", "RESULT.json"))
    observed = native.validate_ui_terminal(process, result, args.ui_source)
    current.require(process.get("appSource") == base["sourceCommit"] == result.get("appSource"), "NativeApp runner targets another App")
    paths = {"process": "process.json", "result": "RESULT.json", "log": "xcodebuild.log",
             "sourceBefore": "source-inventory-before.json", "sourceAfter": "source-inventory-after.json",
             "productInventory": "product-inventory.json", "producerCode": "producer.py", "environment": "build-environment.json"}
    ui = {key: native.pin(root / value) for key, value in paths.items()}
    descriptor = Path(result["xctestrun"][0])
    current.require(descriptor.parent == Path(observed["derivedData"]) / "Build/Products", "original UI descriptor escaped producer Products")
    ui.update(descriptorRelativePath=descriptor.name, descriptorSHA256=current.digest(descriptor))
    value = {key: copy.deepcopy(base[key]) for key in (
        "sourceRoot", "sourceCommit", "executionEnvironment", "producerKind", "buildConfiguration", "toolchain", "dependencies")}
    value.update(schema="pinkha-v3-native-ui-admission-v1", uiSourceCommit=args.ui_source, stage=args.stage,
                 deviceType="com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB", deviceFamily="ipad",
                 appLanguage="he", appearance=args.appearance,
                 resourceLimits=current.validate_limits(current.decode(current.raw(args.resource_limits))),
                 builds={"app": copy.deepcopy(app), "ui": ui}, originalAppAdmission=native.pin(args.base_admission))
    current.require(args.output.is_absolute() and args.output.parent.resolve() == args.output.parent and not args.output.exists(),
                    "fresh absolute admission file required")
    current.write(args.output, value)
    print(current.json.dumps({"admission": str(args.output), "sha256": current.digest(args.output),
                              "stage": args.stage, "acceptance": "NOT_RUN"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
