#!/usr/bin/env python3
"""Read-only independent full-source review. No Swift, test suite, Mac or producer mutation."""
from pathlib import Path
import datetime, hashlib, json, re

E=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-question-study-state-change-source-peer-r1")
D=E/"public/docs/validation/20261208-next-question-study-state-change"
PRODUCT="ebc7f03079a36bb3a37cb3ad19ea583258dd3e14"
PARENT="ad2fe856ae9a20092d117caf5657a52c8bfabd24"
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def desc(p):
    p=Path(p); b=p.read_bytes()
    return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def expect(p,row):
    b=Path(p).read_bytes()
    assert len(b)==row["bytes"] and sha(b)==row["sha256"],str(p)
    if "gitBlob" in row: assert blob(b)==row["gitBlob"],str(p)
    return b
def dump_new(p,obj):
    b=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    with Path(p).open("xb") as f:f.write(b)
    return desc(p)
def funcs(text):
    # Complete function/initializer bodies, with comments and Swift quoted text ignored for braces.
    pattern=re.compile(r"(?m)^ {4}(?:(?:public|private|fileprivate|internal|static|mutating|nonisolated|final|override|convenience|required)\s+)*(?:func\s+([A-Za-z_][A-Za-z0-9_]*)|init(?=\s*\())")
    result={}
    for m in pattern.finditer(text):
        brace=text.find("{",m.end())
        assert brace>=0
        signature=text[m.start():brace].strip()
        assert signature not in result,signature
        depth=0;i=brace;quote=False;escape=False;block=0;line=False
        while i<len(text):
            c=text[i];two=text[i:i+2]
            if line:
                if c=="\n":line=False
                i+=1;continue
            if block:
                if two=="/*":block+=1;i+=2;continue
                if two=="*/":block-=1;i+=2;continue
                i+=1;continue
            if quote:
                if escape:escape=False
                elif c=="\\":escape=True
                elif c=='"':quote=False
                i+=1;continue
            if two=="//":line=True;i+=2;continue
            if two=="/*":block=1;i+=2;continue
            if c=='"':quote=True;i+=1;continue
            if c=="{":depth+=1
            elif c=="}":
                depth-=1
                if depth==0:break
            i+=1
        assert depth==0 and i<len(text),signature
        body=text[m.start():i+1].encode()
        result[signature]={"bytes":len(body),"sha256":sha(body),"body":body,"name":m.group(1) or "init"}
    return result

intake=json.loads((E/"complete-fixed-public-intake-r1.json").read_bytes())
entry=json.loads((D/"source-review-entry-r1.json").read_bytes())
inverse=json.loads((D/"product-whole-inverse-r1.json").read_bytes())
producer=json.loads((D/"source-mechanical-verification-r1.json").read_bytes())
assert intake["product"]==PRODUCT and intake["parent"]==PARENT
assert entry["parent"]==PARENT and inverse["parent"]==PARENT
assert intake["fullPublicCount"]==12 and intake["fullPublicBytes"]==202057
assert intake["fullOriginalCount"]==12 and intake["fullOriginalBytes"]==265129
for k in ["allCurrentAndOriginalBodiesEqualFixedGit","allProtectedBeforeAfterEqual","normalProductDirectChild",
          "productScopeExactly4","docsDoNotChangeProduct","old30FixtureFilesUnchangedByActualCommitGraph"]:
    assert intake[k] is True,k
assert intake["Mac"] is False and intake["Native"] is False and intake["Swift"] is False
assert intake["controlsExecuted"]==0

protected_rows=intake["protectedFullOriginals"]
protected_before={r["path"]:expect(r["path"],r) for r in protected_rows}
captured_before={}
public_rows=[]
for r in intake["fixedPublicBodies"]:
    b=expect(r["capturedPath"],r)
    captured_before[r["capturedPath"]]=b
    public_rows.append({**desc(r["capturedPath"]),"repoPath":r["repoPath"],"fixedRef":r["ref"]})
original_rows=[]
for r in intake["fixedOriginalBodies"]:
    b=expect(r["capturedPath"],r)
    assert b==expect(r["path"],r)
    captured_before[r["capturedPath"]]=b
    original_rows.append({**desc(r["capturedPath"]),"repoPath":r["repoPath"],"fixedRef":r["ref"]})
assert len(protected_before)==22 and len(captured_before)==24

