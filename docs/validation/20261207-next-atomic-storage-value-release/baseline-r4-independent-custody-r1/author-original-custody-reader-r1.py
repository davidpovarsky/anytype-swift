from pathlib import Path
import ast,base64,datetime,difflib,hashlib,json,os,shlex,socket,stat
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
R=A/"baseline-r4-actual-result-observation-r1"
D=A/"baseline-r4-independent-custody-r1"
C=B/"anytypecore-four-fixture-cohort-preclaim/baseline-r3-independent-custody-r1"
E=B/"atomic-storage-native-execution/baseline-r4-pcm-tmp-20261208-f4487ab8"
AUTHOR=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
author_raw=AUTHOR.read_bytes()
assert hashlib.sha256(author_raw).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
helpers=["sha","blob","ident","read","info","encoded","transform","functions","reviews"]
original_author=author_raw.decode();module=ast.parse(original_author)
selected=[ast.get_source_segment(original_author,n) for n in module.body if isinstance(n,ast.FunctionDef) and n.name in helpers]
assert len(selected)==9
exec(compile("\n\n".join(selected),str(AUTHOR)+":original-nine-author-functions","exec"),globals())
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
parent=C/"read-current-originals-r1.py";parent_launcher=C/"launch-current-originals-r1.template.py"
old=read(parent);old_launcher=read(parent_launcher)
assert sha(old)=="71e9c28404d64c8988ff4d0e96836c50f32b508bbaaf317afb40a4ca1442d749"
assert sha(old_launcher)=="7a9094aaa60b1daa38359c6493f9f5a1f2b0ad380cd0830e9f201e31bfe665b9"
raw_proof=read(R/"complete-original-raw-readback-r4.json")
assert sha(raw_proof)=="dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa"
raw_manifest=json.loads(raw_proof);raw_rows=raw_manifest["rows"]
raw_envelope=read(R/"actual-failure-mac1-r2.stdout")
assert len(raw_envelope)==19421264 and sha(raw_envelope)=="ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb"
assert len(raw_rows)==198 and sum(x["original"]["bytes"] for x in raw_rows)==14475093
originals_by_path={}
for x in raw_rows:
 p=x["original"]["path"];b=read(x["local"]["path"])
 assert p not in originals_by_path and len(b)==x["original"]["bytes"] and sha(b)==x["original"]["sha256"]==x["local"]["sha256"]
 originals_by_path[p]=(x,b)
