import sys,json,pathlib,hashlib,re,datetime,subprocess
S=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/question-source-comparison-preclaim-r1/source-r1")
D=S.parent
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def metadata(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 return metadata(p)
def jput(p,v):return put(p,(json.dumps(v,ensure_ascii=False,indent=2)+"\n").encode())
packet=json.loads("".join(sys.argv[1:]))
assert not S.exists(), "new final source namespace only"
assert packet["task"]=="1221306830180930"
assert [len(e["operations"]) for e in packet["sourceFiles"]]==[2,10,23]
for entry in packet["sourceFiles"]:
 current=entry["original"]
 for i,op in enumerate(entry["operations"]):
  assert op["count"]==1 and current.count(op["before"])==1,(entry["path"],i,"forward")
  current=current.replace(op["before"],op["after"],1)
 assert current==entry["candidate"],entry["path"]
 for i,op in reversed(list(enumerate(entry["operations"]))):
  assert current.count(op["after"])==1,(entry["path"],i,"reverse")
  current=current.replace(op["after"],op["before"],1)
 assert current==entry["original"],entry["path"]
methods=re.findall(r"^\s*func (test\w+)\(",packet["fixture"]["content"],re.M)
assert len(methods)==len(set(methods))==10
assert len(packet["protected"])==21
for e in packet["protected"]:
 assert blob(e["content"].encode())==e["gitBlob"],e["path"]
 assert e["verifiedJoin"]==packet["join"],e["path"]
counts=[{"path":e["path"],"methods":re.findall(r"^\s*func (test\w+)\(",e["content"],re.M),"status":"NOT_RUN"} for e in packet["protected"] if "/Tests/" in e["path"]]
assert sorted(len(e["methods"]) for e in counts)==[7,10,10,10,10,11]
assert sum(len(e["methods"]) for e in counts)==58
core=packet["sourceFiles"][0];session=packet["sourceFiles"][1];view=packet["sourceFiles"][2]
regions=[]
def same_region(name,entry,start,end=None):
 old=entry["original"];a=old.index(start);z=old.index(end,a) if end else len(old)
 body=old[a:z];assert body and body in entry["candidate"],name
 regions.append({"name":name,"bytes":len(body.encode()),"sha256":sha(body.encode()),"unchanged":True})
same_region("originalCompleteQuestionInput",core,"    public struct Input:","    public enum Scope:")
same_region("originalEligibleRowIdentityPayloadAndScope",core,"    public enum Scope:","    /// The question generation")
same_region("originalCitationSelectionCarrier",core,"    /// The question generation","    public let input: Input")
same_region("originalProjectionEligibilityAndCompleteCitationWitness",core,"    public let input: Input","    /// Call on a fresh, authorized projection")
same_region("originalSingleSourceNavigationAndLoadLifetime",core,"    /// Call on a fresh, authorized projection")
same_region("originalComparisonLifecycleRetirement",session,"    func scopeDidChange()","@MainActor\nstruct PinkhaDocumentReferenceComparisonView")
same_region("originalDocumentChooserAndViewLifecycle",session,"                NavigationStack {","    private func filterTitle")
same_region("originalDocumentChooserDisplayAndActionHelpers",session,"    private func filterTitle")
same_region("originalQuestionReloadAndRetry",view,"    private func reloadSources()","    private func navigate(")
same_region("originalQuestionAccessAndNavigationRetirement",view,"    private func cancelSourceNavigation()")
assert "guard case .rows(let ordinals) = selected.target, ordinals.count == 2" in core["candidate"]
assert core["candidate"].count("try validateCitationSelection(expected.citationSelection, scope: scope)")==1
assert "let current = try validateComparisonSelection(expected, scope: scope)" in core["candidate"]
assert "let fresh = try await model.questionSources(for: selection.questionInput)" in view["candidate"]
assert "sourceComparisonID == operation" in view["candidate"]
assert 'Button(tr("סגירה", "Close")) { retireSourceCitations(); dismiss() }' in view["candidate"]
assert "private func retireSourceCitations(error: Error? = nil) {\n        retireSourceComparison()" in view["candidate"]
for token in ["sourceComparisonTask?.cancel()","sourceComparison?.retire()","sourceComparison === session",
              "session.didDismiss(id) { admitsSourceComparisonReader(session) }",
              "activeSources?.input == selection.questionInput","selectedSourceIDs == selectedIDs",
              ".onChange(of: question.id)",".onChange(of: study?.isCurrent)",".onChange(of: model.sourceSnapshotID)"]:
 assert token in view["candidate"],token
boundary=view["candidate"][view["candidate"].index("                    try model.validateQuestionSourcesInput(selection.questionInput)"):view["candidate"].index("                } catch {\n                    guard sourceComparisonID")]
assert not re.search(r"\bawait\b",boundary)
readerBoundary=session["candidate"][session["candidate"].index("                    let selection = try state.readerSelection"):session["candidate"].index("                } catch {\n                    guard operation == token else { return }\n                    state.retire()")]
assert not re.search(r"\bawait\b",readerBoundary)
assert "try model.openDocumentReferenceComparison(selection, scope: request.scope)" in readerBoundary
assert "let current = try await model.questionSources(for: questionSelection.questionInput)" in session["candidate"]
assert "return try current.validateComparisonSelection(questionSelection, scope: model.citationReviewScope())" in session["candidate"]
S.mkdir(exist_ok=False)
inputmeta=jput(S/"complete-original-source-and-join-inputs-r1.private.json",packet)
sources=[];chains=[];originals=[]
for e in packet["sourceFiles"]:
 oldmeta=put(S/"baseline"/e["path"],e["original"].encode())
 newmeta=put(S/"candidate"/e["path"],e["candidate"].encode())
 sources.append(newmeta|{"repositoryPath":e["path"],"mode":"100644"})
 originals.append(oldmeta|{"repositoryPath":e["path"],"fixedRef":packet["join"],"mode":"100644"})
 chains.append({"path":e["path"],"before":oldmeta,"after":newmeta,"operations":e["operations"],
                "fullForwardEqual":True,"fullReverseEqual":True})
fixturemeta=put(S/"candidate"/packet["fixture"]["path"],packet["fixture"]["content"].encode())
sources.append(fixturemeta|{"repositoryPath":packet["fixture"]["path"],"mode":"100644"})
protected=[]
for e in packet["protected"]:
 m=put(S/"protected"/e["path"],e["content"].encode())
 protected.append(m|{"repositoryPath":e["path"],"fixedRef":packet["join"],"provenanceRef":e["provenanceRef"]})
docs=S/"docs"
inverse={"schema":"question-linked-source-comparison-whole-inverse-r1","sourceBase":packet["join"],
 "chains":chains,"newFixture":sources[-1]|{"methods":methods},"protectedRegions":regions,
 "status":"SOURCE_ONLY","native":"NOT_RUN","app":"NOT_RUN"}
im=jput(docs/"complete-original-product-whole-inverse-r1.json",inverse)
own=metadata(D/"complete-positive-original-scope-accounting-r1.json")
closure=metadata(D/"complete-original-three-host-route-closure-r1.json")
local=metadata(D/"gcp-original-ownership-controller-and-transport-closure-r1.json")
ownership={"schema":"own-original-comparison-scope-summary-r1","task":packet["task"],
 "owner":{"agent":"agent-30674a23edc04dc3b3771c6d255c64dd","run":"chat-b7578f4c020e43849da5337f9fd906ab"},
 "positiveOriginalStories":["1221196454825677","1221196862253602","1221201625414255"],
 "sourcePaths":[x["repositoryPath"] for x in sources],
 "actualAudit":{"job":"job_2a7b36f64465","exit":0,"durationSeconds":56.96,"closedChildGroups":2415,
 "scopedPhysicalBodies":84,"rootsWithScopedBodies":67,"dirty":0,"mismatch":0,"unresolvedPhysicalScope":0,
 "gcpControllerAndThreeTransports":"Original PID/PGID observations are closed/absent",
 "readerSelfAbsence":"NOT_SEPARATELY_OBSERVED","native":False},
 "safeScopeSummary":own,"originalClosure":closure,"localClosure":local,
 "limits":"Original bounded discovery limits and unknown/bare/missing owners remain held. No ownership release inferred.",
 "privateOriginalReferences":[metadata(D/n) for n in ["complete-original-exact-scope-accounting-r1.private.json",
 "complete-current-claim-authority-r1.private.json","actual-positive-asana-claim-r1.private.json",
 "actual-source-claim-heartbeat-r1.private.json"]],
 "publication":"Private raw API, full foreign registry/lease/HB and ownership packets remain on GCP. This summary contains own scope and hashes only."}
om=jput(docs/"complete-original-own-scope-ownership-summary-r1.json",ownership)
fixtureCorrection={"schema":"working-fixture-contract-correction-r1","status":"UNPUBLISHED_DRAFT_SELF_REVIEW_NO_TEST_RUN",
 "correction":packet["draftFixtureCorrection"],
 "originalContract":next(x for x in protected if x["repositoryPath"].endswith("/TorahNoteSourceIdentity.swift")),
 "effect":"The new fixture expects no persisted installation generation, preserving the original generation-independent note identity. No original source or old fixture changed."}
fm=jput(docs/"working-fixture-contract-correction-r1.json",fixtureCorrection)
conservation={"schema":"question-source-comparison-source-conservation-r1","task":packet["task"],
 "productFiles":sources,"wholeInverse":im,"protectedFullBodies":protected,"protectedRegions":regions,
 "preservedFixtureFiles":[x|{"count":len(x["methods"])} for x in counts],"newFixtureMethods":methods,
 "focusedCoreMethods":68,"checks":{"wholeForwardAndReverse":[2,10,23],"protectedFullBodies":21,
 "originalComparisonCoreAndRendererUnchanged":True,"originalWorkspaceAndStudyProducerUnchanged":True,
 "originalDocumentComparisonChooserRetained":True,"eligibleOriginalOccurrencesAndOrder":True,
 "fullQuestionAndQuestionGeneration":True,"fullSourceGenerationOrderedHiddenWitness":True,
 "sourceEditionRoleAndOriginalGenerationIndependentNoteIdentity":True,
 "actualDismissalThenOriginalQuestionRereadAndOneUseReader":True,
 "ownedCancellationAndReplacementFences":True,"noAwaitAfterFinalValidation":True,
 "original58TestsUnchanged":True,"new10GenuineOriginalTypeMethods":True},
 "execution":{"swift":"NOT_RUN","core68":"NOT_RUN","app":"NOT_RUN","mountedRTL":"NOT_RUN","device":"NOT_RUN","performance":"NOT_MEASURED"},
 "rootCore112":"Existing frozen 8f9 acceptance inputs and Root control branches remain unchanged; this feature is a new isolated continuation."}
cm=jput(docs/"complete-original-source-conservation-r1.json",conservation)
jm=jput(docs/"complete-normal-original-comparison-join-r1.json",{
 "schema":"normal-original-product-join-r1","commit":packet["join"],"tree":packet["joinTree"],
 "parents":packet["joinParents"],"compareFromPrimary":packet["normalJoinScope"],
 "fullReadback":"All three consumed comparison bodies, both current question preimages and all 21 protected bodies were fetched completely from the fixed join and matched before source finalization.",
 "changedFromPrimaryOnly":["Anytype/Sources/Pinkha/Authoring/Research/PinkhaDocumentReferenceComparisonView.swift",
 "Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaDocumentReferenceComparison.swift",
 "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonSelectionTests.swift"],
 "purpose":"Preserve corrected question selection bfc0 and consume the already-reviewed f73 comparison mechanism without a replacement producer."})
entry={"schema":"question-source-comparison-source-review-entry-r1","task":packet["task"],
 "parent":"1219878944126260","relatedIdea":"1219882510891343","branch":packet["branch"],
 "status":"SOURCE_IMPLEMENTED_PENDING_INDEPENDENT_REVIEW_AND_ORIGINAL_ACCEPTANCE",
 "normalJoin":jm,"originals":originals,"current":sources,"protected":protected,"inverse":im,
 "conservation":cm,"ownershipSummary":om,"workingFixtureCorrection":fm,
 "feature":["Select exactly two eligible original question-linked occurrences.",
 "Open the existing two-pane comparison after a full authorized question/source reread.",
 "Retain original occurrence order and complete provenance even for repeated canonical references.",
 "After actual comparison dismissal, reread and revalidate the original question and complete source witness before the original once-only reader route.",
 "Retire pending preparation and reader work on close, replacement, access, generation and competing operation changes."],
 "acceptance":{"oldQuestionSources":7,"oldQuestionSelection":10,"oldCitation":20,
 "oldDocumentComparison":21,"oldTotal":58,"newGenuine":10,"focusedTotal":68,
 "swift":"NOT_RUN","core":"NOT_RUN","app":"NOT_RUN","mountedRTL":"NOT_RUN","device":"NOT_RUN","performance":"NOT_MEASURED"},
 "reviewFocus":["Complete Core eligibility, original raw occurrence identity and exact two selection.",
 "Full question, both generations, hidden record order, unknown/shadow fields and exact Date bits.",
 "Original Comparison Presentation/Pair/Session and exact original renderer selections.",
 "Question-bound original Session reader route after matching actual dismissal, cancellation and presenter identity.",
 "Unchanged ordinary document chooser and all prior Copy/Study/removal/navigation contracts.",
 "All ten genuine original-type fixtures and 58 byte-identical old methods."],
 "privateInput":inputmeta,"publicSafe":True,"executionAuthority":"NONE"}
em=jput(docs/"source-review-entry-r1.json",entry)
readme="""# Compare linked question sources

Question review now lets the reader select exactly two linked source occurrences and open them in the existing two-pane source comparison. Document, block and semantic-passage links keep their original eligibility, location, edition, quote role and stored provenance. The pair follows the original record order rather than tap order; equal references at different storage targets remain distinct occurrences.

The Core adapter reuses the existing citation occurrence selection and complete witness, then admits the pair through the original DocumentReferenceComparison.Presentation. Every original record remains bound, including hidden, unrelated, malformed, other-kind and unknown-field records. The full question, question generation, source generation, raw scope identity and record order must still match.

QuestionReview uses its existing selection controls for copy or comparison. Preparation uses the original authorized question-source read, then checks the current presenter, operation token, selection and both original generations before installing the original ComparisonSession. The existing comparison renderer, pane loading, Find, differences, alignment and edition checks remain unchanged.

The existing Session gains an explicit question-bound initializer and read branch. Its ordinary document chooser stays intact. A selected reader route survives only the matching real comparison-sheet dismissal. It then rereads through the original question-source API, revalidates the complete question and hidden source witness, checks the current presenter, consumes the original once-only reader request and synchronously calls the original Workspace navigation API. No provider, repository, capture, formatter, renderer or replacement navigation mechanism is added.

Closing the question retires comparison synchronously before dismissal. Cancellation, question/source generation changes, access loss, loading, saving, retirement and replacement reject late work. Copy, navigation, removal and Study actions are blocked during active comparison preparation or handoff. The standalone removal behavior and accepted Study continuation remain in their original owners.

## Original lineage and verification

The isolated branch starts with normal join c1bede951fbec2242350fef895c8dd2d8dafcc10: corrected question selection bfc0d0213efb032105d0138109daff787e969f0b plus the three original comparison bodies from f73c80d2e68fc199edc3a1ad40e9240c2cf98b6b. The feature changes exactly three original consumer files and adds one fixture. Root's frozen 8f9/Core112 inputs and controls remain unchanged.

Complete forward and reverse reconstruction verifies 2 Core, 10 existing ComparisonSession/View and 23 QuestionReview changes. Twenty-one complete protected bodies are retained, including WorkspaceModel/View, Study Core/View, comparison Core, renderer, citation/identity contracts and all six old fixture files. Fifty-eight existing methods are unchanged. Ten new genuine original-type methods cover exact pair eligibility and occurrence order, edition/provenance, hidden records and signed Date bits, both generations, raw Unicode and collisions, real dismissal/once-only handoff, suspended-read retirement/replacement, cancellation and a 512-record mixed input. No timing result is claimed.

A working fixture expectation was corrected before publication after reading the original TorahNoteSourceIdentity contract: persisted source identity intentionally has no installation generation. The correction is retained separately and does not modify the original identity mechanism.

Swift, Core68, App typecheck, mounted UI/RTL, provider/device and performance acceptance remain NOT_RUN or NOT_MEASURED. No Mac, Swift or Native test was executed by this source preparation. The complete review entry contains original/current file hashes and whole inverses for the independent reviewer.

The original three-host ownership audit is closed, with all 2,415 child groups and original controller/transports accounted for. Private fleet, registry, heartbeat, task and full ownership packets remain on GCP. Public evidence contains own source and explicit private-original hash references only.
"""
rm=put(docs/"README.md",readme.encode())
checker=pathlib.Path(__file__).read_bytes()
checkmeta=put(S/"verify-and-seal-complete-original-source-r1.py",checker)
result={"schema":"question-comparison-source-finalization-result-r1",
 "createdUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "productFiles":sources,"originals":originals,"docs":[im,om,fm,cm,jm,em,rm],"checker":checkmeta,
 "wholeOperations":[2,10,23],"protectedBodies":21,"newMethods":10,"focusedMethods":68,
 "native":"NOT_RUN","app":"NOT_RUN"}
resultmeta=jput(S/"complete-source-finalization-result-r1.json",result)
print(json.dumps({"result":resultmeta,**result},ensure_ascii=False))