chains=[]
conservation=[]
for group in inverse["files"]:
    rp=group["repoPath"]
    old=expect(E/"original"/rp,group["original"])
    new=expect(E/"public"/rp,group["candidate"])
    assert old==Path(group["original"]["path"]).read_bytes()
    assert new==Path(group["candidate"]["path"]).read_bytes()
    current=old; steps=[]
    for index,op in enumerate(group["operations"]):
        before=op["before"].encode(); after=op["after"].encode(); offset=op["offsetBytes"]
        assert sha(current)==op["beforeSHA256"],(rp,index,"before")
        assert current[offset:offset+len(before)]==before,(rp,index,"offset")
        current=current[:offset]+after+current[offset+len(before):]
        assert sha(current)==op["afterSHA256"],(rp,index,"after")
        steps.append({"index":index+1,"offsetBytes":offset,"beforeBytes":len(before),"afterBytes":len(after),
                      "beforeLiteralSHA256":sha(before),"afterLiteralSHA256":sha(after),
                      "wholeBeforeSHA256":op["beforeSHA256"],"wholeAfterSHA256":op["afterSHA256"]})
    assert current==new,(rp,"forward")
    for index,op in reversed(list(enumerate(group["operations"]))):
        before=op["before"].encode();after=op["after"].encode();offset=op["offsetBytes"]
        assert sha(current)==op["afterSHA256"],(rp,index,"reverse after")
        assert current[offset:offset+len(after)]==after,(rp,index,"reverse offset")
        current=current[:offset]+before+current[offset+len(after):]
        assert sha(current)==op["beforeSHA256"],(rp,index,"reverse before")
    assert current==old,(rp,"reverse")
    chains.append({"repoPath":rp,"original":desc(E/"original"/rp),"candidate":desc(E/"public"/rp),
                   "operations":steps,"completeForwardExact":True,"completeReverseExact":True})
    oldf=funcs(old.decode());newf=funcs(new.decode())
    assert set(oldf)<=set(newf),(rp,"original signatures removed")
    unchanged=[];changed=[];added=[]
    for signature,o in oldf.items():
        n=newf[signature]
        row={"signature":signature,"name":o["name"],"oldBytes":o["bytes"],"oldSHA256":o["sha256"],
             "newBytes":n["bytes"],"newSHA256":n["sha256"]}
        (unchanged if o["body"]==n["body"] else changed).append(row)
    for signature in set(newf)-set(oldf):
        n=newf[signature];added.append({"signature":signature,"name":n["name"],"bytes":n["bytes"],"sha256":n["sha256"]})
    if rp.endswith("/PinkhaResearchQuestionStudy.swift"):
        assert len(changed)==5 and {x["name"] for x in changed}=={"begin","accept","fail","hideReview","reviewDidDismiss"}
        assert {x["name"] for x in added}=={"beginStateChange","beginStateWrite","completeStateWrite"}
    elif rp.endswith("/PinkhaResearchQuestionStudyView.swift"):
        assert changed==[] and {x["name"] for x in added}=={"changeStateFromReview"}
    else:
        assert changed==[] and added==[]
    conservation.append({"repoPath":rp,"originalCount":len(oldf),"currentCount":len(newf),
                         "unchanged":unchanged,"changed":changed,"added":added,
                         "scope":"Lexical complete function bodies; whole byte inverse is authoritative; no Swift compiler claim"})
assert [len(x["operations"]) for x in chains]==[8,3,3]
new_file=inverse["newFile"]; rp=new_file["repoPath"]
fixture=expect(E/"public"/rp,new_file)
assert fixture==new_file["content"].encode()
assert fixture==Path(new_file["path"]).read_bytes()
new_funcs=funcs(fixture.decode())
new_tests={k:v for k,v in new_funcs.items() if v["name"].startswith("test")}
assert len(new_tests)==10
assert {v["name"] for v in new_tests.values()}==set(producer["newFixtureMethods"])
assert re.search(rb"\b(?:XCTSkip|XCTSkipIf|XCTSkipUnless)\b",fixture) is None
methods=[]
for signature,f in new_tests.items():
    count=len(re.findall(rb"\b(?:XCTAssert\w*|XCTUnwrap)\s*\(",f["body"]))
    assert count>0
    methods.append({"name":f["name"],"signature":signature,"fullBodyBytes":f["bytes"],"fullBodySHA256":f["sha256"],
                    "XCTAssertionOrUnwrapCallSites":count,"execution":"NOT_RUN"})
