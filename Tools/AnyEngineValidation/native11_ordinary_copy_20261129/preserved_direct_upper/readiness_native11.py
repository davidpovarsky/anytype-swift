# Source-only candidate; no dispatch authorization is embedded in this file.
# The script_run transport writes its own temporary script. This coordinator
# creates no runtime/build/cache/output file and forks no process.
import os
import sys

_BOOTSTRAP_MARKER = "--isolated-native11-readiness-once"
if not (sys.flags.isolated == 1 and sys.flags.dont_write_bytecode == 1):
    if len(sys.argv) != 13 or not os.path.isabs(sys.executable):
        raise SystemExit("refuse ambiguous Native11 readiness isolation bootstrap")
    os.execv(sys.executable, [sys.executable, "-I", "-B",
                             os.path.abspath(__file__), _BOOTSTRAP_MARKER] + sys.argv[1:])
_bootstrap_used = len(sys.argv) == 14 and sys.argv[1] == _BOOTSTRAP_MARKER
_origin_arguments = sys.argv[2:] if _bootstrap_used else sys.argv[1:]
if (len(_origin_arguments) != 12 or
        _origin_arguments[0::2] != [
            "--plain-cache-origin-bytes", "--plain-cache-origin-sha",
            "--failed-cache-lower-receipt-bytes", "--failed-cache-lower-receipt-sha",
            "--failed-cache-lower-manifest-bytes", "--failed-cache-lower-manifest-sha"] or
        any(not _origin_arguments[index].isdecimal() or
            str(int(_origin_arguments[index])) != _origin_arguments[index] or
            not 0 < int(_origin_arguments[index]) <= maximum
            for index, maximum in ((1, 32768), (5, 32768), (9, 4*1024*1024))) or
        any(len(_origin_arguments[index]) != 64 or
            any(c not in "0123456789abcdef" for c in _origin_arguments[index])
            for index in (3, 7, 11)) or sys.flags.optimize):
    raise SystemExit("refuse missing or ambiguous exact Native11 origin pins")
sys.argv = [sys.argv[0]] + _origin_arguments

import hashlib
import json
import signal
import time

