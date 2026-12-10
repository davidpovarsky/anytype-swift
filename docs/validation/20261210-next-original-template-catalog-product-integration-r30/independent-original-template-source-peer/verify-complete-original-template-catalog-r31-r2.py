from pathlib import Path
import base64, collections, hashlib, json, re, sys, time
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"original-template-catalog-navigation-r31"
E=B/"research-original-template-catalog-peer-r31"
S=E/"safe"
S.mkdir(exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def descriptor(p):
    p=Path(p); b=p.read_bytes()
    return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
tracked={}
def read(p):
    p=Path(p); b=p.read_bytes()
    tracked[str(p)]=(len(b),sha(b))
    return b
def load(p): return json.loads(read(p))
def checked(d):
    b=read(d["localPath"])
    assert len(b)==d["bytes"], ("bytes",d["localPath"])
    assert sha(b)==d["sha256"], ("sha256",d["localPath"])
    assert blob(b)==d["gitBlob"], ("gitBlob",d["localPath"])
    return b

# Independent Swift lexical masking and balanced complete function extraction.
# This is source accounting, not Swift parsing or compilation.
def mask_swift(s):
    n=len(s); out=list(s)
    def blank(a,z):
        for k in range(a,z):
            if s[k] not in "\r\n":out[k]=" "
    def block(i):
        j=i+2; depth=1
        while j<n and depth:
            if s.startswith("/*",j):depth+=1;j+=2
            elif s.startswith("*/",j):depth-=1;j+=2
            else:j+=1
        assert depth==0, ("unclosed comment",i)
        return j
    def string_start(i):
        j=i
        while j<n and s[j]=="#":j+=1
        if j<n and s[j]=='"':return j-i, 3 if s.startswith('"""',j) else 1
        return None
    def group(i):
        depth=1;j=i+1
        while j<n and depth:
            st=string_start(j)
            if st:j=string(j,*st)
            elif s.startswith("//",j):
                z=s.find("\n",j);j=n if z<0 else z
            elif s.startswith("/*",j):j=block(j)
            elif s[j]=="(":depth+=1;j+=1
            elif s[j]==")":depth-=1;j+=1
            else:j+=1
        assert depth==0, ("unclosed interpolation",i)
        return j
    def string(i,h,q):
        j=i+h+q; end='"'*q+'#'*h; escape='\\'+'#'*h
        while j<n:
            if s.startswith(end,j):return j+len(end)
            if s.startswith(escape,j):
                z=j+len(escape)
                if z<n and s[z]=="(":j=group(z)
                else:j=min(n,z+1)
            else:j+=1
        raise AssertionError(("unclosed string",i))
    i=0
    while i<n:
        st=string_start(i)
        if st:
            j=string(i,*st);blank(i,j);i=j
        elif s.startswith("//",i):
            j=s.find("\n",i);j=n if j<0 else j;blank(i,j);i=j
        elif s.startswith("/*",i):
            j=block(i);blank(i,j);i=j
        else:i+=1
    return "".join(out)

def functions(b):
    s=b.decode(); m=mask_swift(s); rows=[]
    for f in re.finditer(r"\bfunc\s+([A-Za-z_][A-Za-z_0-9]*|==)\s*(?=[(<])",m):
        a=f.start(); brace=m.find("{",f.end())
        if brace<0:continue
        between=m[f.end():brace]
        if "}" in between or re.search(r"\b(?:func|struct|class|extension|protocol)\b",between):continue
        depth=1; z=brace+1
        while z<len(m) and depth:
            if m[z]=="{":depth+=1
            elif m[z]=="}":depth-=1
            z+=1
        assert depth==0,("unbalanced function",f.group(1))
        value=s[a:z].encode()
        rows.append({"name":f.group(1),"bytes":len(value),"sha256":sha(value),
                     "body":value,"start":a,"end":z})
    return rows
def shortfun(r):return {k:r[k] for k in ("name","bytes","sha256")}

inverse=load(D/"docs/WHOLE_SEVEN_SWIFT_AND_REGISTER_FORWARD_REVERSE_R1.json")
freeze=load(D/"docs/COMPLETE_SOURCE_FREEZE_AND_CONSERVATION_R1.json")
contracts=load(D/"docs/EXACT_PROTECTED_ORIGINAL_CONTRACTS_AND_HELPERS_R1.json")
fixtures=load(D/"docs/EXACT_47_ORIGINAL_MODEL_CATALOG_FIXTURE_METHODS_R1.json")
assert inverse["base"]==freeze["base"]=="1da0b5c97818fcb1f341c67c7db5f4ec4b2b3539"
chains=[]; bodies={}
for c in inverse["chains"]:
    before=checked(c["before"]) if c["before"] else b""
    after=checked(c["after"]); bodies[c["path"]]=after
    al=before.decode().splitlines(True); bl=after.decode().splitlines(True)
    ops=c["operations"]; oa=ob=0
    for o in ops:
        a,z,u,v=o["oldStart"],o["oldEnd"],o["newStart"],o["newEnd"]
        assert 0<=oa<=a<=z<=len(al) and 0<=ob<=u<=v<=len(bl), ("operation ordering",c["path"])
        assert "".join(al[a:z])==o["before"],("operation original",c["path"],a,z)
        assert "".join(bl[u:v])==o["after"],("operation successor",c["path"],u,v)
        assert al[oa:a]==bl[ob:u],("unlisted unchanged span",c["path"],oa,a,ob,u)
        oa,ob=z,v
    assert al[oa:]==bl[ob:],("unlisted suffix",c["path"])
    fw=al[:]
    for o in reversed(ops):fw[o["oldStart"]:o["oldEnd"]]=o["after"].splitlines(True)
    rv=bl[:]
    for o in reversed(ops):rv[o["newStart"]:o["newEnd"]]=o["before"].splitlines(True)
    assert "".join(fw).encode()==after and "".join(rv).encode()==before,("whole inverse",c["path"])
    chains.append({"path":c["path"],"before":c["before"],"after":c["after"],
        "operations":len(ops),"fullForwardExact":True,"fullReverseExact":True,
        "everyOutsideSpanExact":True})
assert len(chains)==8
assert [c["operations"] for c in chains]==[6,2,5,2,1,1,1,1]
register=inverse["chains"][-1]; prefix=checked(register["before"]); successor=bodies[register["path"]]
assert successor.startswith(prefix) and len(prefix)==198714 and len(successor)-len(prefix)==3774
# Complete functions, not selected lines.
function_proofs=[]
for c,decl in zip(inverse["chains"][:4],freeze["oldFunctionConservation"]):
    a=functions(checked(c["before"]));b=functions(checked(c["after"]))
    reported=collections.Counter((v["name"],v["bytes"],v["sha256"]) for v in decl["oldCompleteFunctions"])
    actual=collections.Counter((v["name"],v["bytes"],v["sha256"]) for v in a)
    assert reported==actual,("old lexical function inventory",c["path"],len(actual),len(reported))
    new=collections.Counter((v["name"],v["bytes"],v["sha256"]) for v in b)
    assert all(new[k]>=v for k,v in actual.items()),("changed original named function",c["path"])
    function_proofs.append({"path":c["path"],"oldNamedFunctions":len(a),"currentNamedFunctions":len(b),
        "allOldWholeFunctionsExact":True,"oldCompleteDescriptors":[shortfun(v) for v in a]})
assert sum(x["oldNamedFunctions"] for x in function_proofs)==74
protected=[]
for d in contracts["protected"]:
    b=checked(d);protected.append({**d,"fullBodyExact":True})
assert len(protected)==36
prior=[]
for d in contracts["priorFixtures"]:
    b=checked(d);fs=[f for f in functions(b) if f["name"].startswith("test")]
    assert [shortfun(f) for f in fs]==d["methods"],("old methods",d["path"])
    assert len(fs)==d["count"]
    prior.append({"path":d["path"],"localPath":d["localPath"],"bytes":len(b),"sha256":sha(b),
        "gitBlob":blob(b),"methods":[shortfun(f) for f in fs],"count":len(fs),"wholeFixtureAndHelpersExact":True})
assert [x["count"] for x in prior]==[32,18,20,18,20]
new_fixtures=[]
for d in fixtures["fixtures"]:
    b=checked(d);fs=[f for f in functions(b) if f["name"].startswith("test")]
    assert [shortfun(f) for f in fs]==d["methods"],("new methods",d["path"])
    assert len(fs)==d["count"]
    masked=mask_swift(b.decode())
    counts={"XCTAssert":len(re.findall(r"\bXCTAssert\w*\s*\(",masked)),
            "XCTUnwrap":len(re.findall(r"\bXCTUnwrap\s*\(",masked)),
            "XCTFail":len(re.findall(r"\bXCTFail\s*\(",masked))}
    assert counts["XCTAssert"]==d["XCTAssertCalls"] and counts["XCTUnwrap"]==d["XCTUnwrapCalls"]
    new_fixtures.append({"path":d["path"],"localPath":d["localPath"],"bytes":len(b),
         "sha256":sha(b),"gitBlob":blob(b),"methods":[shortfun(f) for f in fs],"count":len(fs),
         "assertions":counts,"execution":"NOT_RUN"})
assert [x["count"] for x in new_fixtures]==[17,18,12]
# Full immutable publication with exact Git tree object framing.
def tree_oid(entries):
    entries=sorted(entries,key=lambda x:x["path"].encode()+ (b"/" if x["type"]=="tree" else b""))
    data=b""
    for x in entries:
        mode=x["mode"].lstrip("0")
        assert "/" not in x["path"] and "\0" not in x["path"]
        data+=mode.encode()+b" "+x["path"].encode()+b"\0"+bytes.fromhex(x["sha"])
    return hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest()
tree_checks={}
def trees(rows):
    out={}
    for t in rows:
        r=t["actualResponse"];assert not r.get("truncated",False)
        assert r["sha"]==t["expectedSHA"]==tree_oid(r["tree"]),("tree object",t["prefix"])
        assert t["prefix"] not in out
        out[t["prefix"]]=r
        tree_checks[(t["prefix"],r["sha"])]=len(r["tree"])
    for p,r in out.items():
        if p:
            parent,name=p.rsplit("/",1) if "/" in p else ("",p)
            if parent in out:
                matches=[x for x in out[parent]["tree"] if x["path"]==name]
                assert len(matches)==1 and matches[0]["type"]=="tree" and matches[0]["sha"]==r["sha"],("tree edge",p)
    return out
def resolve(m,path):
    parts=path.split("/");prefix=""
    for i,part in enumerate(parts):
        if prefix not in m:return None
        rows=[x for x in m[prefix]["tree"] if x["path"]==part]
        if not rows:return None
        assert len(rows)==1
        row=rows[0]
        if i==len(parts)-1:return row
        assert row["type"]=="tree"
        prefix=prefix+"/"+part if prefix else part
    return None
def diff_trees(a,b,prefix=""):
    ar=a.get(prefix);br=b.get(prefix);assert ar and br,("missing diff tree",prefix)
    am={x["path"]:x for x in ar["tree"]};bm={x["path"]:x for x in br["tree"]}
    changed=[]
    for name in sorted(set(am)|set(bm)):
        x=am.get(name);y=bm.get(name);path=f"{prefix}/{name}" if prefix else name
        sig=lambda r:None if r is None else (r["mode"],r["type"],r["sha"])
        if sig(x)==sig(y):continue
        if x and y and x["type"]==y["type"]=="tree":
            changed+=diff_trees(a,b,path)
        elif not x and y and y["type"]=="tree":
            def added(p):
                assert p in b,("missing new subtree",p)
                result=[]
                for r in b[p]["tree"]:
                    q=p+"/"+r["path"]
                    result+=added(q) if r["type"]=="tree" else [q]
                return result
            changed+=added(path)
        else:changed.append(path)
    return changed

source_packet=load(D/"publication/COMPLETE_ACTUAL_EIGHT_SOURCE_BODY_AND_15_TREE_PACKET_R1.private.json")
final_packet=load(D/"publication/COMPLETE_ACTUAL_FINAL_16_BODY_17_TREE_PACKET_R1.private.json")
product="6547a435713059c9a929bbc20f3ce44b757af1a4"
final="92757a957f9798ac6db7ad5ffd047bfe212783a2"
base="1da0b5c97818fcb1f341c67c7db5f4ec4b2b3539"
pt=trees(source_packet["trees"]);bt=trees(source_packet["baseTrees"])
ft=trees(final_packet["trees"]);fb=trees(final_packet["originalBaseTrees"])
for key in set(bt)&set(fb): assert bt[key]["sha"]==fb[key]["sha"]
for key in set(pt)&set(ft):
    # Actual descendants change only docs ancestry; every source subtree stays exact.
    if not(key=="" or key.startswith("docs")):assert pt[key]["sha"]==ft[key]["sha"]
assert source_packet["actualCommit"]["sha"]==product==source_packet["actualRef"]["object"]["sha"]
assert [x["sha"] for x in source_packet["actualCommit"]["parents"]]==[base]
assert source_packet["actualCommit"]["tree"]["sha"]==pt[""]["sha"]=="867200ed569021040f47f7c14a506bba4b171bd2"
assert final_packet["actualCommit"]["sha"]==final==final_packet["actualRef"]["object"]["sha"]
assert [x["sha"] for x in final_packet["actualCommit"]["parents"]]==[product]
assert final_packet["actualCommit"]["tree"]["sha"]==ft[""]["sha"]=="e1d5616a5ff2eca4faa36bf5e61f6c1288d18357"
assert final_packet["sourceActualCommit"]==source_packet["actualCommit"]
def verify_files(packet,tm,expected):
    result=[]
    for f in packet["files"]:
        r=f["actualResponse"]
        b=base64.b64decode(r["content"]) if r["encoding"]=="base64" else r["content"].encode()
        assert r["encoding"] in ("base64","utf-8")
        assert b==f["fullUTF8"].encode(),("full retained body",f["repositoryPath"])
        assert len(b)==f["bytes"] and sha(b)==f["sha256"] and blob(b)==f["gitBlob"]==r["sha"]
        leaf=resolve(tm,f["repositoryPath"])
        assert leaf and leaf["mode"]=="100644" and leaf["type"]=="blob" and leaf["sha"]==blob(b)
        if f["repositoryPath"] in bodies:
            assert b==bodies[f["repositoryPath"]]
        else:
            local=D/"docs"/Path(f["repositoryPath"]).name
            assert read(local)==b,("full local docs",f["repositoryPath"])
        result.append({"path":f["repositoryPath"],"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),
            "actualSourceRef":f["actualSourceRef"],"completeRetainedConnectorBodyExact":True,
            "canonicalLeafExact":True})
    assert len(result)==expected
    return result
sf=verify_files(source_packet,pt,8);ff=verify_files(final_packet,ft,16)
assert sum(x["bytes"] for x in sf)==326097 and sum(x["bytes"] for x in ff)==523752
changes=diff_trees(bt,pt)
assert set(changes)==set(bodies) and len(changes)==8,("product leaf scope",changes)
# The source commit leaves docs/validation unchanged. The final packet retains
# its complete original base vector; bind that exact vector to the actual
# source parent entry before comparing the docs-only continuation.
pt_docs=dict(pt)
source_docs_reuse=[]
for p,r in sorted(fb.items(),key=lambda kv:kv[0].count("/")):
    if p not in pt_docs:
        link=resolve(pt_docs,p)
        if link and link["type"]=="tree" and link["sha"]==r["sha"]:
            pt_docs[p]=r
            source_docs_reuse.append({"prefix":p,"sha":r["sha"],"qualification":"unchanged original base vector bound to actual source ancestor entry"})
docs_changes=diff_trees(pt_docs,ft)
assert set(docs_changes)=={x["path"] for x in ff if x["path"] not in bodies} and len(docs_changes)==8
protected_current=[]
for d in contracts["protected"]+contracts["priorFixtures"]:
    # Full scoped tree delta independently proves all paths outside the 8-leaf overlay retained.
    assert d["path"] not in changes
    a=resolve(bt,d["path"]);b=resolve(pt,d["path"]);c=resolve(ft,d["path"])
    if a is not None:
        assert b and c and a["sha"]==b["sha"]==c["sha"]==d["gitBlob"],("protected current tree",d["path"])
        kind="full leaf in retained base/product/final tree vectors"
    else:
        kind="full body original pin retained; exact complete 8-leaf tree delta excludes this path"
    protected_current.append({"path":d["path"],"gitBlob":d["gitBlob"],"qualification":kind})
# Verify all inspected bodies are stable at the end; no original is written by this checker.
for p,(n,h) in tracked.items():
    b=Path(p).read_bytes();assert len(b)==n and sha(b)==h,("body changed during independent review",p)
out={
 "schema":"pinkha-independent-original-template-catalog-complete-source-and-publication-peer/1",
 "atUTC":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
 "reviewer":"agent-30674a23edc04dc3b3771c6d255c64dd",
 "grantSHA256":"fe58bf532c56fb5e2d8e224dfeaf912cd1eaeb2649ae2a1a653154a08e35be97",
 "base":base,"product":product,"productTree":pt[""]["sha"],"final":final,"finalTree":ft[""]["sha"],
 "conclusion":"COMPLETE_SOURCE_MECHANICS_AND_RETAINED_PUBLICATION_PASS",
 "swiftBodies":[c["after"] for c in chains[:-1]],"swiftBytes":123609,
 "wholeInverseChains":chains,"operationCounts":[c["operations"] for c in chains],
 "wholeNamedFunctionConservation":function_proofs,"oldNamedFunctions":74,
 "protectedOriginalBodies":protected,"protectedCount":36,"protectedCurrentScope":protected_current,
 "priorWholeFixtures":prior,"priorMethods":108,"priorMethodSplit":[50,58],
 "newFixtures":new_fixtures,"newMethods":47,
 "newAssertionCounts":{k:sum(f["assertions"][k] for f in new_fixtures) for k in ("XCTAssert","XCTUnwrap","XCTFail")},
 "register":{"prefixBytes":198714,"prefixSHA256":sha(prefix),"appendixBytes":3774,"currentBytes":len(successor),"currentSHA256":sha(successor),"exactAppendOnly":True},
 "publication":{"sourcePacket":descriptor(D/"publication/COMPLETE_ACTUAL_EIGHT_SOURCE_BODY_AND_15_TREE_PACKET_R1.private.json"),
    "finalPacket":descriptor(D/"publication/COMPLETE_ACTUAL_FINAL_16_BODY_17_TREE_PACKET_R1.private.json"),
    "sourceFiles":sf,"finalFiles":ff,"sourceBytes":326097,"finalBytes":523752,
    "sourceActualTrees":len(pt),"sourceBaseTrees":len(bt),"finalCurrentVectors":len(ft),
    "finalOriginalBaseVectors":len(fb),"distinctCanonicalTreeObjects":len(tree_checks),
    "treeObjects":[{"prefix":p,"sha":h,"entries":n} for (p,h),n in sorted(tree_checks.items())],
    "productChangedLeaves":changes,"docsOnlyChangedLeaves":docs_changes,
    "sourceFinalSameBlobReuse":True,"freshPeerFullHTTPBodyFetch":False,"sourceUnchangedDocsVectorReuse":source_docs_reuse,
    "qualification":"Complete original retained normalized connector bodies and tree vectors; 8 source bodies actually read at source and bound unchanged at final, 8 docs actually read at final. No new independent HTTP-body fetch is claimed."},
 "stableWholeInputBodies":[{"path":p,"bytes":n,"sha256":h} for p,(n,h) in sorted(tracked.items())],
 "stableWholeInputCount":len(tracked),
 "scope":"Only this independent checker and own review evidence written. No author source, Git, Asana or original control changes.",
 "execution":{"Swift":"NOT_RUN","App47":"NOT_RUN","priorApp108":"NOT_RUN","Native":"NOT_RUN","mounted":"NOT_RUN","device":"NOT_RUN","RTL":"NOT_RUN","keyboard":"NOT_RUN","VoiceOver":"NOT_RUN","CI":"NOT_RUN"},
 "limits":"Lexical function accounting and full byte/tree inverse checks do not establish Swift compilation or Apple runtime acceptance."
}
target=S/"INDEPENDENT_COMPLETE_TEMPLATE_CATALOG_SOURCE_AND_PUBLICATION_PROOF_R1.json"
assert not target.exists(),"sealed result already exists"
target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"result":descriptor(target),"chains":len(chains),"operations":sum(c["operations"] for c in chains),"oldFunctions":74,"priorMethods":108,"newMethods":47,"newAssertions":out["newAssertionCounts"],"canonicalTrees":len(tree_checks),"stableInputs":len(tracked),"status":out["conclusion"]},indent=2))
