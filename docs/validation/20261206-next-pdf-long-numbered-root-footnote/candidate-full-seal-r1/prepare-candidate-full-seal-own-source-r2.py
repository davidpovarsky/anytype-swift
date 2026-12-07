#!/usr/bin/env python3
"""Source-only additive accounting successor; preserves every prior control."""
from pathlib import Path
import ast,difflib,hashlib,json
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-candidate-full-seal-r1')
def h(b):return hashlib.sha256(b).hexdigest()
def put(name,b):
 p=D/name
 with p.open('xb') as f:f.write(b)
 return {'file':name,'bytes':len(b),'sha256':h(b)}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
old=(D/'candidate-full-seal-r1.py').read_text();assert h(old.encode())=='afbc390d7c812f12516a1f7a6e87aa8e29b19ce31aa9f79becf84d46854cc712'
s=old;changes=[]
for a,b in [
 ('MIB=1024**2;OWN_DISK=1536*MIB','MIB=1024**2;OWN_DISK=1536*MIB;SOURCE_DISK=160*MIB;SOURCE_MEMORY=256*MIB'),
 ('requiredDisk=disk+pendingDisk+OWN_DISK+4*1024**3;requiredMemory=memory+pendingMemory+LIMIT+int(1.5*1024**3)','requiredDisk=disk+pendingDisk+OWN_DISK+SOURCE_DISK+4*1024**3;requiredMemory=memory+pendingMemory+LIMIT+SOURCE_MEMORY+int(1.5*1024**3)'),
 ("'peers':peers,'processCountsAreAdmissionGates':False}","'peers':peers,'ownSourceForecast':{'diskBytes':SOURCE_DISK,'memoryBytes':SOURCE_MEMORY,'separateFromCustody':True},'ownCustodyForecast':{'diskBytes':OWN_DISK,'memoryBytes':LIMIT},'processCountsAreAdmissionGates':False}")]:
 assert s.count(a)==1 and b not in s;s=s.replace(a,b);changes.append({'old':a,'new':b,'count':1})
ast.parse(s);back=s
for c in reversed(changes):assert back.count(c['new'])==1;back=back.replace(c['new'],c['old'])
assert back==old
def funcs(t):return {n.name:ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
assert funcs(s)==funcs(old)
row=put('candidate-full-seal-r2.py',s.encode())
diff=put('own-source-reserve-r1-to-r2.diff',''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='unexecuted-afbc-r1',tofile='candidate-custody-r2')).encode())
derivation=json.loads((D/'source-derivation.json').read_text());assert derivation['candidateSHA256']==h(old.encode())
derivation['substitutions']+=changes;derivation['candidateSHA256']=h(s.encode());derivation['files']=[row,diff];derivation['ownSourceForecastSeparate']={'diskBytes':160*1024**2,'memoryBytes':256*1024**2}
derivation['priorUnexecutedSourceSHA256']=h(old.encode());derivation['all28FunctionsExactToPriorUnexecutedSource']=True
derivation['reason']='Explicitly reserve the separately declared own source160MiB/256MiB in addition to custody1536MiB/256MiB; no budget decrease or native/test change.'
back=s
for c in reversed(derivation['substitutions']):assert back.count(c['new'])==c['count'];back=back.replace(c['new'],c['old'])
assert h(back.encode())==derivation['parentSHA256']=='38c7fbc449fbc6eefd1dae6ec36b67676309918be81caf54e468a969fc90d2b6'
dr=put('source-derivation-r2.json',enc(derivation))
prior=(D/'prepare-candidate-full-seal-bindings-r2.py').read_text();assert h(prior.encode())=='917a9ae7960034db2e46fb5f1fde377e3c381dbc9fcb2460439a76f7e21ec320'
g=prior;gchanges=[]
for a,b in [
 ("D/'candidate-full-seal-r1.py'","D/'candidate-full-seal-r2.py'"),
 ('afbc390d7c812f12516a1f7a6e87aa8e29b19ce31aa9f79becf84d46854cc712',row['sha256']),
 ("D/'source-derivation.json'","D/'source-derivation-r2.json'"),
 ('fcc62ad29cc13d102124cfddbb32a4dd1c41b1907a7479b9f08c595eaf0408fd',dr['sha256']),
 ('actual-retained-schema-preflight.json','actual-retained-schema-preflight-r2.json'),
 ('candidate-full-seal-r1-payload.json','candidate-full-seal-r2-payload.json'),
 ('accepted-file-backed-ssh-f47b.py','accepted-file-backed-ssh-f47b-r2.py'),
 ("'original-reference-full-seal-r1.py','candidate-full-seal-r1.py'","'original-reference-full-seal-r1.py','candidate-full-seal-r2.py'"),
 ("'candidate-full-seal-r1-ssh.py'","'candidate-full-seal-r2-ssh.py'"),
 ("'strict-ssh-binding.diff'","'strict-ssh-binding-r2.diff'"),
 ("'custody-source-binding.json'","'custody-source-binding-r2.json'"),
 ("'file':'candidate-full-seal-r1.py'","'file':'candidate-full-seal-r2.py'"),
 ("'custodyDiskBytes':1536*1024**2,","'ownSourceReserveExplicitInAdmission':True,'custodyDiskBytes':1536*1024**2,"),
 ("'prepare-candidate-full-seal-bindings-r2.py','binding-preparation-failure-r1.json'","'prepare-candidate-full-seal-bindings-r2.py','prepare-candidate-full-seal-bindings-r3.py','prepare-candidate-full-seal-own-source-r2.py','source-derivation-r2.json','own-source-reserve-r1-to-r2.diff','binding-preparation-failure-r1.json'")]:
 count=g.count(a);assert count and b not in g,(a,count);g=g.replace(a,b);gchanges.append({'old':a,'new':b,'count':count})
ast.parse(g);back=g
for c in reversed(gchanges):assert back.count(c['new'])==c['count'];back=back.replace(c['new'],c['old'])
assert back==prior
gr=put('prepare-candidate-full-seal-bindings-r3.py',g.encode())
pr=put('own-source-accounting-successor.json',enc({'schema':'pinkha-candidate10-custody-own-source-reserve/1','sourceOnly':True,'macInvocations':0,'sealer':row,'derivation':dr,'delta':diff,'generator':gr,'generatorInverse':gchanges,'all28SealerFunctionsExact':True,'sealerFullInverseTo38c7':True,'historicalPublicLeaf':'c67f79877c5d5646ebe8e73266367b0f2311f266'}))
print(json.dumps({'sealer':row,'derivation':dr,'delta':diff,'generator':gr,'proof':pr,'macInvocations':0},sort_keys=True))
exec(compile(g,str(D/gr['file']),'exec'),{'__name__':'__main__','__file__':str(D/gr['file'])})
