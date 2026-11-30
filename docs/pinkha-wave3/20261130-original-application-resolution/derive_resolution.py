#!/usr/bin/env python3
"""Source-only derivation; does not import a candidate or run Apple tools."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / 'after'
OUT.mkdir(exist_ok=True)

def pin(text):
    raw = text.encode()
    return {'gitBlob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
            'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

class Edit:
    def __init__(self, name):
        self.name = name
        self.before = (ROOT / 'basis' / name).read_text()
        self.text = self.before
        self.ops = []

    def replace(self, before, after):
        assert self.text.count(before) == 1, (self.name, before[:180], self.text.count(before))
        at = self.text.index(before)
        self.ops.append({'offset': len(self.text[:at].encode()), 'before': before, 'after': after})
        self.text = self.text[:at] + after + self.text[at+len(before):]

    def segment(self, start, end, after):
        a = self.text.index(start); b = self.text.index(end, a)
        self.replace(self.text[a:b], after)

    def save(self, name):
        raw = self.before.encode()
        for op in self.ops:
            at, before, after = op['offset'], op['before'].encode(), op['after'].encode()
            assert raw[at:at+len(before)] == before
            raw = raw[:at]+after+raw[at+len(before):]
        assert raw == self.text.encode()
        for op in reversed(self.ops):
            at, before, after = op['offset'], op['before'].encode(), op['after'].encode()
            assert raw[at:at+len(after)] == after
            raw = raw[:at]+before+raw[at+len(after):]
        assert raw == self.before.encode()
        if name.endswith('.py'):
            ast.parse(self.text, filename=name)
        (OUT / name).write_text(self.text)
        return {'beforePath':'basis/'+self.name, 'afterPath':'after/'+name,
                'before':pin(self.before), 'after':pin(self.text), 'offsetUnit':'UTF-8 bytes',
                'operations':self.ops, 'wholeForward':True, 'wholeReverse':True}

owner = Edit('application_installer_owner.py')
owner.replace('                                 "original-application-check-after-ui"):',
              '                                 "original-application-check-after-ui",\n'
              '                                 "resolve-original-application-graph"):')
owner_pair = owner.save('application_resolution_owner.py')

helper = Edit('application_inputs.py')
helper.replace('"""Explicit original HanlinApplication installation and full App graph admission.\n\n'
               'The historical four-package importer, Main56 evidence and product receipts are\n'
               'not application-v1 inputs. This module calls the original selected-product\n'
               'installer and retains its complete physical inventory and original receipts.\n'
               'The original current App owner still owns compilation and its resource budget.\n"""',
               '"""Observe one original selected13 installation and genuine Xcode resolution.\n\n'
               'This separate inactive source route discovers the full original workspace\n'
               'state. It grants no Application build admission and changes no full-build\n'
               'predicate. Complete actual inputs, outputs and process closure are retained.\n"""')
helper.replace('INPUT_PATH = "Tools/PinkhaHostedAcceptance/application-inputs.json"',
               'INPUT_PATH = "Tools/PinkhaHostedAcceptance/application-resolution-inputs.json"')
helper.replace('STAGES = ("before", "after-resolve", "after-app", "after-ui")',
               'STAGES = ("before", "after-resolve")')
helper.replace('OWNER_PATH = "Tools/PinkhaHostedAcceptance/application_installer_owner.py"',
               'OWNER_PATH = "Tools/PinkhaHostedAcceptance/application_resolution_owner.py"')
helper.replace('PHASE_LABELS = ("original-application-install",) + tuple("original-application-check-" + s for s in STAGES)',
               'PHASE_LABELS = ("original-application-install", "resolve-original-application-graph") + tuple("original-application-check-" + s for s in STAGES)')
helper.replace('class ApplicationInputs:', 'class ApplicationResolutionInputs:')
helper.replace('self.spec.get("schema") == "pinkha-hosted-application-inputs-v1"',
               'self.spec.get("schema") == "pinkha-hosted-application-resolution-inputs-v1"')
helper.replace('self.spec.get("sourceMode") == "application-v1"',
               'self.spec.get("sourceMode") == "application-resolution-v1"')
helper.replace('        local = self.spec.get("expectedLocalPackages")\n'
               '        require(isinstance(local, dict) and 0 < len(local) <= 128\n'
               '                and list(local.values()).count("Dependencies/Hanlin") == 1\n'
               '                and all(not relative(path).startswith("Dependencies/Hanlin/") for path in local.values()),\n'
               '                "One canonical original Application local package graph required")',
               '        require(self.spec.get("expectedLocalPackages") is None\n'
               '                and self.spec.get("observationOnly") is True\n'
               '                and self.spec.get("fullBuildAdmissionClaimed") is False,\n'
               '                "Resolution discovery must not invent or approve a local package table")')
