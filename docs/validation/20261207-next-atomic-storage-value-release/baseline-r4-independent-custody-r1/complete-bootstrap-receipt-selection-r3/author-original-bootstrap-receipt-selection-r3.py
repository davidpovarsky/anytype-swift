from pathlib import Path
import ast,copy,base64,datetime,difflib,hashlib,json,os,shlex,socket,stat
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim";D=A/"baseline-r4-independent-custody-r1"
P=D/"complete-outer-log-selection-r2";N=D/"complete-bootstrap-receipt-selection-r3"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
ab=AUTHOR.read_bytes();assert hashlib.sha256(ab).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
helper_names=["sha","blob","ident","read","info","encoded","transform","functions","reviews"]
at=ab.decode();selected=[ast.get_source_segment(at,n) for n in ast.parse(at).body if isinstance(n,ast.FunctionDef) and n.name in helper_names]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-author-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
assert not N.exists(),"Create-only namespace; reconcile before retry"
reader_parent=P/"read-current-originals-r2.py";launcher_parent=P/"launch-current-originals-r2.template.py"
old=read(reader_parent);ol=read(launcher_parent)
assert len(old)==66996 and sha(old)=="06961bdb605e745926a704f54754cf2a602121faccaec766c187715e71cec1e2"
assert len(ol)==10561 and sha(ol)=="537c233ba088f518de68f7b5cbf12be93b6a569427c951aa885ef44132353459"
text=old.decode();cfg_node=next(n for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="CFG" for k in n.targets))
cfg=json.loads(ast.literal_eval(cfg_node.value.args[0]));original_cfg=copy.deepcopy(cfg)
bootstrap_path=A/"native-outer-r4-pcm-tmp-baseline/baseline/control_bootstrap.py";bootstrap_source=read(bootstrap_path)
supervisor_path=A/"native-outer-r4-pcm-tmp-baseline/baseline/remote_supervisor.py";supervisor_source=read(supervisor_path)
native_path=A/"native-acceptance-source-r4-pcm-tmp-baseline/baseline/run_original_anytypecore_baseline.py";native_source=read(native_path)
assert len(bootstrap_source)==12875 and sha(bootstrap_source)=="2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417"
assert sha(supervisor_source)=="df7b39d4287f5ca202ae499583cb6b00c40fb7e5adbb70df752533216943fdaa"
assert sha(native_source)=="d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c"
bptext=bootstrap_source.decode();bst=ast.parse(bptext)
assert 'dest=control/"bootstrap-receipt.json"' in bptext
assert '==set(files)|{"bootstrap-receipt.json"}' in bptext
assert 'r["handoffStarted"]=True;r["status"]="SAME_PID_SUPERVISOR_EXEC_INTENT";record()' in bptext
literal_assignments={}
for n in bst.body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  try:literal_assignments[n.targets[0].id]=ast.literal_eval(n.value)
  except (ValueError,TypeError):pass
