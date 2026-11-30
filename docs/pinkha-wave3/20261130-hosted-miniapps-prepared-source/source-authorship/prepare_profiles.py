#!/usr/bin/env python3
"""Compose inactive request/data witnesses only. Never import controllers."""
from pathlib import Path
import copy
import hashlib
import json

HERE=Path(__file__).resolve().parent
LANE=HERE.parent
OUT=HERE/'prepared1'
PREFIX='Tools/PinkhaHostedMiniApps'
AFTER=OUT/'after'/PREFIX

def identity(data):
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()}

def encoded(value):
    return (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()

def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(encoded(value))

base_folder=LANE/'fresh-files-isolation/prepared2'
bases={
    'mounted-eight':base_folder/'before/Tools/MiniApps/current_mounted_inputs.ready-false.json',
    'heart-files-and-isolation':base_folder/'after/Tools/MiniApps/current_heart_files_and_isolation.ready-false.json',
    'any-files-and-account-isolation':base_folder/'after/Tools/MiniApps/current_any_files_and_account_isolation.ready-false.json',
}
current_heart=json.loads(bases['heart-files-and-isolation'].read_bytes())
editor=json.loads((HERE/'basis/hosted-editor/requests/current-editor.inactive.json').read_bytes())
sdk_map=(HERE/'basis/primary/data/sdk-physical-map.original.json').read_bytes()
(AFTER/'data').mkdir(exist_ok=True)
(AFTER/'data/sdk-physical-map.original.json').write_bytes(sdk_map)

controls={}
for path in sorted(AFTER.glob('*.py')):
    controls[PREFIX+'/'+path.name]=identity(path.read_bytes())
controls[PREFIX+'/data/sdk-physical-map.original.json']=identity(sdk_map)
for path in sorted((HERE/'basis/primary/Tools').rglob('*.py')):
    controls[path.relative_to(HERE/'basis/primary').as_posix()]=identity(path.read_bytes())
assert len(controls)==22

def control(name):
    return {'path':None,'repository':'davidpovarsky/anytype-swift','repositoryPath':name,**controls[name]}

policy={
    'liveFloorBytes':2147483648,'concurrentReserveBytes':134217728,
    'maximumOwnedBytes':None,'phaseSeconds':19800,'cleanupSeconds':600,'maximumDirectCommands':256,
    'memoryAdmissionBytes':536870912,'memoryLiveBytes':268435456,
    'inputSeconds':1800,'controllerReserveSeconds':300,
    'actualProductAndSimulatorAllocationBound':None,'executionWindowGranted':False,
    'allocationStatus':'UNBOUND_NOT_A_CAPACITY_MEASUREMENT',
    'allocationBasis':{key:None for key in (
        'originalPackedArtifacts','wholeExpandedArtifactMembers','completeAppProductsAndClone',
        'completeCompanionAndClone','ownedSimulator','allXCResultsAndAttachments',
        'allPrivateWitnesses','checkoutsAndControls','receiptsAndTransport')},
}
activation=[
    'Root reviews the full source/data inverse and binds one immutable active request only after genuine App/UI and companion products exist.',
    'The whole original product gate remains unchanged: actual App8 64/10 FileLists, all29 module trees, full56 resolution, native49d, split generated Swift, imported SDK2ae, all Products and descriptor identities.',
    'Bind an exact successful App workflow/source and all whole artifact originals. No previous failed App product or source-only result can replace it.',
    'Bind the genuine paired MiniApps companion, original complete build/log/commands/signature and five current Swift method passes. Preserve literal family/fixture/1024+1/real Platform-lock source differences and any later paired UI failure.',
    'Companion transport is inactive until an existing authenticated Hanlin artifact-read authority is independently identified and Root reviews a workflow binding. No secret, new credential, same-repository token assumption or credential deployment is supplied here.',
    'Whole current App Mach-O membership must pass the exact complete timeout calculation. Every original per-command timeout remains unchanged; too many binaries refuses this hosted profile before materialization or simulator creation.',
    'Actual full App/UI/companion archive and product inventories plus explicit device/xcresult/private-witness/log caps must fit the measured hosted free-space and memory admission. No current allocation or capacity is claimed.',
    'Bind actual matching App producer Xcode/Swift and an installed arm64 iPad iOS27.0 runtime/build. Observe the hosted non-root UID, roots and owned new simulator; no Scaleway identity/lock is claimed.',
    'Each profile uses its own fresh simulator and the original Heart preparation. Never append file/isolation acceptance to a device where Mini8 already installed FileWorkshop; never synthesize callbacks, erase a prior device or copy a native store.',
    'The complete original Scaleway routes remain available when their original capacity and authority gates are met; this hosted proposal changes none of them.',
]

pairs=[]
for profile,path in bases.items():
    before=path.read_bytes()
    contract=json.loads(before)
    old_contract=copy.deepcopy(contract)
    if profile=='mounted-eight':
        # The exact App8 source-only follower was already preserved with the
        # fresh profiles; the original Mini8 selectors and other data stay put.
        for key in ('source','sourceObservation','builderSource','inputReaderSource','moduleTrees','committedBridge'):
            contract['app'][key]=copy.deepcopy(current_heart['app'][key])
        contract['fixtureCheckout']['requiredCommit']=current_heart['app']['source']['commit']
    contract['ready']=False
    contract['status']='INACTIVE_HOSTED_PRODUCTS_RUNTIME_CAPACITY_AND_COMPANION_TRANSPORT_UNBOUND'
    contract['resources']=copy.deepcopy(policy)
    contract['runtime']['build']=None
    contract['execution']['artifactDownloads']=3
    contract['execution']['hostedSourceOnlyProposal']=True
    contract['execution']['historicalMacExecutionClaimed']=False
    contract['app']['productsInventoryReference']=None
    contract['app']['sourceObservation']='Exact App8 source-only selection e156; no successful App/UI product is inferred. Root must bind the actual complete original build, both artifacts and all original source/effective-input custody before activation.'
    contract['controls']['runner']=control(PREFIX+('/run_hosted_mounted.py' if profile=='mounted-eight' else '/run_hosted_files.py'))
    contract['controls']['admission']=control(PREFIX+('/current_mounted_admission.py' if profile=='mounted-eight' else '/current_file_isolation_admission.py'))
    for key in ('owner','runtime'):
        row=contract['controls'][key]
        assert all(row[field]==controls[row['repositoryPath']][field] for field in ('bytes','sha256','gitBlob'))
    if profile!='mounted-eight':
        for key,name in [('selection','current_file_isolation_selection.py'),('current_file_isolation_results','current_file_isolation_results.py')]:
            contract['controls']['helpers'][key]=control(PREFIX+'/'+name)
    for row in contract['controls']['helpers'].values():
        assert all(row[field]==controls[row['repositoryPath']][field] for field in ('bytes','sha256','gitBlob'))
    contract['sdk']['originalPhysicalMap']['repositoryPath']=PREFIX+'/data/sdk-physical-map.original.json'
    contract['activationRequirements']=activation
    if 'sharedBuiltProductSelection' in contract:
        contract['sharedBuiltProductSelection'].update(
            ready=False,sourceCommit=current_heart['app']['source']['commit'],sourceTree=current_heart['app']['source']['tree'],
            productRefs=None,executionEnvironment='GitHub-Actions-explicit-new-host-no-Mac-receipt-relabel',
            originalMini8SelectorsOrSourceChanged=False)
    artifacts=copy.deepcopy(editor['inputs']['artifacts'])
    artifacts['companionEvidence']=copy.deepcopy(artifacts['appEvidence'])
    artifacts['companionEvidence']['role']='companionEvidence'
    request={
        'schema':'pinkha-hosted-miniapps-request-v1','ready':False,'rootWindow':None,
        'status':'SOURCE_ONLY_INACTIVE_ALL_ACTUAL_PRODUCT_CAPACITY_AND_COMPANION_AUTHORITY_FIELDS_UNBOUND',
        'profile':profile,'builds':0,'packageResolution':0,'nativeGeneration':0,
        'appSource':copy.deepcopy(contract['app']['source']),
        'nativeManifestSHA256':'49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35',
        'runtime':copy.deepcopy(contract['runtime']),
        'toolchain':{'runnerLabel':'xcode-27','developerDirectory':None,'xcode':None,'swift':None},
        'resources':copy.deepcopy(policy),'qualifiedAppMachOInventory':None,
        'companionTransport':{'credentialAuthority':None,'credentialSourceReference':None,
                              'credentialEnvironmentSlot':'PINKHA_COMPANION_ACTIONS_READ_TOKEN',
                              'workflowBinding':None,'credentialDeploymentAuthorized':False,
                              'sameRepositoryTokenFallbackAllowed':False},
        'controlFiles':controls,
        'inputs':{'artifacts':artifacts,'custody':[],
                  'productTar':copy.deepcopy(editor['inputs']['productTar']),
                  'companionZip':{'rootName':'HanlinMiniApps.app','rootMode':None,'members':[]}},
        'productContract':contract,
        'originalMacProfile':{'bytes':len(before),'sha256':identity(before)['sha256'],'gitBlob':identity(before)['gitBlob'],
                             'originalPhaseSeconds':30000,'originalCleanupSeconds':600,
                             'originalDirectCommandCeiling':256,'originalChildTimeoutsChanged':False,
                             'routeModified':False},
        'activationRequirements':activation,
    }
    assert contract['methods']==old_contract['methods']
    assert contract['native']==old_contract['native'] and contract['swift']==old_contract['swift']
    assert contract['companion']==old_contract['companion']
    name=profile+'.ready-false.json'
    after=encoded(request)
    (OUT/'before/profiles').mkdir(parents=True,exist_ok=True)
    (OUT/'before/profiles'/name).write_bytes(before)
    dump(AFTER/'profiles'/name,request)
    pairs.append({'beforePath':'before/profiles/'+name,'afterPath':PREFIX+'/profiles/'+name,
                  'before':identity(before),'after':identity(after),
                  'operations':[{'offset':0,'before':before.decode(),'after':after.decode()}]})

workflow_before=(HERE/'basis/hosted-editor/registration/pinkha-current-product-editor.yml.inactive').read_bytes()
workflow_after=(HERE/'authored/pinkha-current-miniapps.yml.inactive').read_bytes()
(OUT/'before/registration').mkdir(exist_ok=True)
(OUT/'before/registration/pinkha-current-product-editor.yml.inactive').write_bytes(workflow_before)
(AFTER/'registration').mkdir(exist_ok=True)
(AFTER/'registration/pinkha-current-miniapps.yml.inactive').write_bytes(workflow_after)
pairs.append({'beforePath':'before/registration/pinkha-current-product-editor.yml.inactive',
              'afterPath':PREFIX+'/registration/pinkha-current-miniapps.yml.inactive',
              'before':identity(workflow_before),'after':identity(workflow_after),
              'operations':[{'offset':0,'before':workflow_before.decode(),'after':workflow_after.decode()}]})
dump(OUT/'whole-data-workflow-inverse.json',{'schema':'pinkha-hosted-miniapps-whole-data-workflow-inverse-v1','pairs':pairs})
dump(OUT/'control-source-closure.json',{'schema':'pinkha-hosted-miniapps-complete-control-closure-v1',
    'controls':controls,'count':len(controls),'allCurrentOriginalGatesUnchanged':True,
    'actualArtifactInputsQualified':False,'runtimeExecuted':False})
print(json.dumps({'status':'INACTIVE_DATA_COMPOSED','profiles':len(bases),'controls':len(controls),'dataWorkflowPairs':len(pairs)}))
