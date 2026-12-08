import ast,base64,copy,datetime,difflib,gzip,hashlib,json,os,re,shlex,stat,subprocess,sys
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"atomic-storage-release-preclaim"
P=A/"baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3"
C=A/"candidate-r6-actual-result-observation-r1";D=A/"candidate-r6-independent-custody-r1"
O=A/"native-outer-r7-controller-identity-candidate/candidate"
ap=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py";ab=ap.read_bytes()
assert len(ab)==43985 and hashlib.sha256(ab).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names={"sha","blob","ident","read","info","encoded","transform","functions","reviews"};defs=[x for x in ast.parse(ab).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))and x.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(ap),"exec"),globals())
rp=P/"read-current-originals-r3.py";lp=P/"launch-current-originals-r3.template.py"
oldr=read(rp);oldl=read(lp)
assert len(oldr)==71381 and sha(oldr)=="a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"
assert len(oldl)==11677 and sha(oldl)=="7e0cdb645207f458f1602c69700a0a2b22d0dfd31fec36fd715898db5f63a51a"
node=next(n for n in ast.parse(oldr).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=="CFG"for t in n.targets))
oldcfgline=ast.get_source_segment(oldr.decode(),node);oldcfg=json.loads(ast.literal_eval(node.value.args[0]))
proofp=C/"complete-original-raw-readback-r6.json";proofb=read(proofp);assert len(proofb)==172012 and sha(proofb)=="b52e3b8ffe09f831b261eacd8eb6ece3e870353d06a284cff6ef173ce8ff9907"
proof=json.loads(proofb);raw={}
protected=[info(rp),info(lp),info(ap),info(proofp)]
for row in proof["rows"]:
 p=Path(row["local"]["path"]);b=read(p)
 assert len(b)==row["original"]["bytes"] and sha(b)==row["original"]["sha256"]==row["local"]["sha256"]
 assert row["original"]["path"]not in raw;raw[row["original"]["path"]]=(b,row)
 protected.append(info(p))
assert len(raw)==198 and sum(len(x[0])for x in raw.values())==14577247
def unique(suffix):
 rows=[(k,v)for k,v in raw.items()if k.endswith(suffix)];assert len(rows)==1,(suffix,len(rows));return rows[0]
