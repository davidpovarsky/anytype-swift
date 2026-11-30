"""Package the closed source proposal; no Git tree, ref, runtime or test action."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
BASE='a0f052d0c744b40276c248799e61bd9c057b1ac1'
PREFIX='docs/pinkha-wave3/20261130-current-application-components'
def ident(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def ref(p):return {'file':p.relative_to(P).as_posix(),**ident(p.read_bytes())}
def dump(name,x):(P/name).write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
dump('source-review.json',{
 'schema':'pinkha-current-application-components-author-review-v1','status':'SOURCE_READY_FOR_INDEPENDENT_ROOT_REVIEW',
 'sourceAuthor':'miniapps_otzaria','independentReview':'ROOT_PENDING','sourceBase':BASE,
 'changes':'Twenty new inactive namespace files. No legacy route/profile/source/test/ref/workflow registration modified.',
 'literalCurrentProducer':{'caller':'15b0f09c7b9560ee363934d567b88719aac53f49','helper':'d82f216013eabf51c275fa38e5ecde51e914f0c3'},
 'currentAdmissionMethods':['begin','original_commands','sources_and_graph'],
 'currentControls':{'application':'a95894cc29bf412bdf550217cfc7e29d2d0e8534',
  'stageCopies':'5a19ca213aec7787f2d187027bfbd5257d2df87d','base':'3c0fbc3d76e59ef7f52ff878bf2a273c008844a7'},
 'sourceFindings':[
  {'finding':'Four current test files exceed the original whole-file pins.','resolution':'Four exact whole inverses/25splices/12 unchanged selected method bodies; declaration views only, every current full compiler source retained.'},
  {'finding':'Full Application uses its genuine generated unified root package.','resolution':'Explicit historical nested Presentation manifest role mapped to authentic generated root manifest/selected product/full physical stages and full graph, with no old-manifest equality claim.'},
  {'finding':'A materializer needs the original owner module inventory function.','resolution':'The executable uses original73bb module; the erroneous prose context-dict suggestion was corrected before invocation.'},
  {'finding':'Input extraction pulses initially used only the whole active-phase deadline.','resolution':'A separate immutable caller successor supplies the same1800s absolute deadline-checking pulse to both materializers. Unexecuted predecessor and full nine-pair inverses retained.'},
  {'finding':'Current NativeUI is a genuine third product, not an App UI descriptor alias.','resolution':'Separate same-run evidence/products origins, exact one-family tar/inventory, unique physical custody and Root-fixed pure admission/recheck. Actual inputs remain null.'}],
 'preserved':[
  'Original73bb full source; original ce097 binder; original 780 runtime source; actual64/10 membership and29 module gates',
  'Original full source/native/generated/SDK/fullgraph/product/inventory/owner-command/custody gates and six distinct physical stage copies',
  'Forty-two whole original runtime declarations; unchanged selected Consumer methods and original enumeration/result validators',
  'Actual fresh device name/type/runtime/ownership verification before boot and protected/preexisting UUID refusal',
  'Original full command timeouts, positive absence closure, no next command after unresolved ownership, retained own simulators only',
  'Private-source originals and full current added test helpers/methods compile; no Swift projection or source replacement'],
 'explicitUnboundGates':['Successful current App/UI artifacts and allocation originals','Current NativeUI compiler artifacts and fixed Root reader',
  'Actual source/tree/SDK approved graph and resource qualification','Root-reviewed registered workflow and one active request',
  'Final Root-owned companion-only reader pin follower if adopted before common activation'],
 'testStatus':{'newPureMethods':6,'newPureMethodsExecuted':0,'sourceAST':10,'runtimeMethodsExecuted':0,
  'compilerInvocations':0,'oldSuitesReplayed':0},
 'noClaims':['Full C–F/T2–T6 acceptance','Source-only inverse implies runtime behavior','Companion/Mini8/Otzaria acceptance',
 'NativeUI28 or bookmark combined-App acceptance','Allocation capacity from logical tar size','Physical device/Release/TestFlight delivery']})

exclude={'source-index.json','handoff.json','blob-custody.json','publication-status.json'}
rows=[]
for p in sorted(P.rglob('*')):
 if not p.is_file() or p.name in exclude:continue
 name=p.relative_to(P).as_posix()
 if name=='original-test-bodies/AnyNativeTextRendererTests.swift':continue
 if any(s in ('__pycache__','.git') for s in p.parts):continue
 body=p.read_bytes();body.decode('utf-8')
 role=('selected-operational-afterimage' if name.startswith('after/') else
       'upstream-current-A2UI-reader-original' if name.startswith('current-a2ui/') else
       'unexecuted-input-deadline-predecessor' if name.startswith('pre-input-deadline/') else
       'new-pure-validation-NOT_RUN' if name.startswith('validation/') else
       'whole-original-source' if name.startswith(('originals/','original-test-bodies/','derivation-originals/','current-tests/','current-support/')) else
       'source-proof-or-derivation')
 row={'file':name,'normalEvidencePath':PREFIX+'/'+name,'role':role,'mode':'100644',**ident(body)}
 if name.startswith('after/'):row['selectedRepositoryPath']=name.removeprefix('after/')
 rows.append(row)
index={'schema':'pinkha-current-application-components-source-index-v1','repository':'davidpovarsky/anytype-swift',
 'sourceBase':BASE,'normalEvidencePrefix':PREFIX,'payloads':rows,'count':len(rows),'bytes':sum(x['bytes'] for x in rows),
 'onlyNewOperationalNamespace':'Tools/PinkhaDualEngineRuntime/hosted_application_components',
 'selectedOperationalFiles':20,'legacyModifications':0,'treeCommitRefMutations':0,'runtimeExecuted':False}
dump('source-index.json',index)
dump('handoff.json',{'schema':'pinkha-current-application-components-handoff-v1','status':'FROZEN_SOURCE_ROOT_REVIEW_REQUIRED_RUNTIME_NOT_RUN',
 'repository':'davidpovarsky/anytype-swift','sourceBase':BASE,'normalEvidencePrefix':PREFIX,
 'sourceIndex':ref(P/'source-index.json'),'sourceInverse':ref(P/'full-source-inverse.json'),
 'staticProof':ref(P/'static-proof.json'),'authorSourceReview':ref(P/'source-review.json'),
 'selectedTreeElements':ref(P/'selected-tree-elements.json'),'callableInterface':ref(P/'callable-interface.current.json'),
 'readme':ref(P/'README.md'),'pureValidationPlan':ref(P/'validation/validation-plan.json'),
 'selectedOperationalFiles':20,'legacyModifiedFiles':0,'registeredWorkflow':False,
 'exactCurrentRuntimeControls':json.loads((P/'callable-interface.current.json').read_bytes())['commonControls'],
 'applicationSourceAuthority':'Root current15b0/d82f producer and a958/5a19/3c0f input readers; final companion-only reader pin follower remains Root-owned.',
 'nativeUIReaderOwnership':'Root only; fixed hosted_native23/current_application_receipts.py path, mandatory before dependent activation.',
 'nativeUICompilerOwnership':'apple_release; uses zero-method native-ui-compiler-input purpose and original73bb module.',
 'sourceCounts':{'derivationPairs':16,'derivationSplices':373,'deadlinePairs':9,'deadlineSplices':25,
   'currentSwiftSourcePairs':4,'currentSwiftSourceSplices':25,'preservedSelectedSwiftMethods':12,'wholeOriginalRuntimeDeclarations':42},
 'scope':'One of six original component cohorts per request; core13/core24 overlap is not a directive to run both.',
 'newPureTests':{'methods':6,'executed':0,'rootReviewRequired':True},
 'actualProducts':None,'allocationOriginals':None,'runtimeActivation':False,
 'commandsExecutedByAuthor':'Only finite local source reads/derivation/AST/byte-inverse checks; no candidate import, acceptance, network child, host or compiler.'})
print(json.dumps({'payloads':len(rows),'bytes':sum(x['bytes'] for x in rows),'index':ref(P/'source-index.json'),'handoff':ref(P/'handoff.json')}))
