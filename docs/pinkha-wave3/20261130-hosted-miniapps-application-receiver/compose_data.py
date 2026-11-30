from pathlib import Path
import copy
import hashlib
import json

ROOT = Path('receiver-application-prepared1')
BASE = Path('hosted-mini8/prepared1/after')
PREFIX = 'Tools/PinkhaHostedMiniApps/'

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def ref(path, pin, repository='davidpovarsky/anytype-swift', **extra):
    return {'path': None, 'repository': repository, 'repositoryPath': path, **pin, **extra}

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

changed = {path.relative_to(ROOT / 'after').as_posix(): identity(path.read_bytes())
           for path in (ROOT / 'after').rglob('*.py')}

def update_controls(value):
    if isinstance(value, list):
        for child in value:
            update_controls(child)
    elif isinstance(value, dict):
        path = value.get('repositoryPath')
        if path in changed and {'bytes', 'sha256', 'gitBlob'} <= set(value):
            value.update(changed[path])
        for child in list(value.values()):
            update_controls(child)

compat = json.loads((ROOT / 'original-companion/source-compatibility.original.json').read_text())
candidate = compat['companionControlCandidate']
selected = {row['path']: row for row in candidate['sourcePaths']}
helper_path = 'Scripts/Runtime/current_preparation_reuse.py'
reader_path = 'Scripts/Runtime/lifetime_unmodified_reuse.py'
controller_path = 'Scripts/ProductSplit/sdk_mini_composition.py'
spec_path = 'Scripts/ProductSplit/sdk_mini_composition_inputs.json'
controls = {'application': PREFIX + 'application_product_admission.py',
            'applicationStageCustody': PREFIX + 'application_stage_custody.py',
            'reusedFive': PREFIX + 'companion_reuse_admission.py'}