nrpath,(nrb,nrrow)=unique("/evidence/candidate-r6-controller-identity-20261208-f4487ab8/receipt.json")
assert len(nrb)==4484503 and sha(nrb)=="7e683e5dc9bb070f77d5d249f955e9d7e47d813940f46d4b7cde77dc1721d196"
nr=json.loads(nrb);phase=Path(nrpath).parent;control=phase.parent.parent;work=Path(nr["workspace"]);attempt=nr["attempt"]
_,(srb,srrow)=unique("/native-candidate-r6-controller-identity/"+attempt+"-supervisor.json");sr=json.loads(srb)
_,(mfb,mfrow)=unique("/complete-manifest.json");mf=json.loads(mfb);assert sha(mfb)=="406731dd049068e54cc827a02249619f8a0758b34c1482cbc86901c4e91d06b3"
assert nr["status"]=="ACTUAL_CANDIDATE10_PASS_ALL_CUSTODY_CLOSED"and nr["exit"]==nr["nativeExit"]==nr["resolveExit"]==0
assert nr["actualCases"]["counts"]=={"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10}
assert nr["actualCases"]["exportedWitnessContentQualified"]is False and nr["nativeAcceptance"]is True
assert "wrapperMemoryBudgetExceeded"not in sr and sr["wrapperKernelMaxRSSBytes"]==34947072<=sr["resourceBudget"]["memoryBytes"]==48*1024**2
assert sr["exitCode"]==0 and sr["allOriginalProcessesClosed"]and nr["allActualChildrenClosed"]
payloadp=O/"actual-control-payload-r7.json";payloadb=read(payloadp);assert len(payloadb)==852822 and sha(payloadb)=="c03704c92ded52232c736e82d0b415e1cccb7b2ee594584b55e2893804f184c3"
payload=json.loads(payloadb);payload_bytes={}
for name,row in payload["files"].items():
 b=base64.b64decode(row["base64"],validate=True);assert len(b)==row["bytes"]and sha(b)==row["sha256"]
 payload_bytes[name]=b
assert len(payload_bytes)==15
nativeb=payload_bytes["run_original_anytypecore_baseline.py"];assert sha(nativeb)==nr["controllerSHA256"]=="c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f"
spec=json.loads(payload_bytes["native-spec.json"]);assert sha(payload_bytes["native-spec.json"])==nr["specSHA256"]=="3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e"
pm=json.loads(payload_bytes["inputs/original-package-inputs.json"]);assert pm["candidate"]==nr["source"]=="e1d56f2a1474cb486e1acd475670470fe6b7be5a"
assert len(pm["candidateFiles"])==69 and sum(x["bytes"]for x in pm["candidateFiles"].values())==150745
assert len(spec["inputs"])==11 and sum(x["bytes"]for x in spec["inputs"])==520261
assert sha(payload_bytes["inputs/accepted-baseline-disposition.json"])=="0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549"
bootp=O/"control_bootstrap.py";bootb=read(bootp);assert len(bootb)==12926 and sha(bootb)=="6010d4f1e7f47a8896e08a849b3cc9dbb2afc39eefedd1d80fe0c78c67052960"
main=next(n for n in ast.parse(nativeb).body if isinstance(n,ast.FunctionDef)and n.name=="main")
prints=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=="print"];assert len(prints)==1
terminal_expression=prints[0].args[0];assert ast.unparse(terminal_expression).startswith("json.dumps(")
terminal_stdout=(eval(compile(ast.Expression(terminal_expression),"<original-terminal-expression>","eval"),{"json":json,"r":nr,"exit_code":nr["exit"],"phase":phase})+"\n").encode()
extra=[
 {"path":str(phase/"executed-controller.py"),"bytes":len(nativeb),"sha256":sha(nativeb),"previousPhysicalBodyCaptured":False,"basis":"Exact executed original candidate controller payload and sealed manifest; no prior raw capture"},
 {"path":str(control/(attempt+"-supervisor.stdout")),"bytes":len(terminal_stdout),"sha256":sha(terminal_stdout),"previousPhysicalBodyCaptured":False,"basis":"Expected body evaluated from the exact original terminal print expression and complete actual 7e683e5d native receipt; not a prior physical log observation"},
 {"path":str(control/(attempt+"-supervisor.stderr")),"bytes":0,"sha256":sha(b""),"previousPhysicalBodyCaptured":False,"basis":"Expected empty original controller stderr from its complete successful terminal path and actual receipt; not a prior physical observation"}]
assert mf["trees"]["raw-evidence"]["executed-controller.py"]["sha256"]==sha(nativeb)
roots=[str(phase),str(control),str(work),"/Users/m1/.local/state/mac-storage/leases"]
bindings=[]
for original,(b,row)in sorted(raw.items()):
 root_index=next(i for i,p in enumerate(roots)if Path(p)in Path(original).parents)
 relative=Path(original).relative_to(roots[root_index]).as_posix()
 md=[row["original"][k]for k in ("mode","uid","gid","mtime_ns")];assert all(type(x)is int for x in md)
 bindings.append([root_index,relative,len(b),sha(b),md,"retainedRaw"])
wire={}
for name,b in sorted(payload_bytes.items()):wire[str(control/name)]={"bytes":len(b),"sha256":sha(b),"role":"wireControl"}
witness={}
for name,row in sorted(nr["actualCases"]["attachmentExport"].items()):
 if row["type"]!="file":continue
 path=str(phase/"native-attachments"/name);m=mf["trees"]["raw-evidence"]["native-attachments/"+name];assert m==row
 witness[path]={"bytes":row["size"],"sha256":row["sha256"],"role":"wireWitness"};wire[path]=witness[path]