ATTEMPT="baseline-r4-pcm-tmp-20261208-f4487ab8"
OLD=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp")
OUT=OLD/"evidence"/ATTEMPT
WORK=Path("/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
native=json.loads(originals_by_path[str(OUT/"receipt.json")][1])
manifest=json.loads(originals_by_path[str(OUT/"complete-manifest.json")][1])
supervisor=json.loads(originals_by_path[str(OLD/(ATTEMPT+"-supervisor.json"))][1])
payload_raw=read(E/"control-payload.json");payload=json.loads(payload_raw)
assert len(payload["files"])==14
control_bodies={}
for name,row in payload["files"].items():
 assert not Path(name).is_absolute() and ".." not in Path(name).parts
 b=base64.b64decode(row["base64"],validate=True)
 assert len(b)==row["bytes"] and sha(b)==row["sha256"]
 control_bodies[name]=b
spec=json.loads(control_bodies["native-spec.json"])
pm=json.loads(control_bodies["inputs/original-package-inputs.json"])
expected_cases=spec["expectedCases"]
assert len(expected_cases)==10 and expected_cases==native["actualCases"]["expected"]
assert len(pm["baselineFiles"])==69 and sum(x["bytes"] for x in pm["baselineFiles"].values())==150664
assert len(spec["inputs"])==10 and sum(x["bytes"] for x in spec["inputs"])==507411
assert native["source"]=="523cfc1622fa9b7ea749fb4b95b0f8f6d614e771"
assert native["controllerSHA256"]==payload["files"]["run_original_anytypecore_baseline.py"]["sha256"]
assert native["specSHA256"]==payload["files"]["native-spec.json"]["sha256"]=="ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa"
assert native["allocationSHA256"]==payload["files"]["root-allocation.json"]["sha256"]
assert native["status"]=="ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED" and native["exit"]==native["nativeExit"]==65
assert native["tests_run"]==10 and native["actualCases"]["counts"]=={"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}
assert len(native["commands"])==len(native["actualChildClosure"])==88
assert supervisor["wrapperPID"]==supervisor["wrapperPGID"]==90585
assert native["controller_pid"]==native["controller_pgid"]==90598
assert supervisor["wrapperMemoryBudgetExceeded"] is True and supervisor["wrapperKernelMaxRSSBytes"]==33161216
assert manifest["members"]==11888 and native["completeCustody"]["fileBytes"]==929708641
assert native["completeCustody"]["bytes"]==538324203 and native["completeCustody"]["sha256"]=="682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f"
witnesses={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("native-attachments/") and row["type"]=="file"}
assert len(witnesses)==22 and sum(x["size"] for x in witnesses.values())==23032
for p,row in witnesses.items():assert native["actualCases"]["attachmentExport"][Path(p).name]==row
xcresult={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("AtomicStorageRelease.xcresult/") and row["type"]=="file"}
assert sum(x["size"] for x in xcresult.values())==116258573
roots=[str(OUT),str(OLD),str(WORK),str(LEDGER/"leases")]
bindings=[];full_bindings={}
for p,(row,b) in sorted(originals_by_path.items()):
 o=row["original"]
 parts=[(i,Path(p).relative_to(root).as_posix()) for i,root in enumerate(roots) if Path(p).is_relative_to(root)]
 i,name=parts[0]
 metadata=[o["mode"],o["uid"],o["gid"],o["mtime_ns"]]
 bindings.append([i,name,len(b),sha(b),metadata,"retainedRaw"])
 full_bindings[p]={"bytes":len(b),"sha256":sha(b),"role":"retainedRaw","metadata":metadata,"localBody":row["local"]}
for name,b in sorted(control_bodies.items()):
 p=str(OLD/name);assert p not in full_bindings
 bindings.append([1,name,len(b),sha(b),None,"wireControl"])
 full_bindings[p]={"bytes":len(b),"sha256":sha(b),"role":"wireControl","payloadName":name}
for p,row in sorted(witnesses.items()):
 assert p not in full_bindings
 bindings.append([0,Path(p).relative_to(OUT).as_posix(),row["size"],row["sha256"],None,"wireWitness"])
 full_bindings[p]={"bytes":row["size"],"sha256":row["sha256"],"role":"wireWitness","manifestRow":row}
assert len(bindings)==len(full_bindings)==234
wire={p:r for p,r in full_bindings.items() if r["role"]!="retainedRaw"}
assert len(wire)==36 and sum(x["bytes"] for x in wire.values())==639828
cfg={
 "allocation":native["allocationSHA256"],"archive":native["completeCustody"],
 "controller":native["controllerSHA256"],"spec":native["specSHA256"],"source":native["source"],
 "roots":roots,"bindings":bindings,
 "labels":[x["label"] for x in native["commands"]],
 "processPIDs":[90585,90598]+[x["pid"] for x in native["commands"]],
 "readerPID":34939,"expectedCases":expected_cases,
 "actualCasesSHA256":sha(json.dumps(native["actualCases"],sort_keys=True,separators=(",",":")).encode()),
 "retainedRawEnvelope":info(R/"actual-failure-mac1-r2.stdout",raw_envelope),
 "retainedRawReadback":info(R/"complete-original-raw-readback-r4.json",raw_proof),
 "retainedRawCount":198,"retainedRawBytes":14475093,
 "wireCount":36,"wireBytes":639828,"witnessCount":22,"witnessBytes":23032,
 "xcresultFiles":len(xcresult),"xcresultBytes":116258573,
 "wrapperBudgetFailure":{"wrapperMemoryBudgetExceeded":True,"wrapperKernelMaxRSSBytes":33161216,"wrapperAllowanceBytes":24*1024**2,"erasedByCustody":False}}
cfg_line="CFG=json.loads("+repr(json.dumps(cfg,separators=(",",":"),sort_keys=True))+")"
cfg_decode=r'''
# Compact literal bindings preserve the full original paths/lengths/hashes without
# enlarging the original 96 KiB SSH argument. No remote data supplies a new path.
bound={};retained_raw={};wire_expected={};witness_expected={}
for root_index,name,size,digest,metadata,role in CFG.pop("bindings"):
    assert type(root_index) is int and 0<=root_index<len(CFG["roots"])
    assert not Path(name).is_absolute() and ".." not in Path(name).parts
    path=str(Path(CFG["roots"][root_index])/name)
    assert path not in bound and type(size) is int and size>=0 and len(digest)==64
    assert role in ("retainedRaw","wireControl","wireWitness")
    bound[path]={"bytes":size,"sha256":digest,"role":role,"metadata":metadata}
    if role=="retainedRaw":
        assert isinstance(metadata,list) and len(metadata)==4 and all(type(x) is int for x in metadata)
        retained_raw[path]=bound[path]
    else:
        assert metadata is None
        wire_expected[path]=bound[path]
        if role=="wireWitness":witness_expected[path]=bound[path]
CFG["expected"]={p:r["sha256"] for p,r in bound.items()}
assert len(bound)==234 and len(retained_raw)==198 and sum(x["bytes"] for x in retained_raw.values())==14475093
assert len(wire_expected)==36 and sum(x["bytes"] for x in wire_expected.values())==639828
assert len(witness_expected)==22 and sum(x["bytes"] for x in witness_expected.values())==23032
'''
old_text=old.decode();old_cfg=next(x for x in old_text.splitlines() if x.startswith("CFG="))
ops=[]
ops.append(('OUT=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208")\nOLD=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3")\nWORK=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r3-255b921a")',f'OUT=Path({json.dumps(str(OUT))})\nOLD=Path({json.dumps(str(OLD))})\nWORK=Path({json.dumps(str(WORK))})',1))
ops.append(('ATTEMPT="core40-baseline-r3-20261208"\nAGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"',f'ATTEMPT={json.dumps(ATTEMPT)}\nAGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"',1))
ops.append((old_cfg,cfg_line+cfg_decode,1))
ops.append(("# This reader is bound to the actual ended native-command sampler failure.","# This original reader is bound to the actual ended Atomic baseline10 result.",1))
ops.append(('    b,row=read(path,h); originals.append(row)','    b,row=read(path,h);assert len(b)==bound[path]["bytes"]; originals.append(row)\n    if path in retained_raw:\n        st=Path(path).lstat();assert [stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,st.st_mtime_ns]==retained_raw[path]["metadata"]',1))
ops.append(('("pinkha-next-anytypecore-cohort40-255b921a-"+ATTEMPT','("pinkha-next-atomic-storage-255b921a-"+ATTEMPT',2))
phase_start=old_text.index('assert r["status"]==')
phase_end=old_text.index('locks=[]',phase_start)
old_phase=old_text[phase_start:phase_end]
new_phase=r'''assert r["status"]=="ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED" and r["exit"]==65
assert r["resolveDispatched"] is True and r["resolveExit"]==0
assert r["nativeDispatched"] is True and r.get("nativeExit")==65
assert r["tests_run"]==10 and r["fixtureMethods"]==10 and r["nativeAcceptance"] is False
cases=r["actualCases"]
assert hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(",",":")).encode()).hexdigest()==CFG["actualCasesSHA256"]
assert cases["expected"]==CFG["expectedCases"] and len(cases["cases"])==cases["actualNativeCaseNodes"]==10
assert cases["complete10"] is True and not cases["unexpectedCases"]
assert cases["counts"]=={"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}
assert cases["rawNativeExit"]==65 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is False
assert cases["exportedWitnessContentQualified"] is False and cases["attachmentExportExit"]==0
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["dependenciesStable"] is True and r["originalPinStable"] is True and r["resolverOutputsStable"] is True
assert r["sourceAndDependencyProofComplete"] is True and r["originalPackageManifestUnchanged"] is True
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
# This is the retained producer observation, not permission to reuse its cache.
assert r["cacheReuseSafe"] is True and r["pendingCandidateAuthorized"] is False and r["futureCandidateAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError","error","traceback"))
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==65
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==90598
assert s["wrapperPID"]==s["wrapperPGID"]==90585
assert s["wrapperMemoryBudgetExceeded"] is True and s["wrapperKernelMaxRSSBytes"]==33161216
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==90598 and sl["pid"]==sl["pgid"]==90585
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==sl["exit_code"]==65 and l["cache_reuse_safe"] is True
assert sl["estimate_memory_bytes"]==CFG["wrapperBudgetFailure"]["wrapperAllowanceBytes"]==24*MIB
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".atomic-storage-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is True and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=CFG["labels"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==88
pairs=[("actual-supervisor",90585,90585),("actual-controller",90598,90598)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==CFG["processPIDs"]
native_commands=[x for x in r["commands"] if x["label"]=="original-native10"]
assert len(native_commands)==1
native=native_commands[0]
assert native["exit"]==65 and not native.get("interruption") and not native.get("cleanup")
assert l["owned_children"]==[{"phase":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in r["commands"][-len(l["owned_children"]):]]
assert l["phase"]==l["owned_children"][-1]["phase"]=="after-native-swift-protobuf-git-tree"
pairs.append(("prior-raw-reader",CFG["readerPID"],CFG["readerPID"]))
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert len(observations)==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
'''
ops.append((old_phase,new_phase,1))
ops.append(('("pinkha-anytypecore-cohort40-255b921a-workspace.lock","pinkha-anytypecore-cohort40-255b921a-private-cache.lock","pinkha-anytypecore-cohort40-255b921a-native.lock")','("pinkha-atomic-storage-255b921a-workspace.lock","pinkha-atomic-storage-255b921a-private-cache.lock","pinkha-atomic-storage-255b921a-native.lock")',1))
ops.append(('assert manifest["schema"]=="pinkha.anytypecore-cohort40-complete-native-custody/1"','assert manifest["schema"]=="pinkha.atomic-storage-complete-native-custody/1"',1))
ops.append(('assert manifest["members"]==8688 and manifest["actualCases"] is None\nassert manifest["nativeDispatched"] is True and manifest["nativeExit"]==-15\nassert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource72Materialized"]','assert manifest["members"]==11888 and manifest["actualCases"]==cases\nassert manifest["nativeDispatched"] is True and manifest["nativeExit"]==65\nassert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource69Materialized"]',1))
ops.append(('{"original-source":110,"original-private-cache":8444,"frozen-controls":17,"raw-evidence":117}','{"original-source":107,"original-private-cache":9511,"frozen-controls":12,"raw-evidence":2258}',1))
ops.append(('assert len(rows)==8688','assert len(rows)==11888',1))
ops.append(('assert archive.stat().st_size==527172372','assert archive.stat().st_size==538324203',1))
ops.append(('assert seen==set(rows) and total==40363097723==CFG["archive"]["fileBytes"]','assert seen==set(rows) and total==929708641==CFG["archive"]["fileBytes"]',1))
ops.append(('assert len(inputs)==15 and sum(x["bytes"] for x in inputs)==722766','assert len(inputs)==10 and sum(x["bytes"] for x in inputs)==507411',1))
ops.append(('pm=json.loads(read(OLD/"inputs/original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397")[0])\nassert pm["baseline"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==72\nassert len(pm["baselineFiles"])==72 and len(pm["expectedCases"])==40','pm=json.loads(read(OLD/"inputs/original-package-inputs.json","86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30")[0])\nassert pm["baseline"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==69\nassert len(pm["baselineFiles"])==69 and len(spec["expectedCases"])==10 and spec["expectedCases"]==CFG["expectedCases"]',1))
ops.append(('assert len(package)==72 and sum(x["bytes"] for x in package)==188829','assert len(package)==69 and sum(x["bytes"] for x in package)==150664',1))
capture_start=old_text.index('# Complete current control/raw evidence')
capture_end=old_text.index('assert tree(OLD)==control_before',capture_start)
old_capture=old_text[capture_start:capture_end]
new_capture=r'''# Every archive member and live file above is still read in full. Suppress
# duplicate wire bodies only: all 198 prior raw bodies are bound/re-read, and
# the whole XCResult subtree remains streamed/hashed against the sealed rows.
# Capture exactly the 22 exported witnesses and 14 small original controls.
control_before=tree(OLD)
captured={};raw_bytes=0;suppressed_raw=set();suppressed_xcresult={}
for name,row in sorted(control_before.items()):
    if row["type"]!="file" or OLD/name==archive:continue
    path=str(OLD/name)
    if path in retained_raw:
        assert row["sha256"]==retained_raw[path]["sha256"] and row["size"]==retained_raw[path]["bytes"]
        suppressed_raw.add(path);continue
    if path.startswith(str(OUT/"AtomicStorageRelease.xcresult")+"/"):
        relative=Path(path).relative_to(OUT).as_posix()
        assert row==manifest["trees"]["raw-evidence"][relative]
        suppressed_xcresult[path]=row;continue
    assert path in wire_expected,"Unexpected unbound capture path: "+path
    b,item=read(OLD/name,row["sha256"]);raw_bytes+=len(b);assert raw_bytes<=12*MIB
    assert len(b)==wire_expected[path]["bytes"] and item["sha256"]==wire_expected[path]["sha256"]
    item["base64"]=base64.b64encode(b).decode();captured[path]=item
for path in (owner_path,lp,sp):
    b,item=read(path,CFG["expected"][str(path)])
    assert str(path) in retained_raw and len(b)==retained_raw[str(path)]["bytes"]
    suppressed_raw.add(str(path))
assert suppressed_raw==set(retained_raw) and len(suppressed_raw)==198
expected_xcresult={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("AtomicStorageRelease.xcresult/") and row["type"]=="file"}
assert suppressed_xcresult==expected_xcresult and len(suppressed_xcresult)==CFG["xcresultFiles"]
assert sum(x["size"] for x in suppressed_xcresult.values())==CFG["xcresultBytes"]==116258573
assert set(captured)==set(wire_expected) and len(captured)==36 and raw_bytes==639828
assert set(witness_expected)<=set(captured) and len(witness_expected)==22
for path,h in CFG["expected"].items():
    b,item=read(path,h);assert len(b)==bound[path]["bytes"]
    if path in retained_raw:
        st=Path(path).lstat();assert [stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,st.st_mtime_ns]==retained_raw[path]["metadata"]
'''
ops.append((old_capture,new_capture,1))
ops.append(('"schema":"pinkha.anytypecore-cohort40-complete-failure-independent-closure/1"','"schema":"pinkha.atomic-storage-complete-baseline-independent-closure/1"',1))
ops.append(('"actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":-15,\n "actualTests":None,"actualCases":None,"nativeAcceptance":False,"cacheReuseAuthorized":False,','"actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":65,\n "actualTests":10,"actualCases":cases,"nativeAcceptance":False,"cacheReuseAuthorized":False,\n "baselineFailureAssumed":False,"actualWrapperBudgetFailure":CFG["wrapperBudgetFailure"],\n "exportedWitnessContentQualified":False,"candidateExecutionAuthorized":False,',1))
ops.append(('"all8688MembersIndependentlyReadAndMatched":True,"all8688ManifestNodesCurrentlyExact":True,','"all11888MembersIndependentlyReadAndMatched":True,"all11888ManifestNodesCurrentlyExact":True,',1))
ops.append(('"originalBindings":originals,"original72Files":package,"declared15Inputs":inputs,','"originalBindings":originals,"original69Files":package,"declared10Inputs":inputs,\n "all198RetainedRawBodiesReverified":True,"retainedRawCount":198,"retainedRawBytes":14475093,\n "retainedRawEnvelope":CFG["retainedRawEnvelope"],"retainedRawReadback":CFG["retainedRawReadback"],\n "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,\n "captured22Witnesses":{p:captured[p] for p in witness_expected},\n "suppressedXCResultWireFiles":len(suppressed_xcresult),"suppressedXCResultWireBytes":116258573,\n "fullXCResultArchiveAndLiveBytesVerified":True,',1))
reader,reader_inverse=transform(parent,old,ops)
assert functions(reader)==functions(old) and len(functions(reader))==8
compile(reader,str(D/"read-current-originals-r1.py"),"exec")
# The actual archive streaming loop and complete live-root checker are unchanged.
old_archive=old_text[old_text.index('seen=set();total=0'):old_text.index('assert seen==set(rows)')]
new_text=reader.decode()
assert old_archive==new_text[new_text.index('seen=set();total=0'):new_text.index('assert seen==set(rows)')]
old_live=old_text[old_text.index('# Match the actual producer'):old_text.index('spec=json.loads(read')]
assert old_live==new_text[new_text.index('# Match the actual producer'):new_text.index('spec=json.loads(read')]
L=old_launcher.decode();lops=[]
lops.append((str(C),str(D),2))
lops.append(('EXPECTED="71e9c28404d64c8988ff4d0e96836c50f32b508bbaaf317afb40a4ca1442d749"','EXPECTED="'+sha(reader)+'"',1))
lops.append(('UNBOUND_SEPARATE_ROOT_INDEPENDENT_R3_CUSTODY_READ_GRANT','UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_READ_GRANT',1))
lops.append(('root-one-original-r3-custody-read-grant-r1.json','root-one-original-atomic-r4-custody-read-grant-r1.json',1))
lops.append(('<exact-core40-ended-r3-native-custody-read>','<exact-atomic-ended-r4-native-custody-read>',1))
lops.append(('pinkha.anytypecore-cohort40-complete-custody-readonly-transport/1','pinkha.atomic-storage-complete-custody-readonly-transport/1',1))
lops.append(('pinkha.anytypecore-cohort40-complete-failure-independent-closure/1','pinkha.atomic-storage-complete-baseline-independent-closure/1',1))
lops.append(('all8688MembersIndependentlyReadAndMatched','all11888MembersIndependentlyReadAndMatched',2))
lops.append(('all8688ManifestNodesCurrentlyExact','all11888ManifestNodesCurrentlyExact',2))
lops.append(('e8677fe5822f0619ad06b05118d6bb635c1a4cd7ba8acaa303286152d1fa8c68',native["completeCustody"]["sha256"],1))
lops.append(('v["archive"]["bytes"]==527172372 and v["archive"]["members"]==8688','v["archive"]["bytes"]==538324203 and v["archive"]["members"]==11888',1))
lops.append(('v["logicalFileBytes"]==40363097723','v["logicalFileBytes"]==929708641',1))
lops.append(('len(v["observations"])==52','len(v["observations"])==91',1))
lops.append(('len(v["original72Files"])==72 and sum(x["bytes"] for x in v["original72Files"])==188829','len(v["original69Files"])==69 and sum(x["bytes"] for x in v["original69Files"])==150664',1))
lops.append(('len(v["declared15Inputs"])==15 and sum(x["bytes"] for x in v["declared15Inputs"])==722766','len(v["declared10Inputs"])==10 and sum(x["bytes"] for x in v["declared10Inputs"])==507411',1))
lops.append(('len(v["originalBindings"])==119','len(v["originalBindings"])==234',1))
lops.append(('assert v["actualResolveExit"]==0 and v["actualNativeExit"]==-15 and v["actualTests"] is None and v["actualCases"] is None','assert v["actualResolveExit"]==0 and v["actualNativeExit"]==65 and v["actualTests"]==10\n            assert v["actualCases"]["counts"]=={"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}\n            assert v["all198RetainedRawBodiesReverified"] is True and v["retainedRawCount"]==198 and v["retainedRawBytes"]==14475093\n            assert v["retainedRawEnvelope"]["sha256"]=="ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb"\n            assert v["retainedRawReadback"]["sha256"]=="dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa"\n            assert len(v["rawFiles"])==36 and v["rawCapturedBytes"]==639828 and len(v["captured22Witnesses"])==22\n            assert sum(x["bytes"] for x in v["captured22Witnesses"].values())==23032\n            assert v["fullXCResultArchiveAndLiveBytesVerified"] is True and v["suppressedXCResultWireBytes"]==116258573\n            assert v["actualWrapperBudgetFailure"]=='+repr(cfg["wrapperBudgetFailure"])+'\n            assert v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False',1))
lops.append(('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',native["controllerSHA256"],1))
lops.append(('57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad',native["specSHA256"],1))
lops.append(('observationCount=52,originalSourceCount=72,originalBindingsCount=119','observationCount=91,originalSourceCount=69,originalBindingsCount=234',1))
launcher,launcher_inverse=transform(parent_launcher,old_launcher,lops)
assert functions(launcher)==functions(old_launcher) and len(functions(launcher))==3
compile(launcher,str(D/"launch-current-originals-r1.template.py"),"exec")
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(reader).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-r4-native-custody-read>','exec'))")
remote_bytes=len(shlex.join(["/usr/bin/python3","-c",remote]).encode())
assert remote_bytes<=96*1024,remote_bytes
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
proof={"schema":"pinkha.atomic-original-full-custody-reader-inverse/1","at":now,
 "authorOriginalNineHelpers":info(AUTHOR,author_raw),"reader":reader_inverse,"launcher":launcher_inverse,
 "readerEightFunctionsUnchanged":list(functions(reader)),"launcherThreeFunctionsUnchanged":list(functions(launcher)),
 "wholeArchiveStreamingBodyUnchanged":True,"wholeFourRootLiveCheckerUnchanged":True,
 "allRaw198WholeBodiesLocallyReadAndMatched":True,"allRaw198BoundForRemoteWholeBodyReverification":True,
 "archiveNodes":11888,"archiveLogicalBytes":929708641,"xcresultBytesFullyVerified":116258573,
 "wireOnlySelection":"Suppress only the exact 198 prior raw bindings and the manifest-exact XCResult binary subtree; capture exactly 22 witnesses and 14 controls.",
 "bindings":full_bindings,"witnessManifestSelection":witnesses,"xcresultManifestSelection":xcresult,
 "rawEnvelope":info(R/"actual-failure-mac1-r2.stdout",raw_envelope),"rawReadback":info(R/"complete-original-raw-readback-r4.json",raw_proof),
 "controlPayload":info(E/"control-payload.json",payload_raw),"remoteArgumentBytes":remote_bytes,
 "bounds":{"readFileBytes":8*1024**2,"captureBytes":12*1024**2,"outputBytes":32*1024**2,"rssBytes":232*1024**2,"workSeconds":450,"remoteAlarmSeconds":480,"outerWaitSeconds":510,"outerAlarmSeconds":540,"proposedSentinelSeconds":570},
 "actualWrapperBudgetFailure":cfg["wrapperBudgetFailure"],"nativeAcceptance":False,"candidateExecutionAuthorized":False,
 "actualIndependentReadInvocations":0,"rootGrant":"UNBOUND","resourceRelease":False}
plan={"schema":"pinkha.atomic-original-full-custody-reader-plan/1","at":now,"agent":payload["agent_id"],"run":payload["run"],"conversation":payload["conversation_id"],
 "reader":info(D/"read-current-originals-r1.py",reader),"launcherTemplate":info(D/"launch-current-originals-r1.template.py",launcher),
 "archive":native["completeCustody"],"rawCount":198,"rawBytes":14475093,"wireCount":36,"wireBytes":639828,
 "witnessCount":22,"witnessBytes":23032,"remoteArgumentBytes":remote_bytes,"originalFunctionsUnchanged":{"reader":8,"launcher":3},
 "wholeArchiveAndLiveVerificationRetained":True,"originalFiniteBoundsUnchanged":proof["bounds"],
 "actualBaseline":{"tests":10,"passed":3,"failed":7,"skipped":0,"exit":65,"nativeAcceptance":False},
 "actualWrapperBudgetFailure":cfg["wrapperBudgetFailure"],"totalHeldDiskMiB":2720,"totalHeldMemoryMiB":2304,
 "nextAction":"Separate one-use Root grant and normal complete public readback are required before the single original reader invocation.",
 "candidateExecutionAuthorized":False,"resourceReleaseAuthorized":False,"sourceOrLeaseWrites":False}
files={
 "read-current-originals-r1.py":reader,"launch-current-originals-r1.template.py":launcher,
 "whole-original-custody-reader-inverse-r1.json":encoded(proof),"PLAN.json":encoded(plan),
 "reader-original-to-atomic-r4.diff":"".join(difflib.unified_diff(old.decode().splitlines(True),reader.decode().splitlines(True),fromfile=str(parent),tofile=str(D/"read-current-originals-r1.py"))).encode(),
 "launcher-original-to-atomic-r4.diff":"".join(difflib.unified_diff(old_launcher.decode().splitlines(True),launcher.decode().splitlines(True),fromfile=str(parent_launcher),tofile=str(D/"launch-current-originals-r1.template.py"))).encode(),
 "complete-198-raw-binding-and-22-witness-selection-r1.json":encoded({"schema":"pinkha.atomic-complete-raw-and-witness-selection/1","rawEnvelope":proof["rawEnvelope"],"rawReadback":proof["rawReadback"],"all234Bindings":full_bindings,"witnesses":witnesses,"captureExact36":wire,"rawCount":198,"rawBytes":14475093,"witnessCount":22,"witnessBytes":23032,"wireBytes":639828})}
assert not D.exists()
D.mkdir(mode=0o700)
for name,b in files.items():
 p=D/name
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
print(json.dumps({"state":"SOURCE_FROZEN_UNBOUND_NOT_EXECUTED","files":[info(D/n,b) for n,b in files.items()],"readerOperations":len(ops),"launcherOperations":len(lops),"full198RawBytesVerified":14475093,"fullBindings":234,"wireFiles":36,"wireBytes":639828,"remoteArgumentBytes":remote_bytes,"nativeInvocations":0},sort_keys=True))
