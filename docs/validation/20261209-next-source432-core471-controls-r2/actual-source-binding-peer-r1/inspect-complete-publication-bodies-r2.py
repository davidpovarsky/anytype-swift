import ast,base64,collections,datetime,gzip,hashlib,json,pathlib,re,zlib,textwrap
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'research-actual-source158-binding-publication-peer-r1'
O=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1/current-core400-repair-successor-r1/current-core471-r20-source158-proposal-r1/actual-source158-bound-r2'
manifest=json.loads((O/'EXACT_SAFE_SOURCE158_BOUND_PUBLICATION_MANIFEST_R2.json').read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
MAX_BODY=12*1024*1024
reviews=[];global_expanded={};allflags=[];unparsed=[]
def scan_file(index,entry):
 b=pathlib.Path(entry['path']).read_bytes()
 assert len(b)==entry['bytes'] and sha(b)==entry['sha256']
 out={'index':index,'file':entry,'allBytesRead':True,'topKind':None,'jsonDictionaryCount':0,'literalStringCount':0,'pythonProgramsParsed':0,'expandedBodies':[],'structuralCandidates':[],'textCandidates':[],'metadataReferences':[],'unparsedEncodedCandidates':[]}
 seenbody=set();seenstr=set()
 def flag(kind,path,keys=None,sz=None):
  out['structuralCandidates'].append({'kind':kind,'where':path,'keys':keys,'encodedBytes':sz})
 def walk(v,path,depth):
  assert depth<100,('depth',entry['path'],path)
  if isinstance(v,dict):
   out['jsonDictionaryCount']+=1;k=set(v);kl={str(x).lower().replace('_','').replace('-','') for x in k}
   if 'notes' in k and ('gid' in k or 'resource_type' in k or ('name' in k and 'assignee' in k)):flag('actual-task-body-candidate',path,sorted(k))
   if 'agent_id' in k and 'run' in k and 'state' in k and ('stage' in k or 'evidence' in k) and ('at' in k or 'updated_at' in k):flag('actual-heartbeat-body-candidate',path,sorted(k))
   lease_mark=('leaseid' in kl or 'leasepath' in kl or 'leasefile' in kl or 'expiresat' in kl or 'ownerpid' in kl)
   if lease_mark and len(kl & {'owner','owneragent','agentid','project','projectid','pid','state','status','run','startedat','updatedat'})>=3:flag('actual-lease-body-candidate',path,sorted(k))
   if 'rows' in k and isinstance(v['rows'],list) and len(v['rows'])>10 and any(isinstance(z,dict) and any(a in z for a in ['raw','body','value','lease']) for z in v['rows']):flag('raw-canonical-rows-candidate',path,sorted(k),len(v['rows']))
   for k,z in v.items():
    where=path+'/'+str(k)
    lk=str(k).lower().replace('_','').replace('-','')
    if lk in {'password','accesstoken','refreshtoken','apikey','clientsecret','authorization','cookie','setcookie'} and isinstance(z,str) and z and not any(a in z for a in ['UNBOUND','<','REDACT','os.environ','getenv']):
     flag('credential-value-candidate',where,[str(k)],len(z))
    walk(z,where,depth+1)
  elif isinstance(v,(list,tuple)):
   for i,z in enumerate(v):walk(z,path+'/'+str(i),depth+1)
  elif isinstance(v,str):
   out['literalStringCount']+=1;s=v.strip();bh=sha(v.encode())
   if bh in seenstr:return
   seenstr.add(bh)
   if len(s)>128:
    for token in re.findall(r'(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{128,}={0,2}(?![A-Za-z0-9+/])',s):
     if token!=s:walk(token,path+'::embedded-base64-token',depth+1)
   if any(x in s for x in ['.private.json','/var/lib/project-heartbeat/sessions/','/var/lib/mac-storage/']):
    if len(s)<600:out['metadataReferences'].append({'where':path,'bytes':len(s.encode()),'value':s})
   if re.search(r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|Bearer [A-Za-z0-9._~-]{24,})',s):
    out['textCandidates'].append({'kind':'credential-pattern-candidate','where':path,'bytes':len(v.encode()),'sha256':bh})
   if (s.startswith('{') and s.endswith('}')) or (s.startswith('[') and s.endswith(']')):
    try:x=json.loads(s)
    except (ValueError,RecursionError):x=None
    if x is not None:
     add(v.encode(),path+'::json-string','json',depth+1);return
   if len(s)>120 and (s.startswith(('import ','from ','#','def ')) or '\ndef ' in s or '\nimport ' in s):
    try:ast.parse(s)
    except (SyntaxError,ValueError,RecursionError):pass
    else:add(v.encode(),path+'::python-string','python',depth+1);return
   compact=''.join(s.split())
   if len(compact)>=128 and len(compact)%4==0 and re.fullmatch(r'[A-Za-z0-9+/]+={0,2}',compact):
    try:raw=base64.b64decode(compact,validate=True)
    except (ValueError,base64.binascii.Error):return
    if raw.startswith(b'\x1f\x8b'):
     dec=zlib.decompressobj(16+zlib.MAX_WBITS);raw=dec.decompress(raw,MAX_BODY+1);assert len(raw)<=MAX_BODY and dec.eof and not dec.unconsumed_tail,'gzip bound';add(raw,path+'::base64-gzip','auto',depth+1)
    elif raw[:1]==b'x' and len(raw)>2 and raw[1] in (1,94,156,218):
     try:
      dec=zlib.decompressobj();data=dec.decompress(raw,MAX_BODY+1)
      if dec.eof and not dec.unconsumed_tail and len(data)<=MAX_BODY:add(data,path+'::base64-zlib','auto',depth+1)
      else:out['unparsedEncodedCandidates'].append({'where':path,'bytes':len(raw),'sha256':sha(raw),'reason':'zlib-not-complete-bounded'})
     except zlib.error:pass
    else:
     try:text=raw.decode()
     except UnicodeDecodeError:
      out['unparsedEncodedCandidates'].append({'where':path,'bytes':len(raw),'sha256':sha(raw),'reason':'base64-binary-not-text'})
     else:
      if text.strip().startswith(('{','[','import ','from ','#')) or '\ndef ' in text:add(raw,path+'::base64','auto',depth+1)
      else:out['unparsedEncodedCandidates'].append({'where':path,'bytes':len(raw),'sha256':sha(raw),'reason':'base64-text-needs-inspection','textPrefix':text[:80]})
 def add(data,path,kind='auto',depth=0):
  assert len(data)<=MAX_BODY
  h=sha(data)
  if h in seenbody:return
  seenbody.add(h);global_expanded[h]={'bytes':len(data),'sha256':h}
  text=data.decode('utf-8');s=text.strip();actual=kind
  if kind=='auto':
   try:j=json.loads(text);actual='json'
   except ValueError:
    try:tree=ast.parse(textwrap.dedent(text));actual='python'
    except (SyntaxError,ValueError,RecursionError):actual='text'
  if actual=='json':
   j=json.loads(text);walk(j,path,depth+1)
  elif actual=='python':
   tree=ast.parse(textwrap.dedent(text));out['pythonProgramsParsed']+=1
   for n in ast.walk(tree):
    if isinstance(n,ast.Constant) and isinstance(n.value,str):walk(n.value,path+':line'+str(getattr(n,'lineno',0)),depth+1)
    if isinstance(n,(ast.Dict,ast.List,ast.Tuple)):
     try:v=ast.literal_eval(n)
     except (ValueError,SyntaxError,TypeError,MemoryError,RecursionError):continue
     walk(v,path+':literal-line'+str(getattr(n,'lineno',0)),depth+1)
  else:
   # Plain source-body fragments/Markdown are scanned as complete text, without executing.
   walk(text,path+'::text',depth+1)
  out['expandedBodies'].append({'where':path,'bytes':len(data),'sha256':h,'parsedAs':actual})
  if path=='$':out['topKind']=actual
 add(b,'$')
 return out
for i,x in enumerate(manifest['files']):reviews.append(scan_file(i,x))
result={'schema':'research-source158-full-publication-classification-inspection/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'manifest':{'path':str(O/'EXACT_SAFE_SOURCE158_BOUND_PUBLICATION_MANIFEST_R2.json'),'sha256':sha((O/'EXACT_SAFE_SOURCE158_BOUND_PUBLICATION_MANIFEST_R2.json').read_bytes())},'completeFileCount':len(reviews),'completeFileBytes':sum(x['file']['bytes'] for x in reviews),'uniqueExpandedBodies':list(global_expanded.values()),'uniqueExpandedBytes':sum(x['bytes'] for x in global_expanded.values()),'files':reviews,'classification':'PENDING_HUMAN_SEMANTIC_DISPOSITION_NOT_AN_AUTOMATIC_ALLOWLIST','controllersExecuted':0}
p=E/'private/COMPLETE_PUBLICATION_CLASSIFICATION_INSPECTION_R2.private.json'
with p.open('x') as f:f.write(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
b=p.read_bytes()
print(json.dumps({'inspection':{'path':str(p),'bytes':len(b),'sha256':sha(b)},'files':len(reviews),'bytes':result['completeFileBytes'],'expandedBodies':len(global_expanded),'expandedBytes':result['uniqueExpandedBytes'],'candidates':[{'index':r['index'],'file':r['file']['path'],'structural':r['structuralCandidates'],'text':r['textCandidates'],'unparsed':r['unparsedEncodedCandidates']} for r in reviews if r['structuralCandidates'] or r['textCandidates'] or r['unparsedEncodedCandidates']],'perFile':[{k:r[k] for k in ['index','topKind','jsonDictionaryCount','literalStringCount','pythonProgramsParsed']}|{'expandedCount':len(r['expandedBodies']),'referenceCount':len(r['metadataReferences'])} for r in reviews]},ensure_ascii=False))