helper.replace('        self.source_rows = {}\n',
               '        self.source_rows = {}\n'
               '        self.resolver_command = None\n'
               '        self.resolution_originals = None\n'
               '        self.observed_rows = None\n')
helper.segment('    def finish_materialization(self):\n', '    def stage_seed(self):\n', '''    def finish_materialization(self):
        require(set(self.checks) == set(STAGES), "Both actual original installation checks required")
        self.materialization.update(
            status="PASS_ORIGINAL_SELECTED13_INSTALLATION_AND_RESOLUTION_INPUTS_ONLY",
            checks=self.checks, compilerInvocations=0, fullBuildAdmissionClaimed=False)
        return self.h["write"](self.evidence / "application-materialization.json", self.materialization)

''')
helper.segment('    def finish_resolution(self, seed, original_source):\n', '\ndef admit_application_product_inputs(', '''    def retain_resolution_originals(self):
        # Called in the resolver's finally block, after the original owner has
        # closed its direct group and witnessed SwiftPM descendants. A failed
        # resolver still retains all actual output bytes that physically exist.
        result = {}
        for role, path in (
            ("lock", self.source / self.h["MAIN56_LOCK_PATH"]),
            ("workspace-state", self.h["APP_DERIVED"] / "SourcePackages/workspace-state.json")):
            try:
                raw = self.h["read_regular"](path, RECORD_LIMIT)
                result[role] = {"originPath": str(path),
                    "original": self.retain("resolver-terminal-" + role + ".original.json", raw)}
            except FileNotFoundError as error:
                result[role] = {"originPath": str(path), "missing": True,
                                "error": str(error)}
        self.resolution_originals = result
        return self.h["write"](self.evidence / "resolution-terminal-originals.json", result)

    def observed_graph(self, raw):
        # Observation has a distinct status and schema. The original graph_rows
        # gate remains whole and continues to govern the authored input only.
        # No observed row becomes an approved full-build row in this program.
        value = decode(raw)
        require(type(value.get("version")) is int and value["version"] == 3
                and isinstance(value.get("originHash"), str)
                and re.fullmatch(r"[0-9a-f]{64}", value["originHash"]),
                "Actual original resolver lock schema/originHash required")
        pins = value.get("pins")
        require(isinstance(pins, list) and 0 < len(pins) <= 128,
                "Bounded complete actual resolved pin set required")
        rows = {}
        for row in pins:
            require(isinstance(row, dict) and set(row) == {"identity", "kind", "location", "state"}
                    and row["kind"] == "remoteSourceControl"
                    and isinstance(row["identity"], str)
                    and re.fullmatch(r"[a-z0-9][a-z0-9._-]*", row["identity"])
                    and row["identity"] not in rows,
                    "Duplicate or noncanonical actual remote pin")
            location = row["location"]
            require(isinstance(location, str)
                    and re.fullmatch(r"https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?", location),
                    "Actual remote source URL outside the declared GitHub source scope")
            state = row["state"]
            require(isinstance(state, dict) and set(state) <= {"revision", "version", "branch"}
                    and re.fullmatch(r"[0-9a-f]{40}", state.get("revision", ""))
                    and not ("version" in state and "branch" in state)
                    and all(isinstance(item, str) and 0 < len(item) <= 4096 for item in state.values()),
                    "Complete immutable actual remote state required")
            rows[row["identity"]] = row
        return value, rows

    def finish_resolution(self, seed, original_source):
        require(self.resolution_originals is not None and self.resolver_command is not None,
                "Actual original resolver command and terminal output custody required")
        raw = self.h["read_regular"](self.source / self.h["MAIN56_LOCK_PATH"])
        require(self.resolution_originals["lock"]["original"]["sha256"] == digest(raw),
                "Actual resolver lock changed after terminal retention")
        value, rows = self.observed_graph(raw)
        self.observed_rows = rows
        self.resolved_lock_sha = digest(raw)
        self.h["RESOLVED_LOCK_SHA"] = self.resolved_lock_sha
        effective = self.h["source_state"]("after-resolve", resolved_lock=self.resolved_lock_sha)
        lock_path = self.h["MAIN56_LOCK_PATH"]
        require(original_source["commit"] == effective["commit"] and original_source["tree"] == effective["tree"]
                and original_source["status"] == "" and effective["status"] == " M " + lock_path + "\\n"
                and set(original_source["files"]) == set(effective["files"]),
                "Only genuine full resolver lock may change the clean source checkout")
        delta = sorted(path for path in original_source["files"] if original_source["files"][path] != effective["files"][path])
        require(delta == [lock_path] and effective["files"][lock_path] == {"bytes": len(raw), "sha256": self.resolved_lock_sha},
                "Application resolver changed another compiler source")
        command = decode(self.h["read_regular"](Path(self.resolver_command["result"]["path"]), RECORD_LIMIT))
        expected_argv = ["xcodebuild", "-resolvePackageDependencies", "-project", str(self.source / "Anytype.xcodeproj"),
                         "-scheme", "Anytype", "-clonedSourcePackagesDirPath",
                         str(self.h["APP_DERIVED"] / "SourcePackages")]
        require(command["argv"] == expected_argv and command["status"] == "PASS_COMMAND"
                and command["exitCode"] == 0 and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and command.get("witnessedDescendantClosure", {}).get("closed") is True
                and not command["cleanupErrors"], "One genuine original closed Xcode resolver required")
        candidates = self.spec["approvedPins"]
        differences = []
        for name in sorted(set(rows) | set(candidates)):
            observed, candidate = rows.get(name), candidates.get(name)
            if observed is None or candidate is None or observed["state"] != candidate["state"] or observed["location"] not in candidate["locations"]:
                differences.append({"identity": name, "authoredCandidate": candidate, "actual": observed})
        result = dict(seed, schema="pinkha-hosted-original-application-resolution-observation-v1",
            status="PASS_GENUINE_RESOLUTION_OBSERVATION_NOT_BUILD_ADMISSION",
            generatedLock=self.resolution_originals["lock"]["original"],
            actualGeneratedOriginHash=value["originHash"], actualRemotePins=rows,
            observedRemoteCount=len(rows), authoredCandidateDifferences=differences,
            authoredCandidateExactMatch=not differences, fullBuildAdmissionClaimed=False,
            resolverCommand=self.resolver_command,
            sourceBefore=self.h["file_ref"](self.evidence / "source-before.json"),
            sourceAfterResolve=self.h["file_ref"](self.evidence / "source-after-resolve.json"),
            changedSourcePaths=delta, genuineResolverInvocations=1, compiledWithAuthoredSeedClaimed=False,
            sourceFilesOtherThanLockUnchanged=True, checkoutProofs={}, historicalMain56Claimed=False)
        self.h["write"](self.evidence / "application-resolution-before-qualification.json", result)
        return effective, result

    def checkouts(self, stage):
        require(stage == "after-resolve" and self.observed_rows is not None,
                "Only the single actual resolution observation may be qualified")
        lock_path = self.source / self.h["MAIN56_LOCK_PATH"]
        raw = self.h["read_regular"](lock_path)
        require(digest(raw) == self.resolved_lock_sha, "Actual full Application lock changed")
        _, expected = self.observed_graph(raw)
        state_path = self.h["APP_DERIVED"] / "SourcePackages/workspace-state.json"
        state_raw = self.h["read_regular"](state_path)
        require(self.resolution_originals["workspace-state"]["original"]["sha256"] == digest(state_raw),
                "Actual workspace state changed after resolver terminal retention")
        state = decode(state_raw)
        dependencies = state.get("object", {}).get("dependencies")
        require(isinstance(dependencies, list) and 0 < len(dependencies) <= 256,
                "Complete bounded actual Xcode workspace dependencies required")
        found, local, local_manifests = {}, {}, {}
        for index, dep in enumerate(dependencies):
            package = dep.get("packageRef", {})
            name = package.get("identity")
            require(isinstance(name, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]*", name),
                    "Actual package identity required")
            if name not in expected:
                location = package.get("location")
                require(isinstance(location, str) and Path(location).is_absolute()
                        and Path(location).is_relative_to(self.source) and Path(location) != self.source
                        and package.get("kind") in ("fileSystem", "localSourceControl"),
                        "Unexpected remote dependency outside the actual resolved graph")
                self.h["physical"](Path(location), directory=True)
                path = Path(location).relative_to(self.source).as_posix()
                require(not path.startswith("Dependencies/Hanlin/") and name not in local
                        and path not in local.values(), "Duplicate/nested canonical local package")
                local[name] = path
                manifest = self.h["read_regular"](Path(location) / "Package.swift")
                local_manifests[name] = {"path": path + "/Package.swift", "bytes": len(manifest),
                                         "sha256": digest(manifest), "gitBlob": git_blob(manifest)}
                continue
            location = expected[name]["location"].rstrip("/")
            canonical = location[:-4] if location.endswith(".git") else location
            require(name not in found and package.get("kind") == "remoteSourceControl"
                    and package.get("location") in {location, canonical, canonical + ".git"},
                    "Duplicate or relocated actual remote checkout")
            subpath = dep.get("subpath")
            require(isinstance(subpath, str) and Path(subpath).name == subpath and subpath not in ("", ".", ".."),
                    "Noncanonical actual checkout subpath")
            checkout = self.h["APP_DERIVED"] / "SourcePackages/checkouts" / subpath
            self.h["physical"](checkout, directory=True)
            argv = ["git", "-c", "core.fsmonitor=false", "-c", "core.trustctime=true", "--no-replace-objects", "-C", str(checkout)]
            label = "application-" + stage + "-" + str(index)
            head = self.h["text_command"](label + "-head", argv + ["rev-parse", "HEAD"]).strip()
            require(head == expected[name]["state"]["revision"]
                    and dep.get("state", {}).get("checkoutState", {}).get("revision") == head,
                    "Actual Application checkout state/revision differs")
            require(self.h["text_command"](label + "-status", argv + ["status", "--porcelain=v1", "--untracked-files=all"]) == "",
                    "Actual Application dependency checkout is dirty")
            found[name] = {"path": str(checkout), "revision": head, "packageRef": package,
                           "workspaceDependency": dep}
        require(set(found) == set(expected) and 0 < len(local) <= 128
                and list(local.values()).count("Dependencies/Hanlin") == 1,
                "Complete remote graph and one canonical original Application local root required")
        result = {"workspaceState": self.resolution_originals["workspace-state"],
                  "checkouts": found, "localPackages": local, "localManifestIdentities": local_manifests,
                  "actualResolvedLock": self.resolution_originals["lock"],
                  "fullBuildAdmissionClaimed": False, "historicalMain56Claimed": False}
        self.h["write"](self.evidence / ("application-checkouts-" + stage + ".json"), result)
        self.actual_local_packages = local
        return result

    def preserve_materialization(self):
        # This archive carries physical bytes for a future separately reviewed
        # reuse route. It does not authorize relocation or waive original paths.
        cap = 5 * GIB
        available = shutil.disk_usage(self.root).free
        if available < self.h["FLOOR"] + self.h["RESERVE"] + cap:
            return self.h["write"](self.evidence / "materialization-preservation.json", {
                "status": "NOT_ADMITTED", "reason": "Fresh archive capacity", "freeBytes": available,
                "requiredBytes": self.h["FLOOR"] + self.h["RESERVE"] + cap,
                "sourceRemainsOwned": True, "futureReuseAdmitted": False})
        roles = {"Dependencies/Hanlin": self.source / "Dependencies/Hanlin",
                 "SourcePackages": self.h["APP_DERIVED"] / "SourcePackages"}
        deadline = min(self.h["DEADLINE"] - 120, time.monotonic() + 600)
        def observe():
            rows, total = {}, 0
            for role, root in roles.items():
                self.h["physical"](root, directory=True)
                root_stat = root.lstat()
                rows[role] = {"kind": "directory", "mode": stat.S_IMODE(root_stat.st_mode)}
                for path in root.rglob("*"):
                    self.h["remaining"]("preserve-resolution-inventory", limit=deadline)
                    require(len(rows) < INVENTORY_LIMIT, "Original bounded inventory entry limit")
                    name = role + "/" + path.relative_to(root).as_posix()
                    before = path.lstat()
                    row = {"mode": stat.S_IMODE(before.st_mode)}
                    if stat.S_ISDIR(before.st_mode):
                        row["kind"] = "directory"
                    elif stat.S_ISLNK(before.st_mode):
                        target = os.readlink(path)
                        require(path.resolve().is_relative_to(root), "Preservation symlink escapes its original physical role")
                        row.update(kind="symlink", target=target)
                    else:
                        require(stat.S_ISREG(before.st_mode), "Unsupported materialized file")
                        total += before.st_size
                        require(total <= cap - 128 * 1024 ** 2, "Materialization exceeds admitted archive envelope")
                        row.update(kind="file", bytes=before.st_size, sha256=self.h["sha"](path, deadline=deadline))
                    after = path.lstat()
                    require((before.st_dev, before.st_ino, before.st_size, before.st_mode, before.st_mtime_ns, before.st_ctime_ns)
                            == (after.st_dev, after.st_ino, after.st_size, after.st_mode, after.st_mtime_ns, after.st_ctime_ns),
                            "Materialized input changed while preserving")
                    rows[name] = row
            require(len({name.casefold() for name in rows}) == len(rows), "Case-colliding materialization")
            return rows, total
        before, total = observe()
        inventory = self.h["write"](self.evidence / "materialization-inventory.json", {
            "schema": "pinkha-original-application-materialization-custody-v1",
            "sourceRoot": str(self.source), "ownerRoot": str(self.root),
            "rolePaths": {role: str(path) for role, path in roles.items()},
            "entries": before, "logicalFileBytes": total, "entryCount": len(before),
            "futureReuseAdmitted": False, "absolutePathsRewritten": False})
        archive = self.root / "application-resolution-materialization.tar.gz"
        self.h["run"]("archive-application-materialization", ["/usr/bin/tar", "-czf", str(archive),
            "-C", str(self.source), "Dependencies/Hanlin", "-C", str(self.h["APP_DERIVED"]), "SourcePackages"],
            1200, cap)
        require(archive.stat().st_size <= cap, "Preserved original materialization archive exceeds admitted bound")
        deadline = min(self.h["DEADLINE"] - 120, time.monotonic() + 600)
        after, after_total = observe()
        require(after == before and after_total == total, "Original materialization changed during archive")
        return self.h["write"](self.evidence / "materialization-preservation.json", {
            "status": "PRESERVED_ORIGINAL_PHYSICAL_OUTPUTS_NOT_REUSE_ADMISSION",
            "archive": {"path": str(archive), "bytes": archive.stat().st_size, "sha256": self.h["sha"](archive)},
            "inventory": inventory, "wholeBeforeAfterEqual": True,
            "futureReuseAdmitted": False, "absolutePathsRewritten": False,
            "requirements": ["Exact selected SDK and consumer source compatibility",
                             "Whole archive and member identities", "Exact physical original path binding or separately reviewed relocation",
                             "Original marker/installation/native/checkouts requalification", "No retained build acceptance"]})

''')
helper_pair = helper.save('application_resolution_inputs.py')

