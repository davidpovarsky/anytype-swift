#!/usr/bin/env python3
"""Create only the owned source derivative; no supervisor/module invocation."""
import ast,datetime,hashlib,json,pathlib
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/supervisor-receipt-memory-source-r1")
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/candidate/remote_supervisor.py")
EXPECTED="935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125"
ops=json.loads("[{\"index\":7593,\"before\":\"    raw=regular(PHASE/\\\"receipt.json\\\",16*MIB);v=json.loads(raw)\\n\",\"after\":\"    raw=regular(PHASE/\\\"receipt.json\\\",16*MIB)\\n    receipt_input={\\\"path\\\":str(PHASE/\\\"receipt.json\\\"),\\\"bytes\\\":len(raw),\\\"sha256\\\":hashlib.sha256(raw).hexdigest()}\\n    # json.loads(bytes) decodes the same text while its caller still owns raw.\\n    # Retire that full binary copy before allocating the complete JSON object.\\n    text=raw.decode(json.detect_encoding(raw),\\\"surrogatepass\\\")\\n    del raw\\n    v=json.loads(text)\\n    del text\\n\"},{\"index\":9171,\"before\":\"    r[\\\"innerReceipt\\\"]={\\\"path\\\":str(PHASE/\\\"receipt.json\\\"),\\\"bytes\\\":len(raw),\\\"sha256\\\":hashlib.sha256(raw).hexdigest()}\\n\",\"after\":\"    r[\\\"innerReceipt\\\"]=receipt_input\\n\"}]")
def meta(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(p,b):
 with p.open("xb") as f:f.write(b)
 return meta(p)
def funcs(s):
 lines=s.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
assert not D.exists()
raw=P.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
before=raw.decode();after=before
for op in ops:
 i=op["index"];assert after[i:i+len(op["before"])]==op["before"]
 after=after[:i]+op["after"]+after[i+len(op["before"]):]
reverse=after
for op in reversed(ops):
 i=op["index"];assert reverse[i:i+len(op["after"])]==op["after"]
 reverse=reverse[:i]+op["before"]+reverse[i+len(op["after"]):]
assert reverse==before
f0,f1=funcs(before),funcs(after);assert set(f0)==set(f1) and len(f0)==12
assert [k for k in f0 if f0[k]!=f1[k]]==["reconcile"]
assert before.replace(f0["reconcile"],"<RECONCILE>")==after.replace(f1["reconcile"],"<RECONCILE>")
assert ast.dump(ast.parse(f0["regular"]))==ast.dump(ast.parse(f1["regular"]))
assert 'if r["wrapperKernelMaxRSSBytes"]>24*MIB:' in after
# Only existing exact original controls and all already-collected raw are protected.
protected=[P]+sorted((P.parents[2]/'candidate-r5-actual-outcome-intake-r1/raw-originals').iterdir())
protectedBefore=[meta(p) for p in protected]
D.mkdir(mode=0o700)
child=put(D/'remote_supervisor.memory-lifetime.py',after.encode())
proof=dict(schema="pinkha.core40-supervisor-json-lifetime-source-inverse/1",atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),original=meta(P),derivative=child,operations=ops,wholeOriginal=before,wholeDerivative=after,completeForwardAndReverseEqual=True,unchangedFunctionHashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in f0.items() if k!="reconcile"},allOutsideReconcileExact=True,regularFileIdentitySizeAndMetadataGuardsUnchanged=True,unchanged24MiBGuard=True,unchangedNativeFixtures=True,protectedBefore=protectedBefore,protectedAfter=[meta(p) for p in protected],actualNativeActions=0,macActions=0,currentRoleIsSourceOnly=True)
assert proof["protectedBefore"]==proof["protectedAfter"]
p=put(D/'whole-supervisor-source-inverse-r1.json',(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode())
print(json.dumps(dict(source=child,proof=p,unchangedHelpers=len(proof["unchangedFunctionHashes"]),protectedCount=len(protected))))
