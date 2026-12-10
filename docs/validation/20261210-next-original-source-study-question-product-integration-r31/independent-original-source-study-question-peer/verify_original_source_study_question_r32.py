from pathlib import Path
import base64, hashlib, json, re, xml.etree.ElementTree as ET
from datetime import datetime, timezone

B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-original-source-study-question-workflow-r32"
E=B/"research-original-source-study-questions-peer-r32"
BASE="6f9412bfc0a15710bc97ba301d3bc95a5e578388"
BASE_TREE="ad2db517bf7ca11a9dcaf0c16d71b04768091f1e"
SOURCE="be0c3b5998beffa3c88b8ce3dc93874ebcf3085f"
SOURCE_TREE="1070b0cca26c9103aeb86573bd863de840ea5f58"
DOCS="b061565d7b7afe48b5841253a856d8901c7e71ed"
FINAL="110786cc624906ac110040dcfe0b1720562126fe"
FINAL_TREE="ad4c4b7f2ab0c4968eb61caa74335dd684e1c8fb"
reads={}
def sha(b): return hashlib.sha256(b).hexdigest()
def oid(b,kind="blob"):
    return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def read(p):
    p=Path(p);b=p.read_bytes()
    reads[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b
def doc(p):return json.loads(read(p))
def desc(b,path=None):
    r={"bytes":len(b),"sha256":sha(b),"gitBlob":oid(b),"mode":"100644"}
    if path is not None:r={"path":path,**r}
    return r
def exact(b,d):
    assert len(b)==d["bytes"],(d.get("path"),"bytes")
    assert sha(b)==d["sha256"],(d.get("path"),"sha256")
    if "gitBlob" in d:assert oid(b)==d["gitBlob"],(d.get("path"),"gitBlob")
    if "mode" in d:assert d["mode"]=="100644"
    return desc(b,d.get("path"))
def original(path):
    matches=[D/x/path for x in ["preimages","protected"] if (D/x/path).is_file()]
    assert len(matches)==1,(path,matches)
    return read(matches[0])
def unwrapped(o):
    if isinstance(o,dict) and isinstance(o.get("content"),str):
        v=json.loads(o["content"])
        if isinstance(o.get("structuredContent"),dict) and isinstance(o["structuredContent"].get("content"),str):
            assert v==json.loads(o["structuredContent"]["content"])
        return v
    return o
def body(response):
    if response["encoding"]=="utf-8":return response["content"].encode()
    if response["encoding"]=="base64":return base64.b64decode(response["content"])
    raise AssertionError(response.get("encoding"))
def tokenmask(s):
    # Preserve offsets/newlines, suppress strings and nested comments for brace pairing.
    out=list(s);i=0;n=len(s)
    def blank(a,b):
        for j in range(a,b):
            if out[j] not in "\r\n":out[j]=" "
    while i<n:
        if s.startswith("//",i):
            j=s.find("\n",i);j=n if j<0 else j;blank(i,j);i=j;continue
        if s.startswith("/*",i):
            j=i+2;depth=1
            while j<n and depth:
                if s.startswith("/*",j):depth+=1;j+=2
                elif s.startswith("*/",j):depth-=1;j+=2
                else:j+=1
            assert depth==0
            blank(i,j);i=j;continue
        start=i;h=0
        if s[i]=="#":
            while i+h<n and s[i+h]=="#":h+=1
        q=i+h
        if q<n and s[q]=='"':
            quote='"""' if s.startswith('"""',q) else '"'
            close=quote+"#"*h;j=q+len(quote)
            while j<n:
                if s.startswith(close,j):j+=len(close);break
                if s[j]=="\\" and s.startswith("#"*h,j+1):
                    j+=2+h
                else:j+=1
            else:raise AssertionError("unterminated source string")
            blank(start,j);i=j;continue
        i+=1
    return "".join(out)
def functions(b):
    s=b.decode();m=tokenmask(s);out=[];occ={}
    pat=re.compile(r"(?m)^[ \t]*(?:(?:public|private|fileprivate|internal|package|open|static|class|mutating|nonmutating|override|final|convenience|required|nonisolated)\s+)*(?:func\s+([A-Za-z_][A-Za-z_0-9]*|[=!<>+*/-]+)|(?P<init>init)\s*\??)\s*(?:[<(])")
    for x in pat.finditer(m):
        a=x.start();k=m.find("{",x.end());assert k>=0
        level=1;j=k+1
        while j<len(m) and level:
            if m[j]=="{":level+=1
            elif m[j]=="}":level-=1
            j+=1
        assert level==0
        key=" ".join(s[a:k].strip().split());count=occ.get(key,0);occ[key]=count+1
        bb=s[a:j].encode()
        out.append({"key":key,"occurrence":count,"name":x.group(1) or "init",
                    "start":a,"end":j,"bytes":len(bb),"sha256":sha(bb)})
    return out
def signature(row):return row["key"],row["occurrence"]
def compare_decl(before,after,expected):
    old=functions(before);new=functions(after);newmap={signature(r):r for r in new}
    unchanged=[];changed=[]
    for r in old:
        n=newmap[signature(r)]
        if r["sha256"]==n["sha256"]:unchanged.append(r)
        else:changed.append({"signature":signature(r),"before":r,"after":n})
    assert len(old)==expected["originalDeclarations"]
    assert len(new)==expected["currentDeclarations"]
    assert len(unchanged)==expected["byteExactOriginalDeclarations"]
    assert {r["signature"][0] for r in changed}=={x["identity"] for x in expected["changed"]}
    for r in expected["unchanged"]:
        own=next(x for x in unchanged if signature(x)==signature(r))
        assert own["sha256"]==r["sha256"] and own["bytes"]==r["bytes"]
    return {"path":expected["path"],"originalCount":len(old),"currentCount":len(new),
            "exactOriginals":unchanged,"scopedChanges":changed,
            "method":"Independent string/comment-aware lexical spans plus whole-file inverse; no Swift execution."}
def method_inventory(b,expected):
    allf=functions(b);methods=[x for x in allf if x["name"].startswith("test")]
    own={signature(x):x for x in methods}
    assert len(methods)==len(expected)
    for r in expected:
        m=own[signature(r)];assert m["sha256"]==r["sha256"] and m["bytes"]==r["bytes"],r["name"]
    text=b.decode()
    return {"methods":methods,"XCTAssert":len(re.findall(r"\bXCTAssert[A-Za-z_0-9]*\s*\(",text)),
            "XCTUnwrap":len(re.findall(r"\bXCTUnwrap\s*\(",text)),
            "XCTFail":len(re.findall(r"\bXCTFail\s*\(",text)),"runtime":"NOT_RUN"}
def tuple_entry(x):return x["mode"],x["type"],x["sha"]
def framed_tree(t):
    assert t.get("truncated") in (False,None)
    rows=t["tree"];assert len({r["path"] for r in rows})==len(rows)
    assert all("/" not in r["path"] and "\0" not in r["path"] for r in rows)
    payload=b""
    for r in sorted(rows,key=lambda x:(x["path"]+("/" if x["type"]=="tree" else "")).encode()):
        payload+=str(int(r["mode"])).encode()+b" "+r["path"].encode()+b"\0"+bytes.fromhex(r["sha"])
    assert oid(payload,"tree")==t["sha"],("tree",t["sha"])
    return {"sha":t["sha"],"entries":len(rows),"payloadBytes":len(payload),"gitFramingExact":True}
def tree_set(trees,root):
    assert trees[""]["sha"]==root
    result=[]
    for prefix,t in trees.items():
        result.append({"path":prefix,**framed_tree(t)})
        if prefix:
            parent,_,name=prefix.rpartition("/")
            if parent in trees:
                r=next(r for r in trees[parent]["tree"] if r["path"]==name)
                assert r["type"]=="tree" and r["sha"]==t["sha"]
    return result
def flat(trees):
    return {((pre+"/") if pre else "")+r["path"]:r for pre,t in trees.items() for r in t["tree"]}
def overlay(old,new,leaves):
    a=flat(old);b=flat(new)
    changed={p for p in a.keys()|b.keys() if p not in a or p not in b or tuple_entry(a[p])!=tuple_entry(b[p])}
    expected=set(leaves)|{p for p in new if p}
    assert changed==expected,("overlay",changed-expected,expected-changed)
    unchanged=[{"path":p,"mode":b[p]["mode"],"type":b[p]["type"],"gitOID":b[p]["sha"]}
               for p in sorted(a.keys()&b.keys()) if p not in changed]
    return {"exactChangedLeaves":sorted(leaves),"exactChangedAncestorTrees":sorted(expected-set(leaves)),
            "unchangedDirectEntries":unchanged,"unchangedDirectCount":len(unchanged)}
def check_leaf(trees,d):
    par,_,name=d["path"].rpartition("/")
    assert par in trees,d["path"]
    r=next(x for x in trees[par]["tree"] if x["path"]==name)
    assert (r["mode"],r["type"],r["sha"])==("100644","blob",d["gitBlob"])
def check_commit(o,commit,tree,parent):
    c=unwrapped(o)
    assert c["sha"]==commit and c["tree"]["sha"]==tree
    assert [x["sha"] for x in c["parents"]]==[parent]
    return {"commit":commit,"tree":tree,"soleParent":parent}
def assert_ref(o,commit):
    r=unwrapped(o);assert r["object"]["sha"]==commit and r["object"]["type"]=="commit"
    assert r["ref"]=="refs/heads/codex/chatgpt-wave15-next-original-source-study-questions-20261210-r32"

grant=read(B/"root-source158-mac1-runtime-binding-r1/EXACT_DISTINCT_ORIGINAL_SOURCE_STUDY_QUESTION_R32_SOURCE_PEER_GRANT_R1.private.json")
assert len(grant)==5402 and sha(grant)=="32a1d7728e31ee03d007618ee434928cf745e0727dd2bc08fe7446a062e4a509"
entry=doc(D/"docs/SOURCE_REVIEW_ENTRY_R32_PUBLISHED_R2.json")
assert entry["sourceCommit"]==SOURCE and entry["sourceBase"]==BASE and entry["sourceTree"]==SOURCE_TREE
inverse=doc(D/"docs/WHOLE_ORIGINAL_SOURCE_STUDY_QUESTION_SOURCE_INVERSE_R32.json")
conservation=doc(D/"docs/COMPLETE_ORIGINAL_SOURCE_AND_FIXTURE_CONSERVATION_R32_SAFE_R2.json")
fixtures=doc(D/"docs/GENUINE_ORIGINAL_TARGET_FIXTURE_INVENTORY_R32.json")
source={}
source_rows=[]
for r in entry["source"]:
    b=read(D/"source"/r["path"]);source[r["path"]]=b;source_rows.append(exact(b,r))
assert len(source)==5 and sum(len(b) for p,b in source.items() if p.endswith(".swift"))==132120
assert sum(map(len,source.values()))==337299
before={}
inverse_report=[]
for k in ["core","app"]:
    row=inverse[k];path=row["path"];old=original(path);cur=source[path]
    before[path]=old
    assert row["before"].encode()==old and row["after"].encode()==cur
    working=old;steps=[]
    for op in row.get("exactOrderedReplacements",[]):
        x=op["old"].encode();y=op["new"].encode()
        assert working.count(x)==1,(op["label"],"old uniqueness")
        prior=working;working=working.replace(x,y,1)
        steps.append({"label":op["label"],"before":desc(prior),"after":desc(working),
                      "exactOldBytes":len(x),"exactOldSHA256":sha(x),"exactNewBytes":len(y),"exactNewSHA256":sha(y)})
    appended=row["append"].encode();prior=working;working+=appended
    assert working==cur
    assert cur.endswith(appended);reverse=cur[:-len(appended)]
    for op in reversed(row.get("exactOrderedReplacements",[])):
        x=op["old"].encode();y=op["new"].encode()
        assert reverse.count(y)==1,(op["label"],"new uniqueness")
        reverse=reverse.replace(y,x,1)
    assert reverse==old
    inverse_report.append({"path":path,"before":desc(old),"after":desc(cur),"replacementCount":len(steps),
                           "replacements":steps,"append":desc(appended),
                           "forwardWholeBodyExact":True,"reverseWholeBodyExact":True})
reg="docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md"
reg0=original(reg);reg1=source[reg];append=inverse["register"]["exactAppend"].encode()
exact(reg0,inverse["register"]["before"]);exact(reg1,inverse["register"]["after"])
assert reg1==reg0+append and (len(reg0),len(append),len(reg1))==(202440,2739,205179)
decl=[compare_decl(before[r["path"]],source[r["path"]],r) for r in conservation["originalDeclarations"]]
protected=[]
for r in entry["protectedOriginals"]:
    b=original(r["path"]);exact(b,r);assert r["fixedRef"]==BASE
    protected.append({**r,"wholeLocalBodyVerified":True})
assert len(protected)==21
oldtests=[]
for r in conservation["wholeOldFixtures"]:
    b=original(r["path"]);exact(b,r)
    oldtests.append({**{k:v for k,v in r.items() if k!="methods"},**method_inventory(b,r["methods"])})
assert len(oldtests)==4
assert sum(len(r["methods"]) for r in oldtests if r["path"].startswith("Modules/"))==43
assert sum(len(r["methods"]) for r in oldtests if r["path"].startswith("AnytypeTests/"))==16
newtests=[]
for r in fixtures["newFixtures"]:
    b=source[r["path"]]
    v=method_inventory(b,r["methods"])
    assert v["XCTAssert"]==r["wholeFileAssertionCalls"] and v["XCTUnwrap"]==r["wholeFileUnwrapCalls"]
    newtests.append({**{k:v for k,v in r.items() if k not in ["methods","wholeFileAssertionCalls","wholeFileUnwrapCalls"]},**v})
assert [len(r["methods"]) for r in newtests]==[20,23]
package=original("Modules/PinkhaKit/Package.swift").decode()
assert 'name: "PinkhaKitTests"' in package and 'path: "Tests/PinkhaKitTests"' in package
assert '.swiftLanguageMode(.v6)' in package
pbx=original("Anytype.xcodeproj/project.pbxproj").decode()
assert '03C5C53F22DFD90C00DD91DE /* AnytypeTests */ = {' in pbx
assert 'fileSystemSynchronizedGroups = (\n\t\t\t\t3D0DC0E12DFC9BC000E555FD /* AnytypeTests */,' in pbx
assert 'path = AnytypeTests; sourceTree = "<group>";' in pbx
assert Path(newtests[1]["path"]).name not in pbx
testplan=doc(next(p for p in [D/"protected/AnytypeTests/AnytypeTests.xctestplan"] if p.is_file()))
target=next(x for x in testplan["testTargets"] if x["target"]["identifier"]=="03C5C53F22DFD90C00DD91DE")
assert target["target"]["name"]=="AnytypeTests" and not target.get("skippedTests") and not target.get("selectedTests")
scheme=ET.fromstring(original("Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme"))
assert scheme.find("TestAction").attrib["buildConfiguration"]=="Debug"
assert scheme.find("TestAction/TestPlans/TestPlanReference").attrib["reference"]=="container:AnytypeTests/AnytypeTests.xctestplan"
packet=doc(D/"publication/source-r32/COMPLETE_ACTUAL_FIXED_PRODUCT_CONNECTOR_READBACK_R32.private.json")
source_commit=check_commit(packet["commit"],SOURCE,SOURCE_TREE,BASE);assert_ref(packet["ref"],SOURCE)
actual=packet["actualCurrentTreeGETs"];base=packet["actualBaseTreeGETs"]
assert len(actual)==len(base)==19
source_trees=tree_set(actual,SOURCE_TREE);base_trees=tree_set(base,BASE_TREE)
bodies=[]
for row in packet["actualFullFileResponses"]:
    assert row["ref"]==SOURCE
    b=body(row["response"]);assert row["response"]["sha"]==oid(b)
    exact(b,row["expected"]);assert b==source[row["path"]]
    d=desc(b,row["path"]);check_leaf(actual,d);bodies.append(d)
assert len(bodies)==5
source_overlay=overlay(base,actual,source)
assert source_overlay["unchangedDirectCount"]==394
for p,b in before.items():check_leaf(base,desc(b,p))
check_leaf(base,desc(reg0,reg))
for r in newtests:
    par,_,name=r["path"].rpartition("/")
    assert all(x["path"]!=name for x in base[par]["tree"])
protected_coupling=[]
for r in protected:
    par,_,name=r["path"].rpartition("/")
    if par in base:
        check_leaf(base,r);check_leaf(actual,r);protected_coupling.append({"path":r["path"],"coupling":"exact leaf in complete base and product vectors"})
    else:
        current=par
        while current not in base:
            current=current.rpartition("/")[0]
        remainder=r["path"][len(current)+1:] if current else r["path"]
        direct=remainder.split("/")[0]
        old=next(x for x in base[current]["tree"] if x["path"]==direct)
        new=next(x for x in actual[current]["tree"] if x["path"]==direct)
        assert tuple_entry(old)==tuple_entry(new)
        protected_coupling.append({"path":r["path"],"coupling":"retained full fixed-entry body; unchanged containing subtree","subtree":(current+"/" if current else "")+direct,"subtreeOID":old["sha"]})
author=doc(D/"FINAL_ORIGINAL_SOURCE_STUDY_QUESTION_WORKFLOW_HANDOFF_R32.json")
assert (author["sourceCommit"],author["finalCommit"],author["finalTree"])==(SOURCE,FINAL,FINAL_TREE)
for key in ["entry","sourceFreeze","wholeInverse","safeConservation","genuineFixtureInventory","safeDocsManifest","fullProductProof","fullNormalPublicationProof","finalLeafProof","fullPrivateProductConnectorPacket","fullPrivateDocsConnectorPacket"]:
    r=author[key];b=read(r["path"]);exact(b,r)
docs_packet=doc(D/"publication/docs-r32/COMPLETE_ACTUAL_SAFE_DOCS_CONNECTOR_READBACK_R32.private.json")
docs_proof=doc(author["fullNormalPublicationProof"]["path"]);docs_tree=docs_proof["docsTree"]
docs_commit=check_commit(docs_packet["actualCommit"],DOCS,docs_tree,SOURCE);assert_ref(docs_packet["actualRef"],DOCS)
docs_trees=tree_set(docs_packet["actualCurrentTreeGETs"],docs_tree)
docs_base=tree_set(docs_packet["baseTreeGETs"],SOURCE_TREE)
docs_rows=[]
for row in docs_packet["actualWholeFileResponses"]:
    assert row["ref"]==DOCS
    d=row["row"];b=body(row["response"]);exact(b,d);assert row["response"]["sha"]==oid(b)
    local=read(D/"docs"/d["name"]);assert local==b
    check_leaf(docs_packet["actualCurrentTreeGETs"],d)
    docs_rows.append(d)
assert len(docs_rows)==7 and sum(r["bytes"] for r in docs_rows)==344872
docs_overlay=overlay(docs_packet["baseTreeGETs"],docs_packet["actualCurrentTreeGETs"],[r["path"] for r in docs_rows])
combined={**actual,**docs_packet["actualCurrentTreeGETs"]}
for r in bodies:check_leaf(combined,r)
receipt_packet=doc(D/"publication/receipt-leaf-r32/COMPLETE_ACTUAL_RECEIPT_BODY_COMMIT_REF_R32.private.json")
receipt_plan=doc(D/"publication/receipt-leaf-r32/EXACT_RECEIPT_ONLY_LEAF_PLAN_R32.private.json")
final_commit=check_commit(receipt_packet["commit"],FINAL,FINAL_TREE,DOCS);assert_ref(receipt_packet["ref"],FINAL)
receipt=body(receipt_packet["file"]);exact(receipt,receipt_plan["receipt"])
assert receipt_packet["file"]["sha"]==oid(receipt)
assert receipt==read(author["fullNormalPublicationProof"]["path"])
derived=receipt_plan["completeDerivedTrees"]
receipt_trees=tree_set(derived,FINAL_TREE);assert len(receipt_trees)==4
receipt_overlay=overlay(docs_packet["actualCurrentTreeGETs"],derived,[receipt_plan["receipt"]["path"]])
allfinal={**combined,**derived}
for r in bodies+docs_rows+[receipt_plan["receipt"]]:check_leaf(allfinal,r)
assert sum(r["bytes"] for r in bodies+docs_rows+[receipt_plan["receipt"]])==688521
result={
"schema":"independent-original-source-study-question-whole-source-and-custody-peer-r32",
"atUTC":datetime.now(timezone.utc).isoformat(),"reviewer":"agent-30674a23edc04dc3b3771c6d255c64dd",
"status":"PASS_SOURCE_MECHANICS_AND_RETAINED_ACTUAL_PUBLICATION_ONLY",
"executionBoundary":"Own static byte/JSON/Git-framing checker only; no Swift, product tests, controller, Mac, SSH, Native or external mutation.",
"source":source_commit,"normalDocs":docs_commit,"final":final_commit,
"wholeSource":source_rows,"fourSwiftBytes":132120,
"wholeInverse":inverse_report,"register":{"prefix":desc(reg0),"append":desc(append),"result":desc(reg1),"prefixAndAppendExact":True},
"originalDeclarations":decl,"protectedOriginals":protected,"protectedGitCoupling":protected_coupling,
"wholeOldFixtures":oldtests,"newGenuineFixtures":newtests,
"methodCounts":{"preservedCore":43,"preservedApp":16,"newCore":20,"newApp":23},
"assertionCallCounts":{"newXCTAssert":sum(x["XCTAssert"] for x in newtests),"newXCTUnwrap":sum(x["XCTUnwrap"] for x in newtests),"newXCTFail":sum(x["XCTFail"] for x in newtests)},
"targetBinding":{"Core":"PinkhaKitTests, existing Package path, Swift6","App":"AnytypeTests 03C5C53F22DFD90C00DD91DE, synchronized group 3D0DC0E12DFC9BC000E555FD, existing plan/Anytype Debug","configurationBodiesUnchanged":True,"newFixtureExcluded":False},
"actualProductBodies":bodies,"actualProductTrees":source_trees,"retainedBaseTrees":base_trees,"productOverlay":source_overlay,
"actualDocsBodies":docs_rows,"actualDocsTrees":docs_trees,"retainedDocsBaseTrees":docs_base,"docsOnlyOverlay":docs_overlay,
"actualReceiptBody":receipt_plan["receipt"],"derivedReceiptTrees":receipt_trees,"receiptOnlyOverlay":receipt_overlay,
"completeReadback":{"wholeBodies":13,"wholeBytes":688521,"sourceCurrentTreeGETVectors":19,"sourceBaseTreeGETVectors":19,"docsCurrentTreeGETVectors":4,"docsBaseVectors":3,"derivedFinalVectors":4,
"provenance":"Independently decoded complete retained connector responses and Git-framed canonical vectors. No new peer HTTP GET or wire-capture claim. Final four vectors derived from prior actual four vectors plus exact one-receipt overlay."},
"inputReadback":[v for k,v in sorted(reads.items()) if ".private." not in k],
"allRuntimeAcceptance":"NOT_RUN"}
output=E/"safe/INDEPENDENT_COMPLETE_SOURCE_STUDY_QUESTION_SOURCE_AND_PUBLICATION_PROOF_R32.json"
assert not output.exists(),"immutable output already exists"
output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
b=output.read_bytes()
print(json.dumps({"output":str(output),"bytes":len(b),"sha256":sha(b),"status":result["status"],"counts":result["methodCounts"],"assertions":result["assertionCallCounts"],"finalCommit":FINAL},ensure_ascii=False))