assert len(witness)==22 and sum(x["bytes"]for x in witness.values())==23016
for row in extra:assert row["path"]not in wire;wire[row["path"]]={"bytes":row["bytes"],"sha256":row["sha256"],"role":"wireControl"}
for path,row in sorted(wire.items()):
 root_index=next(i for i,p in enumerate(roots)if Path(p)in Path(path).parents)
 bindings.append([root_index,Path(path).relative_to(roots[root_index]).as_posix(),row["bytes"],row["sha256"],None,row["role"]])
assert len(bindings)==238 and len(wire)==40
wirebytes=sum(x["bytes"]for x in wire.values())
xc={k:v for k,v in mf["trees"]["raw-evidence"].items()if k.startswith("AtomicStorageRelease.xcresult/")and v["type"]=="file"}
assert len(xc)==100 and sum(x["size"]for x in xc.values())==390836
types={".":"directory"}
for prefix,root in [("raw-evidence",phase),("frozen-controls",control/"inputs")]:
 for name,row in mf["trees"][prefix].items():
  key=(root if name=="."else root/name).relative_to(control).as_posix();assert key not in types;types[key]=row["type"]
for name in ["bootstrap-receipt.json",*sorted(payload_bytes),*(str(Path("evidence")/attempt/x)for x in ["receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json"]),*(attempt+"-supervisor"+x for x in [".json",".stdout",".stderr"])]:
 if name in types:assert types[name]=="file"
 else:types[name]="file"
for name in list(types):
 for parent in Path(name).parents:
  key=parent.as_posix()
  if key in types:assert types[key]=="directory"
  else:types[key]="directory"
assert len(types)==345 and sum(x=="file"for x in types.values())==337
cfg=copy.deepcopy(oldcfg)
cfg.update(actualCasesSHA256=sha(json.dumps(nr["actualCases"],sort_keys=True,separators=(",",":")).encode()),
 additionalExpectedBodies=extra,additionalPhysicalPaths=[x["path"]for x in extra],allocation=nr["allocationSHA256"],
 archive=nr["completeCustody"],bindings=bindings,bootstrapPayloadSHA256=sha(payloadb),bootstrapProducerSHA256=sha(bootb),
 bootstrapRootAuthorizationReference="a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2",
 controller=nr["controllerSHA256"],expectedCases=nr["actualCases"]["expected"],labels=[x["label"]for x in nr["commands"]],
 originalPayloadPaths=sorted(payload_bytes),processPIDs=[sr["wrapperPID"],nr["controller_pid"]]+[x["pid"]for x in nr["commands"]],
 readerPID=62192,retainedRawBytes=14577247,retainedRawCount=198,
 retainedRawEnvelope=info(C/"actual-failure-mac1-r2.stdout"),retainedRawReadback=info(proofp),
 roots=roots,source=nr["source"],spec=nr["specSHA256"],wireBytes=wirebytes,wireCount=40,witnessBytes=23016,witnessCount=22,
 xcresultBytes=390836,xcresultFiles=100)
assert cfg["labels"]==oldcfg["labels"]and cfg["expectedCases"]==oldcfg["expectedCases"]and len(cfg["processPIDs"])==90
del cfg["wrapperBudgetFailure"]
cfg["wrapperBudgetObservation"]={"wrapperMemoryBudgetExceededFieldPresent":False,"wrapperMemoryBudgetExceededValue":None,"wrapperKernelMaxRSSBytes":34947072,"wrapperAllowanceBytes":50331648,"withinAuthorized48MiB":True,"originalBaselineBudgetFailurePreserved":True}
newcfgline="CFG=json.loads("+repr(json.dumps(cfg,sort_keys=True,separators=(",",":")))+")"
rops=[(oldcfgline,newcfgline,1)]
working=oldr.decode().replace(oldcfgline,newcfgline,1)
def add(old,new):
 global working
 assert old!=new and old in working,old
 n=working.count(old);rops.append((old,new,n));working=working.replace(old,new)
