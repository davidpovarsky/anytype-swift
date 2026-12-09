#!/usr/bin/env python3
"""Independent GCP source review. Does not execute Swift, producer checks, or Mac commands."""
import hashlib, json, os, pathlib, re, stat, datetime

E = pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-cross-space-types-original-source-peer-r1")
S = pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-cross-space-types-lifecycle-preclaim-r1/source-r1")
INPUT = E / "complete-independent-fixed-git-and-comparison-inputs-r1.private.json"
INPUT_SHA = "eff52766439f9528345c884c6f1042cf78b2d0b74148b840093bf12e17882e65"
AUTH = E / "private-current-source-authority-intake-r1.json"
AUTH_SHA = "76aa9b7aa05d616d2a93b1bc5a031bec1e8ed058712b50441e4f3f24b8051e4c"
OUT = E / "whole-original-cross-space-types-source-mechanical-review-r1.json"
PHYSICAL = E / "complete-stable-original-physical-identities-r1.private.json"
ORIGINAL = "83eac610282470663ef9ae493070ee4576f07d49"
BASELINE = "573c33f57b9d1dcf732f16eea453ff4c31db213e"
CANDIDATE = "291b06f53a19b0aa42ad704089c3336c49d811ba"
DOCS = "fc24f55d7bd9b9721ee3c1569c20ce393ce86c66"
LEAF = "730084b381bc0b2a5692ac1016f5adf400b02ecd"
CORE = "Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesStorage.swift"
FIXTURE = "AnytypeTests/Services/CrossSpaceTypesStorageLifecycleTests.swift"
PREFIX = "docs/validation/20261209-next-cross-space-types-lifecycle/"
assert E.is_dir() and S.is_dir()
assert not OUT.exists() and not PHYSICAL.exists()
seen = {}
bodies = {}
fixed = []
checks = []

