#!/usr/bin/env python3
"""Read-only qualification of the exact archived Lorvex950 transfer; never runs original controllers."""
import ast
import datetime
import hashlib
import json
import pathlib

D = pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3')
R = pathlib.Path('/mnt/development/projects/gsd-lorvex-final-c301f032/root-checkpoints')
OUT = D / 'exact-lorvex-root950-closed-transport-disposition-r1' / 'EXACT_LORVEX_ROOT950_TRANSFER_DISPOSITION_R1.json'
AGENT = 'agent-0db136745c644c7385a477fb533ca4a9'
OWNER = 'agent-0a4c9cd75a24461a93dfcc444ea6f39f'
CONV = 'conv-c301f03200624144b2dfbfffdd80bc58'
MIB = 1024 ** 2
EXPECTED = [
 ('root950-mac-transfer-result-r2.json',12298,'d45ba606d7dbc22773921724e4d64db4e4dc1573ed6b613f8f82f8b4d7c91e7e'),
 ('root950-mac-transfer-physical-closure-r2.json',2153,'d11eeb86a1ceecbc8e316423f6be6efc604cbfa0739437ba47c5571212aa1b44'),
 ('root950-oracle-intake-readback-r1.json',999,'28c1d55c560b38440aeed7c9066d4bf15ab32b575b571d5c41ecc58238cbde73'),
 ('root950-transfer-closed950-to-existing-oracle-r2.py',9178,'a0845336d48b235607af3cc2d054ad66408ac0b33536c77e283a9d69d885169c'),
 ('root950-exact-ssh-transfer-commit-r2.json',102,'942d64a98e5f46f58c270c527d5305f138ba6f4d68f550895224a96fb46769d3'),
 ('root950-ssh-physical-release-r2.json',102,'f99ff012e4aef0a7265c2e4fa8560908ccaaa8711eab3e0f2a540783b211d8f4'),
]
AUTH = [
 ('exact-current-phase-qualification-inbox-1796789988.private.json',61892,'f026511aff9c7be5aa3ed28e72654f6ea697ec8def14bb647cd69b49ee9d86f1'),
 ('native112-r4-final-preauthor-inbox-1796786661.private.json',22183,'c06573abfdc1eac675050c401dc0e212333b668f58075921a560cb99a85ef148'),
]
def require(v, why):
 if not v: raise AssertionError(why)
def read_exact(path,size,sha):
 before=path.stat()
 raw=path.read_bytes()
 after=path.stat()
 require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'input changed during complete read: '+str(path))
 require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha,'complete input mismatch: '+str(path))
 return raw
def manifest(root, expected):
 return [{'path':str(root/n),'bytes':size,'sha256':sha} for n,size,sha in expected]
raw={n:read_exact(R/n,size,sha) for n,size,sha in EXPECTED}
p=json.loads(raw[EXPECTED[0][0]])
q=json.loads(raw[EXPECTED[1][0]])
o=json.loads(raw[EXPECTED[2][0]])
source=raw[EXPECTED[3][0]].decode('utf-8')
ast.parse(source)
commit=json.loads(raw[EXPECTED[4][0]])
release=json.loads(raw[EXPECTED[5][0]])
messages={}
for n,size,sha in AUTH:
 for m in json.loads(read_exact(D/n,size,sha))['messages']:
  messages.setdefault(m['id'],m)
ids=['msg-8fa739240fcb47baa0cef586937d025f','msg-ab22a55b5e07448fbe89a2803073dcf0','msg-7e60630b77ad411baeccb54cc7ace696']
for mid in ids:
 m=messages[mid]
 require(m['sender']==OWNER and m['principal']=='sentinelx' and m['project']=='Lorvex','original owner authority mismatch')
require(commit['ok'] is True and commit['id']==ids[0] and commit['created_at']==messages[ids[0]]['created_at'],'commit ACK not bound to authentic message')
require(release['ok'] is True and release['id']==ids[1] and release['created_at']==messages[ids[1]]['created_at'],'release ACK not bound to authentic message')
require(messages[ids[2]]['target']=='agent:'+AGENT,'locator reply not addressed to actual worker')
for sha in [EXPECTED[0][2],EXPECTED[1][2],EXPECTED[2][2],EXPECTED[3][2],EXPECTED[5][2]]:
 require(sha in messages[ids[2]]['body'],'locator does not bind an original hash')
