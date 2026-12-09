#!/usr/bin/env python3
"""Author an UNBOUND forecast-only child of exact source R4. No source-stage or Native invocation."""
import ast
import copy
import datetime
import hashlib
import json
import pathlib

B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3'
OLD=D/'core112-source-stage-r4-template'
OUT=D/'core112-source-r4-forecast-refresh-r1'
AGENT='agent-0db136745c644c7385a477fb533ca4a9'
PARENT='d3730705183ec64104bfa7d5ff0c94c3990b12ca'
PARENT_TREE='1fd7ac35425a91037d7d648e9cfea545e17b5ec2'
MIB=1024**2
ROOT_REVIEW=(B/'root-core112-original-source-r4-independent-review-r1/ROOT_SOURCE_REVIEW_R4.json',23785,'78348d8bd3bbc5582a1f3031a9e59bc2512b678fc1fe0daf7f2b21ce5218fb8c')
CLOUD_REVIEW=(B/'root-exact-cloud-full4da-completed-phase-review-r1/ROOT_EXACT_PHASE_DISPOSITION_R1.json',5084,'fd5291b14b9e28817d5ae182663eb5a3a13a16d4fd6c2e336ad2f866a835a4ef')
VREADER_PROOF=(D/'exact-vreader-current-df786-mac2-host-disposition-r1/EXACT_VREADER_CURRENT_DF786_MAC2_HOST_DISPOSITION_R1.json',8307,'abb8a564cf15867718d540c15eb72847f35f9216656675e10894c7ce0bbed288')
LORVEX_PROOF=(D/'exact-lorvex-root950-closed-transport-disposition-r1/EXACT_LORVEX_ROOT950_TRANSFER_DISPOSITION_R1.json',5822,'67f6dda772904e5b66e9798cbfb53c21b290dd09d899f70e2ea62b2de0fbc953')
INBOX=(D/'source-r4-forecast-refresh-preauthor-inbox-1796790245.private.json',63078,'0939ba025ce1fd8460c2a044a246e8660e9286b5639ca189b4920d0c99ce06fa')
CHERRI_STAGE=(pathlib.Path('/mnt/development/projects/agent-evidence/cherri-native-recovery-870a6508/qa/bft05-preparation/peer-controls-stage05.json'),5896,'6ae0959197199830f68ada42f49a7dde371c48c288b57252af9d7c93bee109d8')
CHERRI_BFT=(pathlib.Path('/mnt/development/projects/agent-evidence/cherri-native-recovery-870a6508/qa/bft05-preparation/peer05-build.json'),8362,'09531a9d169a7ed8b5e33be97fa29f438901793f569f5a692ba9b2a1076f3d76')
SOURCE=(OLD/'source-stage/source-full-package-freeze-r4.py',96109,'2ed14e9fbe86b2b7e9708dc0a7bd9604e6231c1b4c8a1a548b616f3a1a5f8a09')
LAUNCHER=(OLD/'source-stage/launch-source-full-package-freeze-r4.py',5755,'31d957b5a556bd2023a4380dd7c12eacbd4bf8241a5535782db7f9f2ed75005c')
BODY=(OLD/'source-stage/source-full-package-freeze-r4-body.py',8688,'b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52')
READER=(OLD/'source-terminal/source-independent-read-r4.py',7375,'73844f8724f2d2d82c76bdfaaa9f7a727126ad56b3850fdab04fe988ae9ac22e')
OUTER=(OLD/'source-terminal/launch-source-independent-read-r4.py',8323,'1ed1ae14f23c86beb83910d35da91aa74686566807c3b17d67536bbad5aa710f')
def require(v,why):
 if not v:raise AssertionError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def metadata(path,raw):
 return {'path':str(path),'bytes':len(raw),'sha256':sha(raw),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def exact(spec):
 path,size,digest=spec
 s1=path.stat();raw=path.read_bytes();s2=path.stat()
 require((s1.st_dev,s1.st_ino,s1.st_size,s1.st_mtime_ns,s1.st_ctime_ns)==(s2.st_dev,s2.st_ino,s2.st_size,s2.st_mtime_ns,s2.st_ctime_ns),'original changed during complete read: '+str(path))
 require(len(raw)==size and sha(raw)==digest,'full original mismatch: '+str(path))
 return raw
def write(path,raw):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw)
 require(path.read_bytes()==raw,'complete output readback mismatch')
 return metadata(path,raw)
