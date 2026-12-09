#!/usr/bin/env python3
"""Independent complete Git-object and body conservation review; source only."""
import collections, datetime, hashlib, json, pathlib, re
B = pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D = B / "root-current-original-product-integration-preclaim-r1"
E = B / "engine-current-product-integration-original-source-peer-r1"
SHARED = "83eac610282470663ef9ae493070ee4576f07d49"
TARGET = "ddec5601777033d13fba8bb8cb0447c8062e53dc"
TARGET_TREE = "8498b359a5f71e57d2900c86f1faee726618a04f"
EXPECTED = {
 "bookmark":"9ed679cc3f1105461fb94f28e1856052c6f62d6f",
 "comparison":"dd865487ca7e6787305f5f113c3af2419880f4b5",
 "core18":"35e0aa95b29609236a24b556eeb492986a0d8227",
 "core18product":"a8908fa3d9cf28e3f211a118cc9a00605e49e8c7",
 "core40":"0af837576d9632f208adab56ce87892be64113cc",
 "cross":"d8a276dbbc4de71e8243bbe016ebcda12d88bc3a",
 "docx":"8eee708d2ce928dce3024623116681f9a0fd1ac7",
 "filelimits":"e9c5c7d05fd7b66eda1ce9574b584b647857dc0b",
 "p2p":"6e6664eb14f09298b97408aa7fd6e0d91f3cccb7",
 "participant":"941c8b3df0a6cbf1312e2d7e3bdaff70da540db4",
 "profile":"1c9bc4b3d3e64b0c39a9957e4b9e4a618e8fa4db",
 "property":"4b46e3a7ea7b1eb4a2b6c76468802e42177d5a0f",
 "question":"bfc0d0213efb032105d0138109daff787e969f0b",
 "syncstatus":"ce927e849f5ff6feaaf7bf1ba7537ea37e6e6ee9",
 "taskstream":"9814137d01da38b46b20e7fe2f5425186a6a3105",
 "treeSubscription":"18e885762133ca050718943d2b1060f224e1f655",
 "unread":"a07d5df3c72fd7b53038c4397666c9a233113cce",
}
reads = []
def sha(b): return hashlib.sha256(b).hexdigest()
def git_id(kind, body):
    return hashlib.sha1(kind + b" " + str(len(body)).encode() + b"\0" + body).hexdigest()
def read(path, expected=None):
    a = path.stat(); data = path.read_bytes(); b = path.stat()
    assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns),str(path)
    digest=sha(data)
    if expected: assert digest==expected,(str(path),digest)
    reads.append({"path":str(path),"bytes":len(data),"sha256":digest,"stable":True})
    return data
def read_json(path, expected=None): return json.loads(read(path,expected))
def fingerprint(e):
    return None if e is None else (e["sha"],e["mode"],e["type"])
def tuple_json(e):
    value=fingerprint(e)
    return list(value) if value is not None else None
def tree_id(entries):
    ordered=sorted(entries,key=lambda e:(e["path"]+("/" if e["type"]=="tree" else "")).encode("utf-8"))
    parts=[]; names=set()
    for e in ordered:
        n=e["path"]
        assert n and n not in names and n not in (".","..") and "/" not in n and "\0" not in n
        names.add(n)
        assert re.fullmatch(r"[0-9a-f]{40}",e["sha"])
        assert e["type"] in ("tree","blob","commit")
        mode=e["mode"].lstrip("0") if e["type"]=="tree" else e["mode"]
        parts.append(mode.encode()+b" "+n.encode("utf-8")+b"\0"+bytes.fromhex(e["sha"]))
    return git_id(b"tree",b"".join(parts))
current=read_json(E/"fresh-authority-and-commit-objects-r1.private.json",
 "940697282f36cd9d9d07358516360457758d9edace3d4ef9f64be0d4322dbe09")
claim=read_json(D/"POSITIVE_ISOLATED_SOURCE_INTEGRATION_CLAIM_R1.json",
 "7c5433347558810aaa063e96db7688e8b02778ad950317f005931da4ab601418")
inputs=read_json(D/"complete-source-integration-inputs-r2.private.json",
 "3738b88699d245ae8c1d15f5a489bcb1e482a2e2765c02e5663e40cb54fac048")
author=read_json(D/"complete-original-product-integration-source-proof-r2.json",
 "71130a09ecaab34478e3121e20a6ffd3bc737a381b73ab0da9e1a644bd71b372")