require('Mac1 own.125GiBdisk/.5GiBRAM replaces own standing metadata' in messages[ids[0]]['body'],'original committed scope changed')
require('Mactransport.125/.5 ends and originalRootmetadata.125/.25 remains, notadditive' in messages[ids[1]]['body'],'original scoped replacement missing')
require('current Root metadata128MiB/256MiB remains' in messages[ids[2]]['body'],'current metadata scope missing')
require(p['schema']=='lorvex950-exact-mac-oracle-ssh-transfer-v1' and p['owner']==OWNER and p['conversation']==CONV,'producer identity changed')
require(p['controllerSHA256']==EXPECTED[3][2],'producer does not bind full controller source')
require(p['controllerPID']==p['controllerPGID']==53707,'controller identity mismatch')
require(p['status']=='EXACT_ZIP_TRANSFERRED_SOURCE_UNCHANGED_ARCHIVE_PENDING','producer result changed')
require(p['signals']==[] and p['locksReleased'] is True,'producer drain incomplete')
require(p['sourceDeleted'] is False and p['sourceMutated'] is False and p['encryptedArchiveClaim'] is False,'source/archive claim differs')
require(p['remoteMetadataIsTransportFileOnly'] is True,'portable metadata claim differs')
require(p['sourceBefore']==p['sourceAfter'],'full original source metadata differs')
require(p['sourceBefore']['mtimeNS']==1796753706921668010 and p['sourceBefore']['ctimeNS']==1796753706921668010,'source nanoseconds changed')
require(p['sourceBefore']['size']==p['expectedBytes']==256419289,'exact source bytes differ')
require(p['expectedSHA256']=='2f6e80afcbf1cdb0e977dbf67151db27a06259d53d5f9255996090eed1426b1d','ZIP hash differs')
require(p['admission']['ownIncrementalGiB']==0.125 and p['admission']['OSGiB']==4 and p['admission']['peerConservativeGiB']==6.25,'original capacity contract differs')
require(p['admission']['requiredFreeBytes']==11140071424 and p['admission']['freeBytes']>=11140071424,'original admission failed')
cmds=p['commands']
expected_pids=[53710,53712,53720,53739,53740,53743,53745,53749,54272]
expected_names=['before-pressure','before-swap','before-vmstat','second-pressure','second-swap','second-vmstat','remote-exact-destination-preflight','copy-closed-zip','remote-full-hash-and-final-name']
require(len(cmds)==9 and [c['pid'] for c in cmds]==expected_pids and [c['name'] for c in cmds]==expected_names,'complete command ledger differs')
for c in cmds:
 require(c['exit']==0 and c['timedOut'] is False and c['pgid']==c['pid'],'command not naturally completed')
 cl=c['closure']
 require(cl=={'pgid':c['pid'],'leaderExitBefore':0,'groupPresentBefore':False,'signals':[],'leaderExitAfter':0,'groupAbsent':True},'exact command/group closure differs')
 require(c['startedUTC']<c['finishedUTC']<=p['finishedUTC'],'command time binding differs')
 require(len(c['logSHA256'])==64 and c['logBytes']>=0,'command log manifest malformed')
require([c['timeoutSeconds'] for c in cmds]==[15]*6+[60,600,60],'original command bounds differ')
require(q['schema']=='root-exact950-ssh-mac-physical-closure-v1' and q['result']=='EXACT_TRANSFER_PHYSICALLY_CLOSED_MAC_SOURCE_UNCHANGED','original physical result differs')
require(q['receiptSHA256']==EXPECTED[0][2] and q['allCommandsNaturalZero'] is True and q['allRecordedPIDsAndGroupsAbsentTwice'] is True,'physical receipt cross-binding differs')
known=set(map(str,[53707]+expected_pids))
require(len(q['observations'])==2,'original paired observation count differs')
for obs in q['observations']:
 require(set(obs['pids'])==known and set(obs['groups'])==known,'original PID/PGID set differs')
 require(all(v is True for v in obs['pids'].values()) and all(v is True for v in obs['groups'].values()),'recorded process/group still present')
 require(p['finishedUTC']<obs['atUTC']<=q['atUTC'],'original physical time not later than producer')
require(q['observations'][0]['atUTC']<q['observations'][1]['atUTC'],'physical pair order differs')
require(len(q['locks'])==2 and all(x['available'] is True for x in q['locks']),'original locks not available')
require(q['sourceMetadataExact'] is True and q['sourceSHA256']==p['expectedSHA256'] and q['sourceBytes']==p['expectedBytes'],'physical ZIP custody differs')
require(q['encryptedArchiveClaim'] is False and q['sourceDeleted'] is False,'physical custody claims changed')
require(o['schema']=='lorvex950-original-zip-oracle-intake-v1' and o['result']=='EXACT_TRANSFERRED_ZIP_FULLY_READ_BACK_MAC_CLOSED','original intake result differs')
require(o['macReceiptSHA256']==EXPECTED[0][2] and o['macPhysicalClosureSHA256']==EXPECTED[1][2],'intake cross-binding differs')
require(o['sourcePath']==p['remoteAfter']['path'] and o['sourceSHA256']==p['remoteAfter']['sha256']==p['expectedSHA256'] and o['sourceBytes']==p['remoteAfter']['bytes']==p['expectedBytes'],'intake exact path/hash/bytes differ')
meta=o['linuxTransportMetadata']
for key in ['inode','uid','gid','mtimeNS']:
 require(meta[key]==p['remoteAfter'][key],'exact Oracle transport metadata differs: '+key)