contract = Edit('application-source.adapter-follower.json')
contract.replace('"ready": false', '"ready": true')
contract.replace('"revision": null', '"revision": "d07c467bd4f7fc18c81ab1a6ac543f3fc1e36830"')
contract_pair = contract.save('application-source.selected.json')

caller = Edit('build_application.py')
caller.replace('"""Build the current complete simulator app and UI runner on an owned hosted runner.\n\n'
               'This fresh-workspace route reuses already-qualified native products. It does not\n'
               'confer runtime, physical-device, Distribution, Archive, or TestFlight acceptance.\n"""',
               '"""Prepare the original selected13 SDK and observe one complete Xcode resolution.\n\n'
               'This separate route reuses authentic native and Swift inputs, retains complete\n'
               'installation/resolution originals, and performs no App/UI compiler invocation.\n"""')
caller.replace('APPLICATION_HELPER_PATH = "Tools/PinkhaHostedAcceptance/application_inputs.py"',
               'APPLICATION_HELPER_PATH = "Tools/PinkhaHostedAcceptance/application_resolution_inputs.py"')
caller.replace('APPLICATION_HELPER_SHA = "076c27b49f070b38de9ead251d451a6b0839f17830d0a885311c3ba6e123ca2f"',
               'APPLICATION_HELPER_SHA = "'+helper_pair['after']['sha256']+'"')
