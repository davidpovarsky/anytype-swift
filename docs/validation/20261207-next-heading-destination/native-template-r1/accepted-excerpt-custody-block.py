# The newest accepted ExcerptFind phase is the ONLY current live-cache witness.
acceptedExcerptRoot=root.parent/"excerpt-find-native"
acceptedExcerptPhase=acceptedExcerptRoot/"mac1-excerpt-find-r1-warm"
acceptedExcerptReceiptPath=acceptedExcerptPhase/"receipt.json"
acceptedExcerptReceiptRaw=acceptedExcerptReceiptPath.read_bytes()
assert hashlib.sha256(acceptedExcerptReceiptRaw).hexdigest()=="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
acceptedExcerptReceipt=json.loads(acceptedExcerptReceiptRaw)
assert acceptedExcerptReceipt["source"]=="307b962d3c1e3dcd0543b8fdbd61b6147735f366"
assert acceptedExcerptReceipt["nativeAcceptance"] and acceptedExcerptReceipt["exitCode"]==0
assert acceptedExcerptReceipt["sourceCount"]==298 and acceptedExcerptReceipt["dependencyCount"]==417
assert acceptedExcerptReceipt["inputsUnchanged"] and acceptedExcerptReceipt["dependencyUnchanged"] and acceptedExcerptReceipt["configurationUnchanged"]
assert acceptedExcerptReceipt["nativeProcessClosureVerified"] and not acceptedExcerptReceipt["ownNativeAfter"]
assert acceptedExcerptReceipt["managedLeaseClosure"]["verified"] and len(acceptedExcerptReceipt["managedLeaseClosure"]["children"])==3
assert all(row["verified"] for row in acceptedExcerptReceipt["managedLeaseClosure"]["children"])
assert len(acceptedExcerptReceipt["appGrammar"])==2 and all(row["exitCode"]==0 and row["closureVerified"] for row in acceptedExcerptReceipt["appGrammar"])
acceptedExcerptInputPath=acceptedExcerptRoot/"excerpt-find-307b962-evidence-r1-metadata/verification-inputs.json"
acceptedExcerptInputRaw=acceptedExcerptInputPath.read_bytes()
assert hashlib.sha256(acceptedExcerptInputRaw).hexdigest()=="01e1399617f94cf65975618b3f54986225e3f41e390fe337d4f466d481121fa0"
acceptedExcerptInput=json.loads(acceptedExcerptInputRaw)
assert acceptedExcerptInput["schema"]=="pinkha-excerpt-find-root-verification-inputs/1"
assert acceptedExcerptInput["nativeSource"]==acceptedExcerptReceipt["source"]
assert len(acceptedExcerptInput["native"]["expectedMethods"])==10
assert collections.Counter(acceptedExcerptReceipt["startedMethods"])==collections.Counter(acceptedExcerptReceipt["passedMethods"])==collections.Counter(acceptedExcerptInput["native"]["expectedMethods"])
assert [row["path"] for row in acceptedExcerptReceipt["appGrammar"]]==[row["path"] for row in acceptedExcerptInput["native"]["AppGrammar"]]
acceptedExcerptPacket=acceptedExcerptRoot/"excerpt-find-307b962-evidence-r1.tar.gz"
assert acceptedExcerptPacket.stat().st_size==101232813 and hashlib.sha256(acceptedExcerptPacket.read_bytes()).hexdigest()=="6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"
acceptedExcerptRootProofPath=pathlib.Path(EXCERPT_ROOT_PROOF["path"])
acceptedExcerptRootProofRaw=acceptedExcerptRootProofPath.read_bytes()
assert len(acceptedExcerptRootProofRaw)==EXCERPT_ROOT_PROOF["bytes"] and hashlib.sha256(acceptedExcerptRootProofRaw).hexdigest()==EXCERPT_ROOT_PROOF["sha256"]
acceptedExcerptRootProof=json.loads(acceptedExcerptRootProofRaw)
assert acceptedExcerptRootProof["schema"]=="pinkha-root-excerpt-find-complete-verification/1" and acceptedExcerptRootProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY"
assert acceptedExcerptRootProof["source"]==acceptedExcerptReceipt["source"] and acceptedExcerptRootProof["actualNativePassed"]==10 and acceptedExcerptRootProof["actualNativeFailed"]==0
assert acceptedExcerptRootProof["sourceGitBindings"]==298 and acceptedExcerptRootProof["originalKitGitBindings"]==417 and acceptedExcerptRootProof["originalContractGitBindings"]==6 and acceptedExcerptRootProof["binaryFiles"]==38
assert acceptedExcerptRootProof["allEntriesIncludingNested"]==5878 and acceptedExcerptRootProof["allRegularEntriesIncludingNested"]==5866 and acceptedExcerptRootProof["literalSymlinkEntries"]==12 and acceptedExcerptRootProof["frozenGCPRegularFiles"]==230 and not acceptedExcerptRootProof["nativeReplay"] and not acceptedExcerptRootProof["cacheMutation"]
assert len(acceptedExcerptRootProof["actualAppGrammarOnly"])==2 and acceptedExcerptRootProof["fullAppTypecheckRuntimeDevice"]=="NOT_RUN"
acceptedExcerptRootClosurePath=acceptedExcerptRoot/"root-complete-verification-r1-independent-closure.json"
acceptedExcerptRootClosureRaw=acceptedExcerptRootClosurePath.read_bytes()
assert len(acceptedExcerptRootClosureRaw)==6771 and hashlib.sha256(acceptedExcerptRootClosureRaw).hexdigest()=="317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"
acceptedExcerptRootClosure=json.loads(acceptedExcerptRootClosureRaw)
assert acceptedExcerptRootClosure["schema"]=="pinkha-root-excerpt-find-complete-independent-closure/1" and acceptedExcerptRootClosure["status"]=="ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT"
assert acceptedExcerptRootClosure["rootProof"]==EXCERPT_ROOT_PROOF and acceptedExcerptRootClosure["rootProofUnchanged"]
assert acceptedExcerptRootClosure["closedGitChildren"]==24 and len(acceptedExcerptRootProof["ownGitRetired"])==24 and not acceptedExcerptRootProof["ownGitActive"]
assert acceptedExcerptRootClosure["allCurrentNumericIdentitiesAbsent"] and len(acceptedExcerptRootClosure["currentNumericObservations"])==25
assert all(row["pidProbe"]==row["groupProbe"]=="ESRCH" and not row["numericGroup"] and row["observationOnly"] and row["signalAuthority"] is False for row in acceptedExcerptRootClosure["currentNumericObservations"])
assert len(acceptedExcerptRootClosure["locks"])==3 and all(row["exclusiveProbe"]=="FREE" for row in acceptedExcerptRootClosure["locks"])
assert not acceptedExcerptRootClosure["nativeReplay"] and not acceptedExcerptRootClosure["cacheMutation"] and not acceptedExcerptRootClosure["sourceMutation"]
(evidence/"prior-excerpt-find10-root-independent-closure.json").write_bytes(acceptedExcerptRootClosureRaw)

