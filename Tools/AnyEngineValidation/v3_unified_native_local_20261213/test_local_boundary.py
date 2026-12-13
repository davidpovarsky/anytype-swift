"""Portable negative controls. These do not execute or qualify Apple binaries."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


job = module("local_job_controls", ROOT/"local_native_job.py")
inputs = module("local_input_controls", ROOT/"controls/hosted_native_inputs.py")


class LocalBoundary(unittest.TestCase):
    def config(self):
        return {"schema":"pinkha-unified-native-local-config-v1", "readyToExecute":True,
                "maximumInvocations":1, "nativeSourceCommit":job.NATIVE_COMMIT, "ciBasisCommit":job.CI_COMMIT,
                "producerSourceCommit":"1"*40, "packetPublicationSHA256":"2"*64,
                "root":"/Users/m1/builds/pinkha-noga-unified-native-49d39a71-control", "runId":"control01",
                "own_peak_ram_bytes":3*job.GIB, "own_new_bytes":10*job.GIB, "work_seconds":20400,
                "minimum_free_before_phase":24*job.GIB, "disk_reserve_bytes":int(2.5*job.GIB),
                "ram_reserve_bytes":int(1.5*job.GIB), "go_jobs":2, "peer_new_bytes":123, "peer_ram_bytes":456,
                "peer_forecasts":[{"owner":"controlled-peer", "evidence":"synthetic negative-control", "new_bytes":123, "ram_bytes":456}],
                "authorization":"synthetic control; not execution authority", "coordination":"synthetic control",
                "start_by_epoch":time.time()+30}

    def test_explicit_local_request_shape(self):
        self.assertEqual(job.validate_config(self.config()), Path(self.config()["root"]))

    def test_inactive_request_cannot_enter(self):
        config = self.config()
        config["readyToExecute"] = False
        with self.assertRaises(ValueError):
            job.validate_config(config)

    def test_original_cold_disk_floor_cannot_be_lowered(self):
        config = self.config()
        config["minimum_free_before_phase"] = 23*job.GIB
        with self.assertRaises(ValueError):
            job.validate_config(config)

    def test_local_cap_and_original_jobs_cannot_drift(self):
        for key, value in (("own_peak_ram_bytes",4*job.GIB), ("own_new_bytes",11*job.GIB), ("go_jobs",3)):
            with self.subTest(key=key):
                config = self.config()
                config[key] = value
                with self.assertRaises(ValueError):
                    job.validate_config(config)

    def test_peer_reservations_and_expired_entry_are_not_waived(self):
        for key, value in (("peer_new_bytes",0), ("peer_ram_bytes",0), ("start_by_epoch",time.time()-1)):
            with self.subTest(key=key):
                config = self.config()
                config[key] = value
                with self.assertRaises(ValueError):
                    job.validate_config(config)

    def test_source_and_owned_path_are_explicit(self):
        for key, value in (("nativeSourceCommit","0"*40), ("root","/Users/m1/builds/another-project")):
            with self.subTest(key=key):
                config = self.config()
                config[key] = value
                with self.assertRaises(ValueError):
                    job.validate_config(config)

    def lease(self):
        return {"state":"running", "pid":10, "child_pid":20,
                "agent_id":"agent-bc10560256ee437394aa77e792b6e09a",
                "conversation_id":"conv-49d39a71127443fc99200a3cd6820598",
                "run":"chat-20bca8bc593841bfb2c54901c79e8fc3",
                "configuration_sha256":"3"*64, "producer_source_commit":"1"*40,
                "estimate_incremental_bytes":10*job.GIB, "estimate_incremental_memory_bytes":3*job.GIB}

    def context(self):
        return {"localConfigurationSHA256":"3"*64, "producerSourceCommit":"1"*40}

    def test_running_original_lease_matches_exact_parent_and_child(self):
        inputs.validate_local_lease(self.lease(), self.context(), 10, 20)

    def test_foreign_or_finished_lease_never_grants_entry(self):
        for key, value in (("state","finished"), ("pid",11), ("child_pid",21),
                           ("agent_id","foreign"), ("configuration_sha256","4"*64),
                           ("producer_source_commit","5"*40), ("estimate_incremental_memory_bytes",0)):
            with self.subTest(key=key):
                lease = self.lease()
                lease[key] = value
                with self.assertRaises(ValueError):
                    inputs.validate_local_lease(lease, self.context(), 10, 20)

    def test_packet_path_does_not_escape(self):
        for path in ("../source", "/absolute", "controls//x", "controls/../x", "x\\y", "x\0y"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                job.relative(path)

    def test_missing_or_unpinned_publication_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            packet = Path(d)
            with self.assertRaises(ValueError):
                job.validate_packet(packet, self.config())
            (packet/"SOURCE-PUBLICATION.json").write_text("{}")
            with self.assertRaises(ValueError):
                job.validate_packet(packet, self.config())


if __name__ == "__main__":
    unittest.main()