caller.replace('return namespace["ApplicationInputs"](globals(), request)',
               'return namespace["ApplicationResolutionInputs"](globals(), request)')
caller.replace('"schema", "readyForBuild", "rootWindow", "nativeManifestSHA256",',
               '"schema", "readyForResolution", "rootWindow", "nativeManifestSHA256",')
caller.replace('request["schema"] == "pinkha-hosted-original-application-build-request-v1"',
               'request["schema"] == "pinkha-hosted-original-application-resolution-request-v1"')
caller.replace('request["readyForBuild"] is True', 'request["readyForResolution"] is True')
caller.replace('request["sourceMode"] == "application-v1"', 'request["sourceMode"] == "application-resolution-v1"')
caller.replace('os.environ.get("GITHUB_JOB") == "current-app"',
               'os.environ.get("GITHUB_JOB") == "application-resolution"')
caller.replace('"Actual original hosted App workflow identity required"',
               '"Actual separate hosted Application resolution workflow identity required"')
caller.replace('"allocationEstimateBytes": {"nativeDownloadAndExtraction": 2 * GIB, "originalApplicationSDKAndSourcePackagesShared": 5 * GIB,\n'
               '                                    "coldAppCompilationAndProducts": 20 * GIB, "uiCompilation": GIB,\n'
               '                                    "evidenceAndProductTransport": 2 * GIB},',
               '"allocationEstimateBytes": {"nativeDownloadAndExtraction": 2 * GIB, "originalApplicationSDKAndSourcePackagesShared": 5 * GIB,\n'
               '                                    "boundedMaterializationArchive": 5 * GIB, "evidence": GIB},\n'
               '        "unchangedConservativeFullBuildColdAllowance": COLD_ALLOWANCE,')
