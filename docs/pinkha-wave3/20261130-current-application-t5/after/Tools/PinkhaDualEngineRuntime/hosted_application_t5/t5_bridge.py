"""Finite T5 invocation and public-key custody adapters over unchanged owners.

The original Consumer methods still enumerate, execute and validate every case.
Only the exact stage selection, descriptor binder and two public-key Node
commands are added to the current Application command admission.
"""
from __future__ import annotations
import json
from pathlib import Path
import re
import shutil
import time

import t5_context as C
import t5_profile as P
from execution import HostedCommands, DescriptorShared


class T5Commands(HostedCommands):
    def __init__(self, *args, control, activation, **kwargs):
        super().__init__(*args, **kwargs)
        self.control, self.activation = Path(control), activation
        self.crypto_phase = None
        self.crypto_attempted = set()
        self.node = activation["finalProducerTuple"]["nodeIdentity"]["executable"]
        self.script = str(self.control / P.PREFIX / "custody_crypto.mjs")
        for name in ("NODE_OPTIONS", "NODE_PATH", "NODE_V8_COVERAGE", "OPENSSL_CONF", "OPENSSL_MODULES"):
            self.environment.pop(name, None)

    def _allowed(self, argv, label):
        if argv and argv[0] == self.node:
            C.require(self.crypto_phase in ("preflight", "seal"), "Node custody phase is closed")
            phase = self.crypto_phase
            name = "crypto-preflight.json" if phase == "preflight" else "seal-plan.json"
            expected_label = "private-custody-preflight" if phase == "preflight" else "encrypt-private-custody"
            C.require(list(argv) == [self.node, self.script, phase, str(self.cwd / "private-control" / name)]
                      and label == expected_label and phase not in self.crypto_attempted,
                      "Only one exact original public-recipient preflight and one seal command")
            C.physical(argv[1]); C.physical(argv[3])
            C.require(P.digest(argv[1]) == P.CRYPTO_SHA256,
                      "The complete original authenticated encryptor changed")
            if phase == "seal":
                C.require(set(self.groups) == self.absent_groups,
                          "No encryption process may start while any original group is unresolved")
            return
        return super()._allowed(argv, label)

    def run(self, argv, label, timeout=120, *, checked=True, capacity=True):
        node = bool(argv and argv[0] == self.node)
        if node:
            self._allowed(argv, label)
            C.require(timeout == 120 and checked is True and capacity is True,
                      "Original Node child allowance must remain exactly120 seconds")
        try:
            return super().run(argv, label, timeout, checked=checked, capacity=capacity)
        finally:
            if node:
                # A failed invocation is never retried under a new label.
                self.crypto_attempted.add(self.crypto_phase)
                self.crypto_phase = None


def crypto_pulse(budget, role, *, cleanup=False):
    """Preserve the original encryptor's stricter reserve without changing Budget."""
    result = budget.pulse(role, cleanup)
    C.require(shutil.disk_usage(budget.root).free >= C.FLOOR + 512*C.MIB,
              "Original T5 crypto floor plus512MiB reserve is required")
    return result


