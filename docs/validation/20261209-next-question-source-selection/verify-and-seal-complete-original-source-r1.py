import sys,json,pathlib,hashlib,re,datetime,subprocess
S=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/question-source-selection-preclaim-r1/source-r1")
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
payloadmeta=jput(S/"source-finalization-inputs-r1.private.json",packet)
original=json.loads((S/"complete-original-source-and-join-inputs-r1.json").read_text())
assert len(original["sourceFiles"])==2
docs=S/"docs";docs.mkdir(exist_ok=True)
sources=[]
chains=[]
for entry in original["sourceFiles"]:
 path=entry["path"]; old=entry["original"]; new=entry["candidate"];ops=entry["operations"]
 assert (S/"baseline"/path).read_bytes()==old.encode()
 assert (S/"candidate"/path).read_bytes()==new.encode()
 current=old
 for i,op in enumerate(ops):
  assert current.count(op["before"])==1,(path,i,"forward")
  current=current.replace(op["before"],op["after"],1)
 assert current==new
 for i,op in reversed(list(enumerate(ops))):
  assert current.count(op["after"])==1,(path,i,"reverse")
  current=current.replace(op["after"],op["before"],1)
 assert current==old
 chains.append({"path":path,"before":metadata(S/"baseline"/path),"after":metadata(S/"candidate"/path),
                "operations":ops,"fullForwardEqual":True,"fullReverseEqual":True})
 sources.append(metadata(S/"candidate"/path)|{"repositoryPath":path,"mode":"100644"})
assert [len(x["operations"]) for x in chains]==[3,21]
fixture=packet["fixture"]
fp=S/"candidate"/fixture["path"]
assert fp.read_bytes()==fixture["content"].encode()
methods=re.findall(r"^\s*func (test\w+)\(",fixture["content"],re.M)
assert len(methods)==10 and len(set(methods))==10
sources.append(metadata(fp)|{"repositoryPath":fixture["path"],"mode":"100644"})
protected=[]
for e in original["protected"]+packet["additionalContracts"]:
 p=S/"protected"/e["path"];b=e["content"].encode()
 if p.exists():assert p.read_bytes()==b
 else:put(p,b)
 assert blob(b)==e["gitBlob"],e["path"]
 protected.append(metadata(p)|{"repositoryPath":e["path"],"fixedRef":e["ref"]})
assert len(protected)==14
coreOld=original["sourceFiles"][0]["original"];coreNew=original["sourceFiles"][0]["candidate"]
regions=[]
for name,start,end in [
 ("originalQuestionInput","    public struct Input:","    public enum Scope:"),
 ("originalRowIdentityAndPayload","    public enum Scope:","    public let input: Input"),
 ("originalNavigationAndLoadLifetime","    /// Call on a fresh, authorized projection before navigation.",None)]:
 a=coreOld.index(start); z=len(coreOld) if end is None else coreOld.index(end,a)
 body=coreOld[a:z]
 assert body in coreNew,name
 regions.append({"name":name,"bytes":len(body.encode()),"sha256":sha(body.encode()),"unchanged":True})
view=original["sourceFiles"][1]["candidate"]
assert "try await model.questionSources(for: selection.questionInput)" in view
assert "try model.validateQuestionSourcesInput(selection.questionInput)" in view
boundary=view[view.index("                    let current = try fresh.validateCitationSelection"):view.index("                    _ = sourceCitations.completeCopy(request)")]
assert not re.search(r"(?m)^\s*(?:try\s+)?await\b",boundary)
assert "try model.copyCitationText(text, scope: request.scope)" in boundary
assert len(re.findall(r"model\.copyCitationText\(",view))==1
for token in ["sourceCopyID == operation","sourceNavigationID == nil","!removal.isInFlight",
              "activeSources?.input == selection.questionInput","sourceCitationInput = nil",
              ".onChange(of: model.sourceSnapshotID)","sourceCopyTask?.cancel()"]:
 assert token in view,token
counts=[]
for e in original["protected"]:
 if "/Tests/" in e["path"]:
  names=re.findall(r"^\s*func (test\w+)\(",e["content"],re.M)
  counts.append({"path":e["path"],"methods":names,"count":len(names),"status":"NOT_RUN"})
assert sorted(x["count"] for x in counts)==[7,10,10]
inverse={"schema":"question-linked-source-selection-whole-inverse-r1","sourceBase":original["join"],
 "chains":chains,"newFixture":sources[-1]|{"methods":methods},"protectedRegions":regions,
 "status":"SOURCE_ONLY","native":"NOT_RUN","app":"NOT_RUN"}