caller.replace('"fourOriginalChecksSecondsEach": 300', '"twoOriginalChecksSecondsEach": 300')
caller.replace('"basis": "Fresh runner: no restored-cache or COW credit. Original App15 shared free-space drop was about 13.283 GB, not an exclusive own peak. The 20 GiB compiler allowance includes a cold-build margin; total 30 GiB is an explicit estimate, not an observed peak.",',
               '"basis": "Fresh runner with no cache/COW credit. Original 30 GiB cold allowance and 2 GiB live floor plus 512 MiB reserve remain unchanged. This distinct phase does no App/UI compilation; its 13 GiB itemized allocation is an estimate, not an observed peak or a lowered admission gate.",')
caller.segment('    run("resolve-original-application-graph", ["xcodebuild",', '    macro_approval = equatable_macro_approval("before-app")\n', '''    resolver_failure = None
    try:
        APPLICATION.resolver_command = APPLICATION.run_original("resolve-original-application-graph",
            ["xcodebuild", "-resolvePackageDependencies", "-project", str(SOURCE / "Anytype.xcodeproj"),
             "-scheme", "Anytype", "-clonedSourcePackagesDirPath", str(APP_DERIVED / "SourcePackages")],
            1800, 5 * GIB)
    except BaseException as error:
        resolver_failure = error
        raise
    finally:
        try:
            APPLICATION.retain_resolution_originals()
        except BaseException as error:
            try:
                write(EVIDENCE / "resolution-output-retention-failure.json", {
                    "error": str(error), "type": type(error).__name__,
                    "primaryResolverFailurePreserved": resolver_failure is not None})
            except BaseException as record_error:
                if resolver_failure is None:
                    raise error from record_error
            if resolver_failure is None:
                raise
    effective, application_resolution = finish_application_resolution(resolver_seed, before)
    verify_dependencies("after-resolve", expected_native, identity)
''')
caller.segment('    macro_approval = equatable_macro_approval("before-app")\n', '\n\nif __name__ == "__main__":\n', '''    require(effective == source_state("after-resolution-qualification", resolved_lock=RESOLVED_LOCK_SHA),
            "Effective source changed during complete resolution qualification")
    application_resolution["checkoutProofs"] = {
        "after-resolve": file_ref(EVIDENCE / "application-checkouts-after-resolve.json")}
    application_resolution["sourceAfter"] = file_ref(EVIDENCE / "source-after-resolution-qualification.json")
    application_resolution["localPackages"] = APPLICATION.actual_local_packages
    application_resolution_ref = write(EVIDENCE / "application-resolution.json", application_resolution)
    materialization = APPLICATION.finish_materialization()
    preservation = APPLICATION.preserve_materialization()
    require(effective == source_state("after-preservation", resolved_lock=RESOLVED_LOCK_SHA),
            "Actual source changed during original materialization custody")
    APPLICATION.recheck_controls()
    receipt = {
        "schema": "pinkha-hosted-original-application-preparation-actual-v1",
        "status": "PASS_ORIGINAL_SELECTED13_AND_GENUINE_RESOLUTION_NOT_BUILD_ADMISSION",
        "sourceMode": "application-resolution-v1", "sourceCommit": EXPECTED,
        "sourceTree": before["tree"], "sourceFilesOtherThanResolvedLockUnchanged": True,
        "workflowRun": os.environ["GITHUB_RUN_ID"], "workflowAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "workflowJob": os.environ["GITHUB_JOB"], "workflowSourceCommit": EXPECTED,
        "workflowFile": file_ref(SOURCE / ".github/workflows/pinkha-application-resolution.yml"),
        "request": file_ref(request_path), "sourceBefore": file_ref(EVIDENCE / "source-before.json"),
        "sourceAfter": file_ref(EVIDENCE / "source-after-preservation.json"),
        "currentModuleInputs": module_inputs, "currentNativeProduct": current_native_product,
        "currentNativeInputAdmission": native_input_admission, "currentGeneratedSwift": current_generated_swift,
        "currentApplicationMaterialization": materialization, "applicationResolution": application_resolution_ref,
        "physicalMaterializationPreservation": preservation,
        "nativeSourceManifestSHA256": MANIFEST_SHA, "sdkRevision": sdk["revision"],
        "sdkMarkerSHA256": hashlib.sha256(APPLICATION.marker_raw).hexdigest(),
        "originalLockSeedSHA256": LOCK_SHA, "actualResolvedLockSHA256": RESOLVED_LOCK_SHA,
        "nativeIdentity": identity, "controllerSHA256": sha(Path(__file__)),
        "toolchain": {"xcode": version, "swift": actual_swift_version}, "commands": COMMANDS,
        "selectedInstallerInvocations": 1, "originalInstallerChecks": 2, "genuineResolverInvocations": 1,
        "appCompilerInvocations": 0, "uiCompilerInvocations": 0, "macroApprovalInvocations": 0,
        "fullBuildAdmissionClaimed": False, "testsExecuted": 0, "runtimeAcceptance": False,
        "legacy1025ScopeClaimed": False, "historicalMain56Claimed": False,
        "physicalDeviceAcceptance": False, "releaseArchive": False,
        "distributionSigned": False, "testFlightUploaded": False,
    }
    write(EVIDENCE / "receipt.json", receipt)
    print(json.dumps({k: receipt[k] for k in ("status", "sourceCommit", "sourceTree", "genuineResolverInvocations", "testsExecuted")}), flush=True)
''')
caller_pair = caller.save('resolve_application.py')

