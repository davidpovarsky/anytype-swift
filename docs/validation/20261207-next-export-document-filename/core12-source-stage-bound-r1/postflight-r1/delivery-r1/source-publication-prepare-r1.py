import base64,datetime,hashlib,json,pathlib,zlib
P=pathlib.Path;B=P('/mnt/development/projects/evidence/pinkha-next-255b921a');D=B/'export-document-filename-core12-source-stage-bound-r1/postflight-r1';O=D/'delivery-r1'
assert not O.exists();O.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
def record(p):
 b=p.read_bytes();return {'name':p.name,'path':str(p),'bytes':len(b),'sha256':h(b),'gitBlob':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def put(name,b):
 if isinstance(b,str):b=b.encode()
 with (O/name).open('xb') as f:f.write(b)
 assert (O/name).read_bytes()==b
copies={
 'actual-source-stage-job-r1.json':D/'actual-source-stage-job-r1.json',
 'source-stage-transport-r1.json':D.parent/'document-filename-core12-source-stage-r1-transport.json',
 'source-stage-stdout-r1.json':D.parent/'document-filename-core12-source-stage-r1-transport.stdout',
 'source-stage-stderr-r1.txt':D.parent/'document-filename-core12-source-stage-r1-transport.stderr',
 'source-stage-invocation-intent-r1.json':D.parent/'one-source-stage-invocation-intent-r1.json',
 'source-observer-transport-r1.json':D/'source-success-readback-r1.transport.json',
 'source-observer-stderr-r1.txt':D/'source-success-readback-r1.stderr',
 'source-freeze-r1.json':D/'document-filename-core12-source-freeze-r1.json',
 'actual-gcp-readback-and-closure-r1.json':D/'actual-gcp-readback-and-closure-r1.json',
 'source-observer-full-public-readback-r1.json':D/'full-public-readback-r1.json',
 'invoke-one-independent-source-observer-r1.py':D/'invoke-one-independent-source-observer-r1.py',
 'source-observer-invocation-intent-r1.json':D/'one-independent-source-observer-invocation-r1.json',
 'root-whole-terminal-source-review-r1.json':B/'export-document-filename-core12-native-independent-template-r1/root-whole-terminal-source-review-r1.json',
 'engine-terminal-schema-peer-review-r1.json':B/'engine-document-filename-core12-terminal-schema-peer-review-r1.json'
}
for name,p in copies.items():put(name,p.read_bytes())
job=json.loads("{\"ok\":true,\"job\":{\"id\":\"job_b6d72fa05ca6\",\"type\":\"job_result\",\"source\":\"script_run@host_d9371d7904a92eba\",\"severity\":\"info\",\"tool\":\"script_run\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"succeeded\",\"exit_code\":0,\"created_at\":1796663725.7451541,\"started_at\":\"2026-12-07T17:15:25.778424+00:00\",\"finished_at\":\"2026-12-07T17:15:40.963494+00:00\",\"duration_s\":15.19,\"error\":null,\"output_truncated\":false,\"timeout_s\":110,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"READBACK_CLOSED\\\", \\\"exitCode\\\": 0, \\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-source-stage-bound-r1/postflight-r1/source-success-readback-r1.transport.json\\\", \\\"sha256\\\": \\\"2c6a4a3f3ba3c6129b1a0a985dc9af6726222c485e80ac60c24c6e59479b5c91\\\", \\\"allOwnedTransportProcessesClosed\\\": true, \\\"remoteProof\\\": {\\\"status\\\": \\\"SOURCE_AND_INDEPENDENT_CLOSURE_VERIFIED\\\", \\\"nativeInvocations\\\": 0, \\\"proofPath\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-source-r1-independent-closure.json\\\", \\\"proofBytes\\\": 248429, \\\"proofSHA256\\\": \\\"06b79024ecdcf5016c21839399de53da036106e86f898feff9b8abc8b61d3c27\\\", \\\"sourceFreezePath\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-source-freeze-r1.json\\\", \\\"sourceFreezeBytes\\\": 2463, \\\"sourceFreezeSHA256\\\": \\\"cfa066c4902a8d67cc19fca5269aab0684479c6331e7dfea6772b05e9de3b8e6\\\"}, \\\"actualAdmission\\\": {\\\"at\\\": \\\"2026-12-07T17:05:35.457132+00:00\\\", \\\"freeDisk\\\": 75280855040, \\\"requiredDisk\\\": 7381975040, \\\"availableMemory\\\": 9792525434, \\\"requiredMemory\\\": 2952790016}, \\\"error\\\": null, \\\"closureError\\\": null}\"}}")
put('actual-source-observer-job-r1.json',json.dumps(job,sort_keys=True,indent=2)+'\n')
failed=json.loads("{\"content\":[{\"type\":\"text\",\"text\":\"tool call error: tool call failed for `codex_apps/sentinelx.sentinel_script_run`\\n\\nCaused by:\\n    Mcp error: -32603: Internal error\"}],\"isError\":true}")
put('gcp-source-body-read-infrastructure-error-r1.json',json.dumps({'schema':'source-only-read-infrastructure-error/1','scope':'GCP read18000:36000 of already-frozen source-success-readback-ssh.py; no Mac/source/stage/native invocation. Subsequent exact read succeeded; original full MCP error retained.','actual':failed},sort_keys=True,indent=2)+'\n')
stdout=(D/'source-success-readback-r1.stdout').read_bytes()
assert h(stdout)=='6b05b2171d700d7a4322a1f20894cdc514e72154ad9a453c3cca901f43492965'
v=json.loads(stdout);decoded={}
for key,name in [('rawReceiptZ','document-filename-core12-source-stage-r1-raw-receipt.json'),('proofZ','document-filename-core12-source-stage-r1-independent-closure.json'),('sourceFreezeZ','document-filename-core12-source-freeze-r1.json')]:
 b=zlib.decompress(base64.b64decode(v[key],validate=True));assert b==(D/name).read_bytes()
 decoded[key]=record(D/name)
parts=[]
for i,at in enumerate(range(0,len(stdout),98304),1):
 name='source-observer-complete-stdout.part-%02d.json-fragment'%i
 put(name,stdout[at:at+98304]);parts.append(record(O/name)|{'offset':at})
assert b''.join((O[x['name']]).read_bytes() for x in parts)==stdout
manifest={'schema':'pinkha-filename-core12-actual-source-delivery/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceJob':'job_e3a197ca3fd7','observerJob':'job_b6d72fa05ca6','sourceStageStatus':'SOURCE_FROZEN_PUBLISHED_COMMIT','independentStatus':v['status'],'source':'0852e47bc5894c28f8281c649c5c26557c207762','root':'83eac610282470663ef9ae493070ee4576f07d49','sourceCount':300,'nativeInvocations':0,'Core12':'NOT_RUN','App2':'NOT_RUN','retainedPunctuation':'actual2FAIL/20assertions,297 source,82 artifacts,38 manifest-only source scope','completeTransportStdout':record(D/'source-success-readback-r1.stdout'),'parts':parts,'decodedCompleteOriginalFiles':decoded,'decode':'Concatenate parts by numeric part order, require complete stdout byte count/SHA, JSON parse, strict base64-decode each rawReceiptZ/proofZ/sourceFreezeZ, zlib-decompress, then require declared full size/SHA. All decompressed bytes equal original GCP files; no prefix-only comparison.','manualSourceStage512512':'PENDING_ROOT_ACTUAL_DISPOSITION','copiedFiles':{name:record(p) for name,p in copies.items()}}
put('complete-source-delivery-map-r1.json',json.dumps(manifest,sort_keys=True,indent=2)+'\n')
put('PLAN.md','# Actual whole-PinkhaKit filename source delivery\n\nThe one source stage passed300 inputs at17:05:52UTC. The independent observer passed at17:15:40UTC. All427 source children plus controller20879 and65 observer children are observed absent, the source lock is free and the finished lease is hash-bound. Fresh GCP readback independently observes both actual SSH PID/groups and both GCP controllers absent.\n\nThe complete raw2,615,865-byte source receipt,248,429-byte independent proof and2,463-byte freeze are retained exactly inside the six ordered complete stdout fragments. The delivery map gives whole stdout and every decoded file hash/size; no evidence was shortened. All71 reference files are checked across all213 copies, all21 own files are exact, and source289/292/294/297/300 snapshots remain distinct.\n\nThis is source closure only. Core12 and genuine App2 are NOT_RUN; no resolver/cache/native or original owner release follows. Root separately disposes the ended512/512 temporary source forecast. The current red punctuation2FAIL/20 assertions remains unchanged. Both inert terminal-reader Root345ed and Enginee60f source reviews are included without runtime credit.\n')
rows=[record(p) for p in sorted(O.iterdir()) if p.is_file()]
put('publication-manifest-r1.json',json.dumps({'schema':'pinkha-actual-source-delivery-publication/1','files':rows},sort_keys=True,indent=2)+'\n')
print(json.dumps({'directory':str(O),'files':[record(p) for p in sorted(O.iterdir()) if p.is_file()]}))
