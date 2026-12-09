import pathlib,json,hashlib,ast,datetime
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"root-research-study-original-core112-preparation-r1"
T=D/"source-template-r1/source-stage";W=D/"source-template-r2/source-stage"
def d(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def funcs(s):
 lines=s.splitlines(keepends=True);ns=[n for n in ast.walk(ast.parse(s))if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))];assert len({n.name for n in ns})==len(ns);return {n.name:"".join(lines[n.lineno-1:n.end_lineno])for n in ns}
class Change:
 def __init__(self,p):self.p=p;self.original=p.read_text();self.s=self.original;self.ops=[]
 def replace(self,a,b,count):
  assert a!=b and self.s.count(a)==count,(a[:150],self.s.count(a),count)
  indexes=[];i=0
  while True:
   i=self.s.find(a,i)
   if i<0:break
   indexes.append(i);i+=len(a)
  for i in reversed(indexes):self.s=self.s[:i]+b+self.s[i+len(a):];self.ops.append({"offset":i,"old":a,"new":b})
 def finish(self,p,parse=True):
  if parse:ast.parse(self.s)
  s=self.original
  for o in self.ops:i=o["offset"];assert s[i:i+len(o["old"])]==o["old"];s=s[:i]+o["new"]+s[i+len(o["old"]):]
  assert s==self.s
  for o in reversed(self.ops):i=o["offset"];assert s[i:i+len(o["new"])]==o["new"];s=s[:i]+o["old"]+s[i+len(o["new"]):]
  assert s==self.original;assert not p.exists();p.write_text(self.s);return {"original":d(self.p),"candidate":d(p),"operations":self.ops,"wholeForwardEqual":True,"wholeInverseEqual":True}
