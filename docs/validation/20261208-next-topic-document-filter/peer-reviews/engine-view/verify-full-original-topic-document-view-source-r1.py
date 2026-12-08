import pathlib,json,hashlib,datetime,re,sys
c=json.loads(''.join(sys.argv[1:]))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a');E=B/'engine-topic-document-filter-view-source-peer-r1'
assert not E.exists()
assert c['freshScope']['newPeerNamespaceAbsent'] and not c['freshScope']['exactPeerProcessLines']
task=c['freshTask']['data'];assert task['gid']=='1221282218947635' and 'agent-30674a23edc04dc3b3771c6d255c64dd' in task['notes']
assert 'agent-30674a23edc04dc3b3771c6d255c64dd' in c['freshScope']['researchHB']['body']
def facts(raw):
 if isinstance(raw,str):raw=raw.encode()
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def put(path,value):
 raw=value if isinstance(value,bytes) else value.encode() if isinstance(value,str) else (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
 with path.open('xb') as f:f.write(raw)
 assert path.read_bytes()==raw
 return {'path':str(path),**facts(raw)}
for key in ('view','originalView','core','inverse'):
 assert c[key]['encoding']=='utf-8' and facts(c[key]['content'])['gitBlob']==c[key]['sha']
old=c['originalView']['content'];new=c['view']['content']
assert facts(new)['sha256']=='dae64c5088d40d86fa6bdf9a769ba06793851c9654e094aa2352d9b18a40d089'
assert facts(old)['sha256']=='48fce90e3c986efcd44b88d0afcd77127f88a1172ded95cd3ccce9200c6b52b6'
inverse=json.loads(c['inverse']['content']);view=next(x for x in inverse['files'] if x['repositoryPath'].endswith('View.swift'))
assert pathlib.Path(view['original']['path']).read_bytes()==old.encode()
assert pathlib.Path(view['candidate']['path']).read_bytes()==new.encode()
s=old;steps=[]
for op in view['operations']:
 assert facts(s)['sha256']==op['parentSHA256'] and s.count(op['before'])==1
 p=s.index(op['before']);s=s[:p]+op['after']+s[p+len(op['before']):]
 assert facts(s)['sha256']==op['childSHA256']
 steps.append({**op,'index':p})
assert s==new
for op in reversed(steps):
 assert s[op['index']:op['index']+len(op['after'])]==op['after']
 s=s[:op['index']]+op['before']+s[op['index']+len(op['after']):]
assert s==old and len(steps)==5
def section(s,name):
 starts=list(re.finditer(r'^    private func (\w+)\(',s,re.M))
 pos=next(i for i,x in enumerate(starts) if x.group(1)==name)
 end=starts[pos+1].start() if pos+1<len(starts) else len(s)
 value=s[starts[pos].start():end];assert len(value)>50
 return value
names=['sourceStatus','targetLabel','beginRead','retry','readQueuedSources','open','sourceTitle','coverageText','limitationText','errorRow']
same=[]
for name in names:
 before=section(old,name);after=section(new,name);assert before==after
 same.append({'name':name,**facts(before),'completeOriginalSectionIdentical':True})
trOld=next(x for x in old.splitlines(keepends=True) if 'private func tr(' in x)
trNew=next(x for x in new.splitlines(keepends=True) if 'private func tr(' in x)
assert trOld==trNew
retireOld=section(old,'retire');retireNew=section(new,'retire')
assert retireNew.replace('        documentQuery = ""\n        documentSourceID = nil\n','',1)==retireOld
bodyStart='    private var contextIsCurrent: Bool {'
assert old[old.index(bodyStart):old.index('    var body: some View')]==new[new.index(bodyStart):new.index('    var body: some View')]
assert re.findall(r'\bmodel\.\w+',old)==re.findall(r'\bmodel\.\w+',new)
filters=section(new,'documentFilters')
assert not re.search(r'\b(?:Task|model)\b',filters)
assert '.tag(UUID?.none)' in filters and '.tag(Optional(source.id))' in filters
assert 'ForEach(Array(review.input.sources.enumerated()), id: \\.element.id)' in filters
assert '.disabled(isOpening || load.hasPendingReads)' in filters
assert 'ForEach(Array(document.targets.enumerated()), id: \\.offset)' in new
assert 'Button { open(target, review: review) }' in new
assert new.count('review.filteredDocuments(matching: documentQuery,')==1
assert 'let visibleDocuments = review.filteredDocuments' in new and 'ForEach(visibleDocuments)' in new
assert re.findall(r'\.on(?:Change|Receive|Disappear)[\s\S]*?$',old) # source exists; unchanged tail next
tailStart='            .onChange(of: Data(model.groupFilter.utf8))'
tailEnd='    @ViewBuilder\n'
oldt=old[old.index(tailStart):old.index(tailEnd,old.index(tailStart))]
newt=new[new.index(tailStart):new.index(tailEnd,new.index(tailStart))]
assert oldt==newt
E.mkdir(mode=0o700)
private=put(E/'private-fresh-original-owner-intake-r1.json',{k:c[k] for k in ('freshTask','freshGit','freshScope')})
packet=put(E/'complete-independent-public-source-responses-r1.json',{k:c[k] for k in ('view','originalView','core','inverse')})
mechanical=put(E/'independent-full-view-mechanical-proof-r1.json',{
 'schema':'pinkha.engine.independent-full-topic-document-view-source-mechanical/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'candidate':facts(new),'original':facts(old),'fullPublicResponsePacket':packet,'publicBodies':4,'completePublicBodyBytes':sum(facts(c[k]['content'])['bytes'] for k in ('view','originalView','core','inverse')),
 'fixedCandidateRef':'eb10b88c5617cbd281c58ee28a93caf1ba35ca19','freshBranchRef':json.loads(c['freshGit']['content'])['object']['sha'],
 'fiveWholeForwardReverseSteps':steps,'allTenOriginalFunctionSectionsUnchanged':same,'oneLineTrUnchanged':facts(trOld),'fullContextValidationPropertyUnchanged':True,
 'allOriginalModelCallSitesUnchanged':True,'wholeOriginalInvalidationHandlersUnchanged':True,'retireChangeOnlyTwoLocalFilterResets':True,
 'localCapturePickerExactOptionalUUIDTags':True,'filterOnlyAffectsOuterDocumentsAndRetainsAllTargets':True,'Native':0,'AppTypecheck':'NOT_RUN','MountedUI':'NOT_RUN'})
review={**c['semantic'],'schema':'pinkha.engine.independent-full-topic-document-view-source-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewer':'agent-e5f3e537955564c35a8d9e0db3f7368b4','reviewerRun':'chat-3c33b21eeb3f4aae90058dc1f3074308',
 'originalOwner':'agent-30674a23edc04dc3b3771c6d255c64dd','task':'1221282218947635','product':'eb10b88c5617cbd281c58ee28a93caf1ba35ca19',
 'candidate':facts(new),'original':facts(old),'mechanical':mechanical,'priorCoreFixturePeerSHA256':'578d407382e1718f612d3f556b3f238191d3fe6322b3a6cb7ede38e9ca97890d',
 'Native':0,'Mac':0,'sourceEdits':0,'ownershipTransferred':False,
 'publication':'Safe review/mechanical/README may be published unchanged by original Research producer. Private fresh task/HB/ownership intake stays GCP-only.'}
review['reviewer']='agent-e5f3e53795564c35a8d9e0db3f7368b4'
final=put(E/'independent-full-topic-document-view-source-review-r1.json',review)
readme=put(E/'REVIEW.md','# Separate full TopicDocuments View review\n\nSource clear, pending original App typecheck and mounted UI acceptance.\n\nThe complete21,352-byte View at eb10b88c / dae64c50 was independently read. All five whole source inverses and ten complete original helper/action sections were verified. The filter is transient local presentation over the full accepted review: exact capture UUID, all original target links, complete coverage/failures and the original freshly authorized open path remain. Clear does not query or invalidate the provider. Retire additionally clears only the two local filters.\n\nThis separate View review extends the already published Core+fixture peer578d4073. It does not retroactively claim that earlier semantic slice covered the View. Core20, App compile/typecheck, mounted RTL, keyboard, dynamic type, VoiceOver, iPhone/iPad and measured performance remain NOT_RUN. No product edit, Mac action, Native execution or ownership transfer occurred.\n')
author=put(E/'verify-full-original-topic-document-view-source-r1.py',pathlib.Path(__file__).read_bytes())
print(json.dumps({'review':final,'mechanical':mechanical,'README':readme,'checker':author,'privateIntake':private,'fullPublicPacket':packet,'sourceOnly':True,'Native':0}))
