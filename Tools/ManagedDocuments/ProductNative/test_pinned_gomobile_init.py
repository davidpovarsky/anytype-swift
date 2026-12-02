#!/usr/bin/env python3
"""DATA-only selected AST function checks; no wrapper import or real Go process."""
import ast
from pathlib import Path
import unittest

_source = Path(__file__).with_name("runtime_managed_network_go.py").read_text()
_tree = ast.parse(_source)
_function = next(n for n in _tree.body if isinstance(n, ast.FunctionDef) and n.name == "pinned_gomobile_init_args")
_namespace = {}
exec(compile(ast.Module(body=[_function], type_ignores=[]), "selected-pinned-init-function", "exec"), _namespace)
_pin = _namespace["pinned_gomobile_init_args"]


def require(value, reason):
    if not value:
        raise ValueError(reason)


class PinnedInitTests(unittest.TestCase):
    def fixture(self):
        root = Path("/synthetic-owned-native")
        return dict(cwd=root / "source", source=root / "source",
            mobile_version="v0.0.0-20260508232728-bebd421c7fa8",
            manifest_version="v0.0.0-20260508232728-bebd421c7fa8", tools=root / "tools",
            workspace=root / "workspace", require=require,
            environment={"GOWORK": str(root / "workspace/go.work"), "GOBIN": str(root / "tools"),
                "GOPROXY": "off", "GOTOOLCHAIN": "local", "GOFLAGS": "-mod=readonly -p=1"})

    def test_exact_original_init_maps_to_real_original_workspace_install_only(self):
        config = self.fixture()
        original = ["install", "golang.org/x/mobile/cmd/gobind@latest"]
        mapped = _pin(original, **config)
        self.assertEqual(mapped, ["install", "golang.org/x/mobile/cmd/gobind"])
        self.assertEqual(original, ["install", "golang.org/x/mobile/cmd/gobind@latest"])
        self.assertEqual(config["environment"]["GOPROXY"], "off")
        for argv in (["install", "other.invalid/tool@latest"], ["install", "-v", original[1]],
                     ["install", original[1], "other.invalid/tool"], mapped, ["mod", "tidy"]):
            with self.subTest(argv=argv):
                self.assertIsNone(_pin(argv, **config))

    def test_foreign_identity_version_or_relaxed_policy_is_refused(self):
        original = ["install", "golang.org/x/mobile/cmd/gobind@latest"]
        changes = [{"cwd": Path("/foreign-source")}, {"mobile_version": "different"},
            {"GOWORK": "off"}, {"GOBIN": "/foreign-tools"}, {"GOPROXY": "https://proxy.invalid"},
            {"GOTOOLCHAIN": "auto"}, {"GOFLAGS": "-mod=mod -p=1"}, {"GOSUMDB": "off"},
            {"GONOSUMDB": "*"}, {"GOPRIVATE": "*"}]
        for change in changes:
            config = self.fixture()
            if any(k in config for k in change):
                config.update(change)
            else:
                config["environment"].update(change)
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    _pin(original, **config)


if __name__ == "__main__":
    unittest.main()
