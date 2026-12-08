# Preserve the physical log; normalize only the exact observed SwiftPM interleaving.
rawLogBytes=(evidence/"swift-test.log").read_bytes()
assert hashlib.sha256(rawLogBytes).hexdigest()==receipt["logSHA256"]
knownInterleavingWarning=b"warning: '--build-system native' has been deprecated and will be removed in a future release; please report an issue at https://github.com/swiftlang/swift-package-manager/issues if you are unable to adopt the default build system.\n"
knownInterleavingNeedle=b"Test Case"+knownInterleavingWarning
interleavingOffsets=[match.start() for match in re.finditer(re.escape(knownInterleavingNeedle),rawLogBytes)]
assert len(interleavingOffsets)<=1,"Only the one observed original SwiftPM warning interleaving is supported"
strictLogView=rawLogBytes
interleavingWitnesses=[]
for recordStart in reversed(interleavingOffsets):
 assert recordStart==0 or rawLogBytes[recordStart-1:recordStart]==b"\n","Interleaving must begin at a complete Test Case record boundary"
 warningStart=recordStart+len(b"Test Case")
 warningEnd=warningStart+len(knownInterleavingWarning)
 recordEnd=rawLogBytes.find(b"\n",warningEnd)
 assert recordEnd!=-1,"Interleaving requires a complete original terminated Test Case record"
 recordEnd+=1
 originalRecord=rawLogBytes[recordStart:recordEnd]
 derivedRecord=rawLogBytes[recordStart:warningStart]+rawLogBytes[warningEnd:recordEnd]
 match=re.fullmatch(rb"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' passed \([0-9]+(?:\.[0-9]+)? seconds\)\.\n",derivedRecord)
 assert match,"Only the exact complete original passed-record grammar may be reconstructed"
 method=".".join(value.decode("ascii") for value in match.groups())
 assert method in expectedNames,"The reconstructed record must name an exact original selected method"
 assert rawLogBytes[warningStart:warningEnd]==knownInterleavingWarning and len(knownInterleavingWarning)==231
 strictLogView=strictLogView[:warningStart]+strictLogView[warningEnd:]
 interleavingWitnesses.append({"recordStart":recordStart,"recordEnd":recordEnd,"warningStart":warningStart,"warningEnd":warningEnd,
  "insertedBytes":len(knownInterleavingWarning),"insertedSHA256":hashlib.sha256(knownInterleavingWarning).hexdigest(),
  "originalRecordSHA256":hashlib.sha256(originalRecord).hexdigest(),"derivedRecordSHA256":hashlib.sha256(derivedRecord).hexdigest(),"method":method})
receipt["originalStrictParserDerivedView"]={"rawBytes":len(rawLogBytes),"rawSHA256":hashlib.sha256(rawLogBytes).hexdigest(),
 "viewBytes":len(strictLogView),"viewSHA256":hashlib.sha256(strictLogView).hexdigest(),"normalizations":list(reversed(interleavingWitnesses)),
 "knownOriginalInsertedBytes":231,"knownOriginalInsertedSHA256":hashlib.sha256(knownInterleavingWarning).hexdigest(),
 "originalRawPreserved":True,"strictOriginalMethodCountersAndExitUnchanged":True,
 "boundary":"Only the exact retained SwiftPM warning plus LF between a complete Test Case prefix and its original passed suffix; no blanket stripping or relaxed method grammar"}
(evidence/"xctest-log-derived-view.json").write_text(json.dumps(receipt["originalStrictParserDerivedView"],sort_keys=True,indent=2)+"\n")
logText=strictLogView.decode("utf-8")
