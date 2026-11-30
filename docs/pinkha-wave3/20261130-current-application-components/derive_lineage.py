"""Finite source-only whole inverse, selected Swift method spans, no imports/tests."""
import ast,difflib,hashlib,json,pathlib,re
P=pathlib.Path(__file__).resolve().parent
D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
def ident(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'mode':'100644'}
def method(raw,name):
 text=raw.decode();hits=list(re.finditer(r'^    func '+re.escape(name)+r'\(',text,re.M));assert len(hits)==1,(name,len(hits))
 first=hits[0].start();p=text.index('{',hits[0].end());i=p;depth=0;quote=None;comment=0
 while i<len(text):
  if comment:
   if text.startswith('/*',i):comment+=1;i+=2
   elif text.startswith('*/',i):comment-=1;i+=2
   else:i+=1
   continue
  if quote:
   if text[i]=='\\':i+=2
   elif text.startswith(quote,i):i+=len(quote);quote=None
   else:i+=1
   continue
  if text.startswith('//',i):i=text.find('\n',i);assert i>=0;continue
  if text.startswith('/*',i):comment=1;i+=2;continue
  if text.startswith('"""',i):quote='"""';i+=3;continue
  if text[i]=='"':quote='"';i+=1;continue
  if text[i]=='{':depth+=1
  elif text[i]=='}':
   depth-=1
   if depth==0:
    end=i+1
    if end<len(text) and text[end]=='\n':end+=1
    return len(text[:first].encode()),text[first:end].encode()
  i+=1
 raise AssertionError(name)
s=json.loads((D/'original_sources.json').read_bytes())
definitions={}
for row in s['profiles'].values():
 doc=row.get('originalProfile',{})
 for lane in doc.get('lanes',{}).values():
  source=doc['sources'][lane['source']]
  definitions.setdefault(source['path'],{'before':{k:source[k] for k in ('bytes','sha256','gitBlob') if k in source},'methods':set()})['methods'].update(lane['methods'])
renderer=s['profiles']['core24']['originalProfile'];path=renderer['sourcePath']
definitions[path]={'before':{k:renderer['source'][k] for k in ('bytes','sha256','gitBlob')},'methods':set(renderer['originalMethods']+renderer['addedMethods'])}
rows={}
for path,row in definitions.items():
 current=P/'current-tests'/path
 if not current.exists():continue
 after=current.read_bytes()
 if path.endswith('AnyNativeTextRendererTests.swift'):before=(P/'original-test-bodies/AnyNativeTextRendererTests.swift').read_bytes()
 else:before=after[:row['before']['bytes']]
 assert hashlib.sha256(before).hexdigest()==row['before']['sha256']
 if before==after:continue
 left,right=before.decode().splitlines(True),after.decode().splitlines(True)
 leftoffs=[0];rightoffs=[0]
 for line in left:leftoffs.append(leftoffs[-1]+len(line.encode()))
 for line in right:rightoffs.append(rightoffs[-1]+len(line.encode()))
 ops=[]
 for tag,i,j,k,l in difflib.SequenceMatcher(a=left,b=right,autojunk=False).get_opcodes():
  if tag=='equal':continue
  a=''.join(left[i:j]).encode();b=''.join(right[k:l]).encode()
  ops.append({'beforeOffset':leftoffs[i],'beforeBytes':len(a),'beforeSHA256':hashlib.sha256(a).hexdigest(),'beforeUTF8':a.decode(),
              'afterOffset':rightoffs[k],'afterBytes':len(b),'afterSHA256':hashlib.sha256(b).hexdigest(),'afterUTF8':b.decode()})
 restored=after
 for op in reversed(ops):restored=restored[:op['afterOffset']]+op['beforeUTF8'].encode()+restored[op['afterOffset']+op['afterBytes']:]
 assert restored==before
 spans={}
 for name in sorted(row['methods']):
  oldoff,old=method(before,name);newoff,new=method(after,name);assert old==new,name
  spans[name]={'beforeOffset':oldoff,'afterOffset':newoff,'bytes':len(old),'sha256':hashlib.sha256(old).hexdigest()}
 rows[path]={'before':ident(before),'after':ident(after),'operations':ops,'selectedMethodSpans':spans,
  'fixtureChanges':('Current original navigation mode defaults false; original five method bodies exact; separate opt-in navigation helpers and explicit continuation type remain compiled.'
    if path.endswith('AnyNativeTextRendererTests.swift') else 'Complete original body is an exact prefix; additive tests/helpers remain compiled and unselected.')}
 old=P/'original-test-bodies'/path;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(before)
result={'schema':'pinkha-current-component-test-source-lineage-v1','currentSource':'5781d0ae82b8953e473072330048c8483c32de0f',
 'compilerInputsRewritten':False,'runtimeTestsExecuted':0,'rows':rows,
 'scope':'Original selected method bodies plus complete current compiler sources; declaration views never become compiler inputs.'}
(D/'test-source-lineage.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({'sourceOnly':True,'pairs':len(rows),'operations':sum(len(r['operations']) for r in rows.values()),'selectedBodies':sum(len(r['selectedMethodSpans']) for r in rows.values())}))
