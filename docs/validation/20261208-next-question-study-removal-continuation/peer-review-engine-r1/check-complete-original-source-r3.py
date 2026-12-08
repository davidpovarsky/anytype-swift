import json, hashlib, pathlib, datetime, re, os
E=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-question-study-removal-source-peer-r1")
P=json.loads((E/"complete-independent-public-bodies-r1.json").read_text())
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def meta(p):
    p=pathlib.Path(p); s=p.lstat(); b=p.read_bytes()
    assert p.is_file() and not p.is_symlink()
    return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"uid":s.st_uid,"gid":s.st_gid,"mode":s.st_mode,"mtime_ns":s.st_mtime_ns,"inode":s.st_ino}
entry=P["entry"]
eb=pathlib.Path(entry["path"]).read_bytes()
assert len(eb)==entry["bytes"] and sha(eb)==entry["sha256"]
ep=json.loads(eb); assert ep==entry["body"]
rows=P["rows"]; assert len(rows)==21
extra=[entry["path"],ep["sourceFreeze"]["path"],ep["fullPublicReadback"]["path"]]
paths=list(dict.fromkeys([r["path"] for r in rows]+extra))
before={p:meta(p) for p in paths}
public=[]
bykind={}
for r in rows:
    b=r["content"].encode("utf-8"); local=pathlib.Path(r["path"]).read_bytes()
    assert b==local and len(b)==r["bytes"] and sha(b)==r["sha256"]
    assert blob(b)==r["gitBlob"]==r["actualGitSHA"]
    bykind.setdefault(r["kind"],[]).append(r)
    public.append({k:r[k] for k in ("kind","repositoryPath","path","fixedRef","bytes","sha256","gitBlob")})
assert [len(bykind[k]) for k in ("original","candidate","source-document")]==[12,4,5]
cmp=P["compare"]
assert cmp["base_commit"]["sha"]==ep["parent"]
assert cmp["status"]=="ahead" and cmp["ahead_by"]==1 and cmp["behind_by"]==0 and cmp["total_commits"]==1
assert cmp["commits"][0]["sha"]==ep["product"]
assert {f["filename"] for f in cmp["files"]}=={r["repositoryPath"] for r in bykind["candidate"]}
assert sorted(f["status"] for f in cmp["files"])==["added","modified","modified","modified"]
current={r["repositoryPath"]:r for r in bykind["candidate"]}
original={r["repositoryPath"]:r for r in bykind["original"]}
for f in cmp["files"]: assert f["sha"]==current[f["filename"]]["gitBlob"]
inv=json.loads(pathlib.Path(ep["fullInverse"]["path"]).read_bytes())
assert inv["fixedParent"]==ep["parent"]
chainProof=[]
assert [c["operationCount"] for c in inv["chains"]]==[1,4,1]
for c in inv["chains"]:
    old=pathlib.Path(c["original"]["path"]).read_bytes()
    new=pathlib.Path(c["candidate"]["path"]).read_bytes()
    assert old==original[c["repositoryPath"]]["content"].encode()
    assert new==current[c["repositoryPath"]]["content"].encode()
    assert len(c["operations"])==c["operationCount"]
    work=old; steps=[]
    for i,op in enumerate(c["operations"]):
        a=op["before"].encode(); b=op["after"].encode()
        assert sha(work)==op["beforeSHA256"]
        assert op["count"]==1 and work.count(a)==1
        prior=sha(work); work=work.replace(a,b,1)
        assert sha(work)==op["afterSHA256"]
        steps.append({"index":i,"beforeFragmentBytes":len(a),"afterFragmentBytes":len(b),
                      "beforeFragmentSHA256":sha(a),"afterFragmentSHA256":sha(b),
                      "beforeWholeSHA256":prior,"afterWholeSHA256":sha(work)})
    assert work==new
    for op in reversed(c["operations"]):
        a=op["after"].encode(); b=op["before"].encode()
        assert work.count(a)==1
        work=work.replace(a,b,1)
    assert work==old
    chainProof.append({"repositoryPath":c["repositoryPath"],"operationCount":len(steps),
                      "wholeForwardAndReverseExact":True,"originalSHA256":sha(old),"candidateSHA256":sha(new),"steps":steps})
def text(kind,suffix):
    rr=[r for r in bykind[kind] if r["repositoryPath"].endswith(suffix)]
    assert len(rr)==1; return rr[0]["content"]
def suffix_equal(file,marker):
    old=text("original",file); new=text("candidate",file)
    assert old.count(marker)==new.count(marker)==1
    a=old[old.index(marker):].encode(); b=new[new.index(marker):].encode(); assert a==b
    return {"file":file,"marker":marker,"bytes":len(a),"sha256":sha(a)}
suffixes=[
 suffix_equal("PinkhaResearchQuestionStudy.swift","    public mutating func complete(_ request: Refresh,"),
 suffix_equal("PinkhaResearchQuestionStudyView.swift","private struct PinkhaResearchQuestionStudyIndexView: View"),
 suffix_equal("PinkhaResearchQuestionReviewView.swift","    private var studyInteractionBlocked: Bool")]
def function(s,marker):
    assert s.count(marker)==1
    pos=s.index(marker); start=s.rfind("\n",0,pos)+1; brace=s.index("{",pos); level=0
    for i in range(brace,len(s)):
        if s[i]=="{": level+=1
        elif s[i]=="}":
            level-=1
            if level==0: return s[start:i+1]
    raise AssertionError("unclosed source slice")
