#!/usr/bin/env python3
"""Independent full source conservation check; never runs Swift or Native tests."""
import datetime, hashlib, json, pathlib, re, stat
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/root-original-profile-storage-source-peer-r1")
S=D.parent/"engine-profile-storage-lifecycle-preclaim-r1/source-r1"
reads=[]
def read(path, expected=None):
    p=pathlib.Path(path)
    before=p.lstat()
    assert stat.S_ISREG(before.st_mode) and not p.is_symlink(), str(p)
    b=p.read_bytes()
    after=p.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns), str(p)
    row={"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
    if expected:
        for k in ("bytes","sha256","gitBlob"):
            if k in expected: assert row[k]==expected[k], (str(p),k,row[k],expected[k])
    reads.append(row)
    return b.decode()
entry=json.loads(read(S/"SOURCE_REVIEW_ENTRY_R1.json",{"bytes":11593,"sha256":"a1d6770743e6b86141a6db9fdfe5d70afe531eabcec818d43de08ebbc00bdc7f"}))
git=json.loads(read(D/"independent-complete-public-source-readback-r1.json",{"bytes":15123,"sha256":"76c0b005d3465a1297208c84dfa7525dad2de35afd05eb7b65566cf59eee7f92"}))
candidate=read(entry["source"]["path"],entry["source"])
original=read(entry["original"]["path"],entry["original"])
fixture=read(entry["fixture"]["path"],entry["fixture"])
proofs={pathlib.Path(x["path"]).name:read(x["path"],x) for x in entry["proofs"]}
contracts={}
for x in entry["contracts"]:
    contracts[x["path"]]=read(x["local"],x)
assert len(contracts)==16 and sum(x["bytes"] for x in entry["contracts"])==102587
inverse=json.loads(proofs["product-whole-inverse-r1.json"])
work=original
for n,x in enumerate(inverse["operations"]):
    a=x["offset"];before=x["before"];after=x["after"]
    assert work[a:a+len(before)]==before, ("forward",n)
    work=work[:a]+after+work[a+len(before):]
assert work==candidate
for n,x in reversed(list(enumerate(inverse["operations"]))):
    a=x["offset"];before=x["before"];after=x["after"]
    assert work[a:a+len(after)]==after, ("reverse",n)
    work=work[:a]+before+work[a+len(after):]
assert work==original and len(inverse["operations"])==45
assert candidate[:candidate.index("actor ProfileStorage")]==original[:original.index("final class ProfileStorage")]
for t in (
    'var profile: Profile { storage.value }',
    'var profilePublisher: AnyPublisher<Profile, Never> { storage.publisher.eraseToAnyPublisher() }',
    'private let subId = "ProfileStorage-\\(UUID().uuidString)"',
    'Container.shared.singleObjectSubscriptionService()',
    'Container.shared.accountManager()',
    'additionalKeys: [.sharedSpacesLimit]',
    'id: details.id,','name: details.name,','icon: details.objectIconImage,','sharedSpacesLimit: details.sharedSpacesLimit'
):
    assert t in original and t in candidate,t
start=candidate.split("func startSubscription() async {",1)[1].split("func stopSubscription() async {",1)[0]
stop=candidate.split("func stopSubscription() async {",1)[1].split("private func receive",1)[0]
receive=candidate.split("private func receive",1)[1].split("private func clearProfile",1)[0]
assert start.count("accountManager.account")==1
assert start.index("session = current")<start.index("clearProfile()")<start.index("await subscriptionService.startSubscription(")
assert stop.index("session = nil")<stop.index("clearProfile()")<stop.index("await subscriptionService.stopSubscription(")
assert receive.index("session?.id == current.id")<receive.index("current.matches(accountManager.account)")<receive.index("details.id.utf8.elementsEqual(current.objectId.utf8)")<receive.index("storage.value = Profile(")
for token in ("accountId.utf8.elementsEqual(account.id.utf8)","spaceId.utf8.elementsEqual(account.info.techSpaceId.utf8)","objectId.utf8.elementsEqual(account.info.profileObjectID.utf8)"):
    assert token in candidate
login=contracts["Anytype/Sources/ServiceLayer/Auth/LoginStateService.swift"]
body=login.split("private func completeOwnedStop(owner: Startup?, stop: Stopping) async {",1)[1].split("private func clearOriginalStateAfterLogout",1)[0]
assert body.index("await owner?.tasks.drain()")<body.index("await owner?.attempt.waitForDrain()")<body.index("await stopSubscriptions()")
assert "await profileStorage.startSubscription()" in login and "await profileStorage.stopSubscription()" in login
provider=contracts["Anytype/Sources/ServiceLayer/Subscriptions/SingleObjectSubscriptionService.swift"]
assert "try? await subscriptionStorage.startOrUpdateSubscription" in provider
assert provider.index("try? await subscriptionStorage.startOrUpdateSubscription")<provider.index("subscriptionStorages[subId] = subscriptionStorage")
assert "self { ProfileStorage() }.singleton" in contracts["Anytype/Sources/ServiceLayer/ServicesDI.swift"]
methods=re.findall(r"^    func (test\w+)\(",fixture,re.M)
conservation=json.loads(proofs["source-conservation-r1.json"])
assert methods==conservation["declaredXCTestMethods"] and len(methods)==15 and len(set(methods))==15
assert "Task.sleep(" not in fixture and "Task.yield(" not in fixture
for token in ("@testable import Anytype","Anytype_Model_Account.with","}.asModel()","dataHandler: @escaping Handler","callbacks.append(dataHandler)","await handler(details)","profilePublisher.sink","await gate.release()"):
    assert token in fixture,token
assert git["product"]["parentShas"]==[entry["base"]]
assert [x["path"] for x in git["product"]["files"]]==[
"Anytype/Sources/ServiceLayer/ProfileStorage/ProfileStorage.swift",
"AnytypeTests/Services/ProfileStorageLifecycleTests.swift"]
assert [x["status"] for x in git["product"]["files"]]==["modified","added"]
assert git["observedHead"]["object"]["sha"]=="1c255dadcdbc34348d9706fc704f9d1b00313ea3"
for x in git["files"]:
    assert x["fullActualBodyEqual"] is True and x["gitBlob"]==x["actualGitBlob"] and x["bytes"]==x["actualBytes"]
    read(x["local"],x)
for x in git["protectedContracts"]:
    assert x["wholeBodyEqual"] is True and x["gitBlobEqual"] is True
    read(x["local"],x)
assert len(git["files"])==7 and sum(x["bytes"] for x in git["files"])==65656
assert len(git["protectedContracts"])==16 and git["fullActualPublicBytes"]==168243
result={
"schema":"root-original-profile-full-source-mechanical-review/1",
"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17",
"product":"64230ae102b24ad94c58eb213d5b5f2847290e2d",
"sourceSHA256":entry["source"]["sha256"],"fixtureSHA256":entry["fixture"]["sha256"],
"wholeForwardAndReverseExact":True,"wholeInverseOperations":45,
"protectedOriginalContracts":16,"protectedOriginalContractBytes":102587,
"completeFixedPublicBodies":23,"completeFixedPublicBytes":168243,
"originalProtocolAndSyncGettersFactoriesSubIdKeysFourFieldMappingPreserved":True,
"originalLoginStartupDrainBeforeOriginalStopPreserved":True,
"sourceBoundaryOrderingReviewed":True,
"actualDeclaredXCTestMethods":methods,
"fullStableReadEvents":reads,
"SwiftParseTypecheck":"NOT_RUN","NativeXCTest":"15 NOT_RUN","MacCalls":0,
"limits":"Mechanical source conservation plus human semantic source review, not executed App behavior or a replacement runtime test. AccountManager and arbitrary concurrent provider lifecycle are not made atomic by this actor."
}
p=D/"whole-original-profile-source-mechanical-review-r1.json"
b=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
with p.open("xb") as f:f.write(b)
print(json.dumps({"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"fullStableReadEvents":len(reads),"methods":len(methods),"disposition":"SOURCE_CONSERVATION_PASS","Native":"NOT_RUN"}))
