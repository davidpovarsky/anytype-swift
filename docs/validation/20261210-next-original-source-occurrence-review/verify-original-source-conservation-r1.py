from pathlib import Path
import hashlib, json, re, datetime, sys
D=Path(__file__).resolve().parents[1]
C=D.parent/'research-project-rescan-r28/source-occurrence-review-preclaim-r1/preimages'
BASE='e191920acb2fc1569f5099dc9fa0e5a536a66f7b'
VIEW='Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentAssociationsView.swift'
CORE='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentSourceOccurrenceReview.swift'
TESTS=['Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift',
       'AnytypeTests/Pinkha/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift']
OLD='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Navigation/PinkhaDocumentSourceLocationsTests.swift'
PROTECTED={
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentSourceLocations.swift':'9bb547036e0ae7e50c712c1450924fa78d2f05f22a8f21cc4a17294a83c63546',
'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeSourceLocations.swift':'d75f3ae78aa9e6d457d0854ab8890fb0e4cfdd654159b864c7c16d4cba4ad5de',
OLD:'f52c1220a05248a755491f0241088b1fce7f53550652b76b943bab767180b31b',
'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift':'e9766f72de38d390e1a2f648610c89447313fcc7caf6cbb0ba047aa6287aeacc',
'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringNativeHost.swift':'bc2cf2de1ef1253cadeadce1e66ac1ac0fb1b5c887baee8c59301de201f59470',
'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeBlockNavigation.swift':'2b36b31e0a622b3146d619d622ecdc07c22639796fb1fd44582e5d393745a9c9',
'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeDocumentAssociation.swift':'91e6df27a8cdc584f74d8578b7171fcb94de5d5a11fb5e1793ed4a52c3573205',
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaSidebarAssociationSelection.swift':'ade6ae4fc57e81dbae83bcff799700e35ec34e90fb24a843714faa0c3811dc29'}
def descriptor(path, rel=None):
    b=path.read_bytes()
    return {'path':rel or str(path),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write(name, obj):
    p=D/'docs'/name
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    return descriptor(p)
def functions(text):
    # Lexical body bounds, not a Swift parser or compiler.
    result=[]
    for m in re.finditer(r'\bfunc\s+(\w+)\s*\(',text):
        start=m.start(); opening=text.find('{',m.end())
        assert opening>=0
        level=0; i=opening; string=False; escaped=False; line=False; comment=0
        while i<len(text):
            ch=text[i]; pair=text[i:i+2]
            if line:
                if ch=='\n': line=False
            elif comment:
                if pair=='/*': comment+=1;i+=1
                elif pair=='*/': comment-=1;i+=1
            elif string:
                if escaped: escaped=False
                elif ch=='\\': escaped=True
                elif ch=='"': string=False
            elif pair=='//': line=True;i+=1
            elif pair=='/*': comment=1;i+=1
            elif ch=='"': string=True
            elif ch=='{': level+=1
            elif ch=='}':
                level-=1
                if level==0: break
            i+=1
        assert level==0, m.group(1)
        body=text[start:i+1].encode()
        result.append({'name':m.group(1),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),
                       'body':body.decode()})
    return result

source={p:descriptor(D/'source'/p,p) for p in [VIEW,CORE]+TESTS}
assert set(p.relative_to(D/'source').as_posix() for p in (D/'source').rglob('*.swift'))==set(source)
protected=[]
for p,h in PROTECTED.items():
    d=descriptor(C/p,p); assert d['sha256']==h,(p,d)
    assert not (D/'source'/p).exists()
    protected.append(d)
before=(C/VIEW).read_text()
assert hashlib.sha256(before.encode()).hexdigest()=='51cd414dce1ee4e4d58cec805f17174bf5845316471de5b63b6680465fa819b3'
after=(D/'source'/VIEW).read_text()
ops=json.loads((D/'private/EXACT_VIEW_EDITS_R1.json').read_text())
appended=(D/'private/APP_PRESENTATION_APPEND_R1.swift').read_text()
value=before
for op in ops:
    assert value.count(op['before'])==1
    value=value.replace(op['before'],op['after'],1)
assert value+appended==after
reverse=after[:-len(appended)]
assert after.endswith(appended)
for op in reversed(ops):
    assert reverse.count(op['after'])==1
    reverse=reverse.replace(op['after'],op['before'],1)
assert reverse==before
original_functions=functions(before)
new_functions=functions(after)
preserved=[]
for old in original_functions:
    if old['name'] in ['locationID','unavailableMessage','title','icon','text']:
        matching=[f for f in new_functions if f['name']==old['name'] and f['body']==old['body']]
        assert matching,old['name'];preserved.append({k:v for k,v in old.items() if k!='body'})
property_start=before.index('                    if all.isEmpty {')
property_end=before.index('                    Divider().padding(.top, 12)')
property_body=before[property_start:property_end]
assert property_body in after
assert after.count('open(item)')==before.count('open(item)')==1
assert after.count('revealLocation(id)')==1 and 'revealLocation(row.id)' not in after
assert 'private func occurrenceControls' in after and 'PinkhaDocumentSourceOccurrencePresentation' in after
fixture_inventory=[]
for path,expected,target in zip(TESTS,[20,22],['PinkhaKitTests','AnytypeTests']):
    text=(D/'source'/path).read_text()
    all_functions=functions(text)
    methods=[f for f in all_functions if f['name'].startswith('test')]
    assert len(methods)==expected and len({f['name'] for f in methods})==expected
    for m in methods: assert 'XCTAssert' in m['body'],m['name']
    fixture_inventory.append({'path':path,'target':target,'class':'PinkhaDocumentSourceOccurrenceReviewTests',
        'methods':[{k:v for k,v in m.items() if k!='body'} for m in methods],
        'XCTAssert':len(re.findall(r'\bXCTAssert\w*\s*\(',text)),
        'XCTUnwrap':len(re.findall(r'\bXCTUnwrap\s*\(',text)),
        'XCTFail':len(re.findall(r'\bXCTFail\s*\(',text)),'runtime':'NOT_RUN'})
old_methods=[f for f in functions((C/OLD).read_text()) if f['name'].startswith('test')]
assert len(old_methods)==10
register=D/'source/docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md'
prefix=(D/'private/UPSTREAM_EXCEPTION_REGISTER_BASE.md').read_bytes()
append=(D/'docs/ORIGINAL_REGISTER_APPENDIX_R1.md').read_bytes()
assert len(prefix)==189559 and hashlib.sha256(prefix).hexdigest()=='1671f405b67a2551e68c78c32b9cbf471c113112bae32826981a43b548b495ca'
assert register.read_bytes()==prefix+append
configs=json.loads((D/'private/COMPLETE_CANONICAL_TARGET_CONFIG_RESPONSES_R1.private.json').read_text())
configmap=[]
for c in configs:
    d=descriptor(D/'private/config'/c['path'],c['path']); assert d['gitBlob']==c['response']['structuredContent']['sha']
    configmap.append(d)
pbx=(D/'private/config/Anytype.xcodeproj/project.pbxproj').read_text()
assert '3D0DC0E12DFC9BC000E555FD /* AnytypeTests */' in pbx
assert '03C5C53F22DFD90C00DD91DE' in pbx
assert 'PinkhaDocumentSourceOccurrenceReviewTests.swift' not in pbx
plan=json.loads((D/'private/config/AnytypeTests/AnytypeTests.xctestplan').read_text())
assert any(t['target'].get('identifier')=='03C5C53F22DFD90C00DD91DE' for t in plan['testTargets'])
package=(D/'private/config/Modules/PinkhaKit/Package.swift').read_text()
assert 'path: "Tests/PinkhaKitTests"' in package and 'name: "PinkhaKitTests"' in package
inverse=write('WHOLE_ORIGINAL_VIEW_INVERSE_AND_NEW_BODIES_R1.json',{
 'base':BASE,'path':VIEW,'before':descriptor(C/VIEW,VIEW),'after':source[VIEW],
 'completeBefore':before,'replaceOperations':ops,'completeAppend':appended,
 'operationCounts':{'exactReplacements':len(ops),'append':1},
 'forwardWholeEqual':True,'reverseWholeEqual':True,
 'newFiles':[{'descriptor':source[p],'completeBody':(D/'source'/p).read_text()} for p in [CORE]+TESTS],
 'register':{'path':'docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md','beforeBytes':len(prefix),
 'beforeSHA256':hashlib.sha256(prefix).hexdigest(),'appendBytes':len(append),
 'appendSHA256':hashlib.sha256(append).hexdigest(),'after':descriptor(register),
 'completeAppend':append.decode(),'reverseWholeEqual':True}})
inventory=write('GENUINE_ORIGINAL_TARGET_AND_FIXTURE_INVENTORY_R1.json',{
 'base':BASE,'newFixtures':fixture_inventory,'oldFixture':descriptor(C/OLD,OLD),
 'oldMethods':[{k:v for k,v in f.items() if k!='body'} for f in old_methods],
 'old10WholeByteExact':True,'canonicalConfigurations':configmap,
 'coreTarget':'PinkhaKitTests','appTarget':'03C5C53F22DFD90C00DD91DE',
 'appSynchronizedGroup':'3D0DC0E12DFC9BC000E555FD','newAppPathExcluded':False,
 'scheme':'Anytype','compileAndExecution':'NOT_RUN'})
proof=write('COMPLETE_ORIGINAL_SOURCE_CONSERVATION_R1.json',{
 'base':BASE,'tree':'5fae9525ab017270a19cf043426d394730dd4627',
 'fourSources':list(source.values()),'fourSourceBytes':sum(x['bytes'] for x in source.values()),
 'protectedFullBodies':protected,'protectedBytes':sum(x['bytes'] for x in protected),
 'wholeForwardAndInverse':inverse,'wholePropertyOpenSection':{'bytes':len(property_body.encode()),
 'sha256':hashlib.sha256(property_body.encode()).hexdigest(),'exact':True},
 'originalUnchangedViewFunctions':preserved,'newFixtureMethods':42,'newCore':20,'newApp':22,
 'originalMethodsPreserved':10,'fixtureInventory':inventory,
 'registerPrefixExact':True,'register':descriptor(register),
 'Swift':'NOT_RUN','Native':'NOT_RUN','App':'NOT_RUN','performance':'NOT_MEASURED',
 'mechanicalLimit':'Python byte/structure checks are not Swift compilation or runtime acceptance.'})
print(json.dumps({'status':'SOURCE_MECHANICS_PASS','proof':proof,'inverse':inverse,'fixtures':inventory,
                  'sourceBytes':sum(x['bytes'] for x in source.values()),
                  'counts':[(f['target'],len(f['methods']),f['XCTAssert'],f['XCTUnwrap'],f['XCTFail']) for f in fixture_inventory]}))
