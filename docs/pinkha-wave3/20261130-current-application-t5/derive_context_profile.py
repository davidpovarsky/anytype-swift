#!/usr/bin/env python3
"""Literal source preparation. No candidate module is imported or executed."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
LEGACY='Tools/PinkhaDualEngineRuntime/hosted_t5'
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_t5'
ACCOUNT='Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
AFTER=HERE/'after'/PREFIX
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
        'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def rep(s,a,b):
    assert s.count(a)==1,a[:200]
    return s.replace(a,b,1)

spec=json.loads((AFTER/'source-contract.json').read_bytes())
spec['processContract'].pop('originalMethodsUnchanged')
spec['processContract']['originalControllerMethodsWhole']=True
(AFTER/'source-contract.json').write_text(json.dumps(spec,indent=2,sort_keys=True)+'\n')
manifest=pin((AFTER/'original_sources.json').read_bytes())
profile=(HERE/'before'/LEGACY/'profile.py').read_text()
profile=rep(profile,'"""Finite source-bound T5 successor. No caller flag can open this profile."""',
 '"""Separate current Application T5 inputs; original legacy T5 stays closed and whole."""')
profile=rep(profile,'PREFIX = "'+LEGACY+'/"','PREFIX = "'+PREFIX+'/"')
profile=rep(profile,'MANIFEST_SHA256 = "1807a0aab8d76b53691a9e97a58339c251263a8f42377ef6d5f7166ed855df77"',
 'MANIFEST_SHA256 = '+repr(manifest['sha256']))
start=profile.index('# Replaced only by the source-packaging step')
end=profile.index('PROFILE = ',start)
profile=profile[:start]+'''SOURCE_MANIFEST_SHA256 = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
ASSEMBLY_SHA256 = "50c5c1ab53d41f666520796222fd2703009aef226a3c4e6d40d16205f8c3871d"
CAPABILITY_SHA256 = "35cfd4201309d9206c5a538057031b0851b5b361f66238e6378ebfb5de8ab31b"
CRYPTO_SHA256 = "'''+pin((AFTER/'custody_crypto.mjs').read_bytes())['sha256']+'"\n'+profile[end:]
# Current capability digest is taken from the exact selected body, not guessed.
cap='Modules/PinkhaKit/Sources/PinkhaKit/Torah/T5NativeRelatedLookupCapability.swift'
line=next(x for x in profile.splitlines() if x.startswith('CAPABILITY_SHA256 ='))
profile=rep(profile,line,'CAPABILITY_SHA256 = '+repr(spec['currentFixtureFiles'][cap]['sha256']))
start=profile.index('DEPENDENCIES = {')
end=profile.index('\n\ndef require',start)
profile=profile[:start]+profile[end:]
start=profile.index('def activation(root):')
at=profile.index('    require(value["readyForRuntime"]',start)
profile=profile[:start]+'''def activation(request):
    value = request["t5Activation"]
    require(isinstance(value, dict) and value["schema"] == "pinkha-current-application-t5-activation-v1",
            "Distinct source-reviewed current Application T5 activation required")
'''+profile[at:]
profile=rep(profile,'value["compiledSourceCounts"] == [62, 10, 2]','value["compiledSourceCounts"] == [64, 10, 2]')
end=profile.index('\n\ndef qualify_final')
profile=profile[:end]+'\n\n'+(HERE/'qualify_current.fragment.py').read_text()
(AFTER/'t5_profile.py').write_text(profile)

context=(HERE/'before'/ACCOUNT/'account_context.py').read_text()
context=context.replace('hosted_application_account_runtime','hosted_application_t5')
context=context.replace('pinkha-current-application-account-runtime','pinkha-current-application-t5')
context=context.replace('pinkha-current-application-account-source-contract-v1','pinkha-current-application-t5-source-contract-v1')
context=context.replace('pinkha-hosted-application-account-runtime-request-v1','pinkha-hosted-application-t5-request-v1')
context=context.replace('account-runtime','t5-current')
context=context.replace('accountTestSourceLineage','currentT5Manifest').replace('accountSourceContract','t5SourceContract')
context=context.replace('originalAccountProfileFiles','originalT5ProfileFiles').replace('accountControlFiles','t5ControlFiles')
context=context.replace('current-account.json','current-t5.json')
context=rep(context,'    additions = {**value["originalT5ProfileFiles"], **value["newRuntimeSource"]}',
 '    additions = value["originalT5ProfileFiles"]')
# Some original lifetime controls are already in the exact Common closure.
context=rep(context,'    require(not set(additions).intersection(result["sources"]), "Original source cannot be replaced")',
 '''    require(all(name not in result["sources"] or result["sources"][name] == row
                for name,row in additions.items()), "Original source cannot be replaced")''')
context=rep(context,'    require(value["currentSupport"] == spec["t5SourceContract"]["currentSupport"]\n            and value["productContract"]["componentSourceWitnesses"] == scope["requiredTestSources"]\n            and value["processContract"] == spec["t5SourceContract"]["processContract"]\n            and value["requiredEnvironment"] == spec["t5SourceContract"]["requiredEnvironment"],\n            "Exact original Account support, selectors and120/180/600 bounds required")',
 '''    require(value["productContract"]["componentSourceWitnesses"] == scope["requiredTestSources"]
            and value["processContract"] == spec["t5SourceContract"]["processContract"]
            and value["privacy"] == spec["t5SourceContract"]["privacy"],
            "Exact original T5 selectors, timeouts and private-custody contract required")
    if ready:
        from t5_profile import activation
        activation(value)''')
context=rep(context,'        require(isinstance(value["currentSupport"], dict), "Current implementation source bindings are mandatory")\n','')
context=context.replace('Exact inactive Account source proposal required','Exact inactive T5 source proposal required')
context=context.replace('Exact current Account','Exact current T5')
context=context.replace('Core13 does not claim Native UI admission','T5 requires its separate genuine NativeUI compiler product')
context=context.replace('Distinct NativeUI is outside Core13 scope','Separate current NativeUI is mandatory for T5')
contract_pin=pin((AFTER/'source-contract.json').read_bytes())
oldline=next(x for x in context.splitlines() if x.startswith('MANIFEST_SHA = '))
context=rep(context,oldline,'MANIFEST_SHA = '+repr(contract_pin['sha256']))
context=rep(context,'{"bytes": 31778, "sha256": MANIFEST_SHA}',
 '{"bytes": '+str(contract_pin['bytes'])+', "sha256": MANIFEST_SHA}')
# Executing crypto and Node are independently source-bound and ambient injection
# is removed before any child, as in the original T5 controller.
context=rep(context,'"ACTIONS_ID_TOKEN_REQUEST_TOKEN")',
 '"ACTIONS_ID_TOKEN_REQUEST_TOKEN", "NODE_OPTIONS", "NODE_PATH", "NODE_V8_COVERAGE", "OPENSSL_CONF", "OPENSSL_MODULES")')
(AFTER/'t5_context.py').write_text(context)
print(json.dumps({'profile':pin(profile.encode()),'context':pin(context.encode()),'contract':contract_pin,'executedCandidates':0}))