acceptedExcerptManifestPath=acceptedExcerptPhase/"binary-manifest.json"
acceptedExcerptManifestRaw=acceptedExcerptManifestPath.read_bytes()
assert hashlib.sha256(acceptedExcerptManifestRaw).hexdigest()=="9b7d0512409aef415778f58492c237528994bcf556ff0609060afd0b881f20eb"
acceptedExcerptManifest=json.loads(acceptedExcerptManifestRaw);assert len(acceptedExcerptManifest)==38
for acceptedBundle in [acceptedExcerptPhase/"PinkhaKitTests.xctest",cache/"out/Products/Debug/PinkhaKitTests.xctest"]:
 assert {str(p.relative_to(acceptedBundle)) for p in acceptedBundle.rglob("*") if p.is_file() or p.is_symlink()}==set(acceptedExcerptManifest)
 for name,value in acceptedExcerptManifest.items():
  p=acceptedBundle/name
  if "sha256" in value:
   assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink(),("accepted Study regular member type",str(p))
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert p.is_symlink() and os.readlink(p)==value["symlink"]
acceptedExcerptClosurePath=acceptedExcerptPhase/"independent-readback-r1/receipt.json"
assert hashlib.sha256(acceptedExcerptClosurePath.read_bytes()).hexdigest()=="a9f881b1509c2c47001d0d1a1befc70727d4bfabfed2f88ce71aabd57109f54e"
acceptedExcerptClosure=json.loads(acceptedExcerptClosurePath.read_bytes())
assert acceptedExcerptClosure["finitePhaseClosed"] and acceptedExcerptClosure["allCurrentNumericObservationsAbsent"] and acceptedExcerptClosure["sealedAndLiveBinaryFiles"]==38
assert acceptedExcerptClosure["source"]==acceptedExcerptReceipt["source"] and acceptedExcerptClosure["sourceCount"]==298 and acceptedExcerptClosure["dependencyCount"]==417
assert acceptedExcerptClosure["originalContractCount"]==6 and acceptedExcerptClosure["oldPointerGuardCount"]==12
assert len(acceptedExcerptClosure["currentNumericObservations"])==4 and all(row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] for row in acceptedExcerptClosure["currentNumericObservations"])
assert len(acceptedExcerptClosure["locks"])==3 and all(row["free"] for row in acceptedExcerptClosure["locks"])
acceptedExcerptSealClosurePath=acceptedExcerptRoot/"success-seal-r1-independent-closure.json"
assert hashlib.sha256(acceptedExcerptSealClosurePath.read_bytes()).hexdigest()=="891f9ad2047e9c5481fd13463983210b04f5515e4840ed94822e115fe315f71f"
acceptedExcerptSealClosure=json.loads(acceptedExcerptSealClosurePath.read_bytes())
assert acceptedExcerptSealClosure["sealerFinitePhaseClosed"] and acceptedExcerptSealClosure["allCurrentNumericObservationsAbsent"]
assert acceptedExcerptSealClosure["nativeSource"]==acceptedExcerptReceipt["source"] and acceptedExcerptSealClosure["sourceInputs"]==298 and acceptedExcerptSealClosure["dependencyInputs"]==417 and acceptedExcerptSealClosure["supplementalInputs"]==6
assert len(acceptedExcerptSealClosure["currentNumericObservations"])==8 and all(row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] for row in acceptedExcerptSealClosure["currentNumericObservations"])
assert len(acceptedExcerptSealClosure["metadataFixtureSymlinks"])==4 and all(row["mode"]==0o777 and row["originalModePreserved"] for row in acceptedExcerptSealClosure["metadataFixtureSymlinks"])
assert len(acceptedExcerptRootProof["frozenGCPLiteralLinks"])==4
assert acceptedExcerptSealClosure["custodyLeaseState"]=="finished" and acceptedExcerptSealClosure["custodyLeaseClosureState"]=="verified"
assert acceptedExcerptSealClosure["packet"]["sha256"]=="6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"
assert acceptedExcerptSealClosure["packet"]["members"]==1100 and acceptedExcerptSealClosure["packet"]["indexedFiles"]==1099
for name,binding in [
 ("managed-finished-lease",acceptedExcerptClosure["managedLease"]),
 ("custody-finished-lease",acceptedExcerptSealClosure["custodyLease"]),
 ("log",acceptedExcerptClosure["log"]),
 ("sealer-receipt",acceptedExcerptSealClosure["sealerReceipt"])]:
 p=pathlib.Path(binding["path"]);raw=p.read_bytes()
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
 if name.endswith("finished-lease"):
  value=json.loads(raw);assert value["state"]=="finished" and value["closure_state"]=="verified"
 (evidence/("prior-excerpt-find10-"+name+".json")).write_bytes(raw)
