import pathlib,json,hashlib,ast,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'pdf-shared-documents-core18-native-preparation-r1';W=N/'source-stage-bound-r1';I=W/'independent-r1'
P=B/'pdf-original-callout-native10-preparation-r1/candidate/source-stage-bound-r1/independent-r1'
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def dump(p,obj):
 b=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
 assert not p.exists(),str(p)
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(b)
 return desc(p)
class Derivative:
 def __init__(self,p):
  self.parent=p;self.original=p.read_text();self.text=self.original;self.ops=[]
 def replace(self,old,new,count=None):
  assert old!=new and old
  positions=[];i=0
  while True:
   i=self.text.find(old,i)
   if i<0:break
   positions.append(i);i+=len(old)
  assert positions,(str(self.parent),'missing',old[:200])
  if count is not None:assert len(positions)==count,(str(self.parent),'count',old[:100],len(positions),count)
  for pos in reversed(positions):
   assert self.text[pos:pos+len(old)]==old
   self.text=self.text[:pos]+new+self.text[pos+len(old):]
   self.ops.append({'offset':pos,'old':old,'new':new})
 def write(self,p,parse=True):
  if parse:ast.parse(self.text)
  replay=self.original
  for op in self.ops:
   i=op['offset'];assert replay[i:i+len(op['old'])]==op['old']
   replay=replay[:i]+op['new']+replay[i+len(op['old']):]
  assert replay==self.text
  for op in reversed(self.ops):
   i=op['offset'];assert replay[i:i+len(op['new'])]==op['new']
   replay=replay[:i]+op['old']+replay[i+len(op['new']):]
  assert replay==self.original
  assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(self.text)
  return {'original':desc(self.parent),'candidate':desc(p),'operations':self.ops,'wholeForwardEqual':True,'wholeInverseEqual':True}