DISPATCHER_RAW = "import os,sys,stat,hashlib,json,time\nfrom pathlib import Path\n\n# Native11: same-PID exact source/origin admission after independent readiness.\n# Original Native9 and Native10 failures remain immutable and grant no acceptance.\n# Fresh Native11/Swift4 paths and the separate read-only failed lower are mandatory.\nPRIOR_TERMINAL_RAW=\"{\\\"status\\\": \\\"FAIL\\\", \\\"receipt\\\": null, \\\"errors\\\": [{\\\"type\\\": \\\"RuntimeError\\\", \\\"message\\\": \\\"unchanged memory admission before output creation\\\"}], \\\"completionErrors\\\": [], \\\"ownedOutputCreated\\\": false, \\\"ownedBuildCreated\\\": false, \\\"allOwnedGroupsPositivelyAbsent\\\": true}\"\nPRIOR_TOOL_RAW=\"{\\\"ok\\\":true,\\\"job\\\":{\\\"id\\\":\\\"job_4e81a5045987\\\",\\\"type\\\":\\\"job_result\\\",\\\"source\\\":\\\"exec@host_299cf75f6b338ecd\\\",\\\"severity\\\":\\\"warning\\\",\\\"tool\\\":\\\"exec\\\",\\\"host\\\":\\\"host_299cf75f6b338ecd\\\",\\\"status\\\":\\\"failed\\\",\\\"exit_code\\\":1,\\\"created_at\\\":1795891377.1607294,\\\"started_at\\\":\\\"2026-11-28T18:42:57.260337+00:00\\\",\\\"finished_at\\\":\\\"2026-11-28T18:42:57.380089+00:00\\\",\\\"duration_s\\\":0.12,\\\"error\\\":null,\\\"output_truncated\\\":false,\\\"timeout_s\\\":2550,\\\"read\\\":false,\\\"notified\\\":{\\\"telegram\\\":null,\\\"resend\\\":null},\\\"notify_spec\\\":{},\\\"output\\\":\\\"{\\\\\\\"status\\\\\\\": \\\\\\\"FAIL\\\\\\\", \\\\\\\"receipt\\\\\\\": null, \\\\\\\"errors\\\\\\\": [{\\\\\\\"type\\\\\\\": \\\\\\\"RuntimeError\\\\\\\", \\\\\\\"message\\\\\\\": \\\\\\\"unchanged memory admission before output creation\\\\\\\"}], \\\\\\\"completionErrors\\\\\\\": [], \\\\\\\"ownedOutputCreated\\\\\\\": false, \\\\\\\"ownedBuildCreated\\\\\\\": false, \\\\\\\"allOwnedGroupsPositivelyAbsent\\\\\\\": true}\\\"}}\"\nPRIOR2_TERMINAL_RAW=\"{\\\"absentPaths\\\": [\\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\\\", \\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\\\"], \\\"additionalDispatcherReserveBytes\\\": 134217728, \\\"cacheOwner\\\": [2064, 168240, 16832, 0, 0], \\\"childProcessesCreatedByDispatcher\\\": 0, \\\"developmentFreeBytes\\\": 8413978624, \\\"dispatchReadSeconds\\\": 0.003634100779891014, \\\"errors\\\": [{\\\"message\\\": \\\"original memory floor plus 128 MiB immediate dispatcher reserve\\\", \\\"type\\\": \\\"RuntimeError\\\"}], \\\"memAvailableBytes\\\": 2800517120, \\\"nativeControllerEntered\\\": false, \\\"newBuildCreatedByDispatcher\\\": false, \\\"newOutputCreatedByDispatcher\\\": false, \\\"observedUTC\\\": \\\"2026-11-28T18:53:38Z\\\", \\\"originalMemoryFloorBytes\\\": 3221225472, \\\"priorJob\\\": \\\"job_4e81a5045987\\\", \\\"priorTerminalGit\\\": \\\"603e4f644869d5dc5fff0cde3c56203dff2596f6\\\", \\\"priorTerminalSHA256\\\": \\\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\\\", \\\"priorToolGit\\\": \\\"be43d66dcc6568c4fe3ffef6463bf03110382d71\\\", \\\"priorToolSHA256\\\": \\\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\\\", \\\"requiredMemoryBytes\\\": 3355443200, \\\"rootFreeBytes\\\": 3838357504, \\\"schema\\\": \\\"pinkha-e-native9-dispatch2-v1\\\", \\\"sourceBytes\\\": 184363, \\\"sourceIdentity\\\": {\\\"atimeNS\\\": 1795891404148045745, \\\"bytes\\\": 184363, \\\"ctimeNS\\\": 1795891173332710220, \\\"device\\\": 2064, \\\"gid\\\": 0, \\\"inode\\\": 960301, \\\"mode\\\": 33152, \\\"mtimeNS\\\": 1795891173332710220, \\\"nlink\\\": 1, \\\"uid\\\": 0}, \\\"sourceSHA256\\\": \\\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\\\", \\\"status\\\": \\\"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION\\\"}\"\nPRIOR2_TOOL_RAW=\"{\\\"ok\\\":true,\\\"job\\\":{\\\"id\\\":\\\"job_cbd7047e92eb\\\",\\\"type\\\":\\\"job_result\\\",\\\"source\\\":\\\"exec@host_299cf75f6b338ecd\\\",\\\"severity\\\":\\\"warning\\\",\\\"tool\\\":\\\"exec\\\",\\\"host\\\":\\\"host_299cf75f6b338ecd\\\",\\\"status\\\":\\\"failed\\\",\\\"exit_code\\\":1,\\\"created_at\\\":1795892018.2397838,\\\"started_at\\\":\\\"2026-11-28T18:53:38.330194+00:00\\\",\\\"finished_at\\\":\\\"2026-11-28T18:53:38.435200+00:00\\\",\\\"duration_s\\\":0.11,\\\"error\\\":null,\\\"output_truncated\\\":false,\\\"timeout_s\\\":2550,\\\"read\\\":false,\\\"notified\\\":{\\\"telegram\\\":null,\\\"resend\\\":null},\\\"notify_spec\\\":{},\\\"output\\\":\\\"{\\\\\\\"absentPaths\\\\\\\": [\\\\\\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\\\\\\\", \\\\\\\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\\\\\\\", \\\\\\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\\\\\\\", \\\\\\\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\\\\\\\"], \\\\\\\"additionalDispatcherReserveBytes\\\\\\\": 134217728, \\\\\\\"cacheOwner\\\\\\\": [2064, 168240, 16832, 0, 0], \\\\\\\"childProcessesCreatedByDispatcher\\\\\\\": 0, \\\\\\\"developmentFreeBytes\\\\\\\": 8413978624, \\\\\\\"dispatchReadSeconds\\\\\\\": 0.003634100779891014, \\\\\\\"errors\\\\\\\": [{\\\\\\\"message\\\\\\\": \\\\\\\"original memory floor plus 128 MiB immediate dispatcher reserve\\\\\\\", \\\\\\\"type\\\\\\\": \\\\\\\"RuntimeError\\\\\\\"}], \\\\\\\"memAvailableBytes\\\\\\\": 2800517120, \\\\\\\"nativeControllerEntered\\\\\\\": false, \\\\\\\"newBuildCreatedByDispatcher\\\\\\\": false, \\\\\\\"newOutputCreatedByDispatcher\\\\\\\": false, \\\\\\\"observedUTC\\\\\\\": \\\\\\\"2026-11-28T18:53:38Z\\\\\\\", \\\\\\\"originalMemoryFloorBytes\\\\\\\": 3221225472, \\\\\\\"priorJob\\\\\\\": \\\\\\\"job_4e81a5045987\\\\\\\", \\\\\\\"priorTerminalGit\\\\\\\": \\\\\\\"603e4f644869d5dc5fff0cde3c56203dff2596f6\\\\\\\", \\\\\\\"priorTerminalSHA256\\\\\\\": \\\\\\\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\\\\\\\", \\\\\\\"priorToolGit\\\\\\\": \\\\\\\"be43d66dcc6568c4fe3ffef6463bf03110382d71\\\\\\\", \\\\\\\"priorToolSHA256\\\\\\\": \\\\\\\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\\\\\\\", \\\\\\\"requiredMemoryBytes\\\\\\\": 3355443200, \\\\\\\"rootFreeBytes\\\\\\\": 3838357504, \\\\\\\"schema\\\\\\\": \\\\\\\"pinkha-e-native9-dispatch2-v1\\\\\\\", \\\\\\\"sourceBytes\\\\\\\": 184363, \\\\\\\"sourceIdentity\\\\\\\": {\\\\\\\"atimeNS\\\\\\\": 1795891404148045745, \\\\\\\"bytes\\\\\\\": 184363, \\\\\\\"ctimeNS\\\\\\\": 1795891173332710220, \\\\\\\"device\\\\\\\": 2064, \\\\\\\"gid\\\\\\\": 0, \\\\\\\"inode\\\\\\\": 960301, \\\\\\\"mode\\\\\\\": 33152, \\\\\\\"mtimeNS\\\\\\\": 1795891173332710220, \\\\\\\"nlink\\\\\\\": 1, \\\\\\\"uid\\\\\\\": 0}, \\\\\\\"sourceSHA256\\\\\\\": \\\\\\\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\\\\\\\", \\\\\\\"status\\\\\\\": \\\\\\\"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION\\\\\\\"}\\\"}}\"\nRESOURCE_INPUTS=[{\"kind\":\"custody\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json\",\"bytes\":4038483,\"sha256\":\"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\",\"owner\":[2064,964791,16832,0,0]},{\"kind\":\"retirement\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json\",\"bytes\":1463248,\"sha256\":\"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\",\"owner\":[2064,970400,16832,0,0]}]\nRETIRED_RAM_PATHS=[\"/run/pinkha-w1-structural-component-20261128-attempt1\",\"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate\"]\nSOURCE_PATH=\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py\"\nNATIVE_SOURCE_BYTES=198023\nNATIVE_SOURCE_SHA256=\"39689f91b2017d5772ddb8d23d6062da7a99a51a7b82c640e97146a73846b776\"\nORIGIN_PATH=\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json\"\nORIGIN_PARENT_OWNER=[2064,1101866,16832,0,0]\nFAILED_RECEIPT_PATH=\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-lower-admission.json\"\nFAILED_MANIFEST_PATH=\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-lower-manifest.json\"\nFAILED_LIBRARY_SOURCE={\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_lower.py\",\"bytes\":51298,\"sha256\":\"1ae3860eba53718f68650a8dde897e58ea0c3954c2cdc5e4f1b271018660f9d8\",\"gitBlob\":\"a6ae82308032d0a77fd37da14d41f116df9c45bc\"}\nORIGIN_SCHEMA=\"pinkha-new-plain-go-cache-origin-admission-v3\"\nORIGIN_PASS=\"PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3\"\nHISTORICAL_ABSENT_PATHS=[\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\",\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\",\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\"]\nABSENT_PATHS=[\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11\",\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4\",\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt4-20261127\"]\nCACHE_PATH=\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\"\nCACHE_OWNER=[2064,168240,16832,0,0]\nMEMORY_FLOOR=3221225472\nMEMORY_RESERVE=134217728\nROOT_FLOOR=2281701376\nDEV_FLOOR=1577058304\nstarted=time.monotonic()\nobservation={\"schema\":\"pinkha-e-native11-private-cache-dispatch-v1\",\"status\":\"FAIL_NATIVE11_PRECHECK_BEFORE_NATIVE_EXECUTION\",\"nativeControllerEntered\":False,\"newOutputCreatedByDispatcher\":False,\"newBuildCreatedByDispatcher\":False,\"childProcessesCreatedByDispatcher\":0,\"priorJob\":\"job_4e81a5045987\",\"priorTerminalGit\":\"603e4f644869d5dc5fff0cde3c56203dff2596f6\",\"priorTerminalSHA256\":\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\",\"priorToolGit\":\"be43d66dcc6568c4fe3ffef6463bf03110382d71\",\"priorToolSHA256\":\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\",\"errors\":[]}\ndef require(condition,message):\n if not condition:raise RuntimeError(message)\ndef identity(value):\n return (value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,value.st_nlink,value.st_size,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)\ndef physical_parents(path):\n current=Path(\"/\")\n for part in path.parts[1:-1]:\n  current=current/part\n  require(stat.S_ISDIR(current.lstat().st_mode),\"declared physical directory parent: \"+str(current))\ndef read_resource(spec,keep):\n resource_path=Path(spec[\"path\"])\n physical_parents(resource_path)\n directory=resource_path.parent.lstat()\n require([directory.st_dev,directory.st_ino,directory.st_mode,directory.st_uid,directory.st_gid]==spec[\"owner\"],\"exact resource receipt directory owner\")\n before_resource=resource_path.lstat()\n require(stat.S_ISREG(before_resource.st_mode) and stat.S_IMODE(before_resource.st_mode)==0o600 and before_resource.st_uid==before_resource.st_gid==0 and before_resource.st_nlink==1 and before_resource.st_size==spec[\"bytes\"] and 0<spec[\"bytes\"]<8*1024*1024,\"exact bounded resource receipt\")\n resource_fd=os.open(resource_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)\n digest=hashlib.sha256();size=0;kept=[]\n try:\n  require(identity(os.fstat(resource_fd))==identity(before_resource),\"resource receipt descriptor identity\")\n  while size<=spec[\"bytes\"]:\n   part=os.read(resource_fd,min(65536,spec[\"bytes\"]+1-size))\n   if not part:break\n   size+=len(part);digest.update(part)\n   if keep:kept.append(part)\n  require(size==spec[\"bytes\"] and digest.hexdigest()==spec[\"sha256\"],\"complete resource receipt hash\")\n  require(identity(os.fstat(resource_fd))==identity(before_resource)==identity(resource_path.lstat()),\"resource receipt complete metadata unchanged\")\n finally:os.close(resource_fd)\n observation.setdefault(\"resourceInputs\",[]).append({\"kind\":spec[\"kind\"],\"path\":spec[\"path\"],\"bytes\":size,\"sha256\":spec[\"sha256\"],\"parentOwner\":spec[\"owner\"],\"identity\":dict(zip((\"device\",\"inode\",\"mode\",\"uid\",\"gid\",\"nlink\",\"bytes\",\"atimeNS\",\"mtimeNS\",\"ctimeNS\"),identity(before_resource)))})\n return b\"\".join(kept) if keep else None\ntry:\n require(os.geteuid()==0 and os.uname().nodename==\"torah-social\" and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,\"authorized isolated Oracle identity\")\n require(len(sys.argv)==13 and sys.argv[1::2]==[\n  \"--plain-cache-origin-bytes\",\"--plain-cache-origin-sha\",\n  \"--failed-cache-lower-receipt-bytes\",\"--failed-cache-lower-receipt-sha\",\n  \"--failed-cache-lower-manifest-bytes\",\"--failed-cache-lower-manifest-sha\"],\n  \"all twelve exact independent origin invocation tokens\")\n for index,maximum in ((2,32768),(6,32768),(10,4*1024*1024)):\n  require(sys.argv[index].isdecimal() and str(int(sys.argv[index]))==sys.argv[index] and\n   0<int(sys.argv[index])<=maximum,\"bounded exact independently supplied origin bytes\")\n for index in (4,8,12):\n  require(len(sys.argv[index])==64 and all(c in \"0123456789abcdef\" for c in sys.argv[index]),\n   \"mandatory complete original control SHA256\")\n origin_bytes=int(sys.argv[2]);origin_sha=sys.argv[4]\n failed_receipt={\"path\":FAILED_RECEIPT_PATH,\"bytes\":int(sys.argv[6]),\"sha256\":sys.argv[8]}\n failed_manifest={\"path\":FAILED_MANIFEST_PATH,\"bytes\":int(sys.argv[10]),\"sha256\":sys.argv[12]}\n failed_lower={\"receipt\":failed_receipt,\"manifest\":failed_manifest}\n observation[\"preservedNative9Failure\"]={\"job\":\"job_c40dbe18daae\",\"status\":\"failed\",\"exitCode\":1,\"receiptGit\":\"22f8b7bdf54f029ba3ef31748046c473e2592be8\",\"receiptBytes\":321992,\"receiptSHA256\":\"856fb3189a176103577c1ffb341c5e7196b4bb106e2cbbd6b2d718b320695e85\",\"failureRetained\":True,\"zeroEffectClaim\":False}\n require(hashlib.sha256(PRIOR_TERMINAL_RAW.encode()).hexdigest()==\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\",\"exact prior terminal bytes\")\n require(hashlib.sha256(PRIOR_TOOL_RAW.encode()).hexdigest()==\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\",\"exact prior tool bytes\")\n prior=json.loads(PRIOR_TERMINAL_RAW)\n tool=json.loads(PRIOR_TOOL_RAW)\n require(tool[\"job\"][\"id\"]==\"job_4e81a5045987\" and tool[\"job\"][\"output\"]==PRIOR_TERMINAL_RAW and tool[\"job\"][\"exit_code\"]==1,\"separate actual prior failed invocation\")\n require(prior[\"status\"]==\"FAIL\" and prior[\"receipt\"] is None and prior[\"ownedOutputCreated\"] is False and prior[\"ownedBuildCreated\"] is False and prior[\"allOwnedGroupsPositivelyAbsent\"] is True and prior[\"completionErrors\"]==[] and prior[\"errors\"]==[{\"type\":\"RuntimeError\",\"message\":\"unchanged memory admission before output creation\"}],\"prior failure admits no output-name reuse unless fresh absence also holds\")\n require(hashlib.sha256(PRIOR2_TERMINAL_RAW.encode()).hexdigest()==\"fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d\",\"exact second terminal bytes\")\n require(hashlib.sha256(PRIOR2_TOOL_RAW.encode()).hexdigest()==\"c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750\",\"exact second tool bytes\")\n prior2=json.loads(PRIOR2_TERMINAL_RAW)\n tool2=json.loads(PRIOR2_TOOL_RAW)\n require(tool2[\"job\"][\"id\"]==\"job_cbd7047e92eb\" and tool2[\"job\"][\"output\"]==PRIOR2_TERMINAL_RAW and tool2[\"job\"][\"exit_code\"]==1 and tool2[\"job\"][\"output_truncated\"] is False,\"separate second actual failed invocation\")\n require(prior2[\"schema\"]==\"pinkha-e-native9-dispatch2-v1\" and prior2[\"status\"]==\"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION\" and prior2[\"nativeControllerEntered\"] is False and prior2[\"newOutputCreatedByDispatcher\"] is False and prior2[\"newBuildCreatedByDispatcher\"] is False and prior2[\"childProcessesCreatedByDispatcher\"]==0,\"second refusal had no native/output/build/child effect\")\n require(prior2[\"errors\"]==[{\"message\":\"original memory floor plus 128 MiB immediate dispatcher reserve\",\"type\":\"RuntimeError\"}] and prior2[\"memAvailableBytes\"]==2800517120 and prior2[\"requiredMemoryBytes\"]==MEMORY_FLOOR+MEMORY_RESERVE and prior2[\"absentPaths\"]==HISTORICAL_ABSENT_PATHS and prior2[\"cacheOwner\"]==CACHE_OWNER and prior2[\"sourceSHA256\"]==\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\",\"exact second memory refusal remains a failure\")\n observation[\"secondPriorJob\"]=\"job_cbd7047e92eb\"\n observation[\"secondPriorTerminalGit\"]=\"05594b56fd93c7a0c5f6e080fcf10b523b7da266\"\n observation[\"secondPriorTerminalSHA256\"]=\"fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d\"\n observation[\"secondPriorToolGit\"]=\"ade1abcee022aeb88a5953120d329cd9d3f2b767\"\n observation[\"secondPriorToolSHA256\"]=\"c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750\"\n require(len(RESOURCE_INPUTS)==2 and sum(item[\"bytes\"] for item in RESOURCE_INPUTS)==5501731,\"finite two-resource-record scope\")\n read_resource(RESOURCE_INPUTS[0],False)\n retirement_raw=read_resource(RESOURCE_INPUTS[1],True)\n retirement=json.loads(retirement_raw)\n require(retirement[\"schema\"]==\"pinkha-generated-ram-retirement-v1\" and retirement[\"status\"]==\"PASS_EXACT_GENERATED_RAM_RETIRED_AFTER_VERIFIED_CUSTODY\",\"actual completed resource change\")\n require(retirement[\"custodyPath\"]==RESOURCE_INPUTS[0][\"path\"] and retirement[\"custodyBytes\"]==RESOURCE_INPUTS[0][\"bytes\"] and retirement[\"custodySHA256\"]==RESOURCE_INPUTS[0][\"sha256\"] and retirement[\"custodyRootOwner\"]==RESOURCE_INPUTS[0][\"owner\"],\"retirement joins whole exact custody manifest\")\n require(retirement[\"sourceRoots\"]==RETIRED_RAM_PATHS and retirement[\"retiredFiles\"]==5822 and retirement[\"retiredDirectories\"]==1135 and retirement[\"retiredLogicalBytes\"]==370100158 and retirement[\"retiredAllocatedFileBytes\"]==390639616 and len(retirement[\"retiredFileInventory\"])==5822 and len(retirement[\"retiredDirectoryInventory\"])==1135,\"exact two generated cohorts retired\")\n for key in (\"standaloneByteCustodyNotOverlayRestore\",\"originalOverlayXattrsPreservedInCustodyManifest\",\"originalCohortBeforeAndAfterCopiesVerified\",\"allOriginalRootsAbsent\",\"allCustodyFilesAndMetadataUnchanged\"):\n  require(retirement[key] is True,\"qualified resource result flag \"+key)\n for key in (\"historicalRuntimeReceiptsModified\",\"accountDataTouched\",\"sharedT2CacheTouched\"):\n  require(retirement[key] is False,\"resource isolation flag \"+key)\n for key in (\"compilerInvocations\",\"nativeInvocations\",\"processSignals\",\"children\"):\n  require(retirement[key]==0,\"resource operation has no executable workload \"+key)\n observation[\"resourceChange\"]={\"retirementSHA256\":RESOURCE_INPUTS[1][\"sha256\"],\"custodySHA256\":RESOURCE_INPUTS[0][\"sha256\"],\"retiredFiles\":5822,\"retiredDirectories\":1135,\"retiredAllocatedFileBytes\":390639616,\"standaloneByteCustodyNotAdmittedCompilerCache\":True,\"newCompilerOrNativeCredit\":False}\n del retirement,retirement_raw\n observation[\"retiredRAMRootsAbsent\"]=[]\n for name in RETIRED_RAM_PATHS:\n  retired_path=Path(name);physical_parents(retired_path)\n  try:retired_path.lstat()\n  except FileNotFoundError:pass\n  else:raise RuntimeError(\"expected retired generated RAM root remains: \"+name)\n  observation[\"retiredRAMRootsAbsent\"].append(name)\n path=Path(SOURCE_PATH)\n physical_parents(path)\n before=path.lstat()\n require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o600 and before.st_uid==before.st_gid==0 and before.st_nlink==1 and before.st_size==NATIVE_SOURCE_BYTES,\"exact installed native controller identity\")\n fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)\n try:\n  require(identity(os.fstat(fd))==identity(before),\"native source fd full identity\")\n  parts=[];total=0\n  while total<=NATIVE_SOURCE_BYTES:\n   part=os.read(fd,min(65536,NATIVE_SOURCE_BYTES+1-total))\n   if not part:break\n   parts.append(part);total+=len(part)\n  source=b\"\".join(parts)\n  require(len(source)==NATIVE_SOURCE_BYTES and hashlib.sha256(source).hexdigest()==NATIVE_SOURCE_SHA256,\"exact reviewed native controller whole pin\")\n  require(identity(os.fstat(fd))==identity(before)==identity(path.lstat()),\"native source full identity unchanged\")\n finally:os.close(fd)\n observation[\"sourceSHA256\"]=NATIVE_SOURCE_SHA256\n observation[\"sourceBytes\"]=len(source)\n observation[\"sourceIdentity\"]=dict(zip((\"device\",\"inode\",\"mode\",\"uid\",\"gid\",\"nlink\",\"bytes\",\"atimeNS\",\"mtimeNS\",\"ctimeNS\"),identity(before)))\n origin_pin={\"path\":ORIGIN_PATH,\"bytes\":origin_bytes,\"sha256\":origin_sha}\n origin_raw=read_resource(dict(origin_pin,kind=\"plain-cache-origin\",owner=ORIGIN_PARENT_OWNER),True)\n origin=json.loads(origin_raw)\n require(origin[\"schema\"]==ORIGIN_SCHEMA and origin[\"status\"]==ORIGIN_PASS and origin[\"counts\"]=={\"before\":6513,\"after\":6513,\"hashedBytes\":347876210,\"hashedFiles\":5742},\"complete successful exact original byte admission\")\n for name in (\"all6513CurrentTenFieldsExact\",\"all6513OldNineNonAtimeFieldsExact\",\"all5742WholeFileSHA256Exact\",\"allCurrentCopyMetadataAndXattrsUnchanged\",\"onlyExplicitAtimeTransitionsApplied\",\"inputsBeforeAfterExact\"):\n  require(origin[name] is True,\"required original byte-admission flag \"+name)\n require(origin[\"projectWrites\"]==origin[\"children\"]==origin[\"mountsOrCacheMutations\"]==0 and origin[\"copiedPayloadEmitted\"] is False and origin[\"originalOverlayRestorationClaim\"] is False,\"original byte admission has no cache mutation or restoration claim\")\n observation[\"originReceipt\"]=dict(origin_pin)\n observation[\"originProducerSource\"]=origin[\"librarySource\"]\n observation[\"originProducerAndCurrentMetadataRecheckedByNativeController\"]=False\n del origin,origin_raw\n failed_raw=read_resource(dict(failed_receipt,kind=\"failed-native10-lower-admission\",owner=ORIGIN_PARENT_OWNER),True)\n failed_envelope=json.loads(failed_raw)\n require(type(failed_envelope) is dict and set(failed_envelope)=={\"ok\",\"job\"} and\n  failed_envelope[\"ok\"] is True,\"original failed-lower admission job envelope\")\n failed_job=failed_envelope[\"job\"]\n require(failed_job[\"status\"]==\"succeeded\" and type(failed_job[\"exit_code\"]) is int and\n  failed_job[\"exit_code\"]==0 and failed_job[\"error\"] is None and\n  failed_job[\"output_truncated\"] is False and type(failed_job[\"timeout_s\"]) is int and\n  failed_job[\"timeout_s\"]==60 and failed_job[\"source\"]==\"script_run@host_299cf75f6b338ecd\" and\n  failed_job[\"tool\"]==\"script_run\" and failed_job[\"host\"]==\"host_299cf75f6b338ecd\",\n  \"successful original byte-admission job, never provisional candidate alone\")\n failed_output=failed_job[\"output\"]\n require(type(failed_output) is str and 0<len(failed_output.encode(\"utf-8\"))<=32768 and\n  len(failed_output.splitlines())==1,\"one bounded original admission final stdout\")\n failed_stdout=json.loads(failed_output)\n require(failed_stdout[\"schema\"]==\"pinkha-failed-native10-cache-lower-byte-admission-v1\" and\n  failed_stdout[\"status\"]==\"PASS_FAILED_NATIVE10_CACHE_BYTES_AS_READONLY_LOWER_NOT_NATIVE_ACCEPTANCE\" and\n  failed_stdout[\"producerSource\"]==FAILED_LIBRARY_SOURCE and failed_stdout[\"manifest\"]==failed_manifest,\n  \"current exact separately admitted lower source and complete manifest pin\")\n for name in (\"allCacheMetadataNamesXattrsExact\",\"allProvenanceBytesAndMetadataExact\",\"allOutputBytesAndMetadataExact\"):\n  require(failed_stdout[name] is True,\"original lower-admission final flag \"+name)\n require(failed_stdout[\"policy\"][\"native10OutcomePreserved\"]==\"FAIL\" and\n  failed_stdout[\"policy\"][\"newTestEventsCredited\"]==0 and\n  failed_stdout[\"policy\"][\"nativeAcceptance\"] is False and\n  failed_stdout[\"policy\"][\"cacheHitOrBuildFitClaim\"] is False and\n  failed_stdout[\"policy\"][\"readOnlyLowerOnly\"] is True,\"failed native outcome remains unqualified\")\n read_resource(dict(failed_manifest,kind=\"failed-native10-lower-manifest\",owner=ORIGIN_PARENT_OWNER),False)\n observation[\"failedCacheLower\"]=failed_lower\n observation[\"failedCacheLowerProducerSource\"]=FAILED_LIBRARY_SOURCE\n observation[\"failedCacheLowerCurrentMetadataRecheckedByNativeController\"]=False\n observation[\"preservedNative10Failure\"]={\"job\":\"job_ca11912e067d\",\"status\":\"failed\",\"exitCode\":1,\n  \"originalToolGit\":\"8aab1ef21d360d9264c0fa6aa3d4545ee7325fdc\",\"originalToolBytes\":10934,\n  \"originalToolSHA256\":\"5f4b5afd3d85adf85098ceba06e8624a80613f4681a3ee6353255d4dd9c8ff48\",\n  \"failureRetained\":True,\"newNativeOrTestCredit\":False,\n  \"fullFailureAndCurrentInputMetadataJoinOwnedByNativeController\":True}\n del failed_raw,failed_envelope,failed_job,failed_output,failed_stdout\n cache=Path(CACHE_PATH)\n physical_parents(cache)\n cache_stat=cache.lstat()\n require(stat.S_ISDIR(cache_stat.st_mode) and [cache_stat.st_dev,cache_stat.st_ino,cache_stat.st_mode,cache_stat.st_uid,cache_stat.st_gid]==CACHE_OWNER,\"exact selected T2 directory owner\")\n observation[\"cacheOwner\"]=CACHE_OWNER\n observation[\"absentPaths\"]=[]\n for name in ABSENT_PATHS:\n  candidate=Path(name);physical_parents(candidate)\n  try:candidate.lstat()\n  except FileNotFoundError:pass\n  else:raise RuntimeError(\"preserve existing runtime/build path: \"+name)\n  observation[\"absentPaths\"].append(name)\n root_fs=os.statvfs(\"/\")\n dev_fs=os.statvfs(\"/mnt/development\")\n observation[\"rootFreeBytes\"]=root_fs.f_bavail*root_fs.f_frsize\n observation[\"developmentFreeBytes\"]=dev_fs.f_bavail*dev_fs.f_frsize\n require(observation[\"rootFreeBytes\"]>ROOT_FLOOR,\"unchanged native ROOT admission\")\n require(observation[\"developmentFreeBytes\"]>DEV_FLOOR,\"unchanged native DEV admission\")\n sys.argv=[\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py\",\"--root\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11\",\"--source-receipt\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/receipt.json\",\"--source-receipt-sha\",\"e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a\",\"--module-receipt-sha\",\"2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20\",\"--historical-custody-sha\",\"3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38\",\"--source-completion-sha\",\"7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c\"]+[\"--plain-cache-origin-bytes\",str(origin_bytes),\"--plain-cache-origin-sha\",origin_sha,\n  \"--failed-cache-lower-receipt-bytes\",str(failed_receipt[\"bytes\"]),\"--failed-cache-lower-receipt-sha\",failed_receipt[\"sha256\"],\n  \"--failed-cache-lower-manifest-bytes\",str(failed_manifest[\"bytes\"]),\"--failed-cache-lower-manifest-sha\",failed_manifest[\"sha256\"]]\n observation[\"nativeArgv\"]=list(sys.argv)\n scope={\"__name__\":\"__main__\",\"__file__\":str(path),\"__package__\":None}\n # This is the final external sample. There is no wait, loop, target import or\n # separate process between the reserve check and the unchanged native entry.\n with open(\"/proc/meminfo\",\"rb\") as memory_file:memory_raw=memory_file.read(16385)\n require(len(memory_raw)<=16384,\"bounded MemAvailable metadata\")\n memory_rows=[line.split() for line in memory_raw.splitlines() if line.startswith(b\"MemAvailable:\")]\n require(len(memory_rows)==1 and len(memory_rows[0])==3 and memory_rows[0][0]==b\"MemAvailable:\" and memory_rows[0][1].isdigit() and memory_rows[0][2]==b\"kB\",\"one exact MemAvailable value\")\n observation[\"memAvailableBytes\"]=int(memory_rows[0][1])*1024\n observation[\"requiredMemoryBytes\"]=MEMORY_FLOOR+MEMORY_RESERVE\n observation[\"originalMemoryFloorBytes\"]=MEMORY_FLOOR\n observation[\"additionalDispatcherReserveBytes\"]=MEMORY_RESERVE\n observation[\"observedUTC\"]=time.strftime(\"%Y-%m-%dT%H:%M:%SZ\",time.gmtime())\n observation[\"dispatchReadSeconds\"]=time.monotonic()-started\n require(observation[\"dispatchReadSeconds\"]<10,\"bounded no-wait dispatch preparation\")\n require(observation[\"memAvailableBytes\"]>=MEMORY_FLOOR+MEMORY_RESERVE,\"original memory floor plus 128 MiB immediate dispatcher reserve\")\n observation[\"status\"]=\"PASS_NATIVE11_PRECHECK_NATIVE_RESULT_PENDING\"\n print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)\nexcept BaseException as error:\n observation[\"errors\"].append({\"type\":type(error).__name__,\"message\":str(error)})\n print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)\n raise SystemExit(1)\n# The original runner owns every full-source/custody/resource/child/output check.\n# No dispatcher policy is installed into it and no automatic retry is possible.\nexec(compile(source,str(path),\"exec\"),scope,scope)\n"
THIRD_TERMINAL_RAW = "{\"absentPaths\": [\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\", \"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\", \"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\", \"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\"], \"additionalDispatcherReserveBytes\": 134217728, \"cacheOwner\": [2064, 168240, 16832, 0, 0], \"childProcessesCreatedByDispatcher\": 0, \"developmentFreeBytes\": 7512911872, \"dispatchReadSeconds\": 0.0287418058142066, \"errors\": [{\"message\": \"original memory floor plus 128 MiB immediate dispatcher reserve\", \"type\": \"RuntimeError\"}], \"memAvailableBytes\": 2931937280, \"nativeControllerEntered\": false, \"newBuildCreatedByDispatcher\": false, \"newOutputCreatedByDispatcher\": false, \"observedUTC\": \"2026-11-28T19:22:53Z\", \"originalMemoryFloorBytes\": 3221225472, \"priorJob\": \"job_4e81a5045987\", \"priorTerminalGit\": \"603e4f644869d5dc5fff0cde3c56203dff2596f6\", \"priorTerminalSHA256\": \"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\", \"priorToolGit\": \"be43d66dcc6568c4fe3ffef6463bf03110382d71\", \"priorToolSHA256\": \"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\", \"requiredMemoryBytes\": 3355443200, \"resourceChange\": {\"custodySHA256\": \"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\", \"newCompilerOrNativeCredit\": false, \"retiredAllocatedFileBytes\": 390639616, \"retiredDirectories\": 1135, \"retiredFiles\": 5822, \"retirementSHA256\": \"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\", \"standaloneByteCustodyNotAdmittedCompilerCache\": true}, \"resourceInputs\": [{\"bytes\": 4038483, \"identity\": {\"atimeNS\": 1795892905758753582, \"bytes\": 4038483, \"ctimeNS\": 1795892905760753594, \"device\": 2064, \"gid\": 0, \"inode\": 970385, \"mode\": 33152, \"mtimeNS\": 1795892905760753594, \"nlink\": 1, \"uid\": 0}, \"kind\": \"custody\", \"parentOwner\": [2064, 964791, 16832, 0, 0], \"path\": \"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json\", \"sha256\": \"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\"}, {\"bytes\": 1463248, \"identity\": {\"atimeNS\": 1795893284606949074, \"bytes\": 1463248, \"ctimeNS\": 1795893284606949074, \"device\": 2064, \"gid\": 0, \"inode\": 970402, \"mode\": 33152, \"mtimeNS\": 1795893284606949074, \"nlink\": 1, \"uid\": 0}, \"kind\": \"retirement\", \"parentOwner\": [2064, 970400, 16832, 0, 0], \"path\": \"/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json\", \"sha256\": \"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\"}], \"retiredRAMRootsAbsent\": [\"/run/pinkha-w1-structural-component-20261128-attempt1\", \"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate\"], \"rootFreeBytes\": 3819626496, \"schema\": \"pinkha-e-native9-dispatch3-v1\", \"secondPriorJob\": \"job_cbd7047e92eb\", \"secondPriorTerminalGit\": \"05594b56fd93c7a0c5f6e080fcf10b523b7da266\", \"secondPriorTerminalSHA256\": \"fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d\", \"secondPriorToolGit\": \"ade1abcee022aeb88a5953120d329cd9d3f2b767\", \"secondPriorToolSHA256\": \"c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750\", \"sourceBytes\": 184363, \"sourceIdentity\": {\"atimeNS\": 1795891404148045745, \"bytes\": 184363, \"ctimeNS\": 1795891173332710220, \"device\": 2064, \"gid\": 0, \"inode\": 960301, \"mode\": 33152, \"mtimeNS\": 1795891173332710220, \"nlink\": 1, \"uid\": 0}, \"sourceSHA256\": \"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\", \"status\": \"FAIL_DISPATCH3_BEFORE_NATIVE_EXECUTION\"}"
THIRD_TOOL_RAW = "{\"ok\":true,\"job\":{\"id\":\"job_49a7d7140b62\",\"type\":\"job_result\",\"source\":\"exec@host_299cf75f6b338ecd\",\"severity\":\"warning\",\"tool\":\"exec\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"failed\",\"exit_code\":1,\"created_at\":1795893773.6257784,\"started_at\":\"2026-11-28T19:22:53.713952+00:00\",\"finished_at\":\"2026-11-28T19:22:53.802805+00:00\",\"duration_s\":0.09,\"error\":null,\"output_truncated\":false,\"timeout_s\":2550,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"absentPaths\\\": [\\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\\\", \\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\\\"], \\\"additionalDispatcherReserveBytes\\\": 134217728, \\\"cacheOwner\\\": [2064, 168240, 16832, 0, 0], \\\"childProcessesCreatedByDispatcher\\\": 0, \\\"developmentFreeBytes\\\": 7512911872, \\\"dispatchReadSeconds\\\": 0.0287418058142066, \\\"errors\\\": [{\\\"message\\\": \\\"original memory floor plus 128 MiB immediate dispatcher reserve\\\", \\\"type\\\": \\\"RuntimeError\\\"}], \\\"memAvailableBytes\\\": 2931937280, \\\"nativeControllerEntered\\\": false, \\\"newBuildCreatedByDispatcher\\\": false, \\\"newOutputCreatedByDispatcher\\\": false, \\\"observedUTC\\\": \\\"2026-11-28T19:22:53Z\\\", \\\"originalMemoryFloorBytes\\\": 3221225472, \\\"priorJob\\\": \\\"job_4e81a5045987\\\", \\\"priorTerminalGit\\\": \\\"603e4f644869d5dc5fff0cde3c56203dff2596f6\\\", \\\"priorTerminalSHA256\\\": \\\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\\\", \\\"priorToolGit\\\": \\\"be43d66dcc6568c4fe3ffef6463bf03110382d71\\\", \\\"priorToolSHA256\\\": \\\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\\\", \\\"requiredMemoryBytes\\\": 3355443200, \\\"resourceChange\\\": {\\\"custodySHA256\\\": \\\"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\\\", \\\"newCompilerOrNativeCredit\\\": false, \\\"retiredAllocatedFileBytes\\\": 390639616, \\\"retiredDirectories\\\": 1135, \\\"retiredFiles\\\": 5822, \\\"retirementSHA256\\\": \\\"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\\\", \\\"standaloneByteCustodyNotAdmittedCompilerCache\\\": true}, \\\"resourceInputs\\\": [{\\\"bytes\\\": 4038483, \\\"identity\\\": {\\\"atimeNS\\\": 1795892905758753582, \\\"bytes\\\": 4038483, \\\"ctimeNS\\\": 1795892905760753594, \\\"device\\\": 2064, \\\"gid\\\": 0, \\\"inode\\\": 970385, \\\"mode\\\": 33152, \\\"mtimeNS\\\": 1795892905760753594, \\\"nlink\\\": 1, \\\"uid\\\": 0}, \\\"kind\\\": \\\"custody\\\", \\\"parentOwner\\\": [2064, 964791, 16832, 0, 0], \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json\\\", \\\"sha256\\\": \\\"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\\\"}, {\\\"bytes\\\": 1463248, \\\"identity\\\": {\\\"atimeNS\\\": 1795893284606949074, \\\"bytes\\\": 1463248, \\\"ctimeNS\\\": 1795893284606949074, \\\"device\\\": 2064, \\\"gid\\\": 0, \\\"inode\\\": 970402, \\\"mode\\\": 33152, \\\"mtimeNS\\\": 1795893284606949074, \\\"nlink\\\": 1, \\\"uid\\\": 0}, \\\"kind\\\": \\\"retirement\\\", \\\"parentOwner\\\": [2064, 970400, 16832, 0, 0], \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json\\\", \\\"sha256\\\": \\\"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\\\"}], \\\"retiredRAMRootsAbsent\\\": [\\\"/run/pinkha-w1-structural-component-20261128-attempt1\\\", \\\"/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate\\\"], \\\"rootFreeBytes\\\": 3819626496, \\\"schema\\\": \\\"pinkha-e-native9-dispatch3-v1\\\", \\\"secondPriorJob\\\": \\\"job_cbd7047e92eb\\\", \\\"secondPriorTerminalGit\\\": \\\"05594b56fd93c7a0c5f6e080fcf10b523b7da266\\\", \\\"secondPriorTerminalSHA256\\\": \\\"fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d\\\", \\\"secondPriorToolGit\\\": \\\"ade1abcee022aeb88a5953120d329cd9d3f2b767\\\", \\\"secondPriorToolSHA256\\\": \\\"c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750\\\", \\\"sourceBytes\\\": 184363, \\\"sourceIdentity\\\": {\\\"atimeNS\\\": 1795891404148045745, \\\"bytes\\\": 184363, \\\"ctimeNS\\\": 1795891173332710220, \\\"device\\\": 2064, \\\"gid\\\": 0, \\\"inode\\\": 960301, \\\"mode\\\": 33152, \\\"mtimeNS\\\": 1795891173332710220, \\\"nlink\\\": 1, \\\"uid\\\": 0}, \\\"sourceSHA256\\\": \\\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\\\", \\\"status\\\": \\\"FAIL_DISPATCH3_BEFORE_NATIVE_EXECUTION\\\"}\"}}"
EXPECTED_RESOURCES = json.loads("[{\"kind\":\"custody\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json\",\"bytes\":4038483,\"sha256\":\"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1\",\"owner\":[2064,964791,16832,0,0]},{\"kind\":\"retirement\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json\",\"bytes\":1463248,\"sha256\":\"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9\",\"owner\":[2064,970400,16832,0,0]}]")
EXPECTED_ABSENT_PATHS = json.loads("[\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\",\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\",\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\"]")
DISPATCHER_BYTES = 27372
DISPATCHER_SHA256 = "d54ccf216e1477a88ca553e3d8e1ec7f5f65a403c0293ddf4f9d7f72f97cd8b8"
MEMORY_FLOOR = 3221225472
MEMORY_RESERVE = 134217728
REQUIRED_MEMORY = MEMORY_FLOOR + MEMORY_RESERVE
SAMPLE_INTERVAL_SECONDS = 5.0
WAIT_LIMIT_SECONDS = 600.0
MAX_SAMPLES = 120
CONSECUTIVE_REQUIRED = 3
STDOUT_LIMIT = 65536
TERMINAL_RESERVE = 8192
stdout_bytes = 0
alarm_installed = False
previous_alarm_handler = None
started = time.monotonic()
report = {
    "schema": "pinkha-e-native11-readiness-coordinator-v1",
    "status": "FAIL_READINESS_BEFORE_DISPATCHER",
    "pid": os.getpid(),
    "isolated": bool(sys.flags.isolated),
    "dontWriteBytecode": bool(sys.flags.dont_write_bytecode),
    "samePIDIsolationBootstrapUsed": _bootstrap_used,
    "originReceiptInvocationArguments": list(_origin_arguments),
    "ingress": "sentinel_script_run-python3",
    "transportTemporaryScriptSeparate": True,
    "coordinatorCreatedChildren": 0,
    "coordinatorCreatedRuntimeBuildOrCacheOutputs": False,
    "dispatcherInvocationCount": 0,
    "nativeResult": "NOT_ENTERED_BY_COORDINATOR",
    "sampleIntervalSeconds": SAMPLE_INTERVAL_SECONDS,
    "maximumSamples": MAX_SAMPLES,
    "maximumWaitingSeconds": WAIT_LIMIT_SECONDS,
    "requiredConsecutiveSamples": CONSECUTIVE_REQUIRED,
    "originalMemoryFloorBytes": MEMORY_FLOOR,
    "additionalDispatcherReserveBytes": MEMORY_RESERVE,
    "requiredMemoryBytes": REQUIRED_MEMORY,
    "sampleCount": 0,
    "consecutiveQualifiedSamples": 0,
    "minimumObservedMemoryBytes": None,
    "maximumObservedMemoryBytes": None,
    "lastMemoryBytes": None,
    "lastSampleElapsedSeconds": None,
    "errors": []
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def emit(value, terminal=False):
    global stdout_bytes
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
    size = len(raw.encode("utf-8"))
    require(size <= (TERMINAL_RESERVE if terminal else 4096),
            "bounded readiness record")
    require(stdout_bytes + size <= STDOUT_LIMIT - (0 if terminal else TERMINAL_RESERVE),
            "bounded readiness stdout with terminal reserve")
    sys.stdout.write(raw)
    sys.stdout.flush()
    stdout_bytes += size

def check_raw(raw, count, digest, label):
    encoded = raw.encode("utf-8")
    require(len(encoded) == count and hashlib.sha256(encoded).hexdigest() == digest,
            "exact embedded " + label)
    return encoded

def memory_available():
    fd = os.open("/proc/meminfo", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        chunks = []
        total = 0
        while total < 16385:
            chunk = os.read(fd, 16385 - total)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        raw = b"".join(chunks)
    finally:
        os.close(fd)
    require(len(raw) <= 16384, "bounded complete MemAvailable metadata")
    rows = [row.split() for row in raw.splitlines() if row.startswith(b"MemAvailable:")]
    require(len(rows) == 1 and len(rows[0]) == 3 and rows[0][0] == b"MemAvailable:"
            and rows[0][1].isdigit() and rows[0][2] == b"kB",
            "one exact MemAvailable value")
    value = int(rows[0][1]) * 1024
    require(0 <= value < (1 << 63), "bounded MemAvailable integer")
    return value

def alarm_expired(signum, frame):
    raise TimeoutError("bounded readiness waiting deadline expired")

def restore_alarm():
    global alarm_installed
    if alarm_installed:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, previous_alarm_handler)
        alarm_installed = False

try:
    dispatcher_bytes = check_raw(DISPATCHER_RAW, DISPATCHER_BYTES, DISPATCHER_SHA256,
                                 "exact Native11 private-cache dispatcher")
    third_bytes = check_raw(THIRD_TERMINAL_RAW, 3597,
        "e54f1461f277a5dfcc8fed0b6f55188748f1b89fd35478d279596828829927ff",
        "actual third terminal")
    third_tool_bytes = check_raw(THIRD_TOOL_RAW, 4311,
        "d793fede7e96681273bd708edffab7812f54215a63f859f1a46710c72173d1cd",
        "actual third tool response")
    third = json.loads(third_bytes)
    third_tool = json.loads(third_tool_bytes)
    require(third["status"] == "FAIL_DISPATCH3_BEFORE_NATIVE_EXECUTION"
            and third["nativeControllerEntered"] is False
            and third["childProcessesCreatedByDispatcher"] == 0
            and third["newOutputCreatedByDispatcher"] is False
            and third["newBuildCreatedByDispatcher"] is False,
            "third attempt remains a zero-entry refusal")
    require(third["sourceSHA256"] ==
        "f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3"
        and third["sourceBytes"] == 184363
        and third["cacheOwner"] == [2064, 168240, 16832, 0, 0]
        and third["absentPaths"] == EXPECTED_ABSENT_PATHS,
        "third attempt exact source/cache/future-path binding")
    require(third["originalMemoryFloorBytes"] == MEMORY_FLOOR
            and third["additionalDispatcherReserveBytes"] == MEMORY_RESERVE
            and third["requiredMemoryBytes"] == REQUIRED_MEMORY
            and third["memAvailableBytes"] == 2931937280
            and third["memAvailableBytes"] < REQUIRED_MEMORY,
            "preserve actual third memory refusal without threshold change")
    require(third_tool["ok"] is True, "original third tool result")
    job = third_tool["job"]
    require(job["id"] == "job_49a7d7140b62" and job["status"] == "failed"
            and job["exit_code"] == 1 and job["output_truncated"] is False
            and job["timeout_s"] == 2550 and job["output"] == THIRD_TERMINAL_RAW,
            "whole third original tool-to-terminal join")
    actual_resources = [
        {"kind": row["kind"], "path": row["path"], "bytes": row["bytes"],
         "sha256": row["sha256"], "owner": row["parentOwner"]}
        for row in third["resourceInputs"]]
    require(actual_resources == EXPECTED_RESOURCES,
            "third refusal exact custody/retirement provenance")
    require(third["resourceChange"] == {
        "custodySHA256": "175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1",
        "retirementSHA256": "8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9",
        "retiredAllocatedFileBytes": 390639616, "retiredDirectories": 1135,
        "retiredFiles": 5822, "standaloneByteCustodyNotAdmittedCompilerCache": True,
        "newCompilerOrNativeCredit": False},
        "preserve resource-change scope without cache admission")
    report["priorThirdJob"] = job["id"]
    report["priorThirdTerminalGit"] = "55e479781fdc1bc7d65371d668e2058d230f966c"
    report["priorThirdTerminalSHA256"] = hashlib.sha256(third_bytes).hexdigest()
    report["priorThirdToolGit"] = "be8c1d6e7cc8e0f51a593e40ce45090494edae66"
    report["priorThirdToolSHA256"] = hashlib.sha256(third_tool_bytes).hexdigest()
    report["exactDispatcherSource"] = {"gitBlob": "60cbd2665a3882683bf9db7e97072c57c52cf035", "bytes": DISPATCHER_BYTES, "sha256": DISPATCHER_SHA256}
    report["historicalResourceChange"] = third["resourceChange"]
    del third, third_tool, job, third_bytes, third_tool_bytes, actual_resources
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0),
            "no inherited real-time alarm to replace")
    previous_alarm_handler = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, alarm_expired)
    alarm_installed = True
    waiting_started = time.monotonic()
    deadline = waiting_started + WAIT_LIMIT_SECONDS
    signal.setitimer(signal.ITIMER_REAL, WAIT_LIMIT_SECONDS)
    emit({"schema": report["schema"], "status": "READINESS_WAITING",
          "pid": report["pid"], "requiredMemoryBytes": REQUIRED_MEMORY,
          "intervalSeconds": SAMPLE_INTERVAL_SECONDS, "maximumSamples": MAX_SAMPLES,
          "maximumWaitingSeconds": WAIT_LIMIT_SECONDS, "consecutiveRequired": CONSECUTIVE_REQUIRED,
          "targetNotEntered": True})
    qualified = False
    next_sample = waiting_started
    for index in range(MAX_SAMPLES):
        now = time.monotonic()
        require(now < deadline, "readiness deadline before sample")
        if now < next_sample:
            time.sleep(min(next_sample - now, max(0.0, deadline - now)))
        require(time.monotonic() < deadline, "readiness deadline after bounded wait")
        sample_started = time.monotonic()
        available = memory_available()
        elapsed = time.monotonic() - waiting_started
        require(elapsed < WAIT_LIMIT_SECONDS, "readiness deadline after metadata read")
        report["sampleCount"] = index + 1
        report["lastMemoryBytes"] = available
        report["lastSampleElapsedSeconds"] = round(elapsed, 6)
        report["minimumObservedMemoryBytes"] = available if report["minimumObservedMemoryBytes"] is None else min(report["minimumObservedMemoryBytes"], available)
        report["maximumObservedMemoryBytes"] = available if report["maximumObservedMemoryBytes"] is None else max(report["maximumObservedMemoryBytes"], available)
        report["consecutiveQualifiedSamples"] = report["consecutiveQualifiedSamples"] + 1 if available >= REQUIRED_MEMORY else 0
        emit({"schema": "pinkha-e-native11-readiness-sample-v1",
              "sample": index + 1, "elapsedSeconds": round(elapsed, 6),
              "memAvailableBytes": available, "requiredMemoryBytes": REQUIRED_MEMORY,
              "consecutiveQualified": report["consecutiveQualifiedSamples"],
              "dispatcherInvocationCount": 0})
        if report["consecutiveQualifiedSamples"] == CONSECUTIVE_REQUIRED:
            qualified = True
            break
        # No catch-up burst: the next sample begins at least five seconds later.
        next_sample = sample_started + SAMPLE_INTERVAL_SECONDS
    require(qualified, "readiness sample budget exhausted without three consecutive admissions")
    require(time.monotonic() < deadline, "readiness deadline before dispatcher preparation")
    code = compile(dispatcher_bytes, "<exact-native11-private-cache-dispatch>", "exec")
    scope = {"__name__": "__main__", "__file__": "<exact-native11-private-cache-dispatch>",
             "__package__": None}
    report["status"] = "READINESS_SATISFIED_DISPATCHER_RESULT_PENDING"
    report["dispatcherInvocationCount"] = 0
    report["oneDispatcherEntryArmed"] = True
    report["nativeResult"] = "DISPATCHER_AND_NATIVE_GATES_STILL_DECIDE"
    report["coordinatorSeconds"] = round(time.monotonic() - started, 6)
    report["observedUTC"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    emit(report, terminal=True)
    require(time.monotonic() < deadline, "readiness deadline after READY flush")
    restore_alarm()
except BaseException as error:
    try:
        restore_alarm()
    except BaseException as cleanup_error:
        report["errors"].append({"type": type(cleanup_error).__name__,
                                 "message": str(cleanup_error)[:1024]})
    report["status"] = "FAIL_READINESS_BEFORE_DISPATCHER"
    report["dispatcherInvocationCount"] = 0
    report["nativeResult"] = "NOT_ENTERED_BY_COORDINATOR"
    report["errors"].append({"type": type(error).__name__, "message": str(error)[:1024]})
    report["coordinatorSeconds"] = round(time.monotonic() - started, 6)
    emit(report, terminal=True)
    raise SystemExit(1)

# Exactly one call, outside the readiness catch. Dispatcher refusal, native
# failure or success propagates directly; this coordinator never retries it.
# The exact dispatcher rechecks its own final sample, source, custody, cache,
# absent output paths and disk gates before the unchanged native controller.
exec(code, scope, scope)