assert literal_assignments["AGENT"]=="agent-8af61d3d52e94198b2d2a0e250635bbb"
assert literal_assignments["CONVERSATION"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert literal_assignments["RUN"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert literal_assignments["SOURCE"]==cfg["source"] and literal_assignments["CONTROL_SHA"]==cfg["controller"]
work_node=next(n for n in bst.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="WORK" for x in n.targets))
assert ast.literal_eval(work_node.value.args[0])==cfg["roots"][2]
payloadp=B/"atomic-storage-native-execution/baseline-r4-pcm-tmp-20261208-f4487ab8/control-payload.json";payloadraw=read(payloadp);payload=json.loads(payloadraw)
assert len(payloadraw)==824901 and sha(payloadraw)=="5964f8d6b95555985b778894c58413c6e5ab10a9a7a3ff40c81dae8f0601e0cf"
assert len(payload["files"])==14 and sorted(payload["files"])==cfg["originalPayloadPaths"]
bound={str(Path(cfg["roots"][x[0]])/x[1]):x for x in cfg["bindings"]}
for name,row in payload["files"].items():
 body=base64.b64decode(row["base64"],validate=True);assert len(body)==row["bytes"] and sha(body)==row["sha256"]
 b=bound[str(Path(cfg["roots"][1])/name)];assert (b[2],b[3])==(len(body),sha(body))
allocation=json.loads(base64.b64decode(payload["files"]["root-allocation.json"]["base64"],validate=True))
assert allocation["rootAuthorizationReference"]=="26f71a5f22ad07c4c48ae89cdc0b313aca3209e9e6fe3a513e167cf17d3b8aab"
cfg["bootstrapPayloadSHA256"]=sha(payloadraw)
cfg["bootstrapProducerSHA256"]=sha(bootstrap_source)
cfg["bootstrapRootAuthorizationReference"]=allocation["rootAuthorizationReference"]
assert {k:v for k,v in cfg.items() if not k.startswith("bootstrap")}==original_cfg
cfgline="CFG=json.loads("+repr(json.dumps(cfg,sort_keys=True,separators=(",",":")))+")"
bootstrap_observation=r'''# First physical observation of the one receipt explicitly emitted by the
# original bootstrap. No historical body, digest, or metadata is invented.
bootstrap_path=OLD/"bootstrap-receipt.json"
bootstrap_metadata_before=stable(bootstrap_path.lstat())
bootstrap_body,bootstrap_item=read(bootstrap_path)
assert len(bootstrap_body)+718799<=12*MIB
bootstrap=json.loads(bootstrap_body)
bootstrap_expected={"schema":"pinkha.atomic-storage-native-bootstrap/1",
 "agent_id":AGENT,"conversation_id":CONV,"run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed",
 "host":"109bcd84-6a7a-475f-9c53-0cf427912d04","source":CFG["source"],
 "attempt":ATTEMPT,"control":str(OLD),"controllerSHA256":CFG["controller"],
 "nativeSpecSHA256":CFG["spec"],"supervisorSHA256":wire_expected[str(OLD/"remote_supervisor.py")]["sha256"],
 "allocationSHA256":CFG["allocation"],"payloadSHA256":CFG["bootstrapPayloadSHA256"],
 "rootAuthorizationReference":CFG["bootstrapRootAuthorizationReference"],
 "status":"SAME_PID_SUPERVISOR_EXEC_INTENT","pid":90585,"pgid":90585,
 "nativeTestsByBootstrap":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,"childrenSpawned":0,
 "handoffStarted":True,"allOwnedChildrenClosed":True,"metadataOnly":True,"sourceWorkspaceCreated":False}
assert all(type(bootstrap.get(k)) is type(v) and bootstrap.get(k)==v for k,v in bootstrap_expected.items()),"Original bootstrap identity mismatch"
assert r["workspace"]==spec["work"]==str(WORK)==CFG["roots"][2]
bootstrap_files={name:{"bytes":wire_expected[str(OLD/name)]["bytes"],"sha256":wire_expected[str(OLD/name)]["sha256"]} for name in CFG["originalPayloadPaths"]}
assert bootstrap["files"]==bootstrap_files and len(bootstrap_files)==14
assert not any(bootstrap.get(k) for k in ("error","handoffExecError","cancelled","exitCode"))
assert type(bootstrap["kernelSelfMaxRSSBytes"]) is int and bootstrap["kernelSelfMaxRSSBytes"]<=24*MIB
bd=bootstrap["bootstrapDiskAdmission"]
assert bd["free"]>bd["required"] and bd["nativeFutureDisk"]==5*1024**3//2 and bd["OSFloor"]==4*1024**3
assert bootstrap_metadata_before==stable(bootstrap_path.lstat())
bootstrap_wire=None
'''
membership_message=r'''actual_control_types={name:row["type"] for name,row in control_before.items()}
membership_error=None
if actual_control_types!=expected_control_types:
    control_after=tree(OLD)
    membership_error=json.dumps({"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
      "actualMinusExpected":sorted(set(actual_control_types)-set(expected_control_types)),
      "expectedMinusActual":sorted(set(expected_control_types)-set(actual_control_types)),
      "typeMismatches":{p:{"actual":actual_control_types[p],"expected":expected_control_types[p]} for p in set(actual_control_types)&set(expected_control_types) if actual_control_types[p]!=expected_control_types[p]},
      "controlMetadataBefore":control_before,"controlMetadataAfter":control_after,
      "metadataStable":control_before==control_after},sort_keys=True)
    assert len(membership_error.encode())<=32*MIB
    assert control_after==control_before,membership_error
assert {name:row["type"] for name,row in control_before.items()}==expected_control_types,membership_error'''
capture=r'''    if path==str(bootstrap_path):
        b,item=read(bootstrap_path,bootstrap_item["sha256"])
        assert b==bootstrap_body and len(b)==bootstrap_item["bytes"]
        item["base64"]=base64.b64encode(b).decode();bootstrap_wire=item
        assert len(b)+718799<=12*MIB
        continue
'''
final=r'''assert bootstrap_wire is not None and raw_bytes+bootstrap_wire["bytes"]<=12*MIB
bootstrap_final,bootstrap_final_item=read(bootstrap_path,bootstrap_item["sha256"])
assert bootstrap_final==bootstrap_body and bootstrap_final_item==bootstrap_item
bootstrap_metadata_after=stable(bootstrap_path.lstat())
assert bootstrap_metadata_after==bootstrap_metadata_before
'''
ops=[
 (ast.get_source_segment(text,cfg_node),cfgline,1),
 ('control_before=tree(OLD)\n',bootstrap_observation+'control_before=tree(OLD)\n',1),
 ('for name in [*CFG["originalPayloadPaths"],','for name in ["bootstrap-receipt.json",*CFG["originalPayloadPaths"],',1),
 ('assert sum(t=="file" for t in expected_control_types.values())==2275','assert sum(t=="file" for t in expected_control_types.values())==2276',1),
 ('assert {name:row["type"] for name,row in control_before.items()}==expected_control_types,"Complete original control node membership mismatch"',membership_message,1),
 ('    path=str(OLD/name)\n    if path in retained_raw:','    path=str(OLD/name)\n'+capture+'    if path in retained_raw:',1),
 ('assert set(witness_expected)<=set(captured) and len(witness_expected)==22','assert set(witness_expected)<=set(captured) and len(witness_expected)==22\n'+final,1),
 ('"completeControlRegularFiles":2275','"completeControlRegularFiles":2276',1),
 (' "captured22Witnesses":{p:captured[p] for p in witness_expected},',' "captured22Witnesses":{p:captured[p] for p in witness_expected},\n "firstPhysicalBootstrapReceipt":bootstrap_wire,"bootstrapPreviousPhysicalObservation":False,\n "bootstrapOriginalIdentityAndPayload14Matched":True,"bootstrapProducerSHA256":CFG["bootstrapProducerSHA256"],\n "bootstrapMetadataBefore":bootstrap_metadata_before,"bootstrapMetadataAfter":bootstrap_metadata_after,\n "totalCapturedBytesIncludingBootstrap":raw_bytes+bootstrap_wire["bytes"],"totalCapturedFilesIncludingBootstrap":40,',1)]
new,ri=transform(reader_parent,old,ops);ast.parse(new)
assert functions(new)==functions(old) and len(functions(new))==8
assert old[old.index(b'b,mrow=read('):old.index(b'# Every archive member')]==new[new.index(b'b,mrow=read('):new.index(b'# Every archive member')]
assert old[old.index(b'r=json.loads(read(OUT/'):old.index(b'b,mrow=read(')]==new[new.index(b'r=json.loads(read(OUT/'):new.index(b'b,mrow=read(')]
lops=[
 ('BASE=Path('+json.dumps(str(P))+')','BASE=Path('+json.dumps(str(N))+')',1),
 ('SOURCE=BASE/"read-current-originals-r2.py"','SOURCE=BASE/"read-current-originals-r3.py"',1),
 ('EXPECTED="'+sha(old)+'"','EXPECTED="'+sha(new)+'"',1),
 ('ROOT_GRANT_SHA256="UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R2_GRANT"','ROOT_GRANT_SHA256="UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R3_GRANT"',1),
 ('ROOT_GRANT_PATH=Path('+json.dumps(str(P/"root-one-original-atomic-r4-custody-read-r2.json"))+')','ROOT_GRANT_PATH=Path('+json.dumps(str(N/"root-one-original-atomic-r4-custody-read-r3.json"))+')',1),
 ('v["completeControlRegularFiles"]==2275','v["completeControlRegularFiles"]==2276',1),
 ('            assert sum(x["bytes"] for x in v["captured22Witnesses"].values())==23032','            assert sum(x["bytes"] for x in v["captured22Witnesses"].values())==23032\n            br=v["firstPhysicalBootstrapReceipt"];bb=base64.b64decode(br["base64"],validate=True)\n            assert br["path"]=='+json.dumps(str(Path(cfg["roots"][1])/"bootstrap-receipt.json"))+'\n            assert len(bb)==br["bytes"] and hashlib.sha256(bb).hexdigest()==br["sha256"]\n            assert v["bootstrapPreviousPhysicalObservation"] is False and v["bootstrapOriginalIdentityAndPayload14Matched"] is True\n            assert v["bootstrapProducerSHA256"]=="2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417"\n            assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]\n            assert len(bb)<=8*1024**2 and v["totalCapturedBytesIncludingBootstrap"]==718799+len(bb)<=12*1024**2\n            assert v["totalCapturedFilesIncludingBootstrap"]==40',1),
 ('            r["independentMacClosureStillRequired"]=True','            r["actualCustodyResult"].update(firstPhysicalBootstrapBytes=br["bytes"],firstPhysicalBootstrapSHA256=br["sha256"],totalCapturedFilesIncludingBootstrap=40,totalCapturedBytesIncludingBootstrap=v["totalCapturedBytesIncludingBootstrap"])\n            r["independentMacClosureStillRequired"]=True',1)]
launch,li=transform(launcher_parent,ol,lops);ast.parse(launch)
assert functions(launch)==functions(ol) and len(functions(launch))==3
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(new).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-r4-native-custody-read>','exec'))")
remote_bytes=len(shlex.join(["/usr/bin/python3","-c",remote]).encode());assert remote_bytes<=96*1024,remote_bytes
old_membershipp=P/"complete-three-file-binding-and-control-membership-r2.json";mb=read(old_membershipp)
assert sha(mb)=="77137e4d671e747761390a90d3c07ec3f85c36661f5a4bbbeb0ef14b4b757014"
membership=json.loads(mb);nodes=copy.deepcopy(membership["completeExpectedControlNodeTypes"])
assert "bootstrap-receipt.json" not in nodes;nodes["bootstrap-receipt.json"]="file"
assert len(nodes)==2284 and sum(x=="file" for x in nodes.values())==2276
# Audit complete original writer bodies; phase writes are already covered by the
# unchanged full raw-evidence manifest plus its four terminal files.
writers=[]
for p,b in [(bootstrap_path,bootstrap_source),(supervisor_path,supervisor_source),(native_path,native_source)]:
 tx=b.decode();tree=ast.parse(tx);calls=[]
 for node in ast.walk(tree):
  if not isinstance(node,ast.Call):continue
  name=node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else ""
  if name not in ["mkdir","makedirs","write_bytes","write_text","replace","rename","chmod","open","copyfile","copytree","rmtree","unlink","put"]:continue
  expr=ast.get_source_segment(tx,node)
  if name=="open" and not any(k in expr for k in ['"x"','"xb"','"w"','"wb"','"x:gz"',"O_WRONLY","O_RDWR","O_CREAT"]):continue
  scope=next((f.name for f in tree.body if isinstance(f,ast.FunctionDef) and f.lineno<=node.lineno<=f.end_lineno),"<module>")
  calls.append({"line":node.lineno,"scope":scope,"fullCall":expr})
 writers.append({"source":info(p,b),"mutationCallSites":calls,"allFunctions":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(b).items()}})