spec_edit = Edit('application-inputs.json')
spec = json.loads(spec_edit.before)
spec.update(schema='pinkha-hosted-application-resolution-inputs-v1', sourceMode='application-resolution-v1',
            observationOnly=True, fullBuildAdmissionClaimed=False, owner=owner_pair['after'],
            sdkSourceCommit='d07c467bd4f7fc18c81ab1a6ac543f3fc1e36830',sourceContract=contract_pair['after'])
spec['normalGeneration'].update(
    status='ROOT_QUALIFIED_AND_COMMITTED',
    sourceCommit='d07c467bd4f7fc18c81ab1a6ac543f3fc1e36830',
    originalReceipt={
        **pin((ROOT/'originals/h6-normal-generation.receipt.json').read_text()),
        'repositoryPath':'docs/pinkha-wave3/20261130-h6-original-generator-actual/originals/receipt.json'},
    committedOutputs={
        'Package.swift':{'gitBlob':'52d5d0de543b0f8dac916587d98e8f2f8ee5f819','bytes':88986,
            'sha256':'593b442379bd32c1c5efadcb2cfcfdf1d4e7cab889b3c038c1d1a6ecfa80597a'},
        'docs/agent-sdk/unified-package-manifest.json':{
            'gitBlob':'0d526b78a57827fc74997368fb9aa65d34ec239d','bytes':4053,
            'sha256':'d8b724b1314b58ccdab2736041e126fd20a7c61782faa89f30f88be5d5df9562'}},
    actualRun={'repository':'davidpovarsky/hanlin-ai','runID':46386554860,'attempt':1,
        'jobID':141738270949,'workflowSourceCommit':'e32ff91374e1e833089d27aecc7fdf5f2a54bc52'})
