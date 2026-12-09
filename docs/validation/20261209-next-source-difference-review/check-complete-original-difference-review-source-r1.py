import pathlib,json,re,hashlib,datetime
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-original-source-difference-review-r1")
F=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-project-rescan-r26/source-difference-review-preclaim-r1")
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def descriptor(p,repository=None):
    b=p.read_bytes()
    return {"path":str(p),"repositoryPath":repository,"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def mask(text):
    out=list(text);i=0
    while i<len(text):
        if text.startswith("//",i):
            j=text.find("\n",i);j=len(text) if j<0 else j
        elif text.startswith("/*",i):
            j=i+2;depth=1
            while j<len(text) and depth:
                if text.startswith("/*",j):depth+=1;j+=2
                elif text.startswith("*/",j):depth-=1;j+=2
                else:j+=1
            assert depth==0
        elif text.startswith('"""',i):
            j=text.find('"""',i+3);assert j>=0;j+=3
        elif text[i]=='"':
            j=i+1
            while j<len(text):
                if text[j]=="\\":j+=2
                elif text[j]=='"':j+=1;break
                else:j+=1
            assert j<=len(text)
        else:i+=1;continue
        for k in range(i,j):
            if out[k]!="\n":out[k]=" "
        i=j
    return "".join(out)
def functions(text):
    clean=mask(text);result=[]
    for m in re.finditer(r"\bfunc\s+([A-Za-z_]\w*)\s*[(<]",clean):
        start=clean.find("{",m.end());assert start>=0
        depth=1;end=start+1
        while depth:
            assert end<len(clean)
            if clean[end]=="{":depth+=1
            elif clean[end]=="}":depth-=1
            end+=1
        body=text[m.start():end]
        result.append({"name":m.group(1),"body":body,"bytes":len(body.encode()),"sha256":sha(body.encode())})
    return result
G=json.loads((D/"docs/EXACT_ROOT_SOURCE_GRANT_R1.json").read_bytes())
P=json.loads((F/"COMPLETE_EXACT_ORIGINAL_PREIMAGE_AND_TARGET_PROOF_R1.json").read_bytes())
protected=[]
for row in P["fifteenCompleteBodies"]+P["fourInheritedConfigurationBodies"]:
    path=row["repositoryPath"];local=D/"original"/path;b=local.read_bytes()
    assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"],path
    protected.append(descriptor(local,path))
assert len(protected)==19 and sum(x["bytes"] for x in protected)==601546
I=json.loads((D/"docs/COMPLETE_ORIGINAL_PRODUCT_WHOLE_INVERSE_R1.json").read_bytes())
inverse=[]
conserved=[]
for row in I["rows"]:
    path=row["path"];before=(D/"original"/path).read_bytes();after=(D/"source-r1"/path).read_bytes()
    assert sha(before)==row["originalSHA256"] and sha(after)==row["sha256"]
    value=before.decode()
    for op in row["operations"]:
        if op.get("atEnd"):
            if op["old"]:
                assert value.endswith(op["old"]);value=value[:-len(op["old"])]+op["new"]
            else:value+=op["new"]
        else:
            assert value.count(op["old"])==1;value=value.replace(op["old"],op["new"],1)
    assert value.encode()==after
    for op in reversed(row["operations"]):
        if op.get("atEnd"):
            assert value.endswith(op["new"]);value=value[:-len(op["new"])]+op["old"]
        else:
            assert value.count(op["new"])==1;value=value.replace(op["new"],op["old"],1)
    assert value.encode()==before
    changed={"begin","complete","invalidate"} if path==G["exactScope"][0] else {"differenceStatus","refreshDifferences","loadLeft","loadRight"}
    for function in functions(before.decode()):
        if function["name"] in changed:continue
        assert after.decode().count(function["body"])>=1,(path,function["name"])
        conserved.append({"repositoryPath":path,**{k:v for k,v in function.items() if k!="body"}})
    inverse.append({"repositoryPath":path,"operations":len(row["operations"]),"completeForwardAndReverse":True})
assert [x["operations"] for x in inverse]==[6,14]
coreBefore=(D/"original"/G["exactScope"][0]).read_text()
coreAfter=(D/"source-r1"/G["exactScope"][0]).read_text()
prefix=coreBefore[:coreBefore.index("    public struct Presentation: Sendable {")]
assert coreAfter.startswith(prefix)
viewBefore=(D/"original"/G["exactScope"][1]).read_text()
viewAfter=(D/"source-r1"/G["exactScope"][1]).read_text()
initStart=viewBefore.index("    init(sources:")
initEnd=viewBefore.index("    private var anyInsertionInFlight")
assert viewBefore[initStart:initEnd] in viewAfter
for side in ["Left","Right"]:
    assert ("    private func load"+side+"() async {\n        guard !Task.isCancelled else { return }\n        differenceReview.retire()\n") in viewAfter
assert "guard !anyInsertionInFlight else { return }\n                        differenceReview.retire()\n                        dismiss()" in viewAfter
assert "let row = try differenceReview.consumeReader" in viewAfter
assert "open(document: document, pane: leftPane, source: left, segmentRef: row.first.canonicalRef)" in viewAfter
assert "open(document: document, pane: rightPane, source: right, segmentRef: row.second.canonicalRef)" in viewAfter
appClass=viewAfter[viewAfter.index("@MainActor\n@Observable\nfinal class PinkhaSourceComparisonDifferenceReviewPresentation"):]
assert "Task" not in appClass and "repository" not in appClass and "operation(" not in appClass
assert "navigation.id == navigationID else { throw Review.Failure.changedPresentation }" in appClass
assert "try review.validatedRow(rowID, pair: pair, left: context.left, right: context.right)" in appClass
assert "retire(presentationID: presentationID)\n        return row" in appClass
oldTests=[]
for row in P["oldMethods"]:
    p=D/"original"/row["path"];methods=[f for f in functions(p.read_text()) if f["name"].startswith("test")]
    assert [f["name"] for f in methods]==row["methods"]
    oldTests.append({"repositoryPath":row["path"],"methods":[{k:v for k,v in f.items() if k!="body"} for f in methods],"byteExactOriginal":True})
assert sum(len(x["methods"]) for x in oldTests)==14
newTests=[]
for path,target in zip(G["exactScope"][2:],["PinkhaKitTests","AnytypeTests"]):
    text=(D/"source-r1"/path).read_text()
    methods=[f for f in functions(text) if f["name"].startswith("test")]
    assert len(methods)==16 and len({f["name"] for f in methods})==16
    assert not any(x in text for x in ["TODO","FIXME","fatalError","leftFallback"])
    newTests.append({"repositoryPath":path,"target":target,"methods":[{k:v for k,v in f.items() if k!="body"} for f in methods],
                     "XCTAssert":len(re.findall(r"\bXCTAssert\w*\s*\(",text)),
                     "XCTUnwrap":len(re.findall(r"\bXCTUnwrap\s*\(",text)),
                     "XCTFail":len(re.findall(r"\bXCTFail\s*\(",text)),"execution":"NOT_RUN"})
pbx=(D/"original/Anytype.xcodeproj/project.pbxproj").read_text()
assert "03C5C53F22DFD90C00DD91DE" in pbx and "3D0DC0E12DFC9BC000E555FD" in pbx
for path in G["exactScope"][2:]:
    assert pathlib.PurePosixPath(path).name not in pbx
paths=sorted(str(x.relative_to(D/"source-r1")) for x in (D/"source-r1").rglob("*.swift"))
assert paths==sorted(G["exactScope"])
current=[descriptor(D/"source-r1"/p,p) for p in G["exactScope"]]
result={"schema":"pinkha.source-difference-review-local-source-conservation/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sourceBase":G["immutableBase"],"grantSHA256":"46db6a5ff02de0526cceaf612a3c62135d1e9fafab5afd6453c0bf173833acb3",
        "completeInputCount":19,"completeInputBytes":601546,"completeInputs":protected,
        "currentFourBodies":current,"currentBytes":sum(x["bytes"] for x in current),
        "wholeInverse":inverse,"protectedOriginalFunctionBodies":conserved,
        "originalAdmissionPrefix":{"bytes":len(prefix.encode()),"sha256":sha(prefix.encode()),"byteExact":True},
        "originalViewInitializer":{"bytes":len(viewBefore[initStart:initEnd].encode()),"sha256":sha(viewBefore[initStart:initEnd].encode()),"byteExact":True},
        "old14Methods":oldTests,"new32Methods":newTests,
        "actualProductionWiringChecks":{"originalOpenRoute":True,"completeDTOValidation":True,"matchingPresentationAndFilterID":True,"synchronousCloseRetirement":True,"originalLoadCancellationGuards":True,"noProviderOrWriterInNewClass":True},
        "targets":{"core":"Original full PinkhaKitTests with unchanged fixture resources","app":"AnytypeTests 03C5C53F22DFD90C00DD91DE; synchronized group3D0DC0E12DFC9BC000E555FD; original Anytype scheme/plan","configurationBodiesUnchanged":True},
        "verificationLimits":"Python performs exact source/inverse/hash/structure checks only. Swift/App/Core fixtures/mounted/RTL/device/provider and performance are NOT_RUN; this is not a compiler or runtime result."}
p=D/"docs/COMPLETE_SOURCE_CONSERVATION_AND_FIXTURE_INVENTORY_R1.json"
with p.open("xb") as f:f.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
print(json.dumps({"proof":descriptor(p),"source":current,"wholeInverse":[6,14],"protectedOriginalFunctions":len(conserved),"oldMethods":14,"newMethods":[16,16],"assertions":[{k:r[k] for k in ["XCTAssert","XCTUnwrap","XCTFail"]} for r in newTests],"runtime":"NOT_RUN"}))
