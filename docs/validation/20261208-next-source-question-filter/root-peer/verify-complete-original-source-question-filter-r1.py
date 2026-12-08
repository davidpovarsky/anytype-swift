import pathlib,json,hashlib,stat,datetime,re,difflib
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");S=B/"source-question-filter-preclaim-r1/source-r1";R=B/"root-source-question-filter-source-peer-r1"
seen={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def ident(s):return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(path,expected=None):
 p=pathlib.Path(path);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink();b=p.read_bytes();assert ident(a)==ident(p.lstat())
 row={"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
 if expected:
  for k in ["bytes","sha256","gitBlob"]:
   if k in expected:assert row[k]==expected[k],(str(p),k)
 seen[str(p)]=row
 return b
entry=json.loads(read(S/"source-review-entry-r1.json",{"bytes":10524,"sha256":"7e56b33fd6bd30f938b5cbb93113cf43a67215c19c01d3b7d8f8b1c94cb39ce4"}))
for row in entry["originalInputs"]+entry["currentSources"]+entry["sourceProofs"]+[entry["sourceManifest"]]:read(row["path"],row)
inv=json.loads(read(S/"docs/product-whole-inverse-r1.json"))
mech=json.loads(read(S/"docs/source-mechanical-verification-r1.json"))
chains=[]
for f in inv["files"]:
 a=read(f["parent"]["path"],f["parent"]);z=read(f["child"]["path"],f["child"]);t=a.decode();ops=[]
 for op in f["operations"]:
  assert sha(t.encode())==op["parentSHA256"] and t.count(op["before"])==1
  assert len(op["before"].encode())==op["beforeBytes"] and len(op["after"].encode())==op["afterBytes"]
  t=t.replace(op["before"],op["after"],1);assert sha(t.encode())==op["childSHA256"]
  ops.append({"index":op["index"],"label":op["label"],"beforeBytes":op["beforeBytes"],"afterBytes":op["afterBytes"],"parentSHA256":op["parentSHA256"],"childSHA256":op["childSHA256"]})
 assert t.encode()==z
 for op in reversed(f["operations"]):
  assert sha(t.encode())==op["childSHA256"] and t.count(op["after"])==1
  t=t.replace(op["after"],op["before"],1);assert sha(t.encode())==op["parentSHA256"]
 assert t.encode()==a
 chains.append({"path":f["path"],"parent":f["parent"],"child":f["child"],"operations":ops,"wholeForwardAndReverseEqual":True})
assert [len(x["operations"]) for x in chains]==[1,5]
for f in inv["newFiles"]:assert read(f["path"],f)==f["content"].encode()
a=read(entry["originalInputs"][0]["path"]).decode();c=read(entry["currentSources"][0]["path"]).decode()
va=read(entry["originalInputs"][1]["path"]).decode();vc=read(entry["currentSources"][1]["path"]).decode()
regions=[]
def keep(name,old,new):
 assert old==new,name
 regions.append({"name":name,"bytes":len(old.encode()),"sha256":sha(old.encode()),"completeBytesEqual":True})
marker="    /// Resolve a reviewed row"
prefix=a[:a.index(marker)];suffix=a[a.index(marker):]
assert c.startswith(prefix) and c.endswith(suffix)
keep("Complete original Input, canonical membership and accepted Batch",prefix,c[:len(prefix)])
keep("Complete original fresh row, witness and LoadState",suffix,c[-len(suffix):])
def region(t,left,right):return t[t.index(left):t.index(right,t.index(left))]
keep("Original active snapshot presentation guard",region(va,"    private var activeQuestions:","    var body:"),region(vc,"    private var activeQuestions:","    var body:"))
keep("Original sheet/read/access/disappearance lifetime",region(va,"            .sheet(item:","    @ViewBuilder"),region(vc,"            .sheet(item:","    private var hasFilters:"))
keep("Complete original scope/reload/retry/navigation/cancel/access suffix",va[va.index("    private func scopeLabel"):],vc[vc.index("    private func scopeLabel"):])
rowa=region(va,"                    VStack(alignment:","                if projection.unavailableRecordCount")
rowc=region(vc,"                    VStack(alignment:","                if projection.unavailableRecordCount")
keep("Complete original row presentation and review/open closures",rowa,rowc)
keep("Original full unavailable/refresh/error/retry/navigation presentation",region(va,"                if projection.unavailableRecordCount","    private func scopeLabel"),region(vc,"                if projection.unavailableRecordCount","    private func scopeLabel"))
methodCounts={}
for suffixName,expected in [("PinkhaResearchSourceQuestionsTests.swift",7),("PinkhaResearchSourceQuestionPresentationTests.swift",5),("PinkhaResearchTopicQuestionsBatchingTests.swift",10)]:
 row=next(x for x in entry["originalInputs"] if x["path"].endswith(suffixName));b=read(row["path"],row);methods=re.findall(r"^\s*func\s+(test\w+)\s*\(",b.decode(),re.M);assert len(methods)==expected
 regions.append({"name":"Complete unchanged original "+suffixName,"bytes":len(b),"sha256":sha(b),"completeBytesEqual":True});methodCounts[suffixName]=methods
newTests=read(entry["currentSources"][2]["path"]).decode();newMethods=re.findall(r"^\s*func\s+(test\w+)\s*\(",newTests,re.M)
assert len(newMethods)==10 and newMethods==mech["newMethodNames"]
assert len(regions)==10
for r in regions:assert any(r["bytes"]==o["bytes"] and r["sha256"]==o["sha256"] for o in mech["protectedCompleteRegions"]),r["name"]
newCore=c[len(prefix):-len(suffix)]
assert "PinkhaResearchBoardProjection" in newCore and "questions: rows.map(\\.question)" in newCore and "return rows.filter" in newCore
assert "sourceQuestions(for:" not in newCore and "JSONEncoder" not in newCore
for name in ["query","questionKind","includesResolved"]:
 pattern=r"cancelNavigation\(\)\s+"+name+r" = value"
 assert re.search(pattern,vc),name
assert 'ForEach(visibleRows)' in vc and 'projection.unavailableRecordCount' in vc
assert 'projection.rows.isEmpty && projection.unavailableRecordCount == 0' in vc
assert '!projection.rows.isEmpty && visibleRows.isEmpty' in vc
gitRows=[]
for i in range(7):
 packet=json.loads(read(R/("complete-fixed-original-and-current-git-packet-"+str(i)+".json")))
 for x in packet["rows"]:
  row=x["row"];v=x["result"];b=read(row["path"],row)
  assert b==v["content"].encode() and blob(b)==v["sha"]==row["gitBlob"]
  gitRows.append({"path":row["repoPath"],"ref":row["ref"],"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b),"completeBodyEqual":True})
assert len(gitRows)==14 and sum(x["bytes"] for x in gitRows)==309230
commit=json.loads(read(R/"actual-product-commit-scope-r1.json"))
assert commit["parent"]==entry["parentCommit"] and len(commit["files"])==3
assert sorted(x["path"] for x in commit["files"])==sorted(x["repoPath"] for x in entry["currentSources"])
for path,row in list(seen.items()):read(path,row)
proof={"schema":"pinkha-root-independent-original-source-question-filter-source-review-mechanical/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","task":"1221296018507344","sourceCommit":"9e0124a0c9890850b93c4cd0fb334a6910061c50","originalParent":entry["parentCommit"],"actualProductScope":commit,"uniqueFullInputs":sorted(seen.values(),key=lambda x:x["path"]),"uniqueFullInputCount":len(seen),"uniqueFullInputBytes":sum(x["bytes"] for x in seen.values()),"wholeForwardReverseChains":chains,"protectedCompleteRegions":regions,"originalMethodNames":methodCounts,"newMethodNames":newMethods,"focusedSourceMethods":22,"unchangedBatchMethods":10,"freshFixedGitBodies":gitRows,"freshFixedGitBodyCount":14,"freshFixedGitBytes":309230,"synchronousFilterNavigationRetirement":True,"originalFullInputAndRecordWitnessesRetained":True,"sourceExecution":"NONE","SwiftCompiler":"NOT_RUN","AppTypecheck":"NOT_RUN","mountedUI":"NOT_RUN","RTL":"NOT_RUN","device":"NOT_RUN","performance":"NOT_MEASURED","Native":0,"Mac":0,"status":"SOURCE_CLEAR_PENDING_ORIGINAL_FOCUSED22_AND_APP_ACCEPTANCE","publicationClassification":"Own source review metadata and own source only; no private ownership/foreign authority records."}
target=R/"independent-original-source-question-filter-mechanical-r1.json";data=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
with target.open("xb") as f:f.write(data)
print(json.dumps({"proof":{"path":str(target),"bytes":len(data),"sha256":sha(data)},"uniqueFullInputCount":proof["uniqueFullInputCount"],"uniqueFullInputBytes":proof["uniqueFullInputBytes"],"fixedGitBodies":14,"fixedGitBytes":309230,"chains":[len(x["operations"]) for x in chains],"protectedRegions":len(regions),"newMethods":10,"focusedMethods":22,"batchMethods":10,"Native":0,"Mac":0,"status":proof["status"]}))
