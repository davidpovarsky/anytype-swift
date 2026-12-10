from pathlib import Path
import json,re,hashlib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'research-original-document-section-contents-r1'
P=B/'research-project-rescan-r29/section-contents-preclaim-r1'
def desc(p,repo=None):
 b=p.read_bytes()
 return {'path':str(p),'repositoryPath':repo,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
         'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def methods(s):
 out={};counts={}
 for m in re.finditer(r'(?m)^    (?:(?:private|fileprivate|public|internal|static|class|mutating|nonisolated)\s+)*func\s+([A-Za-z_0-9]+)\s*\(',s):
  name=m.group(1);counts[name]=counts.get(name,0)+1;key=name+'#'+str(counts[name])
  line_end=s.find('\n',m.start());line=s[m.start():line_end]
  if '{' in line and line.rstrip().endswith('}'):end=line_end+1
  else:
   closing=re.search(r'(?m)^    }[ \t]*$',s[m.end():]);assert closing,name
   end=m.end()+closing.end()
   if end<len(s) and s[end]=='\n':end+=1
  out[key]=s[m.start():end]
 return out
binding=json.loads((P/'COMPLETE_ORIGINAL_INPUT_BINDINGS_R1.json').read_text())
inputs=[]
for row in binding['completeInputs']:
 p=D/'baseline'/row['repositoryPath'];v=desc(p,row['repositoryPath'])
 assert v['sha256']==row['sha256'] and v['bytes']==row['bytes'] and v['gitBlob']==row['gitBlob'],row
 assert p.read_bytes()==Path(row['path']).read_bytes()
 inputs.append(v)
sidebar='Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift'
before=(D/'baseline'/sidebar).read_text();after=(D/'source'/sidebar).read_text()
inverse=json.loads((D/'docs/COMPLETE_ORIGINAL_SIDEBAR_WHOLE_INVERSE_R1.json').read_text())
s=before
for op in inverse['operations']:
 assert s.count(op['before'])==1,op['label']
 s=s.replace(op['before'],op['after'])
assert s==after
for op in reversed(inverse['operations']):
 assert s.count(op['after'])==1,op['label']
 s=s.replace(op['after'],op['before'])
assert s==before
old=methods(before);new=methods(after)
assert set(old)<=set(new)
changed=[key for key,value in old.items() if new[key]!=value]
assert set(changed)=={'invalidate#1','rebuild#1'},changed
protected=['navigate','setTaskCompletion','prepareAttachmentPreview','prepareLinkedDocument',
           'beginLinkOccurrencesReview','performLinkOccurrenceAction','currentLinkOccurrences',
           'rememberFacetScrollAnchor','setNativeChapter','prepareSourceLocation',
           'loadSourceLocations','prepareDocumentAssociation','prepareBacklinks']
for name in protected:
 assert name+'#1' in old and old[name+'#1']==new[name+'#1'],name
refresh=after.index('            rebuildSectionContents(outline: updated)')
early=after.index('            guard updated != outline || !sameOutlineBytes else { return }')
assert refresh<early
assert 'let input = sectionContentsInput ?? (try? makeSectionContentsInput(outline: outline))' in after
assert 'headingByBlockID' not in new['makeSectionContentsInput#1']
assert 'retireSectionContents()\n        beginLinkOccurrencesReview()' in new['beginFullDocumentLinkOccurrencesReview#1']
for phrase in ['model.setDisplayedTaskCompletion(item','model.prepareDisplayedAttachment(item',
               'model.prepareDisplayedLink(item','model.navigateDisplayedContent(item.id',
               'sectionContentsControls','model.reviewSectionContents(on: row.id',
               'let displayed = model.displayedTasks','let displayed = model.displayedAttachments',
               'let displayed = model.displayedLinks']:
 assert phrase in after,phrase
paths=[sidebar,'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentSectionContents.swift',
       'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentSectionContentsTests.swift',
       'AnytypeTests/Pinkha/Authoring/PinkhaDocumentSectionContentsTests.swift']
products=[desc(D/'source'/p,p) for p in paths]
fixture=[]
for p in paths[2:]:
 text=(D/'source'/p).read_text();mt=methods(text);tests={k:v for k,v in mt.items() if k.startswith('test')}
 assert len(tests)==(18 if p.startswith('Modules/') else 22)
 fixture.append({'path':p,'classNames':re.findall(r'(?:final )?class (\w+Tests): XCTestCase',text),
                 'methodCount':len(tests),'methods':[{'name':key.split('#')[0],
                    'bytes':len(value.encode()),'sha256':hashlib.sha256(value.encode()).hexdigest()} for key,value in tests.items()],
                 'XCTAssert':len(re.findall(r'\bXCTAssert\w*\(',text)),
                 'XCTUnwrap':len(re.findall(r'\bXCTUnwrap\(',text)),'XCTFail':len(re.findall(r'\bXCTFail\(',text)),
                 'execution':'NOT_RUN'})
oldfixture=[]
for p,n in [('Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentOutlineFocusTests.swift',13),
            ('AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineFocusTests.swift',11)]:
 value=(D/'baseline'/p).read_text();mt={k:v for k,v in methods(value).items() if k.startswith('test')}
 assert len(mt)==n,(p,len(mt))
 assert not (D/'source'/p).exists()
 oldfixture.append({'path':p,'methods':n,'fullBody':desc(D/'baseline'/p,p),
                    'methodDescriptors':[{'name':k.split('#')[0],'sha256':hashlib.sha256(v.encode()).hexdigest()} for k,v in mt.items()]})
configs=[]
for row in binding['canonicalTargetConfigurations']:
 p=Path(row['path']);v=desc(p,row['repositoryPath'])
 assert all(v[k]==row[k] for k in ['bytes','sha256','gitBlob'])
 target=D/'private/config'/row['repositoryPath'];target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():assert target.read_bytes()==p.read_bytes()
 else:target.write_bytes(p.read_bytes())
 configs.append(v)
package=(D/'private/config/Modules/PinkhaKit/Package.swift').read_text()
pbx=(D/'private/config/Anytype.xcodeproj/project.pbxproj').read_text()
plan=(D/'private/config/AnytypeTests/AnytypeTests.xctestplan').read_text()
scheme=(D/'private/config/Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme').read_text()
assert 'PinkhaKitTests' in package and '03C5C53F22DFD90C00DD91DE' in pbx and '3D0DC0E1' in pbx
assert any(row['target']['identifier']=='03C5C53F22DFD90C00DD91DE' and row['target']['name']=='AnytypeTests' for row in json.loads(plan)['testTargets'])
assert 'container:AnytypeTests/AnytypeTests.xctestplan' in scheme and 'buildConfiguration = "Debug"' in scheme
assert 'PinkhaDocumentSectionContentsTests.swift' not in pbx
proof={'schema':'complete-original-section-contents-source-mechanics-r1',
 'base':'506f70aaa01c3d9d1e3ecc47716e3227480d7d26','baseTree':'cd0647c6ad20c44ad4f20bc08320091a9d5c8d49',
 'products':products,'productBytes':sum(x['bytes'] for x in products),'wholeInputs':inputs,
 'protectedOriginalBodies':len(inputs)-1,'wholeInverseOperations':len(inverse['operations']),'wholeInverseExact':True,
 'oldSidebarFunctionCount':len(old),'unchangedSidebarFunctionCount':len(old)-len(changed),
 'changedOriginalFunctions':changed,'newFunctions':sorted(set(new)-set(old)),
 'originalFunctions':[{'name':k,'bytes':len(v.encode()),'sha256':hashlib.sha256(v.encode()).hexdigest(),
                       'unchanged':v==new[k]} for k,v in old.items()],
 'explicitProtectedActionMethods':protected,'membershipRefreshBeforeUnchangedOutlineReturn':True,
 'fixtureInventory':fixture,'preservedOriginalFixtures':oldfixture,'canonicalConfigurations':configs,
 'targetMapping':{'Core':'PinkhaKitTests','App':'AnytypeTests','AppTarget':'03C5C53F22DFD90C00DD91DE',
 'synchronizedAppGroup':'3D0DC0E1','newFixtureAbsentFromOriginalExclusions':True,
 'configurationBinding':'Retained complete original configurations from preclaim; immutable additive Git tree readback will confirm no configuration leaf change.'},
 'runtime':{k:'NOT_RUN' for k in ['Swift','Core18','App22','native','mountedSwiftUI','keyboard','VoiceOver','RTL','device']},
 'limits':['Source analysis only; no compiler, runtime or performance measurement.',
 'No native Context is fabricated; App failure fixtures deliberately throw at the existing original context factory.',
 'The scope describes a logical outline interval, not native parentage or write authority.']}
p=D/'docs/COMPLETE_ORIGINAL_SECTION_CONTENTS_SOURCE_MECHANICAL_PROOF_R1.json'
assert not p.exists();p.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'SOURCE_MECHANICS_PASS','proofBytes':p.stat().st_size,'proofSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),
'productBytes':proof['productBytes'],'products':products,'oldFunctionCount':len(old),'newCoreMethods':18,'newAppMethods':22,
'assertions':[{k:x[k] for k in ['path','XCTAssert','XCTUnwrap','XCTFail']} for x in fixture]}))