root_readback=read_json(D/"complete-integrated-source-public-readback-r1.json",
 "36d4796540791cf0bd52c1ad0cede4d2e7be4b9b83f2243e360b692d141e837c")
assert current["task"]["data"]["gid"]==claim["task"]=="1221306988257865"
assert current["peerOwner"]["Native"]==0 and claim["newNativeAuthority"] is False
assert current["actualSharedRef"]["object"]["sha"]==SHARED
assert current["actualIntegrationCommit"]["sha"]==TARGET
assert current["actualIntegrationCommit"]["tree"]["sha"]==TARGET_TREE
assert current["actualIntegrationRef"]["object"]["sha"]==TARGET
parents=[p["sha"] for p in current["actualIntegrationCommit"]["parents"]]
assert len(parents)==len(set(parents))==18 and parents[0]==SHARED
assert set(parents[1:])==set(EXPECTED.values())
assert inputs["refs"]==claim["refs"]==dict(EXPECTED,shared=SHARED)
fresh_commits={x["key"]:x["commit"] for x in current["sourceCommits"]}
fresh_compares={x["key"]:x for x in current["freshCompareMetadata"]}
assert set(fresh_commits)==set(fresh_compares)==set(EXPECTED)

catalog={}
producer_expected={x["path"]:x for x in author["inputFiles"]}
for pattern,count in (("complete-github-tree-read-part-%02d-r1.private.json",8),
                      ("complete-github-tree-extra-part-%02d-r2.private.json",12)):
    for number in range(1,count+1):
        path=D/(pattern%number)
        part=read_json(path,producer_expected[str(path)]["sha256"])
        for identity,obj in part.items():
            assert identity not in catalog
            assert obj["sha"]==identity and obj["truncated"] is False
            assert tree_id(obj["tree"])==identity
            catalog[identity]=obj
assert len(catalog)==307
derived={}
def children(identity):
    if identity is None:return {}
    obj=catalog.get(identity) or derived.get(identity)
    assert obj is not None,("Missing complete tree",identity)
    return {x["path"]:x for x in obj["tree"]}
def difference(old,new,prefix=""):
    if old==new:return {}
    a,b=children(old),children(new)
    out={}
    for name in sorted(set(a)|set(b)):
        left,right=a.get(name),b.get(name)
        if fingerprint(left)==fingerprint(right):continue
        path=prefix+name
        assert right is not None,("Deletion",path)
        if left is not None:assert left["type"]==right["type"],("Type change",path)
        if right["type"]=="tree":
            out.update(difference(left["sha"] if left else None,right["sha"],path+"/"))
        else:
            assert right["type"]=="blob",("Unexpected changed gitlink",path)
            assert right["mode"]=="100644",("Unexpected changed mode",path)
            out[path]=(left,right)
    return out
def resolve(identity,path):
    node=None
    for part in path.split("/"):
        node=children(identity).get(part)
        if node is None:return None
        identity=node["sha"]
    return node
def apply(identity,edits):
    old=children(identity)
    result={name:dict(item) for name,item in old.items()}
    folders=collections.defaultdict(dict)
    for full,leaf in edits.items():
        name,separator,rest=full.partition("/")
        if separator:folders[name][rest]=leaf
        else:result[name]={"path":name,"mode":leaf["mode"],"type":leaf["type"],"sha":leaf["sha"]}
    for name,patches in folders.items():
        previous=old.get(name)
        assert previous is None or previous["type"]=="tree"
        child=apply(previous["sha"] if previous else None,patches)
        result[name]={"path":name,"mode":"040000","type":"tree","sha":child}
    items=list(result.values()); digest=tree_id(items)
    derived[digest]={"sha":digest,"tree":items,"truncated":False}
    return digest