def jsonbytes(obj):return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
def functions(src):
 return [(n.name,ast.get_source_segment(src,n)) for n in ast.walk(ast.parse(src)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def assigned(tree,name):
 return [n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
def whole_change(label,old,new,old_text,new_text,old_path,new_path):
 require(old.count(old_text)==1 and new.count(new_text)==1,label+' replacement occurrence differs')
 require(old.replace(old_text,new_text,1)==new and new.replace(new_text,old_text,1)==old,label+' complete forward/inverse differs')
 return {'label':label,'original':metadata(old_path,old.encode()),'candidate':metadata(new_path,new.encode()),'operations':[{'old':old_text,'new':new_text,'count':1}],'wholeForwardExact':True,'wholeInverseExact':True}
rrraw=exact(ROOT_REVIEW);crraw=exact(CLOUD_REVIEW);vrraw=exact(VREADER_PROOF);lrraw=exact(LORVEX_PROOF)
rr=json.loads(rrraw);cr=json.loads(crraw);vr=json.loads(vrraw);lr=json.loads(lrraw)
require(rr['sourcePublicLeaf']==PARENT and rr['sourcePublicTree']==PARENT_TREE and rr['verdict']=='SOURCE_CLEAR_ONLY_UNBOUND_NOT_A_GRANT_OR_DISPATCH','Root R4 review not bound to exact parent')
require(rr['allFiveWholeForwardInverseBodiesExact'] is True and rr['all42ProtectedOriginalsCheckedBeforeAndAfter'] is True and rr['allEightTerminalBindingsUnbound'] is True,'Root original review incomplete')
require(vr['disposition']=='QUALIFIED_CURRENT_PHASE_MAC2_HOST_BINDING_ONLY' and lr['disposition']=='QUALIFIED_EXACT_ENDED_TRANSPORT_FUTURE_FORECAST_ONLY','scoped proof qualification missing')
require(cr['ownerWideRelease'] is False and cr['sourceOrNativeExecution'] is False and cr['resultPreserved']['core']=='NOT_REACHED','Cloud exact original failure/custody scope changed')
protected=rr['protectedOriginals']
require(len(protected)==42,'Root protected original inventory differs')
for item in protected:exact((pathlib.Path(item['path']),item['bytes'],item['sha256']))
source=exact(SOURCE).decode();launcher=exact(LAUNCHER).decode();body=exact(BODY);reader=exact(READER).decode();outer=exact(OUTER).decode()
messages={m['id']:m for m in json.loads(exact(INBOX))['messages']}
ch_stage=json.loads(exact(CHERRI_STAGE));ch_bft=json.loads(exact(CHERRI_BFT))
oldmid='msg-83a65a6160d245a89350bdbc1dcb81d4'
newmid='msg-3b8c0692d2864270b7722ff8d2ef70d4'
for mid in [oldmid,newmid]:
 m=messages[mid]
 require(m['sender']=='agent-b467695f097a483b80fa017c6df5d4d3' and m['principal']=='sentinelx' and m['project']=='Cherri P10R15','current Cherri owner authority differs')
require(ch_stage['own']=={'phase':'controls-stage05','diskBytes':16*MIB,'RSSBytes':256*MIB,'wholeSeconds':120},'earlier exact control-stage declaration differs')
require(ch_bft['own']=={'phase':'candidate-build05','diskBytes':4096*MIB,'RSSBytes':3072*MIB,'wholeSeconds':2040},'NEW exact BFT declaration differs')
require(ch_bft['source']=='82518d38a9c62047f042545a7f772564548f077e' and ch_bft['pairedHosts'][0]['host']=='109bcd84-6a7a-475f-9c53-0cf427912d04','NEW original BFT host/source binding differs')
require(messages[newmid]['reference']==str(CHERRI_BFT[0]) and 'own hard cap4GiB disk/3GiB RSS' in messages[newmid]['body'],'NEW authentic commitment and original scope differ')
tree=ast.parse(source);nodes=assigned(tree,'peers')
require(len(nodes)==1,'source has no unique original forecast literal')
node=nodes[0];oldsegment=ast.get_source_segment(source,node);peers=ast.literal_eval(node.value)
require(len(peers)==14 and len({p['agent_id'] for p in peers})==14,'original source forecast cardinality differs')
current=copy.deepcopy(peers)
vid='agent-3a8441596cd949fbb0e97afcb4182284';lid='agent-0a4c9cd75a24461a93dfcc444ea6f39f';cid='agent-b467695f097a483b80fa017c6df5d4d3'
for row in current:
 if row['agent_id']==vid:
  require((row['disk'],row['memory'])==(2048*MIB,2048*MIB),'old VReader provisional row differs')
  row.update(disk=128*MIB,memory=256*MIB,owner='VReader current DF786 boot6414 and manual e06d are explicitly Mac2 in complete original INDEX/hostname/leases/paired resource receipts, qualified abb8a564. Retire only Root provisional possible-Mac1 2/2; retain Root Mac1 metadata128/256. Original manual FAILED0/1/0, closure_pending=true, Booted allocation4602314752 and no-all-descendants caveat remain unchanged. Later Mac2 media phase is distinct; all canonical/new commitments additive; no owner-wide release')
 elif row['agent_id']==lid:
  require((row['disk'],row['memory'])==(128*MIB,512*MIB),'old Lorvex transport row differs')
  row.update(disk=128*MIB,memory=256*MIB,owner='LorvexRoot exact950 transport8fa739 ended under original d45/d11/28c1 plus sourcea084 and authentic ab22/7e606; all six originals qualified67f6dda7, nine natural0 and exact ten recorded PID/groups absent twice. Only ended transport128/512 reverts to original standing metadata128/256, not additive. Later Oracle archive/ASC phases separate; retained source/cache/custody and all canonical/new commitments remain')
 elif row['agent_id']==cid:
  require((row['disk'],row['memory'])==(64*MIB,256*MIB),'old Cherri metadata row differs')
  row.update(disk=4096*MIB,memory=3072*MIB,owner='Cherri original controls-stage05 was16MiB/256MiB under prior Root metadata64/256 planning; fresh authentic3b8c0692 and complete peer05-build09531a9d now commit ONE NEW Mac1 BFT05 exact82518, hard4096MiBdisk/3072MiBRAM/2040s. Retain current full BFT envelope instead of freezing earlier metadata/control-stage forecast. Original sourceadvance9596/77a7 reported closed; no independent release inferred from that notice. Legacy870a and all canonical/new commitments remain additive; Mac2 unit45 distinct')
changed=[i for i,(a,b) in enumerate(zip(peers,current)) if a!=b]
require(changed==[5,9,12] and peers[:4]==current[:4],'only requested three future forecast rows may change')
notebook=[r for r in current if r['agent_id']=='agent-909a672d40124db9ad061fc035e0cea6']
require(len(notebook)==1 and (notebook[0]['disk'],notebook[0]['memory'])==(4096*MIB,3072*MIB),'Notebook new4/3 must remain held')
newsegment='peers='+repr(current)
require(source.count(oldsegment)==1,'complete original forecast segment not unique')
newsource=source.replace(oldsegment,newsegment,1)
newtree=ast.parse(newsource)
masked_old=copy.deepcopy(tree);masked_new=copy.deepcopy(newtree)
assigned(masked_old,'peers')[0].value=ast.Constant(value='EXACT_FORECAST_ONLY_MASK')
assigned(masked_new,'peers')[0].value=ast.Constant(value='EXACT_FORECAST_ONLY_MASK')
require(ast.dump(masked_old,include_attributes=False)==ast.dump(masked_new,include_attributes=False),'nonforecast AST changed')
require(functions(source)==functions(newsource) and len(functions(source))==8,'original eight complete functions changed')
require(source.count(body.decode())==newsource.count(body.decode())==1,'complete original indented body embedding changed')
require('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4' in newsource,'original UNBOUND R4 grant placeholder missing')
require(source.count('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4')==newsource.count('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4'),'R4 allocation namespace changed')
newsha=sha(newsource.encode())
require(launcher.count(SOURCE[2])==1,'original launcher source hash not unique')
newlauncher=launcher.replace(SOURCE[2],newsha,1)
require(functions(launcher)==functions(newlauncher) and len(functions(launcher))==4,'original four launcher functions changed')
require(len(functions(reader))==2 and len(functions(outer))==4,'original terminal function counts differ')
ast.parse(newlauncher)
controller_path=OUT/'source-stage/source-full-package-freeze-r4.py'
launcher_path=OUT/'source-stage/launch-source-full-package-freeze-r4.py'
chains=[
 whole_change('source_peer_literal_only',source,newsource,oldsegment,newsegment,SOURCE[0],controller_path),
 whole_change('dependent_launcher_hash_only',launcher,newlauncher,SOURCE[2],newsha,LAUNCHER[0],launcher_path),
]
outputs=[]
outputs.append(write(controller_path,newsource.encode()))
outputs.append(write(launcher_path,newlauncher.encode()))
for name,spec,raw in [
 ('ROOT_SOURCE_REVIEW_R4.json',ROOT_REVIEW,rrraw),
 ('ROOT_EXACT_CLOUD_PHASE_DISPOSITION_R1.json',CLOUD_REVIEW,crraw),
 ('EXACT_VREADER_CURRENT_DF786_MAC2_HOST_DISPOSITION_R1.json',VREADER_PROOF,vrraw),
 ('EXACT_LORVEX_ROOT950_TRANSFER_DISPOSITION_R1.json',LORVEX_PROOF,lrraw),
]:
 outputs.append(write(OUT/name,raw))
authority={
 'schema':'pinkha-core112-source-r4-current-forecast-authority/1','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'worker':AGENT,'source_parent':PARENT,'source_parent_tree':PARENT_TREE,'parent_root_review':metadata(ROOT_REVIEW[0],rrraw),
 'fresh_authority_private':metadata(INBOX[0],exact(INBOX)),
 'fresh_asana_task':'1221303401646437','fresh_asana_modified_at':'2026-12-09T04:14:41.208Z',
 'fresh_git_ref_verified':PARENT,'new_scope':'GCP source-only forecast author; Root sole binder/operator',
 'forecast_rows':current,'four_original_pinkha_source_rows_unchanged':True,
 'changed_agent_ids':[vid,lid,cid],
 'qualified_phase_dispositions':[metadata(VREADER_PROOF[0],vrraw),metadata(LORVEX_PROOF[0],lrraw),metadata(CLOUD_REVIEW[0],crraw)],
 'new_cherri_commitment':{'message_id':newmid,'original_control_stage':metadata(CHERRI_STAGE[0],exact(CHERRI_STAGE)),'original_current_build_forecast':metadata(CHERRI_BFT[0],exact(CHERRI_BFT)),'current_disk_bytes':4096*MIB,'current_ram_bytes':3072*MIB,'source':'82518d38a9c62047f042545a7f772564548f077e','earlier_control_stage_bytes_and_ram':[16*MIB,256*MIB],'earlier_root_metadata_planning_bytes_and_ram':[64*MIB,256*MIB],'new_full_build_forecast_retained':True,'native_product_acceptance':False},
 'notebook_new_4gib_3gib_retained':True,
 'notebook_closure_notice_from_other_owner_not_consumed':'peer05-build references reconciliationac9e, RESULT3c739 and PHYSICALc3a1; exact originals not independently qualified by this worker; no reduction',
 'later_vreader_media_notice_separate':'msg-b92dabe0b87a41d5b5c85327ab198aa0 explicitly Mac2; exact earlier manual lease and failure not rewritten; no owner-wide release',
 'canonical_leases_and_fresh_stage_admission_additive':True,
 'source_r4_namespace_and_unbound_placeholder_unchanged':True,'source_r3_consumed_no_dispatch_preserved':True,
 'mac_operations':0,'native_runs':0,'bindings_issued':0,'grants_issued':0,
}
outputs.append(write(OUT/'CURRENT_MAC1_PHASE_AUTHORITY_R6.json',jsonbytes(authority)))
proof={
 'schema':'pinkha-core112-source-r4-forecast-only-whole-inverse/1','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'worker':AGENT,
 'parent':PARENT,'parent_tree':PARENT_TREE,'chains':chains,'operation_counts':[1,1],
 'original_eight_stage_functions_byte_exact':True,'original_four_launcher_functions_byte_exact':True,
 'all_other_stage_ast_nodes_and_full_text_unchanged':True,'all_other_launcher_full_text_unchanged':True,
 'all_cfg_and_313_inputs_26_contracts_frozen_source8f9_unchanged':True,'original_indented_body':metadata(BODY[0],body),'original_body_single_complete_embedding_exact':True,
 'original_terminal_reader':metadata(READER[0],reader.encode()),'original_terminal_outer':metadata(OUTER[0],outer.encode()),'terminal_2_4_functions_and_eight_unbound_fields_unchanged':True,
 'original_r4_grant_placeholder_and_receipt_namespaces_unchanged':True,
 'source_limits_unchanged':{'stage_disk_mib':64,'stage_ram_mib':256,'root_disk_ram_mib':[256,256],'team_disk_ram_mib':[544,1024],'seconds':[150,180,210,240]},
 'all_native_caps_and_tests_unchanged':rr['originalSourceAndNativeLimits']['native'],
 'exact_changed_row_indexes':changed,'unchanged_row_indexes':[i for i in range(14) if i not in changed],
 'protected_originals':protected,'protected_count':42,'protected_original_bytes':sum(x['bytes'] for x in protected),'protected_complete_before_after_checks':True,
 'root_review_copies_byte_exact':[metadata(ROOT_REVIEW[0],rrraw),metadata(CLOUD_REVIEW[0],crraw)],
 'proposal_unbound':True,'grant_or_binding_issued':False,'mac_operations':0,'native_runs':0,
 'launcher_template_note':'Only dependent controller hash changes. Original BASE remains the R4 template namespace; Root must bind the owned bound output location and new one-use grant separately. Do not execute this UNBOUND template.',
}
outputs.append(write(OUT/'whole-source-r4-forecast-refresh-r1-inverse.json',jsonbytes(proof)))
entry={
 'schema':'pinkha-core112-source-r4-forecast-refresh-entry/1','state':'UNBOUND_SOURCE_PROPOSAL_REQUIRES_INDEPENDENT_REVIEW_AND_FRESH_ROOT_BINDING',
 'worker':AGENT,'parent_commit':PARENT,'parent_tree':PARENT_TREE,
 'new_controller':outputs[0],'new_launcher':outputs[1],
 'same_unbound_grant_placeholder':'UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4',
 'same_original_r4_namespaces':True,'body_and_terminal_controls':'Use unchanged original source R4 files at '+str(OLD),
 'whole_inverse':outputs[-1],'authority':outputs[-2],
 'root_safe_reviews_copied_unchanged':outputs[2:4],
 'phase_proofs_copied_unchanged':outputs[4:6],
 'native_source_scope':{'source':'8f9a623294a98d8f1779e1c0ba721e0eebd84651','inputs':313,'contracts':26,'genuine_test_methods':112,'tests_run':0},
 'source_caps_unchanged':[64,256,150,180,210,240],'root_source_allocation_unchanged':[256,256],'team_source_allocation_unchanged':[544,1024],
 'binding_operator':'agent-47d24eb4e77347f6a89ad79ed46edd17','no_native_grant':True,'no_source_prepared_claim':True,
 'public_owner_raw':False,'historical_r1_r2_r3_no_dispatch_and_consumed_grants_preserved':True,
}
outputs.append(write(OUT/'DELIVERY_ENTRY_R4_FORECAST_REFRESH_R1.json',jsonbytes(entry)))
readme=(
 '# Original Core112 source R4: current forecast-only successor\n\n'
 'This separate UNBOUND source proposal is a normal child of '+PARENT+'. It preserves the existing R4 receipt namespace and grant placeholder. It creates no grant, source preparation or Native invocation.\n\n'
 'The complete source controller changes only one peer forecast literal. The launcher changes only that controller SHA256. The inverse proof restores both complete originals byte for byte. All 8 stage and 4 launcher functions, every other AST node, the exact 8,688-byte b364 body, all 313 inputs and 26 contracts, all source/Native caps, the 2+4 terminal functions and their eight UNBOUND fields remain unchanged.\n\n'
 'Current forecast changes:\n\n'
 '- VReader: complete current DF786 original receipts bind the boot/manual phases to Mac2. Only the Root provisional possible-Mac1 2/2 row returns to Mac1 metadata 128/256. The original manual failure, closure_pending=true, Booted simulator and retained allocation remain immutable.\n'
 '- Lorvex Root: all six original transfer bodies qualify the exact ended 8fa739 phase. Its 128/512 row returns to the owner-declared standing metadata 128/256. Source/archive custody and later phases remain separate.\n'
 '- Cherri: the earlier controls-stage declaration was 16/256 under prior Root metadata planning 64/256. A newer authentic commitment and complete original peer05-build now require the full Mac1 BFT05 4096/3072 envelope. This proposal retains that newer commitment. It makes no build or test PASS claim.\n'
 '- Notebook NEW 4/3 stays held. Another owner references a closure reconciliation, but this worker has not qualified those original closure files.\n\n'
 'All canonical and newly declared commitments remain additive under the original helper. Historical NO_DISPATCH receipts and consumed grants are unchanged. The copied Root source R4 and Cloud phase reviews are exact original bytes. Private owner raw receipts, inbox and host information remain in GCP; public proofs provide locators and hashes.\n\n'
 'Root must independently review this delta, refresh commitments, bind a genuinely new one-use source grant and satisfy original live admission before the one original source operation. Actual successful source preparation and independent terminal closure are prerequisites for a separate Native binding.\n'
).encode()
outputs.append(write(OUT/'README.md',readme))
for spec in [ROOT_REVIEW,CLOUD_REVIEW,VREADER_PROOF,LORVEX_PROOF,INBOX,CHERRI_STAGE,CHERRI_BFT,SOURCE,LAUNCHER,BODY,READER,OUTER]:exact(spec)
for item in protected:exact((pathlib.Path(item['path']),item['bytes'],item['sha256']))
print(json.dumps({'directory':str(OUT),'disposition':'SOURCE_FORECAST_ONLY_UNBOUND','outputs':outputs,'changed_rows':changed,'functions':[8,4,2,4],'protected_original_count':42,'protected_original_bytes':sum(x['bytes'] for x in protected),'whole_inverse_operation_counts':[1,1],'mac_operations':0,'native_runs':0}))