add(oldcfg["roots"][1],str(control));add(oldcfg["roots"][2],str(work));add("baseline-r4-pcm-tmp-20261208-f4487ab8",attempt)
add('len(bound)==237','len(bound)==238')
add('14475093','14577247');add('len(wire_expected)==39','len(wire_expected)==40');add('718799',str(wirebytes));add('23032','23016')
add('actual ended Atomic baseline10 result','actual ended Atomic candidate10 result')
add('ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED','ACTUAL_CANDIDATE10_PASS_ALL_CUSTODY_CLOSED')
add('==65','==0')
add('r["nativeAcceptance"] is False','r["nativeAcceptance"] is True')
add('cases["nativeAcceptance"] is False','cases["nativeAcceptance"] is True')
add('{"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}','{"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10}')
add('==90598','==48441');add('==90585','==48434')
add('s["wrapperMemoryBudgetExceeded"] is True and s["wrapperKernelMaxRSSBytes"]==33161216','"wrapperMemoryBudgetExceeded" not in s and s["wrapperKernelMaxRSSBytes"]==34947072 and s["wrapperKernelMaxRSSBytes"]<=s["resourceBudget"]["memoryBytes"]==48*MIB')
add('wrapperBudgetFailure','wrapperBudgetObservation')
add('==24*MIB','==48*MIB')
add('[("actual-supervisor",90585,90585),("actual-controller",90598,90598)]','[("actual-supervisor",48434,48434),("actual-controller",48441,48441)]')
add('11888','9949')
add('{"original-source":107,"original-private-cache":9511,"frozen-controls":12,"raw-evidence":2258}','{"original-source":107,"original-private-cache":9511,"frozen-controls":13,"raw-evidence":318}')
add('==538324203','==423025682');add('==929708641','==815819302')
add('spec["cohort"]=="baseline"','spec["cohort"]=="candidate"')
add('len(inputs)==10','len(inputs)==11');add('==507411','==520261')
add('pm["baseline"]','pm["candidate"]');add('pm["baselineFiles"]','pm["candidateFiles"]');add('==150664','==150745')
add('22 exported witnesses, 14 staged controls','22 exported witnesses, 15 staged controls')
add('"pid":90585,"pgid":90585','"pid":48434,"pgid":48434')
add('len(bootstrap_files)==14','len(bootstrap_files)==15')
add('==2276','==337');add('116258573','390836');add('len(captured)==39','len(captured)==40')
add('pinkha.atomic-storage-complete-baseline-independent-closure/1','pinkha.atomic-storage-complete-candidate-independent-closure/1')
add('"actualNativeExit":65','"actualNativeExit":0');add('"nativeAcceptance":False','"nativeAcceptance":True')
add('"actualWrapperBudgetFailure"','"actualWrapperBudgetObservation"')
add('"declared10Inputs"','"declared11Inputs"')
add('"all237OriginalBodiesReverified"','"all238OriginalBodiesReverified"')
add('"completeControlRegularFiles":2276','"completeControlRegularFiles":337')
add('"bootstrapOriginalIdentityAndPayload14Matched"','"bootstrapOriginalIdentityAndPayload15Matched"')
add('"totalCapturedFilesIncludingBootstrap":40','"totalCapturedFilesIncludingBootstrap":41')
reader_prototype=working.encode()
legacy_back=reader_prototype;legacy_first_conflict=None
for a,b,n in reversed(rops):
 if legacy_back.count(b.encode())!=n:
  legacy_first_conflict={"oldPrefix":a[:120],"newPrefix":b[:120],"expectedCount":n,"actualCount":legacy_back.count(b.encode()),"earlierDiagnosticSpecificCauseWasAnExampleNotTheFirstObservedOperation":True};break
 legacy_back=legacy_back.replace(b.encode(),a.encode())
assert legacy_first_conflict is not None
oldlines=oldr.decode().splitlines(True);newlines=working.splitlines(True)
rwhole=[]
for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(a=oldlines,b=newlines,autojunk=False).get_opcodes():
 if tag=="equal":continue
 before="".join(oldlines[i1:i2]);after="".join(newlines[j1:j2])
 assert before and after and before!=after
 rwhole.append((before,after,oldr.decode().count(before)))