base_tree=inputs["rootTrees"]["shared"]["sha"]
assert base_tree=="7e6783187f03439b6b8f051845bf7778a6ca79f7"
union={}; origins=collections.defaultdict(list); per_source=[]; all_preimages=[]
independent_diffs={}
for key,commit in sorted(EXPECTED.items()):
    raw_commit=fresh_commits[key]; comp=fresh_compares[key]
    assert raw_commit["sha"]==commit
    target_tree=raw_commit["tree"]["sha"]
    assert target_tree==inputs["rootTrees"][key]["sha"]
    original_base=inputs["sourceBases"][key]
    expected_base="ea0e5a6933b84704b931cc100fdf966cc6fe8d07" if key=="taskstream" else SHARED
    assert original_base["commit"]==comp["mergeBase"]==expected_base
    assert comp["baseCommit"]==SHARED
    if key=="taskstream":assert comp["status"]=="diverged"
    else:assert comp["status"]=="ahead"
    delta=difference(original_base["tree"],target_tree)
    independent_diffs[key]=delta
    listed={x["path"]:x for x in inputs["diffs"] if x["key"]==key}
    assert set(delta)==set(listed)=={x["path"] for x in comp["files"]}
    for path,(before,after) in delta.items():
        assert fingerprint(before)==fingerprint(listed[path]["before"])
        assert fingerprint(after)==fingerprint(listed[path]["after"])
        assert listed[path]["typeChange"] is False
        remote_file=next(x for x in comp["files"] if x["path"]==path)
        assert remote_file["gitBlob"]==after["sha"]
        assert remote_file["status"]==("modified" if before else "added")
        shared=resolve(base_tree,path)
        assert fingerprint(shared) in (fingerprint(before),fingerprint(after)),("Stale preimage",key,path)
        all_preimages.append({"source":key,"path":path,"originalBase":tuple_json(before),
                              "currentShared":tuple_json(shared),"incoming":tuple_json(after)})
        if path in union:assert fingerprint(union[path])==fingerprint(after),("Unequal overlap",path)
        union[path]=after
        origins[path].append(key)
    rebuilt=apply(original_base["tree"],{p:x[1] for p,x in delta.items()})
    assert rebuilt==target_tree
    per_source.append({"source":key,"commit":commit,"genuineMergeBase":expected_base,
                       "tree":target_tree,"independentlyDerivedChanges":len(delta),
                       "wholeSourceTreeRebuilt":True})
assert sum(len(x) for x in independent_diffs.values())==562 and len(union)==548
old_preimages=read_json(D/"complete-three-side-preimages-r2.private.json",
 "7755bdbaaf0c5203744fcf972da25751440f2e1089415c160eb48cc0c8c0cf5d")
index=lambda rows:{(x["source"],x["path"]):x for x in rows}
assert len(index(all_preimages))==len(all_preimages)==562
assert index(all_preimages)==index(old_preimages)
elements=read_json(D/"exact-reviewed-source-tree-elements-r2.json",
 "eaf4aa2aef1d44d969ae742052e264d1399f19bd1801b5c6867bd1757077585d")
expected_elements=[{"path":p,"mode":r["mode"],"type":r["type"],"sha":r["sha"]} for p,r in sorted(union.items())]
assert elements==expected_elements
rebuilt_target=apply(base_tree,union)
assert rebuilt_target==TARGET_TREE
actual_changes=difference(base_tree,rebuilt_target)
assert set(actual_changes)==set(union)
assert all(fingerprint(after)==fingerprint(union[path]) for path,(_,after) in actual_changes.items())
assert tree_id(children(rebuilt_target).values())==TARGET_TREE
duplicates=[{"path":p,"sources":owners,"gitBlob":union[p]["sha"]}
            for p,owners in sorted(origins.items()) if len(owners)>1]
assert len(duplicates)==14 and all(set(x["sources"])=={"profile","participant"} for x in duplicates)

products={p:r for p,r in union.items() if not p.startswith("docs/")}
assert len(products)==61 and all(p.endswith(".swift") for p in products)
assert {x["path"] for x in claim["productPaths"]}==set(products)
original_bodies={}
for number in range(1,5):
    path=D/("complete-original-product-body-part-%02d-r2.private.json"%number)
    for row in read_json(path,producer_expected[str(path)]["sha256"]):
        request,result=row["request"],row["result"]
        name=request["path"]; data=result["content"].encode("utf-8")
        assert name not in original_bodies and name in products
        assert request["ref"]==EXPECTED[request["key"]]
        assert git_id(b"blob",data)==result["sha"]==request["sha"]==products[name]["sha"]
        assert result["encoding"]=="utf-8"
        original_bodies[name]=data
fresh={}
for number in range(1,6):
    for row in read_json(E/("fresh-complete-integration-product-bodies-part-%02d-r1.private.json"%number)):
        name=row["path"]; data=row["response"]["content"].encode("utf-8")
        assert name not in fresh and row["response"]["encoding"]=="utf-8"
        assert git_id(b"blob",data)==row["response"]["sha"]==products[name]["sha"]
        assert data==original_bodies[name],("Integrated complete body differs",name)
        fresh[name]=data
