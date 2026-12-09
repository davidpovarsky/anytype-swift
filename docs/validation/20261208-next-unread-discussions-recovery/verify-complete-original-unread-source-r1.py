#!/usr/bin/env python3
"""Complete original-source conservation; does not execute Swift or Native."""
import datetime
import difflib
import hashlib
import json
import re
from pathlib import Path

S = Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-unread-discussions-recovery-preclaim-r1/source-r1")
CODE = "Anytype/Sources/ServiceLayer/ObjectsUnread/ObjectsWithUnreadDiscussionsSubscription.swift"
TEST = "AnytypeTests/Services/ObjectsWithUnreadDiscussionsSubscriptionLifecycleTests.swift"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def metadata(path):
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": sha(data),
            "gitBlob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}

def put(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(data)
    return metadata(path)

def chain(original, result):
    left = original.splitlines(keepends=True)
    right = result.splitlines(keepends=True)
    current = original
    delta = 0
    ops = []
    for kind, i, j, k, l in difflib.SequenceMatcher(a=left, b=right, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        index = sum(map(len, left[:i])) + delta
        before = b"".join(left[i:j])
        after = b"".join(right[k:l])
        assert current[index:index+len(before)] == before
        op = {"index": index, "before": before.decode(), "after": after.decode(),
              "beforeBytes": len(before), "afterBytes": len(after),
              "beforeSHA256": sha(before), "afterSHA256": sha(after)}
        current = current[:index] + after + current[index+len(before):]
        delta += len(after) - len(before)
        ops.append(op)
    assert current == result
    for op in reversed(ops):
        before, after = op["before"].encode(), op["after"].encode()
        index = op["index"]
        assert current[index:index+len(after)] == after
        current = current[:index] + before + current[index+len(after):]
    assert current == original
    return {"beforeBytes": len(original), "beforeSHA256": sha(original),
            "afterBytes": len(result), "afterSHA256": sha(result),
            "operations": ops, "wholeForward": True, "wholeInverse": True}

def block(source, start):
    opening = source.index("{", start)
    depth = 1
    index = opening + 1
    # These exact original consumer blocks have no brace-bearing string literals.
    while depth:
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
        index += 1
    return source[start:index] + ("\n" if source[index:index+1] == "\n" else "")

def functions(source):
    values = {}
    for match in re.finditer(r"(?m)^    (?:private )?func (\w+)[^\n]*\{", source):
        values[match.group(1)] = block(source, match.start())
    return values

def getters(source):
    actor = source.index("actor ObjectsWithUnreadDiscussionsSubscription")
    return {name: block(source, source.index("    var " + name + ":", actor))
            for name in ["unreadBySpaceSequence", "snapshot"]}

def main():
    originals = (S/"original"/CODE).read_bytes()
    baseline = (S/"baseline"/CODE).read_bytes()
    candidate = (S/"candidate"/CODE).read_bytes()
    fixture = (S/"candidate"/TEST).read_bytes()
    assert sha(originals) == "a4aade1380d6add19d0e78c896b5225147a20f08820dcedfa442cf3eb5286f96"
    assert sha(baseline) == "27b689604a5a731c4b5bd9ee50418a55cf155b8de5a8bed11c8757b9961574a1"
    assert sha(candidate) == "9147f1c046391128b0a143a9ebf5569cd9890c3b9d6f7e0c44607bc56060c329"
    assert sha(fixture) == "6ebb4a9df8f5a5f73bd285a1b0e0478630c086693950945acd1bf092b64b994e"
    assert fixture == (S/"baseline"/TEST).read_bytes()
    o, b, c = [value.decode() for value in [originals, baseline, candidate]]
    of, bf, cf = [functions(value) for value in [o, b, c]]
    assert set(of) == {"startSubscription", "stopSubscription", "applyParticipants", "handleState", "emitAggregate"}
    assert of == bf
    assert of["emitAggregate"] == cf["emitAggregate"]
    assert getters(o) == getters(b) == getters(c)
    protocols = [text[text.index("protocol "):text.index("actor ")] for text in [o,b,c]]
    assert protocols[0] == protocols[1] == protocols[2]
    for text in [b,c]:
        assert text.index("let builder = ObjectsWithUnreadDiscussionsSubscriptionBuilder()") < text.index("let provider = Container.shared.subscriptionStorageProvider()") < text.index("let participants = Container.shared.participantsStorage()") < text.index("provider.createSubscriptionStorage(subId: builder.subscriptionId)")
        assert "subscriptionStorageProvider: provider" in text
        assert "self.subscriptionStorageProvider = subscriptionStorageProvider" in text
    seam = json.loads((S/"baseline-original-injection-seam-r1.json").read_bytes())
    current = o
    assert len(seam) == 2
    for op in seam:
        assert current.count(op["before"]) == 1
        current = current.replace(op["before"], op["after"])
    assert current == b
    for op in reversed(seam):
        assert current.count(op["after"]) == 1
        current = current.replace(op["after"], op["before"])
    assert current == o
    contracts = json.loads((S/"complete-fixed-original-contracts-r1.private.json").read_bytes())["rows"]
    for row in contracts:
        actual = metadata(Path(row["localPath"]))
        assert actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"] and actual["gitBlob"] == row["gitBlob"]
    assert len(contracts) == 23
    names = re.findall(r"(?m)^    func (test\w+)\(", fixture.decode())
    assert len(names) == len(set(names)) == 15
    assert "awaitValue(" not in fixture.decode()
    assert "while let stopping = stopTask" in c
    assert c.index("generation = nil", c.index("func stopSubscription() async {", c.index("actor "))) < c.index("await retired?.value") < c.index("try await storage.stopSubscription()")
    assert "requiresStopRetry = !succeeded" in c
    docs = S/"docs"
    docs.mkdir(exist_ok=True)
    inverse = {"schema": "original-unread-source-whole-inverse-r1",
               "chains": [
                   {"name":"original-to-DI-baseline", **chain(originals, baseline)},
                   {"name":"same-fixture-baseline-to-candidate", **chain(baseline, candidate)}
               ], "fixtureBytesIdentical":True, "SwiftExecuted":False, "Native":0}
    inverse_meta = put(docs/"product-whole-inverse-r1.json", inverse)
    conservation = {
        "schema":"original-unread-source-conservation-r1",
        "source":metadata(S/"candidate"/CODE),
        "baseline":metadata(S/"baseline"/CODE),
        "original":metadata(S/"original"/CODE),
        "fixture":metadata(S/"candidate"/TEST),
        "baselineRuntimeFunctions": [{"name":name,"bytes":len(body.encode()),"sha256":sha(body.encode())} for name,body in of.items()],
        "unchangedCandidateFunctions":["emitAggregate"],
        "unchangedGetters":[{"name":name,"bytes":len(body.encode()),"sha256":sha(body.encode())} for name,body in getters(o).items()],
        "unchangedProtocolSHA256":sha(protocols[0].encode()),
        "defaultFactoryResolutionAndProviderLifetime":"same builder, provider, participants, original storage; provider retained",
        "originalContractBodies": [{k:v for k,v in row.items() if k!="localPath"} for row in contracts],
        "fullOriginalContractCount":len(contracts),
        "fullOriginalContractBytes":sum(row["bytes"] for row in contracts),
        "allOriginalContractsStable":True,
        "baselineAndCandidateFixtureIdentical":True,
        "fixtureMethods":names,
        "wholeInverse":inverse_meta,
        "unreadReplayHypothesis":"rejected: original AsyncToManyStream already replays retained last value",
        "allXCTestMethods":"NOT_RUN","SwiftBuild":"NOT_RUN","Native":0,
        "mountedAccountOfflineAcceptance":"NOT_RUN"
    }
    conservation_meta = put(docs/"source-conservation-r1.json", conservation)
    catalog_meta = put(docs/"original-fixture-methods-r1.json", {
        "schema":"original-unread-fifteen-fixtures-r1",
        "baselineAndCandidateIdentical":True,
        "fixture":metadata(S/"candidate"/TEST),
        "methods":[{"name":name,"status":"NOT_RUN"} for name in names],
        "realOriginalBoundaries":["SubscriptionStorage","SubscriptionTogglerProtocol","ParticipantsStorageProtocol","AsyncStream<Participant>","EventBunchSubscribtion","ObjectDetailsStorage","original builder and aggregator"],
        "fixtureOnlyBounds":{"expectationSeconds":2,"heldRPCWatchdogSeconds":5,"negativeOverlapObservationSeconds":0.05},
        "productionTimeoutsChanged":False,"performanceClaim":False,"universalSchedulingProof":False
    })
    proof = {"schema":"actual-original-unread-source-mechanical-r1",
             "at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "status":"SOURCE_CONSERVATION_PASS",
             "sourceRows":[metadata(S/version/path) for version,path in [
                 ("original",CODE),("baseline",CODE),("candidate",CODE),("baseline",TEST),("candidate",TEST)]],
             "originalFunctionBodiesUnchangedInBaseline":len(of),
             "originalGettersPreserved":2,"originalContracts":len(contracts),
             "indexedOperations":[len(x["operations"]) for x in inverse["chains"]],
             "fixtureMethods":len(names),"outputs":[inverse_meta,conservation_meta,catalog_meta],
             "SwiftOrAppExecution":False,"Native":0}
    proof_meta = put(docs/"actual-original-source-conservation-r1.json", proof)
    print(json.dumps({"proof":proof_meta, "status":proof["status"],"outputs":proof["outputs"],"sourceRows":proof["sourceRows"],"indexedOperations":proof["indexedOperations"],"Native":0}))

if __name__=="__main__":
    main()
