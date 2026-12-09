#!/usr/bin/env python3
"""Verify the delivered source union against complete original Git objects."""
import datetime, hashlib, json, pathlib, re
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/root-current-original-product-integration-preclaim-r1")
self_bytes=pathlib.Path(__file__).read_bytes()
self_path=D/"verify-original-product-integration-r2.py"
with self_path.open("xb") as f: f.write(self_bytes)
reads=[]
def read_json(path):
    b=path.read_bytes()
    reads.append({"path":str(path),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
    return json.loads(b)
meta=read_json(D/"complete-source-integration-inputs-r2.private.json")
assert reads[-1]["sha256"]=="3738b88699d245ae8c1d15f5a489bcb1e482a2e2765c02e5663e40cb54fac048"
assert len(meta["refs"])==18 and not meta["remainingPairs"] and not meta["readErrors"] and not meta["threeSideConflicts"]
trees={}
for stem,count in [("complete-github-tree-read-part-%02d-r1.private.json",8),("complete-github-tree-extra-part-%02d-r2.private.json",12)]:
    for i in range(1,count+1):
        part=read_json(D/(stem%i))
        for sha,tree in part.items():
            assert sha not in trees
            trees[sha]=tree
def tree_sha(entries):
    body=b""
    names=set()
    for e in sorted(entries,key=lambda e:(e["path"]+("/" if e["type"]=="tree" else "")).encode("utf-8")):
        assert e["path"] not in names and "/" not in e["path"] and "\x00" not in e["path"]
        names.add(e["path"])
        assert re.fullmatch("[a-f0-9]{40}",e["sha"])
        mode=e["mode"].lstrip("0") if e["type"]=="tree" else e["mode"]
        body+=mode.encode()+b" "+e["path"].encode("utf-8")+b"\x00"+bytes.fromhex(e["sha"])
    return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\x00"+body).hexdigest()
for sha,t in trees.items():
    assert t["sha"]==sha and t["truncated"] is False and tree_sha(t["tree"])==sha,(sha,"full Git tree reconstruction")
def tuple_of(entry):
    return (entry["sha"],entry["mode"],entry["type"]) if entry else None
def lookup(tree_sha_value,path):
    entry=None
    for name in path.split("/"):
        assert tree_sha_value in trees,("unread tree",tree_sha_value,path)
        entry=next((x for x in trees[tree_sha_value]["tree"] if x["path"]==name),None)
        if entry is None:return None
        tree_sha_value=entry["sha"]
    return entry
def rewrite(old_sha,changes):
    entries={e["path"]:dict(e) for e in trees[old_sha]["tree"]} if old_sha else {}
    grouped={}
    for path,entry in changes.items():
        first,sep,rest=path.partition("/")
        if sep:grouped.setdefault(first,{})[rest]=entry
        else:
            assert entry is not None,"No source/evidence deletions"
            entries[first]={**entry,"path":first}
    for first,children in grouped.items():
        old=entries.get(first)
        assert old is None or old["type"]=="tree"
        new_sha=rewrite(old["sha"] if old else None,children)
        entries[first]={"path":first,"mode":"040000","type":"tree","sha":new_sha}
    return tree_sha(list(entries.values()))
base=meta["rootTrees"]["shared"]["sha"]
assert base=="7e6783187f03439b6b8f051845bf7778a6ca79f7"
union={};origins={};source_proofs=[];preimages=[]
for key,commit in meta["refs"].items():
    if key=="shared":continue
    rows=[x for x in meta["diffs"] if x["key"]==key]
    changes={}
    source_base=meta["sourceBases"][key]
    compare=meta["compareMetadata"][key]
    assert compare["merge_base_commit"]["sha"]==source_base["commit"]
    assert sorted(x["path"] for x in rows)==sorted(x["filename"] for x in compare["files"])
    for row in rows:
        path=row["path"];before=row["before"];after=row["after"]
        assert after and not row["typeChange"] and after["type"]=="blob"
        assert tuple_of(lookup(source_base["tree"],path))==tuple_of(before)
        assert tuple_of(lookup(meta["rootTrees"][key]["sha"],path))==tuple_of(after)
        current=lookup(base,path)
        assert tuple_of(current) in [tuple_of(before),tuple_of(after)],("three-side conflict",key,path)
        preimages.append({"source":key,"path":path,"originalBase":tuple_of(before),"currentShared":tuple_of(current),"incoming":tuple_of(after)})
        assert path not in changes
        changes[path]=after
        if path in union:assert tuple_of(union[path])==tuple_of(after),("unequal delivered overlap",path)
        union[path]=after;origins.setdefault(path,[]).append(key)
    reconstructed=rewrite(source_base["tree"],changes)
    assert reconstructed==meta["rootTrees"][key]["sha"]
    source_proofs.append({"key":key,"commit":commit,"tree":reconstructed,"mergeBase":source_base["commit"],"fullChangedLeafCount":len(changes),"completeTreeReconstructed":True})
assert len(meta["diffs"])==562 and len(union)==548
products={p:e for p,e in union.items() if not p.startswith("docs/")}
assert len(products)==61 and all(p.endswith(".swift") for p in products)
bodies=[]
for i in range(1,5):bodies.extend(read_json(D/("complete-original-product-body-part-%02d-r2.private.json"%i)))
assert len(bodies)==61 and len({x["request"]["path"] for x in bodies})==61
body_proofs=[]
for row in bodies:
    q=row["request"];r=row["result"];path=q["path"]
    assert r["encoding"]=="utf-8" and q["ref"]==meta["refs"][q["key"]]
    b=r["content"].encode("utf-8")
    blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()
    assert blob==q["sha"]==r["sha"]==products[path]["sha"],path
    body_proofs.append({"path":path,"source":q["ref"],"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":blob})
claim=read_json(D/"POSITIVE_ISOLATED_SOURCE_INTEGRATION_CLAIM_R1.json")
assert reads[-1]["sha256"]=="7c5433347558810aaa063e96db7688e8b02778ad950317f005931da4ab601418"
assert claim["refs"]==meta["refs"] and set(x["path"] for x in claim["productPaths"])==set(products)
assert claim["task"]=="1221306988257865" and claim["newNativeAuthority"] is False
duplicate_paths=[{"path":p,"sources":keys,"identicalOriginalBlob":union[p]["sha"]} for p,keys in origins.items() if len(keys)>1]
assert len(duplicate_paths)==14 and all(set(x["sources"])=={"profile","participant"} for x in duplicate_paths)
expected_tree=rewrite(base,union)
elements=[{"path":p,"mode":e["mode"],"type":e["type"],"sha":e["sha"]} for p,e in sorted(union.items())]
for item in reads:
    b=pathlib.Path(item["path"]).read_bytes()
    assert len(b)==item["bytes"] and hashlib.sha256(b).hexdigest()==item["sha256"]
out={"schema":"pinkha-original-delivered-product-integration/2","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"task":claim["task"],"branch":claim["branch"],"currentSharedCommit":meta["refs"]["shared"],"currentSharedTree":base,"completeOriginalGitTrees":len(trees),"everyOriginalGitTreeSHAReconstructed":True,"sourceCount":len(source_proofs),"sourceProofs":source_proofs,"changedLeafOccurrences":len(meta["diffs"]),"uniqueChangedLeaves":len(union),"completeProductBodies":len(body_proofs),"completeProductBytes":sum(x["bytes"] for x in body_proofs),"productBodies":body_proofs,"identicalInheritedOverlaps":duplicate_paths,"threeSidePreimageChecks":len(preimages),"threeSideConflicts":[],"removedLeaves":[],"typeChanges":[],"candidateTreeSHA":expected_tree,"originalBodiesUnmodified":True,"allOutsideScopeTreesPreserved":True,"newNativeAuthority":False,"combinedProductBuildAppSDKDeviceExportAcceptance":"NOT_RUN","sourceOwnersRetained":True,"inputFiles":reads,"checker":{"bytes":len(self_bytes),"sha256":hashlib.sha256(self_bytes).hexdigest()}}
for name,value in [("complete-original-product-integration-source-proof-r2.json",out),("exact-reviewed-source-tree-elements-r2.json",elements),("complete-three-side-preimages-r2.private.json",preimages)]:
    b=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode();p=D/name
    with p.open("xb") as f:f.write(b)
    print(json.dumps({"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}))
print(json.dumps({"actualSourceVerification":"PASS","completeTrees":len(trees),"sources":len(source_proofs),"productBodies":len(body_proofs),"productBytes":sum(x["bytes"] for x in body_proofs),"uniqueLeafChanges":len(union),"candidateTreeSHA":expected_tree,"newNativeAuthority":False,"runtime":"NOT_RUN"}))
