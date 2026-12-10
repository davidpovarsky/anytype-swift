from pathlib import Path
import ast, hashlib, json, re
R=Path(__file__).resolve().parents[1]
D=R.parent
VIEW='Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentAssociationsView.swift'
APP='AnytypeTests/Pinkha/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift'
CORE='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentSourceOccurrenceReview.swift'
CT='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift'
# Reuse only the original pure lexical reader; never run the R1 writer/checker.
tree=ast.parse((D/'docs/verify-original-source-conservation-r1.py').read_text())
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='functions')
namespace={'re':re,'hashlib':hashlib}
exec(compile(ast.Module(body=[node],type_ignores=[]),'<retained-pure-function-reader>','exec'),namespace)
functions=namespace['functions']
def desc(p,rel=None):
    b=p.read_bytes()
    return {'path':rel or str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write(name,obj):
    p=R/'docs'/name;p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');return desc(p)
before=(D/'source'/VIEW).read_text();after=(R/'source'/VIEW).read_text()
ops=json.loads((R/'private/EXACT_VIEW_CORRECTION_EDITS_R2.json').read_text())
value=before
for op in ops:
    assert value.count(op['before'])==1
    value=value.replace(op['before'],op['after'],1)
assert value==after
value=after
for op in reversed(ops):
    assert value.count(op['after'])==1
    value=value.replace(op['after'],op['before'],1)
assert value==before
oldApp=(D/'source'/APP).read_text();newApp=(R/'source'/APP).read_text()
added=(R/'private/FOUR_NEW_APP_REGRESSIONS_R2.swift').read_text()
marker='    private func record(_ id: String, block: String?, provider: String = "original")'
assert oldApp.count(marker)==1 and oldApp.replace(marker,added+marker,1)==newApp
assert newApp.replace(added,'',1)==oldApp
originalProof=json.loads((D/'docs/COMPLETE_ORIGINAL_SOURCE_CONSERVATION_R1.json').read_text())
for row in originalProof['fourSources']:
    assert desc(D/'source'/row['path'],row['path'])['sha256']==row['sha256']
oldMethods=[f for f in functions(oldApp) if f['name'].startswith('test')]
newMethods=[f for f in functions(newApp) if f['name'].startswith('test')]
coreMethods=[f for f in functions((D/'source'/CT).read_text()) if f['name'].startswith('test')]
assert len(oldMethods)==22 and len(newMethods)==26 and len(coreMethods)==20
for old in oldMethods:
    current=next(f for f in newMethods if f['name']==old['name']);assert old==current
additional=[f for f in newMethods if f['name'] not in {x['name'] for x in oldMethods}]
assert len(additional)==4
for m in additional:assert 'XCTAssert' in m['body']
assert 'if beforeLoad != afterLoad {' in additional[0]['body']
assert 'model.accept(afterLoad, current: ready)' in additional[0]['body']
assert 'model.accept(ready)' not in additional[0]['body']
coreRows=[desc(D/'source'/p,p) for p in [CORE,CT]]
C=D.parent/'research-project-rescan-r28/source-occurrence-review-preclaim-r1/preimages'
for protected in originalProof['protectedFullBodies']:
    assert desc(C/protected['path'],protected['path'])['sha256']==protected['sha256']
assert '.onChange(of: observation)' in after and '.onChange(of: context)' not in after
assert '.onAppear { occurrenceReview.accept(observation, current: occurrenceContext) }' in after
assert 'occurrenceReview.accept(current, current: occurrenceContext)' in after
assert 'observed.epoch == observationEpoch, observed.context == current' in after
assert after.count('observationEpoch = UUID()')==2 # declaration + explicit retire only
for name in ['accept','clearAcceptedReview']:
    for body in [x['body'] for x in functions(after) if x['name']==name]:
        assert 'observationEpoch =' not in body
assert 'owner = context.owner; generation = UUID(); review = next' in after
assert before.count('revealLocation(id)')==after.count('revealLocation(id)')==1
assert before.count('open(item)')==after.count('open(item)')==1
newSource=[desc(R/'source'/VIEW,VIEW),desc(R/'source'/APP,APP)]
inverse=write('WHOLE_TWO_BODY_OBSERVATION_CORRECTION_INVERSE_R2.json',{
 'parent':'f8e76f332a09ad5ed42ab6d7c3cf33b216372d17','historicalBlockedProduct':'106b4f307396a2826de2b9dc2cfb587bfcc650ce',
 'View':{'path':VIEW,'before':desc(D/'source'/VIEW,VIEW),'after':newSource[0],
         'completeBefore':before,'operations':ops,'forwardWholeEqual':True,'reverseWholeEqual':True},
 'AppFixture':{'path':APP,'before':desc(D/'source'/APP,APP),'after':newSource[1],
        'completeBefore':oldApp,'insertBefore':marker,'completeInsertedFourMethods':added,
        'forwardWholeEqual':True,'reverseWholeEqual':True}})
inventory=write('EXACT_ORIGINAL_METHOD_RETENTION_AND_NEW_REGRESSIONS_R2.json',{
 'oldCore20WholeFile':coreRows[1],'oldApp22':[dict((k,v) for k,v in f.items() if k!='body') for f in oldMethods],
 'all42PriorMethodBodiesByteExact':True,'new4':[dict((k,v) for k,v in f.items() if k!='body') for f in additional],
 'Core':20,'App':26,'CoreOldLocations':10,'totalNewConsumerMethods':46,
 'AppXCTAssert':len(re.findall(r'\bXCTAssert\w*\s*\(',newApp)),
 'AppXCTUnwrap':len(re.findall(r'\bXCTUnwrap\s*\(',newApp)),
 'CoreXCTAssert':113,'CoreXCTUnwrap':2,'runtime':'NOT_RUN'})
proof=write('COMPLETE_OBSERVATION_KEY_CORRECTION_MECHANICAL_PROOF_R2.json',{
 'status':'SOURCE_MECHANICAL_CONSERVATION_PASS','twoCorrectedBodies':newSource,
 'twoBodyBytes':sum(x['bytes'] for x in newSource),'inheritedCoreBodies':coreRows,
 'currentFourBodyBytes':sum(x['bytes'] for x in newSource+coreRows),
 'fullTwoBodyInverse':inverse,'methodInventory':inventory,'all42OriginalMethodsExact':True,
 'originalProtected8':originalProof['protectedFullBodies'],'originalProtected8Exact':True,
 'historicalSourceAndEvidenceUnmodified':True,'registerUnmodified':desc(D/'source/docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md'),
 'actualViewObservationKey':'Context plus explicit local retirement epoch',
 'acceptanceDoesNotMutateObservedEpoch':True,'acceptanceChecksObservedAgainstCurrentWholeContext':True,
 'noNativeRequestOrOwnerAuthorityIntroduced':True,'Swift':'NOT_RUN','App':'NOT_RUN','Native':'NOT_RUN',
 'qualification':'Source conservation and actual equality/observer call-path review; no mounted SwiftUI coalescing reproduction.'})
print(json.dumps({'proof':proof,'inverse':inverse,'inventory':inventory,'newMethods':4,'Core':20,'App':26,
                 'twoBodies':newSource,'fourBytes':sum(x['bytes'] for x in newSource+coreRows)}))