old_tests=[]
for r in entry["originalInputs"]:
    if r["methods"]:
        body=expect(E/"original"/r["repoPath"],r)
        found={k:v for k,v in funcs(body.decode()).items() if v["name"].startswith("test")}
        assert len(found)==10 and {v["name"] for v in found.values()}==set(r["methods"])
        assert r["repoPath"] not in {x["repoPath"] for x in entry["currentSources"]}
        old_tests.append({"repoPath":r["repoPath"],"fullFile":desc(E/"original"/r["repoPath"]),
            "methods":[{"name":f["name"],"fullBodyBytes":f["bytes"],"fullBodySHA256":f["sha256"]} for f in found.values()],
            "actualCommitGraphUnchanged":True,"execution":"NOT_RUN"})
assert len(old_tests)==3 and sum(len(x["methods"]) for x in old_tests)==30

# Assert complete unchanged original contract bodies, not a synthetic substitute.
contracts=[]
for r in entry["originalInputs"]:
    if r["repoPath"] in {x["repoPath"] for x in entry["currentSources"]}:continue
    b=expect(E/"original"/r["repoPath"],r)
    contracts.append({"repoPath":r["repoPath"],**desc(E/"original"/r["repoPath"]),
                      "wholeBytesEqualProducerOriginal":b==Path(r["path"]).read_bytes()})
assert all(x["wholeBytesEqualProducerOriginal"] for x in contracts)

protected_after={p:Path(p).read_bytes() for p in protected_before}
captured_after={p:Path(p).read_bytes() for p in captured_before}
assert protected_after==protected_before and captured_after==captured_before
out={"schema":"independent-original-question-study-state-source-review/1",
     "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
     "reviewer":{"agent":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed"},
     "product":PRODUCT,"parent":PARENT,"fixedPublicBodies":public_rows,"fixedOriginalBodies":original_rows,
     "fullPublicCount":len(public_rows),"fullPublicBytes":sum(x["bytes"] for x in public_rows),
     "fullOriginalCount":len(original_rows),"fullOriginalBytes":sum(x["bytes"] for x in original_rows),
     "wholeInverseChains":chains,"all14WholeOperationsForwardAndReverseExact":True,
     "completeFunctionConservation":conservation,"newFixture":desc(E/"public"/rp),"new10Methods":methods,
     "old30Fixtures":old_tests,"unchangedOriginalContractBodies":contracts,
     "protectedProducerOriginals":[desc(p) for p in sorted(protected_before)],
     "protectedProducerCount":len(protected_before),"protectedProducerBytes":sum(len(x) for x in protected_before.values()),
     "all22ProducerAnd24CapturedBodiesBeforeAfterExact":True,
     "scopeExactlyThreeOriginalConsumerFilesAndOneNewFixture":True,
     "actualProductDirectOriginalParentAndOnlyDocsAfterProduct":True,
     "completeFixedGitIntake":desc(E/"complete-fixed-public-intake-r1.json"),
     "inputEntry":desc(D/"source-review-entry-r1.json"),"producerWholeInverse":desc(D/"product-whole-inverse-r1.json"),
     "NoMac":True,"NoSwift":True,"NativeInvocations":0,"runtimeControlsExecuted":0,
     "qualification":{"sourceMechanical":"PASS","original30":"NOT_RUN","new10":"NOT_RUN","App":"NOT_RUN",
                      "mountedUI":"NOT_RUN","originalNativeWrite":"NOT_RUN","RTL":"NOT_RUN","device":"NOT_RUN","performance":"NOT_MEASURED"},
     "privateAuthorityAndRawProviderPacketsExcluded":True}
target=E/"whole-original-source-and-fixture-mechanical-review-r1.json"
receipt=dump_new(target,out)
print(json.dumps({"proof":receipt,"chains":3,"operations":[8,3,3],"publicBodies":len(public_rows),
                  "originalBodies":len(original_rows),"protectedProducerBodies":len(protected_before),
                  "newMethods":len(methods),"oldMethods":30,
                  "functions":[{"path":x["repoPath"],"original":x["originalCount"],"current":x["currentCount"],
                                "unchanged":len(x["unchanged"]),"changed":len(x["changed"]),"added":len(x["added"])} for x in conservation],
                  "Native":False,"Mac":False}))