for name,p in [("receipt",acceptedExcerptReceiptPath),("binary-manifest",acceptedExcerptManifestPath),("independent-closure",acceptedExcerptClosurePath),("sealer-independent-closure",acceptedExcerptSealClosurePath),("root-proof",acceptedExcerptRootProofPath),("input-map",acceptedExcerptInputPath)]:
 (evidence/("prior-excerpt-find10-"+name+".json")).write_bytes(p.read_bytes())
acceptedExcerptSource=root.parent/"excerpt-find"
acceptedExcerptPointerPaths=[acceptedExcerptSource/"Modules/PinkhaKit/Package.swift",acceptedExcerptSource/"Modules/PinkhaKit/Package.resolved",acceptedExcerptSource/".swiftpm/configuration/mirrors.json",acceptedExcerptSource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
acceptedExcerptPointersBefore={}
for p in acceptedExcerptPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  acceptedExcerptPointersBefore[str(p)]=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  acceptedExcerptPointersBefore[str(p)]={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
assert acceptedExcerptPointersBefore=={
 str(acceptedExcerptPointerPaths[0]):{"bytes":1374,"sha256":"66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123"},
 str(acceptedExcerptPointerPaths[1]):{"bytes":380,"sha256":"d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e"},
 str(acceptedExcerptPointerPaths[2]):None,str(acceptedExcerptPointerPaths[3]):None}
(evidence/"prior-excerpt-find10-pointers-before.json").write_text(json.dumps(acceptedExcerptPointersBefore,indent=2,sort_keys=True))