def functions(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

assert not I.exists()
transport=W/'source-full-package-freeze-r1-transport.json';t=json.loads(transport.read_bytes());summary=t['remoteSummary']
assert desc(transport)['sha256']=='afd1f4b336dd565178b638ca2fb1d7b7e3c8c30191d5c9e6351dfa1e245b04c5'
assert t['state']=='closed' and t['exitCode']==0 and t['transportClosure']['verified']
assert summary['status']=='SOURCE_PREPARED' and summary['sourcePrepared'] and summary['allOwnedChildrenClosed']
assert summary['sourceCount']==302 and summary['sourceBytes']==3670768 and summary['children']==23 and summary['controllerPID']==summary['controllerPGID']==72138
assert summary['receiptBytes']==2421654 and summary['receiptSHA256']=='0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8'
freeze=W/'native-source-freeze-r1.json';fd=desc(freeze);f=json.loads(freeze.read_bytes())
assert fd['bytes']==188287 and fd['sha256']=='154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a'
assert f['sourceCount']==302 and f['sourceBytes']==3670768 and f['originalContractsCount']==6 and f['source']=='9585573de71ff804c0f8ac39e442761c23e2340a'
a=Derivative(P/'source-independent-read-r1.py')
assert desc(a.parent)['sha256']=='4abb059320a7e614c45d5779323568656efdce7041494577be1e5e80367a2832'
a.replace('callout10-candidate','shared-documents-core18',4)
a.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',f['source'],1)
a.replace('e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d',summary['receiptSHA256'],1)
a.replace('63967f3d757e98fd7905d90458f328677c98531e05b2672947cf5c79bf6fffd1',fd['sha256'],1)
a.replace('==69604','==72138',1)
a.replace('3577819','3670768',2)
a.replace('"1221279543708837"','"1221293779665760"',1)
a.replace('import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal\n','import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,gzip\n',1)
old='signal.alarm(0)\nprint(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptBase64":base64.b64encode(rp.read_bytes()).decode()}))\n'
encoder="# BEGIN original lossless receipt wire encoding\nreceiptCompressed=gzip.compress(receiptRaw,mtime=0)\nassert len(receiptCompressed)<=3*1024**2\nreceiptWire={\"codec\":\"gzip\",\"rawBytes\":len(receiptRaw),\"rawSHA256\":hashlib.sha256(receiptRaw).hexdigest(),\n \"compressedBytes\":len(receiptCompressed),\"compressedSHA256\":hashlib.sha256(receiptCompressed).hexdigest(),\n \"base64\":base64.b64encode(receiptCompressed).decode()}\n# END original lossless receipt wire encoding"
new='receiptRaw=rp.read_bytes()\nassert len(receiptRaw)==2421654 and hashlib.sha256(receiptRaw).hexdigest()=="'+summary['receiptSHA256']+'"\n'+encoder+'\nwire=json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptGzip":receiptWire})\nassert len(wire.encode("utf-8"))+1<=3*1024**2\nsignal.alarm(0)\nprint(wire)\n'
a.replace(old,new,1)
assert functions(a.original)==functions(a.text) and len(functions(a.text))==2
I.mkdir()
ac=a.write(I/'source-independent-read-r1.py')
l=Derivative(P/'launch-source-independent-read-r1.py')
assert desc(l.parent)['sha256']=='f408657fc33018daeac0d38c83d133437811d3569c02e9f05ac364f1c015ba1f'
l.replace(str(P),str(I),1)
l.replace(ac['original']['sha256'],ac['candidate']['sha256'],1)
l.replace('callout10-candidate','shared-documents-core18',2)
l.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',f['source'],1)
l.replace('3577819','3670768',1)
l.replace('import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback\n','import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback,zlib\n',1)
old=' receiptRaw=base64.b64decode(value["sourceReceiptBase64"],validate=True);receiptBinding=proof["receipt"]\n assert len(receiptRaw)==receiptBinding["bytes"]==2187049 and hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]=="e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d"\n'
decoder=" # BEGIN bounded original lossless receipt wire decoding\n receiptWire=value[\"sourceReceiptGzip\"]\n assert type(receiptWire)is dict and set(receiptWire)=={\"codec\",\"rawBytes\",\"rawSHA256\",\"compressedBytes\",\"compressedSHA256\",\"base64\"}\n assert receiptWire[\"codec\"]==\"gzip\" and type(receiptWire[\"rawBytes\"])is int\n assert receiptWire[\"rawBytes\"]==receiptBinding[\"bytes\"] and receiptWire[\"rawSHA256\"]==receiptBinding[\"sha256\"]\n assert type(receiptWire[\"compressedBytes\"])is int and 0<receiptWire[\"compressedBytes\"]<=3*1024**2\n assert type(receiptWire[\"base64\"])is str\n receiptCompressed=base64.b64decode(receiptWire[\"base64\"],validate=True)\n assert len(receiptCompressed)==receiptWire[\"compressedBytes\"] and hashlib.sha256(receiptCompressed).hexdigest()==receiptWire[\"compressedSHA256\"]\n receiptDecoder=zlib.decompressobj(wbits=31)\n receiptRaw=receiptDecoder.decompress(receiptCompressed,receiptBinding[\"bytes\"]+1)\n assert len(receiptRaw)==receiptBinding[\"bytes\"] and receiptDecoder.eof\n assert not receiptDecoder.unused_data and not receiptDecoder.unconsumed_tail\n assert hashlib.sha256(receiptRaw).hexdigest()==receiptBinding[\"sha256\"]\n # END bounded original lossless receipt wire decoding"
new=' receiptBinding=proof["receipt"]\n assert type(receiptBinding["bytes"])is int and receiptBinding["bytes"]==2421654 and receiptBinding["sha256"]=="'+summary['receiptSHA256']+'"\n'+decoder+'\n assert len(receiptRaw)==receiptBinding["bytes"]==2421654 and hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]=="'+summary['receiptSHA256']+'"\n'
l.replace(old,new,1)
assert functions(l.original)==functions(l.text) and len(functions(l.text))==4
lc=l.write(I/'launch-source-independent-read-r1.py')
protectedPaths=[a.parent,l.parent,transport,freeze,W/'source-full-package-freeze-r1.py',W/'source-full-package-freeze-r1-body.py',W/'launch-source-full-package-freeze-r1.py',N/'root-one-original-shared18-source-stage-grant-r1.json']
protected=[desc(p)for p in protectedPaths]
proof=dump(I/'whole-original-full-source-read-and-lossless-wire-inverse-r1.json',{'schema':'pinkha-original-shared18-source-read-bounded-lossless-wire-inverse/1','chains':[ac,lc],'functionsExact':[{'kind':'reader','count':2},{'kind':'launcher','count':4}],'protectedOriginals':protected,'rawReceiptExpected':{'bytes':2421654,'sha256':summary['receiptSHA256'],'GCPPhysicalObservation':'NOT_YET_READ; requires this one authorized original Mac read'},'freezeExpected':fd,'sourceCount':302,'sourceBytes':3670768,'contracts':6,'ownOriginalControllerPID':72138,'children':23,'wireLimitBytes':3*1024**2,'originalBoundsSeconds':[150,180,210,240],'originalSourceBudgetMiB':[64,256],'totalOwnSourceMiB':[160,256],'onlyRuntimeLogicChange':'Lossless gzip receipt wire; bounded max_length decode with exact codec/raw count/SHA/compressed count/SHA/EOF and no trailing/unconsumed data. Original full receipt bytes retained.','newObserverOrWrapper':False,'Native':False,'sourceReadSubmitted':False,'allOriginalSourceClosureAndMembershipPredicatesPreserved':True,'rawForeignClassification':'PRIVATE on Mac/GCP only; never publish raw/base64/gzip receipt values.'})
plan=dump(I/'original-full-post-stage-read-plan-r1.json',{'schema':'pinkha-original-shared18-full-post-stage-read-plan/1','reader':ac['candidate'],'launcher':lc['candidate'],'wholeInverse':proof,'sourceStageJob':'job_002de303f144','sourceStageGrant':desc(N/'root-one-original-shared18-source-stage-grant-r1.json'),'sourceStageTransport':desc(transport),'originalActualSourceFreeze':fd,'sourceReadState':'WAITING_TARGETED_ROOT_SERIALIZATION_REVIEW; NOT_SUBMITTED','sourceOnly':True,'Native':False,'priorUnchangedBase64ReceiptWouldExceed3MiB':4*((2421654+2)//3),'existingWireLimitBytes':3*1024**2,'fullRawKeptExact':True,'controls':'Authentic retained complete prior Callout source receipt e80ca1; never claims current Shared18 raw observation.'})
print(json.dumps({'reader':ac['candidate'],'launcher':lc['candidate'],'proof':proof,'plan':plan,'operations':[len(ac['operations']),len(lc['operations'])],'helpersExact':[2,4],'sourceReadSubmitted':False},ensure_ascii=False))