for path in sorted((BASE / PREFIX / 'profiles').glob('*.json')):
    relative = path.relative_to(BASE)
    original = path.read_bytes()
    before = ROOT / 'before' / relative
    before.parent.mkdir(parents=True, exist_ok=True)
    before.write_bytes(original)
    legacy = json.loads(original)
    update_controls(legacy)
    for name in legacy['controlFiles']:
        if name in changed:
            legacy['controlFiles'][name] = changed[name]
    # Legacy contracts change only whole hashes of the six successor controls.
    write(ROOT / 'after' / relative, legacy)
    value = copy.deepcopy(legacy)
    value['sourceMode'] = 'application-v1'
    value['status'] = 'INACTIVE_APPLICATION_GRAPH_PRODUCTS_ALLOCATION_AND_COMPANION_TRANSPORT_UNBOUND'
    value['appSource'] = {'commit': None, 'tree': None}
    value['sourceProposalBasis'] = {
        'consumerCommit': 'd717abdddce3f5e05b04d305d57a1934d99eb2a4',
        'applicationSDK': '31e2b2e15ed7498cf9555235290abed8d5cb616f',
        'originalCompatibilitySDK': compat['sourceBases']['applicationSDK'],
        'compiledProductSourceClaimed': False,
        'actualProductAndGraphInputsMustBeRootBound': True}
    c = value['productContract']
    c['status'] = value['status']
    c['fixtureCheckout']['requiredCommit'] = None
    c['controls']['sourceAdmissions'] = {key: ref(name, changed[name]) for key, name in controls.items()}
    for name in controls.values():
        value['controlFiles'][name] = changed[name]
    app = c['app']
    app['sourceMode'] = 'application-v1'
    app['source'] = {'commit': None, 'tree': None}
    app['moduleTrees'] = None
    app['sourceObservation'] = ('Source proposal only. Root must bind the successful full Application producer checkout, '
        'all 29 actual module roots, complete original 64/10 compiler memberships, both original artifacts, '
        'and its actual full dependency graph. The resolution-only workflow cannot supply this product receipt.')
    app['builderSource'] = ref('Tools/PinkhaHostedAcceptance/build_application.py', {
        'bytes': 72218, 'sha256': '720eb8d5c4f8534c5f81ddf4530a2a5ab511818572dab3fba51b1c80941d6d79',
        'gitBlob': '710611daae87411f3d4aab5d18a156c169f6132c'}, mode='100644')
    app['applicationInputsSource'] = ref('Tools/PinkhaHostedAcceptance/application_inputs.py', {
        'bytes': 51709, 'sha256': 'f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74',
        'gitBlob': 'd82f216013eabf51c275fa38e5ecde51e914f0c3'}, mode='100644')
    app['application'] = {'inputSpecification': None, 'sourceContract': None, 'sourceWitnesses': None,
        'bindingStatus': 'UNBOUND_UNTIL_GENUINE_FULL_APPLICATION_PRODUCT',
        'requiredRemoteGraph': 'Complete Root-qualified actual approvedPins, never the unqualified authored78 comparison',
        'requiredLocalGraph': 'Complete actual expectedLocalPackages; no nested Hanlin package identities',
        'requiredStageCopies': ['after-resolve.workspace-state.original.json', 'after-resolve.resolved-lock.original.json',
                               'after-app.workspace-state.original.json', 'after-app.resolved-lock.original.json',
                               'after-ui.workspace-state.original.json', 'after-ui.resolved-lock.original.json'],
        'liveWorkspacePathsAreMetadataOnly': True,
        'duplicatePhysicalCustodyAllowed': False,
        'requiredSourceWitnesses': ['Every actual sourceControls and consumerManifests entry from the bound specification',
                                   'The exact original owner and descendant monitor',
                                   'Tools/Hanlin/application-source.json',
                                   'Tools/PinkhaHostedAcceptance/application-inputs.json']}
    c['sourceCompatibilityProof'] = None
    c['sourceCompatibilityInstallerFollower'] = None
    c['sourceCompatibilityAuthority'] = {
        'repository': 'davidpovarsky/hanlin-ai', 'gitBlob': '664373089cd693ddd1cdb871544235b565c55d57',
        'bytes': 62855, 'sha256': 'e01b115d9df21ef7f91d60635fbcb7ad455ec1bf65c7a15b268564a9b9e8ebd1',
        'status': compat['status'], 'allowedScopes': compat['allowedScopes'],
        'disallowedClaims': compat['disallowedClaims'],
        'declaredMembershipProof': {'gitBlob': 'd99d8b0ca43a77e68db1cff338bfc774883c1fbd', 'bytes': 7913,
            'sha256': 'ad38a587643d23d8db64a2d6675946ee11097d1fab25de2ea4770a4993f2b13c',
            'status': 'STATIC_DECLARED_MEMBERSHIP_ONLY'},
        'actualApplicationRowsRequired': 18, 'actualPairedRowsRequired': 16,
        'sourceOnlyCompanionRows': 2, 'global1025EqualityClaimed': False,
        'eitherProductAdmissionOrRuntimeConferred': False}
    c['sourceCompatibilityAuthority']['exactInstallerOnlyFollower'] = {
        'gitBlob': '77e9e45e7e0b09559f9ba3ff3a02806325086e8e', 'bytes': 4243,
        'sha256': 'a22299831dc434250398f6fe8fa296ab2ae3e8e343887ed909c7bb800402c51e',
        'applicationSDK': '31e2b2e15ed7498cf9555235290abed8d5cb616f',
        'soleParent': compat['sourceBases']['applicationSDK'],
        'changedPath': 'Scripts/SDK/install.py', 'mode': '100755',
        'changedCompiledRows': 0, 'actualInstalledGraphProductRuntimeClaimed': False}
    c['compatibilityPrimarySources'] = {name: None for name, row in compat['receiverJoin']['rows'].items()
                                       if row['companionEvidence'] != 'PAIRED_SOURCE_BEFORE_AFTER_ROW'}
    c['sdk']['scope'] = 'HISTORICAL_PACKAGES_V1_COMPARISON_FOR_COMPANION_ONLY_NOT_APPLICATION_INSTALLATION'
    c['sdk']['applicationRevision'] = '31e2b2e15ed7498cf9555235290abed8d5cb616f'
    c['sdk']['applicationPhysicalInventoryRequired'] = True
    c['sdk']['applicationSourceEqualityWithHistorical1025Claimed'] = False
    companion = c['companion']
    companion['source'] = {'commit': candidate['sourceCommit'], 'tree': candidate['sourceTree']}
    companion['lifetimeAcceptanceMode'] = 'reused-unmodified-five-v1'
    companion['approvedCompositionSpecification'] = ref(spec_path,
        identity((ROOT / 'original-companion/companion-inputs.ready-false.json').read_bytes()),
        'davidpovarsky/hanlin-ai')
    companion['executedCompositionSpecification'] = ref(spec_path, selected[spec_path]['identity'],
        'davidpovarsky/hanlin-ai', sourceCommit=candidate['sourceCommit'])
    companion['preparationSourceHelper'] = ref(helper_path, selected[helper_path]['identity'], 'davidpovarsky/hanlin-ai')
    companion['unmodifiedFiveReaderSource'] = ref(reader_path, selected[reader_path]['identity'], 'davidpovarsky/hanlin-ai')
    companion['compositionControllerSource'] = ref(controller_path, selected[controller_path]['identity'], 'davidpovarsky/hanlin-ai')
    companion['sourceQualification'] = {
        'currentSourceOutcome': 'Published original companion continuation source39a only; no companion product bound.',
        'outcomeAuthority': 'Root and the original sdk_hanlin owner. No artifact or runtime re-intake by this receiver source task.',
        'sourceOnlySelection': '1024 unchanged original repository rows plus exact fixture7f0/systemLarge. The genuine recorded Platform lock is a separate permitted physical difference.',
        'actualPhysicalSDKRowsRequired': 1025, 'full1025EqualityClaimed': False,
        'requiredAcceptedLifetimePasses': 5, 'focusedTestsExecutedHere': 0, 'focusedResolverExecutedHere': False,
        'focusedAcceptanceOrigin': {'runID': '46390710577', 'attempt': 1,
            'sourceCommit': '003c212adb384a3211ad338496f73df00cd4de2f', 'artifactID': 15364151203},
        'genuineFullXcodeResolveStillRequired': True, 'historicalQueuedPassReused': False,
        'laterPairedUIFailureMustRemainLiteral': True,
        'originalFailed4fClaimedSuccessful': False,
        'futureSuccessorRule': 'Different producer controls, SDK source or fixture require a separately reviewed exact source/receipt follower.'}
    requirements = copy.deepcopy(value['activationRequirements'])
    requirements[1] = ('Application mode requires the literal d82f/7106 full producer, all original64/10 FileLists and 29 module roots, '
        'complete genuine remote/local graph and six distinct stage copies, five original installer/check commands, '
        'native49d, split generated Swift, whole Application physical inventories and complete Products. '
        'The legacy packages-v1 mode retains its original Main56/2ae gates separately.')
    requirements[3] = ('Bind the genuinely built paired39a companion and its original build/log/commands/signatures. '
        'Admit the separately executed unmodified five from run46390710577 only through its whole57 originals,384-source, '
        'six-pin and actual toolchain/compiler joins. Zero focused tests/resolvers execute in the companion continuation; '
        'one genuine full Xcode resolve still precedes its build. Preserve all historical failures and later paired UI failure.')
    requirements.insert(4, ('Bind exact source compatibility664373, exact31e2 installer-only follower77e9, and the two primary-source-only companion witnesses. '
        'All18 Application rows require actual selected13 sourcePaths and physical trackedSourceJoin/inventory at five stages; '
        '16 companion rows require actual paired before/after snapshots. Never infer missing custody or full SDK/ABI equality.'))
    value['activationRequirements'] = c['activationRequirements'] = requirements
    shared = c['sharedBuiltProductSelection']
    shared['sourceCommit'] = shared['sourceTree'] = None
    shared['applicationEditorAdmissionQualified'] = False
    shared['equalityFields'] += ['app.sourceMode', 'app.applicationInputsSource.{gitBlob,bytes,sha256}',
                               'app.application.inputSpecification', 'app.application.sourceContract']
    shared['independentReceiptChecks'] = ('Same actual built products may be reused after each route has an explicit Application admission. '
        'This packet completes the mounted/fresh-file routes only; it does not relabel the historical editor packages-v1 admission. '
        'Root must join actual product/source/native/module/graph inputs before activation; no editor runtime prerequisite or credit is inferred.')
    target = path.name.replace('.ready-false.json', '.application-v1.ready-false.json')
    write(ROOT / 'after' / PREFIX / 'profiles' / target, value)

print('Prepared three control-hash-only legacy followers and three inactive Application profiles.')
