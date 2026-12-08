import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource,re,sys
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
print(json.dumps({"schema":"pinkha.heading-current-state-metadata-explanation-actor/1","readerPID":os.getpid(),"readerPGID":os.getpgrp(),"freshSelfAbsenceClaimed":False},sort_keys=True),file=sys.stderr,flush=True)
P=Path
GIB=1024**3
AGENT="agent-30674a23edc04dc3b3771c6d255c64dd"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-b7578f4c020e43849da5337f9fd906ab"
ATTEMPT="mac1-heading-destination-cold-r2"
SOURCE="d4712b7042d0928f902e1b06a5cf114c685291bd"
RUNNER_SHA="0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161"
SPEC_SHA="6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc"
CONDITIONAL_GRANT_SHA="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
ROOT=P("/Users/m1/builds/pinkha-next-255b921a")
OLD=ROOT/"heading-destination-native"
WORK=ROOT/"heading-destination"
FAILED=OLD/ATTEMPT
CONTRACTS=ROOT/"heading-destination-preclaim/original-contracts-r2"
LEDGER=P("/Users/m1/.local/state/mac-storage")
OUT=ROOT/"heading-destination-cold-r2-current-state-custody-r2"
ACTUAL_DIRECT=json.loads('{".heading-cold-owner.json":{"bytes":613,"sha256":"b34a82abba6c6fcad9959164f0ffc02aa3c88f5530d59ea6c05b3421b00b8f64"},"PinkhaAuthoringSidebar-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestination-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestinationTests-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"app-grammar.json":{"bytes":2809,"sha256":"9340ed5559ba2bd0a0ceac0db4b0d731e853ddbbdeb21c82de893b1e41f16639"},"before-native-cold-dependency.json":{"bytes":122784,"sha256":"08e41b75407df5c7fd2a61baa5a2953994fac72a3884f194e223bfc5da3a1583"},"cold-budget-observations.jsonl":{"bytes":41497,"sha256":"6e2482e305c6398ae2c80ad30d82427631810025d749e0985655493cf26a3b1c"},"cold-original-package-before.json":{"bytes":81062,"sha256":"e1510d9db24cff2d8ce42fb859e612ad30b1e532f6ebf3c6335a35d55eef4713"},"cold-preparation.json":{"bytes":4368,"sha256":"d62220b5930e8b97d97d32948550618a504bf57edb77ec612a39028a17c935e7"},"controller-error.json":{"bytes":1574804,"sha256":"0450da13eafdd722fe833fb5a5566a7d729742b2cef6c6c190344761e4cd72aa"},"dependency-before.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"managed-lease-closure.json":{"bytes":24629,"sha256":"156f763407ff0d87c14d3fe580cb60110e4186821f51bb7519f1bfe2791ab38d"},"pid.json":{"bytes":68,"sha256":"1bb46c2d6d1f9667e40326506fa67f1495b096b53e937e4a37e70422b22fdafa"},"prior-fc4-dependency-manifest.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"prior-source-freeze.json":{"bytes":190731,"sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"progress.jsonl":{"bytes":7328,"sha256":"d1cbd598d10c897e1614bba3fafc029aa9a7a27873207270bdeb0951f5471751"},"receipt.json":{"bytes":1601562,"sha256":"6a5c950bf42a73f0f3d5b6edce4010ce6eb00be4c696de25d58bb1e9a4de4b3c"},"source-before.json":{"bytes":58977,"sha256":"59ea8c04a4a8f0d5874eb7b775bb3385dd0e28a3f409334e7c383ff3dde6487a"},"source-contracts-before.json":{"bytes":5075,"sha256":"bbf0e4041dd7e7a944b06c61204c18a5dfc01826560a784ab211f5083f29eb12"},"swift-resolve.log":{"bytes":376,"sha256":"dff5702a7f9ef2b668cd26b6ebe7bb5ac8166c8e0cc0466a35d64784e9155c09"},"swift-test.log":{"bytes":79,"sha256":"412f4ae722d0ca7e9341e49dfaa968f79d0a5c98336e0e6696c6ef43a702c81f"}}')
EXTRA_FILES=json.loads('{"accepted-excerpt/custodyLease.json":{"bytes":2686,"path":"/Users/m1/.local/state/mac-storage/leases/pinkha-excerpt-find-success-custody-r1.json","sha256":"2e2a2eb611a2f590d818783c41e8fb18aa78a56c1a791412037d5e93bae18407"},"accepted-excerpt/custodyReceipt.json":{"bytes":1227079,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-controller.json","sha256":"cf57405d13ce255a2ea5f98a3f9d7bcd4539573e6447b08c21bfbf92e5eee49a"},"accepted-excerpt/independentCustodyClosure.json":{"bytes":34291,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-independent-closure.json","sha256":"891f9ad2047e9c5481fd13463983210b04f5515e4840ed94822e115fe315f71f"},"accepted-excerpt/inputMap.json":{"bytes":21173,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1-metadata/verification-inputs.json","sha256":"01e1399617f94cf65975618b3f54986225e3f41e390fe337d4f466d481121fa0"},"accepted-excerpt/native-binaryManifest.json":{"bytes":8299,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/binary-manifest.json","sha256":"9b7d0512409aef415778f58492c237528994bcf556ff0609060afd0b881f20eb"},"accepted-excerpt/native-independentClosure.json":{"bytes":15912,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/independent-readback-r1/receipt.json","sha256":"a9f881b1509c2c47001d0d1a1befc70727d4bfabfed2f88ce71aabd57109f54e"},"accepted-excerpt/native-log.json":{"bytes":10341,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/swift-test.log","sha256":"cec4b3fd506389f65efcd6faf0f050c030ed5b3d5c5493ba30645313326d2438"},"accepted-excerpt/native-managedClosure.json":{"bytes":4127,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/managed-lease-closure.json","sha256":"ee51857bb0e7834fc74efa16f8a36f69121475adf978ac8a9662e9056a28e9fd"},"accepted-excerpt/native-managedLease.json":{"bytes":3110,"path":"/Users/m1/.local/state/mac-storage/leases/85e0f5a68b3410efcdb673f3.direct-swiftpm.json","sha256":"15ab4486916289b05db99e2d9ed4556f44be5178b6d367d709808a8dc92a9444"},"accepted-excerpt/native-receipt.json":{"bytes":1332113,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json","sha256":"e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"},"accepted-excerpt/rootProof.json":{"bytes":2182927,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json","sha256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe"},"accepted-excerpt/rootProofIndependentClosure.json":{"bytes":6771,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json","sha256":"317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"},"dispatch/controller-cold-r2-dispatch.json":{"bytes":569,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/controller-cold-r2-dispatch.json","sha256":"0a802b54dba099f9790e5a36e65bc4f7af90079a391d5a7922a8db00852f119d"},"leases/original-native.json":{"bytes":17197,"path":"/Users/m1/.local/state/mac-storage/leases/f69cf7336cbd8537f0da6502.direct-swiftpm.json","sha256":"bb5ef77ec9c489fb25e29c9a534168459a9839fe8cc2a63f50edbb62c2637c15"},"pins/parent.json":{"bytes":433,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find/.storage-pin","sha256":"43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189"},"pins/workspace.json":{"bytes":449,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination/.storage-pin","sha256":"bd94bd161729cec4b6b8bab3e35ce56e279f12930742bd2bd741d6d7c82ac671"},"source-stage/actual-stage.json":{"bytes":1495720,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/cold-controller-stage-r2.json","sha256":"a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"},"source-stage/sourceClosure.json":{"bytes":16876,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2-independent-closure.json","sha256":"6683e61d2a64f295ff68d12c5e3f307d6348fa1b479c8f3508b5174a47b38173"},"source-stage/sourceFreeze.json":{"bytes":190731,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/native-source-freeze-r2.json","sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"source-stage/sourcePhase.json":{"bytes":1736604,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2.json","sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a"}}')
HISTORY_PACKETS=json.loads('{"excerpt.tar.gz":{"hashKey":"previousPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1.tar.gz","pathKey":"previousPacket","sha256":"6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"},"heading.tar.gz":{"hashKey":"historicalHeadingPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/heading-hierarchy-native/heading-hierarchy-13f560-evidence-r1.tar.gz","pathKey":"historicalHeadingPacket","sha256":"a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a"},"study.tar.gz":{"hashKey":"historicalStudyPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/source-study-native/source-study-22302a3-evidence-r1.tar.gz","pathKey":"historicalStudyPacket","sha256":"6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"},"topic.tar.gz":{"hashKey":"historicalTopicPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/topic-questions-native/topic-questions-c9fea61-evidence-r2.tar.gz","pathKey":"historicalTopicPacket","sha256":"aaa251acdca979724ee933ff68d60df846cf5c9f19e72da8827ba4b0527bf3c1"}}')
ORIGINAL_LOCKS=json.loads('{"accepted-excerpt-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/013801835c76e3ef8fff6b25.workspace.lock","heading-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/e23e412db3acf3f819a12ca1.workspace.lock","research-native.lock":"/Users/m1/builds/pinkha-next-255b921a/.research-native.lock"}')
ORIGINAL_PIDS=json.loads('[60101,60137,60138,60139,60261,60262,60263,60264,60265,60266,60269,60270,60271,60272,60273,60274,60279,60280,60281,60282]')
APP_PATHS=json.loads('["Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingDestination.swift","AnytypeTests/Pinkha/Authoring/PinkhaNativeHeadingDestinationTests.swift","Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift"]')
CURRENT_METADATA_OBSERVATIONS=json.loads('{"mac1-heading-destination-cold-r1":{"current":{"blocks512":0,"children":["cache-reuse.json","canonical-mac_storage.py","canonical-phase-accounting-r2.py","closed-engine-phase-proof-0.json","closed-engine-phase-proof-1.json","cold-preparation.json","controller-error.json","host-AGENTS.md","owned-storage-pin.txt","peer-budget-closure-bindings.json","primary-legacy-native03-current-closure.json","primary-legacy-primary.json","primary-root-cold-r4-receipt.json","prior-excerpt-find10-binary-manifest.json","prior-excerpt-find10-custody-finished-lease.json","prior-excerpt-find10-independent-closure.json","prior-excerpt-find10-input-map.json","prior-excerpt-find10-log.json","prior-excerpt-find10-managed-finished-lease.json","prior-excerpt-find10-pointers-before.json","prior-excerpt-find10-receipt.json","prior-excerpt-find10-root-independent-closure.json","prior-excerpt-find10-root-proof.json","prior-excerpt-find10-sealer-independent-closure.json","prior-excerpt-find10-sealer-receipt.json","prior-fc4-dependency-manifest.json","prior-heading-hierarchy10-binary-manifest.json","prior-heading-hierarchy10-custody-finished-lease.json","prior-heading-hierarchy10-independent-closure.json","prior-heading-hierarchy10-input-map.json","prior-heading-hierarchy10-log.json","prior-heading-hierarchy10-managed-finished-lease.json","prior-heading-hierarchy10-pointers-before.json","prior-heading-hierarchy10-receipt.json","prior-heading-hierarchy10-root-independent-closure.json","prior-heading-hierarchy10-root-proof.json","prior-heading-hierarchy10-sealer-independent-closure.json","prior-heading-hierarchy10-sealer-receipt.json","prior-source-freeze.json","prior-source-stage-independent-closure.json","prior-source-stage-receipt.json","prior-source-study10-binary-manifest.json","prior-source-study10-custody-finished-lease.json","prior-source-study10-independent-closure.json","prior-source-study10-input-map.json","prior-source-study10-log.json","prior-source-study10-managed-finished-lease.json","prior-source-study10-pointers-before.json","prior-source-study10-receipt.json","prior-source-study10-root-independent-closure.json","prior-source-study10-root-proof.json","prior-source-study10-sealer-independent-closure.json","prior-source-study10-sealer-receipt.json","prior-topic-r1-independent-closure.json","prior-topic-r1-managed-finished-lease.json","prior-topic-r1-packet-binding.json","prior-topic-r1-products-manifest.json","prior-topic-r1-receipt.json","prior-topic-r2-no-dispatch-closure.json","prior-topic-r2-no-dispatch-packet.json","prior-topic-r2-no-dispatch-receipt.json","prior-topic-r3-no-dispatch-closure.json","prior-topic-r3-no-dispatch-packet.json","prior-topic-r3-no-dispatch-receipt.json","prior-topic-r3-no-dispatch-sealer.json","prior-topic-root-verification-inputs.json","prior-topic10-binary-manifest.json","prior-topic10-failed-sealer-r1.json","prior-topic10-finalReadback","prior-topic10-independent-closure.json","prior-topic10-log","prior-topic10-managed-finished-lease.json","prior-topic10-receipt.json","prior-topic10-root-proof.json","prior-topic10-sealerReceipt","progress.jsonl","source-before.json","source-contracts-before.json"],"ctimeNs":1796682831561309840,"device":16777232,"gid":20,"inode":126804565,"mode":493,"mtimeNs":1796682831561309840,"nlink":80,"size":2560,"type":"directory","uid":501},"differences":["mtimeNs"],"expected":{"device":16777232,"gid":20,"inode":126804565,"mode":493,"mtimeNs":1796672896829536529,"type":"directory","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-receipt.json":{"current":{"blocks512":2328,"bytes":1190763,"ctimeNs":1796682827126048119,"device":16777232,"gid":20,"inode":127088121,"mode":420,"mtimeNs":1796672895527342658,"nlink":1,"sha256":"9c2aa72a1cd25c2b1cb17d5d837f4636096a4fbad435256a9f337c3f928a3e71","size":1190763,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1190763,"device":16777232,"gid":20,"inode":126804579,"mode":420,"mtimeNs":1796672895527342658,"sha256":"9c2aa72a1cd25c2b1cb17d5d837f4636096a4fbad435256a9f337c3f928a3e71","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-root-proof.json":{"current":{"blocks512":2592,"bytes":1325339,"ctimeNs":1796682818429425834,"device":16777232,"gid":20,"inode":127086404,"mode":420,"mtimeNs":1796672895528139197,"nlink":1,"sha256":"a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a","size":1325339,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1325339,"device":16777232,"gid":20,"inode":126804583,"mode":420,"mtimeNs":1796672895528139197,"sha256":"a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-sealer-receipt.json":{"current":{"blocks512":2136,"bytes":1092485,"ctimeNs":1796682831561309798,"device":16777232,"gid":20,"inode":127088967,"mode":420,"mtimeNs":1796672895526957242,"nlink":1,"sha256":"48b8e41684c251a1f2912ef41f4fb1ba8e693b4745ba9cce26cf6dda059113e7","size":1092485,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1092485,"device":16777232,"gid":20,"inode":126804578,"mode":420,"mtimeNs":1796672895526957242,"sha256":"48b8e41684c251a1f2912ef41f4fb1ba8e693b4745ba9cce26cf6dda059113e7","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-stage-receipt.json":{"current":{"blocks512":3392,"bytes":1736604,"ctimeNs":1796682799791636796,"device":16777232,"gid":20,"inode":127083127,"mode":420,"mtimeNs":1796672896041040474,"nlink":1,"sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a","size":1736604,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1736604,"device":16777232,"gid":20,"inode":126804634,"mode":420,"mtimeNs":1796672896041040474,"sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-receipt.json":{"current":{"blocks512":2400,"bytes":1228353,"ctimeNs":1796682825333212174,"device":16777232,"gid":20,"inode":127087771,"mode":420,"mtimeNs":1796672895638182551,"nlink":1,"sha256":"a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438","size":1228353,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1228353,"device":16777232,"gid":20,"inode":126804591,"mode":420,"mtimeNs":1796672895638182551,"sha256":"a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-root-proof.json":{"current":{"blocks512":3440,"bytes":1759484,"ctimeNs":1796682799543785383,"device":16777232,"gid":20,"inode":127083084,"mode":420,"mtimeNs":1796672895638891216,"nlink":1,"sha256":"9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb","size":1759484,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1759484,"device":16777232,"gid":20,"inode":126804595,"mode":420,"mtimeNs":1796672895638891216,"sha256":"9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-sealer-receipt.json":{"current":{"blocks512":2224,"bytes":1135039,"ctimeNs":1796682829070026698,"device":16777232,"gid":20,"inode":127088526,"mode":420,"mtimeNs":1796672895637798260,"nlink":1,"sha256":"830d83f9c967f83ae9ff257caa1ff6d6abcd64c6100ce6bd9176acb5817e8d84","size":1135039,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1135039,"device":16777232,"gid":20,"inode":126804590,"mode":420,"mtimeNs":1796672895637798260,"sha256":"830d83f9c967f83ae9ff257caa1ff6d6abcd64c6100ce6bd9176acb5817e8d84","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-topic10-root-proof.json":{"current":{"blocks512":2384,"bytes":1219183,"ctimeNs":1796682825774128941,"device":16777232,"gid":20,"inode":127087851,"mode":420,"mtimeNs":1796672895431765310,"nlink":1,"sha256":"1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a","size":1219183,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1219183,"device":16777232,"gid":20,"inode":126804573,"mode":420,"mtimeNs":1796672895431765310,"sha256":"1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a","type":"file","uid":501}}}')
CURRENT_METADATA_PROVENANCE=json.loads('{"actualCompleteGCPValidation":{"bytes":24469,"gitBlob":"e85522748b664775be3bb40a91fcca2571779bd2","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/complete-actual-metadata-read-validation-r1.json","sha256":"01dc5f0b92bf54cf9e8140699271bccc1aea6df1469d9ce6739711d0f1ddf62e"},"actualMetadataRead":{"bytes":236682,"gitBlob":"dbaf896760b94ec490b6eab2da225014ecf5f469","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actual-heading-custody-initial-refusal-r1.json","sha256":"b33a42938b96a406bee8b43640b4b2001cb84d6b50cc5f92d19a50be01dd24cf"},"exactChangedRows":9,"metadataChangeCause":"UNATTRIBUTED","metadataReadFreshRemoteAbsenceObserved":false,"metadataReadPGID":70115,"metadataReadPID":70115,"metadataWrite":false,"nativeReplay":false,"observedHistoricalRows":112,"originalCustodyCurrentNumericClosureClaimed":false,"originalCustodyJob":"job_b54f0715df93","originalCustodyPID":null,"originalCustodyPIDReason":"Not emitted before the original prewrite assertion","originalCustodySourceSHA256":"84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd","originalHistoricalPhysicalIdentityContinuity":"FAILED","physicalIdentityContinuityAccepted":false,"rootActualMetadataReview":{"bytes":23390,"gitBlob":"508e529c5a434ad02a5b81e337558df961102219","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/root-complete-actual-refusal-metadata-review-r1.json","sha256":"1b2fe32b7345c26350dcd7b829086673cc8b818d98a7d65d2c64c7ae2a7a7f27"},"rootSourceAllocation":{"bytes":70769,"gitBlob":"13de3bc07541945ab9414154989375801f0f2afc","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/root-current-state-custody-successor-source-allocation-r1.json","sha256":"57d4dfdfaa05364f01da471d38c3d6bdd9168141205b558ccd1093c760088d18"},"schema":"pinkha-heading-cold-r2-current-metadata-profile/1","sparseExtentRestorationQualified":false,"unchangedHistoricalRows":103}')
CONV=CONVERSATION
def stable(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def read(p,expected=None):
 p=Path(p);a=p.lstat()
 assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink() and p.resolve()==p and a.st_size<=8*1024**2
 b=p.read_bytes();assert stable(a)==stable(p.lstat())
 h=hashlib.sha256(b).hexdigest()
 if expected is not None:assert h==expected,str(p)
 return b,{"path":str(p),"bytes":len(b),"sha256":h,"mode":stat.S_IMODE(a.st_mode)}

libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
def native_xattrs(path):
    """Original Darwin getter contract, retaining complete raw values."""
    remaining()
    pb=os.fsencode(path);flags=0x0001|0x0020
    count=libc.listxattr(pb,None,0,flags)
    if count<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if count>MIB:raise RuntimeError("xattr names exceed finite bound")
    if count==0:return {}
    buffer=ctypes.create_string_buffer(count)
    actual=libc.listxattr(pb,buffer,count,flags)
    if actual<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if actual!=count:raise RuntimeError("xattr name set changed "+str(path))
    names=buffer.raw[:actual].split(b"\0")
    assert names[-1]==b"" and all(names[:-1]) and len(names[:-1])==len(set(names[:-1]))
    result={}
    for name in sorted(names[:-1]):
        remaining()
        n=libc.getxattr(pb,name,None,0,0,flags)
        if n<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if n>MIB:raise RuntimeError("xattr payload exceeds unchanged finite bound")
        value=ctypes.create_string_buffer(max(n,1))
        got=libc.getxattr(pb,name,value,n,0,flags)
        if got<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if got!=n:raise RuntimeError("xattr changed "+str(path))
        result[os.fsdecode(name)]=base64.b64encode(value.raw[:n]).decode()
    return result

def stream_hash(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink()
 h=hashlib.sha256();count=0
 with p.open("rb") as f:
  for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
 assert stable(a)==stable(p.lstat()) and count==a.st_size
 return h.hexdigest()
def read_exact(path,expected=None,limit=16*MIB,owner=501):
    path=P(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and (owner is None or before.st_uid==owner)
    assert path.resolve()==path and before.st_size<=limit
    raw=path.read_bytes()
    assert stable(before)==stable(path.lstat()),"Stable file identity changed"
    if expected:assert hashlib.sha256(raw).hexdigest()==expected
    return raw

def sha(path):
    h = hashlib.sha256()
    with P(path).open("rb") as f:
        for data in iter(lambda: f.read(MIB), b""):
            remaining()
            h.update(data)
    return h.hexdigest()

def original_bindings():
    assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
    assert os.getuid()==os.geteuid()==501 and os.getpgrp()==os.getpid()
    records={}
    for name,row in sorted(ACTUAL_DIRECT.items()):
        data=read_exact(FAILED/name,row["sha256"]);assert len(data)==row["bytes"]
        records[name]=data
    extra={}
    for name,row in sorted(EXTRA_FILES.items()):
        data=read_exact(row["path"],row["sha256"]);assert len(data)==row["bytes"]
        extra[name]=data
    stage=json.loads(extra["source-stage/actual-stage.json"])
    assert stage["source"]==SOURCE and stage["sourceCount"]==301 and stage["originalContractsCount"]==13
    controls=stage["stagedControls"];assert len(controls)==21 and sum(x["bytes"] for x in controls.values())==927190
    checked=[]
    for name,row in sorted(controls.items()):
        rel=P(name);assert not rel.is_absolute() and ".." not in rel.parts and row["path"]==str(OLD/rel)
        data=read_exact(OLD/rel,row["sha256"]);st=(OLD/rel).lstat()
        assert len(data)==row["bytes"] and stat.S_IMODE(st.st_mode)==row["mode"]
        assert (st.st_dev,st.st_ino,st.st_mtime_ns)==(row["device"],row["inode"],row["mtimeNs"])
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==row["gitBlob"]
        checked.append({"path":row["path"],"bytes":len(data),"sha256":row["sha256"],"gitBlob":row["gitBlob"]})
    oldnodes=stage["existingNativeControlNodesAfter"]
    assert oldnodes==stage["existingNativeControlNodesBefore"] and len(oldnodes)==112
    assert len(CURRENT_METADATA_OBSERVATIONS)==9
    current_seen=set()
    for name,row in sorted(oldnodes.items()):
        rel=P(name);assert not rel.is_absolute() and ".." not in rel.parts
        path=OLD/rel;st=path.lstat()
        current= CURRENT_METADATA_OBSERVATIONS.get(name)
        if current is not None:
            assert current["expected"]==row
            differences=[key for key,value in row.items() if current["current"].get(key)!=value]
            assert differences==current["differences"]
            assert differences==(["mtimeNs"] if name=="mac1-heading-destination-cold-r1" else ["inode"])
            if row["type"]=="file":
                assert all(row[key]==current["current"][key] for key in ["bytes","sha256","mtimeNs","device","mode","uid","gid"])
            row=current["current"]
            current_seen.add(name)
        assert (stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,st.st_dev,st.st_ino)==(row["mode"],row["uid"],row["gid"],row["device"],row["inode"])
        if "mtimeNs" in row:assert st.st_mtime_ns==row["mtimeNs"]
        if row["type"]=="directory":assert stat.S_ISDIR(st.st_mode) and not path.is_symlink()
        elif row["type"]=="file":
            data=read_exact(path,row["sha256"]);assert len(data)==row["bytes"]
        elif row["type"]=="symlink":assert stat.S_ISLNK(st.st_mode) and os.readlink(path)==row["target"]
        else:raise AssertionError("Unexpected historical control type")
        if current is not None:
            observed=path.lstat()
            actual={"mode":stat.S_IMODE(observed.st_mode),"uid":observed.st_uid,"gid":observed.st_gid,
                    "device":observed.st_dev,"inode":observed.st_ino,"mtimeNs":observed.st_mtime_ns,
                    "ctimeNs":observed.st_ctime_ns,"size":observed.st_size,"blocks512":observed.st_blocks,
                    "nlink":observed.st_nlink,"type":row["type"]}
            if row["type"]=="directory":actual["children"]=sorted(p.name for p in path.iterdir())
            else:
                assert row["type"]=="file"
                actual.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            assert actual==current["current"],"Unexpected change to an exactly pinned current-state identity"
    assert current_seen==set(CURRENT_METADATA_OBSERVATIONS) and len(oldnodes)-len(current_seen)==103
    historical_identity={"schema":"pinkha-heading-current-state-historical-identity/1",
        "historicalPhysicalIdentityContinuity":"FAILED","cause":"UNATTRIBUTED",
        "historicalExpectedRows":oldnodes,"observedCurrentDiscrepancies":CURRENT_METADATA_OBSERVATIONS,
        "provenance":CURRENT_METADATA_PROVENANCE,"currentStateProfileValidated":True,
        "unchangedHistoricalRows":103,"exactChangedRows":9,
        "historicalContinuityAccepted":False,"originalMetadataWritten":False}
    dispatch=json.loads(extra["dispatch/controller-cold-r2-dispatch.json"])
    assert dispatch["pid"]==dispatch["pgid"]==60101 and dispatch["source"]==SOURCE
    assert dispatch["runnerSHA256"]==RUNNER_SHA and dispatch["specSHA256"]==SPEC_SHA
    assert dispatch["rootReviewSHA256"]==CONDITIONAL_GRANT_SHA
    owner=json.loads(records[".heading-cold-owner.json"])
    assert owner["schema"]=="pinkha-heading-original-cold-owner/1"
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["phase"]==str(FAILED) and owner["source"]==SOURCE and owner["grantSHA256"]==CONDITIONAL_GRANT_SHA
    assert owner["cacheReuse"] is False and owner["originalSourceReadOnly"]==str(WORK)
    assert owner["coldBuildAllocationBytes"]==5*GIB//2 and owner["coldMemoryBytes"]==2*GIB
    for name in ["private-cache","private-cache/scratch","private-cache/downloads","private-cache/configuration",
                 "private-cache/security","private-cache/clang-modules","private-cache/swift-modules","private-cache/tmp","original-package/PinkhaKit"]:
        path=FAILED/name;st=path.lstat()
        assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and st.st_uid==501 and path.resolve()==path
    raw=json.loads(records["receipt.json"]);error=json.loads(records["controller-error.json"])
    closure=json.loads(records["managed-lease-closure.json"])
    assert raw["source"]==error["source"]==SOURCE and raw["attempt"]==error["attempt"]==ATTEMPT
    assert raw["nativeDispatched"] is True and error["nativeDispatched"] is True and raw["pid"]==60282
    assert raw["controllerError"]==error["controllerError"]
    assert raw["controllerError"]["type"]=="AssertionError" and raw["controllerError"]["message"]=="cold disk observation ceiling"
    assert raw["managedLeaseClosure"]==closure and closure["verified"] is True
    launches=raw["ownedLaunches"];assert launches==error["ownedLaunches"] and len(launches)==19
    assert [x["pid"] for x in launches]==ORIGINAL_PIDS[1:]
    assert all(x["pgid"]==x["pid"] and x["registeredBeforeSignalUnmask"] for x in launches)
    assert len(closure["children"])==19 and {x["pid"] for x in closure["children"]}==set(ORIGINAL_PIDS[1:])
    assert all(x["verified"] and x["waitedCode"] is not None and not x["group"]["pids"]
               and all(c["closed"] for c in x["checks"]) for x in closure["children"])
    native=next(x for x in closure["children"] if x["pid"]==60282)
    assert native["waitedCode"]==-15 and raw["nativeImmediateClosure"]["verified"] is True
    assert raw["nativeImmediateClosure"]["pid"]==60282 and raw["nativeImmediateClosure"]["waitedCode"]==-15
    assert raw["storagePlan"]["job_key"]=="f69cf7336cbd8537f0da6502"
    assert raw["storagePlan"]["workspace_lock_key"]=="e23e412db3acf3f819a12ca1.workspace.lock"
    assert raw["storagePlan"]["workspace"]==str(WORK)
    inner=json.loads(extra["leases/original-native.json"])
    assert inner["agent_id"]==AGENT and inner["conversation_id"]==CONVERSATION and inner["run"]==RUN
    assert inner["state"]=="finished" and inner["closure_state"]=="verified" and inner["exit_code"]==125
    assert inner["pid"]==60101 and inner["child_pid"]==60282 and inner["owned_children"]==launches
    assert inner["derived"]==str(FAILED/"private-cache/scratch") and inner["workspace"]==str(WORK)
    samples=[json.loads(line) for line in records["cold-budget-observations.jsonl"].splitlines() if line]
    assert len(samples)==49 and raw["coldResourceHighWater"]["samples"]==49
    last=samples[-1];sample=last["currentAllocatedObservation"]
    assert last["label"]=="original-cold-native10" and last["diskStopBytes"]==2*GIB
    assert sample["logicalBytes"]==39771986118 and sample["allocatedBytes"]==48967680
    assert sample["logicalBytes"]>last["diskStopBytes"] and sample["allocatedBytes"]<last["diskStopBytes"]
    apps=json.loads(records["app-grammar.json"]);assert apps==raw["appGrammar"] and len(apps)==3
    assert [x["path"] for x in apps]==APP_PATHS
    assert all(x["exitCode"]==0 and x["closureVerified"] is True for x in apps)
    for row in apps:
        log=records[P(row["path"]).stem+"-grammar.log"]
        assert hashlib.sha256(log).hexdigest()==row["logSHA256"]
    assert raw["coldResolution"]["exitCode"]==0 and raw["coldResolution"]["closure"]["verified"]
    assert raw["coldResolution"]["logSHA256"]==hashlib.sha256(records["swift-resolve.log"]).hexdigest()
    log=records["swift-test.log"].decode()
    methods={state:re.findall(r"Test Case '-\[(?:\w+\.)?PinkhaHeadingDestinationIntentTests (test\w+)\]' "+state,log)
             for state in ["started","passed","failed"]}
    assert methods=={"started":[],"passed":[],"failed":[]}
    proc=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
    proc.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
    proc.proc_listpids.restype=ctypes.c_int
    buf=(ctypes.c_int*1000000)();observed=[]
    for pid in ORIGINAL_PIDS:
        remaining();n=proc.proc_listpids(2,pid,buf,ctypes.sizeof(buf))
        assert 0<=n<ctypes.sizeof(buf) and n%4==0
        group=[x for x in list(buf)[:n//4] if x>0]
        row={"pid":pid,"pgid":pid,"pidAbsent":absent(pid),"groupAbsent":absent(pid,True),
             "groupMembers":group,"signalsSent":False,"numericObservationIsNotSignalAuthority":True}
        assert row["pidAbsent"] and row["groupAbsent"] and not group;observed.append(row)
    packets=[]
    prep=json.loads(records["cold-preparation.json"])
    for name,row in sorted(HISTORY_PACKETS.items()):
        assert prep[row["pathKey"]]==row["path"] and prep[row["hashKey"]]==row["sha256"]
        path=P(row["path"]);before=path.lstat()
        assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and before.st_uid==501 and path.resolve()==path
        assert before.st_size<=GIB and sha(path)==row["sha256"] and stable(path.lstat())==stable(before)
        packets.append({"path":str(path),"bytes":before.st_size,"sha256":row["sha256"]})
    return {"selectedFiles":[{"path":str(FAILED/name),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()} for name,data in sorted(records.items())],
            "extraFiles":[{"name":name,"path":EXTRA_FILES[name]["path"],"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()} for name,data in sorted(extra.items())],
            "stagedControls":checked,"originalHistoricalControlNodes":112,"actualOriginalProcesses":observed,
            "historicalIdentityContinuity":historical_identity,
            "actualResolveExit":0,"actualNativeExit":-15,"actualObservedMethods":methods,
            "actualCompletedNativeQualification":False,"actualGrammarExits":[x["exitCode"] for x in apps],
            "lastObservedLogicalBytes":39771986118,"lastObservedAllocatedBytes":48967680,
            "fourCompleteHistoricalPackets":packets,"originalResultAndLeasesKeptUnmodified":True,
            "originalManagedLeaseExitCode":125,"originalNativeChildWaitedCode":-15}

def original_package():
    freeze=json.loads(read_exact(FAILED/"prior-source-freeze.json",ACTUAL_DIRECT["prior-source-freeze.json"]["sha256"]))
    source=json.loads(read_exact(FAILED/"source-before.json",ACTUAL_DIRECT["source-before.json"]["sha256"]))
    assert freeze["source"]==SOURCE and freeze["sourceCount"]==301 and freeze["sourceBytes"]==3628921
    assert source==freeze["sourceManifest"] and len(source)==len(freeze["sourceGitBindings"])==301
    result=[]
    for name,row in sorted(source.items()):
        rel=P(name);assert not rel.is_absolute() and ".." not in rel.parts
        raw=read_exact(WORK/rel,row["sha256"],limit=8*MIB);st=(WORK/rel).lstat();git=freeze["sourceGitBindings"][name]
        assert len(raw)==row["size"]==git["literalBytes"] and row["sha256"]==git["literalSHA256"]
        assert git["source"]==SOURCE and git["gitMode"]=="100644" and stat.S_IMODE(st.st_mode)==git["filesystemMode"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==git["gitBlob"]
        result.append({"path":name,"bytes":len(raw),"sha256":row["sha256"],"gitBlob":git["gitBlob"],"mode":stat.S_IMODE(st.st_mode)})
    assert sum(x["bytes"] for x in result)==3628921
    contracts=json.loads(read_exact(FAILED/"source-contracts-before.json",ACTUAL_DIRECT["source-contracts-before.json"]["sha256"]))
    assert len(contracts)==len(freeze["originalContracts"])==13 and set(contracts)==set(freeze["originalContracts"])
    contract_result=[]
    for name,row in sorted(contracts.items()):
        expected=freeze["originalContracts"][name];path=P(row["path"])
        assert path==CONTRACTS/P(name) and row["path"]==expected["path"]
        data=read_exact(path,row["sha256"],limit=8*MIB)
        assert len(data)==row["bytes"]==expected["bytes"] and row["sha256"]==expected["sha256"]
        assert stat.S_IMODE(path.lstat().st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==expected["gitBlob"]
        contract_result.append({"path":str(path),"bytes":len(data),"sha256":row["sha256"],"gitBlob":expected["gitBlob"],"mode":row["mode"]})
    copies=json.loads(read_exact(FAILED/"cold-original-package-before.json",ACTUAL_DIRECT["cold-original-package-before.json"]["sha256"]))
    assert len(copies)==298 and set(copies)=={name for name in source if name.startswith("Modules/PinkhaKit/")}
    for name,row in sorted(copies.items()):
        path=FAILED/"original-package/PinkhaKit"/P(name).relative_to("Modules/PinkhaKit")
        data=read_exact(path,row["sha256"],limit=8*MIB)
        assert len(data)==row["size"]==source[name]["size"] and row["sha256"]==source[name]["sha256"]
        assert stat.S_IMODE(path.lstat().st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==row["gitBlob"]
    dependency=json.loads(read_exact(FAILED/"before-native-cold-dependency.json",ACTUAL_DIRECT["before-native-cold-dependency.json"]["sha256"]))
    raw=json.loads(read_exact(FAILED/"receipt.json",ACTUAL_DIRECT["receipt.json"]["sha256"]))
    dep=P(dependency["path"]);assert dep==P(raw["coldActualDependencyPath"]) and dep.parent==FAILED/"private-cache/scratch/checkouts"
    assert dep.resolve()==dep and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
    rows=json.loads(read_exact(FAILED/"dependency-before.json",ACTUAL_DIRECT["dependency-before.json"]["sha256"]))
    prior=json.loads(read_exact(FAILED/"prior-fc4-dependency-manifest.json",ACTUAL_DIRECT["prior-fc4-dependency-manifest.json"]["sha256"]))
    kit=json.loads(read_exact(OLD/"cold-r2-control-inputs/original-fc4-git-inputs.json","45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"))
    assert rows==prior and len(rows)==len(dependency["files"])==417
    assert kit["revision"]==dependency["head"] and set(kit["files"])==set(rows)==set(dependency["files"])
    stack=[dep];members=set();walked=0;dep_result=[]
    while stack:
        remaining();assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB;assert walked<4096
        path=stack.pop();st=path.lstat();walked+=1;rel=path.relative_to(dep)
        if rel.parts and rel.parts[0]==".git":continue
        assert not path.is_symlink()
        if stat.S_ISDIR(st.st_mode):stack.extend(path.iterdir());continue
        assert stat.S_ISREG(st.st_mode);name=str(rel);assert name in rows;members.add(name)
        data=read_exact(path,rows[name]["sha256"],limit=8*MIB);row=dependency["files"][name]
        assert len(data)==rows[name]["size"]==row["size"] and rows[name]["sha256"]==row["sha256"]
        assert stat.S_IMODE(st.st_mode)==row["mode"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==row["gitBlob"]==kit["files"][name]["gitBlob"]
        assert bool(st.st_mode&0o111)==(kit["files"][name]["mode"]=="100755")
        dep_result.append({"path":name,"bytes":len(data),"sha256":row["sha256"],"gitBlob":row["gitBlob"],"mode":row["mode"]})
    assert members==set(rows)
    prep=json.loads(read_exact(FAILED/"cold-preparation.json",ACTUAL_DIRECT["cold-preparation.json"]["sha256"]))
    pointers={}
    for group in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
        assert len(prep[group])==4
        for name,expected in sorted(prep[group].items()):
            assert name not in pointers;path=P(name);assert path.is_absolute() and ".." not in path.parts
            try:st=path.lstat()
            except FileNotFoundError:st=None
            if st is None:actual=None
            else:
                data=read_exact(path,limit=8*MIB);actual={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            assert actual==expected;pointers[name]=actual
    assert len(pointers)==16
    assert not os.path.lexists("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review")
    return {"source":SOURCE,"files":result,"filesCount":301,"bytes":3628921,"originalContracts":contract_result,
            "originalContractsCount":13,"originalColdCopyCount":298,"originalDependencyFiles":sorted(dep_result,key=lambda x:x["path"]),
            "originalDependencyFilesCount":417,"originalDependency":dependency["head"],"priorPointers":pointers,
            "fixtureMethodsUnchanged":10,"actualAppGrammarOnly":3,"nativeAcceptanceInferred":False}

files={};parsed={}
for key,p in [("receipt",OUT/"receipt.json"),("lease",LEDGER/"leases"/"pinkha-heading-destination-cold-r2-current-state-custody-r2.json"),("source",OUT/"executed-failure-custody.py")]:
 b,row=read(p,"cf9f9ab613da4527d1932a4bedfb21cb7cebab0be87eb465fe75686be729662c" if key=="source" else None)
 row["base64"]=base64.b64encode(b).decode();files[key]=row
 if key!="source":parsed[key]=json.loads(b)
r,l=parsed["receipt"],parsed["lease"]
assert r["agent_id"]==AGENT and r["conversation_id"]==CONV and r["attempt"]==ATTEMPT
assert r["sourceSHA256"]=="cf9f9ab613da4527d1932a4bedfb21cb7cebab0be87eb465fe75686be729662c"
assert r["status"]=="CURRENT_STATE_BUILD_INTERRUPTION_SEALED_HISTORICAL_CONTINUITY_FAILED" and r["exit"]==0 and r["allOwnChildrenClosed"] is True and r["closure_pending"] is False
assert not r.get("error") and r["originalFailureCustodyComplete"] is True
assert r["nativeInvocations"]==0 and r["oldNativeTests"] is None and r["actualCases"] is None
assert r["oldResolveExit"]==0 and r["oldNativeExit"]==-15 and r["oldNativeDispatched"] is True
assert r["oldNativeResult"]=="BUILD_INTERRUPTED_AT_LOGICAL_BYTE_CEILING"
assert r["cacheReuseAuthorized"] is False and r["originalOwnersReleased"] is False
assert r["originalBefore"]==r["originalAfter"] and r["originalPackageBefore"]==r["originalPackageAfter"]
assert r["schema"]=="pinkha.heading-destination-cold-r2-current-state-failure-custody/2" and r["run"]==RUN
assert r["historicalPhysicalIdentityContinuity"]=="FAILED" and r["historicalMetadataChangeCause"]=="UNATTRIBUTED"
assert r["originalCustodyJob"]=="job_b54f0715df93" and r["originalCustodyStatus"]=="FAILED_PREWRITE_HISTORICAL_IDENTITY_CHECK"
assert r["currentStateCustodyProfile"]=="EXACT_NINE_PINNED_OBSERVATIONS_PLUS_103_ORIGINAL_BINDINGS"
assert [r["oldNativeObservedStartedMethods"],r["oldNativeObservedPassedMethods"],r["oldNativeObservedFailedMethods"]]==[0,0,0]
assert r["originalLeaseWrites"] is False and r["originalReceiptWrites"] is False and r["originalSourceWrites"] is False
assert l["agent_id"]==AGENT and l["conversation_id"]==CONV and l["workspace"]==str(OUT)
assert l["state"]=="finished" and l["exit"]==0 and l["closure_pending"] is False and l["closure_state"]=="verified"
assert l["pid"]==r["controller_pid"] and l["pgid"]==r["controller_pgid"]
assert l["schema"]=="pinkha.heading-destination-cold-r2-current-state-custody-lease/2"
assert l["run"]==RUN and l["phase"]==ATTEMPT+"-current-state-custody-r2"
assert l["withinHeldOriginalAllocation"] is True and l["estimate_incremental_bytes"]==1024*MIB and l["estimate_memory_bytes"]==256*MIB
assert len(r["commands"])==2 and [x["label"] for x in r["commands"]]==["read-1","read-2"]
pairs=[("custody-controller",r["controller_pid"],r["controller_pgid"])]
for x in r["commands"]:
 assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
 pairs.append((x["label"],x["pid"],x["pgid"]))
fixed=ORIGINAL_PIDS
assert [x["pid"] for x in r["originalBefore"]["actualOriginalProcesses"]]==fixed
for x in r["originalBefore"]["actualOriginalProcesses"]:pairs.append(("original-"+str(x["pid"]),x["pid"],x["pgid"]))
assert len(r["actualChildClosure"])==2
assert {x["pid"] for x in r["actualChildClosure"]}=={x["pid"] for x in r["commands"]}
assert all(x["historicallyClosed"] is True and x["parentReaped"] is True and x["signalAuthorityRetired"] is True for x in r["actualChildClosure"])
def absent(n,group=False):
 assert type(n) is int and n>1
 try:(os.killpg if group else os.kill)(n,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
locks=[]
for name,path in ORIGINAL_LOCKS.items():
 p=Path(path);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_uid==501
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True,"noCreateOrWrite":True})
 finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",r["manifestSHA256"])
mrow["base64"]=base64.b64encode(b).decode();files["manifest"]=mrow
manifest=json.loads(b);rows=manifest["rows"];assert manifest["attempt"]==ATTEMPT and len(rows)==manifest["members"]==1651
assert manifest["schema"]=="pinkha.heading-destination-cold-r2-current-state-full-manifest/2"
assert manifest["noNativeReplay"] is True and manifest["historicalPhysicalIdentityContinuity"]=="FAILED" and manifest["historicalMetadataChangeCause"]=="UNATTRIBUTED"
assert manifest["maximumLogicalFileBytes"]==manifest["maximumSingleLogicalFileBytes"]==64*GIB
assert manifest["actualLogicalFileBytes"]==40117252348
assert manifest["actualAllocatedPathBytes"]==sum(row["allocatedBytes"] for row in rows.values())
assert manifest["accessTimeExcludedOnlyFromStabilityComparison"] is True and manifest["metadataIncludesXattrsFlagsCreationAndHardlinkIdentity"] is True
assert manifest["allocatedBytesArePerPathNotUniqueExtentAccounting"] is True
b,profile_row=read(OUT/"current-state-identity-profile.json",manifest["currentStateIdentityProfileSHA256"])
profile_row["base64"]=base64.b64encode(b).decode();files["currentStateProfile"]=profile_row
profile=json.loads(b)
assert profile==r["originalBefore"]["historicalIdentityContinuity"]
assert profile["historicalPhysicalIdentityContinuity"]=="FAILED" and profile["cause"]=="UNATTRIBUTED"
assert profile["historicalContinuityAccepted"] is False and profile["originalMetadataWritten"] is False
assert profile["observedCurrentDiscrepancies"]==CURRENT_METADATA_OBSERVATIONS and profile["provenance"]==CURRENT_METADATA_PROVENANCE
assert len(profile["historicalExpectedRows"])==112 and profile["unchangedHistoricalRows"]==103 and profile["exactChangedRows"]==9 and profile["currentStateProfileValidated"] is True
archive=OUT/"complete-original-failure.tar.gz"
EXPECTED_ARCHIVE=json.loads('{"allMembersReadBack":true,"bytes":485963673,"fileBytes":40117252348,"fullOriginalTreesStable":true,"hardlinkTopologyAndXattrsRecordedInManifest":true,"members":1651,"noSparseLayoutRestoreOrDeletionQualification":true,"originalAllocationMetadataRecorded":true,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-cold-r2-current-state-custody-r2/complete-original-failure.tar.gz","sha256":"dc7fead72d0a698671970426ef10b8e29f5fc84af3d563bea5341e79289300ff","sparseLogicalBytesPreserved":true}')
assert r["originalFailureArchive"]==EXPECTED_ARCHIVE
assert archive.stat().st_size==EXPECTED_ARCHIVE["bytes"] and stream_hash(archive)==EXPECTED_ARCHIVE["sha256"]
seen=set();total=0
with tarfile.open(archive,"r|gz") as tf:
 for member in tf:
  remaining();assert member.name in rows and member.name not in seen;seen.add(member.name);row=rows[member.name]
  assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
  assert member.pax_headers["mtime"]==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
  if row["type"]=="directory":assert member.isdir()
  elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"]
  else:
   assert member.isfile() and member.size==row["size"];h=hashlib.sha256();count=0
   with tf.extractfile(member) as f:
    for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
   assert count==row["size"] and h.hexdigest()==row["sha256"];total+=count
assert seen==set(rows) and total==40117252348
assert manifest["originalSparseFilesNotRewritten"] is True and manifest["sparseExtentRestorationQualified"] is False
assert manifest["allocationBlocksRecorded"] is True
def native_path(name):
    if name=="custody-profile/current-state-identity-profile.json":return OUT/"current-state-identity-profile.json"
    if name=="original-controls" or name.startswith("original-controls/"):return OLD/name.removeprefix("original-controls/") if name!="original-controls" else OLD
    if name.startswith("original-source/"):return WORK/name.removeprefix("original-source/")
    if name.startswith("original-contracts/"):return CONTRACTS/name.removeprefix("original-contracts/")
    if name.startswith("original-evidence/"):return P(EXTRA_FILES[name.removeprefix("original-evidence/")]["path"])
    if name.startswith("historical-packets/"):return P(HISTORY_PACKETS[name.removeprefix("historical-packets/")]["path"])
    if name.startswith("historical-pointers/"):return ROOT/name.removeprefix("historical-pointers/")
    assert name.startswith("original-locks/") and name.count("/")==1
    return P(ORIGINAL_LOCKS[name.split("/",1)[1]])

print(json.dumps({"schema":"pinkha.heading-current-state-sealed-accounting-rows/1","manifestSHA256":r["manifestSHA256"],"archiveSHA256":EXPECTED_ARCHIVE["sha256"],"rows":[{"name":name,**{key:row[key] for key in ("type","size","blocks512","allocatedBytes","dev","ino","nlink")}} for name,row in sorted(rows.items())],"retainedStateOnly":True,"liveSampleAttributionInferred":False},sort_keys=True,separators=(",",":")),file=sys.stderr,flush=True)
for help_name in ("cold-query-0.log","cold-query-1.log"):
 remaining()
 help_member="original-controls/"+ATTEMPT+"/"+help_name
 if help_member not in rows:
  print(json.dumps({"schema":"pinkha.heading-current-state-original-help-unavailable/1","name":help_member,"reason":"ABSENT_FROM_SEALED_MANIFEST","optionalHelpReadSkipped":True,"newCommandInvoked":False},sort_keys=True,separators=(",",":")),file=sys.stderr,flush=True)
  continue
 help_row=rows[help_member]
 assert help_row["type"]=="file" and 0<=help_row["size"]<=MIB
 help_raw=read_exact(native_path(help_member),help_row["sha256"],limit=MIB)
 assert len(help_raw)==help_row["size"] and len(help_raw)<=MIB
 print(json.dumps({"schema":"pinkha.heading-current-state-original-help/1","name":help_member,"path":str(native_path(help_member)),"bytes":len(help_raw),"sha256":help_row["sha256"],"base64":base64.b64encode(help_raw).decode(),"newCommandInvoked":False},sort_keys=True,separators=(",",":")),file=sys.stderr,flush=True)

nonempty_xattrs=0
for name,row in rows.items():
 remaining();p=native_path(name);a=p.lstat()
 assert (stat.S_IMODE(a.st_mode),a.st_uid,a.st_gid,a.st_mtime_ns,a.st_ctime_ns,a.st_dev,a.st_ino,a.st_nlink,getattr(a,"st_birthtime",None),getattr(a,"st_flags",None))==(row["mode"],row["uid"],row["gid"],row["mtime_ns"],row["ctime_ns"],row["dev"],row["ino"],row["nlink"],row["birthtime"],row["flags"]),json.dumps({"schema":"pinkha.heading-current-state-live-metadata-mismatch/1","nativePath":str(p),"archiveName":name,"fieldNames":("mode","uid","gid","mtime_ns","ctime_ns","dev","ino","nlink","birthtime","flags"),"expected":(row["mode"],row["uid"],row["gid"],row["mtime_ns"],row["ctime_ns"],row["dev"],row["ino"],row["nlink"],row["birthtime"],row["flags"]),"observed":(stat.S_IMODE(a.st_mode),a.st_uid,a.st_gid,a.st_mtime_ns,a.st_ctime_ns,a.st_dev,a.st_ino,a.st_nlink,getattr(a,"st_birthtime",None),getattr(a,"st_flags",None)),"differentFields":[key for key,before,after in zip(("mode","uid","gid","mtime_ns","ctime_ns","dev","ino","nlink","birthtime","flags"),(row["mode"],row["uid"],row["gid"],row["mtime_ns"],row["ctime_ns"],row["dev"],row["ino"],row["nlink"],row["birthtime"],row["flags"]),(stat.S_IMODE(a.st_mode),a.st_uid,a.st_gid,a.st_mtime_ns,a.st_ctime_ns,a.st_dev,a.st_ino,a.st_nlink,getattr(a,"st_birthtime",None),getattr(a,"st_flags",None))) if before!=after]},sort_keys=True,separators=(",",":"))
 if row["type"]=="file":assert stat.S_ISREG(a.st_mode) and a.st_size==row["size"] and stream_hash(p)==row["sha256"]
 elif row["type"]=="directory":assert stat.S_ISDIR(a.st_mode)
 else:assert stat.S_ISLNK(a.st_mode) and os.readlink(p)==row["target"]
 attrs=native_xattrs(p);assert attrs==row["xattrsBase64"]
 nonempty_xattrs+=bool(attrs)
 assert a.st_blocks==row["blocks512"] and a.st_blocks*512==row["allocatedBytes"]
 assert stable(a)==stable(p.lstat()) and p.lstat().st_blocks==a.st_blocks
# Reconstruct complete membership; no .build, .next, Git, source or cache filtering.
members=set()
def collect(p,name):
 remaining();assert len(members)<1651 and name not in members;members.add(name)
 a=p.lstat()
 if stat.S_ISDIR(a.st_mode):
  for child in p.iterdir():collect(child,name+"/"+child.name)
collect(OUT/"current-state-identity-profile.json","custody-profile/current-state-identity-profile.json")
collect(OLD,"original-controls")
source_manifest=json.loads(read_exact(FAILED/"source-before.json",ACTUAL_DIRECT["source-before.json"]["sha256"]))
assert len(source_manifest)==301
for name in sorted(source_manifest):collect(WORK/name,"original-source/"+name)
contract_manifest=json.loads(read_exact(FAILED/"source-contracts-before.json",ACTUAL_DIRECT["source-contracts-before.json"]["sha256"]))
assert len(contract_manifest)==13
for name,row in sorted(contract_manifest.items()):collect(P(row["path"]),"original-contracts/"+name)
for name,row in sorted(EXTRA_FILES.items()):collect(P(row["path"]),"original-evidence/"+name)
for name,row in sorted(HISTORY_PACKETS.items()):collect(P(row["path"]),"historical-packets/"+name)
for name,path in sorted(ORIGINAL_LOCKS.items()):collect(P(path),"original-locks/"+name)
prep=json.loads(read_exact(FAILED/"cold-preparation.json",ACTUAL_DIRECT["cold-preparation.json"]["sha256"]))
for group in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
 for path,row in sorted(prep[group].items()):
  if row is not None:collect(P(path),"historical-pointers/"+str(P(path).relative_to(ROOT)))
assert members==set(rows)
current_original=original_bindings()
assert current_original==r["originalAfter"]
current_package=original_package()
assert current_package==r["originalPackageAfter"]
originals=current_original["selectedFiles"]+current_original["extraFiles"]
assert len(current_original["selectedFiles"])==21 and len(current_original["extraFiles"])==20
assert len(originals)==41 and len(observations)==23
assert current_original["historicalIdentityContinuity"]==profile
assert current_package["filesCount"]==301 and current_package["bytes"]==3628921
assert current_package["originalContractsCount"]==13 and current_package["originalColdCopyCount"]==298
assert current_package["originalDependencyFilesCount"]==417 and len(current_package["priorPointers"])==16
assert current_package["fixtureMethodsUnchanged"]==10 and current_package["actualAppGrammarOnly"]==3 and current_package["nativeAcceptanceInferred"] is False
summary={"schema":"pinkha.heading-current-state-complete-custody-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "files":files,"observations":observations,"locks":locks,"originalBindings":originals,"original301Files":current_package["files"],
 "original13Contracts":current_package["originalContracts"],"originalColdCopyCount":current_package["originalColdCopyCount"],
 "original417DependencyFiles":current_package["originalDependencyFiles"],"original16Pointers":current_package["priorPointers"],
 "originalStagedControls":current_original["stagedControls"],"historicalIdentityProfile":profile,
 "actualResolveExit":0,"actualNativeExit":-15,"actualTests":None,"actualCases":None,
 "actualObservedMethods":current_original["actualObservedMethods"],"actualGrammarExits":current_original["actualGrammarExits"],
 "originalRawResultAndLeasesUnchanged":True,"custodyPass":True,"archive":r["originalFailureArchive"],
 "all1651MembersIndependentlyReadAndMatched":True,"all1651OriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact":True,
 "logicalFileBytes":total,"nonemptyXattrNodes":nonempty_xattrs,"actualCustodyControllerAndChildrenClosed":True,
 "historicalPhysicalIdentityContinuity":"FAILED","historicalMetadataChangeCause":"UNATTRIBUTED",
 "originalPrewriteCustodyPID":None,"originalPrewriteCustodyPIDState":"UNKNOWN",
 "previousReader22202FreshAbsenceClaimed":False,"currentReaderFreshSelfAbsenceClaimed":False,
 "metadataReader70115RootAcceptanceSHA256":"88b3e99e4e29fab3b2e0e26a5ee4003276d8d37f93721ae256a773cdf61e2182",
 "noSourceOrLeaseWrites":True,"sparseExtentRestoreOrDeletionQualified":False,"resourceReleaseRequiresRootDisposition":True}
payload=json.dumps(summary,sort_keys=True)
assert len(payload.encode())<=16*MIB
assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB
print(payload)
