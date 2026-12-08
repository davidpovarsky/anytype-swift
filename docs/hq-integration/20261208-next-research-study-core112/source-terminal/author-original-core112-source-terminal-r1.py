from pathlib import Path
import ast,json,hashlib,datetime,re
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");D=B/"root-research-study-original-core112-preparation-r1";V=D/"source-terminal-template-r1"
assert not V.exists()
O=D/"originals/source-stage-bound-r1/independent-r1"
SOURCE="8f9a623294a98d8f1779e1c0ba721e0eebd84651"
def sha(b):return hashlib.sha256(b).hexdigest()
def row(p,b=None):
 p=Path(p);b=p.read_bytes() if b is None else b
 return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()}
def dump(o):return (json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def funcs(s):
 ls=s.splitlines(keepends=True);return {n.name:"".join(ls[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef)}
plans={};chains=[]
def derive(path,operations,dest,extra_before=None):
 old=path.read_text();s=old;ops=[]
 for label,a,b,count in operations:
  assert a!=b and s.count(a)==count,(label,s.count(a),count)
  before=sha(s.encode());pos=[];offset=0
  while True:
   i=s.find(a,offset)
   if i<0:break
   pos.append(i);offset=i+len(a)
  edits=[{"beforeOffset":i,"afterOffset":i+n*(len(b)-len(a)),"old":a,"new":b} for n,i in enumerate(pos)]
  s=s.replace(a,b);ops.append({"label":label,"count":count,"beforeSHA256":before,"afterSHA256":sha(s.encode()),"edits":edits})
 back=s
 for op in reversed(ops):
  assert sha(back.encode())==op["afterSHA256"]
  for e in reversed(op["edits"]):
   n=e["afterOffset"];assert back[n:n+len(e["new"])]==e["new"];back=back[:n]+e["old"]+back[n+len(e["new"]):]
  assert sha(back.encode())==op["beforeSHA256"]
 assert back==old
 ast.parse(s,feature_version=(3,9));of=funcs(old);nf=funcs(s);assert of==nf
 plans[dest]=s.encode();chains.append({"original":row(path),"candidate":row(dest,s.encode()),"wholeInverseByteExact":True,"operations":ops,"allOriginalFunctionsByteExact":True,"functionCount":len(of),"functions":list(of)})
 return s
bindings={"sourceReceiptSHA256":"UNBOUND","sourceReceiptBytes":"UNBOUND","sourceFreezeSHA256":"UNBOUND","sourceControllerPID":"UNBOUND","sourceControllerPGID":"UNBOUND","children":"UNBOUND","numericObservations":"UNBOUND","sourceStageGrantSHA256":"UNBOUND"}
header="SOURCE_READ_BINDINGS="+repr(bindings)+"\nassert 'UNBOUND' not in json.dumps(SOURCE_READ_BINDINGS,sort_keys=True), 'Source-only preparation: actual original stage receipt and one-use terminal-read authority must be bound'\n"
remotePath=O/"source-independent-read-r1.py";old=remotePath.read_text()
assert row(remotePath)["sha256"]=="488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0"
ops=[
 ("unbound actual source receipt/closure identity refusal before side effects","signal.alarm(150)",header+"signal.alarm(150)",1),
 ("new owned source terminal namespace/schema","shared-documents-core18","research-study-core112",old.count("shared-documents-core18")),
 ("exact future stage receipt SHA",'"0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8"','SOURCE_READ_BINDINGS["sourceReceiptSHA256"]',2),
 ("current original product",'"9585573de71ff804c0f8ac39e442761c23e2340a"','"'+SOURCE+'"',1),
 ("actual future original controller PID and PGID",'r["controllerPID"]==r["controllerPGID"]==72138','r["controllerPID"]==SOURCE_READ_BINDINGS["sourceControllerPID"] and r["controllerPGID"]==SOURCE_READ_BINDINGS["sourceControllerPGID"]',1),
 ("exact actual source children count",'assert len(r["steps"])==23','assert len(r["steps"])==SOURCE_READ_BINDINGS["children"]',1),
 ("exact actual source freeze SHA",'"154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a"','SOURCE_READ_BINDINGS["sourceFreezeSHA256"]',1),
 ("all current313 exact input files",'f["sourceCount"]==302','f["sourceCount"]==313',1),
 ("all current3917396 exact source bytes",'f["sourceBytes"]==3670768','f["sourceBytes"]==3917396',1),
 ("all26 original contracts",'f["originalContractsCount"]==6','f["originalContractsCount"]==26',1),
 ("all313 current Git bindings",'len(f["sourceGitBindings"])==302','len(f["sourceGitBindings"])==313',1),
 ("actual parent Topic study task pin",'"1221293779665760"','"1221303401646437"',1),
 ("truthful current source input output count",'"sourceInputs":302','"sourceInputs":313',1),
 ("truthful current source byte output count",'"sourceBytes":3670768','"sourceBytes":3917396',1),
 ("truthful current contract output count",'"originalContracts":6','"originalContracts":26',1),
 ("generic exact selected child closure field, actual count remains bound",'"historicalAll23ChildrenClosed"','"historicalAllSelectedChildrenClosed"',1),
 ("actual full source receipt bytes for lossless wire",'len(receiptRaw)==2421654','len(receiptRaw)==SOURCE_READ_BINDINGS["sourceReceiptBytes"]',1)]
remoteNewPath=V/"source-independent-read-r1.py";remote=derive(remotePath,ops,remoteNewPath)
assert funcs(remote)==funcs(old) and len(funcs(remote))==2
sourceWireOld=old.split("# BEGIN original lossless receipt wire encoding",1)[1].split("# END original lossless receipt wire encoding",1)[0]
assert sourceWireOld==remote.split("# BEGIN original lossless receipt wire encoding",1)[1].split("# END original lossless receipt wire encoding",1)[0]
outerPath=O/"launch-source-independent-read-r1.py";oldOuter=outerPath.read_text()
assert row(outerPath)["sha256"]=="c00dd3bce7efc7a84414fb4f0bb665c50163280cac01c9ce3a4c86cf66e43af5"
ops=[
 ("unbound exact terminal-read authority before any launch","BASE=pathlib.Path(",header+"BASE=pathlib.Path(",1),
 ("new own GCP terminal source namespace",str(B/"pdf-shared-documents-core18-native-preparation-r1/source-stage-bound-r1/independent-r1"),str(V),1),
 ("exact complete remote closure source hash","488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0",sha(plans[remoteNewPath]),1),
 ("new owned terminal transport schema","shared-documents-core18","research-study-core112",oldOuter.count("shared-documents-core18")),
 ("current full product source","9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE,1),
 ("current313 full original inputs",'proof["sourceInputs"]==302','proof["sourceInputs"]==313',1),
 ("current3917396 full original source bytes",'proof["sourceBytes"]==3670768','proof["sourceBytes"]==3917396',1),
 ("current26 complete original contracts",'proof["originalContracts"]==6','proof["originalContracts"]==26',1),
 ("same selected child closure field",'"historicalAll23ChildrenClosed"','"historicalAllSelectedChildrenClosed"',2),
 ("actual source controller and every child observation count",'len(proof["currentNumericObservations"])==24','len(proof["currentNumericObservations"])==SOURCE_READ_BINDINGS["numericObservations"]',1),
 ("exact actual bound raw receipt byte count",'receiptBinding["bytes"]==2421654','receiptBinding["bytes"]==SOURCE_READ_BINDINGS["sourceReceiptBytes"]',2),
 ("exact actual bound source receipt SHA",'"0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8"','SOURCE_READ_BINDINGS["sourceReceiptSHA256"]',2)]
outerNewPath=V/"launch-source-independent-read-r1.py";outer=derive(outerPath,ops,outerNewPath)
assert funcs(outer)==funcs(oldOuter) and len(funcs(outer))==4
a=oldOuter.split("# BEGIN bounded original lossless receipt wire decoding",1)[1].split("# END bounded original lossless receipt wire decoding",1)[0]
b=outer.split("# BEGIN bounded original lossless receipt wire decoding",1)[1].split("# END bounded original lossless receipt wire decoding",1)[0]
assert a==b
V.mkdir()
for p,b in plans.items():
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
proof={"schema":"pinkha.root.core112-original-source-terminal-whole-inverse/1","source":SOURCE,"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"originalSourceController":row(remotePath),"originalOuter":row(outerPath),"chains":chains,"allSixOriginalFunctionsByteExact":True,"wholeOriginalWireEncodingAndBoundedDecodingByteExact":True,"original150180210SecondsUnchanged":True,"unchangedFullLiteralGitAndModeVerification":True,"unchangedAllOriginalNumericPIDPGIDAndGroupMemberObservations":True,"unchangedNoSignalAuthorityForHistoricalNumbers":True,"unchangedTwoOriginalLocksAndOriginalParentPin":True,"actualStageFields":"UNBOUND until the separately authorized original source stage terminates","noNewObserverRecursion":True,"MacInvocations":0,"NativeInvocations":0,"closureResult":"NOT_RUN","productOrOriginalSourceWrites":0,"rawForeignLeaseBodiesRemainPrivate":True}
pp=V/"whole-original-source-terminal-controls-inverse-r1.json"
with pp.open("xb") as f:f.write(dump(proof))
baseEntry=D/"source-template-r1/SOURCE_ENTRY_R1.json";entry=json.loads(baseEntry.read_bytes())
entry.update(schema="pinkha.root.original-core112-complete-source-entry/2",previousImmutableEntry=row(baseEntry),state="COMPLETE_ORIGINAL_SOURCE_AND_TERMINAL_CONTROLS_PENDING_PEER; ALL_EXECUTION_UNBOUND",sourceTerminal={"reader":row(remoteNewPath),"outer":row(outerNewPath),"wholeInverse":row(pp),"exactRuntimeBindings":bindings,"functionCount":6,"functionsByteExact":True,"losslessWireUnchanged":True,"sourceReadSeconds":[150,180,210],"scope":"Necessary original source-stage terminal verification; no duplicate Native or arbitrary observer."},sourcePublication={"commit":"7891d6007c4816fbfb43a85978e19bd57edc95c5","leaf":"fb9c89b494615b49e6023019ad73d7bdf26194be","files":15,"bytes":843304,"readback":row(D/"publication-r1/complete-public-source-readback-r1.json")},terminalPublication="PENDING",originalProductSourcePeer="PDF f2ea3e8e SOURCE_CLEAR; all112 runtime NOT_RUN")
ep=V/"SOURCE_ENTRY_R2.json"
with ep.open("xb") as f:f.write(dump(entry))
print(json.dumps({"entry":row(ep),"reader":row(remoteNewPath),"outer":row(outerNewPath),"conservation":row(pp),"originalFunctionsExact":6,"wireByteExact":True,"execution":"NOT_RUN","actualRuntimeBindings":"UNBOUND"}))