assert not W.exists()
role=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json"
assert d(role)["sha256"]=="3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781"
oldReceipt=D/"source-stage-bound-r1/source-full-package-freeze-r1.NO_DISPATCH.private.json"
assert d(oldReceipt)["sha256"]=="ef145f0e11ea6fbe16271e45b1ec97d23f720c89d9a80e21ded09ff63c966116"
old=json.loads(oldReceipt.read_bytes());assert old["status"]=="NO_DISPATCH" and old["sourcePrepared"] is False
a=Change(T/"source-full-package-freeze-r1.py")
assert d(a.p)["sha256"]=="67c1a15dd151a2387e819cefe0c13d70b07c580e370c28e05bf286ac0c9d7aba"
oldTree=ast.parse(a.s);peerNode=next(n for n in ast.walk(oldTree)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=="peers"for t in n.targets))
oldPeers=ast.literal_eval(peerNode.value);assert len(oldPeers)==4
foreign=[
 {"agent_id":"agent-f5724387f4174901abab27cb1368652b","owner":"SDK authentic current Mac1 finalizer4.99GB held as5GiB; RAM4GiB is Root conservative planning cushion pending owner memory clarification, NOT an owner budget/terminal claim; fully additive beyond canonical","disk":5*1024**3,"memory":4*1024**3},
 {"agent_id":"agent-3a8441596cd949fbb0e97afcb4182284","owner":"VReader authentic msg7d44 released only own prior Mac1 pack; current metadata64MiB/256MiB retained; new Mac2 transfer remains separate","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-e8b9d87c1c0b47108ff4e7b5da6ff68b","owner":"Cherri current Mac1 metadata64MiB/256MiB planning reserve; distinct legacy870a lease remains canonical and its estimate_ram_bytes3GiB is now recognized; no legacy release","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-gsd-native-c301f032","owner":"GSD authentic530e current Mac1 metadata<=64MiB; Root RAM256MiB planning cushion, not owner release; Mac2 phase separate","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-d14b8a6f85cc47e1a22c53d1d47477a3","owner":"Shortcuts coordinator8d82 current own Mac1 growth0; Root metadata64MiB/256MiB planning reserve; legacyActions2085 remains canonical2GiB and unknown exit/RAM, not released","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-0a4c9cd75a24461a93dfcc444ea6f39f","owner":"LorvexRoot current Mac1 no heavy phase reported; Root metadata64MiB/256MiB planning reserve; distinct original owners remain canonical","disk":64*1024**2,"memory":256*1024**2}
]
peerLiteral=ast.get_source_segment(a.s,peerNode.value);assert peerLiteral
a.replace("UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R2",1)
a.replace("pre=root/'research-study-core112-preclaim'","pre=root/'research-study-core112-preclaim-r2'",1)
a.replace("receiptPath=pre/'source-full-package-freeze-r1.json'","receiptPath=pre/'source-full-package-freeze-r2.json'",1)
a.replace("'memoryBudgetBytes','memory_bytes','ram_bytes']","'memoryBudgetBytes','memory_bytes','ram_bytes','estimate_ram_bytes']",1)
a.replace(peerLiteral,repr(oldPeers+foreign),1)
assert funcs(a.original)==funcs(a.s) and len(funcs(a.s))==8
body=Change(T/"source-full-package-freeze-r1-body.py")
assert d(body.p)["sha256"]=="b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52" and body.s in a.s
l=Change(T/"launch-source-full-package-freeze-r1.py")
l.replace(str(T),str(W),1)
l.replace("source-full-package-freeze-r1", "source-full-package-freeze-r2",4)
l.replace(d(a.p)["sha256"],hashlib.sha256(a.s.encode()).hexdigest(),1)
assert funcs(l.original)==funcs(l.s)and len(funcs(l.s))==4
protected=[d(p)for p in [a.p,body.p,l.p,role,oldReceipt,D/"source-correction-r1/SOURCE_ENTRY_R3.json",D/"source-correction-r1/native/run-research-study-core112-mac1-cold-r1.py",B/"research-root-core112-original-source-peer-r1/independent-original-core112-source-review-r1.json"]]
W.mkdir(parents=True)
chains=[a.finish(W/"source-full-package-freeze-r2.py"),body.finish(W/"source-full-package-freeze-r2-body.py",False),l.finish(W/"launch-source-full-package-freeze-r2.py")]
assert [d(pathlib.Path(x["path"]))for x in protected]==protected
x={"schema":"pinkha.original-core112-source-stage-current-admission-successor/2","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"operator":"agent-47d24eb4e77347f6a89ad79ed46edd17","source":"8f9a623294a98d8f1779e1c0ba721e0eebd84651","priorAttempt":"NO_DISPATCH; old df240 grant consumed exactly once; retained ef145 full original receipt","chains":chains,"allFunctionsByteExact":{"originalController":8,"originalLauncher":4},"protectedOriginals":protected,"allProtectedOriginalsUnchanged":True,"sourceBodyExact":True,"sourceCount":313,"sourceBytes":3917396,"package":306,"appGrammar":7,"contracts":26,"methods":112,"newMacReceiptNamespace":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim-r2","originalWorkspaceStillRequiresAbsence":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112","sourceStageMiB":[64,256],"currentOwnTotalMiB":[256,256],"currentTeamMiB":[544,1024],"sameOriginalLimits":[150,180,210,240],"foreignForecasts":foreign,"foreignAccounting":"Known pending Mac1 forecasts are conservative full additional rows; original matching loop limits deduplication to this Pinkha conversation, so another owner's matching canonical lease may be double-reserved. No live lease is excluded. estimate_ram_bytes is an additional recognized numeric alias; existing amount validation/formulas are unchanged.","materialChange":"VReader authentic7d44 pack1.25/.5 released; owner-observed Notebook9e7 statefinished is a prompt for a fresh live canonical classification, not a fabricated ownerfuture0/closure. Original stage must reread all current canonical records and actual free resources before any source write.","newAllocation":"UNBOUND","NativeAuthorized":False,"MacInvocations":0,"Native":False,"noSourceOrAssertionOrGateReduction":True}
p=W.parent/"whole-original-core112-source-stage-r2-admission-inverse.json";p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
entry={"schema":"pinkha.original-core112-source-stage-r2-review-entry/1","atUTC":x["atUTC"],"previousCorrectedSourceEntry":d(D/"source-correction-r1/SOURCE_ENTRY_R3.json"),"previousIndependentPeer":protected[-1],"source":"8f9a623294a98d8f1779e1c0ba721e0eebd84651","controller":chains[0]["candidate"],"body":chains[1]["candidate"],"launcher":chains[2]["candidate"],"wholeInverse":d(p),"currentRole":d(role),"qualification":"UNBOUND_SOURCE_TEMPLATE_PENDING_INDEPENDENT_REVIEW_AND_FRESH_ONE_STAGE_GRANT","MacInvocations":0,"NativeAuthorized":False}
q=W.parent/"SOURCE_STAGE_ENTRY_R2.json";q.write_text(json.dumps(entry,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"entry":d(q),"proof":d(p),"controller":chains[0]["candidate"],"body":chains[1]["candidate"],"launcher":chains[2]["candidate"],"operations":[len(c["operations"])for c in chains],"functionsExact":[8,4],"MacInvocations":0,"Native":False},ensure_ascii=False))
