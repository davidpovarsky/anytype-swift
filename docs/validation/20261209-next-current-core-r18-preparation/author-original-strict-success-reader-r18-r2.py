import pathlib,json,hashlib,ast,copy,datetime,resource
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
Q=B/"native-capacity-evidence-r3/current-core-original-native-successor-r1/current-core400-repair-successor-r1"
O=Q/"native-success-acceptance-proposal-r1"
assert not O.exists(),"new isolated source proposal only"
SOURCE="74f21f940631f7377a28ac5e33aa5210801c256f"
BASE=B/"heading-destination-preclaim/cold-native-r6-terminal-read-r1/read-cold-native-r6-terminal-r1.py"
DONOR=B/"pdf-shared-documents-core18-native-preparation-r1/terminal-read-r1/read-shared-documents-core18-terminal-r1.py"
def sha(b):return hashlib.sha256(b).hexdigest()
def desc(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def exact(p,n,h):
 b=p.read_bytes();assert len(b)==n and sha(b)==h,str(p);return b
base=exact(BASE,21072,"a02e6d72ac6ec6db77a00ae2c95d58b8c9a3a861867fb81fc22eeb3290444baf").decode()
donor=exact(DONOR,22598,"98913b0d3879b0b05a35918f2df56fdc04cf0b793efd4551b422a3a8a2f795fc").decode()
specPath=Q/"native-package-proposal-r1/native-spec-current-core400-r18-cold-r1.json"
spec=json.loads(exact(specPath,232237,"ab34fd595ad468e4c2235a6a48e4760e4aee7d3850a2d066d5c6dee24acc1e56"))
mapPath=Q/"CURRENT_ORIGINAL400_METHOD_MAP_R18_R1.json"
method=json.loads(exact(mapPath,50030,"6c5b9b55aae835bd5cca82b2195acc1ca781a5deec422caff819ed24b1e3836c"))
nativePath=Q/"native/run-current-core400-r18-mac1-cold-r1.py"
native=exact(nativePath,159860,"291b5f94429b6dbd301a911d864fd2b763ec1d295c4108f72557beb65a1c74ad").decode()
assert spec["source"]==method["source"]==SOURCE
assert method["methods"]==len(method["expectedMethods"])==len(set(method["expectedMethods"]))==400 and method["classes"]==37
assert spec["expectedMethods"]==method["expectedMethods"]
testFiles=ast.literal_eval(ast.parse(method["testFilesLiteral"]).body[0].value)
assert len(testFiles)==37 and sum(x[2] for x in testFiles)==400 and [x[0] for x in testFiles]==spec["sourceClasses"]
apps=spec["grammar"]
assert len(apps)==len(set(apps))==79
grammarLogs=[pathlib.PurePosixPath(x).stem+"-grammar.log" for x in apps]
assert len(set(grammarLogs))==79
protected=[BASE,DONOR,specPath,mapPath,nativePath,Q/"source-stage/source-full-package-freeze-core400-r18-r1.py",Q/"source-stage/source-full-package-freeze-core400-r18-r1-body.py",Q/"source-stage/launch-source-full-package-freeze-core400-r18-r1.py",Q/"source-terminal/source-independent-read-core400-r18-r1.py",Q/"source-terminal/launch-source-independent-read-core400-r18-r1.py",Q/"CURRENT_SOURCE_COHORT_R18_R1.json",Q/"CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R18_R1.json"]
before=[desc(p) for p in protected]
ops=[]
s=base
def replace(old,new,count,label,kind="literal-data"):
 global s
 assert old!=new and s.count(old)==count,{"label":label,"actual":s.count(old),"expected":count}
 previous=s;s=s.replace(old,new)
 ops.append({"label":label,"kind":kind,"occurrences":count,"old":old,"new":new,"beforeSHA256":sha(previous.encode()),"afterSHA256":sha(s.encode())})
# Only imported nonliteral code: the exact two original donor spans performing
# complete class-qualified method extraction and class-qualified raw-log matching.
oldStart=base.index('testRaw,_=regular(ROOT/"heading-destination/Modules/PinkhaKit/')
oldEnd=base.index('assert all(name in expectedNames for rows in observedMethods.values()')
oldBlock=base[oldStart:oldEnd]
donorStart=donor.index("testFiles=")
donorMiddle=donor.index("# Keep the original producer's exact strict matching.")
donorMatcherStart=donor.index("observedMethods=",donorMiddle)
donorMatcherEnd=donor.index('assert all(name in expectedNames for rows in observedMethods.values()',donorMatcherStart)
loop=donor[donorStart:donorMiddle]
matcher=donor[donorMatcherStart:donorMatcherEnd]
assert loop.endswith("\n") and matcher.endswith("\n")
assert not any(x in loop+matcher for x in ['==17','nativeAcceptance','missing','interleaving','normaliz'])
imported=loop+matcher
replace(oldBlock,imported,1,"Exact original multi-class extraction and raw matcher","original-imported-code")
intermediate=s
literalStart=len(ops)
# Namespace/source/ownership data; every historical dependency/policy/lease guard remains.
for old,new,count,label in [
('"heading-destination-native"','"current-core400-r18-native"',1,"native namespace"),
('"mac1-heading-destination-cold-r6-current-roles"','"mac1-current-core400-r18-cold-r1"',2,"attempt namespace"),
('"run-heading-destination10-mac1-cold-r6-current-roles.py"','"run-current-core400-r18-mac1-cold-r1.py"',1,"runner filename"),
('"native-spec-cold-r6-current-roles.json"','"native-spec-current-core400-r18-cold-r1.json"',1,"spec filename"),
('"controller-cold-r6-current-roles-dispatch.json"','"controller-current-core400-r18-cold-r1-dispatch.json"',2,"dispatch filename"),
('"heading-destination"','"current-core400-r18"',3,"source workspace"),
('"shared-documents-core18/Modules/PinkhaKit"','"current-core400-r18/Modules/PinkhaKit"',1,"donor original fixture workspace"),
('"cold-r6-current-roles-control-inputs/original-fc4-git-inputs.json"','"research-study-core112-cold-r1-control-inputs/original-fc4-git-inputs.json"',1,"actual unchanged Native control-input directory"),
('"Original full PinkhaKit Core10"','"Original full PinkhaKit Core112"',1,"actual unchanged Native command label"),
('"d4712b7042d0928f902e1b06a5cf114c685291bd"','"'+SOURCE+'"',1,"actual current source"),
('"agent-30674a23edc04dc3b3771c6d255c64dd"','"agent-47d24eb4e77347f6a89ad79ed46edd17"',1,"actual Root controller owner"),
]:replace(old,new,count,label)
# Actual-outcome identities remain unbound. No historical success identity is reused.
actualSlots=[
("50b2f7db1e450eb223dd45fcb34cd8d972b9c56b70380ea77726933b22652f8b","UNBOUND_ACTUAL_R18_NATIVE_RUNNER_SHA256",2,"runnerSHA256"),
("3aba6718a36c161bf5ed0310d163af39af0ab23e735e37ef2db7024d684004f5","UNBOUND_ACTUAL_R18_NATIVE_SPEC_SHA256",2,"specSHA256"),
("106541c4ca24c79df27d4f85099ef6cf6a8e12d29f3df58564955e17a487a3b5","UNBOUND_ACTUAL_R18_NATIVE_GRANT_SHA256",1,"rootNativeGrantSHA256"),
("5629c0f1212262a97dc1e12fba626eb25821d129a482f770b7c9e692e9c60a65","UNBOUND_ACTUAL_R18_NATIVE_RAW_LOG_SHA256",1,"rawLogSHA256"),
("3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb","UNBOUND_ACTUAL_R18_SOURCE_FREEZE_SHA256",1,"sourceFreezeSHA256"),
]
for old,new,count,label in actualSlots:replace(old,new,count,label)
replace("62678",'"UNBOUND_ACTUAL_R18_NATIVE_CONTROLLER_PID"',4,"controller PID/PGID")
replace("190731",'"UNBOUND_ACTUAL_R18_SOURCE_FREEZE_BYTES"',1,"source freeze actual bytes")
# Current immutable cohort literal tables.
def assign_segment(text,name):
 a=ast.parse(text)
 return ast.get_source_segment(text,next(n for n in a.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets)))
