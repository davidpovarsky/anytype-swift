import pathlib,json,hashlib,re,base64,datetime,xml.etree.ElementTree as ET
from pathlib import Path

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


B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
O=B/"native-next-original-product-r33"
E=B/"research-original-citation-comparison-peer-r33"
SOURCE="ab89636382f5dd14f8a9c19964e17fb888bc9824"
TREE="a624c9db75b09ca8c93dd9b81a186c12b3c94bfe"
BASE="5bb24941db0d0e5e1adc938864959ad205c20f7c"
SHARED="da897b349d0caa7dffaf83b5d13ed622edb99caf"
DOCS="04d057f216d8337f24395df5f283b288eed6c20e"
FINAL="2e84ab7c1e6d11cb583679583a3cfb9e10fa1951"
FINAL_TREE="d864abf8f35fd75cd82010313cda579439553c86"
seen={}
def sha(b): return hashlib.sha256(b).hexdigest()
def oid(b,kind="blob"): return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def take(p,expected=None,size=None):
    p=Path(p);b=p.read_bytes()
    if expected: assert sha(b)==expected,("input hash",str(p))
    if size is not None: assert len(b)==size,("input bytes",str(p))
    seen[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b
def load(p,expected=None,size=None):return json.loads(take(p,expected,size))
def check_bytes(b,d):
    assert len(b)==d["bytes"] and sha(b)==d["sha256"],d.get("path")
    if "gitBlob" in d: assert oid(b)==d["gitBlob"],d.get("path")
    if "mode" in d:assert d["mode"]=="100644"
def clean(d):
    return {k:d[k] for k in ("path","bytes","sha256","gitBlob","mode","fixedRef") if k in d}
def descriptor(p):
    b=take(p);return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def declaration_conservation(before,after,claim):
    old=functions(before);new=functions(after);nm={signature(x):x for x in new}
    same=[];changes=[]
    for r in old:
        n=nm[signature(r)]
        if r["sha256"]==n["sha256"]:same.append(r)
        else:changes.append({"name":r["name"],"before":r,"after":n})
    # The author counts named declarations; independently include original == as well.
    named=lambda rows:[r for r in rows if re.match(r"[A-Za-z_]",r["name"])]
    assert (len(named(old)),len(named(new)),len(named(same)))==(claim["originalDeclarations"],claim["currentDeclarations"],claim["exactOriginalDeclarations"])
    operators=[r for r in old if not re.match(r"[A-Za-z_]",r["name"])]
    assert all(nm[signature(r)]["sha256"]==r["sha256"] for r in operators)
    assert {x["name"] for x in changes}=={x["name"] for x in claim["changed"]}
    for x in claim["unchanged"]:
        v=next(r for r in same if signature(r)==signature(x))
        assert v["sha256"]==x["sha256"] and v["bytes"]==x["bytes"]
    for x in claim["changed"]:
        v=next(r for r in changes if r["name"]==x["name"])
        for key in ("before","after"):
            assert v[key]["sha256"]==x[key]["sha256"] and v[key]["bytes"]==x[key]["bytes"]
    return {"path":claim["path"],"originalCount":len(old),"currentCount":len(new),"unchanged":same,"changed":changes,"authorNamedCounts":[len(named(old)),len(named(new)),len(named(same))],"additionalOriginalOperators":operators}
entry=load(O/"docs/SOURCE_REVIEW_ENTRY_ACTUAL_R33.json","64f0cfcf1a25235c9b7667f0c8f8fe559d69a409c158fa8beb68d89f5556f966",15294)
claim=load(E/"private/ACTUAL_CURRENT_ORIGINAL_CITATION_SOURCE_PEER_CLAIM_R33.private.json","028382e94b78516fae0deb674447b382618b29cce35162227087edbc96dfc399",12371)
assert entry["base"]==BASE and entry["productCommit"]==SOURCE and entry["productTree"]==TREE
current={r["path"]:r for r in entry["files"]};original={r["path"]:r for r in entry["originalInputs"]}
cb={p:take(d["localPath"],d["sha256"],d["bytes"]) for p,d in current.items()}
ob={p:take(d["localPath"],d["sha256"],d["bytes"]) for p,d in original.items()}
for rows,bs in ((current,cb),(original,ob)):
    for p,d in rows.items():check_bytes(bs[p],d)
assert len(current)==5 and len(original)==18
assert sum(len(b) for p,b in cb.items() if p.endswith(".swift"))==99095
assert len(claim["originalBodyHashesBeforeReview"])==23
for d in claim["originalBodyHashesBeforeReview"]: check_bytes(take(d["localPath"]),d)
inverse=load(entry["proofs"][0]["path"],entry["proofs"][0]["sha256"],entry["proofs"][0]["bytes"])
conservation=load(entry["proofs"][1]["path"],entry["proofs"][1]["sha256"],entry["proofs"][1]["bytes"])
fixtures=load(entry["proofs"][2]["path"],entry["proofs"][2]["sha256"],entry["proofs"][2]["bytes"])
chains=[]
for c in inverse["chains"]:
    p=c["path"];before=ob[p];after=cb[p]
    assert c["wholeBefore"].encode()==before and c["wholeAfter"].encode()==after
    check_bytes(before,c["before"]);check_bytes(after,c["after"])
    ops=c["exactLineRegionChanges"]
    lines=before.decode().splitlines(keepends=True)
    for op in reversed(ops):
        a,z=op["beforeLines"];assert "".join(lines[a:z])==op["old"]
        lines[a:z]=op["new"].splitlines(keepends=True)
    assert "".join(lines).encode()==after
    lines=after.decode().splitlines(keepends=True)
    for op in reversed(ops):
        a,z=op["afterLines"];assert "".join(lines[a:z])==op["new"]
        lines[a:z]=op["old"].splitlines(keepends=True)
    assert "".join(lines).encode()==before
    chains.append({"path":p,"before":clean(c["before"]),"after":clean(c["after"]),
        "operationCount":len(ops),"wholeBeforeAfterExact":True,"forwardWholeExact":True,"reverseWholeExact":True,
        "operations":[{"kind":x["kind"],"beforeLines":x["beforeLines"],"afterLines":x["afterLines"],
            "oldBytes":len(x["old"].encode()),"oldSHA256":sha(x["old"].encode()),
            "newBytes":len(x["new"].encode()),"newSHA256":sha(x["new"].encode())} for x in ops]})
assert [x["operationCount"] for x in chains]==[1,15]
core=next(p for p in cb if p.startswith("Modules/") and "/Sources/" in p)
assert cb[core].startswith(ob[core])
reg="docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md";ap=inverse["register"]["append"].encode()
assert cb[reg]==ob[reg]+ap and len(ob[reg])==206214 and len(ap)==3261
decls=[declaration_conservation(ob[x["path"]],cb[x["path"]],x) for x in conservation["declarations"]]
protected=[]
for d in conservation["unchangedProtectedInputs"]:
    assert d["path"] in original;assert ob[d["path"]]==take(d["localPath"])
    check_bytes(ob[d["path"]],d);protected.append(clean(d))
assert len(protected)==15
oldfixtures=[]
for d in conservation["wholeOldFixtures"]:
    inv=method_inventory(ob[d["path"]],d["methods"])
    oldfixtures.append({"path":d["path"],**inv,"wholeOriginalFile":clean(d)})
assert sum(len(x["methods"]) for x in oldfixtures if "/Tests/PinkhaKitTests/" in x["path"])==20
assert sum(len(x["methods"]) for x in oldfixtures if x["path"].startswith("AnytypeTests/"))==16
newfixtures=[]
for d in fixtures["fixtures"]:
    inv=method_inventory(cb[d["path"]],d["methods"]);check_bytes(cb[d["path"]],d)
    assert inv["XCTAssert"]==d["wholeFileXCTAssertCalls"] and inv["XCTUnwrap"]==d["wholeFileXCTUnwrapCalls"]
    newfixtures.append({"path":d["path"],"target":d["target"],**inv,"wholeFile":clean(d)})
assert [len(x["methods"]) for x in newfixtures]==[20,26]
package=ob["Modules/PinkhaKit/Package.swift"].decode()
assert 'name: "PinkhaKitTests"' in package and 'path: "Tests/PinkhaKitTests"' in package and "fc4b0aca347e6ad9f9172231b3f06d0fba184fea" in package
pbx=ob["Anytype.xcodeproj/project.pbxproj"].decode()
app_target=re.search(r"03C5C53F22DFD90C00DD91DE /\* AnytypeTests \*/ = \{(.*?)\n\t\t\};",pbx,re.S).group(1)
assert "fileSystemSynchronizedGroups" in app_target and "3D0DC0E12DFC9BC000E555FD" in app_target
exception=re.search(r"3D0DC1052DFC9BC000E555FD /\* PBXFileSystemSynchronizedBuildFileExceptionSet \*/ = \{(.*?)\n\t\t\};",pbx,re.S).group(1)
newapp=next(x["path"] for x in newfixtures if x["path"].startswith("AnytypeTests/"))
assert newapp.removeprefix("AnytypeTests/") not in exception
plan=json.loads(ob["AnytypeTests/AnytypeTests.xctestplan"])
assert any(x["target"].get("identifier")=="03C5C53F22DFD90C00DD91DE" for x in plan["testTargets"])
scheme=ET.fromstring(ob["Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme"])
assert scheme.find("TestAction").attrib["buildConfiguration"]=="Debug"
assert any("AnytypeTests.xctestplan" in x.attrib.get("reference","") for x in scheme.iter("TestPlanReference"))
target={"Core":"PinkhaKitTests","App":"AnytypeTests","targetID":"03C5C53F22DFD90C00DD91DE","synchronizedGroup":"3D0DC0E12DFC9BC000E555FD","scheme":"Anytype","configuration":"Debug","newAppFixtureNotExcluded":True,
"configurations":[clean(original[p]) for p in ("Modules/PinkhaKit/Package.swift","Anytype.xcodeproj/project.pbxproj","AnytypeTests/AnytypeTests.xctestplan","Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme")],"execution":"NOT_RUN"}
packet=load(O/"publication/COMPLETE_ACTUAL_FIVE_BODY_PRODUCT_CONNECTOR_PACKET_R33.private.json","bc244206f556311c3b6de4b3d72389be803f9f440db45a3fca1153b37382a565",617966)
product=check_commit(packet["actualCommit"],SOURCE,TREE,BASE)
assert packet["actualRef"]["object"]["sha"]==SOURCE
assert packet["actualRef"]["ref"]=="refs/heads/codex/chatgpt-wave15-next-original-citation-comparison-20261210-r33"
assert len(packet["actualFullBodyGETs"])==5
bodyproof=[]
for r in packet["actualFullBodyGETs"]:
    p=r["path"];b=body(r["response"]);assert b==cb[p] and r["response"]["sha"]==oid(b)
    assert SOURCE in r["response"]["display_url"]
    bodyproof.append({**clean(current[p]),"retainedCompleteConnectorBodyExact":True})
ct={r["prefix"]:r["response"] for r in packet["actualCompleteCurrentTreeGETs"]}
bt={r["prefix"]:r["response"] for r in packet["actualCompleteBaseTreeGETs"]}
assert len(ct)==len(bt)==19
treeproof={"current":tree_set(ct,TREE),"base":tree_set(bt,entry["baseTree"])}
for d in current.values():check_leaf(ct,d)
for p in current:
    if p in original:check_leaf(bt,original[p])
    else:
        parent,_,name=p.rpartition("/");assert not any(x["path"]==name for x in bt[parent]["tree"])
productOverlay=overlay(bt,ct,set(current))
docs=load(O/"publication/COMPLETE_ACTUAL_SAFE_DOCS_CONNECTOR_PACKET_R33.private.json","40fb305ea42f1f56b08b9f9da78f4364a1d4bc10b211ef4db9da06588517d9f2",620614)
doccommit=check_commit(docs["actualCommit"],DOCS,docs["actualCommit"]["tree"]["sha"],SOURCE)
assert docs["actualRef"]["object"]["sha"]==DOCS
manifest=load(O/"publication/EXACT_SEVEN_SAFE_CITATION_DOCS_PUBLICATION_MANIFEST_R33.json")
dm={r["publicationPath"]:r for r in manifest["files"]}
prefix=manifest["publicationPrefix"]
manifestpub=prefix+"/EXACT_SEVEN_SAFE_CITATION_DOCS_PUBLICATION_MANIFEST_R33.json"
db=take(O/"publication/EXACT_SEVEN_SAFE_CITATION_DOCS_PUBLICATION_MANIFEST_R33.json")
dm[manifestpub]={"path":str(O/"publication/EXACT_SEVEN_SAFE_CITATION_DOCS_PUBLICATION_MANIFEST_R33.json"),"bytes":len(db),"sha256":sha(db),"gitBlob":oid(db)}
assert len(dm)==8 and len(docs["actualFullBodyGETs"])==8
docproof=[]
for r in docs["actualFullBodyGETs"]:
    p=r["path"];d=dm[p];b=body(r["response"]);check_bytes(b,d)
    assert b==take(d["path"]) and oid(b)==r["response"]["sha"] and DOCS in r["response"]["display_url"]
    docproof.append({"path":p,"bytes":len(b),"sha256":sha(b),"gitBlob":oid(b),"mode":"100644"})
dt={r["prefix"]:r["response"] for r in docs["actualCompleteTreeGETs"]}
assert len(dt)==4
tree_set(dt,doccommit["tree"])
retained=load(O/"publication/RETAINED_COMPLETE_R30_VALIDATION_VECTOR_R33.private.json")
vr=retained["originalCompleteRow"];vbase={"sha":vr["expectedSHA"],"tree":vr["canonicalVector"]}
framed_tree(vbase)
assert next(x for x in ct["docs"]["tree"] if x["path"]=="validation")["sha"]==vbase["sha"]==retained["actualRootProductDocsChild"]
dbase={k:ct[k] for k in ("","docs")};dbase["docs/validation"]=vbase
docoverlay=overlay(dbase,dt,set(dm))
full_dt={**ct,**dt}
tree_set(full_dt,doccommit["tree"])
for d in current.values():check_leaf(full_dt,d)
for d in docproof:check_leaf(dt,d)
leaf=load(O/"publication/COMPLETE_ACTUAL_FINAL_RECEIPT_LEAF_CUSTODY_R33.private.json","21073fc6228ce90cccbd2e65ae110bf15977a6612c00adb3ab18634718816931",238999)
actual=leaf["actual"];finalcommit=check_commit(actual["actualCommit"],FINAL,FINAL_TREE,DOCS)
assert actual["actualRef"]["object"]["sha"]==FINAL
lp=load(O/"publication/EXACT_SOLE_READBACK_LEAF_TREE_PLAN_R33.private.json")
rb=body(actual["actualFullReceiptGET"]);check_bytes(rb,lp["receipt"]);assert rb==take(lp["receipt"]["path"])
assert actual["actualFullReceiptGET"]["sha"]==oid(rb) and FINAL in actual["actualFullReceiptGET"]["display_url"]
lt={r["prefix"]:{"sha":r["sha"],"tree":r["tree"]} for r in leaf["derivedCompleteVectors"]}
assert len(lt)==4
tree_set(lt,FINAL_TREE)
freshroot=actual["actualCompleteRootTreeGET"];framed_tree(freshroot)
assert freshroot["sha"]==FINAL_TREE
assert {x["path"]:tuple_entry(x) for x in freshroot["tree"]}=={x["path"]:tuple_entry(x) for x in lt[""]["tree"]}
leafdesc={"path":lp["publicationPath"],"bytes":len(rb),"sha256":sha(rb),"gitBlob":oid(rb),"mode":"100644"}
leafoverlay=overlay(dt,lt,{leafdesc["path"]});check_leaf(lt,leafdesc)
full_final={**full_dt,**lt}
tree_set(full_final,FINAL_TREE)
for d in list(current.values())+docproof:check_leaf(full_final,d)
# Reuse already completed actual R31 proof; only compare the incoming interface boundary.
r31p=B/"root-original-source-study-question-product-integration-r31/publication-r1/ACTUAL_R31_COMPLETE_PUBLIC_BODY_AND_CANONICAL_TREE_PACKET_R1.private.json"
r31=load(r31p,"281de1a31332f0a6bdcffd3c73e816ce79796e7dccda40ab480672d6ba1fccf8",6703859)
assert r31["commit"]==SHARED
changed={x["repositoryPath"] for x in r31["files"]}
incoming=set(current)-{reg};preserved={x["path"] for x in protected}
assert not ((incoming|preserved)&changed)
cohortrow=next(x for x in r31["files"] if x["repositoryPath"].endswith("ORIGINAL493_SOURCE_COHORT_R31.json"))
cohort=json.loads(base64.b64decode(cohortrow["bodyBase64"]))
tracked={x["path"]:x for x in cohort["trackedInputs"]}
intersections=[]
for p,d in original.items():
    if p in tracked:
        t=tracked[p];assert (t["bytes"],t["sha256"],t["gitBlob"],t["mode"])==(d["bytes"],d["sha256"],d["gitBlob"],d["mode"])
        intersections.append(clean(d))
register31=next(x for x in r31["files"] if x["repositoryPath"]==reg)
reg31=base64.b64decode(register31["bodyBase64"])
assert reg31.startswith(ob[reg]) and len(reg31)==208953 and len(reg31)-len(ob[reg])==2739
interface={"actualSharedCommit":SHARED,"authorBase":BASE,"exactCurrentFourteenPublishedPaths":sorted(changed),"incomingSwiftDisjointFromR31Changes":True,"protectedOriginalsDisjointFromR31Changes":True,"currentSelectedInputMatches":intersections,
"register":{"originalR30PrefixBytes":206214,"R31Bytes":208953,"R31AppendBytes":2739,"R33AppendBytes":len(ap),"mustRetainR31AndAppendOwnOnce":True,"prospectiveCombinedBytes":len(reg31)+len(ap),"notAnIntegrationOrRefMutation":True},
"meaning":"Reuses accepted actual R31 publication; no semantic or whole-composition replay."}
for p,d in seen.items():
    b=Path(p).read_bytes();assert (len(b),sha(b))==(d["bytes"],d["sha256"]),("changed during peer",p)
proof={"schema":"independent-complete-original-citation-comparison-source-and-publication-peer-r33/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"reviewer":"agent-30674a23edc04dc3b3771c6d255c64dd","grantSHA256":"10c1dad1e5574e58520f27d44779d5aa7a0269974c907fdd980c2a07f7768769",
"source":product,"final":finalcommit,"sourceBytes":99095,"newMethodCount":46,"wholeInverseChains":chains,
"wholeOriginalCorePrefixExact":True,"register":{"before":clean(original[reg]),"after":clean(current[reg]),"appendBytes":len(ap),"appendSHA256":sha(ap),"exactOriginalPrefix":True},
"declarationConservation":decls,"protectedOriginals":protected,"wholeOldFixtures":oldfixtures,"newFixtures":newfixtures,"targetMembership":target,
"actualSourcePublication":{"bodyProof":bodyproof,"completeTreeProof":treeproof,"wholeOverlay":productOverlay,"originalConnectorGETBodies":5,"originalConnectorGETTrees":38},
"docsPublication":{"commit":doccommit,"bodies":docproof,"wholeOverlay":docoverlay,"actualTreeGETs":4,"retainedBaseValidationTree":vbase["sha"]},
"finalReceiptPublication":{"commit":finalcommit,"body":leafdesc,"wholeOverlay":leafoverlay,"fourDerivedVectors":True,"freshRootGET":True,"noFreshDescendantGETClaim":True},
"fullFinalBodyCount":14,"fullFinalBodyBytes":sum(x["bytes"] for x in bodyproof+docproof+[leafdesc]),
"currentR31Boundary":interface,"inputStableCount":len(seen),"allInputHashesStableBeforeAfter":True,
"checkerScope":"Static complete bytes, JSON, lexical declaration spans and canonical Git framing only; no original controller, Swift, tests, Mac, Native, Git API or Asana operation.",
"allOriginalCoreAppMountedNativeRuntime":"NOT_RUN","semanticVerdict":"separate"}
out=E/"safe/INDEPENDENT_COMPLETE_CITATION_COMPARISON_SOURCE_AND_PUBLICATION_PROOF_R33.json"
assert not out.exists()
out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"proof":descriptor(out),"status":"PASS","source":SOURCE,"final":FINAL,"inverseOperations":[x["operationCount"] for x in chains],"protected":len(protected),"oldCitationCore":20,"newMethods":[len(x["methods"]) for x in newfixtures],"assertions":[{k:x[k] for k in ("XCTAssert","XCTUnwrap","XCTFail")} for x in newfixtures],"fullFinalBodies":14,"fullFinalBytes":proof["fullFinalBodyBytes"],"runtime":"NOT_RUN"},ensure_ascii=False))
