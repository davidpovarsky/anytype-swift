#!/usr/bin/env python3
"""Whole source/data inverse and syntax only; no candidate imports or tests."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaHostedMiniApps/"


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def write(name, body):
    (ROOT / name).write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n")


def inverse(before, after):
    spans = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if tag != "equal":
            spans.append({"beforeOffset": a, "afterOffset": c,
                          "before": before[a:b], "after": after[c:d]})
    value = before
    for row in reversed(spans):
        p, old, new = row["beforeOffset"], row["before"], row["after"]
        assert value[p:p + len(old)] == old
        value = value[:p] + new + value[p + len(old):]
    assert value == after
    for row in reversed(spans):
        p, old, new = row["afterOffset"], row["after"], row["before"]
        assert value[p:p + len(old)] == old
        value = value[:p] + new + value[p + len(old):]
    assert value == before
    return spans


def declarations(body):
    tree = ast.parse(body)
    return {node.name: ast.get_source_segment(body, node)
            for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}


def pointers(before, after, prefix=""):
    if isinstance(before, dict) and isinstance(after, dict):
        values = []
        for key in sorted(set(before) | set(after)):
            here = prefix + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in before or key not in after:
                values.append(here)
            else:
                values.extend(pointers(before[key], after[key], here))
        return values
    return [] if before == after else [prefix]


def main():
    started = time.monotonic()
    pairs, elements, ast_rows, changed, data_changes = [], [], [], [], []
    for path in sorted((ROOT / "after").rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(ROOT / "after").as_posix()
        raw = path.read_bytes()
        text = raw.decode()
        before_path = ROOT / "before" / name
        pin = identity(raw)
        elements.append({"path": name, "mode": "100644", "type": "blob", "sha": pin["gitBlob"]})
        if before_path.is_file():
            old_raw = before_path.read_bytes()
            old = old_raw.decode()
            assert old != text
            spans = inverse(old, text)
            pairs.append({"path": name, "status": "modified", "before": identity(old_raw),
                          "after": pin, "splices": spans, "wholeForwardReverse": True})
            if path.suffix == ".py":
                old_defs, new_defs = declarations(old), declarations(text)
                modified = sorted(n for n in old_defs if n in new_defs and old_defs[n] != new_defs[n])
                added = sorted(set(new_defs) - set(old_defs))
                assert not (set(old_defs) - set(new_defs))
                expected = ["download_artifact"] if path.name == "hosted_inputs.py" else ["inspect", "run"]
                assert modified == expected
                if path.name == "hosted_inputs.py":
                    assert added == sorted(["capability_time", "capability_public", "capability_secret",
                                             "transport_admission", "download_capability_artifact"])
                    original = old_defs["download_artifact"]
                    selected = new_defs["download_artifact"]
                    branch = '    if role == "companionEvidence" and origin.get("mode") == FILE_CAPABILITY_MODE:\n        return download_capability_artifact(row, origin)\n'
                    assert selected.count(branch) == 1 and selected.replace(branch, "", 1) == original
                else:
                    assert added == []
                changed.append({"path": name, "modified": modified, "added": added,
                    "unchanged": {n: identity(old_defs[n].encode()) for n in old_defs if old_defs[n] == new_defs[n]}})
            if path.suffix == ".json":
                previous, selected = json.loads(old), json.loads(text)
                diff = pointers(previous, selected)
                allowed = ["/controlFiles/" + (PREFIX + leaf).replace("/", "~1") + "/" + key
                           for leaf in ("hosted_inputs.py", "run_hosted_miniapps.py")
                           for key in ("bytes", "sha256", "gitBlob")]
                assert sorted(diff) == sorted(allowed)
                data_changes.append({"path": name, "changedPointers": diff, "allOtherDataExact": True})
        else:
            pairs.append({"path": name, "status": "added", "before": None, "after": pin,
                          "restoringAction": "Remove only this exact new path", "wholeForwardReverse": True})
        if path.suffix == ".py":
            tree = ast.parse(text, filename=name)
            ast_rows.append({"path": name, **pin, "status": "AST_PARSE_PASS", "imported": False})
            if path.name == "test_scoped_artifact_capability.py":
                methods = [n.name for c in tree.body if isinstance(c, ast.ClassDef)
                           for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")]
                assert len(methods) == len(set(methods)) == 6
        if ".file-capability.ready-false.json" in path.name:
            selected = json.loads(text)
            old_name = name.replace(".application-v1.file-capability.", ".application-v1.")
            prior = json.loads((ROOT / "after" / old_name).read_text())
            assert pointers(prior, selected) == ["/companionTransport/capability", "/companionTransport/credentialAuthority",
                "/companionTransport/credentialEnvironmentSlot", "/companionTransport/mode",
                "/companionTransport/workflowBinding", "/status"]
            assert not selected["ready"] and not selected["productContract"]["ready"]
            assert selected["companionTransport"]["credentialDeploymentAuthorized"] is False
    assert len(pairs) == 13 and len(ast_rows) == 3
    assert sum(p["status"] == "modified" for p in pairs) == 8
    assert sum(p["status"] == "added" for p in pairs) == 5
    template_before = (ROOT / "before" / PREFIX / "registration/pinkha-current-miniapps.yml.inactive").read_text()
    template_after = (ROOT / "after" / PREFIX / "registration/pinkha-current-miniapps-file-capability.yml.inactive").read_text()
    template_spans = inverse(template_before, template_after)
    assert template_after.count('${{ secrets.PINKHA_MINIAPPS_COMPANION_FILE_SECRET }}') == 1
    assert 'workflow_dispatch' not in template_after and 'workflow_call' not in template_after
    write("full-source-inverse.json", {"schema": "pinkha-scoped-artifact-transport-whole-source-inverse-v1",
        "receiverHandoffGit": "3e55725207ce7db9d36d54a3f305960f97ad90c8", "pairs": pairs,
        "wholeModifiedPairs": 8, "exactAdditions": 5, "allForwardReverse": True,
        "separateTemplateDerivation": {"before": identity(template_before.encode()),
            "after": identity(template_after.encode()), "splices": template_spans,
            "originalTemplateRemovedOrChanged": False}})
    write("changed-declarations.json", {"files": changed, "existingProfileFollowers": data_changes,
        "originalArchiveOriginCustodyAndSourceChecksUnchanged": True,
        "originalOwnerMethodsChildTimeoutsAndCleanupUnchanged": True})
    write("selected-tree-elements.json", elements)
    write("static-qualification.json", {"schema": "pinkha-scoped-artifact-transport-static-source-v1",
        "status": "PASS_WHOLE_SOURCE_INVERSES_AND_SYNTAX_RUNTIME_NOT_RUN", "actualAST": ast_rows,
        "wholeModifiedPairs": 8, "exactAdditions": 5,
        "splices": sum(len(p.get("splices", [])) for p in pairs),
        "templateDerivationSplices": len(template_spans), "newPureTestMethods": methods,
        "candidateImports": 0, "testsExecuted": 0, "networkTransfers": 0, "secretsReadOrCreated": 0,
        "sourceOrNativeBuilds": 0, "refWrites": 0, "elapsedSeconds": time.monotonic() - started})
    print(json.dumps({"status": "PASS_SOURCE_ONLY", "operationalPaths": 13, "actualAST": 3,
        "wholeModifiedPairs": 8, "exactAdditions": 5, "pureMethodsAuthoredNotRun": len(methods),
        "inverse": identity((ROOT / "full-source-inverse.json").read_bytes())}))


if __name__ == "__main__":
    main()