reader,ri=transform(rp,oldr,rwhole);assert reader==reader_prototype and functions(reader)==functions(oldr)and len(functions(reader))==8
assert b'bootstrap["kernelSelfMaxRSSBytes"]<=24*MIB'in reader
assert b'row["sha256"]==retained_raw[path]["sha256"]'in reader
compile(reader,str(D/"read-current-originals-r1.py"),"exec")
lops=[];working=oldl.decode()
def ladd(old,new):
 global working
 assert old!=new and old in working,old
 n=working.count(old);lops.append((old,new,n));working=working.replace(old,new)
ladd(str(P),str(D));ladd('read-current-originals-r3.py','read-current-originals-r1.py')
ladd('a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4',sha(reader))
ladd('UNBOUND_SEPARATE_ROOT_ATOMIC_BASELINE_R4_CUSTODY_R3_GRANT','UNBOUND_SEPARATE_ROOT_ATOMIC_CANDIDATE_R6_CUSTODY_R1_GRANT')
ladd('root-one-original-atomic-r4-custody-read-r3.json','root-one-original-atomic-candidate-r6-custody-read-r1.json')
ladd('<exact-atomic-ended-r4-native-custody-read>','<exact-atomic-ended-candidate-r6-native-custody-read>')
ladd('pinkha.atomic-storage-complete-baseline-independent-closure/1','pinkha.atomic-storage-complete-candidate-independent-closure/1')
ladd('11888','9949')
ladd('682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f',nr["completeCustody"]["sha256"])
ladd('538324203','423025682');ladd('929708641','815819302');ladd('150664','150745')
ladd('declared10Inputs','declared11Inputs');ladd('len(v["declared11Inputs"])==10','len(v["declared11Inputs"])==11');ladd('507411','520261')
ladd('==237','==238');ladd('originalBindingsCount=237','originalBindingsCount=238')
ladd('==65','==0');ladd('{"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}','{"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10}')
ladd('14475093','14577247')
ladd('ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb','6fee19f6226e96a945ca497d3de30f4abdb26d6510360c25af5f6b652e034ea3')
ladd('dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa',sha(proofb))
ladd('len(v["rawFiles"])==39','len(v["rawFiles"])==40');ladd('718799',str(wirebytes));ladd('all237OriginalBodiesReverified','all238OriginalBodiesReverified');ladd('2276','337');ladd('23032','23016')
ladd(oldcfg["roots"][1],str(control));ladd('bootstrapOriginalIdentityAndPayload14Matched','bootstrapOriginalIdentityAndPayload15Matched')
ladd('2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417',sha(bootb))
ladd('v["totalCapturedFilesIncludingBootstrap"]==40','v["totalCapturedFilesIncludingBootstrap"]==41');ladd('116258573','390836')
ladd("v[\"actualWrapperBudgetFailure\"]=={'wrapperMemoryBudgetExceeded': True, 'wrapperKernelMaxRSSBytes': 33161216, 'wrapperAllowanceBytes': 25165824, 'erasedByCustody': False}",'v["actualWrapperBudgetObservation"]=='+repr(cfg["wrapperBudgetObservation"]))
ladd('v["nativeAcceptance"] is False','v["nativeAcceptance"] is True')
ladd('d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c',nr["controllerSHA256"])
ladd('ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa',nr["specSHA256"])
ladd('totalCapturedFilesIncludingBootstrap=40','totalCapturedFilesIncludingBootstrap=41')
launcher_prototype=working.encode()
oldlines=oldl.decode().splitlines(True);newlines=working.splitlines(True)
lwhole=[]
for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(a=oldlines,b=newlines,autojunk=False).get_opcodes():
 if tag=="equal":continue
 before="".join(oldlines[i1:i2]);after="".join(newlines[j1:j2])
 assert before and after and before!=after
 lwhole.append((before,after,oldl.decode().count(before)))
