import pathlib,json,hashlib,re,datetime
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
S=B/"engine-unread-discussions-recovery-preclaim-r1/source-r1"
E=B/"root-unread-discussions-original-source-peer-r1"
def d(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
entry=json.loads((S/"docs/SOURCE_REVIEW_ENTRY_R1.json").read_bytes())
assert d(S/"docs/SOURCE_REVIEW_ENTRY_R1.json")["sha256"]=="82caf453e63da8298c4eff962a0607aa4442a0a4df4fcf4b3accad948751929f"
protected=entry["sourceRows"]+entry["originalContracts"]+entry["safeSourceEvidence"]
before=[]
for x in protected:
 got=d(pathlib.Path(x["path"]));assert all(got[k]==x[k] for k in ["bytes","sha256","gitBlob"]),x["path"];before.append(got)
assert len(entry["originalContracts"])==23
sources=[pathlib.Path(x["path"]).read_text()for x in entry["sourceRows"][:3]]
inv=json.loads((S/"docs/product-whole-inverse-r1.json").read_bytes());chains=[]
for i,chain in enumerate(inv["chains"]):
 original=sources[i];candidate=sources[i+1];value=original
 assert len(original.encode())==chain["beforeBytes"] and hashlib.sha256(original.encode()).hexdigest()==chain["beforeSHA256"]
 assert len(candidate.encode())==chain["afterBytes"] and hashlib.sha256(candidate.encode()).hexdigest()==chain["afterSHA256"]
 for op in chain["operations"]:
  pos=op["index"];a=op["before"];b=op["after"];assert value[pos:pos+len(a)]==a
  assert len(a.encode())==op["beforeBytes"] and hashlib.sha256(a.encode()).hexdigest()==op["beforeSHA256"]
  assert len(b.encode())==op["afterBytes"] and hashlib.sha256(b.encode()).hexdigest()==op["afterSHA256"]
  value=value[:pos]+b+value[pos+len(a):]
 assert value==candidate
 for op in reversed(chain["operations"]):
  pos=op["index"];a=op["before"];b=op["after"];assert value[pos:pos+len(b)]==b;value=value[:pos]+a+value[pos+len(b):]
 assert value==original
 chains.append({"name":chain["name"],"operations":len(chain["operations"]),"forwardWholeByteEqual":True,"inverseWholeByteEqual":True})
assert [x["operations"]for x in chains]==[2,10]
fixture=pathlib.Path(entry["sourceRows"][3]["path"]).read_bytes();assert fixture==pathlib.Path(entry["sourceRows"][4]["path"]).read_bytes()
f=fixture.decode();methods=re.findall(r"^    func (test\w+)\(\) async throws \{",f,re.M)
assert len(methods)==15 and len(set(methods))==15
ownerMethods=json.loads((S/"docs/original-fixture-methods-r1.json").read_bytes())
def member(s,name,kind="func"):
 s=s.split("actor ObjectsWithUnreadDiscussionsSubscription:",1)[1]
 pattern=r"^    (?:private )?"+kind+r" "+re.escape(name)+r"[^\n]*\{\n.*?^    \}"
 matches=re.findall(pattern,s,re.M|re.S);assert len(matches)==1,(name,len(matches));return matches[0]
for name in ["startSubscription","stopSubscription","applyParticipants","handleState","emitAggregate"]:assert member(sources[0],name)==member(sources[1],name),name
assert member(sources[0],"emitAggregate")==member(sources[2],"emitAggregate")
for name in ["unreadBySpaceSequence","snapshot"]:assert member(sources[0],name,"var")==member(sources[1],name,"var")==member(sources[2],name,"var"),name
prefix=sources[0].split("\nactor ObjectsWithUnreadDiscussionsSubscription:",1)[0]
assert all(s.split("\nactor ObjectsWithUnreadDiscussionsSubscription:",1)[0]==prefix for s in sources)
assert "let storage = SubscriptionStorage(" in f and "let builder = ObjectsWithUnreadDiscussionsSubscriptionBuilder()" in f
assert "@testable import Anytype" in f and "await EventsBunch(contextId:" in f
assert "class UnreadFixtureStorage" not in f and "actor UnreadFixtureStorage" not in f
assert f.count("timeout: 0.05")==2
proof=json.loads((E/"complete-independent-fixed-git-readback-r1.json").read_bytes())
assert proof["count"]==28 and proof["bytes"]==227357 and all(r["wholeByteEqual"]for r in proof["rows"])
after=[d(pathlib.Path(x["path"]))for x in protected];assert before==after
result={"schema":"pinkha.root.unread-original-independent-mechanical-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"agent-47d24eb4e77347f6a89ad79ed46edd17","product":"d77d64852fd503495a74cb5f4adf8a9526bfae99","baseline":"e0131bb2e845db54a03b537d4dc501d3559754ce","sourceEntry":d(S/"docs/SOURCE_REVIEW_ENTRY_R1.json"),"chains":chains,"protectedBeforeAndAfter":before,"protectedBodies":len(before),"protectedBytes":sum(x["bytes"]for x in before),"fullOriginalContracts":23,"fixedGitReadback":d(E/"complete-independent-fixed-git-readback-r1.json"),"baselineRuntimeFunctionsPreserved":5,"candidateAggregatorGettersProtocolPreserved":True,"fixtureIdentical":True,"methods":methods,"methodsCount":15,"boundedNegativeObservations":2,"outcome":"SOURCE_MECHANICAL_CONSERVATION_PASS","SwiftBuild":"NOT_RUN","AppTests":"NOT_RUN","Native":"NOT_RUN","productAcceptance":False}
p=E/"independent-original-unread-mechanical-review-r1.json";assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"proof":d(p),"chains":chains,"protectedBodies":len(before),"protectedBytes":result["protectedBytes"],"methods":len(methods),"Native":"NOT_RUN"},ensure_ascii=False))