oldView=text("original","PinkhaResearchQuestionStudyView.swift")
newView=text("candidate","PinkhaResearchQuestionStudyView.swift")
reload_old=function(oldView,"private func reload(_ request: PinkhaResearchQuestionStudy.Refresh)")
reload_new=function(newView,"private func reload(_ request: PinkhaResearchQuestionStudy.Refresh)")
assert reload_old==reload_new and "await model.reload()" in reload_new and "try Task.checkCancellation()" in reload_new
core=text("candidate","PinkhaResearchQuestionStudy.swift")
fresh=function(core,"public mutating func beginRefreshAfterRemoval")
assert all(s in fresh for s in ["phase == .reviewing","reviewIsVisible","navigationIndex == nil",
        "reviewContentID == contentID","current == expected","!expected.isMissing","reviewContentID = UUID()","return startRefresh()"])
assert fresh.index("guard ")<fresh.index("reviewContentID = UUID()")<fresh.index("return startRefresh()")
callback=function(newView,"func removalCompleted(_ entry:")
assert "state.beginRefreshAfterRemoval(of: entry, from: contentID)" in callback and "reload(request)" in callback
review=text("candidate","PinkhaResearchQuestionReviewView.swift")
assert review.count("if let removalCompleted = study?.removalCompleted")==1
assert "if await removal.perform(request, operation:" in review
assert "try await model.removeQuestion(request)" in review
assert "removalCompleted()\n                                } else {\n                                    dismiss()" in review
assert newView.count("var removalCompleted: (() -> Void)? = nil")==1
removal=text("original","PinkhaResearchQuestionRemoval.swift")
assert "try await operation(request)" in removal and "guard phase == .removing, self.request?.id == request.id else { return false }" in removal
workspace=text("original","PinkhaResearchWorkspaceModel.swift")
workspaceSlices={}
for key,mark in [
 ("removeQuestion","func removeQuestion(_ request: PinkhaResearchQuestionRemoval.Request)"),
 ("save","private func save(requiredPermissions:"),
 ("readNative","private func readNative<Value: Sendable>")]:
    frag=function(workspace,mark)
    workspaceSlices[key]={"bytes":len(frag.encode()),"sha256":sha(frag.encode()),"body":frag}
tests=[]
for kind,filename,expected in [
 ("original","PinkhaResearchQuestionStudyTests.swift",10),
 ("original","PinkhaResearchQuestionStudyNavigationTests.swift",10),
 ("original","PinkhaResearchQuestionRemovalTests.swift",7),
 ("original","PinkhaResearchQuestionSourcesTests.swift",7),
 ("candidate","PinkhaResearchQuestionStudyRemovalContinuationTests.swift",10)]:
    s=text(kind,filename); names=re.findall(r"^\s*func\s+(test[A-Za-z0-9_]+)\s*\(",s,re.M)
    assert len(names)==expected and len(set(names))==expected
    tests.append({"file":filename,"methodCount":len(names),"methodNames":names,"wholeSHA256":sha(s.encode()),"executed":False})
assert sum(t["methodCount"] for t in [tests[0],tests[1],tests[4]])==30
freshFixture=text("candidate","PinkhaResearchQuestionStudyRemovalContinuationTests.swift")
assert "512" in freshFixture and "Task" in freshFixture
after={p:meta(p) for p in paths}
assert before==after
hb=[]
for run in ("chat-b7578f4c020e43849da5337f9fd906ab","chat-3c33b21eeb3f4aae90058dc1f3074308"):
    hp=pathlib.Path("/var/lib/project-heartbeat/sessions")/("7853a1da0910baa288f733d9bac9188b--"+run+".json")
    b=hp.read_bytes(); hb.append({"path":str(hp),"bytes":len(b),"sha256":sha(b),"body":json.loads(b)})
with (E/"fresh-heartbeat-read-r1.private.json").open("x") as f: json.dump(hb,f,ensure_ascii=False,indent=2);f.write("\n")
proof={"schema":"independent-original-question-study-removal-source-mechanical-r1",
       "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "reviewerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4",
       "reviewerRun":"chat-3c33b21eeb3f4aae90058dc1f3074308",
       "producerAgent":ep["owner"],"producerRun":ep["run"],"task":ep["task"],
       "parent":ep["parent"],"product":ep["product"],"fixedDocs":ep["publicFixedRef"],
       "fullGitBodyCount":len(rows),"fullGitBytes":sum(r["bytes"] for r in rows),
       "fullGitBodySHA256AndBlobEqual":True,"fullGitRows":public,
       "exactFourFileOriginalGitComparison":True,"wholeSourceChains":chainProof,
       "allOtherOriginalSourceBytesExact":True,"protectedBodyCount":len(paths),"protectedBodies":list(before.values()),
       "beforeAndAfterProtectedBodiesAndMetadataExact":True,"unchangedFullSuffixes":suffixes,
       "unchangedOriginalReload":{"bytes":len(reload_new.encode()),"sha256":sha(reload_new.encode())},
       "existingWorkspaceReadWriteContractSlices":workspaceSlices,
       "originalAcknowledgementAndSourceIdentityConditionsInspected":True,
       "fixtures":tests,"studyComponentMethods":30,"wholePackageCountClaimed":False,
       "SwiftCompiler":"NOT_RUN","Native":"NOT_RUN","AppTypecheckMountedRTLDevicePerformance":"NOT_RUN",
       "scope":"Read-only complete source/fixture peer; no product edit, Mac call, Native, lease change or owner release."}
b=(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
out=E/"independent-source-mechanical-review-r1.json"
with out.open("xb") as f:f.write(b)
print(json.dumps({"path":str(out),"bytes":len(b),"sha256":sha(b),"fullGitBodies":len(rows),
 "fullGitBytes":proof["fullGitBytes"],"protectedBodies":len(paths),"chains":[1,4,1],
 "studyComponentMethods":30,"Native":"NOT_RUN"}))
