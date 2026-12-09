#!/usr/bin/env python3
"""Qualify the exact archived current VReader host binding; no Mac or original controller execution."""
import ast
import datetime
import hashlib
import json
import pathlib

D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3')
R=pathlib.Path('/mnt/development/projects/vreader-wave4-continuation-2c29b841/coordination/63774-manual-ui-and-boot-actual-v001')
OUT=D/'exact-vreader-current-df786-mac2-host-disposition-r1'/'EXACT_VREADER_CURRENT_DF786_MAC2_HOST_DISPOSITION_R1.json'
AGENT='agent-0db136745c644c7385a477fb533ca4a9'
OWNER='agent-3a8441596cd949fbb0e97afcb4182284'
CONV='conv-2c29b841b0974da0a8d3f05412071897'
HOST='b9c3396a-d75c-4700-870e-9cb7387c97ae'
HOST_ID='host_a7a5c99a2800101b'
DEVICE='DF786565-3E4C-40C4-B028-30C1B706D053'
WORK='/Users/m1/builds/vreader-native-acceptance-2c29b841-mac2-20261207'
LEASE='/Users/m1/.local/state/mac-storage/leases/vreader-simulator-2c29b841-mac2-20261207.json'
MIB=1024**2
EXPECTED=[
 ('INDEX.json',8878,'7a89ccfaf9be96fde6b350086194f7891f787e19c30f0368539af5684982a00f'),
 ('boot-v3/BOOT.json',8362,'c8c61a975de647c8b451bd36981d6149780126c63c8a893c045748850aeb0b48'),
 ('boot-v3/ROOT-PHYSICAL-CLOSURE.json',2085,'907499e2ef2492c0b71b4df13636bab50e8f38c477542de007287f77c98b7057'),
 ('boot-v3/owner-lease-after-boot.json',3215,'031ade91811a1cd92e2c898b4eb9d550aa18a9b21961e53841d351b01f33b367'),
 ('manual/run.json',9656,'1b84cea3d9913927ab58ef6cec50f239211ab06fbdf5d0c2971ba959013ef01a'),
 ('manual/owner-lease-after-native.json',3061,'bac5eba3e19f2d48abaced26cee27c1063bd11526ff56273902022da00c3e5a6'),
 ('manual/ROOT-PHYSICAL-CLOSURE.json',2132,'5d2c0ec853fcf2173d78cfac6fff8d0f0cbfb8e5fcd913c32c385c87c3642da4'),
 ('manual/summary.json',1796,'f84beebfd812bea1f76ad852a7bd4211c9a6d11ff05c86a89c7d03fd12b1fe52'),
 ('manual/tests.json',2590,'9d447b8cdbf44e2195675e01456f7d31c3d2e05515f374ef900d322a01945c9a'),
 ('manual/STAGE.json',546,'6dedd2369db91ed7fcdec21d0f53de7d5ac3dcec08432b582780909b8939b214'),
 ('manual/resource-admission.json',119269,'78c0dd11ef3ab63aa4189cdbd0d0a2905da998b82c6657f1c6660b7580d07ede'),
 ('manual/root-os-margin.json',195,'fae35722396f3e8a9768e1c51d14f7617c8840385bdb303e0ad6ba17382c367c'),
]
AUTH=D/'exact-current-phase-qualification-inbox-1796789988.private.json'
def require(v,why):
 if not v:raise AssertionError(why)
def read_exact(path,size,sha):
 before=path.stat();raw=path.read_bytes();after=path.stat()
 require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'original changed during full read: '+str(path))
 require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha,'complete original bytes/hash differ: '+str(path))
 return raw
