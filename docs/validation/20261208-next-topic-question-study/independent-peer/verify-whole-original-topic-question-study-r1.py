#!/usr/bin/python3
"""Independent full-source review only. Does not execute Swift, fixtures or Mac work."""
import base64, datetime, hashlib, json, pathlib, re, stat

B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'topic-question-study-preclaim-r1/source-r1'
E=B/'pdf-topic-question-study-source-peer-r1'
SEEN={}
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def identity(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
def read(p):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode),str(p)
 b=p.read_bytes();z=p.lstat();assert identity(a)==identity(z) and len(b)==a.st_size,str(p)
 key=str(p);row={'path':key,'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
 if key in SEEN: assert SEEN[key][0]==row and SEEN[key][1]==identity(z),key
 else: SEEN[key]=(row,identity(z))
 return b
def js(p): return json.loads(read(p))
def check(d):
 b=read(d['path'])
 assert len(b)==d['bytes'] and sha(b)==d['sha256'],d
 if 'gitBlob' in d: assert blob(b)==d['gitBlob'],d
 return b
def positions(s,needle):
 assert needle
 return [m.start() for m in re.finditer(re.escape(needle),s)]
def replace_at(s,positions_,old,new):
 for p in reversed(positions_):
  assert s[p:p+len(old)]==old,(p,old[:80])
  s=s[:p]+new+s[p+len(old):]
 return s
entry=js(S/'docs/source-review-entry-r1.json')
assert sha(read(S/'docs/source-review-entry-r1.json'))=='3708e8f33502f0a33d9ac46db320295cb58f5f99705bbb43f691b28ec64ac82e'
inverse=js(entry['wholeInverse']['path'])
check(entry['wholeInverse'])
for k in ['conservation','normalJoinProof','validationNeeds','safeOwnership','sourcePlan','sourceFreeze','fixtureMatrix','ownHistoricalAuthorDiagnostic']:
 check(entry[k])
assert entry['fixedProductCommit']=='8f9a623294a98d8f1779e1c0ba721e0eebd84651'
chains=[]
for f in inverse['files']:
 c=check(f['candidate'])
 if f['baseline'].get('exists') is False:
  op,=f['operations'];assert op['kind']=='add-file' and op['oldFullBody'] is None
  assert op['newFullBody'].encode()==c
  chains.append({'repositoryPath':f['repositoryPath'],'operationCount':1,'kind':'new-full-original-fixture','fullBodyExact':True,'methods':f['methodNames']})
  continue
 a=check(f['baseline']);s=a.decode();steps=[]
 for n,op in enumerate(f['operations']):
  old,new=op['old'],op['new'];assert positions(s,old)==op['beforeOffsets']
  assert len(op['beforeOffsets'])==op['occurrences']
  expected_after=[p+i*(len(new)-len(old)) for i,p in enumerate(op['beforeOffsets'])]
  assert expected_after==op['afterOffsets']
  before=s;s=replace_at(s,op['beforeOffsets'],old,new)
  assert replace_at(s,op['afterOffsets'],new,old)==before
  steps.append({'index':n,'oldSHA256':sha(old.encode()),'newSHA256':sha(new.encode()),
   'beforeSHA256':sha(before.encode()),'afterSHA256':sha(s.encode()),
   'beforeOffsets':op['beforeOffsets'],'afterOffsets':op['afterOffsets'],'occurrences':op['occurrences'],'singleStepInverseExact':True})
 assert s.encode()==c
 for op in reversed(f['operations']): s=replace_at(s,op['afterOffsets'],op['new'],op['old'])
 assert s.encode()==a
 chains.append({'repositoryPath':f['repositoryPath'],'operationCount':len(f['operations']),'forwardFullBytesEqual':True,'reverseFullBytesEqual':True,'steps':steps,'baseline':f['baseline'],'candidate':f['candidate']})
assert [x['operationCount'] for x in chains]==[2,13,1]
protected=[]
methods=[]
for d in entry['completeOriginalContractsAndFixtures']:
 b=check(d);names=re.findall(r'^\s*func\s+(test[A-Za-z0-9_]+)\s*\(',b.decode(),re.M)
 assert names==d['methods'],d['path']
 row=dict(d,fullOriginalBytesExact=True,methodCount=len(names));protected.append(row)
 if names: methods.append({'path':d['repositoryPath'],'class':pathlib.Path(d['repositoryPath']).stem,'methods':names,'bytes':len(b),'sha256':sha(b),'new':False})
assert len(protected)==23 and sum(x['bytes'] for x in protected)==499306
new=entry['sourceFiles'][2];newbody=check(new).decode()
newnames=re.findall(r'^\s*func\s+(test[A-Za-z0-9_]+)\s*\(',newbody,re.M)
assert len(newnames)==10 and newnames==inverse['files'][2]['methodNames'] and len(set(newnames))==10
assert 'XCTSkip' not in newbody and '@testable import PinkhaKit' in newbody and 'import TorahInspectorCore' in newbody
methods.append({'path':new['repositoryPath'],'class':pathlib.Path(new['repositoryPath']).stem,'methods':newnames,'bytes':new['bytes'],'sha256':new['sha256'],'new':True})
assert len(methods)==12 and sum(len(x['methods']) for x in methods)==112
assert sum(len(x['methods']) for x in methods if not x['new'])==102
assert sum(len(x['methods']) for x in methods if pathlib.Path(x['path']).name in ['PinkhaResearchTopicQuestionsTests.swift','PinkhaResearchTopicQuestionFilteringTests.swift','PinkhaResearchTopicQuestionStudyTests.swift'])==30
assert len({(x['class'],m) for x in methods for m in x['methods']})==112
needs=js(entry['validationNeeds']['path'])
assert needs['combinedMethodCount']==112 and needs['fixtureFileCount']==12 and needs['priorSourceQuestionStudyCount']==82
assert {x['repositoryPath'] for x in needs['originalFixtureFiles']}=={x['path'] for x in methods if not x['new']}
for d in needs['originalFixtureFiles']+[needs['newFixture']]: check(d)
core0=check(entry['originalExistingFiles'][0]['baseline']).decode()
core1=check(entry['originalExistingFiles'][0]['candidate']).decode()
view0=check(entry['originalExistingFiles'][1]['baseline']).decode()
view1=check(entry['originalExistingFiles'][1]['candidate']).decode()
suffix='public struct PinkhaResearchTopicQuestionsState'
assert core0[core0.index(suffix):]==core1[core1.index(suffix):]
sections=[{'section':'complete unchanged original Topic state suffix','bytes':len(core0[core0.index(suffix):].encode()),'sha256':sha(core0[core0.index(suffix):].encode()),'equal':True}]
def section(text,name):
 match=re.search(r'^    private (?:func|var) '+re.escape(name)+r'(?:\b|(?=\())',text,re.M)
 assert match,name
 end=text.index('\n    }',match.start())+len('\n    }')
 return text[match.start():end]
for name in ['activeQuestions','coverage','sourceLabel','scopeLabel','readQuestions','resetFilters','finishWork']:
 a,b=section(view0,name),section(view1,name);assert a==b,name
 sections.append({'section':'original View '+name,'bytes':len(a.encode()),'sha256':sha(a.encode()),'equal':True,'sliceConvention':'declaration through closing brace; no terminal LF'})
source_view=next(x for x in protected if x['repositoryPath'].endswith('/PinkhaResearchSourceQuestionsView.swift'))
sv=check(source_view).decode()
for name in ['questionStudyDidDismiss','questionEditorDidDismiss']:
 a,b=section(sv,name),section(view1,name);assert a==b,name
 sections.append({'section':'accepted SourceQuestions callback '+name,'bytes':len(a.encode()),'sha256':sha(a.encode()),'equal':True,'sliceConvention':'declaration through closing brace; no terminal LF'})
# These are source locations, not a simulated execution or relaxed admission.
assert view1.index('let current = try await model.topicQuestions(for: action.input)') < view1.index('let study = try current.study(for: selection)') < view1.index('guard try state.completeAction(action, fresh: current) != nil') < view1.index('questionStudy = PinkhaResearchQuestionStudySession(model: model, state: study)')
assert core1.count('try Task.checkCancellation()')>=core0.count('try Task.checkCancellation()')+3
git=js(E/'independent-fixed-git-source-readback-r1.json')
pub=js(E/'independent-complete-publication-and-lineage-r1.json')
decoded=[]
for row in git['rows']+pub['rows']:
 response=row.get('response') or {'path':row['responsePath'],'bytes':row['responseBytes'],'sha256':row['responseSHA256']}
 rb=check(response);obj=json.loads(rb);assert obj['encoding']=='base64'
 b=base64.b64decode(obj['content'])
 assert b==read(row['path']) and len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==obj['sha']==row['gitBlob']
 decoded.append({'repositoryPath':row['repositoryPath'],'fixedRef':row['fixedRef'],'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b),'response':response,'fullByteEquality':True})
assert len(decoded)==46 and sum(x['bytes'] for x in decoded)==864864
meta={x['name']:js(x['path']) for x in pub['metadataResponses']}
assert [x['sha'] for x in meta['product-commit']['parents']]==[entry['normalJoin']]
assert [x['sha'] for x in meta['normal-join-commit']['parents']]==entry['joinParents']
pc=meta['product-compare'];assert pc['ahead_by']==1 and pc['behind_by']==0
assert {x['filename'] for x in pc['files']}=={x['repositoryPath'] for x in entry['sourceFiles']}
assert [x['filename'] for x in pc['files'] if x['status']=='added']==[new['repositoryPath']]
one={x['filename'] for x in meta['join-first-compare']['files']};two={x['filename'] for x in meta['join-second-compare']['files']}
assert len(one)==15 and len(two)==73 and one.isdisjoint(two)
for x in pc['files']:
 d=next(d for d in entry['sourceFiles'] if d['repositoryPath']==x['filename']);assert x['sha']==d['gitBlob']
assert [x['sha'] for x in meta['docs-commit']['parents']]==[entry['fixedProductCommit']]
assert [x['sha'] for x in meta['leaf-commit']['parents']]==[pub['fixedPublication']]
root=B/'root-source-question-study-original-peer-r1/root-original-source-question-study-source-review-r1.json'
r=read(root);assert len(r)==8586 and sha(r)=='25b62e8e6e0c765456beff5cdb09261699dd267bfc78a41cb54d3f1f190d7e7a'
prior=json.loads(r);assert prior['status']=='SOURCE_CLEAR_PENDING_ORIGINAL_NATIVE82_AND_MOUNTED_PRODUCT_ACCEPTANCE'
# This completed predecessor peer is consumed unchanged. Its checker is not rerun.
for p,(record,ident) in list(SEEN.items()):
 fresh=pathlib.Path(p).read_bytes();assert sha(fresh)==record['sha256'] and len(fresh)==record['bytes'] and identity(pathlib.Path(p).lstat())==ident,p
proof={'version':'independent-topic-question-study-whole-source-mechanical-r1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOwner':'agent-30674a23edc04dc3b3771c6d255c64dd','reviewer':'agent-8af61d3d52e94198b2d2a0e250635bbb',
 'productCommit':entry['fixedProductCommit'],'normalJoin':entry['normalJoin'],'fixedDocs':pub['fixedPublication'],'fixedLeaf':pub['leaf'],
 'wholeInverseChains':chains,'existingOperations':[2,13],'newFullFileOperations':1,
 'allOriginalStateAndSections':sections,'protectedOriginals':protected,'fixtureInventory':methods,
 'counts':{'originalFiles':23,'originalBytes':499306,'oldMethods':102,'newMethods':10,'totalFocusedMethods':112,'fixtureFiles':12,'immediateTopicMethods':30},
 'independentFullGitBodies':decoded,'gitBodyCount':len(decoded),'gitBodyBytes':sum(x['bytes'] for x in decoded),
 'normalLineage':{'exactTwoParentJoin':True,'parentComparisons':[15,73],'disjoint':True,'exactThreeProductChanges':True,'normalDocsAndLeaf':True},
 'priorSourceQuestionStudyPeer':{'path':str(root),'bytes':len(r),'sha256':sha(r),'consumedUnchanged':True,'checkerRerun':False},
 'fullStableInputCount':len(SEEN),'fullStableInputBytes':sum(x[0]['bytes'] for x in SEEN.values()),
 'fullStableInputs':[v[0] for v in SEEN.values()],
 'swiftOrFixtureExecution':False,'MacOrNativeActions':0,'productMutation':False,'status':'PASS_SOURCE_MECHANICAL_ONLY'}
out=E/'whole-original-topic-question-study-source-review-r1.json'
assert not out.exists()
b=(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode()
out.write_bytes(b)
print(json.dumps({'path':str(out),'bytes':len(b),'sha256':sha(b),'inputCount':len(SEEN),'inputBytes':proof['fullStableInputBytes'],'gitBodies':len(decoded),'gitBytes':proof['gitBodyBytes'],'existingOps':[2,13],'newMethods':10,'focusedMethods':112,'status':proof['status']}))
