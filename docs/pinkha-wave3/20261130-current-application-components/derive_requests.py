"""Source-only inactive request materialization; no runtime authority is created."""
import ast,copy,hashlib,json,pathlib,re
P=pathlib.Path(__file__).resolve().parent; D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
R=P.parent
def identity(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def output(name,value):
 p=D/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
spec=json.loads((D/'original_sources.json').read_bytes())
base=json.loads((R/'editor-application-follower-prepared1/after/Tools/PinkhaCurrentProductEditor/requests/current-editor.application.inactive.json').read_bytes())
for role,name in [('application','application_product_admission.py'),('applicationStageCustody','application_stage_custody.py')]:
 path='Tools/PinkhaHostedMiniApps/'+name
 pin=identity((P/'current-a2ui'/name).read_bytes())
 base['applicationControlFiles'][path]=pin
 base['productContract']['controls']['sourceAdmissions'][role].update(pin)
base['productContract']['app']['builderSource'].update(bytes=80232,
 sha256='a36a39bc0eb80e485129ffe6063f1da4ff8d44deae76ea16037e27586e4dd4d8',
 gitBlob='15b0f09c7b9560ee363934d567b88719aac53f49')
support=json.loads((P/'current-support.json').read_bytes())['rows']
rtl=P/'originals/Tools/CurrentAppleValidation/combined_heart_semantics/wave2/rtl-current-editor-profile/rtl_hosted_profile.py'
tree=ast.parse(rtl.read_bytes());old_rtl=ast.literal_eval(next(x.value for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='PRODUCT_SOURCES'))
repo='davidpovarsky/anytype-swift'; prefix='Tools/PinkhaDualEngineRuntime/hosted_application_components'
controls={path:identity((P/'after'/path).read_bytes()) for path in spec['executingControls']}
contract=copy.deepcopy(base['productContract'])
contract['schema']='pinkha-current-application-component-product-input-v1'
contract['status']='INACTIVE_GENUINE_FULL_APPLICATION_COMPONENT_INPUTS_REQUIRED'
contract.pop('methods',None)
contract['execution']={'builds':0,'sourceMutation':False,'callbackDrivenAccountSelection':False,'companionInvocations':0}
for key,name in [('runner','run.py'),('admission','application_admission.py')]:
 contract['controls'][key]={'path':None,'repository':repo,'repositoryPath':prefix+'/'+name,**identity((D/name).read_bytes())}
contract['sdk']['scope']='GENUINE_FULL_APPLICATION_COMPONENT_INPUTS_ONLY'
contract['activationRequirements']=[
 'Root must bind the genuine successful full Application producer, literal original owner commands, complete products and descriptors, SDK inventory/full remote-local graph, all 29 modules, complete64/10 compiler witnesses and six distinct stage copies.',
 'Every selected test compiles from its current whole source; exact declaration-only inverses and original method spans confer no runtime credit. No source is replaced or projected into the build.',
 'Supply actual artifact/member/tar/custody and allocation observations. Explicit retained simulator/result/private-witness caps and all original child deadlines remain mandatory.',
 'A dependent component also requires its own genuine current NativeUI compiler artifact and fixed Root reader; no same-job9b/build16 receipt is synthesized.',
 'Root alone selects one exact cohort, registers the inactive workflow and publishes one ready current-components request. No current products or allocations are implied by this source.']
contract['scopeExclusions']=['Full C–F/T2–T6 acceptance','Any native persistence/ACL/HTTP owner cohorts','MiniApps/Otzaria return or migration acceptance','Original editor visual matrix','NativeUI28 runtime or physical-device acceptance','Release/TestFlight acceptance']
def native_template():
 artifacts={}
 for role in ['nativeUIEvidence','nativeUIProducts']:
  artifacts[role]={'role':role,'name':None,'origin':None,'download':{'url':None,'bytes':None,'sha256':None},
                   'runBody':None,'runReference':None,'metadataBody':None,'metadataReference':None,'members':[]}
 inputs={'artifacts':artifacts,'custody':[],'productTar':{'prefix':'native-ui/derived/Build/Products','members':[],'rootMode':None}}
 binding={'schema':'pinkha-current-application-native-ui-product-input-v1','ready':False,
  'status':'INACTIVE_GENUINE_SEPARATE_NATIVE_UI_COMPILER_REQUIRED','compilerSource':{'commit':None,'tree':None},
  'controlSource':{'commit':None,'tree':None},'applicationOriginals':None,'receipt':None,
  'productInventory':None,'productsArchive':None,'compiledDescriptor':None,'compilerProof':None,
  'productsRoot':None,'productPrefix':'native-ui/derived/Build/Products','artifactOrigins':None,
  'custody':copy.deepcopy(contract['custody']),
  'expectedReceiptSchema':'pinkha-hosted-application-native-ui-compiler-v1',
  'expectedReceiptStatus':'PASS_ORIGINAL_NATIVE_UI_RUNNER_BUILD_NOT_RUNTIME_ACCEPTANCE',
  'runtimeAcceptance':False,'combinedAppBookmarkAcceptance':False}
 return inputs,binding
for cohort,scope in spec['profiles'].items():
 if cohort in ('core13','core24'):needed=old_rtl
 else:needed=scope['originalProfile'].get('supportSources',{})
 current_support={}
 for path in needed:
  if path=='Dependencies/Hanlin/Packages/HanlinPresentationSDK/Package.swift':
   current_support[path]={'origin':'current-application-generated-root-package','installedRelativePath':'Package.swift','selectedProduct':'HanlinPresentationSDK'}
  else:current_support[path]=support[path]
 selected=copy.deepcopy(contract)
 selected.update(profile=cohort,componentScope={k:scope[k] for k in ('lanes','laneScope','methods','cases')},
                 componentSourceWitnesses=scope['requiredTestSources'])
 native_inputs,native=native_template() if scope['currentNativeUIRequired'] else (None,None)
 request={'schema':'pinkha-hosted-application-components-request-v1','ready':False,'rootWindow':None,
  'status':'INACTIVE_EXACT_PRODUCTS_ALLOCATION_AND_ROOT_WINDOW_UNBOUND','cohort':cohort,
  'scope':{k:scope[k] for k in ('lanes','laneScope','methods','cases','selectedTarget','deviceFamily','appLanguage','appearance','currentNativeUIRequired')},
  'sourceProposal':{'basis':'c0093c568e6c76bde587c2ffb97e2f9d4a8533df','primaryTestAndSupportSource':'5781d0ae82b8953e473072330048c8483c32de0f',
                    'shippingSourceUnchangedBetweenTheseCommits':True,'actualRuntimeAccepted':False},
  'builds':0,'packageResolution':0,'nativeGeneration':0,'companion':None,'receiptMode':'application-v1',
  'appSource':{'commit':None,'tree':None},'runtime':copy.deepcopy(base['runtime']),
  'currentSupport':current_support,'currentNativeUI':native,'nativeUIInputs':native_inputs,'nativeUIReader':None,
  'inputs':copy.deepcopy(base['inputs']),'productContract':selected,'applicationControlFiles':copy.deepcopy(base['applicationControlFiles']),
  'controlFiles':controls,'allocationEvidence':None,
  'resources':{'liveFloorBytes':2*1024**3,'concurrentReserveBytes':128*1024**2,'phaseSeconds':14400,'cleanupSeconds':600,
   'maximumDirectCommands':256,'maximumCommandsPerJob':256,'memoryAdmissionBytes':512*1024**2,'memoryLiveBytes':256*1024**2,
   'inputSeconds':1800,'maximumOwnedBytes':None,'allocationFactsAreActualProductsAndExplicitRuntimeCaps':True,
   'allocationBasis':{k:None for k in ('originalPackedArtifacts','originalExpandedEvidence','originalInnerProductsArchive',
    'completeProductsAndOneClone','ownedSimulatorCaps','xcresultAndAttachmentCaps','privateWitnessCaps','sourceAndControlCap',
    'receiptAndTransportCap','currentNativeUIInputs')},
   'allocationStatus':'All observations/caps remain unbound; original per-lane maxima must fit. Earlier editor/Mac capacity does not admit this job.'}}
 output('requests/'+cohort+'.inactive.json',request)
 if cohort=='core13':output('requests/current-components.json',request)
purpose=copy.deepcopy(contract);scope=spec['inputPurposes']['native-ui-compiler-input']
purpose.update(profile='native-ui-compiler-input',componentScope={k:scope[k] for k in ('lanes','laneScope','methods','cases')},componentSourceWitnesses={})
output('contracts/native-ui-compiler-application-input.inactive.json',{
 'schema':'pinkha-current-native-ui-application-input-template-v1','ready':False,
 'appSource':{'commit':None,'tree':None},'inputs':copy.deepcopy(base['inputs']),'productContract':purpose,
 'applicationControlFiles':copy.deepcopy(base['applicationControlFiles']),
 'note':'Pure input-purpose template for the separately owned NativeUI compiler. Not a component runtime request.'})
print(json.dumps({'inactiveRequests':7,'inactiveInputPurpose':1,'executingControlFiles':len(controls)}))