def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob " + str(len(b)).encode("ascii") + b"\0" + b).hexdigest()
def identity(st):
    return {k:getattr(st,k) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")}
def stable(path):
    p=pathlib.Path(path)
    before=p.lstat()
    assert stat.S_ISREG(before.st_mode), ("nonregular input",str(p))
    with p.open("rb") as f:
        opened=os.fstat(f.fileno())
        b=f.read()
        ended=os.fstat(f.fileno())
    after=p.lstat()
    ident=identity(before)
    assert ident==identity(opened)==identity(ended)==identity(after), ("unstable input",str(p))
    assert len(b)==before.st_size
    if str(p) in seen:
        assert seen[str(p)]["identity"]==ident and seen[str(p)]["sha256"]==sha(b), ("input changed",str(p))
    else:
        seen[str(p)]={"path":str(p),"identity":ident,"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
        bodies[str(p)]=b
    return b
def describe(path,b):
    return {"path":str(path),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def require(label,condition,**evidence):
    assert condition, label
    checks.append({"check":label,"pass":True,**evidence})
def block(text, marker, after=0):
    """Return a whole balanced original block, ignoring strings and comments."""
    start=text.index(marker, after)
    first=text.index("{",start)
    i=first; depth=0; state="code"; comments=0
    while i<len(text):
        if state=="line":
            if text[i]=="\n": state="code"
            i+=1;continue
        if state=="comment":
            if text.startswith("/*",i): comments+=1;i+=2;continue
            if text.startswith("*/",i):
                comments-=1;i+=2
                if not comments:state="code"
                continue
            i+=1;continue
        if state=="string":
            if text[i]=="\\":i+=2;continue
            if text[i]=='"':state="code"
            i+=1;continue
        if state=="multiline":
            if text.startswith('"""',i):state="code";i+=3;continue
            i+=1;continue
        if text.startswith("//",i):state="line";i+=2;continue
        if text.startswith("/*",i):state="comment";comments=1;i+=2;continue
        if text.startswith('"""',i):state="multiline";i+=3;continue
        if text[i]=='"':state="string";i+=1;continue
        if text[i]=="{":depth+=1
        elif text[i]=="}":
            depth-=1
            if depth==0:return text[start:i+1]
        i+=1
    raise AssertionError(("unclosed original block",marker))
def section_meta(label,text):
    b=text.encode("utf-8")
    return {"label":label,"bytes":len(b),"sha256":sha(b)}
def write_new(path,obj):
    b=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")
    with pathlib.Path(path).open("xb") as f:f.write(b)
    assert pathlib.Path(path).read_bytes()==b
    return describe(path,b)

raw=stable(INPUT)
require("private full fixed-response packet hash",sha(raw)==INPUT_SHA and len(raw)==657889)
authority=stable(AUTH)
require("fresh private authority intake hash",sha(authority)==AUTH_SHA and len(authority)==58395)
packet=json.loads(raw)
entry=packet["producerEntry"]
require("exact forty independently fetched whole Git bodies",len(packet["fixedBodies"])==40)
for row in packet["fixedBodies"]:
    x=row["expected"];q=row["response"]
    require("full UTF-8 Git response: "+x["ref"]+":"+x["repoPath"],q["encoding"]=="utf-8")
    remote=q["content"].encode("utf-8")
    local=stable(x["path"])
    assert remote==local, ("whole Git/GCP bytes",x["path"],x["ref"])
    assert len(remote)==x["bytes"] and sha(remote)==x["sha256"]
    assert blob(remote)==x["gitBlob"]==q["sha"]
    fixed.append({k:x[k] for k in ("path","repoPath","ref","bytes","sha256","gitBlob","kind")})
    fixed[-1].update({"wholeByteEquality":True,"responseBlobExact":True,"stablePhysicalRead":True})
require("forty complete-body byte total",sum(x["bytes"] for x in fixed)==550411)

def body_at(ref,path):
    rows=[x for x in packet["fixedBodies"] if x["expected"]["ref"]==ref and x["expected"]["repoPath"]==path]
    assert len(rows)==1,(ref,path,len(rows))
    return rows[0]["response"]["content"]

original=body_at(ORIGINAL,CORE);baseline=body_at(BASELINE,CORE);candidate=body_at(CANDIDATE,CORE)
fixture=body_at(CANDIDATE,FIXTURE)
require("candidate and fixture unchanged at current leaf",candidate==body_at(LEAF,CORE) and fixture==body_at(LEAF,FIXTURE))
require("complete identical baseline/candidate fixture",fixture==body_at(BASELINE,FIXTURE))
require("entry itself matches complete published original source entry",json.loads(body_at(DOCS,PREFIX+"source-review-entry-r1.json"))==entry)

inverse=json.loads(body_at(DOCS,PREFIX+"product-whole-inverse-r1.json"))
require("two transparent original derivative chains",len(inverse["chains"])==2)
versions={"original":original,"baseline":baseline,"candidate":candidate}
inverse_results=[]
for chain in inverse["chains"]:
    src=versions[chain["from"]];dst=versions[chain["to"]]
    assert src.isascii() and dst.isascii(), "byte/character edit coordinates must be identical"
    assert chain["repoPath"]==CORE
    assert sha(src.encode())==chain["fromSHA256"] and sha(dst.encode())==chain["toSHA256"]
    cur=src;op_results=[]
    for n,op in enumerate(chain["operations"]):
        at=op["index"];before=op["before"];after=op["after"]
        assert isinstance(at,int) and 0<=at<=len(cur)
        assert cur[at:at+len(before)]==before, (chain["from"],n,"forward literal")
        cur=cur[:at]+after+cur[at+len(before):]
        op_results.append({"index":n,"byteOffset":at,"beforeBytes":len(before.encode()),"afterBytes":len(after.encode()),"beforeSHA256":sha(before.encode()),"afterSHA256":sha(after.encode())})
    assert cur==dst, ("whole forward",chain["from"],chain["to"])
    for n,op in reversed(list(enumerate(chain["operations"]))):
        at=op["index"];before=op["before"];after=op["after"]
        assert cur[at:at+len(after)]==after,(chain["to"],n,"reverse literal")
        cur=cur[:at]+before+cur[at+len(after):]
    assert cur==src, ("whole reverse",chain["from"],chain["to"])
    inverse_results.append({"from":chain["from"],"to":chain["to"],"fromSHA256":chain["fromSHA256"],"toSHA256":chain["toSHA256"],"operations":op_results,"wholeForwardExact":True,"wholeReverseExact":True})
require("exact two plus four full inverse operations",[len(x["operations"]) for x in inverse_results]==[2,4])

protected=[]
for x in entry["protectedOriginalContracts"]:
    local=stable(x["path"])
    assert len(local)==x["bytes"] and sha(local)==x["sha256"]
    assert local==body_at(ORIGINAL,x["repoPath"]).encode("utf-8")
    protected.append({"path":x["path"],"repoPath":x["repoPath"],"bytes":len(local),"sha256":sha(local),"gitBlob":blob(local),"completeOriginalGitEquality":True})
require("all twenty-three full original contracts",len(protected)==23)

regions=[]
actor="actor CrossSpaceTypesStorage:"
for label,marker in [
 ("original protocol and imports","prefix"),
 ("original sequence throttle and duplicate-removal body","    var allTypesSequence:")
]:
    values=[]
    for text in (original,baseline,candidate):
        a=text.index(actor)
        values.append(text[:a] if marker=="prefix" else block(text,marker,a))
    require(label+" byte exact",values[0]==values[1]==values[2])
    regions.append(section_meta(label,values[0]))
for marker in ("    func startSubscription() async","    func stopSubscription() async"):
    a=block(original,marker,original.index(actor))
    b=block(baseline,marker,baseline.index(actor))
    require("baseline preserves complete original "+marker,a==b)
    regions.append(section_meta("baseline original "+marker,a))
for marker in ("    init()","    init(\n"):
    a=block(baseline,marker,baseline.index(actor))
    b=block(candidate,marker,candidate.index(actor))
    require("candidate preserves complete baseline initializer "+marker,a==b)
    regions.append(section_meta("unchanged initializer "+marker,a))
default=block(candidate,"    init()",candidate.index(actor))
factory_lines=[
 "self.subscriptionBuilder = Container.shared.crossSpaceTypesSubscriptionBuilder()",
 "self.subscriptionStorageProvider = Container.shared.subscriptionStorageProvider()",
 "self.subscriptionStorage = subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)"
]
require("original default builder/provider/factory evaluation order",all(default.count(x)==1 for x in factory_lines) and [default.index(x) for x in factory_lines]==sorted(default.index(x) for x in factory_lines))
require("two explicit initializer factory sites and no additional provider",candidate.count("subscriptionStorageProvider.createSubscriptionStorage(")==2)

start=block(candidate,"    func startSubscription() async",candidate.index(actor))
stop=block(candidate,"    func stopSubscription() async",candidate.index(actor))
update=block(candidate,"    private func updateTypes(")
finish=block(candidate,"    private func finishStopping(")
require("stop retires generation and replay before first await",stop.index("generation = nil")<stop.index("allTypesStream.send([])")<stop.index("await "))
require("stop cancels and drains retained registration before unsubscribe",stop.index("pending?.cancel()")<stop.index("await pending?.value")<stop.index("subscriptionStorage.stopSubscription()"))
require("replacement start awaits cleanup then checks failure barrier",start.index("await retiring.task.value")<start.index("stopping == nil, !requiresStop")<start.index("let current = UUID()"))
require("concurrent start joins retained registration", "if let registration {\n            _ = await registration.value\n            return\n        }" in start)
require("callback rejects cancellation and retired generation", "guard !Task.isCancelled, generation == current else { return }" in update and update.index("guard ")<update.index("allTypesStream.send(state.items)"))
require("old cleanup waiter cannot change newer cleanup",finish.index("guard stopping?.id == id else { return }")<finish.index("stopping = nil")<finish.index("requiresStop = !stopped"))
require("registration owner cancellation cancels retained child", "withTaskCancellationHandler" in start and "onCancel: {\n            registering.cancel()\n        }" in start)
require("cancelled registration leaves explicit stop barrier", "if Task.isCancelled { requiresStop = true }" in start)
for label,text in (("candidate start",start),("candidate stop",stop),("candidate update",update),("candidate finish",finish)):
    regions.append(section_meta(label,text))

builder=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesSubscriptionBuilder.swift")
query=re.search(r"let keys: \[String\] = \[(.*?)\n        \]",builder,re.S)
assert query
keys=re.findall(r"BundledPropertyKey\.([A-Za-z0-9_]+)\.rawValue",query.group(1))
require("original exact thirteen query keys",keys==entry["queryKeys"] and len(keys)==13)
require("original vault-wide no-dependency query retained","SubscriptionId.CrossSpaceTypes" in builder and "SearchHelper.layoutFilter([.objectType])" in builder and "return .crossSpaceSearch(" in builder and "noDepSubscription: true" in builder)
storage=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/SubscriptionsToggler/Internals/SubscriptionStorage.swift")
original_stop=block(storage,"    func stopSubscription() async throws",storage.index("actor SubscriptionStorage:"))
require("original storage only clears cached query after successful unsubscribe",original_stop.index("try await toggler.stopSubscription")<original_stop.index("self.data = nil"))
require("original same-query fast path publishes cached state","guard self.data != data else {" in storage and "self.update = update\n            await update(state)" in storage)
provider=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/SubscriptionsToggler/Internals/SubscriptionStorageProvider.swift")
provider_factory=block(provider,"    func createSubscriptionStorage(",provider.index("final class SubscriptionStorageProvider:"))
require("original provider weak cache and one actual storage factory retained","private var subscriptionCache = [String: Weak<SubscriptionStorage>]()" in provider and provider_factory.count("let storage = SubscriptionStorage(subId:")==1)
toggler=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/SubscriptionsToggler/Internals/SubscriptionToggler.swift")
rpc=block(toggler,"    private func makeCrossSpaceSearchToggler(")
require("original cross-space RPC mapping retained", "objectSubscriptionService.objectCrossSpaceSearchSubscribe(data: data)" in rpc and all("response."+x in rpc for x in ["records","dependencies","total","prevCount","nextCount"]))
login=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/Auth/LoginStateService.swift")
login_stop=block(login,"    private func completeOwnedStop(")
login_all_stop=block(login,"    private func stopSubscriptions()")
login_start=block(login,"    private func startSubscriptions(")
require("original Login drains startup before original service stop",login_stop.index("await owner?.tasks.drain()")<login_stop.index("await owner?.attempt.waitForDrain()")<login_stop.index("await stopSubscriptions()"))
require("original Login uses unchanged Types start/stop API","await crossSpaceTypesStorage.startSubscription()" in login_start and "await crossSpaceTypesStorage.stopSubscription()" in login_all_stop)
di=body_at(ORIGINAL,"Anytype/Sources/ServiceLayer/ServicesDI.swift")
for marker,need in [
 ("    var crossSpaceTypesStorage:","self { CrossSpaceTypesStorage() }.singleton"),
 ("    var crossSpaceTypesSubscriptionBuilder:","self { CrossSpaceTypesSubscriptionBuilder() }.shared"),
 ("    var subscriptionStorageProvider:","self { SubscriptionStorageProvider() }.singleton"),
 ("    var loginStateService:","self { LoginStateService() }.singleton")
]:
    region=block(di,marker)
    require("original DI "+marker,need in region)
    regions.append(section_meta("original DI "+marker,region))
unified=body_at(ORIGINAL,"Anytype/Sources/PresentationLayer/Common/SwiftUI/Search/UnifiedSearch/UnifiedSearchViewModel.swift")
observe=block(unified,"    func observeTypes() async")
indexes=block(unified,"    private func rebuildTypeIndexes()")
require("actual original UnifiedSearch consumer observes same full stream","crossSpaceTypesStorage.allTypesSequence" in observe and "Dictionary(types.map { ($0.id, $0) }" in observe and "rebuildTypeIndexes()" in observe)
for label,text in [("original full query builder",builder),("original cached-query stop",original_stop),("original provider factory",provider_factory),("original RPC-facing cross-space mapping",rpc),("original Login drain",login_stop),("original Login service startup",login_start),("original Login service shutdown",login_all_stop),("original UnifiedSearch stream consumer",observe),("original UnifiedSearch type mapping",indexes)]:
    regions.append(section_meta(label,text))

tests=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",fixture,re.M)
require("fifteen complete genuine fixture methods",len(tests)==15 and len(set(tests))==15 and tests==entry["genuineFixtureMethods"])
fixture_regions=[]
for name in tests:
    text=block(fixture,"    func "+name+"(")
    fixture_regions.append(section_meta(name,text))
require("real original consumer and storage instantiated","let storage = SubscriptionStorage(" in fixture and "detailsStorage: ObjectDetailsStorage(), toggler: toggler" in fixture and "let consumer = CrossSpaceTypesStorage(" in fixture)
require("fixture original middleware event dispatch","var changed = Anytype_Event.Object.Details.Set()" in fixture and "await EventsBunch(contextId: \"\", middlewareEvents: [message]).send()" in fixture)
require("late event proves original storage actually updated","XCTAssertEqual(h.storage.detailsStorage.get(id: \"p1\"), late)" in fixture)
require("fixture compares full opaque values and order","fixture.opaque.type.value" in fixture and "XCTAssertEqual(value, records)" in fixture and 'XCTAssertEqual(value.map(\\.id), ["p2", "p1"])' in fixture)
require("finite fixture waits and controlled RPC deadlines", "timeout: 2)" in fixture and fixture.count("timeout: 0.05)")==2 and fixture.count("Task.sleep(nanoseconds: 5_000_000_000)")==2)
require("held original operations released and retained task drained","await context.toggler.releaseAll()\n            task.cancel()\n            await task.value" in fixture and "await toggler.releaseAll()\n            await consumer.stopSubscription()" in fixture)
require("fixture test import remains original application target","@testable import Anytype" in fixture)

project=body_at(ORIGINAL,"Anytype.xcodeproj/project.pbxproj")
target=block(project,"\t\t03C5C53F22DFD90C00DD91DE /* AnytypeTests */ = {")
group=block(project,"\t\t3D0DC0E12DFC9BC000E555FD /* AnytypeTests */ = {")
exceptions=block(project,"\t\t3D0DC1052DFC9BC000E555FD /* PBXFileSystemSynchronizedBuildFileExceptionSet */ = {")
require("actual target synchronized fixture root membership","fileSystemSynchronizedGroups = (" in target and "3D0DC0E12DFC9BC000E555FD /* AnytypeTests */" in target and "path = AnytypeTests;" in group)
require("new fixture is not a target membership exception","target = 03C5C53F22DFD90C00DD91DE" in exceptions and "CrossSpaceTypesStorageLifecycleTests.swift" not in exceptions)
regions += [section_meta("original AnytypeTests target",target),section_meta("original synchronized test root",group),section_meta("original complete test exceptions",exceptions)]

comparisons=packet["comparisons"]
pairs=[(ORIGINAL,BASELINE),(BASELINE,CANDIDATE),(CANDIDATE,DOCS),(DOCS,LEAF)]
expected=[
 {CORE:"modified",FIXTURE:"added"},
 {CORE:"modified"},
 {PREFIX+x:"added" for x in ["README.md","actual-original-source-check-execution-r1.json","actual-original-source-conservation-r1.json","original-app-target-source-membership-r1.json","original-owned-source-scope-r1.json","product-whole-inverse-r1.json","source-freeze-r1.json","source-review-entry-r1.json","verify-complete-original-types-source-r1.py"]},
 {PREFIX+"complete-original-product-public-readback-r1.json":"added"}
]
git_scope=[]
for i,(c,pair,scope) in enumerate(zip(comparisons,pairs,expected)):
    assert c["base"]==pair[0] and c["head"]==pair[1]
    assert c["status"]=="ahead" and c["ahead_by"]==1 and c["behind_by"]==0 and c["total_commits"]==1
    assert not c.get("too_large")
    assert c["merge_base_commit"]["sha"]==pair[0]
    observed={x["filename"]:x["status"] for x in c["files"]}
    assert observed==scope
    git_scope.append({"base":pair[0],"head":pair[1],"ahead":1,"behind":0,"exactChangedFiles":observed})
require("four original one-commit lineage/scope comparisons",len(git_scope)==4)

# Check every whole input again after all source work. No producer writes occur.
for path,observed in list(seen.items()):
    reread=stable(path)
    assert sha(reread)==observed["sha256"] and len(reread)==observed["bytes"]
physical=write_new(PHYSICAL,{"schema":"research-types-complete-stable-input-identities/1","inputs":list(seen.values()),"allStable":True})
report={
 "schema":"research-original-cross-space-types-mechanical-peer/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "reviewer":{"agent":"agent-30674a23edc04dc3b3771c6d255c64dd","run":"chat-b7578f4c020e43849da5337f9fd906ab"},
 "producerSource":str(S),"candidateRef":CANDIDATE,"currentFixedLeaf":LEAF,
 "fixedWholeGitBodies":fixed,"fullGitBodyCount":len(fixed),"fullGitBodyBytes":sum(x["bytes"] for x in fixed),
 "protectedOriginalContracts":protected,"protectedCount":len(protected),
 "inverseChains":inverse_results,"wholeOperationCounts":[2,4],
 "completeProtectedAndReviewedSections":regions,
 "genuineFixtureMethods":fixture_regions,"fixtureMethodCount":15,"baselineCandidateFixtureBytesEqual":True,
 "gitScope":git_scope,"checks":checks,"allChecksPassed":True,
 "stablePhysicalInputCount":len(seen),"completePrivatePhysicalIdentities":physical,
 "privateInputPacket":describe(INPUT,raw),"privateAuthorityIntake":describe(AUTH,authority),
 "sourceExecution":{"Swift":False,"Native":False,"App":False,"Mac":False,"producerCheckerRerun":False,"productMutation":False},
 "boundaries":["This is source and byte conservation, not compilation or test acceptance.",
 "The forty-body total includes repeated fixed-ref verification of the candidate pair.",
 "All fifteen App fixtures remain NOT_RUN.",
 "Already delivered or downstream-throttled values and unlabeled provider events are not assigned a stronger account guarantee."]
}
proof=write_new(OUT,report)
print(json.dumps({"proof":proof,"allChecksPassed":True,"checks":len(checks),"fullGitBodyCount":len(fixed),"fullGitBodyBytes":sum(x["bytes"] for x in fixed),"protectedCount":len(protected),"wholeOperations":[2,4],"fixtureMethods":15,"stablePhysicalInputs":len(seen),"privatePhysical":physical},sort_keys=True))
