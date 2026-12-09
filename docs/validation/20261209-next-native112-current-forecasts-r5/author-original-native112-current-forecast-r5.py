#!/usr/bin/env python3
"""Author an isolated UNBOUND original Native112 forecast successor. No original controller is executed."""
import ast
import copy
import datetime
import hashlib
import json
import pathlib

B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3'
OLD=D/'native112-current-forecast-r4-template'
OUT=D/'native112-current-forecast-r5-template'
SOURCE_DIR=D/'core112-source-r4-forecast-refresh-r1'
PARENT='f30e1fd7fc46341cdaef9d0b33c80bc373eaae89'
PARENT_TREE='09ca858ea32ccd58f8eb65cfc4e344bc61b9caf0'
SOURCE_LEAF='05d2f3b57caa6796fb4d67ed097d254d19d67977'
AGENT='agent-0db136745c644c7385a477fb533ca4a9'
OPERATOR='agent-47d24eb4e77347f6a89ad79ed46edd17'
MIB=1024**2
SPECS={
 'native_r4':(OLD/'run-research-study-core112-mac1-cold-current-forecasts-r4.py',146702,'1361728325617b2815d317e7ccb04ebd91255b0b751255086c73d8fc14572244'),
 'native_r4_inverse':(OLD/'WHOLE_ORIGINAL_NATIVE112_FORECAST_INVERSE_R4.json',12642,'f25f02f1d6c8e1beb0639ba3bfb508f332c1708673f80747b4d2f75316722f54'),
 'native_r4_entry':(OLD/'NATIVE112_CURRENT_FORECAST_ENTRY_R4.json',2648,'8841fcb7d7cef9c57160a497d62658255274c9c829e39d9b2a6411dbdce75b8e'),
 'current_source_forecasts':(SOURCE_DIR/'CURRENT_MAC1_PHASE_AUTHORITY_R6.json',9663,'d3d80557f66907f615afdf955b0122bb3a79fccf77d0bf7251879721bba4088a'),
 'current_source_controller':(SOURCE_DIR/'source-stage/source-full-package-freeze-r4.py',96616,'a89b47fdedf5451e83be3a6dba20bf57c5f48da33870be647cf98d274150c51a'),
 'current_source_inverse':(SOURCE_DIR/'whole-source-r4-forecast-refresh-r1-inverse.json',30610,'a969ee9f509e8f5b7a6c00b3624c4f7fb6cec5adbcdc75a971aaaa9f2545cff6'),
 'current_source_public_readback':(SOURCE_DIR/'PUBLIC_FULL_READBACK_SOURCE_R4_FORECAST_REFRESH_R1.json',6485,'e713c700e25296193e3d730e2f40780d176dd540dfe250d655c6cece53cae72f'),
 'root_source_review':(B/'root-core112-original-source-r4-independent-review-r1/ROOT_SOURCE_REVIEW_R4.json',23785,'78348d8bd3bbc5582a1f3031a9e59bc2512b678fc1fe0daf7f2b21ce5218fb8c'),
 'root_cloud_review':(B/'root-exact-cloud-full4da-completed-phase-review-r1/ROOT_EXACT_PHASE_DISPOSITION_R1.json',5084,'fd5291b14b9e28817d5ae182663eb5a3a13a16d4fd6c2e336ad2f866a835a4ef'),
 'vreader_host_proof':(D/'exact-vreader-current-df786-mac2-host-disposition-r1/EXACT_VREADER_CURRENT_DF786_MAC2_HOST_DISPOSITION_R1.json',8307,'abb8a564cf15867718d540c15eb72847f35f9216656675e10894c7ce0bbed288'),
 'lorvex_transfer_proof':(D/'exact-lorvex-root950-closed-transport-disposition-r1/EXACT_LORVEX_ROOT950_TRANSFER_DISPOSITION_R1.json',5822,'67f6dda772904e5b66e9798cbfb53c21b290dd09d899f70e2ea62b2de0fbc953'),
 'fresh_inbox':(D/'native-r5-preauthor-inbox-1796790759.private.json',62556,'a1b9f0f0a94b201b1e933faca8782b5b5cd92ab9c2980493282f0937e6316f8e'),
 'root_alias_review':(D/'proposal/ROOT_SOURCE_REVIEW_R3.json',4732,'fc54ee182ef017382e9b824a87575f97dc2a97cd9177485134399dbf9f05b5d2'),
}
def require(v,why):
 if not v:raise AssertionError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def meta(path,raw):
 return {'path':str(path),'bytes':len(raw),'sha256':sha(raw),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def exact(spec):
 path,size,digest=spec
 before=path.stat();raw=path.read_bytes();after=path.stat()
 require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'input changed during complete read')
 require(len(raw)==size and sha(raw)==digest,'complete input mismatch: '+str(path))
 return raw
