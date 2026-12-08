#!/usr/bin/env python3
"""Independent complete-source checks only; does not invoke Swift or a Mac."""
import datetime, hashlib, json, pathlib, re, stat
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"root-source-question-study-original-peer-r1"
S=B/"source-question-study-preclaim-r1/source-r1"
seen={}
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def read(p,m=None):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes();z=p.lstat()
 assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns)
 meta={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
 if m:
  for k in ("bytes","sha256","gitBlob"):
   if k in m:assert meta[k]==m[k],(str(p),k,meta[k],m[k])
 seen[str(p)]=meta
 return b
def obj(m):return json.loads(read(m["path"],m))
ep=S/"docs/source-review-entry-r1.json"
e=json.loads(read(ep,{"bytes":24741,"sha256":"54a5496fb2b34ad5f9be00e2bc20e0d5bbe32647bb77b47f99f5e3de0b230bb9"}))
a=json.loads(read(D/"original-git-lineage-and-readback-inputs.private.json",{"bytes":51392,"sha256":"6e03f9422e647d3d2e2fb26ab01968ac8ac340399fc4b4d3b221506db20b6a2a"}))
assert a["sourceEntry"]["body"]==e
rows=[]
for i in range(1,9):rows.extend(json.loads(read(D/("full-fixed-git-bodies-part-"+str(i)+".private.json"))))
assert len(rows)==21 and len({(x["ref"],x["path"]) for x in rows})==21
gitproof=[]
for r in rows:
 b=read(r["local"],r);remote=r["content"].encode()
 assert remote==b and r["returnedGitBlob"]==r["gitBlob"]==blob(remote)
 gitproof.append({k:r[k] for k in ("kind","path","ref","bytes","sha256","gitBlob","returnedGitBlob")}|{"completeUTF8BytesEqual":True})
assert sum(r["kind"]=="product" for r in rows)==3
commits=a["gitCommits"];assert len(commits)==2
product,merge=commits
assert product["sha"]==e["fixedProductCommit"]=="257ab9c440a81b50ac7f67fa0242e3b83482bbcc"
assert [x["sha"] for x in product["parents"]]==[merge["sha"]]
assert merge["sha"]==e["normalMerge"]["commit"]=="88324958232b2125c8aee4d2d83c1db0fbdbd688"
assert [x["sha"] for x in merge["parents"]]==e["normalMerge"]["parents"]
comp,from_a,from_b=a["comparisons"]
assert comp["base"]==merge["sha"] and comp["head"]==product["sha"] and comp["ahead_by"]==1 and comp["behind_by"]==0
scope={x["repositoryPath"] for x in e["completeProductFiles"]}
assert {f["filename"] for f in comp["files"]}==scope and len(comp["files"])==3 and not comp["too_large"]
assert sorted(f["status"] for f in comp["files"])==["added","modified","modified"]
for c,p in zip([from_a,from_b],e["normalMerge"]["parents"]):
 assert c["base"]==p and c["merge_base_commit"]["sha"]==p and c["head"]==merge["sha"] and not c["too_large"]
sets=[{f["filename"] for f in c["files"]} for c in [from_a,from_b]]
assert not (sets[0]&sets[1]) and sorted(map(len,sets))==[33,44]
protected=e["completeOriginalProtectedBodies"]
assert len(protected)==15 and len(a["inheritedProtectedReadback"])==15
for r in a["inheritedProtectedReadback"]:
 assert r["ref"]==product["sha"] and r["fullUTF8Equal"] and r["returnedGitBlob"]==r["expectedGitBlob"]
 p=next(x for x in protected if x["repositoryPath"]==r["path"])
 assert p["gitBlob"]==r["expectedGitBlob"] and p["bytes"]==r["bytes"] and p["sha256"]==r["sha256"]
inv=obj(e["wholeInverse"]);conservation=obj(e["sourceConservation"]);mergeproof=obj(e["normalMerge"]["proof"])
for key in ("manifest","sourceFreeze","ownSafeOwnershipClosure","actualProductReadback","plan"):obj(e[key])
inverse=[]
for f in inv["files"]:
 original=read(f["baseline"]["path"],f["baseline"]);candidate=read(f["candidate"]["path"],f["candidate"]);v=original
 for op in f["operations"]:
  old=op["old"].encode();new=op["new"].encode()
  assert sha(v)==op["beforeSHA256"] and v.count(old)==op["count"]
  v=v.replace(old,new);assert sha(v)==op["afterSHA256"]
 assert v==candidate
 for op in reversed(f["operations"]):
  old=op["old"].encode();new=op["new"].encode()
  assert sha(v)==op["afterSHA256"] and v.count(new)==op["count"]
  v=v.replace(new,old);assert sha(v)==op["beforeSHA256"]
 assert v==original
 inverse.append({"repositoryPath":f["repositoryPath"],"baseline":f["baseline"],"candidate":f["candidate"],"operations":len(f["operations"]),"completeForwardReverseExact":True})
assert sorted(x["operations"] for x in inverse)==[2,14] and sum(x["operations"] for x in inverse)==16
core=next(f for f in inv["files"] if f["repositoryPath"].startswith("Modules/"))
v=read(core["candidate"]["path"],core["candidate"])
for op in reversed(core["operations"]):
 assert op["new"].count(op["old"])==1
 added=op["new"].replace(op["old"],"",1).encode();assert v.count(added)==1;v=v.replace(added,b"",1)
assert v==read(core["baseline"]["path"],core["baseline"])
new=inv["newFixture"];fixture=read(new["path"],new);assert fixture==new["fullUTF8"].encode() and new["originalAbsent"]
def methods(b):return re.findall(rb"(?m)^\s*func (test[A-Za-z0-9_]+)\s*\(",b)
old_methods=[]
for p in protected:
 b=read(p["path"],p);found=[x.decode() for x in methods(b)]
 assert found==p["testMethods"],p["repositoryPath"]
 old_methods.extend((p["repositoryPath"],n) for n in found)
new_methods=[x.decode() for x in methods(fixture)]
assert len(old_methods)==72 and len(set(old_methods))==72
assert new_methods==e["fixtures"]["newMethods"] and len(new_methods)==len(set(new_methods))==10
assert b"import XCTest" in fixture and b"import TorahInspectorCore" in fixture and b"@testable import PinkhaKit" in fixture
supp=e["supplementalQuestionReview"];read(supp["path"],supp)
assert conservation["oldMethodTotal"]==72 and conservation["newMethodTotal"]==10 and conservation["noCompilerOrTestRun"]
for item in e["completeProductFiles"]:read(item["candidate"]["path"],item["candidate"])
first=list(seen.values())
for m in first:read(m["path"],m)
out={"schema":"root-independent-complete-original-source-question-study-source-check/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","run":"chat-244d5457ef784b1384cfaa7e4fc4d880","status":"COMPLETE_ORIGINAL_SOURCE_MECHANICS_CLEAR_NATIVE_NOT_RUN","fixedProductCommit":product["sha"],"productParent":merge["sha"],"normalMergeParents":[x["sha"] for x in merge["parents"]],"productScope":comp["files"],"parentComparisonDisjointPathCounts":[len(s) for s in sets],"broader77PathModesAndBlobs":"Producer original-lineage proof is read and bound; Root independently checked commit parentage, all comparison paths, disjointness and every protected product contract. Root does not claim an independent full-repository tree traversal.","fullWholeFileInverses":inverse,"fullCoreOutsideTwoAdditionsExact":True,"completeFixedGitBodies":gitproof,"completeFixedGitBodyCount":21,"completeFixedGitBytes":sum(x["bytes"] for x in gitproof),"freshFullProtectedBodiesInheritedAtProductCommit":a["inheritedProtectedReadback"],"originalProtectedBodies":protected,"supplementalOriginalReview":supp,"oldFixtureMethods":72,"newFixtureMethods":new_methods,"focusedMethodTotal":82,"allOldFixturesByteExact":True,"fullStableUniqueBodies":len(first),"fullStableUniqueBytes":sum(m["bytes"] for m in first),"allInputsFullStableBeforeAfter":True,"entry":seen[str(ep)],"wholeInverse":e["wholeInverse"],"conservation":e["sourceConservation"],"normalMergeProof":e["normalMerge"]["proof"],"limitations":{"SwiftGrammar":"NOT_RUN","AppTypecheck":"NOT_RUN","Core82":"NOT_RUN","MountedSheetAndOriginalEditor":"NOT_RUN","RTLAndDevice":"NOT_RUN","Performance":"NOT_MEASURED","MacReadOrNativeInvocation":False,"CompilerOrProductExecution":False},"diagnostics":{"fullRepositoryTreeFetch":"Two read-only GitHub recursive tree requests failed Transport closed and supplied no tree evidence; purpose-built complete 3/44/33 comparisons plus all full protected product bodies were used. No security or permission bypass."}}
p=D/"root-complete-original-source-question-study-mechanical-r1.json";b=(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode();p.open("xb").write(b);assert p.read_bytes()==b
print(json.dumps({"path":str(p),"bytes":len(b),"sha256":sha(b),"fullStableUniqueBodies":len(first),"fullFixedGitBodies":21,"oldMethods":72,"newMethods":10,"Native":"NOT_RUN"}))