im=jput(docs/"complete-original-product-whole-inverse-r1.json",inverse)
raws=[]
for name in ["complete-original-exact-scope-accounting-r1.private.json","three-host-ownership-execution-r1.json",
             "complete-original-three-host-route-closure-r1.json","gcp-original-ownership-controller-and-transport-closure-r1.json",
             "complete-fresh-pre-invocation-intake-r1.private.json",
             "original-ownership-author-r1-failure-and-reconciliation-r1.private.json",
             "actual-source-claim-heartbeat-r1.private.json","actual-source-claim-heartbeat-r2.private.json"]:
 raws.append(metadata(D/name))
c=packet["classification"]
assert [x["host"] for x in c]==["gcp","mac1","mac2"]
assert [x["unknownRows"] for x in c]==[167,111,166]
assert all(not x["unknownPhysical"] and not x["indexPhysicalMismatch"] and not x["fixtureSeen"] for x in c)
ownership={"schema":"own-scope-ownership-public-summary-r1","task":"1221305984023945",
 "owner":{"agent":"agent-30674a23edc04dc3b3771c6d255c64dd","run":"chat-b7578f4c020e43849da5337f9fd906ab"},
 "positiveOriginal":{"commit":"b46a9f84e6679d603b5031d4aa4860907bcc0aec",
   "delivery":"docs/verification/pinkha-question-linked-sources-20261206.md","claimStory":"1221196454825677","handoffStory":"1221196862253602"},
 "audit":{"job":"job_ef28586a2a1d","exit":0,"durationSeconds":52.51,"closedChildGroups":2407,
   "gcpControllerAndThreeTransports":"PID and PGID absent in original retained closure",
   "postExitMacReaderSelfAbsence":"NOT_SEPARATELY_OBSERVED","native":False,"mutation":False},
 "classification":{"hosts":c,"boundedUnknownRows":444,"dirtyExactScopeRows":0,"newFixtureSeen":False,
   "unknownScopePhysicalRows":0,"indexPhysicalMismatches":0,
   "qualification":"The initial terminal summary counted every ownership marker broadly. These explicit categories preserve UNKNOWN_TREE/UNKNOWN_REVISION/read errors separately from BARE and OBSERVED_ONLY_NOT_A_RELEASE; no historical raw report is changed.",
   "discoveryLimits":"Original finite depth/node limits and truncation remain. This is an exact-scope continuation with positive original ownership, not a global ownership release."},
 "privateOriginalReferences":raws,
 "privateClassification":"Full fleet/raw registry, leases, task notes, heartbeat and discovery packets are not published."}
om=jput(docs/"complete-original-own-scope-ownership-summary-r1.json",ownership)
conservation={"schema":"question-source-selection-conservation-r1","task":"1221305984023945",
 "productFiles":sources,"wholeInverse":im,"protectedFullBodies":protected,"protectedCoreRegions":regions,
 "preservedFixtureFiles":counts,"newFixtureMethods":methods,"focusedCoreMethods":37,
 "checks":{"wholeForwardAndReverse":[3,21],"protectedFullBodies":14,"originalCopyAPIUnchanged":True,
 "originalQuestionReadAndBeforeAfterValidationUnchanged":True,"noAwaitBetweenFinalValidationAndClipboard":True,
 "currentQuestionGenerationAndWholeQuestion":True,"currentSourceGenerationAndFullOrderedWitness":True,
 "allUnknownMetadataAndDateBitsReuseOriginalWitness":True,"originalOccurrencesAndOrder":True,
 "realOriginalFixtureTypes":True,"originalTestsUnchanged":True},
 "execution":{"swift":"NOT_RUN","core37":"NOT_RUN","app":"NOT_RUN","mountedRTL":"NOT_RUN",
 "clipboardDevice":"NOT_RUN","performance":"NOT_MEASURED"},
 "rootCore112":"All existing Root frozen acceptance inputs and controls remain untouched; this is a new isolated original consumer continuation."}
