from pathlib import Path
import ast,base64,copy,datetime,difflib,hashlib,json,os,shlex,socket,stat
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
D=A/"baseline-r4-independent-custody-r1"
N=D/"complete-outer-log-selection-r2"
R=A/"baseline-r4-actual-result-observation-r1"
E=B/"atomic-storage-native-execution/baseline-r4-pcm-tmp-20261208-f4487ab8"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
author_raw=AUTHOR.read_bytes()
assert hashlib.sha256(author_raw).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
helpers=["sha","blob","ident","read","info","encoded","transform","functions","reviews"]
author_text=author_raw.decode()
selected=[ast.get_source_segment(author_text,n) for n in ast.parse(author_text).body if isinstance(n,ast.FunctionDef) and n.name in helpers]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-author-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
assert not N.exists(),"Create-only successor; inspect retained state before any retry"
parent=D/"read-current-originals-r1.py"; launcher_parent=D/"launch-current-originals-r1.template.py"
old=read(parent); old_launcher=read(launcher_parent)
assert sha(old)=="94ea0fbbf0f40823fa2e770b32758465332bbdc507470d4fbf5a79c00f14ad66"
assert sha(old_launcher)=="137943bab1540e41625c45af102fd039186dc4e1b8a50f52b0965807eb76fe0c"
old_text=old.decode()
cfg_node=next(n for n in ast.parse(old_text).body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="CFG" for x in n.targets))
cfg=json.loads(ast.literal_eval(cfg_node.value.args[0]))
old_cfg=copy.deepcopy(cfg)
OLD=Path(cfg["roots"][1]);OUT=Path(cfg["roots"][0])
ATTEMPT="baseline-r4-pcm-tmp-20261208-f4487ab8"
rawp=R/"complete-original-raw-readback-r4.json"; rawproof=read(rawp)
assert len(rawproof)==164327 and sha(rawproof)=="dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa"
raw_rows=json.loads(rawproof)["rows"]
assert len(raw_rows)==198
raw_bodies={}
for item in raw_rows:
 p=item["original"]["path"]; body=read(item["local"]["path"])
 assert p not in raw_bodies
 assert len(body)==item["original"]["bytes"] and sha(body)==item["original"]["sha256"]==item["local"]["sha256"]
 raw_bodies[p]=body
assert sum(map(len,raw_bodies.values()))==14475093
native_raw=raw_bodies[str(OUT/"receipt.json")]
assert len(native_raw)==4049040 and sha(native_raw)=="13a964a1b437e9aaa61d382f07dee77b850eff6bd0b6bf84ea228b48de9e9294"
native=json.loads(native_raw)
manifest_raw=raw_bodies[str(OUT/"complete-manifest.json")]
assert len(manifest_raw)==4035809 and sha(manifest_raw)=="1aac28717adceb8086e0be83db6dd2a7eb72e8347a42169aae71fa9a0afd7ab7"
manifest=json.loads(manifest_raw)
payloadp=E/"control-payload.json"; payload_raw=read(payloadp); payload=json.loads(payload_raw)
assert len(payload["files"])==14
control_bodies={}
for name,row in payload["files"].items():
 assert not Path(name).is_absolute() and ".." not in Path(name).parts
 body=base64.b64decode(row["base64"],validate=True)
 assert len(body)==row["bytes"] and sha(body)==row["sha256"]
 control_bodies[name]=body
