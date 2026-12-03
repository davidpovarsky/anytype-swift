#!/usr/bin/env python3
"""Literal source/data derivation only; candidate execution is not permitted here."""
from pathlib import Path
import copy
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
LANE=HERE.parent
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_t5'
ACCOUNT='Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
AFTER=HERE/'after'/PREFIX
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
        'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def data(value):return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
def declaration(s,n):
    m=list(re.finditer(r'^(?:def|class) '+re.escape(n)+r'[(:]',s,re.M));assert len(m)==1,n
    following=re.search(r'^(?:def|class) ',s[m[0].end():],re.M)
    end=m[0].end()+following.start() if following else len(s)
    return s[m[0].start():end].rstrip('\n')+'\n'
def rep(s,a,b):
    assert s.count(a)==1,a[:140]
    return s.replace(a,b,1)
account=(HERE/'before'/ACCOUNT/'run.py').read_text()
header=account[:account.index('def fault(')]
header=header.replace('import account_context as C','import t5_context as C')
header=rep(header,'from account_profile import ApplicationBindings',
 'import t5_profile as P\nimport t5_originals\nimport publication\nfrom t5_bridge import T5Commands, consumer_type, crypto_pulse')
header=rep(header,'SUCCESS = "PASS_ORIGINAL_CURRENT_APPLICATION_ACCOUNT_RUNTIME4_CASES5"',
 'SUCCESS = "PASS_ORIGINAL_FRESH_T5_WITH_ENCRYPTED_CUSTODY_RESTORE_PENDING"')
header=header.replace('Original finite component profiles on genuine prebuilt Application products.',
 'Original fresh T5 plans on genuine prebuilt current Application products.')
header=header.replace('import traceback\n','')
allocation=declaration(account,'allocation_envelope')
allocation=rep(allocation,'"privateWitnessCaps", "sourceAndControlCap", "receiptAndTransportCap", "currentNativeUIInputs")',
 '"privateWitnessCaps", "sourceAndControlCap", "receiptAndTransportCap", "currentNativeUIInputs",\n            "encryptedPrivateCustody")')
allocation=rep(allocation,'    C.require(sum(basis.values()) == policy["maximumOwnedBytes"]',
 '''    C.require(n == 2 and request["privacy"]["plaintextMaximumBytes"] == 8*C.GIB
              and request["privacy"]["manifestMaximumBytes"] == 16*C.MIB
              and request["privacy"]["cryptoConcurrentReserveBytes"] == 512*C.MIB
              and basis["encryptedPrivateCustody"] >= 8*C.GIB+16*C.MIB+65536,
              "Original whole private plaintext maximum plus separate ciphertext allocation required")
    C.require(sum(basis.values()) == policy["maximumOwnedBytes"]''')
text=header+'\n\n'.join(declaration(account,n) for n in ('fault','interrupted','deadline'))+'\n\n'+allocation+'\n\n'+declaration(account,'retained_controls')+'\n\n'+(HERE/'run_current.fragment.py').read_text()
# Use the same genuine custody object for bounded file-only final readback;
# source/receipt/entries are never changed.
text=rep(text,'                current["pulse"] = cleanup_pulse\n',
 '                current["pulse"] = cleanup_pulse\n                current["custody"].pulse = cleanup_pulse\n')
(AFTER/'run.py').write_text(text)

spec=json.loads((AFTER/'source-contract.json').read_bytes())
req=json.loads((LANE/'account-runtime-application-prepared1/after'/ACCOUNT/'requests/current-account.json').read_bytes())
req['schema']='pinkha-hosted-application-t5-request-v1'
req['cohort']='t5-current';req['sourceProposal']='6dc7b34563acee0b6834e1589870bde57447a4a5'
req['status']='INACTIVE_CURRENT_APPLICATION_T5_FIVE_UNIQUE_SIX_EXECUTIONS_NO_RUNTIME_CREDIT'
req.pop('currentSupport');req.pop('requiredEnvironment')
req['scope']={k:spec['scope'][k] for k in ('lanes','laneScope','methods','cases','selectedTarget','deviceFamily','appLanguage','appearance','currentNativeUIRequired')}
req['processContract']=spec['processContract'];req['privacy']=spec['privacy']
req['resources']['allocationBasis']['currentNativeUIInputs']=None
req['resources']['allocationBasis']['encryptedPrivateCustody']=None
req['resources']['allocationStatus']='All actual input products, per-lane caps and ciphertext allocation remain unbound. The original crypto8GiB cap is not an observed payload size or capacity claim.'
req['productContract']['profile']='t5-current'
req['productContract']['componentScope']={k:req['scope'][k] for k in ('lanes','laneScope','methods','cases')}
req['productContract']['componentSourceWitnesses']=spec['scope']['requiredTestSources']
req['t5Activation']={
 'schema':'pinkha-current-application-t5-activation-v1','readyForRuntime':False,
 'plans':['t5-native-ui-only','t5-remaining-freshness-only'],
 'startupSeconds':120,'methodCount':5,'executionCount':6,'compiledSourceCounts':[64,10,2],
 'finalProducerTuple':None,
 'recipient':{'publicPEMSHA256':'47a137c28c8564ba8c913b00db9a9e47e5669092b7112e10adfec59949cf6853',
              'spkiDERSHA256':'f101e91b46c3389438f69ca00aaf3608f829a34219d84453ff3b36c518361c6a'},
 'actualNodeRuntimeIdentity':None,'runtimeTestsExecuted':0}
req['controlFiles']=copy.deepcopy(spec['commonControlFiles'])
for name in spec['t5ControlFiles']:
    req['controlFiles'][name]=pin((HERE/'after'/name).read_bytes())
(AFTER/'requests').mkdir(exist_ok=True)
(AFTER/'requests/current-t5.json').write_bytes(data(req))

workflow=(LANE/'account-runtime-application-prepared1/after'/ACCOUNT/'registration/pinkha-current-application-account-runtime.yml.inactive').read_text()
workflow=workflow.replace('Pinkha Current Application AccountRuntime4','Pinkha Current Application Original T5')
workflow=workflow.replace('hosted_application_account_runtime','hosted_application_t5').replace('current-account.json','current-t5.json')
workflow=workflow.replace('pinkha-current-application-account-runtime','pinkha-current-application-t5')
workflow=workflow.replace('pinkha-current-account-runtime','pinkha-current-application-t5')
workflow=workflow.replace('  account-runtime:','  t5-current:')
workflow=workflow.replace('Run the exact original prebuilt component cohort','Run the original two fresh T5 plans with private custody')
workflow=workflow.replace('Preserve original component evidence on every outcome','Preserve original allowlisted and encrypted T5 evidence')
start=workflow.index('          path: |\n')
end=workflow.index('          include-hidden-files:',start)
workflow=workflow[:start]+'''          path: |
            ${{ runner.temp }}/pinkha-current-application-t5-${{ github.run_id }}-${{ github.run_attempt }}/public
            ${{ runner.temp }}/pinkha-current-application-t5-${{ github.run_id }}-${{ github.run_attempt }}/ciphertext
'''+workflow[end:]
(AFTER/'registration').mkdir(exist_ok=True)
(AFTER/'registration/pinkha-current-application-t5.yml.inactive').write_text(workflow)
print(json.dumps({'runner':pin(text.encode()),'inactiveRequest':pin(data(req)),
                  'workflow':pin(workflow.encode()),'testsExecuted':0,'candidateImports':0}))