raw={n:read_exact(R/n,size,sha) for n,size,sha in EXPECTED}
docs={n:json.loads(b) for n,b in raw.items()}
index=docs['INDEX.json'];boot=docs['boot-v3/BOOT.json'];bc=docs['boot-v3/ROOT-PHYSICAL-CLOSURE.json'];bl=docs['boot-v3/owner-lease-after-boot.json']
run=docs['manual/run.json'];ml=docs['manual/owner-lease-after-native.json'];mc=docs['manual/ROOT-PHYSICAL-CLOSURE.json'];summary=docs['manual/summary.json'];tests=docs['manual/tests.json'];stage=docs['manual/STAGE.json'];admission=docs['manual/resource-admission.json'];margin=docs['manual/root-os-margin.json']
messages={m['id']:m for m in json.loads(read_exact(AUTH,61892,'f026511aff9c7be5aa3ed28e72654f6ea697ec8def14bb647cd69b49ee9d86f1'))['messages']}
ids=['msg-6414a4bed40b41eba85620b657a5fe26','msg-e06d205e042249a2a6ecd3317d2f1100','msg-8cca9b37c3854416a523eadb1fbf988d']
for mid in ids:
 m=messages[mid]
 require(m['sender']==OWNER and m['principal']=='sentinelx' and m['project']=='VReader' and m['reference']==CONV,'current original owner authority differs')
require('BOOTc8c61a' in messages[ids[1]]['body'] and 'physical907499' in messages[ids[1]]['body'] and 'msg-6414a4' in messages[ids[1]]['body'],'current boot phase not cross-bound by owner')
require(EXPECTED[6][2] in messages[ids[2]]['body'] and 'msg-e06d205' in messages[ids[2]]['body'],'current manual physical result not cross-bound by owner')
require(index['schema']=='vreader-immutable-exact-native-and-boot-mirror/1' and index['source_host_id']==HOST_ID and index['source_hostname']==HOST and index['source_root']==WORK and index['device']==DEVICE,'original mirror host/device binding differs')
require(index['file_count']==len(index['files'])==23 and index['original_run_and_lease_bytes_preserved'] is True and index['all_descendants_claim'] is False,'original mirror scope differs')
indexfiles={x['relative_path']:x for x in index['files']}
require(len(indexfiles)==23,'mirror relative paths are not unique')
for n,size,sha in EXPECTED[1:]:
 ent=indexfiles[n]
 require(ent['bytes']==size and ent['sha256']==sha,'complete selected receipt not bound to original index: '+n)
 require(ent['source_path']==LEASE if 'owner-lease-' in n else ent['source_path'].startswith(WORK+'/'),'original source path is not bound to exact Mac2 workspace/lease: '+n)
for lease in [boot['lease_before'],bl,ml]:
 require(lease['host']==HOST and lease['workspace']==WORK and lease['simulator_udid']==DEVICE and lease['owner']==CONV,'complete original lease host/device/owner mismatch')
 require(lease['run']=='chat-a259687fe17d448caf119b65de6928c5','original owner run differs')
 require(lease['allocated_disk_bytes']==4602314752 and lease['allocated_disk_breakdown']=={'simulator':3297878016,'workspace':1304436736},'retained original allocation differs')
