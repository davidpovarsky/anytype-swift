from pathlib import Path
import ast,hashlib,json,difflib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'pdf-hebrew-punctuation-root-stream-verifier-r1'
D=B/'pdf-hebrew-punctuation-root-stream-verifier-r2'
P=B/'pdf-hebrew-punctuation-baseline-full-seal-r2/transfer-r1/hebrew-punctuation-packet-transfer-r1-ssh.py'
old=(A/'verify-original-punctuation-packet-stream-r1.py').read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='d194e56bd45111019aa704b7ae4d152259dbc1af92d870aaade12ae60709a741'
replacements=[
("BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-verifier-r1')","BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-verifier-r2')"),
("ERR=BASE/'root-stream-r1.stderr';STDIN=BASE/'root-stream-r1.stdin';RECEIPT=BASE/'root-stream-r1.receipt.json'","ERR=BASE/'root-stream-r2.stderr';STDIN=BASE/'root-stream-r2.stdin';RECEIPT=BASE/'root-stream-r2.receipt.json'"),
("  assert size<=8*MIB,('bounded metadata total',size)","  assert size<=4*MIB,('bounded live metadata; reserve 4MiB for final proof',size)"),
("""   chunk=self.pending;self.pending=b''
   if not chunk:chunk=self.compressed.read_chunk()
   assert chunk, 'truncated gzip before verified EOF'
   out=self.decoder.decompress(chunk,65536)
   self.pending=self.decoder.unconsumed_tail
   assert not self.decoder.unused_data, 'compressed data after single gzip member'
""","""   # Drain decoder output before requesting more compressed input. An empty
   # call is deliberate: bounded zlib output may still be internally buffered.
   chunk=self.pending;self.pending=b''
   out=self.decoder.decompress(chunk,65536)
   self.pending=self.decoder.unconsumed_tail
   assert not self.decoder.unused_data, 'compressed data after single gzip member'
   if not out and not self.pending and not self.decoder.eof:
    chunk=self.compressed.read_chunk()
    assert chunk, 'truncated gzip before verified EOF'
    out=self.decoder.decompress(chunk,65536)
    self.pending=self.decoder.unconsumed_tail
    assert not self.decoder.unused_data, 'compressed data after single gzip member'
"""),
("     assert item.isdir(),('directory metadata',name);directories+=1","     assert item.isdir() and item.size==0,('directory metadata',name);directories+=1"),
("""   if compressed is not None:compressed.close()
   cleanup();r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
""","""   try:
    if compressed is not None:compressed.close()
   finally:
    # A pipe/selector close error must not bypass actual owned SSH cleanup.
    cleanup()
   r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
"""),
("""  assert len(data)<=4*MIB
  with RECEIPT.open('xb') as f:f.write(data)
""","""  assert len(data)<=4*MIB
  metadataBeforeProof=sum(p.lstat().st_size for p in BASE.iterdir())
  assert metadataBeforeProof+len(data)<=8*MIB,('complete metadata/proof bound',metadataBeforeProof,len(data))
  with RECEIPT.open('xb') as f:f.write(data)
""")]
# Match exact indentation from the real source, not an inferred display indent.
replacements[2]=(" assert size<=8*MIB,('bounded metadata total',size)"," assert size<=4*MIB,('bounded live metadata; reserve 4MiB for final proof',size)")
new=old
steps=[]
for a,b in replacements:
 assert new.count(a)==1,(a,new.count(a))
 steps.append({'beforeSHA256':hashlib.sha256(new.encode()).hexdigest(),'old':a,'new':b})
 new=new.replace(a,b,1)
 steps[-1]['afterSHA256']=hashlib.sha256(new.encode()).hexdigest()
ast.parse(new)
restored=new
for row in reversed(steps):
 assert restored.count(row['new'])==1
 restored=restored.replace(row['new'],row['old'],1)
 assert hashlib.sha256(restored.encode()).hexdigest()==row['beforeSHA256']
assert restored==old
parent=P.read_text()
assert hashlib.sha256(parent.encode()).hexdigest()=='28187288b22a61f7e2ba0157e2d34a331ee6d9c6e4825da9f0d452ecdd5f3d71'
names=['now','sha','cancel','group','observation','signal_owned','retire','wait_once','cleanup']
def defs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
assert all(defs(parent)[n]==defs(new)[n] for n in names)
# Whole indexed inverse to original2818; offsets are character positions, bytes and hashes separately bind UTF-8.
sm=difflib.SequenceMatcher(None,parent.splitlines(keepends=True),new.splitlines(keepends=True),autojunk=False)
pa=parent.splitlines(keepends=True);na=new.splitlines(keepends=True)
ops=[]
for tag,i,j,k,l in sm.get_opcodes():
 if tag=='equal':continue
 ops.append({'tag':tag,'oldStart':sum(map(len,pa[:i])),'oldEnd':sum(map(len,pa[:j])),'newStart':sum(map(len,na[:k])),'newEnd':sum(map(len,na[:l])),'old':''.join(pa[i:j]),'new':''.join(na[k:l])})
f=parent
for o in reversed(ops):assert f[o['oldStart']:o['oldEnd']]==o['old'];f=f[:o['oldStart']]+o['new']+f[o['oldEnd']:]
assert f==new
f=new
for o in reversed(ops):assert f[o['newStart']:o['newEnd']]==o['new'];f=f[:o['newStart']]+o['old']+f[o['newEnd']:]
assert f==parent
D.mkdir(exist_ok=False)
files={
 'verify-original-punctuation-packet-stream-r2.py':new,
 'r1-to-r2-source-inverse.json':json.dumps({'schema':'pinkha-source-only-whole-inverse/1','status':'SOURCE_ONLY_NOT_EXECUTED','parent':str(A/'verify-original-punctuation-packet-stream-r1.py'),'parentSHA256':hashlib.sha256(old.encode()).hexdigest(),'newSHA256':hashlib.sha256(new.encode()).hexdigest(),'operations':steps,'completeInverseExact':True},sort_keys=True,indent=2)+'\n',
 'whole-client-source-inverse-r2.json':json.dumps({'schema':'pinkha-source-only-indexed-whole-inverse/1','status':'SOURCE_ONLY_NOT_EXECUTED','parent':str(P),'parentSHA256':hashlib.sha256(parent.encode()).hexdigest(),'newSHA256':hashlib.sha256(new.encode()).hexdigest(),'operations':ops,'originalFunctions':names,'allOriginalFunctionsByteExact':True,'forwardAndReverseWholeBytesExact':True},sort_keys=True,indent=2)+'\n',
 'r1-to-r2-streaming.diff':''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='unexecuted-r1',tofile='source-only-r2')),
 'client-streaming.diff':''.join(difflib.unified_diff(parent.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='accepted2818',tofile='source-only-root-stream-r2'))
}
rows=[]
for n,v in files.items():
 b=v.encode()
 with (D/n).open('xb') as out:out.write(b)
 rows.append({'path':str(D/n),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
print(json.dumps({'status':'SOURCE_ONLY_NOT_EXECUTED','files':rows,'r1ToR2Operations':len(steps),'originalInverseOperations':len(ops),'oldNineLifecycleFunctionsExact':True}))