require(meta['bytes']==p['expectedBytes'] and meta['mode']==int(p['remoteAfter']['mode'],8)==384,'exact Oracle bytes/mode differ')
require(o['sameMetadataBeforeAfter'] is True and o['macRecordedPIDsAndGroupsAbsentTwice'] is True,'original readback custody differs')
require(o['sourcePortableMacMetadataClaim'] is False and o['encryptedArchiveClaim'] is False,'intake claims changed')
require(p['startedUTC']<p['finishedUTC']<q['atUTC']<o['atUTC'],'original lifecycle chronology differs')
for n,size,sha in EXPECTED:read_exact(R/n,size,sha)
for n,size,sha in AUTH:read_exact(D/n,size,sha)
proof={
 'schema':'pinkha-exact-lorvex950-ended-transport-forecast-disposition/1',
 'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'actual_worker':AGENT,'worker_run':'chat-cafe66b7766647a3a98bc61fd1bfee0d',
 'worker_scope':{'gcp_disk_limit_bytes':128*MIB,'gcp_ram_limit_bytes':128*MIB,'mac_operations':0,'native_runs':0,'original_controllers_executed':False},
 'disposition':'QUALIFIED_EXACT_ENDED_TRANSPORT_FUTURE_FORECAST_ONLY',
 'original_owner':OWNER,'original_conversation':CONV,
 'complete_originals':manifest(R,EXPECTED),'complete_original_bytes':sum(x[1] for x in EXPECTED),
 'authority_snapshots_private':manifest(D,AUTH),'authentic_message_ids':ids,
 'checks':{'complete_originals_read_and_sha256_verified_twice':True,'full_source_ast_parsed_only':True,'all_nine_natural_exit_zero':True,'no_command_timeouts_or_signals':True,'exact_ten_recorded_pids_and_pgids_absent_in_both_original_observations':True,'two_original_locks_available':True,'original_mac_source_metadata_and_sha_unchanged':True,'oracle_receipt_exact_hash_bytes_and_transport_stat_cross_bound':True,'integer_nanoseconds_compared_as_python_integers':True},
 'original_outcome':{'producer_status':p['status'],'started_utc':p['startedUTC'],'finished_utc':p['finishedUTC'],'physical_utc':q['atUTC'],'oracle_readback_utc':o['atUTC'],'controller_pid':53707,'command_pids':expected_pids,'original_zip_bytes':p['expectedBytes'],'original_zip_sha256':p['expectedSHA256'],'this_worker_read_zip_bytes':False,'command_logs_read_by_this_worker':False,'source_deleted':False,'encrypted_archive_acceptance':False,'full_mac_metadata_restore_acceptance':False},
 'forecast_recommendation':{'host':'Mac1','phase_message':ids[0],'previous_held_disk_bytes':128*MIB,'previous_held_ram_bytes':512*MIB,'replacement_metadata_disk_bytes':128*MIB,'replacement_metadata_ram_bytes':256*MIB,'basis':'Authentic original owner explicitly ends this transport and resumes same standing metadata, not additive; no owner-wide release.','applies_only_to_future_separately_reviewed_proposal':True,'published_source_r4_d373_modified':False,'consumed_grants_replayed':False,'any_grant_or_binding_created':False},
 'retained':{'all_canonical_leases':True,'source_zip_and_caches_and_custody':True,'newer_oracle_archive_phase_separate':True,'current_get_only_asc_within_existing_metadata_distinct':True,'other_owner_or_phase_commitments':True,'unknown_descendants_not_claimed_absent':True,'prior_archive_failures_and_pending_restore':True,'native_and_product_acceptance':False},
 'qualification_limits':['This worker read six complete original control/receipt bodies, not the 256,419,289-byte ZIP or individual command logs.','Natural completion and recorded PID/PGID absence are qualified from complete original receipts; no new Mac observation occurred.','This is evidence for one future forecast change, not an execution grant, current capacity measurement, owner-wide release or product PASS.'],
}
OUT.parent.mkdir(parents=True,exist_ok=True)
body=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
with OUT.open('xb') as f:f.write(body)
require(OUT.read_bytes()==body,'proof readback differs')
print(json.dumps({'path':str(OUT),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'disposition':proof['disposition'],'complete_original_bytes':proof['complete_original_bytes'],'mac_operations':0,'native_runs':0}))