def jsonbytes(o):return (json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
def write(path,raw):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw)
 require(path.read_bytes()==raw,'output full readback mismatch')
 return meta(path,raw)
def assigned(tree,name):
 return [n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
def function_bodies(src,top_only=False):
 tree=ast.parse(src)
 nodes=tree.body if top_only else ast.walk(tree)
 return [(n.name,ast.get_source_segment(src,n)) for n in nodes if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def rows_from_announced(node):
 require(isinstance(node,ast.List),'announced must remain a literal list')
 rows=[]
 for item in node.elts:
  require(isinstance(item,ast.Dict),'announced row must remain a literal dict')
  row={}
  for k,v in zip(item.keys,item.values):
   key=ast.literal_eval(k)
   if key=='matches':
    require(isinstance(v,ast.Call) and isinstance(v.func,ast.Name) and v.func.id=='peer_matches' and len(v.args)==1 and not v.keywords,'original matching expression changed')
    row['agent_id']=ast.literal_eval(v.args[0])
   else:row[key]=ast.literal_eval(v)
  require(set(row)=={'agent_id','owner','disk','memory','processes'},'announced schema differs')
  rows.append(row)
 return rows
raw={name:exact(spec) for name,spec in SPECS.items()}
r4inv=json.loads(raw['native_r4_inverse']);r4entry=json.loads(raw['native_r4_entry'])
source_authority=json.loads(raw['current_source_forecasts']);source_inverse=json.loads(raw['current_source_inverse'])
root_review=json.loads(raw['root_source_review']);cloud=json.loads(raw['root_cloud_review'])
require(r4entry['sourceStageBindings']=='UNBOUND' and r4entry['NativeGrant']=='UNBOUND','original Native entry is not UNBOUND')
require(r4entry['RootContinuingSourceMiB']==[256,256] and r4entry['NativeAdditionalMiB']==[2560,2048],'original separate allocations differ')
require(source_authority['notebook_new_4gib_3gib_retained'] is True and source_authority['canonical_leases_and_fresh_stage_admission_additive'] is True,'current source forecast authority differs')
require(source_authority['new_cherri_commitment']['current_disk_bytes']==4096*MIB and source_authority['new_cherri_commitment']['current_ram_bytes']==3072*MIB,'current held Cherri envelope differs')
require(source_inverse['operation_counts']==[1,1] and source_inverse['proposal_unbound'] is True,'current source forecast inverse scope differs')
require(cloud['ownerWideRelease'] is False and cloud['resultPreserved']['original']=='FAILED_OR_INCOMPLETE' and cloud['resultPreserved']['core']=='NOT_REACHED','exact Cloud failure/custody scope differs')
require(json.loads(raw['vreader_host_proof'])['disposition']=='QUALIFIED_CURRENT_PHASE_MAC2_HOST_BINDING_ONLY','VReader current host proof differs')
require(json.loads(raw['lorvex_transfer_proof'])['disposition']=='QUALIFIED_EXACT_ENDED_TRANSPORT_FUTURE_FORECAST_ONLY','Lorvex exact phase proof differs')
protected={}
for item in r4inv['protectedOriginals']+root_review['protectedOriginals']:
 protected[item['path']]={'path':item['path'],'bytes':item['bytes'],'sha256':item['sha256']}
for path,size,digest in SPECS.values():protected[str(path)]={'path':str(path),'bytes':size,'sha256':digest}
for item in protected.values():exact((pathlib.Path(item['path']),item['bytes'],item['sha256']))
old=raw['native_r4'].decode();tree=ast.parse(old);nodes=assigned(tree,'announced')
require(len(nodes)==1,'no unique original Native announced literal')
node=nodes[0];old_literal=ast.get_source_segment(old,node.value)
require(old_literal==r4inv['singleReplacement']['new'] and old.count(old_literal)==1,'exact immutable R4 announced source not matched')
old_rows=rows_from_announced(node.value)
require(len(old_rows)==13,'R4 must retain four original Pinkha plus nine foreign rows')
require(old_rows[0]['agent_id']==OPERATOR and old_rows[0]['disk']==old_rows[0]['memory']==256*MIB,'continuing Root source must remain separate256/256')
current_foreign=copy.deepcopy(source_authority['forecast_rows'][4:])
require(len(current_foreign)==10,'current source must provide ten foreign rows')
messages={m['id']:m for m in json.loads(raw['fresh_inbox'])['messages']}
ch_release='msg-60c45e3cbf7345a6a97bb9983bde5c85'
require(messages[ch_release]['sender']=='agent-b467695f097a483b80fa017c6df5d4d3' and messages[ch_release]['principal']=='sentinelx','fresh authentic Cherri release notice missing')
for row in current_foreign:
 if row['agent_id']=='agent-b467695f097a483b80fa017c6df5d4d3':
  row['owner']+='; later authentic60c45 reports exact BFT closure and9089 reports separate export-control closure, but this proposal retains4/3 pending complete independent original phase qualification; held forecast is not a claim of currently executing work'
 if row['agent_id']=='agent-909a672d40124db9ad061fc035e0cea6':
  row['owner']+='; exact original GCP terminal3c739/physicalc3a1 located, single original-owner archive request8d193 pending; retain4/3 until Root exact disposition, not a secondary-notice release or an assertion of currently executing work'
first_four_segments=[ast.get_source_segment(old,item) for item in node.value.elts[:4]]
suffix='; processes4 is a Root diagnostic planning count only, not owner-issued or an admission gate'
foreign_segments=[]
for row in current_foreign:
 require(set(row)=={'agent_id','owner','disk','memory'},'source forecast row schema differs')
 require(isinstance(row['disk'],int) and not isinstance(row['disk'],bool) and row['disk']>=0 and isinstance(row['memory'],int) and not isinstance(row['memory'],bool) and row['memory']>=0,'invalid source forecast amount')
 ordinary={'owner':row['owner']+suffix,'disk':row['disk'],'memory':row['memory'],'processes':4}
 foreign_segments.append(repr(ordinary)[:-1]+', "matches":peer_matches('+repr(row['agent_id'])+')}')
new_literal='[\n '+',\n '.join(first_four_segments+foreign_segments)+'\n]'
new=old.replace(old_literal,new_literal,1)
require(new.count(new_literal)==1 and new.replace(new_literal,old_literal,1)==old,'whole Native inverse not exact')
newtree=ast.parse(new);newnode=assigned(newtree,'announced')[0];new_rows=rows_from_announced(newnode.value)
require(len(new_rows)==14 and len({row['agent_id'] for row in new_rows})==14,'current Native forecast cardinality/identity differs')
require(old_rows[:4]==new_rows[:4] and [ast.get_source_segment(new,item) for item in newnode.value.elts[:4]]==first_four_segments,'four original Pinkha rows changed')
for actual,source_row in zip(new_rows[4:],current_foreign):
 require(actual['agent_id']==source_row['agent_id'] and actual['disk']==source_row['disk'] and actual['memory']==source_row['memory'] and actual['processes']==4,'current foreign row not exactly carried forward')
top_old=function_bodies(old,True);all_old=function_bodies(old)
require(len(top_old)==34 and len(all_old)==35,'original function inventory differs')
require(function_bodies(new,True)==top_old and function_bodies(new)==all_old,'one original complete top-level or nested function changed')
mask_old=copy.deepcopy(tree);mask_new=copy.deepcopy(newtree)
assigned(mask_old,'announced')[0].value=ast.Constant(value='EXACT_ANNOUNCED_FORECAST_MASK')
assigned(mask_new,'announced')[0].value=ast.Constant(value='EXACT_ANNOUNCED_FORECAST_MASK')
require(ast.dump(mask_old,include_attributes=False)==ast.dump(mask_new,include_attributes=False),'nonforecast AST changed')
require(old[:old.index(old_literal)]==new[:new.index(new_literal)] and old[old.index(old_literal)+len(old_literal):]==new[new.index(new_literal)+len(new_literal):],'nonforecast full text changed')
# Syntax checking only: no module import, original function execution, Swift, source-stage, SSH or Mac action.
compile(new,'UNBOUND-original-native112-current-forecasts-r5.py','exec')
controller_path=OUT/'run-research-study-core112-mac1-cold-current-forecasts-r5.py'
outputs=[write(controller_path,new.encode())]
authority={
 'schema':'pinkha-original-native112-current-forecast-authority/5','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'actualAgent':AGENT,'operator':OPERATOR,'sourceProposalPublicLeaf':SOURCE_LEAF,'sourceProposalAuthority':meta(SPECS['current_source_forecasts'][0],raw['current_source_forecasts']),
 'nativeParent':PARENT,'nativeParentTree':PARENT_TREE,
 'nativeAnnouncedRows':new_rows,'currentForeignRows':current_foreign,
 'RootContinuingSourceMiB':[256,256],'teamContinuingSourceMiB':[544,1024],'NativeAdditionalNotAllocatedMiB':[2560,2048],
 'freshAuthorityPrivate':meta(SPECS['fresh_inbox'][0],raw['fresh_inbox']),
 'qualifiedPhaseProofs':[meta(SPECS[k][0],raw[k]) for k in ['root_cloud_review','vreader_host_proof','lorvex_transfer_proof']],
 'unqualifiedReportedClosuresRetained':{'CherriBFT05':{'message':ch_release,'heldMiB':[4096,3072],'actualOriginalsLocated':'/mnt/development/projects/agent-evidence/cherri-native-recovery-870a6508/qa/bft05-actual01/','laterExportControlsSeparate':True},'NotebookSmoke02':{'canonicalMessage':'msg-2cd08be42b2b41ac9160593f5e185215','heldMiB':[4096,3072],'originalOwnerArchiveRequest':'msg-8d193f0e1620408581b9d1a0cb68019f','originalsLocated':'/mnt/development/projects/agent-evidence/cherri-native-recovery-870a6508/qa/bft05-preparation/notebook-smoke02-phase-reconciliation01/'}},
 'knownReportedClosureIsNotClaimedStillRunning':True,'allLiveCanonicalAndNewerCommitmentsAdditive':True,'sourceAndNativeBindingsUnbound':True,'MacCalls':0,'NativeExecutions':0,'grantsIssued':0,'bindingsIssued':0,
}
outputs.append(write(OUT/'CURRENT_MAC1_PHASE_AUTHORITY_NATIVE_R5.json',jsonbytes(authority)))
proof={
 'schema':'pinkha-original-native112-current-forecast-whole-inverse/5','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'preparer':AGENT,'operator':OPERATOR,'parent':PARENT,'parentTree':PARENT_TREE,
 'original':meta(SPECS['native_r4'][0],raw['native_r4']),'candidate':outputs[0],
 'singleReplacement':{'offset':old.index(old_literal),'old':old_literal,'new':new_literal,'occurrences':1,'wholeForwardEqual':old.replace(old_literal,new_literal,1)==new,'wholeInverseEqual':new.replace(new_literal,old_literal,1)==old},
 'all34OriginalTopLevelFunctionsByteExact':True,'all35IncludingNestedFunctionsByteExact':True,'topLevelFunctionNames':[x[0] for x in top_old],'allFunctionNamesIncludingNested':[x[0] for x in all_old],
 'fourOriginalPinkhaRowsByteExact':True,'allOtherASTNodesAndFullTextExact':True,'onlyChangedASTNode':'announced value; current foreign forecasts, with conservative unqualified Cherri/Notebook holds',
 'originalHelperMatchingAndMaxDifferenceAccountingUnchanged':True,'foreignForecastsRemainAdditionalToOriginalCanonicalAccounting':True,
 'originalLimits':r4inv['originalLimits'],'originalWholeDiskMiB':2560,'originalSourceBodySHA256':'b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52',
 'RootContinuingSourceMiB':[256,256],'teamContinuingSourceMiB':[544,1024],'NativeAdditionalNotAllocatedMiB':[2560,2048],
 'diagnosticProcessPlanningOnly':{'foreignRows':10,'perForeignRow':4,'totalForeign':40,'ownerIssued':False,'newAdmissionGate':False,'allOriginalAdmissionAndProcessRuntimeChecksByteExact':True},
 'currentAuthority':outputs[1],'protectedOriginals':list(protected.values()),'protectedCount':len(protected),'protectedBytes':sum(x['bytes'] for x in protected.values()),'allProtectedCompleteBytesCheckedBeforeAndAfter':True,
 'sourceStageBindings':'UNBOUND','NativeGrant':'UNBOUND','bindingRequirement':'Root must first complete one fresh original source stage and independent successful terminal closure, then bind exact actual original paths/bytes/hashes and a separate fresh one-use Native grant. Historical placeholder paths remain byte exact, never an old NO_DISPATCH fallback.',
 'oldSourceR1R2R3NoDispatchAndConsumedGrantsPreserved':True,'MacCalls':0,'NativeExecutions':0,'SwiftCommands':0,'verdict':'UNBOUND_ORIGINAL_NATIVE112_FORECAST_SOURCE_PROPOSAL_ONLY',
}
outputs.append(write(OUT/'WHOLE_ORIGINAL_NATIVE112_FORECAST_INVERSE_R5.json',jsonbytes(proof)))
for name,key in [
 ('ROOT_SOURCE_REVIEW_R4.json','root_source_review'),
 ('ROOT_EXACT_CLOUD_PHASE_DISPOSITION_R1.json','root_cloud_review'),
 ('EXACT_VREADER_CURRENT_DF786_MAC2_HOST_DISPOSITION_R1.json','vreader_host_proof'),
 ('EXACT_LORVEX_ROOT950_TRANSFER_DISPOSITION_R1.json','lorvex_transfer_proof'),
 ('SOURCE_CURRENT_MAC1_PHASE_AUTHORITY_R6.json','current_source_forecasts'),
 ('ROOT_NATIVE_ALIAS_SOURCE_REVIEW_R3.json','root_alias_review'),
]:
 outputs.append(write(OUT/name,raw[key]))
entry={
 'schema':'pinkha-original-native112-current-forecast-review-entry/5','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'preparer':AGENT,'operator':OPERATOR,'parent':PARENT,'parentTree':PARENT_TREE,'sourceProposalPublicLeaf':SOURCE_LEAF,
 'controller':outputs[0],'wholeInverse':outputs[2],'currentPhaseAuthority':outputs[1],
 'originalR4Entry':meta(SPECS['native_r4_entry'][0],raw['native_r4_entry']),'originalR4Inverse':meta(SPECS['native_r4_inverse'][0],raw['native_r4_inverse']),
 'rootAliasSourceReview':meta(SPECS['root_alias_review'][0],raw['root_alias_review']),
 'unchangedTopLevelFunctions':34,'unchangedFunctionsIncludingNested':35,'unchangedNativeMethods':112,
 'sourceStageBindings':'UNBOUND','NativeGrant':'UNBOUND','RootContinuingSourceMiB':[256,256],'NativeAdditionalNotAllocatedMiB':[2560,2048],
 'allOriginalResourceLeaseCapacityProcessRAMTimeDiskGuardsUnchanged':True,
 'NotebookAndCherriHeldMiBEach':[4096,3072],'allCurrentCanonicalAndNewerCommitmentsAdditional':True,
 'rootBindingRequired':'Actual fresh original source stage and independent successful terminal must precede exact Native binding. Source review is not a grant, dispatch or acceptance.',
 'MacCalls':0,'NativeExecutions':0,'SwiftCommands':0,'privateRawPublished':False,
 'qualification':'UNBOUND_ORIGINAL_NATIVE112_FORECAST_SUCCESSOR_PENDING_ROOT_INDEPENDENT_REVIEW_AND_ACTUAL_SOURCE_SUCCESS',
}
outputs.append(write(OUT/'NATIVE112_CURRENT_FORECAST_ENTRY_R5.json',jsonbytes(entry)))
readme=(
 '# Original Native112: current forecast successor R5\n\n'
 'This isolated UNBOUND source proposal descends normally from '+PARENT+'. It performs no Mac operation, source preparation, Swift execution or Native run.\n\n'
 'Exactly one announced forecast literal changes. The complete forward/inverse proof restores the R4 controller byte for byte. All 34 top-level functions and the original nested function remain byte exact; every other AST node and every byte outside the literal are unchanged. The four original Pinkha source rows remain byte exact. Root source256/256 stays separate from additional proposed Native2560/2048. The complete112-method original scope, active logical AND allocated2GiB/whole2.5GiB disk caps, OS floors, resource/lease/process guards and original1200/180/600/1500/1530 bounds are unchanged.\n\n'
 'The ten foreign rows carry the separately reviewed source forecast evidence: scoped old SDK disposition; explicit current VReader Mac2 binding with retained Mac1 metadata; exact Lorvex950 ended transport; exact Cloud full-phase closure preserving its failure and Core NOT_REACHED; and all unchanged legacy/GSD/Shortcuts/Native rows. Current Cherri BFT05 and Notebook smoke02 remain held at4GiB/3GiB each while complete original phase qualifications remain pending. Their later reported closures do not become owner-wide releases or claims that work is still running. Distinct newer phases and canonical records remain additive.\n\n'
 'All process counts added to foreign rows are explicitly Root diagnostic planning values, not owner-issued reservations or admission gates. Original matching and max-difference accounting remain exact, including conservative double reservation when foreign canonical leases do not match the original Pinkha-only matcher.\n\n'
 'Root alone may bind an actual fresh successful original source receipt and independent terminal closure, refresh commitments, and issue a separate one-use Native grant. Historical placeholder paths and old NO_DISPATCH receipts do not authorize a fallback. This package claims source conservation only; no Native or product acceptance.\n'
).encode()
outputs.append(write(OUT/'README.md',readme))
for spec in SPECS.values():exact(spec)
for item in protected.values():exact((pathlib.Path(item['path']),item['bytes'],item['sha256']))
print(json.dumps({'directory':str(OUT),'outputs':outputs,'disposition':entry['qualification'],'wholeInverseOperations':1,'functionsTopLevel':34,'functionsIncludingNested':35,'protectedCount':len(protected),'protectedBytes':sum(x['bytes'] for x in protected.values()),'foreignRows':10,'NotebookAndCherriHeldMiBEach':[4096,3072],'RootSourceMiB':[256,256],'NativeAdditionalNotAllocatedMiB':[2560,2048],'MacCalls':0,'NativeExecutions':0}))