oldSelected=ast.literal_eval(ast.parse(assign_segment(s,"selectedNames")).body[0].value)
oldGrammar=["PinkhaNativeHeadingDestination-grammar.log","PinkhaNativeHeadingDestinationTests-grammar.log","PinkhaAuthoringSidebar-grammar.log"]
assert len(oldSelected)==25 and all(x in oldSelected for x in oldGrammar)
first=oldSelected.index(oldGrammar[0]);assert oldSelected[first:first+3]==oldGrammar
selected=oldSelected[:first]+grammarLogs+oldSelected[first+3:]
assert len(selected)==len(set(selected))==101
replace(assign_segment(s,"selectedNames"),"selectedNames="+repr(selected),1,"all79 original grammar logs with22 retained original metadata/log files","literal-table")
replace(assign_segment(s,"expectedApps"),"expectedApps="+repr(apps),1,"same79 exact original grammar paths","literal-table")
replace(assign_segment(s,"testFiles"),"testFiles="+repr(testFiles),1,"all37 complete original fixture rows and400 methods","literal-table")
for old,new,count,label in [
("len(selectedNames)==len(set(selectedNames))==25","len(selectedNames)==len(set(selectedNames))==101",1,"selected101 count"),
("len(byName)==len(nodes)==26","len(byName)==len(nodes)==102",1,"selected102 nodes"),
('receipt["sourceCount"]==301','receipt["sourceCount"]==406',1,"current406 receipt"),
("len(source)==301","len(source)==406",1,"current406 rehash"),
('len(contracts)==len(freeze["originalContracts"])==13','len(contracts)==len(freeze["originalContracts"])==26',1,"all26 contracts"),
("len(copyRows)==298","len(copyRows)==327",1,"whole327 original package"),
("len(apps)==3","len(apps)==79",1,"all79 grammar"),
("len(expectedNames)==len(set(expectedNames))==18","len(expectedNames)==len(set(expectedNames))==400",1,"all400 exact unique method identities"),
('"sourceInputsRehashed":301','"sourceInputsRehashed":406',1,"source report count"),
('"originalContractsRehashed":13','"originalContractsRehashed":26',1,"contracts report count"),
('"originalColdCopyRowsRehashed":298','"originalColdCopyRowsRehashed":327',1,"package report count"),
('"Executed 10 tests, with 0 failures"','"Executed 400 tests, with 0 failures (0 unexpected)"',1,"strict400 zero unexpected suite"),
]:replace(old,new,count,label)
# The original exact raw-record matcher now captures every class. The existing
# 'all(name in expectedNames ...)' guard rejects unexpected class/method records.
matcherNode=next(n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and "PinkhaResearchSharedDocuments(?:Retry)?Tests" in n.value)
matcherLiteral=ast.get_source_segment(s,matcherNode)
replace(matcherLiteral,matcherLiteral.replace("PinkhaResearchSharedDocuments(?:Retry)?Tests",r"\w+"),1,"strict original raw matcher class capture data")
replace('"pinkha-heading-cold-native-terminal-read/1"','"pinkha-current-core400-r18-cold-native-terminal-read/1"',1,"reader schema")
replace('"pinkha-heading-cold-native-terminal-read-transport/1"','"pinkha-current-core400-r18-cold-native-terminal-read-transport/1"',1,"wire schema")
oldBoundary="Complete selected actual original successful receipt/budget/full log bytes; all10 exact original-package Core methods and3 original App grammar exits verified, actual registered children and controller numeric absence, three locks,301 source/13 contracts/298 copied original inputs/417 dependency files and16 pointers. Full phase/binary/archive/xattr/sparse custody remains pending; App6 execution/fullApp/mounted/device remain NOT_RUN."
newBoundary="Complete selected actual original successful receipt/budget/full raw log bytes; all400 exact class-qualified original-package methods from37 complete fixtures and79 original App grammar exits verified, actual registered children/controller numeric absence and three locks,406 source/26 contracts/327 copied original inputs/417 dependency files and16 pointers. Exact starts=passes=400, no failed method, and the exact400-tests/zero-failures/zero-unexpected suite are required; no skipped selected method can replace a required passed record. No raw-log normalization or historical18/17 or27/26 anomaly acceptance. Full phase/binary/archive/xattr/sparse custody remains pending; full App typecheck/mounted/device/TestFlight remain NOT_RUN."
replace(oldBoundary,newBoundary,1,"accurate post-success qualification boundary")
assert "UNBOUND_ACTUAL_R18" in s
ast.parse(s)
# All3 original functions stay byte-exact. Only the explicitly imported source
# extraction block changes nonliteral algorithmic AST outside literal tables.
def functions(text):
 return {n.name:ast.get_source_segment(text,n) for n in ast.walk(ast.parse(text)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
assert functions(base)==functions(s) and len(functions(s))==3
class NormalizeLiteralData(ast.NodeTransformer):
 def visit_Assign(self,node):
  if any(isinstance(x,ast.Name) and x.id in {"selectedNames","expectedApps","testFiles"} for x in node.targets):
   node=copy.deepcopy(node);node.value=ast.Constant(value="EXACT_DECLARED_LITERAL_TABLE");return node
  return self.generic_visit(node)
 def visit_Constant(self,node):
  return ast.copy_location(ast.Constant(value="LITERAL_ONLY"),node)
def shape(text):
 return ast.dump(NormalizeLiteralData().visit(ast.parse(text)),include_attributes=False)
assert shape(intermediate)==shape(s),"only exact imported code plus literal changes allowed"
protectedPredicates=[
'assert receipt["nativeAcceptance"] is True and receipt["nativeProcessClosureVerified"] is True and receipt["ownNativeAfter"]==[]',
'assert sorted(observedMethods["started"])==sorted(observedMethods["passed"])==expectedNames and observedMethods["failed"]==[]',
'assert receipt["methodWitness"]=={name:1 for name in expectedNames}',
'assert receipt["nativeDispatched"] is True and receipt["exitCode"]==0 and receipt.get("timeout") in (None,False)',
'assert all(name in expectedNames for rows in observedMethods.values() for name in rows)',
'assert all(x["currentAllocatedObservation"]["allocatedBytes"]<=x["diskStopBytes"] and x["currentAllocatedObservation"]["logicalBytes"]<=x["diskStopBytes"] and x["sumRSS"]<=x["memoryBytes"] and x["freeBytes"]>=x["requiredFreeBytes"] for x in samples)',
'assert all(x["diskStopBytes"] in (2048*1024**2,2560*1024**2) and x["allocationBytes"]==2560*1024**2 and x["memoryBytes"]==2048*1024**2 for x in samples)',
'assert observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]',
]
for v in protectedPredicates:assert v in base and v in s
assert 'receipt["nativeAcceptance"] is False' not in s
assert '==17' not in s and '==26\nassert set(expectedNames)' not in s
# Exact complete forward and reverse byte reconstruction.
forward=base
for op in ops:
 assert forward.count(op["old"])==op["occurrences"] and sha(forward.encode())==op["beforeSHA256"]
 forward=forward.replace(op["old"],op["new"]);assert sha(forward.encode())==op["afterSHA256"]
assert forward==s
reverse=s
for op in reversed(ops):
 assert sha(reverse.encode())==op["afterSHA256"]
 assert reverse.count(op["new"])==op["occurrences"],{"reverse":op["label"],"count":reverse.count(op["new"])}
 reverse=reverse.replace(op["new"],op["old"]);assert sha(reverse.encode())==op["beforeSHA256"]
assert reverse==base
after=[desc(p) for p in protected];assert before==after
# Static source-only checks; never imports/executes the reader or any original controller.
proof={
"schema":"pinkha-current-r18-strict-cold-success-reader-source-proposal/1",
"source":SOURCE,"executionAllowed":False,"nativeAcceptance":"NOT_RUN",
"originalSuccessAncestor":desc(BASE),"originalMultiClassDonor":desc(DONOR),
"originalSuccessPredicatesRemainExact":True,"originalThreeFunctions":{k:sha(v.encode()) for k,v in functions(base).items()},
"originalThreeFunctionBodiesByteExact":True,"allNonliteralChangesConfinedToExactImportedBlock":True,
"nonliteralImports":[{"donorPath":str(DONOR),"donorSHA256":sha(donor.encode()),"startByte":donorStart,"endByte":donorMiddle,"bytes":len(loop.encode()),"sha256":sha(loop.encode()),"body":loop},{"donorPath":str(DONOR),"donorSHA256":sha(donor.encode()),"startByte":donorMatcherStart,"endByte":donorMatcherEnd,"bytes":len(matcher.encode()),"sha256":sha(matcher.encode()),"body":matcher}],
"historicalFalseAnomalyPredicatesImported":False,"normalizationImported":False,
"expectedTests":{"classes":37,"methods":400,"sameFilter":method["nativeFilter"],"expectedMethods":method["expectedMethods"],"testFiles":testFiles,"allFixturesStillWholeAndOriginal":True},
"sourceInputs":406,"sourceBytes":5664790,"originalContracts":26,"packageInputs":327,"appGrammar":79,
"selectedFiles":101,"selectedNodes":102,"same32MiBSelected48MiBRaw49MiBGzip90SecondCeilings":True,
"binaryManifestMembersOriginalStrictFloor":4,"dependencyInputsOriginal":417,"pointerCountOriginal":16,
"nativeCommandLabelActuallyPreserved":"Original full PinkhaKit Core112","nativeControlDirectoryActuallyPreserved":"research-study-core112-cold-r1-control-inputs",
"actualBindingsRemainUnbound":["runnerSHA256","specSHA256","rootNativeGrantSHA256","controllerPIDandPGID","rawLogSHA256","sourceFreezeBytes","sourceFreezeSHA256"],
"actualReceiptHashMustBeCrossBoundByRootToReturnedFullOriginalReceipt":True,
"rawMatcherRejectsUnexpectedClassOrMethodRecordsViaOriginalMembershipGuard":True,
"skipBoundary":"All400 exact starts and passes plus exact400/zero-failure/zero-unexpected suite required. No skipped selected method can substitute for its required pass. No new skip-record parser introduced.",
"operations":ops,"completeForwardReconstructionExact":True,"completeInverseToOriginal21072BytesExact":True,
"intermediateAfterOnlyOriginalImportSHA256":sha(intermediate.encode()),"proposalBytes":len(s.encode()),"proposalSHA256":sha(s.encode()),
"publishedAndOriginalProtectedBefore":before,"publishedAndOriginalProtectedAfter":after,
"macCalls":0,"nativeCalls":0,"originalReaderExecuted":False
}
# Exact original Source406 binding mapping, independent of any new grant.
slotmap={
"schema":"pinkha-current-r18-minimal-original-source-native-binding-sequence/1",
"source":SOURCE,"sourceCount":406,"sourceBytes":5664790,"contracts":26,"methods":400,"classes":37,"grammar":79,
"sourceController":desc(Q/"source-stage/source-full-package-freeze-core400-r18-r1.py"),
"sourceBody":desc(Q/"source-stage/source-full-package-freeze-core400-r18-r1-body.py"),
"sourceLauncher":desc(Q/"source-stage/launch-source-full-package-freeze-core400-r18-r1.py"),
"sourceReader":desc(Q/"source-terminal/source-independent-read-core400-r18-r1.py"),
"sourceReaderLauncher":desc(Q/"source-terminal/launch-source-independent-read-core400-r18-r1.py"),
"sequence":[
"Root fresh one-use source grant; update only current peers and CFG.allocationSHA with independent inverse review",
"Bind resulting source controller hash and isolated BASE into the original source launcher; run only under Root",
"Require actual SOURCE_PREPARED and all owned children closed; exit0 alone also permits NO_DISPATCH and is not success",
"Bind the same eight actual fields in source independent reader and launcher, then resulting reader hash and isolated BASE",
"Root original terminal reader rehashes full406/26, parent433B pin and4 pointers, observes actual controller+children and checks2locks; no cached43/44 assumption",
"Bind actual source receipt/freeze/closure paths/bytes/hashes plus child/observation counts into Native SOURCE_STAGE_BINDINGS/spec",
"Only then Root binds new Native grant, spec, remote and outer hashes, original full2560/2048 materializer and original independent materialization closure"
],
"sourceGrantConsumption":"CFG.allocationSHA64hex literal; controller does not open a grant file. Root retains exact grant-body authority/custody.",
"eightSourceTerminalFields":["sourceReceiptSHA256","sourceReceiptBytes","sourceFreezeSHA256","sourceControllerPID","sourceControllerPGID","children","numericObservations","sourceStageGrantSHA256"],
"sourceTerminalFieldBoundary":"sourceStageGrantSHA256 is part of the full non-UNBOUND binding record; no invented direct grant-file read is claimed.",
"nativeSourceBindings":spec["actualSourceStage"],
"protected":{"parentHEAD":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","parentPinBytes":433,"parentPinSHA256":"43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189","priorPointerCount":4,"KitRevision":"fc4b0aca347e6ad9f9172231b3f06d0fba184fea","KitFiles":417,"rootProofSHA256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe","rootProofClosureSHA256":"317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a","source150":True,"outerWait180":True,"outerAlarm210":True,"sourceReader150":True,"receiptLosslessWire3MiB":True},
"grantsAndActualBindings":"UNBOUND","rootSoleBinderAndOperator":True,"macCalls":0,"nativeCalls":0
}
O.mkdir()
def write(name,b):
 p=O/name
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 return desc(p)
outputs=[
write("read-current-core400-r18-strict-success-proposal-r1.py",s.encode()),
write("WHOLE_ORIGINAL_STRICT_SUCCESS_READER_INVERSE_R18_R1.json",(json.dumps(proof,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()),
write("MINIMAL_ORIGINAL_SOURCE_NATIVE_BINDING_SEQUENCE_R18_R1.json",(json.dumps(slotmap,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode())
]
assert [desc(p) for p in protected]==before
receipt={"schema":"pinkha-current-r18-strict-success-source-author-actual/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ORIGINAL_SOURCE_PROPOSAL_ONLY_UNBOUND_NOT_RUN","source":SOURCE,"outputs":outputs,"operations":len(ops),"nonliteralImports":1,"originalFunctions":3,"completeForwardAndInverseExact":True,"all12OriginalAndPublishedControlsUnchanged":True,"macCalls":0,"nativeCalls":0,"readerExecuted":False}
rp=write("ACTUAL_STRICT_SUCCESS_PROPOSAL_AUTHOR_RECEIPT_R18_R1.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"receipt":rp,"outputs":outputs,"operations":len(ops),"functions":3,"source":SOURCE,"status":receipt["status"]}))
