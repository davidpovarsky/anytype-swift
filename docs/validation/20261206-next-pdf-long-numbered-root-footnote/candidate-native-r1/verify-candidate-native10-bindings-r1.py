#!/usr/bin/env python3
"""Read-only source binding/inverse verification; never import a launch source."""
import ast,copy,hashlib,json,pathlib,sys
P=pathlib.Path
root=P(__file__).resolve().parent
old=P(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'pdf-numbered-root-original-reference-native-plan-r1'
def sha(b):return hashlib.sha256(b).hexdigest()
def funcs(s):
 lines=s.splitlines(keepends=True)
 return [(n.name,''.join(lines[n.lineno-1:n.end_lineno])) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
d=json.loads((root/'native-bindings.json').read_text());checked={}
for name,m in d['files'].items():
 b=(root/name).read_bytes();assert len(b)==m['bytes'] and sha(b)==m['sha256'];checked[name]=m
 if name.endswith('.py'):ast.parse(b)
for key in ['controller','wrapper','remote','ssh']:
 row=d['inverse'][key];source=(root/row['newName']).read_text();inverse=source
 for change in reversed(row['replacements']):
  assert inverse.count(change['new'])==change['count']
  inverse=inverse.replace(change['new'],change['old'])
 assert sha(inverse.encode())==row['oldSHA256']
 assert (old/row['oldName']).read_bytes()==inverse.encode()
 if key!='remote':assert funcs(source)==funcs(inverse)
 else:
  a,b=funcs(source),funcs(inverse);assert len(a)==len(b)==13
  for x,y in zip(a,b):
   assert x[0]==y[0]
   if x[0]!='reconcile':assert x==y
spec=json.loads((root/'candidate-numbered-root-r1-spec.json').read_text())
oldText=d['inverse']['spec']['oldText'];oldSpec=json.loads(oldText);inverse=copy.deepcopy(spec)
for key in d['inverse']['spec']['changedTopLevelKeys']:
 if key in oldSpec:inverse[key]=oldSpec[key]
 else:del inverse[key]
assert inverse==oldSpec
def original_order(value,template):
 if isinstance(template,dict):
  assert isinstance(value,dict) and value.keys()==template.keys()
  return {key:original_order(value[key],template[key]) for key in template}
 if isinstance(template,list):
  assert isinstance(value,list) and len(value)==len(template)
  return [original_order(x,y) for x,y in zip(value,template)]
 assert value==template
 return value
inverse=original_order(inverse,oldSpec)
assert json.dumps(inverse,indent=2)+'\n'==oldText
assert sha(oldText.encode())==d['inverse']['spec']['oldSHA256']
assert (old/'original-context-reference-r1-spec.json').read_text()==oldText
assert spec['retainedOriginalNumberedBaseline']==oldSpec['previous']
assert spec['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'
assert spec['sourceFreeze']['packageTrackedInputCount']==294
assert spec['previous']['source']=='0434644ea14d526e5e4583237deaa2022a9332f9'
assert spec['previous']['manifestSHA256']=='af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf'
assert spec['retainedOriginalNumberedBaseline']['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
assert spec['retainedOriginalNumberedBaseline']['assertionFailures']==8
assert len(spec['methods'])==len(set(spec['methods']))==10 and len(spec['classes'])==6
assert spec['filter']=='|'.join(p['class']+'/'+p['method'] for p in spec['methodPairs'])
assert spec['methods']==[p['method'] for p in spec['methodPairs']]
assert not any(k.startswith('capture') and v for k,v in spec.items())
assert not any('Capture' in m for m in spec['methods'])
assert len(spec['additionalInputFiles'])==len(spec['additionalInputGitBlobs'])==71
assert sum(v['bytes'] for v in spec['additionalInputFiles'].values())==239563156
assert spec['originalNumberedOracle']['sha256']=='70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
assert len(json.dumps(spec).encode())==d['specArgumentBytes']<112*1024
freeze=(root/'candidate-source-freeze-r1.json').read_bytes()
assert len(freeze)==2467 and sha(freeze)==spec['sourceFreezeFile']['sha256']
assert json.loads(freeze)==spec['sourceFreeze']
print(json.dumps({'schema':'pinkha-candidate10-binding-source-verification/1','status':'SOURCE_BINDINGS_AND_FULL_INVERSES_VERIFIED',
 'source':spec['source'],'files':checked,'functionsUnchanged':d['functionsUnchanged'],'remoteLifecycleUnchanged':True,
 'referenceCount':71,'referenceBytes':239563156,'methods':spec['methods'],'captureFlagsFalse':True,
 'sourcePackageCount':294,'currentLiveBundleSource':spec['previous']['source'],'retainedRedBaselineSource':spec['retainedOriginalNumberedBaseline']['source'],
 'nativeExecuted':False,'cacheMutation':False,'specArgumentBytes':d['specArgumentBytes'],'samePIDEnvelopeArgumentBytes':d['samePIDEnvelopeArgumentBytes']},sort_keys=True))
