"""Synthetic controller controls; these are NOT Sentinel, App or native acceptance."""
import argparse
import base64
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import local_properties_origin as origin
import type_preservation as preservation


class LocalPropertiesOriginTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        self.parent = "job_111111111111"
        self.execution_job = "job_222222222222"
        self.host = "host_1111111111111111"
        self.source = dict(sourceSHA="1" * 40, sourceTreeSHA="2" * 40,
            sourceBranch="isolated-test", appPath=str(self.root),
            controllerInputs={name: "3" * 64 for name in origin.INPUTS})
        self.manifest = dict(protocol=origin.ADMISSION, lane="properties-set", sessionID="4" * 32,
            evidenceRoot=str(self.evidence), source=self.source, toolchain={"xcode": "synthetic-control"})
        self.admission_path = self.root / "admission.json"
        self.admission_raw = self.notification(self.parent, json.dumps(self.manifest), "00:00:00", "00:01:00")
        self.admission_path.write_bytes(self.admission_raw)
        self.admission = origin.load_admission(self.admission_path, origin.digest(self.admission_raw), self.parent, self.host)
        self.execution = dict(status=origin.PENDING, phase="COMPLETE", source_sha=self.source["sourceSHA"],
            local_origin=self.admission.origin, run_id=None, run_attempt=None, selection={"lane": "properties-set"},
            full_matrix_accepted=False, release_accepted=False,
            started_at="2026-12-04T00:03:00+00:00", finished_at="2026-12-04T00:04:00+00:00")
        self.execution_path = self.evidence / "execution.json"
        self.terminal_path = self.root / "terminal.json"
        self.reset_terminal()

    def notification(self, job, output, start="00:02:00", finish="00:05:00"):
        return json.dumps(dict(ok=True, job=dict(id=job, type="job_result", source="script_run@" + self.host,
            tool="script_run", host=self.host, status="succeeded", exit_code=0, error=None, output_truncated=False,
            started_at="2026-12-04T" + start + "+00:00", finished_at="2026-12-04T" + finish + "+00:00",
            output=output))).encode()

    def reset_terminal(self, marker=None):
        self.execution_path.write_bytes(origin.canonical(self.execution))
        raw = self.notification(self.execution_job, marker or origin.terminal_marker(self.execution_path))
        self.terminal_path.write_bytes(raw)
        return raw

    def reconcile(self, job=None):
        return origin.reconcile(self.execution_path, self.terminal_path, origin.digest(self.terminal_path.read_bytes()),
                                job or self.execution_job, self.admission)

    def test_legacy_binding_bytes_and_environment_remain_exact(self):
        actual = preservation.binding("a" * 40, "123", "2", "b" * 32)
        expected = {"sourceSHA": "a" * 40, "runID": "123", "runAttempt": "2", "nonce": "b" * 32}
        self.assertEqual(json.dumps(actual), json.dumps(expected))
        env = {"PINKHA_TYPE_PRESERVATION_" + key: expected[value] for key, value in
            (("SOURCE_SHA", "sourceSHA"), ("RUN_ID", "runID"), ("RUN_ATTEMPT", "runAttempt"), ("NONCE", "nonce"))}
        self.assertEqual(json.dumps(preservation.binding_environment(actual)), json.dumps(env))
        self.assertEqual(preservation.binding_from_environment(env), expected)

    def test_local_binding_roundtrip_has_no_github_fields(self):
        value = preservation.binding("a" * 40, None, None, "b" * 32, local=self.admission.origin)
        self.assertEqual(set(value), {"sourceSHA", "nonce", "localOrigin"})
        env = preservation.binding_environment(value)
        self.assertNotIn("PINKHA_TYPE_PRESERVATION_RUN_ID", env)
        self.assertNotIn("PINKHA_TYPE_PRESERVATION_RUN_ATTEMPT", env)
        self.assertEqual(preservation.binding_from_environment(env), value)
        self.assertEqual(base64.b64decode(env[origin.LOCAL_ENV]), origin.canonical(self.admission.origin))

    def test_missing_mixed_null_and_unknown_binding_fields_fail(self):
        local = preservation.binding("a" * 40, None, None, "b" * 32, local=self.admission.origin)
        bad = [dict(local, runID="123"), dict(local, runID=None), dict(local, localOrigin=None),
               dict(local, runAttempt=None), dict(local, extra=True), {k: v for k, v in local.items() if k != "nonce"}]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                preservation.validate_binding(value)
        env = preservation.binding_environment(local)
        for key, value in (("PINKHA_TYPE_PRESERVATION_RUN_ID", ""), ("PINKHA_TYPE_PRESERVATION_RUN_ATTEMPT", "0")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                preservation.binding_from_environment(dict(env, **{key: value}))
        del env["PINKHA_TYPE_PRESERVATION_NONCE"]
        with self.assertRaises(ValueError):
            preservation.binding_from_environment(env)

    def test_local_origin_is_canonical_and_strict(self):
        value = preservation.binding("a" * 40, None, None, "b" * 32, local=self.admission.origin)
        env = preservation.binding_environment(value)
        bad = [dict(self.admission.origin, unknown="x"), dict(self.admission.origin, parentJobID=None),
               dict(self.admission.origin, kind="github-actions"), dict(self.admission.origin, sessionID="bad")]
        for variant in bad:
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                origin.valid_origin(variant)
        env[origin.LOCAL_ENV] = base64.b64encode(json.dumps(self.admission.origin, indent=2).encode()).decode()
        with self.assertRaises(ValueError):
            preservation.binding_from_environment(env)
        with self.assertRaises(ValueError):
            origin.decode('{"kind":"x","kind":"y"}')

    def test_actual_inner_job_fields_are_required(self):
        fixture = json.loads(self.admission_raw)
        changes = {"status": "failed", "exit_code": 1, "error": "", "output_truncated": True,
                   "host": "host_2222222222222222", "source": "other", "tool": "exec", "type": "other"}
        for key, value in changes.items():
            altered = copy.deepcopy(fixture); altered["job"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                origin.job_record(json.dumps(altered), self.parent, self.host)
        del fixture["job"]["error"]
        with self.assertRaises(ValueError):
            origin.job_record(json.dumps(fixture), self.parent, self.host)

    def test_admission_byte_pin_and_independent_job_id_fail_closed(self):
        for sha, job in (("0" * 64, self.parent), (origin.digest(self.admission_raw), self.execution_job)):
            with self.subTest(sha=sha, job=job), self.assertRaises(ValueError):
                origin.load_admission(self.admission_path, sha, job, self.host)

    def test_source_toolchain_and_evidence_cannot_be_rebound(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(origin, "source_identity", return_value=self.source), \
                mock.patch.object(origin, "toolchain_identity", return_value=self.manifest["toolchain"]):
            self.admission.verify(self.root, self.evidence)
            with self.assertRaises(ValueError):
                self.admission.verify(self.root, self.root / "another-evidence")
            with mock.patch.object(origin, "source_identity", return_value=dict(self.source, sourceTreeSHA="9" * 40)), self.assertRaises(ValueError):
                self.admission.verify(self.root, self.evidence)
            with mock.patch.object(origin, "toolchain_identity", return_value={"xcode": "another"}), self.assertRaises(ValueError):
                self.admission.verify(self.root, self.evidence)

    def test_missing_and_mixed_controller_provenance_rejected(self):
        with self.assertRaises(ValueError):
            origin.from_arguments(argparse.Namespace(local_admission=self.admission_path), self.root, self.evidence)
        for key in origin.GITHUB_KEYS:
            with self.subTest(key=key), self.assertRaises(ValueError):
                origin.no_github({key: ""})
        with self.assertRaises(ValueError):
            origin.github_identity({"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "1"})

    def test_terminal_reconciliation_uses_one_immutable_snapshot(self):
        before = self.execution_path.read_bytes()
        with mock.patch.object(origin, "read", wraps=origin.read) as reads:
            result = self.reconcile()
        self.assertEqual(sum(call.args[0] == self.execution_path for call in reads.call_args_list), 1)
        self.assertEqual(result["executionSHA256"], origin.digest(before))
        self.assertEqual(self.execution_path.read_bytes(), before)
        self.assertEqual(result["status"], "LANE_PASS_ACCEPTANCE_REVIEW_PENDING")
        self.assertFalse(result["release_accepted"])

    def test_old_execution_cannot_be_replayed_by_a_later_job(self):
        marker = origin.terminal_marker(self.execution_path)
        self.terminal_path.write_bytes(self.notification(self.execution_job, marker, "00:06:00", "00:07:00"))
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_missing_naive_reversed_or_external_execution_times_fail(self):
        baseline = copy.deepcopy(self.execution)
        for start, finish in ((None, baseline["finished_at"]), ("2026-12-04T00:03:00", baseline["finished_at"]),
                              (baseline["finished_at"], baseline["started_at"]),
                              (baseline["started_at"], "2026-12-04T00:06:00+00:00")):
            self.execution = dict(baseline, started_at=start, finished_at=finish)
            self.reset_terminal()
            with self.subTest(start=start, finish=finish), self.assertRaises(ValueError):
                self.reconcile()

    def test_multiple_markers_changed_execution_or_wrong_job_fail(self):
        marker = origin.terminal_marker(self.execution_path)
        self.reset_terminal(marker + "\n" + marker)
        with self.assertRaises(ValueError): self.reconcile()
        self.reset_terminal()
        self.execution_path.write_bytes(self.execution_path.read_bytes() + b"\n")
        with self.assertRaises(ValueError): self.reconcile()
        self.reset_terminal()
        with self.assertRaises(ValueError): self.reconcile("job_333333333333")

    def test_local_postflight_keeps_normal_install_and_exact_binding(self):
        binding = preservation.binding("a" * 40, None, None, "b" * 32, local=self.admission.origin)
        raw = origin.canonical({"binding": binding})
        env = dict(preservation.binding_environment(binding), **{key: "0" for key in preservation.DISABLED_FLAGS})
        env.update(PINKHA_TYPE_PRESERVATION_POSTFLIGHT="1", PINKHA_TYPE_PRESERVATION_MODE=preservation.POSTFLIGHT_MODE,
                   PINKHA_TYPE_PRESERVATION_INSTALLATION_SHA256=origin.digest(raw),
                   PINKHA_TYPE_PRESERVATION_INSTALLATION_BASE64=base64.b64encode(raw).decode())
        target = dict(BlueprintName="AnytypeTests", IsAppHostedTestBundle=True, IsUITestBundle=False,
            TestHostBundleIdentifier="io.anytype.app", TestBundlePath="__TESTHOST__/PlugIns/AnytypeTests.xctest",
            TestHostPath="__TESTROOT__/Release-Anytype-iphonesimulator/Anytype.app", TestingEnvironmentVariables={})
        with mock.patch.dict(os.environ, {}, clear=True):
            preservation.configure_target(target, env)
            self.assertEqual(target["OnlyTestIdentifiers"], [preservation.METHOD])
            self.assertEqual(target["EnvironmentVariables"][origin.LOCAL_ENV], env[origin.LOCAL_ENV])
            for change in (dict(target, UseDestinationArtifacts=True),
                           dict(target, TestingEnvironmentVariables={"PINKHA_TYPE_PRESERVATION_RUN_ID": "123"})):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    preservation.configure_target(change, env)


if __name__ == "__main__":
    unittest.main()