assert set(fresh)==set(original_bodies)==set(products)
assert sum(map(len,fresh.values()))==1053881
body_rows=[{"path":p,"bytes":len(b),"sha256":sha(b),"gitBlob":git_id(b"blob",b),
            "sources":origins[p],"originalAndFreshIntegratedBodiesEqual":True}
           for p,b in sorted(fresh.items())]
assert sorted((x["path"],x["bytes"],x["sha256"],x["gitBlob"]) for x in body_rows)==sorted((x["path"],x["bytes"],x["sha256"],x["gitBlob"]) for x in author["productBodies"])
excluded=[
 "Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesStorage.swift",
 "AnytypeTests/Services/CrossSpaceTypesStorageLifecycleTests.swift",
 "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXQuotePresentationTests.swift",
 "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourceComparisonTests.swift"]
assert not(set(excluded)&set(union))
assert not any(p.endswith((".pbxproj","Package.swift","Package.resolved","Podfile","Podfile.lock",".entitlements",".xcconfig")) for p in union)
assert not any(p.startswith(("Anytype/Sources/ServiceLayer/Auth/",
 "Anytype/Sources/ServiceLayer/SubscriptionsToggler/",
 "Modules/ProtobufMessages/","Anytype/Sources/Generated/")) for p in products)
assert "Anytype/Sources/ServiceLayer/ServicesDI.swift" not in products
for r in reads:
    now=pathlib.Path(r["path"]).read_bytes()
    assert len(now)==r["bytes"] and sha(now)==r["sha256"],("Original changed during review",r["path"])
out={"schema":"engine-independent-complete-original-integration-source/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"task":claim["task"],
 "integrationCommit":TARGET,"integrationTree":TARGET_TREE,"actualOrderedParents":parents,
 "freshSharedCommit":SHARED,"currentSourceOwnershipRetained":True,
 "fullAuthenticatedGitTreeObjects":len(catalog),"allTreeObjectIDsReconstructed":True,
 "sourceTreeProofs":per_source,"independentlyDerivedLeafOccurrences":562,
 "uniqueChangedLeaves":len(union),"exact548ReviewedElements":True,
 "threeSidePreimagesCompared":len(all_preimages),"sourceCurrentIncomingConflicts":[],
 "taskStreamOriginalMergeBase":"ea0e5a6933b84704b931cc100fdf966cc6fe8d07",
 "taskStreamOriginalChanges":[{"path":p,"old":tuple_json(a),"new":tuple_json(b)}
                            for p,(a,b) in sorted(independent_diffs["taskstream"].items())],
 "identicalInheritedProfileDuplicates":duplicates,
 "rebuiltIntegratedTreeMatchesFreshGit":True,"rootEntryCount":len(children(rebuilt_target)),
 "outsideUnionEntireSubtreesPreserved":True,"deletions":[],"typeChanges":[],
 "completeProductBodies":len(fresh),"completeProductBytes":sum(map(len,fresh.values())),
 "productBodies":body_rows,"allFreshIntegratedBodiesByteExact":True,
 "sourceFixturesCopiedWhole":True,"excludedFutureProductPaths":excluded,
 "AppProjectPackagePinsSigningProviderAuthContractsChanged":False,
 "docsLeavesIdentityConserved":len(union)-len(products),
 "docsSemanticReaudit":"Not claimed: pre-existing docs are conserved by complete Git tree/blob identity.",
 "retainedOriginalReads":reads,"reviewerSource":dict(path=str(pathlib.Path(__file__)),bytes=len(pathlib.Path(__file__).read_bytes()),sha256=sha(pathlib.Path(__file__).read_bytes())),
 "newNativeAuthority":False,"sourceDiskMiB":64,"sourceRAMMiB":256,
 "combinedSwiftBuildAppSDKNativeDeviceExportAcceptance":"NOT_RUN",
 "scope":"Integration identity, ownership and source conservation; no reexecution or replacement of individual product peers."}
target=E/"independent-complete-original-integration-mechanical-review-r1.json"
data=(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
with target.open("xb") as f:f.write(data)
print(json.dumps({"proof":str(target),"bytes":len(data),"sha256":sha(data),"trees":len(catalog),
 "completeProductBodies":len(fresh),"productBytes":sum(map(len,fresh.values())),
 "uniqueChangedLeaves":len(union),"actualOrderedParents":len(parents),
 "tree":rebuilt_target,"SwiftAppNative":"NOT_RUN"}))