require(boot['owner']==CONV and boot['udid']==DEVICE and boot['pid']==18749 and boot['state']=='OWNED_IPAD_BOOT_READY' and boot['signals']==0 and boot['native_tests_run'] is False and boot['boot_commands_returned'] is True,'original boot result differs')
require(boot['lease_after_sha256']==EXPECTED[3][2]==bc['lease_sha256'],'boot complete after-lease cross-binding differs')
require(bc['boot_sha256']==EXPECTED[1][2] and bc['native_acceptance'] is False and bc['owner']==CONV,'original boot physical binding differs')
require(boot['device_before']['state']=='Shutdown' and boot['device_after']['state']=='Booted' and boot['device_after']['udid']==DEVICE,'original boot device transition differs')
commands=boot['commands']
require(len(commands)==5 and [x['pid'] for x in commands]==[18750,18751,18785,18844,18948] and all(x['returncode']==0 for x in commands),'complete recorded boot commands differ')
require(commands[0]['argv']==['/bin/hostname'] and commands[0]['stdout'].strip()==HOST,'actual original hostname command does not bind Mac2')
require(commands[2]['argv']==['/usr/bin/xcrun','simctl','boot',DEVICE] and commands[3]['argv']==['/usr/bin/xcrun','simctl','bootstatus',DEVICE,'-b'],'original exact device boot commands differ')
require(boot['strict_boot_admission']['own_disk_bytes']==boot['strict_boot_admission']['own_memory_bytes']==2048*MIB,'original current boot budget differs')
knownboot=[18748,18749,18750,18751,18785,18844,18948]
require(bc['known_pids']==knownboot and len(bc['observations'])==2 and bc['signals']==0,'boot known-process closure scope differs')
for obs in bc['observations']:
 require([x['pid'] for x in obs['rows']]==knownboot and all(x['rc']==1 and x['stdout']=='' for x in obs['rows']),'one exact original known boot PID not absent')
 require(boot['finished']<obs['at']<=bc['at'],'boot original closure chronology differs')
require(bl['state']==ml['state']=='root_owned_idle_booted' and bl['current_device_state']==ml['current_device_state']=='Booted','retained owned simulator state differs')
require(bl['pid'] is None and bl['child_pid'] is None and bl['closure_pending'] is False,'original boot after-lease differs')
require(ml['pid'] is None and ml['child_pid'] is None and ml['closure_pending'] is True and ml['last_phase_returncode']==1,'manual closure-pending flag or failure changed')
require(bl['estimate_incremental_bytes']==bl['estimate_incremental_memory_bytes']==ml['estimate_incremental_bytes']==ml['estimate_incremental_memory_bytes']==0,'original idle estimates differ; canonical bytes must remain unchanged')
require(stage['phase_commit']==ids[1] and stage['boot_physical_sha256']==EXPECTED[2][2] and stage['outer_pid']==20894 and stage['original_watchdog_seconds']==900,'exact manual stage/phase cross-binding differs')
require(run['owner']==CONV and run['udid']==DEVICE and run['owner_lease_path']==LEASE and run['whole_product_ready_path'].startswith(WORK+'/'),'manual original path/device/owner binding differs')
require(run['owner_lease_sha256']=='6534947fa6e7c9e164d37e8d5fb1d32f286de03e7ff67b2751b8f744080c8a4d' and run['owner_lease_sha256']!=EXPECTED[5][2],'running lease and after-lease must remain distinct')
require(run['state']=='completed' and run['returncode']==1 and run['native_dispatch_started'] is True and run['exact_one_test_passed'] is False and run['native_case_and_products_verified'] is False and run['release_acceptance'] is False,'manual failure or acceptance flags changed')
require(run['native_case_watchdog_seconds']==900 and run['watchdog_pid']==20935,'original manual bound/watchdog differs')
require(run['binary_sha256']==run['protected_product_hashes_after'] and len(run['binary_sha256'])==7,'recorded before/after seven-binary ledger differs')
require(run['ui_driver_source_manifest_sha256']=='19d4cd0d6facc0e045a69c4c070cf4a408b225f0be6a7cec6a64b23781015221' and run['whole_product_ready_sha256']=='c6092b3c55f53bb0fbb076b514c01030e50528ad3bebf7a82ff4ac54464bffa0','original product receipt bindings differ')
require(admission['admitted'] is True and len(admission['sample_metrics'])==2 and all(x['hostname']==HOST for x in admission['sample_metrics']),'both original resource observations do not bind Mac2')
require(admission['own_incremental_budget']=={'disk':1073741824,'memory':1073741824},'original manual budget differs')
require(admission['helper_sha256']=='2a04bb6e095dcbb067c4d2f0dc01942aeb27c051d7f61c914f83440177f141b5','original resource helper differs')
require(len(admission['retained_nonexecuting_records'])==703 and all(x['ownership_retained'] is True for x in admission['retained_nonexecuting_records']),'complete retained ownership ledger differs')
require(margin['admitted'] is True and margin['root_os_disk_reserve_bytes']==4294967296,'original additional OS guard differs')
require(mc['native_run_sha256']==EXPECTED[4][2] and mc['owner_lease_unchanged_sha256']==EXPECTED[5][2] and mc['summary_sha256']==EXPECTED[7][2] and mc['tests_sha256']==EXPECTED[8][2],'manual original physical cross-binding differs')
require(mc['job']=='job_7d6d56e32037' and mc['native_status']=='FAILED_0_PASS_1_FAIL_0_SKIP' and mc['known_processes_absent_twice'] is True,'manual original physical result differs')
require(mc['all_descendants_claim'] is False and mc['product_or_release_acceptance'] is False and mc['device_deliberately_booted'] is True and mc['foreign_process_or_lease_changes'] is False,'original physical scope/caveats changed')
knownmanual=set(map(str,[20894,20896,20935,20940,20942,21033,21109,21478]))
require(len(mc['samples'])==2,'manual original physical sample count differs')
for sample in mc['samples']:
 require(set(sample['known_pid_absence'])==knownmanual and all(v is True for v in sample['known_pid_absence'].values()) and sample['owned_pgid_or_exact_result_path_matches']==[],'manual exact known-PID/owned-group closure differs')
 require(run['completed_at']<sample['at']<=mc['at'],'manual physical chronology differs')