spec['sourceContractBefore'] = pin((ROOT/'basis/application-source.adapter-follower.json').read_text())
spec['activationRequirements'] = [
    'Root reviewed SDK successor with the exact genuine full52 outputs, catalog and adapter rows',
    'Root reviewed current consumer merge with the two manifest corrections and all existing native/Swift inputs',
    'Exact source contract, normal generation originals and current module tree identities',
    'A distinct one-run rootWindow; ready remains false until Root binds it',
    'Actual local package table is an output only, never an invented admission table']
spec['remainingProductScope'] = ['Complete full Application graph approval', 'App/UI compilation', 'Runtime and owner acceptance']
spec_edit.replace(spec_edit.before, json.dumps(spec, indent=2)+'\n')
spec_pair = spec_edit.save('application-resolution-inputs.json')

request_edit = Edit('application-request.json')
request = json.loads(request_edit.before)
request['schema'] = 'pinkha-hosted-original-application-resolution-request-v1'
request['readyForResolution'] = request.pop('readyForBuild')
request['sourceMode'] = 'application-resolution-v1'
request['sdkRevision'] = 'd07c467bd4f7fc18c81ab1a6ac543f3fc1e36830'
current_modules = json.loads((ROOT/'originals/consumer-41b-modules.json').read_text())
assert current_modules['sha'] == 'f32a6402e51df84094456fe9712249fe21a4241d'
assert current_modules.get('truncated') is False and len(current_modules['tree']) == 29
request['moduleTrees'] = {'Modules/'+row['path']:row['sha'] for row in current_modules['tree']}
request['applicationInputsSHA256'] = spec_pair['after']['sha256']
request_edit.replace(request_edit.before, json.dumps(request, indent=2)+'\n')
request_pair = request_edit.save('application-resolution-request.json')