def consumer_type(t5, originals, command_adapter, binder, built):
    """Every inherited original method remains whole; two wrappers add admission."""
    shared = DescriptorShared(originals.shared, binder, built)
    t5["host"].shared = shared
    t5["functions"].shared = shared
    original = t5["host"].Consumer
    stages = (
        ("t5-native-ui", "preparation", "AnytypeTests", [P.METHODS[0].split("/", 1)[1]]),
        ("t5-native-ui", "core-ui", "PinkhaStage1AcceptanceUITests", [p.split("/", 1)[1] for p in P.METHODS[1:3]]),
        ("t5-native-ui", "r08-he-light", "PinkhaStage1AcceptanceUITests", [P.METHODS[3].split("/", 1)[1]]),
        ("t5-native-ui", "r08-he-dark", "PinkhaStage1AcceptanceUITests", [P.METHODS[3].split("/", 1)[1]]),
        ("t5-remaining-freshness", "native", "AnytypeTests", [P.METHODS[4].split("/", 1)[1]]),
    )

    class CurrentT5Consumer(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.current_stage = 0
            self.current_invocation_proof = []
            self.ui_token = None

        def appearance(self, udid, prefix, appearance, size):
            C.require(udid == self.current and size == "large", "Original current owned device and large size required")
            allowed = {
                ("t5-native-ui", 0): "light",
                ("t5-r08-he-light", 2): "light",
                ("t5-r08-he-dark", 3): "dark",
                ("t5-remaining-freshness", 4): "light",
            }
            C.require(allowed.get((prefix, self.current_stage)) == appearance,
                      "Only the original two-plan and R08 presentation sequence is admitted")
            command_adapter.selection["appearance"] = appearance
            return super().appearance(udid, prefix, appearance, size)

        def stage(self, directory, name, udid, methods, environment, *, target="AnytypeTests", allowance=300, host_contract=None):
            C.require(self.current_stage < len(stages), "All original T5 stages already consumed")
            lane, selected_name, selected_target, selected_methods = stages[self.current_stage]
            C.require(Path(directory) == self.root / "evidence/lanes" / lane and name == selected_name
                      and target == selected_target and methods == selected_methods and udid == self.current
                      and allowance == 300 and host_contract is None,
                      "Exact original native preparation/core2/R08x2/freshness stage required")
            C.require(command_adapter.selection["lane"] == lane, "A prior or opposite lane cannot execute")
            if name == "preparation":
                expected = {"PINKHA_T5_UI_PREPARATION": "1", "PINKHA_SIMULATOR_UI_DISPOSABLE": "1",
                    "PINKHA_T5_UI_TOKEN": environment.get("PINKHA_T5_UI_TOKEN"),
                    "PINKHA_T5_UI_APP_SHA": self.binding["sourceSHA"], "PINKHA_T5_UI_RUN_ID": self.binding["runID"],
                    "PINKHA_T5_UI_RUNTIME_PROFILE": P.PROFILE}
                C.require(re.fullmatch(r"[0-9a-f]{32}", expected["PINKHA_T5_UI_TOKEN"] or ""), "Original fresh random UI token required")
                self.ui_token = expected["PINKHA_T5_UI_TOKEN"]
            elif lane == "t5-native-ui":
                expected = {"PINKHA_NATIVE_UI_DISPOSABLE": "1", "PINKHA_T5_NATIVE_UI_FIXTURE_JSON": environment.get("PINKHA_T5_NATIVE_UI_FIXTURE_JSON"),
                    "PINKHA_T5_UI_TOKEN": self.ui_token, "PINKHA_T5_UI_APP_SHA": self.binding["sourceSHA"],
                    "PINKHA_T5_UI_RUN_ID": self.binding["runID"], "PINKHA_UI27_APP_LANGUAGE": "en",
                    "PINKHA_UI27_SELECTION_SCOPE": "WAVE15_ACCEPTANCE"}
                raw = expected["PINKHA_T5_NATIVE_UI_FIXTURE_JSON"]
                C.require(isinstance(raw, str) and len(raw.encode()) <= 65536, "Whole bounded original prepared fixture required")
                fixture = C.decode(raw.encode())
                t5["evidence"].validate_standalone_fixture(fixture, source=self.binding["sourceSHA"],
                    run_id=self.binding["runID"], token=self.ui_token, runtime=originals.shared.VERSION)
                if name.startswith("r08-"):
                    appearance = name.removeprefix("r08-he-")
                    expected.update(PINKHA_UI27_APP_LANGUAGE="he", PINKHA_T5_UI_PRESENTATION_MODE="R08",
                        PINKHA_T5_UI_APPEARANCE=appearance,
                        PINKHA_T5_R08_RETAINED_NOTE_JSON=environment.get("PINKHA_T5_R08_RETAINED_NOTE_JSON"))
                    retained = expected["PINKHA_T5_R08_RETAINED_NOTE_JSON"]
                    C.require(isinstance(retained, str) and len(retained.encode()) <= 65536,
                              "Original retained-note readback is required")
                    note = C.decode(retained.encode())
                    C.require(set(note) == {"objectID", "blockID", "actualText"}
                              and all(isinstance(v, str) and v for v in note.values()),
                              "Exact original current note identity/text required")
            else:
                expected = {"PINKHA_SIMULATOR_UI_DISPOSABLE": "1", "PINKHA_T5_REMAINING_FRESHNESS": "1",
                    "PINKHA_T5_FRESHNESS_TOKEN": environment.get("PINKHA_T5_FRESHNESS_TOKEN"),
                    "PINKHA_T5_FRESHNESS_APP_SHA": self.binding["sourceSHA"],
                    "PINKHA_T5_FRESHNESS_RUN_ID": self.binding["runID"],
                    "PINKHA_T5_FRESHNESS_RUN_ATTEMPT": self.binding["runAttempt"],
                    "PINKHA_T5_FRESHNESS_RUNTIME_PROFILE": P.PROFILE}
                C.require(re.fullmatch(r"[0-9a-f]{32}", expected["PINKHA_T5_FRESHNESS_TOKEN"] or ""),
                          "Original separate freshness token required")
            C.require(environment == expected, "Original stage environment keys or identities changed")
            selectors = [target + "/" + method for method in methods]
            command_adapter.selection["invocationSelectors"] = t5["functions"].invocation_selectors(selectors)
            proof = {"lane": lane, "name": name, "target": target, "selectors": selectors,
                "invocationSelectors": list(command_adapter.selection["invocationSelectors"]),
                "environmentKeys": sorted(environment), "originalAllowance": allowance,
                "originalStageDelegatedWhole": True, "status": "STARTED"}
            self.current_invocation_proof.append(proof)
            result = super().stage(directory, name, udid, methods, environment,
                                   target=target, allowance=allowance, host_contract=host_contract)
            C.require(result[0]["status"] == "PASS", "Only a qualified original stage advances the sequence")
            proof["status"] = "PASS_ORIGINAL_STAGE"
            self.current_stage += 1
            return result

    return CurrentT5Consumer