require(len(mc['cleanup'])==1,'manual original cleanup count differs')
cleanup=mc['cleanup'][0]
require(cleanup['rechecked_identity_equal'] is True and cleanup['signal']=='SIGTERM' and cleanup['scope']=='exact owned original watchdog orphan only','original exact orphan action differs')
require(cleanup['target']['pid']==20942 and cleanup['target']['pgid']==20894 and cleanup['target']['argv']==['sleep','900'] and cleanup['target']['uid']==501,'original exact orphan identity differs')
require(summary['result']=='Failed' and summary['passedTests']==0 and summary['failedTests']==1 and summary['skippedTests']==0 and summary['totalTestCount']==1,'original summary failure differs')
require(summary['devicesAndConfigurations'][0]['device']['deviceId']==DEVICE and tests['devices'][0]['deviceId']==DEVICE,'actual testcase device binding differs')
def leaves(x):
 if isinstance(x,dict):
  if x.get('nodeType')=='Test Case':yield x
  for v in x.values():yield from leaves(v)
 elif isinstance(x,list):
  for v in x:yield from leaves(v)
cases=list(leaves(tests))
require(len(cases)==1 and cases[0]['result']=='Failed' and cases[0]['nodeIdentifier']=='ReadrPDFReadingInterfaceTests/testPDFManualPresentationSurvivesReaderAndProcessReopen()','complete original test tree differs')
require('860.0, 258.0' in summary['testFailures'][0]['failureText'] and '860.0, 598.0' in summary['testFailures'][0]['failureText'],'original bounds assertion changed')
for n,size,sha in EXPECTED:read_exact(R/n,size,sha)
read_exact(AUTH,61892,'f026511aff9c7be5aa3ed28e72654f6ea697ec8def14bb647cd69b49ee9d86f1')
proof={
 'schema':'pinkha-exact-vreader-current-df786-mac2-host-disposition/1',
 'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'actual_worker':AGENT,'worker_run':'chat-cafe66b7766647a3a98bc61fd1bfee0d',
 'worker_scope':{'gcp_disk_limit_bytes':128*MIB,'gcp_ram_limit_bytes':128*MIB,'mac_operations':0,'native_runs':0,'original_controllers_executed':False},
 'disposition':'QUALIFIED_CURRENT_PHASE_MAC2_HOST_BINDING_ONLY',
 'complete_originals':[{'path':str(R/n),'bytes':size,'sha256':sha} for n,size,sha in EXPECTED],
 'complete_original_count':len(EXPECTED),'complete_original_bytes':sum(x[1] for x in EXPECTED),
 'mirror_selection':{'index_all_entries_read':23,'complete_selected_control_receipts_read':11,'all_23_mirrored_payloads_read':False,'ui_logs_attachments_media_and_binaries_read':False},
 'authority_snapshot_private':{'path':str(AUTH),'bytes':61892,'sha256':'f026511aff9c7be5aa3ed28e72654f6ea697ec8def14bb647cd69b49ee9d86f1'},
 'authentic_message_ids':ids,'original_owner':OWNER,'original_conversation':CONV,
 'exact_host_binding':{'host_id':HOST_ID,'hostname':HOST,'workspace':WORK,'owner_lease_path':LEASE,'device':DEVICE,'independent_original_bindings':['complete immutable index','actual BOOT /bin/hostname command','BOOT complete running lease snapshot','complete after-boot lease','complete after-manual lease','both original manual resource sample hostnames','manual stage/run/summary/test device and path bindings']},
 'original_outcomes':{'boot':'OWNED_IPAD_BOOT_READY','boot_finished':boot['finished'],'boot_physical':bc['at'],'boot_known_pids_absent_twice':knownboot,'manual':'FAILED_0_PASS_1_FAIL_0_SKIP','manual_completed':run['completed_at'],'manual_physical':mc['at'],'manual_known_pids_absent_twice':sorted(map(int,knownmanual)),'manual_owned_group':20894,'manual_original_orphan_sigterm_pid':20942,'all_descendants_claim':False,'native_or_product_acceptance':False},
 'preserved_canonical_state':{'manual_lease_sha256':EXPECTED[5][2],'manual_closure_pending':True,'manual_original_historical_physical_field_not_rewritten':True,'manual_idle_estimates_zero_are_not_owner_wide_release':True,'device_deliberately_booted':True,'retained_original_allocated_disk_bytes':4602314752,'all_original_leases_and_703_retained_records_unchanged':True,'no_mac2_reservation_or_custody_release':True},
 'forecast_recommendation':{'host':'Mac1 only','previous_provisional_possible_mac1_disk_bytes':2048*MIB,'previous_provisional_possible_mac1_ram_bytes':2048*MIB,'replacement_root_metadata_disk_bytes':128*MIB,'replacement_root_metadata_ram_bytes':256*MIB,'basis':'Complete current originals bind exact DF786 boot6414 and manual e06d phase to Mac2. Retire only Root provisional possible-Mac1 forecast; preserve original owner and Mac2 records and older distinct Mac1 phase evidence.','applies_only_to_future_separately_reviewed_proposal':True,'published_source_r4_d373_modified':False,'grants_or_bindings_created':False,'other_new_commitments_additive':True},
 'qualification_limits':['No owner-wide release or Mac2 closure_pending override is inferred. The exact original after-lease remains unchanged with closure_pending=true and a deliberately Booted simulator.','The physical receipt qualifies only its recorded processes and explicit original orphan action; it makes no all-descendants claim.','Running lease 6534947 and after-lease bac5 are distinct; the running lease raw file is not claimed read. Original root_resource 53671a and phase admission 78c0 are also distinct.','The seven product binaries, UI log, screenshots, attachments and original controller bodies are not re-executed or re-verified here. Native failure is preserved from complete original result/summary/test receipts.','This host-only qualification is not a fresh capacity measurement or execution grant.'],
}
OUT.parent.mkdir(parents=True,exist_ok=True)
body=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
with OUT.open('xb') as f:f.write(body)
require(OUT.read_bytes()==body,'proof readback differs')
print(json.dumps({'path':str(OUT),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'disposition':proof['disposition'],'complete_original_bytes':proof['complete_original_bytes'],'mac_operations':0,'native_runs':0}))
