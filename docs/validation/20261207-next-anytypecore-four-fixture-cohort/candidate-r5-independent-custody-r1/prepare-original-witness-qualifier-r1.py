from pathlib import Path
import json,hashlib,ast,difflib,sys,os,datetime
I=json.loads(sys.argv[1])
C=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1")
def sha(b):return hashlib.sha256(b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
def funcs(b):
 s=b.decode();ls=s.splitlines(keepends=True)
 return {x.name:"".join(ls[x.lineno-1:x.end_lineno]).encode() for x in ast.parse(s).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
old=Path(I["oldPath"]).read_bytes();assert len(old)==I["oldBytes"] and sha(old)==I["oldSHA"]
new=I["newBody"].encode();compile(new,str(C/"qualify-original64-witnesses-r1.py"),"exec")
fo=funcs(old);fn=funcs(new);shared={"sha","blob","info","load_exact","put","jb"}
assert set(fn)==shared and all(fo[k]==fn[k] for k in shared)
assert set(fo)-shared=={"require_drain"}
for name in ["qualify-original64-witnesses-r1.py","complete-original-witness-qualifier-source-inverse-r1.json","prepare-original-witness-qualifier-r1.py"]:
 assert not (C/name).exists(),name
assert (C/"actual-complete-readback-r1").is_dir()
assert not (C/"actual-complete-readback-r1/qualify-original64-witnesses-r1.py").exists()
protected={str(p):info(p) for p in C.rglob("*") if p.is_file()}
ops=[];cursor=0
for tag,i,j,k,l in difflib.SequenceMatcher(None,old.decode(),new.decode(),autojunk=False).get_opcodes():
 if tag!="equal":ops.append({"start":i+cursor,"before":old.decode()[i:j],"after":new.decode()[k:l]});cursor+=(l-k)-(j-i)
cur=old.decode()
for op in ops:
 s=op["start"];assert cur[s:s+len(op["before"])]==op["before"]
 cur=cur[:s]+op["after"]+cur[s+len(op["before"]):]
assert cur.encode()==new
for op in reversed(ops):
 s=op["start"];assert cur[s:s+len(op["after"])]==op["after"]
 cur=cur[:s]+op["before"]+cur[s+len(op["after"]):]
assert cur.encode()==old
author=put(C/"prepare-original-witness-qualifier-r1.py",Path(__file__).read_bytes())
checker=put(C/"qualify-original64-witnesses-r1.py",new)
for path,r in protected.items():assert info(Path(path))==r
proof={"schema":"pinkha.core40-r5-original-gcp-witness-qualification-source/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"originalAtomicMechanism":info(Path(I["oldPath"])),"currentCoreQualifier":checker,"author":author,"wholeIndexedForwardReverseOperations":ops,"fullForwardAndReverse":True,"sixOriginalPureHelpers":{k:{"bytes":len(fn[k]),"sha256":sha(fn[k])} for k in sorted(shared)},"originalAtomicOnlyHelperNotUsed":["require_drain"],"scope":"Qualify already captured Core40 original 4 fixtures/63 attachments/manifest against their complete unchanged Swift source and actual XCResult. No Native rerun or Mac observation.","fullProtectedFileCount":len(protected),"fullProtectedFiles":list(protected.values()),"originalNativeFlagsUnchanged":True,"wholeAppAcceptance":False,"comparativeBaselineQualified":False,"NativeInvocations":0,"MacReads":0}
pi=put(C/"complete-original-witness-qualifier-source-inverse-r1.json",(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"checker":checker,"sourceInverse":pi,"author":author,"sixOriginalHelpersExact":True,"protected":len(protected),"inverseOperations":len(ops)}))
