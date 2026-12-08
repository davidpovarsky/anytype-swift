import pathlib,json,hashlib,ast,datetime,copy
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-original-callout-native10-preparation-r1'
T=D/'baseline/source-stage-template-r1'
W=D/'baseline/source-stage-bound-r1'
AUTHOR=D/'author-original-source-stage-r1.py'
source=AUTHOR.read_text();nodes=ast.parse(source).body
for node in nodes:
 if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in ['desc','dump','Derivative','functions']:
  exec(compile(ast.Module(body=[node],type_ignores=[]),str(AUTHOR),'exec'))
grant=D/'baseline/root-one-original-callout10-baseline-source-stage-grant-r1.json'
assert desc(grant)['bytes']==6515 and desc(grant)['sha256']=='0308c2070b6e8f9a444114a51ec448b1d65456c332f7eb4be796f89bf176a037'
g=json.loads(grant.read_bytes())
assert g['operatorAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and g['operatorRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed' and g['source']=='5a0dab7db1830ae961924e913ed2722567fbfe87'
assert g['oneOriginalSourceInvocation'] and not any(g[x] for x in ['futureNativeAuthority','candidateSourceStageAuthority','compilerAuthority','cacheMutationAuthority','physicalCleanupAuthority'])
assert [g['sourceDiskMiB'],g['sourceMemoryMiB']]==[64,256] and g['totalPDFSourceMiB']==[160,256] and g['originalDeadlinesSeconds']==[150,180,210]
assert g['sentinelDeadlineSeconds']==240
for key in ['sourceTemplate','sourceBody','launcherTemplate','sourceReview','mechanicalReview','currentRole','freshOriginalObservation','freshOriginalGCPClosure']:
 row=g[key];p=pathlib.Path(row['path']);b=p.read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
review=json.loads(pathlib.Path(g['mechanicalReview']['path']).read_bytes())
protected=[]
for row in review['fullReadFiles']:
 p=pathlib.Path(row['path']);z=desc(p);assert z==row,(p,z,row);protected.append(z)
protected+=[desc(grant),desc(D/'root-review-publication-r1/complete-original-root-review-public-readback-r1.json')]
W.mkdir(exist_ok=False)
a=Derivative(T/'source-full-package-freeze-r1.py')
a.replace('UNBOUND_ORIGINAL_CALLOUT10_BASELINE_SOURCE_STAGE_GRANT',desc(grant)['sha256'],1)
a.replace('UNBOUND_CALLOUT10_CONTROL_SOURCE_BRANCH','codex/chatgpt-wave15-next-callout-native10-20261208',1)
a.replace('ended Callout10 baseline future-only dispositionc137; physical originals retained','ended Study27 future-only dispositionc137; physical originals retained',1)
c=a.write(W/'source-full-package-freeze-r1.py')
assert functions(a.original)==functions(a.text) and len(functions(a.text))==8
body=Derivative(T/'source-full-package-freeze-r1-body.py');bc=body.write(W/'source-full-package-freeze-r1-body.py',parse=False)
assert not body.ops and body.text in a.text and bc['candidate']['sha256']=='dd276dc4cddc6144f46ead7c38bd2d6bb2c3964b26b694ae441eca3c1b2f872c'
launch=Derivative(T/'launch-source-full-package-freeze-r1.py')
launch.replace(str(T),str(W),1)
launch.replace(c['original']['sha256'],c['candidate']['sha256'],1)
lc=launch.write(W/'launch-source-full-package-freeze-r1.py')
assert functions(launch.original)==functions(launch.text) and len(functions(launch.text))==4
gp=W/grant.name
with gp.open('xb') as f:f.write(grant.read_bytes())
assert gp.read_bytes()==grant.read_bytes()
profile=json.loads((T/'source-stage-profile-r1.json').read_bytes())
profile.update(actualAuthority=desc(gp),sourceStage=c['candidate'],body=bc['candidate'],launcher=lc['candidate'],actualIsolatedBranch='codex/chatgpt-wave15-next-callout-native10-20261208',boundDescription='ended Study27 future-only dispositionc137; physical originals retained',actualSourceStageInvocations=0)
profile['parentRequiredAtFutureGrant']['freshActualRead']=g['freshOriginalObservation']
profile['fullRootReview']=g['sourceReview']
profile['rootSourceGrant']=desc(gp)
pr=dump(W/'source-stage-profile-r1.json',profile)
assert [desc(pathlib.Path(p['path'])) for p in protected]==protected
proof={'schema':'pinkha-original-callout10-baseline-source-stage-final-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':desc(gp),'originalAuthor':desc(AUTHOR),'authorHelpersReusedExactly':['desc','dump','Derivative','functions'],'source':'5a0dab7db1830ae961924e913ed2722567fbfe87','chains':[c,bc,lc],'functionGroups':[{'kind':'controller','count':8,'allCompleteBodiesByteExact':True},{'kind':'transport','count':4,'allCompleteBodiesByteExact':True}],'protectedOriginals':protected,'allProtectedOriginalsUnchanged':True,'profile':pr,'onlyChanges':'Exact granted allocationSHA and actual branch; c137 retired Study27 description; bound launcher namespace and strictly dependent source digest. Original materialization body is exact.','privateOriginalBodiesEmbedded':False,'sourceStageBudgetMiB':[64,256],'currentOwnTotalMiB':[160,256],'sourceStageInvocations':0,'Native':False,'candidateStageAuthorized':False}
out=dump(W/'whole-original-baseline-source-stage-binding-r1.json',proof)
print(json.dumps({'proof':out,'controller':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],'grant':desc(gp),'profile':pr,'functionsExact':[8,4],'protectedCount':len(protected)}))