cm=jput(docs/"complete-original-source-conservation-r1.json",conservation)
entry={"schema":"question-source-selection-source-review-entry-r1","task":"1221305984023945",
 "parent":"1219878944126260","branch":original["branch"],"status":"SOURCE_IMPLEMENTED_PENDING_INDEPENDENT_REVIEW_AND_ACCEPTANCE",
 "normalJoin":{"commit":original["join"],"tree":"a095011ae6f16178d367f2a05323be620f2660c2",
 "parents":["8f9a623294a98d8f1779e1c0ba721e0eebd84651","4b285c6ab6f81fa56d498a0883a976d8c68930e9"],
 "changedFromPrimary":["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchCitationReview.swift",
 "Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchCitationReviewView.swift",
 "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationSelectionTests.swift"],
 "purpose":"Consume the existing reviewed citation occurrence-set copy path without reimplementing formatter, clipboard or provider."},
 "originals":[{"repositoryPath":x["path"],"fixedRef":"8f9a623294a98d8f1779e1c0ba721e0eebd84651",**metadata(S/"baseline"/x["path"])} for x in original["sourceFiles"]],
 "current":sources,"protected":protected,"inverse":im,"conservation":cm,"ownershipSummary":om,
 "feature":["Choose the question-linked document/block/semantic source rows.",
 "Copy only the selection in original occurrence order using all three existing reference formats.",
 "Use the original authorized question/source reread and original synchronous clipboard after full current validation.",
 "Retire pending copy on presentation, access, generation or operation changes."],
 "acceptance":{"oldQuestionSource":7,"oldCitation":20,"newGenuine":10,"focusedTotal":37,
 "core":"NOT_RUN","swift":"NOT_RUN","app":"NOT_RUN","clipboard":"NOT_RUN","mountedRTL":"NOT_RUN","device":"NOT_RUN"},
 "reviewFocus":["Complete QuestionSources eligibility and original raw scope/target identity.",
 "Original citation review UUID, style/locale, selected ordinals and full hidden witness.",
 "Actual Workspace question read before/after guards and synchronous copy authority.",
 "App cancellation after await, selection reset and mutual exclusion with navigation/removal/study writes.",
 "All ten real-type fixtures and original twenty-seven unchanged tests."],
 "privateInput":payloadmeta,"publicSafe":True}
em=jput(docs/"source-review-entry-r1.json",entry)
readme="""# Question-linked source selection and copy

The question review already opened its linked sources but could not copy a chosen set of their references. This original consumer continuation adds row selection, select all, clear, selected counts and copy in the existing localized, canonical and qualified formats. It keeps the displayed question and resolution, original document/block/semantic source locations, edition/quote details, coverage and navigation.

The Core bridge retains every original record, including unselected, unrelated and unavailable records. Selection maps only eligible question rows to the original citation occurrence ordinals. It binds the original complete question and question generation, the current source generation and the entire ordered citation witness. Distinct storage targets with equal references remain distinct. Original raw Unicode identity, collisions, unknown and shadow metadata and Date bits are preserved by the existing original policies.

The App consumes the existing CitationReview presentation and Workspace methods. Copy rereads through the original authorized question-source route, validates the question before and after the original record read, rechecks current question and source identities, then calls the original synchronous clipboard without an intervening await. A presentation UUID and operation UUID retire late work. Access, generation, loading, saving, locale/style changes and disappearance cancel or invalidate pending copy. Navigation, removal and Study operations cannot run in parallel with an active copy.

The normal two-parent integration dfa7e176109f4711636014e80719dd019902f658 preserves the current 8f9 Research/Topic lineage and consumes the accepted 4b285 CitationSelection implementation. The product change is exactly QuestionSources, QuestionReviewView and one new fixture. Workspace, provider, formatter, clipboard, repository, SDK, Study producer and Root's frozen Core112 controls are unchanged.

## Verification and limits

Full forward and reverse reconstruction verifies the three Core and twenty-one View changes. Fourteen complete protected files are retained and hashed. Seven original QuestionSources tests and twenty original Citation tests remain byte-exact. Ten new genuine tests cover eligibility, occurrence order, raw Unicode, full hidden witnesses, edition/role, both generations, all original styles/locales, delayed-read retirement, cancellation/one-use completion and a 512-record selection. The focused set is 37 methods.

Swift, Core37, App typecheck, mounted RTL, clipboard/device and performance acceptance are NOT_RUN. No Native invocation or test acceptance is claimed. The next reviewer receives the full original/current bodies and the exact whole inverse in source-review-entry-r1.json.

The bounded three-host ownership read is closed. Its safe scope summary distinguishes actual unknown rows from bare/observed-only markers; every historical unknown and dirty-owner hold remains. Complete raw discovery, foreign fleet metadata, heartbeat and task packets remain private on GCP. Public files contain own source and explicit private-original path/hash references only.
"""
rm=put(docs/"README.md",readme.encode())
checker=pathlib.Path(__file__).read_bytes()
checkmeta=put(S/"verify-and-seal-complete-original-source-r1.py",checker)
result={"schema":"source-finalization-result-r1","createdUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "productFiles":sources,"docs":[im,om,cm,em,rm],"checker":checkmeta,
 "wholeOperations":[3,21],"protectedBodies":len(protected),"newMethods":len(methods),"focusedMethods":37,"native":"NOT_RUN"}
resultmeta=jput(S/"complete-source-finalization-result-r1.json",result)
print(json.dumps({"result":resultmeta,**result},ensure_ascii=False))
