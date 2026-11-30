from pathlib import Path
import hashlib,json,base64,zlib,ast

HERE=Path('/workspace/scratch/ae335eba85e3/apple_release/apple-readiness-refresh-20261130-3')
OLD=Path('/workspace/scratch/ae335eba85e3/apple_release/apple-readiness-refresh-20261130-2/after-qualified/main')
BEFORE=HERE/'before';AFTER=HERE/'after/main'
BEFORE.mkdir(parents=True,exist_ok=True);AFTER.mkdir(parents=True,exist_ok=True)
OLD_CONTROL='/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-2'
NEW_CONTROL='/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-3'
OLD_OUTPUT='/Users/m1/builds/pinkha-apple-main-readonly-20261130-2'
NEW_OUTPUT='/Users/m1/builds/pinkha-apple-main-readonly-20261130-3'

def ident(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def encoded(value):return (json.dumps(value,indent=2)+'\n').encode()
def ref(path,raw):return {'path':path,**{k:v for k,v in ident(raw).items() if k!='git'}}

pairs=[]
def save_pair(name,before,after,operations):
 (BEFORE/name).write_bytes(before);(AFTER/name).write_bytes(after)
 forward=before
 for op in operations:
  a,b=op['before'].encode(),op['after'].encode();assert forward.count(a)==op.get('count',1)
  forward=forward.replace(a,b)
 assert forward==after
 reverse=after
 for op in reversed(operations):
  a,b=op['before'].encode(),op['after'].encode();assert reverse.count(b)==op.get('count',1)
  reverse=reverse.replace(b,a)
 assert reverse==before
 pairs.append({'path':name,'before':ident(before),'after':ident(after),'operations':operations,'wholeForwardInverse':True})

old=(OLD/'collect_apple_observations.py').read_bytes()
needle=b'20261130-2';assert old.count(needle)==4
new=old.replace(needle,b'20261130-3')
save_pair('collect_apple_observations.py',old,new,[{'before':'20261130-2','after':'20261130-3','count':4}])
collector=ref(NEW_CONTROL+'/main/collect_apple_observations.py',new)
for name in ['custody.py','combined_heart_semantics_owned_outcomes.py','apple-readonly-controller79770.py']:
 raw=(OLD/name).read_bytes();(AFTER/name).write_bytes(raw)
 pairs.append({'path':name,'before':ident(raw),'after':ident(raw),'operations':[],'wholeUnchanged':True})

old_grant=(OLD/'apple-get.root-window.json').read_bytes()
grant=old_grant.replace(OLD_OUTPUT.encode(),NEW_OUTPUT.encode()).replace(ident(old)['sha256'].encode(),collector['sha256'].encode())
save_pair('apple-get.root-window.json',old_grant,grant,[{'before':OLD_OUTPUT,'after':NEW_OUTPUT},{'before':ident(old)['sha256'],'after':collector['sha256']}])
new_grant=ref(NEW_CONTROL+'/main/apple-get.root-window.json',grant)
old_plan=(OLD/'apple-get.authorized.json').read_bytes()
operations=[{'before':OLD_CONTROL,'after':NEW_CONTROL,'count':2},{'before':OLD_OUTPUT,'after':NEW_OUTPUT},{'before':ident(old)['sha256'],'after':collector['sha256']},{'before':ident(old_grant)['sha256'],'after':new_grant['sha256']}]
plan=old_plan
for op in operations:plan=plan.replace(op['before'].encode(),op['after'].encode())
save_pair('apple-get.authorized.json',old_plan,plan,operations)
assert json.loads(plan)['controller']==collector
assert json.loads(plan)['rootWindow']==new_grant

rows=[];bodies={}
for file in sorted(AFTER.iterdir()):
 raw=file.read_bytes();identity=ident(raw)
 rows.append({'relativePath':'main/'+file.name,'path':NEW_CONTROL+'/main/'+file.name,'bytes':len(raw),'sha256':identity['sha256'],'git':identity['git']})
 bodies[identity['sha256']]=raw.decode()
index={'schema':'pinkha-apple-readonly-source-stage-index-v1','controlRoot':NEW_CONTROL,'files':rows,'totalBytes':sum(x['bytes'] for x in rows),'requiredAdmissionBytes':2282749952,'liveFloorBytes':2147483648,'ownedCapBytes':1048576,'sourceOldRoot':OLD_CONTROL}
envelope=json.dumps({'index':index,'bodies':bodies},sort_keys=True,separators=(',',':')).encode()
payload=base64.b64encode(zlib.compress(envelope,9)).decode()
stage_before=(HERE/'stage_exact_apple_source.before.py').read_text()
stage_after=stage_before
stage_ops=[]
def stage_replace(a,b):
 global stage_after
 assert stage_after.count(a)==1,a[:90]
 stage_after=stage_after.replace(a,b,1);stage_ops.append({'before':a,'after':b})
lines=stage_before.splitlines()
payload_line=next(x for x in lines if x.startswith('PAYLOAD='))
stage_replace(payload_line,'PAYLOAD='+repr(payload))
stage_replace('EXPECTED_BYTES=196843','EXPECTED_BYTES='+str(len(envelope)))
stage_replace('EXPECTED_SHA="20ed23b32d653079fb88fe21b76805014def2c499d00167a72a9faf8c6c3454b"','EXPECTED_SHA='+repr(hashlib.sha256(envelope).hexdigest()))
stage_replace("BASE=Path('"+OLD_CONTROL+"')","BASE=Path('"+NEW_CONTROL+"')")
stage_replace("len(idx['files'])==19","len(idx['files'])==6")
stage_replace("for name in ('main','extensions','identities'):","for name in ('main',):")
stage_replace("q=Path('/Users/m1/builds/pinkha-apple-'+name+'-readonly-20261130-2')","q=Path('/Users/m1/builds/pinkha-apple-'+name+'-readonly-20261130-3')")
stage_replace("for role in ('main','extensions','identities'):","for role in ('main',):")
stage_replace("(BASE,BASE/'main',BASE/'extensions',BASE/'identities')","(BASE,BASE/'main')")
back=stage_after
for op in reversed(stage_ops):assert back.count(op['after'])==1;back=back.replace(op['after'],op['before'],1)
assert back==stage_before
(HERE/'stage_exact_apple_source.py').write_text(stage_after)
(HERE/'source-index.json').write_bytes(encoded(index))
(HERE/'whole-inverse.json').write_bytes(encoded({'schema':'pinkha-apple-readonly-main-namespace-only-inverse-v1','status':'SOURCE_ONLY_NOT_RUN','pairs':pairs,'stage':{'before':ident(stage_before.encode()),'after':ident(stage_after.encode()),'operations':stage_ops,'wholeForwardInverse':True},'stageScope':'Only the six existing main-role sources are staged; no extensions or identities invocation. Original zero-child staging, 45s deadline, 2GiB live, 2282749952 fresh and 1MiB cap unchanged.'}))
recipe={'schema':'pinkha-original-apple-readonly-main-refresh3-recipe-v1','status':'PREPARED_NOT_RUN','controlRoot':NEW_CONTROL,'outputRoot':NEW_OUTPUT,'originalGET':ident((AFTER/'apple-readonly-controller79770.py').read_bytes()),'originalOwner':ident((AFTER/'combined_heart_semantics_owned_outcomes.py').read_bytes()),'collector':collector,'grant':new_grant,'plan':ref(NEW_CONTROL+'/main/apple-get.authorized.json',plan),'stage':ident(stage_after.encode()),'argv':['/opt/homebrew/bin/python3.12','-B',collector['path'],'--plan',NEW_CONTROL+'/main/apple-get.authorized.json','--plan-sha256',ident(plan)['sha256']],'commandSeconds':300,'outerSeconds':360,'apiScope':'unchanged original 79770, exact ASC6839398256/KTRM7V4TCD/9RF3H8H69R plus original bounded collections','portalRequestCapability':False,'portalRequestStatus':'UNKNOWN','noCandidateExecution':True,'newHelpers':0,'namespacesOnly':True}
(HERE/'execution-recipe.json').write_bytes(encoded(recipe))
print(json.dumps({'controller':collector,'stage':ident(stage_after.encode()),'sourceBytes':index['totalBytes'],'stageOps':len(stage_ops),'unchangedAPI':recipe['originalGET'],'unchangedOwner':recipe['originalOwner'],'plan':recipe['plan']}))