controller=control_bodies["run_original_anytypecore_baseline.py"]
assert len(controller)==78557 and sha(controller)=="d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c"
controller_text=controller.decode()
print_calls=[n for n in ast.walk(ast.parse(controller_text)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="print"]
assert len(print_calls)==1 and len(print_calls[0].args)==1 and not print_calls[0].keywords
original_print=ast.get_source_segment(controller_text,print_calls[0])
# Evaluate only the retained terminal json.dumps expression, never the native main.
expression=ast.Expression(body=print_calls[0].args[0]);ast.fix_missing_locations(expression)
stdout_expected=(eval(compile(expression,"<source-derived-original-terminal-json-expression>","eval"),{"json":json,"str":str},{"r":native,"exit_code":native["exit"],"phase":OUT})+"\n").encode()
assert len(stdout_expected)==414 and sha(stdout_expected)=="1ba9c6bfa3a3f3b6a3f992e0bd51cc62552741d82396d383eb2c3fb59385890b"
stderr_expected=b""
assert not any(native.get(k) for k in ["error","traceback","terminalWriteError","finalEvidenceError","custodyError"])
new_rows=[
 [0,"executed-controller.py",len(controller),sha(controller),None,"wireControl"],
 [1,ATTEMPT+"-supervisor.stdout",len(stdout_expected),sha(stdout_expected),None,"wireControl"],
 [1,ATTEMPT+"-supervisor.stderr",len(stderr_expected),sha(stderr_expected),None,"wireControl"]]
new_paths=[str(Path(cfg["roots"][row[0]])/row[1]) for row in new_rows]
assert all(p not in raw_bodies for p in new_paths)
existing_paths={str(Path(cfg["roots"][row[0]])/row[1]) for row in cfg["bindings"]}
assert not existing_paths.intersection(new_paths)
executed_manifest=manifest["trees"]["raw-evidence"]["executed-controller.py"]
assert executed_manifest["type"]=="file" and executed_manifest["size"]==78557 and executed_manifest["sha256"]==sha(controller)
assert executed_manifest["mtime_ns"]==1796704552776507743 and executed_manifest["mode"]==420 and executed_manifest["uid"]==501 and executed_manifest["gid"]==20
source_expectations=[
 {"path":new_paths[0],"bytes":len(controller),"sha256":sha(controller),"basis":"Original executed controller body from exact original payload plus sealed manifest row; physical file not in the prior 198 raw body capture","previousPhysicalBodyCaptured":False},
 {"path":new_paths[1],"bytes":len(stdout_expected),"sha256":sha(stdout_expected),"basis":"Expected body derived from the exact original terminal print expression and original 13a964a1 receipt; not a prior physical log observation","previousPhysicalBodyCaptured":False},
 {"path":new_paths[2],"bytes":0,"sha256":sha(stderr_expected),"basis":"Expected empty original controller stderr derived from original successful terminal control path and retained receipt; not a prior physical log observation","previousPhysicalBodyCaptured":False}]
cfg["bindings"]=cfg["bindings"]+new_rows
cfg["wireCount"]=39;cfg["wireBytes"]=718799
cfg["originalPayloadPaths"]=sorted(payload["files"])
cfg["additionalExpectedBodies"]=source_expectations
cfg["additionalPhysicalPaths"]=new_paths
assert cfg["bindings"][:234]==old_cfg["bindings"]
assert len(cfg["bindings"])==237
assert len([x for x in cfg["bindings"] if x[-1]!="retainedRaw"])==39
assert sum(x[2] for x in cfg["bindings"] if x[-1]!="retainedRaw")==718799
assert {k:v for k,v in cfg.items() if k not in ["bindings","wireCount","wireBytes","originalPayloadPaths","additionalExpectedBodies","additionalPhysicalPaths"]}=={k:v for k,v in old_cfg.items() if k not in ["bindings","wireCount","wireBytes"]}
cfg_line="CFG=json.loads("+repr(json.dumps(cfg,separators=(",",":"),sort_keys=True))+")"
original_cfg_line=ast.get_source_segment(old_text,cfg_node)
membership_code=r'''# The complete producer-declared control node set is exact, including the
# original staged controls, terminal phase outputs, and all supervisor files.
expected_control_types={".":"directory"}
for prefix,root in (("raw-evidence",OUT),("frozen-controls",OLD/"inputs")):
    for name,row in manifest["trees"][prefix].items():
        path=root if name=="." else root/name
        relative=path.relative_to(OLD).as_posix()
        assert relative not in expected_control_types
        expected_control_types[relative]=row["type"]
for name in [*CFG["originalPayloadPaths"],
             *(str(Path("evidence")/ATTEMPT/x) for x in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")),
             *(ATTEMPT+"-supervisor"+suffix for suffix in (".json",".stdout",".stderr"))]:
    assert not Path(name).is_absolute() and ".." not in Path(name).parts
    if name in expected_control_types:assert expected_control_types[name]=="file"
    else:expected_control_types[name]="file"
for name in list(expected_control_types):
    for parent_name in Path(name).parents:
        key=parent_name.as_posix()
        if key in expected_control_types:assert expected_control_types[key]=="directory"
        else:expected_control_types[key]="directory"
assert sum(t=="file" for t in expected_control_types.values())==2275
assert {name:row["type"] for name,row in control_before.items()}==expected_control_types,"Complete original control node membership mismatch"
'''
ops=[
 (original_cfg_line,cfg_line,1),
 ('assert len(bound)==234 and len(retained_raw)==198','assert len(bound)==237 and len(retained_raw)==198',1),
 ('assert len(wire_expected)==36 and sum(x["bytes"] for x in wire_expected.values())==639828','assert len(wire_expected)==39 and sum(x["bytes"] for x in wire_expected.values())==718799',1),
 ('originals=[]\nfor path,h in CFG["expected"].items():','additional_metadata_before={p:stable(Path(p).lstat()) for p in CFG["additionalPhysicalPaths"]}\nassert len(additional_metadata_before)==3\noriginals=[]\nfor path,h in CFG["expected"].items():',1),
 ('# Capture exactly the 22 exported witnesses and 14 small original controls.','# Capture exactly the 22 exported witnesses, 14 staged controls, and three\n# missing original files. The two log bodies are source-derived expectations;\n# full physical bytes and stable current metadata must match or the read fails.',1),
 ('control_before=tree(OLD)\ncaptured={};raw_bytes=0;suppressed_raw=set();suppressed_xcresult={}','control_before=tree(OLD)\n'+membership_code+'captured={};raw_bytes=0;suppressed_raw=set();suppressed_xcresult={}',1),
 ('assert set(captured)==set(wire_expected) and len(captured)==36 and raw_bytes==639828','assert set(captured)==set(wire_expected) and len(captured)==39 and raw_bytes==718799',1),
 ('assert tree(OLD)==control_before','additional_metadata_after={p:stable(Path(p).lstat()) for p in CFG["additionalPhysicalPaths"]}\nassert additional_metadata_after==additional_metadata_before,"Additional original physical metadata changed"\nassert tree(OLD)==control_before',1),
 (' "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,',' "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,\n "additionalExpectedBodies":CFG["additionalExpectedBodies"],\n "additionalPhysicalMetadataBefore":additional_metadata_before,"additionalPhysicalMetadataAfter":additional_metadata_after,\n "all237OriginalBodiesReverified":True,"completeControlMembershipMatched":True,"completeControlRegularFiles":2275,',1)]
new,reader_inverse=transform(parent,old,ops)
assert functions(new)==functions(old) and len(functions(new))==8
ast.parse(new)
# Replay only the pure membership-data construction against the complete retained
# original manifest/payload. This is not Mac execution or Native acceptance.
phase_types={".":"directory"}
for prefix,root in (("raw-evidence",OUT),("frozen-controls",OLD/"inputs")):
 for name,row in manifest["trees"][prefix].items():
  path=root if name=="." else root/name;relative=path.relative_to(OLD).as_posix()
  assert relative not in phase_types;phase_types[relative]=row["type"]
for name in [*cfg["originalPayloadPaths"],*(str(Path("evidence")/ATTEMPT/x) for x in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")),*(ATTEMPT+"-supervisor"+suffix for suffix in (".json",".stdout",".stderr"))]:
 if name in phase_types:assert phase_types[name]=="file"
 else:phase_types[name]="file"
for name in list(phase_types):
 for p in Path(name).parents:
  k=p.as_posix()
  if k in phase_types:assert phase_types[k]=="directory"
  else:phase_types[k]="directory"
assert sum(x=="file" for x in phase_types.values())==2275
membership_env={"Path":Path,"manifest":manifest,"OLD":OLD,"OUT":OUT,"ATTEMPT":ATTEMPT,"CFG":cfg,"control_before":{p:{"type":v} for p,v in phase_types.items()}}
exec(compile(membership_code,"<original-retained-producer-membership-data>","exec"),membership_env)
assert membership_env["expected_control_types"]==phase_types
allbound={str(Path(cfg["roots"][x[0]])/x[1]):x for x in cfg["bindings"]}
xcfiles={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("AtomicStorageRelease.xcresult/") and row["type"]=="file"}
fullfiles={str(OLD/name) for name,t in phase_types.items() if t=="file"}
expected_files={p for p in allbound if Path(p).is_relative_to(OLD)}|set(xcfiles)|{str(OUT/"complete-phase.tar.gz")}
assert fullfiles==expected_files and len(fullfiles)==2275
assert len(xcfiles)==2040 and sum(r["size"] for r in xcfiles.values())==116258573
wire_full={p:{"bytes":r[2],"sha256":r[3],"role":r[5]} for p,r in allbound.items() if r[-1]!="retainedRaw"}
assert len(wire_full)==39 and sum(r["bytes"] for r in wire_full.values())==718799
witness_full={p:r for p,r in wire_full.items() if r["role"]=="wireWitness"}
assert len(witness_full)==22 and sum(r["bytes"] for r in witness_full.values())==23032
assert old[old.index(b'b,mrow=read('):old.index(b'# Every archive member')]==new[new.index(b'b,mrow=read('):new.index(b'# Every archive member')]
assert old[old.index(b'r=json.loads(read(OUT/'):old.index(b'b,mrow=read(')]==new[new.index(b'r=json.loads(read(OUT/'):new.index(b'b,mrow=read(')]
reader_name="read-current-originals-r2.py"
launcher_name="launch-current-originals-r2.template.py"
grant_path=N/"root-one-original-atomic-r4-custody-read-r2.json"
lops=[
 ('BASE=Path('+json.dumps(str(D))+')','BASE=Path('+json.dumps(str(N))+')',1),
 ('SOURCE=BASE/"read-current-originals-r1.py"','SOURCE=BASE/'+json.dumps(reader_name),1),
 ('EXPECTED="'+sha(old)+'"','EXPECTED="'+sha(new)+'"',1),
 ('ROOT_GRANT_SHA256="UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_READ_GRANT"','ROOT_GRANT_SHA256="UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R2_GRANT"',1),
 ('ROOT_GRANT_PATH=Path('+json.dumps(str(D/"root-one-original-atomic-r4-custody-read-grant-r1.json"))+')','ROOT_GRANT_PATH=Path('+json.dumps(str(grant_path))+')',1),
 ('assert len(v["originalBindings"])==234 and v["originalRawResultAndLeasesUnchanged"] is True','assert len(v["originalBindings"])==237 and v["originalRawResultAndLeasesUnchanged"] is True',1),
 ('assert len(v["rawFiles"])==36 and v["rawCapturedBytes"]==639828 and len(v["captured22Witnesses"])==22','assert len(v["rawFiles"])==39 and v["rawCapturedBytes"]==718799 and len(v["captured22Witnesses"])==22\n            assert v["all237OriginalBodiesReverified"] is True and v["completeControlMembershipMatched"] is True and v["completeControlRegularFiles"]==2275\n            assert len(v["additionalExpectedBodies"])==len(v["additionalPhysicalMetadataBefore"])==3\n            assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]\n            assert all(x["previousPhysicalBodyCaptured"] is False for x in v["additionalExpectedBodies"])',1),
 ('observationCount=91,originalSourceCount=69,originalBindingsCount=234,','observationCount=91,originalSourceCount=69,originalBindingsCount=237,',1)]
launch,launcher_inverse=transform(launcher_parent,old_launcher,lops)
assert functions(launch)==functions(old_launcher) and len(functions(launch))==3
ast.parse(launch)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(new).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-r4-native-custody-read>','exec'))")
remote_arg=shlex.join(["/usr/bin/python3","-c",remote]).encode()
assert len(remote_arg)<=96*1024
# All immutable parents and retained original raw bodies remain byte exact.
protected=[info(parent,old),info(launcher_parent,old_launcher),info(AUTHOR,author_raw),info(rawp,rawproof),info(payloadp,payload_raw)]
for row in raw_rows:protected.append(info(Path(row["local"]["path"]),raw_bodies[row["original"]["path"]]))
for item in protected:
 body=read(item["path"]);assert len(body)==item["bytes"] and sha(body)==item["sha256"] and blob(body)==item["gitBlobSHA"]
provenance={
 "schema":"pinkha.atomic-r4-complete-three-file-wire-selection-data/2",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "actualPriorReadFailed":True,"priorJob":"job_8c22a7ca4bcf","priorGrantConsumed":"a42e50b6e69e8ba105e0f26d516d0e19d843b16dc73aa511312561650c28a153",
 "retainedRawReadback":info(rawp,rawproof),"originalPayload":info(payloadp,payload_raw),
 "nativeReceipt":{"path":str(OUT/"receipt.json"),"bytes":len(native_raw),"sha256":sha(native_raw)},
 "manifest":{"path":str(OUT/"complete-manifest.json"),"bytes":len(manifest_raw),"sha256":sha(manifest_raw)},
 "originalTerminalPrintExpression":original_print,
 "additionalExpectedBodies":source_expectations,"additionalCompactBindings":new_rows,
 "executedControllerOriginalManifestRow":executed_manifest,
 "derivedExpectedStdoutBase64":base64.b64encode(stdout_expected).decode(),"derivedExpectedStderrBase64":"",
 "derivationIsNotPriorPhysicalLogObservation":True,
 "fullPhysicalReadRequiredForAllThree":True,"fullHashAndLengthMismatchFails":True,
 "fullStableIdentityBeforeAfterRequiredForAllThree":True,
 "allOriginal234CompactBindingsUnchanged":True,"all198CompleteRetainedRawBodiesReverifiedOnGCP":True,
 "all237FullOriginalBindings":allbound,
 "completeExpectedControlNodeTypes":phase_types,"completeExpectedRegularFiles":sorted(fullfiles),
 "completeFileMembershipPartition":{"insideControlBindings":len(fullfiles & set(allbound)),"xcresultFiles":len(xcfiles),"archiveFiles":1,"totalRegularFiles":len(fullfiles)},
 "wire39Selection":wire_full,"wire39Bytes":718799,"witness22Selection":witness_full,
 "all2040XCResultFilesStillFullArchiveAndLiveHashed":True,"XCResultBytes":116258573,
 "noMacAction":True,"noNativeInvocation":True,"actualCustodyPass":False,"actualWitnessQualification":False,
 "rootGrant":"UNBOUND"}
inverse={
 "schema":"pinkha.atomic-r4-original-custody-three-file-selection-whole-inverse/2",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent_id":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed",
 "sourceAuthority":"Explicit Root source-only instruction: exact executed-controller and source-derived two log expectations, whole control membership, unchanged original limits",
 "originalNineAuthorHelpers":{k:{"bytes":len(functions(author_raw)[k]),"sha256":sha(functions(author_raw)[k])} for k in helpers},
 "reader":reader_inverse,"launcher":launcher_inverse,
 "readerFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()},
 "launcherFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old_launcher).items()},
 "allWholeForwardInverseExact":True,"nativeReceiptValidationBlockByteExact":True,
 "archiveAndFourRootLiveVerificationBlockByteExact":True,"all234PriorBindingsExact":True,
 "all198RawMetadataTuplesExact":True,"all22WitnessBindingsExact":True,
 "controlRegularFileCount":2275,"controlNodeCount":len(phase_types),
 "wireFileCount":39,"wireBytes":718799,"boundBodyCount":237,"remoteArgumentBytes":len(remote_arg),
 "unchangedLimits":{"fileBytes":8*1024**2,"captureBytes":12*1024**2,"outputBytes":32*1024**2,"RSSBytes":232*1024**2,"readerWorkSeconds":450,"readerAlarmSeconds":480,"outerWaitSeconds":510,"outerAlarmSeconds":540,"SentinelSeconds":570,"maxRemoteArgumentBytes":96*1024},
 "protectedOriginalBodies":protected,"allProtectedBodiesReverified":True,
 "actualWrapperBudgetFailure":old_cfg["wrapperBudgetFailure"],
 "actualPriorCustodyFailureRetained":True,"unknownPriorRemoteReaderPIDRemainsUnknown":True,
 "NativeInvocations":0,"MacActions":0,"actualCustodyPass":False,"resourceRelease":False,
 "candidateExecutionAuthorized":False,"rootGrantPath":str(grant_path),"rootGrant":"UNBOUND"}
plan={
 "schema":"pinkha.atomic-r4-original-custody-three-file-selection-plan/2",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "scope":"Original reader data and capture selection only; no new runtime helper",
 "reader":{"path":str(N/reader_name),"bytes":len(new),"sha256":sha(new),"gitBlobSHA":blob(new)},
 "launcher":{"path":str(N/launcher_name),"bytes":len(launch),"sha256":sha(launch),"gitBlobSHA":blob(launch)},
 "sourceDerivedExpectedLogsAreNotPriorPhysicalObservations":True,
 "baselineActual":{"tests":10,"passed":3,"failed":7,"skipped":0,"exit":65,"nativeAcceptance":False,"wrapperBudgetFailure":old_cfg["wrapperBudgetFailure"]},
 "priorRead":{"job":"job_8c22a7ca4bcf","status":"FAILED","nativeInvocations":0,"remoteReaderPID":"UNKNOWN_NOT_EMITTED","noReplay":True},
 "fullOriginalBindings":237,"all198RetainedRawBodiesAndMetadataUnchanged":True,
 "wireFiles":39,"wireBytes":718799,"witnessFiles":22,"witnessBytes":23032,
 "completeControlRegularFiles":2275,"completeControlNodes":len(phase_types),
 "wholeArchive":{"members":11888,"bytes":538324203,"logicalBytes":929708641,"sha256":"682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f"},
 "unchangedLimits":inverse["unchangedLimits"],"remoteArgumentBytes":len(remote_arg),
 "sourceAccepted":False,"actualReadAuthorized":False,"rootGrantPath":str(grant_path),
 "candidateNativeAuthorized":False,"resourceRelease":False,"atomicHoldMiB":{"disk":2720,"memory":2304}}
outputs={
 reader_name:new,launcher_name:launch,
 "complete-three-file-binding-and-control-membership-r2.json":encoded(provenance),
 "whole-original-three-file-selection-inverse-r2.json":encoded(inverse),
 "PLAN.json":encoded(plan),
 "reader-data-and-selection-r2.diff":"".join(difflib.unified_diff(old_text.splitlines(True),new.decode().splitlines(True),fromfile=str(parent),tofile=str(N/reader_name))).encode(),
 "launcher-data-binding-r2.diff":"".join(difflib.unified_diff(old_launcher.decode().splitlines(True),launch.decode().splitlines(True),fromfile=str(launcher_parent),tofile=str(N/launcher_name))).encode()}
N.mkdir(mode=0o700)
for name,body in outputs.items():
 p=N/name
 with p.open("xb") as f:f.write(body);f.flush();os.fsync(f.fileno())
 assert read(p)==body
print(json.dumps({"status":"SOURCE_FROZEN_NO_MAC_NO_NATIVE","files":[info(N/name,body) for name,body in outputs.items()],"readerOperations":len(ops),"launcherOperations":len(lops),"protectedBodies":len(protected),"helpersUnchanged":{"reader":8,"launcher":3},"completeRegularFiles":2275,"completeNodes":len(phase_types),"wireFiles":39,"wireBytes":718799,"boundBodies":237,"remoteArgumentBytes":len(remote_arg),"rootGrant":"UNBOUND"}))
