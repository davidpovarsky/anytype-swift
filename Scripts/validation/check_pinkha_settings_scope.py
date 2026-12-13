#!/usr/bin/env python3
"""Run the original Settings request tests against exact production declarations.

This is a focused Foundation-only request-routing check. It does not claim
application, UIKit lifecycle, native account, device or release acceptance.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def declaration(text: str, marker: str) -> str:
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    for cursor in range(opening + 1, len(text)):
        depth += (text[cursor] == "{") - (text[cursor] == "}")
        if depth == 0:
            return text[start:cursor + 1]
    raise ValueError("Unclosed declaration: " + marker)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--emit-only", type=Path)
    args = parser.parse_args()
    files = {
        "owner": "Anytype/Sources/Pinkha/Bootstrap/PinkhaEngineSceneView.swift",
        "selection": "Anytype/Sources/Pinkha/Migration/PinkhaHeartSourceSelection.swift",
        "tests": "AnytypeTests/PinkhaEngineSettingsRoutingTests.swift",
    }
    texts = {key: (args.source_root / path).read_text() for key, path in files.items()}
    declarations = [declaration(texts["owner"], marker) for marker in (
        "enum PinkhaAppEngine:", "enum PinkhaEngineSettingsAction:", "struct PinkhaEngineSettingsRequest {"
    )]
    selection = declaration(texts["selection"], "struct PinkhaHeartSourceSelection:")
    # The original value fields are sufficient: these tests pass source:nil and
    # do not exercise the app's authenticated selection producer.
    declarations.insert(1, selection[:selection.index("    @MainActor")] + "}")
    names = re.findall(r"func (test\w+)\(\)", texts["tests"])
    if len(names) != 5:
        raise ValueError("Unexpected original test method inventory")
    methods = [declaration(texts["tests"], "func " + name + "()") for name in names]
    assertion_count = sum(method.count("XCTAssert") for method in methods)
    for index, method in enumerate(methods):
        methods[index] = method.replace("XCTAssertTrue(", "check(true, ").replace("XCTAssertFalse(", "check(false, ")
    if any("XCTAssert" in method for method in methods):
        raise ValueError("Unsupported assertion in original test")
    prefix = """import Foundation
func check(_ expected: Bool, _ actual: Bool, file: StaticString = #filePath, line: UInt = #line) {
    precondition(actual == expected, "Settings request routing assertion failed", file: file, line: line)
}
"""
    report = json.dumps({"tests": len(names), "assertions": assertion_count, "status": "PASSED"}, separators=(",", ":"))
    swift = prefix + "\n\n".join(declarations + methods) + "\n" + "\n".join(name + "()" for name in names)
    swift += "\nprint(" + json.dumps(report) + ")\n"
    metadata = {
        "scope": "exact Settings request declarations and original XCTest method bodies only",
        "files": {files[key]: hashlib.sha256(text.encode()).hexdigest() for key, text in texts.items()},
        "harness_sha256": hashlib.sha256(swift.encode()).hexdigest(),
        "tests": len(names), "assertions": assertion_count,
    }
    if args.emit_only:
        args.emit_only.write_text(swift)
        metadata.update(status="EMITTED_NOT_RUN", harness=str(args.emit_only))
        print(json.dumps(metadata, indent=2))
        return
    compiler = shutil.which("swiftc")
    if not compiler:
        raise SystemExit("Swift compiler unavailable; request checks NOT_RUN")
    with tempfile.TemporaryDirectory(prefix="pinkha-settings-scope-") as scratch:
        source = Path(scratch) / "main.swift"
        binary = Path(scratch) / "request-tests"
        source.write_text(swift)
        subprocess.run([compiler, str(source), "-o", str(binary)], check=True, timeout=60)
        subprocess.run([str(binary)], check=True, timeout=15)
    metadata["status"] = "PASSED"
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