audit={"schema":"pinkha.atomic-original-control-writer-membership-audit/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"completeOriginalProducers":writers,"originalBootstrapRecordFunction":functions(bootstrap_source)["record"].decode(),"originalStageSetEquality":'set(control files)==set(payload14)|{"bootstrap-receipt.json"}',"controlWriterPartition":{"bootstrap":["14 exact original payload files","bootstrap-receipt.json, atomically replaced at original same-PID supervisor handoff"],"supervisor":["attempt-supervisor.json","attempt-supervisor.stdout","attempt-supervisor.stderr"],"native":["all immutable raw-evidence manifest nodes","four original terminal phase files"],"otherNativeWrites":"Original private WORK source/cache and original external LEDGER locks/leases; not control-root siblings"},"expectedControlNodeTypes":nodes,"expectedControlNodes":2284,"expectedRegularFiles":2276,"knownBootstrapPath":str(Path(cfg["roots"][1])/"bootstrap-receipt.json"),"firstPhysicalBootstrapBody":"NOT_YET_OBSERVED","priorHashInvented":False,"expectedBootstrapProducerIdentity":{"source":cfg["source"],"control":cfg["roots"][1],"workFromOriginalProducer":cfg["roots"][2],"payload":info(payloadp,payloadraw),"run":literal_assignments["RUN"]},"all237PreexistingBindingsUnchanged":True,"all39PreexistingWireFilesAnd718799BytesUnchanged":True,"otherUnexpectedFilesOrTypesFailExactSetEquality":True,"noMacAction":True}
protected=[info(reader_parent,old),info(launcher_parent,ol),info(AUTHOR,ab),info(bootstrap_path,bootstrap_source),info(supervisor_path,supervisor_source),info(native_path,native_source),info(payloadp,payloadraw),info(old_membershipp,mb)]
for row in protected:
 b=read(row["path"]);assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlobSHA"]
proof={"schema":"pinkha.atomic-original-bootstrap-receipt-custody-source-inverse/3","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed","reader":ri,"launcher":li,"readerFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()},"launcherFunctionsUnchanged":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in functions(ol).items()},"wholeForwardReverseExact":True,"nativePhaseAndFullArchiveLiveValidationBlocksByteExact":True,"all237BindingsByteExact":True,"all198RawMetadataAndBodiesStillRequired":True,"all22WitnessesAnd39CapturedOriginalFilesUnchanged":True,"additionalPhysicalFile":"bootstrap-receipt.json","firstPhysicalObservation":True,"previousBootstrapPhysicalBodyOrHashAvailable":False,"fullOriginalBootstrapIdentityAndPayload14Required":True,"completeOriginalControlWriterAudit":True,"expectedControlNodes":2284,"expectedControlRegularFiles":2276,"fullActualMinusExpectedExpectedMinusActualTypeMetadataDiagnosticsBeforeFailure":True,"originalSetEqualityStillRequired":True,"allOriginalLimitsUnchanged":{"perFileBytes":8*1024**2,"captureBytes":12*1024**2,"outputBytes":32*1024**2,"RSSBytes":232*1024**2,"workSeconds":450,"remoteAlarmSeconds":480,"outerWaitSeconds":510,"outerAlarmSeconds":540,"SentinelSeconds":570},"remoteArgumentBytes":remote_bytes,"originalReadHelpersNewCount":0,"protectedFullBodies":protected,"priorFailuresRetained":["job_8c22a7ca4bcf","job_fa408ed16e5f"],"priorRemoteReaderIdentities":"UNKNOWN_NOT_EMITTED","actualNativeAcceptance":False,"actualWrapperBudgetFailure":cfg["wrapperBudgetFailure"],"newRootGrant":"UNBOUND","currentSourceEnvelopeMiB":{"disk":160,"memory":256},"MacActions":0,"NativeInvocations":0,"resourceRelease":False}
plan={"schema":"pinkha.atomic-original-bootstrap-receipt-custody-source-plan/3","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reader":{"path":str(N/"read-current-originals-r3.py"),"bytes":len(new),"sha256":sha(new),"gitBlobSHA":blob(new)},"launcher":{"path":str(N/"launch-current-originals-r3.template.py"),"bytes":len(launch),"sha256":sha(launch),"gitBlobSHA":blob(launch)},"existingOriginalCapture":{"files":39,"bytes":718799,"witnessFiles":22,"witnessBytes":23032,"originalBindings":237},"additionalFirstPhysicalBootstrap":{"exactPath":str(Path(cfg["roots"][1])/"bootstrap-receipt.json"),"priorHash":None,"fullBodyRequired":True,"identityAndPayload14Validation":True,"stableMetadataBeforeAfter":True},"allFilesCapturedIfPass":40,"totalCaptureBytes":"718799 + actual bootstrap bytes <= unchanged12MiB","controlNodes":2284,"controlFiles":2276,"remoteArgumentBytes":remote_bytes,"rootGrantPath":str(N/"root-one-original-atomic-r4-custody-read-r3.json"),"rootGrant":"UNBOUND","MacActions":0,"NativeInvocations":0,"actualCustodyPass":False,"sourceEnvelopeMiB":{"disk":160,"memory":256}}
outputs={"read-current-originals-r3.py":new,"launch-current-originals-r3.template.py":launch,"whole-original-bootstrap-receipt-inverse-r3.json":encoded(proof),"complete-original-control-writer-and-membership-audit-r3.json":encoded(audit),"PLAN.json":encoded(plan),"reader-bootstrap-selection-r3.diff":"".join(difflib.unified_diff(text.splitlines(True),new.decode().splitlines(True),fromfile=str(reader_parent),tofile=str(N/"read-current-originals-r3.py"))).encode(),"launcher-bootstrap-binding-r3.diff":"".join(difflib.unified_diff(ol.decode().splitlines(True),launch.decode().splitlines(True),fromfile=str(launcher_parent),tofile=str(N/"launch-current-originals-r3.template.py"))).encode()}
N.mkdir(mode=0o700)
for name,b in outputs.items():
 p=N/name
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
print(json.dumps({"status":"SOURCE_FROZEN_NO_MAC_NO_NATIVE","files":[info(N/name,b) for name,b in outputs.items()],"readerOperations":len(ops),"launcherOperations":len(lops),"unchangedFunctions":{"reader":8,"launcher":3},"protectedBodies":len(protected),"original237BindingsAnd39WireFilesUnchanged":True,"firstPhysicalBootstrapRequired":True,"controlNodes":2284,"controlFiles":2276,"remoteArgumentBytes":remote_bytes,"grant":"UNBOUND"}))
