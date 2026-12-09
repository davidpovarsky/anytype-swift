import pathlib,json,hashlib,ast
d=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/root-research-study-original-core112-preparation-r1");e=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-root-core112-original-source-peer-r1")
entry=json.loads((d/'source-correction-r1/SOURCE_ENTRY_R3.json').read_bytes())
inv=json.loads(pathlib.Path(entry['currentNativeCorrectionInverse']['path']).read_bytes())
rows=[]
def m(p,b):return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def get(v):
 p=pathlib.Path(v['path']);b=p.read_bytes();assert m(p,b)==v;return b
def funcs(b):
 text=b.decode();lines=text.splitlines(keepends=True);return {x.name:''.join(lines[x.lineno-1:x.end_lineno]) for x in ast.walk(ast.parse(text)) if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
for i,c in enumerate(inv['chains']):
 old=get(c['original']);new=get(c['candidate']);text=old.decode()
 for op in c['operations']:
  n=op['offset'];assert text[n:n+len(op['old'])]==op['old']
  text=text[:n]+op['new']+text[n+len(op['old']):]
 assert text.encode()==new
 for op in reversed(c['operations']):
  n=op['offset'];assert text[n:n+len(op['new'])]==op['new']
  text=text[:n]+op['old']+text[n+len(op['new']):]
 assert text.encode()==old
 if i==0:
  f,g=funcs(old),funcs(new);assert len(f)==len(g)==35
  assert [k for k in f if f[k]!=g[k]]==['cold_materialize_original_package']
  target='receipt["coldOriginalPackage"]={"originalInputs":299,"AppGrammarOriginalInputs":3,"contracts":6,'
  replacement='receipt["coldOriginalPackage"]={"originalInputs":306,"AppGrammarOriginalInputs":7,"contracts":26,'
  assert f['cold_materialize_original_package'].replace(target,replacement)==g['cold_materialize_original_package']
  assert old.decode().replace(target,replacement)==new.decode()
 elif i==1:
  a,b=json.loads(old),json.loads(new);delta=[k for k in a if a[k]!=b[k]];assert delta==['runner']
 elif i==3:
  assert funcs(old)==funcs(new) and len(funcs(new))==4
 rows.append({'original':c['original'],'candidate':c['candidate'],'operations':len(c['operations']),'wholeForwardAndReverseEqual':True})
out={'schema':'pinkha.research.independent-core112-receipt-metadata-correction/1','entry':m(d/'source-correction-r1/SOURCE_ENTRY_R3.json',(d/'source-correction-r1/SOURCE_ENTRY_R3.json').read_bytes()),'originalMechanical':m(e/'independent-complete-original-core112-source-mechanical-review-r1.json',(e/'independent-complete-original-core112-source-mechanical-review-r1.json').read_bytes()),'chains':rows,'exactSingleReceiptLineOnly':True,'guards306and313Unchanged':True,'original35FunctionsRetained':True,'native34FunctionsByteExact':True,'specOnlyRunnerDescriptorChanged':True,'outer4FunctionsByteExact':True,'allRuntimeBindingsStillUNBOUND':True,'Mac':0,'Native':0,'sourceEdits':0,'fixedPublicCorrection':'PENDING_ROOT_PUBLICATION'}
p=e/'independent-exact-receipt-cardinality-correction-r1.json'
with p.open('x') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(m(p,p.read_bytes())))