launcher,li=transform(lp,oldl,lwhole);assert launcher==launcher_prototype and functions(launcher)==functions(oldl)and len(functions(launcher))==3
compile(launcher,str(D/"launch-current-originals-r1.template.py"),"exec")
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(reader).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-candidate-r6-native-custody-read>','exec'))")
arg=shlex.join(["/usr/bin/python3","-c",remote]);assert len(arg.encode())<=96*1024,len(arg.encode())
rolep=B/"current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-heading-native-r6-r1.json";roleb=read(rolep);assert sha(roleb)=="f55fdc543211250cf286304298d74dd1bb32a486903d5e8e1b0f4c43bf28d7bb"
protected += [info(payloadp),info(bootp),info(rolep),info(C/"whole-original-raw-reader-inverse-r1.json"),info(C/"actual-failure-audit-transport-r2.json"),info(C/"gcp-actual/receipt.json"),info(C/"complete-terminal-and-source-public-readback-r6.json"),info(C/"root-one-original-candidate-r6-raw-read-grant-r1.json")]
unique_protected={x["path"]:x for x in protected};protected=list(unique_protected.values())
assert not D.exists();D.mkdir(mode=0o700)
fullmembership={"schema":"pinkha.atomic-candidate-r6-original-control-writer-membership/1","sourceDeclaredPaths":sorted(payload_bytes),"sourceDeclaredPayloadCount":15,"originalBootstrapProducer":info(bootp),"originalNativeController":info(D/"candidate-original-controller.py",nativeb),"originalSupervisor":info(D/"candidate-original-supervisor.py",payload_bytes["remote_supervisor.py"]),"originalTerminalPrintExpression":ast.get_source_segment(nativeb.decode(),terminal_expression),"expectedSourceDerivedStdout":info(D/"expected-original-supervisor.stdout",terminal_stdout),"expectedSourceDerivedStderr":info(D/"expected-original-supervisor.stderr",b""),"previousPhysicalLogObservation":False,"additionalExpectedBodies":extra,"actualManifest":mfrow["local"],"exactExpectedControlTypes":types,"nodes":345,"regularFiles":337,"allActual198RawBindings":proof["rows"],"captureSelection":wire,"firstPhysicalBootstrapReceiptRequired":True,"noMembershipWaiver":True,"MacReadExecuted":False}
freeze={"schema":"pinkha.atomic-candidate-r6-original-custody-reader-whole-inverse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed","readerWholeInverse":ri,"launcherWholeInverse":li,"requestedReaderLiteralOperations":rops,"requestedLauncherLiteralOperations":lops,"wholeLineOperations":{"reader":len(rwhole),"launcher":len(lwhole)},"retainedAuthorInverseDiagnostic":info(C/"retained-custody-author-global-reverse-diagnostic-r1.json"),"exactFirstGlobalReverseConflict":legacy_first_conflict,"originalReaderFunctions":{k:sha(v)for k,v in functions(reader).items()},"originalLauncherFunctions":{k:sha(v)for k,v in functions(launcher).items()},"exactReaderFunctions":8,"exactLauncherFunctions":3,"wholeProtectedFiles":protected,"wholeProtectedCount":len(protected),"wholeProtectedBytes":sum(x["bytes"]for x in protected),"currentRoles":info(rolep),"resourceCommitmentMiB":[160,256],"peerResearch2624_2304Retained":True,"NativeInvocations":0,"MacActions":0,"separateOneReadGrantRequired":True,"rawActualRead":"job_ec138bf7534b","actualNative":"job_e9b8885e40b2","retainedRawFiles":198,"retainedRawBytes":14577247,"allOriginalBindings":238,"captureFilesWithoutBootstrap":40,"captureBytesWithoutBootstrap":wirebytes,"expectedBootstrapFirstPhysicalObservation":True,"all22WitnessBodiesNotYetQualified":True,"all9949ArchiveLiveNodesNotYetIndependentlyQualified":True,"originalBounds":{"fileBytes":8*1024**2,"wireCaptureBytes":12*1024**2,"outputBytes":32*1024**2,"rssBytes":232*1024**2,"workSeconds":450,"remoteAlarmSeconds":480,"retainedWaitSeconds":510,"outerAlarmSeconds":540,"proposedSentinelSeconds":570,"SSHArgumentBytes":len(arg.encode()),"SSHArgumentLimitBytes":96*1024},"bootstrapOriginal24MiBBoundUnchanged":True,"supervisorActual48MiBContractBound":cfg["wrapperBudgetObservation"]}
plan={"schema":"pinkha.atomic-candidate-r6-original-independent-custody-plan/1","reader":info(D/"read-current-originals-r1.py",reader),"launcher":info(D/"launch-current-originals-r1.template.py",launcher),"status":"SOURCE_ONLY_UNBOUND_SEPARATE_ONE_READ_GRANT","currentNativeAcceptanceScope":"Actual original10 methods only; App and witness/fullarchive acceptance still open","originalRawBinding":info(proofp),"nativeReceipt":nrrow["local"],"archive":nr["completeCustody"],"exact238Bindings":238,"capture40FilesBytes":wirebytes,"firstBootstrapCaptureAdditional":True,"witness22Bytes":23016,"completeControlNodes":345,"completeControlFiles":337,"fullXCResultFiles":100,"fullXCResultBytes":390836,"same69OriginalSourcesBytes":150745,"declared11InputsBytes":520261,"sameOriginal15BootstrapPayloadPaths":sorted(payload_bytes),"readerPriorMacPIDToObserve":62192,"strictOriginalEightPlusThreeHelpersUnchanged":True,"limits":freeze["originalBounds"],"currentRoles":info(rolep),"sourceResourceMiB":[160,256],"noNative":True,"noAutomaticRetry":True,"noPhysicalCleanup":True,"noOwnershipRelease":True,"baseline3PASS7FAILAndWrapperFailurePreserved":True}
out={D/"read-current-originals-r1.py":reader,D/"launch-current-originals-r1.template.py":launcher,D/"whole-original-candidate-custody-inverse-r1.json":encoded(freeze),D/"original-control-membership-and-wire-selection-r1.json":encoded(fullmembership),D/"PLAN.json":encoded(plan),D/"create-original-candidate-custody-source-r1.py":read(__file__),D/"reader-full-literal-r1.diff":"".join(difflib.unified_diff(oldr.decode().splitlines(True),reader.decode().splitlines(True),fromfile=str(rp),tofile=str(D/"read-current-originals-r1.py"))).encode(),D/"launcher-full-literal-r1.diff":"".join(difflib.unified_diff(oldl.decode().splitlines(True),launcher.decode().splitlines(True),fromfile=str(lp),tofile=str(D/"launch-current-originals-r1.template.py"))).encode(),D/"expected-original-supervisor.stdout":terminal_stdout,D/"expected-original-supervisor.stderr":b"",D/"candidate-original-controller.py":nativeb,D/"candidate-original-supervisor.py":payload_bytes["remote_supervisor.py"],D/"candidate-original-bootstrap.py":bootb,D/"current-held-role-floor-f55fdc.json":roleb,D/"fresh-source-ownership-r1.json":encoded(json.loads(sys.argv[1]))}
for p,b in out.items():
 with p.open("xb")as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
for row in protected:
 z=read(Path(row["path"]));assert len(z)==row["bytes"]and sha(z)==row["sha256"]and blob(z)==row["gitBlobSHA"]
print(json.dumps({"reader":info(D/"read-current-originals-r1.py"),"launcher":info(D/"launch-current-originals-r1.template.py"),"inverse":info(D/"whole-original-candidate-custody-inverse-r1.json"),"membership":info(D/"original-control-membership-and-wire-selection-r1.json"),"plan":info(D/"PLAN.json"),"readerOperations":len(rops),"launcherOperations":len(lops),"wholeLineOperations":{"reader":len(rwhole),"launcher":len(lwhole)},"allProtectedFilesReverified":len(protected),"allProtectedBytes":sum(x["bytes"]for x in protected),"wireFiles":40,"wireBytes":wirebytes,"SSHArgumentBytes":len(arg.encode()),"outputs":[info(p)for p in out],"MacActions":0,"NativeInvocations":0}))