workflow = Edit('pinkha-application-build.yml')
workflow.replace('name: Pinkha Original Application Build', 'name: Pinkha Original Application Resolution')
workflow.replace('group: pinkha-application-${{ github.ref }}', 'group: pinkha-application-resolution-${{ github.ref }}')
workflow.replace('  current-app:', '  application-resolution:')
workflow.replace('Build original HanlinApplication App and complete UI runner', 'Install original selected13 and resolve the complete Application graph')
workflow.replace('          PINKHA_CI_WORK: ${{ runner.temp }}/pinkha-application-${{ github.run_id }}-${{ github.run_attempt }}',
                 '          PINKHA_CI_WORK: ${{ runner.temp }}/pinkha-application-resolution-${{ github.run_id }}-${{ github.run_attempt }}')
workflow.replace('python3 Tools/PinkhaHostedAcceptance/build_application.py', 'python3 Tools/PinkhaHostedAcceptance/resolve_application.py')
workflow.replace('--request Tools/PinkhaHostedAcceptance/application-request.json',
                 '--request Tools/PinkhaHostedAcceptance/application-resolution-request.json')
workflow.replace('Preserve original build evidence', 'Preserve complete original installation and resolution evidence')
workflow.replace('name: pinkha-application-evidence-${{ github.run_id }}-${{ github.run_attempt }}',
                 'name: pinkha-application-resolution-evidence-${{ github.run_id }}-${{ github.run_attempt }}')
workflow.replace('path: ${{ runner.temp }}/pinkha-application-${{ github.run_id }}-${{ github.run_attempt }}/evidence',
                 'path: ${{ runner.temp }}/pinkha-application-resolution-${{ github.run_id }}-${{ github.run_attempt }}/evidence')
workflow.replace('Preserve reusable App and UI Products', 'Preserve admitted original physical SDK and SourcePackages')
workflow.replace('name: pinkha-application-products-${{ github.run_id }}-${{ github.run_attempt }}',
                 'name: pinkha-application-resolution-materialization-${{ github.run_id }}-${{ github.run_attempt }}')
workflow.replace('path: ${{ runner.temp }}/pinkha-application-${{ github.run_id }}-${{ github.run_attempt }}/current-app-and-ui-products.tar.gz',
                 'path: ${{ runner.temp }}/pinkha-application-resolution-${{ github.run_id }}-${{ github.run_attempt }}/application-resolution-materialization.tar.gz')
workflow.replace('          compression-level: 0\n          if-no-files-found: error',
                 '          compression-level: 0\n          if-no-files-found: warn')
workflow_pair = workflow.save('pinkha-application-resolution.yml')

pairs = [owner_pair, helper_pair, caller_pair, contract_pair, spec_pair, request_pair, workflow_pair]
(ROOT / 'whole-source-inverse.json').write_text(json.dumps({'schema':'pinkha-original-application-resolution-source-inverse-v1',
    'status':'SOURCE_ONLY_NOT_EXECUTED','pairs':pairs},indent=2)+'\n')
print(json.dumps({'pairs':[{k:v for k,v in p.items() if k!='operations'} for p in pairs],
    'operations':sum(len(p['operations']) for p in pairs),'sourceOnly':True,'candidateImported':False,
    'targetCommands':0},indent=2))
