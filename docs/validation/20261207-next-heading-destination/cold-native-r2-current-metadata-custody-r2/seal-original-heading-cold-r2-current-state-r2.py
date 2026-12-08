#!/usr/bin/env python3
"""Bounded current-state Heading cold-R2 custody; historical continuity FAILED."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,re,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time,traceback
from pathlib import Path as P
MIB,GIB=1024**2,1024**3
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
phase=OUT
leasepath=LEDGER/"leases"/"pinkha-heading-destination-cold-r2-current-state-custody-r2.json"
ACTUAL_DIRECT=json.loads('{".heading-cold-owner.json":{"bytes":613,"sha256":"b34a82abba6c6fcad9959164f0ffc02aa3c88f5530d59ea6c05b3421b00b8f64"},"PinkhaAuthoringSidebar-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestination-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"PinkhaNativeHeadingDestinationTests-grammar.log":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},"app-grammar.json":{"bytes":2809,"sha256":"9340ed5559ba2bd0a0ceac0db4b0d731e853ddbbdeb21c82de893b1e41f16639"},"before-native-cold-dependency.json":{"bytes":122784,"sha256":"08e41b75407df5c7fd2a61baa5a2953994fac72a3884f194e223bfc5da3a1583"},"cold-budget-observations.jsonl":{"bytes":41497,"sha256":"6e2482e305c6398ae2c80ad30d82427631810025d749e0985655493cf26a3b1c"},"cold-original-package-before.json":{"bytes":81062,"sha256":"e1510d9db24cff2d8ce42fb859e612ad30b1e532f6ebf3c6335a35d55eef4713"},"cold-preparation.json":{"bytes":4368,"sha256":"d62220b5930e8b97d97d32948550618a504bf57edb77ec612a39028a17c935e7"},"controller-error.json":{"bytes":1574804,"sha256":"0450da13eafdd722fe833fb5a5566a7d729742b2cef6c6c190344761e4cd72aa"},"dependency-before.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"managed-lease-closure.json":{"bytes":24629,"sha256":"156f763407ff0d87c14d3fe580cb60110e4186821f51bb7519f1bfe2791ab38d"},"pid.json":{"bytes":68,"sha256":"1bb46c2d6d1f9667e40326506fa67f1495b096b53e937e4a37e70422b22fdafa"},"prior-fc4-dependency-manifest.json":{"bytes":78550,"sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},"prior-source-freeze.json":{"bytes":190731,"sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"progress.jsonl":{"bytes":7328,"sha256":"d1cbd598d10c897e1614bba3fafc029aa9a7a27873207270bdeb0951f5471751"},"receipt.json":{"bytes":1601562,"sha256":"6a5c950bf42a73f0f3d5b6edce4010ce6eb00be4c696de25d58bb1e9a4de4b3c"},"source-before.json":{"bytes":58977,"sha256":"59ea8c04a4a8f0d5874eb7b775bb3385dd0e28a3f409334e7c383ff3dde6487a"},"source-contracts-before.json":{"bytes":5075,"sha256":"bbf0e4041dd7e7a944b06c61204c18a5dfc01826560a784ab211f5083f29eb12"},"swift-resolve.log":{"bytes":376,"sha256":"dff5702a7f9ef2b668cd26b6ebe7bb5ac8166c8e0cc0466a35d64784e9155c09"},"swift-test.log":{"bytes":79,"sha256":"412f4ae722d0ca7e9341e49dfaa968f79d0a5c98336e0e6696c6ef43a702c81f"}}')
EXTRA_FILES=json.loads('{"accepted-excerpt/custodyLease.json":{"bytes":2686,"path":"/Users/m1/.local/state/mac-storage/leases/pinkha-excerpt-find-success-custody-r1.json","sha256":"2e2a2eb611a2f590d818783c41e8fb18aa78a56c1a791412037d5e93bae18407"},"accepted-excerpt/custodyReceipt.json":{"bytes":1227079,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-controller.json","sha256":"cf57405d13ce255a2ea5f98a3f9d7bcd4539573e6447b08c21bfbf92e5eee49a"},"accepted-excerpt/independentCustodyClosure.json":{"bytes":34291,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/success-seal-r1-independent-closure.json","sha256":"891f9ad2047e9c5481fd13463983210b04f5515e4840ed94822e115fe315f71f"},"accepted-excerpt/inputMap.json":{"bytes":21173,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1-metadata/verification-inputs.json","sha256":"01e1399617f94cf65975618b3f54986225e3f41e390fe337d4f466d481121fa0"},"accepted-excerpt/native-binaryManifest.json":{"bytes":8299,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/binary-manifest.json","sha256":"9b7d0512409aef415778f58492c237528994bcf556ff0609060afd0b881f20eb"},"accepted-excerpt/native-independentClosure.json":{"bytes":15912,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/independent-readback-r1/receipt.json","sha256":"a9f881b1509c2c47001d0d1a1befc70727d4bfabfed2f88ce71aabd57109f54e"},"accepted-excerpt/native-log.json":{"bytes":10341,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/swift-test.log","sha256":"cec4b3fd506389f65efcd6faf0f050c030ed5b3d5c5493ba30645313326d2438"},"accepted-excerpt/native-managedClosure.json":{"bytes":4127,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/managed-lease-closure.json","sha256":"ee51857bb0e7834fc74efa16f8a36f69121475adf978ac8a9662e9056a28e9fd"},"accepted-excerpt/native-managedLease.json":{"bytes":3110,"path":"/Users/m1/.local/state/mac-storage/leases/85e0f5a68b3410efcdb673f3.direct-swiftpm.json","sha256":"15ab4486916289b05db99e2d9ed4556f44be5178b6d367d709808a8dc92a9444"},"accepted-excerpt/native-receipt.json":{"bytes":1332113,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json","sha256":"e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"},"accepted-excerpt/rootProof.json":{"bytes":2182927,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json","sha256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe"},"accepted-excerpt/rootProofIndependentClosure.json":{"bytes":6771,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json","sha256":"317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"},"dispatch/controller-cold-r2-dispatch.json":{"bytes":569,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/controller-cold-r2-dispatch.json","sha256":"0a802b54dba099f9790e5a36e65bc4f7af90079a391d5a7922a8db00852f119d"},"leases/original-native.json":{"bytes":17197,"path":"/Users/m1/.local/state/mac-storage/leases/f69cf7336cbd8537f0da6502.direct-swiftpm.json","sha256":"bb5ef77ec9c489fb25e29c9a534168459a9839fe8cc2a63f50edbb62c2637c15"},"pins/parent.json":{"bytes":433,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find/.storage-pin","sha256":"43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189"},"pins/workspace.json":{"bytes":449,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination/.storage-pin","sha256":"bd94bd161729cec4b6b8bab3e35ce56e279f12930742bd2bd741d6d7c82ac671"},"source-stage/actual-stage.json":{"bytes":1495720,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/cold-controller-stage-r2.json","sha256":"a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"},"source-stage/sourceClosure.json":{"bytes":16876,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2-independent-closure.json","sha256":"6683e61d2a64f295ff68d12c5e3f307d6348fa1b479c8f3508b5174a47b38173"},"source-stage/sourceFreeze.json":{"bytes":190731,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/native-source-freeze-r2.json","sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},"source-stage/sourcePhase.json":{"bytes":1736604,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-destination-preclaim/source-full-package-freeze-r2.json","sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a"}}')
HISTORY_PACKETS=json.loads('{"excerpt.tar.gz":{"hashKey":"previousPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/excerpt-find-307b962-evidence-r1.tar.gz","pathKey":"previousPacket","sha256":"6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"},"heading.tar.gz":{"hashKey":"historicalHeadingPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/heading-hierarchy-native/heading-hierarchy-13f560-evidence-r1.tar.gz","pathKey":"historicalHeadingPacket","sha256":"a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a"},"study.tar.gz":{"hashKey":"historicalStudyPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/source-study-native/source-study-22302a3-evidence-r1.tar.gz","pathKey":"historicalStudyPacket","sha256":"6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"},"topic.tar.gz":{"hashKey":"historicalTopicPacketSHA256","path":"/Users/m1/builds/pinkha-next-255b921a/topic-questions-native/topic-questions-c9fea61-evidence-r2.tar.gz","pathKey":"historicalTopicPacket","sha256":"aaa251acdca979724ee933ff68d60df846cf5c9f19e72da8827ba4b0527bf3c1"}}')
ORIGINAL_LOCKS=json.loads('{"accepted-excerpt-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/013801835c76e3ef8fff6b25.workspace.lock","heading-workspace.lock":"/Users/m1/.local/state/mac-storage/locks/e23e412db3acf3f819a12ca1.workspace.lock","research-native.lock":"/Users/m1/builds/pinkha-next-255b921a/.research-native.lock"}')
CUSTODY_PEERS=json.loads('[{"agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","diskBytes":268435456,"memoryBytes":268435456,"owner":"/root"},{"agent_id":"agent-e5f3e53795564c35a8d9e0db3f7368b4","diskBytes":67108864,"endedNativeAuthority":"6c91712f4f0312521a6edc168d604c02d383455bb7d109fe61aef13b3fb5dc4c","memoryBytes":268435456,"owner":"/root/engine_editor_r2"},{"agent_id":"agent-8af61d3d52e94198b2d2a0e250635bbb","diskBytes":167772160,"endedNativeAuthority":"bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf","memoryBytes":268435456,"owner":"/root/pdf_export_r2"}]')
ORIGINAL_PIDS=json.loads('[60101,60137,60138,60139,60261,60262,60263,60264,60265,60266,60269,60270,60271,60272,60273,60274,60279,60280,60281,60282]')
APP_PATHS=json.loads('["Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingDestination.swift","AnytypeTests/Pinkha/Authoring/PinkhaNativeHeadingDestinationTests.swift","Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift"]')
CURRENT_METADATA_OBSERVATIONS=json.loads('{"mac1-heading-destination-cold-r1":{"current":{"blocks512":0,"children":["cache-reuse.json","canonical-mac_storage.py","canonical-phase-accounting-r2.py","closed-engine-phase-proof-0.json","closed-engine-phase-proof-1.json","cold-preparation.json","controller-error.json","host-AGENTS.md","owned-storage-pin.txt","peer-budget-closure-bindings.json","primary-legacy-native03-current-closure.json","primary-legacy-primary.json","primary-root-cold-r4-receipt.json","prior-excerpt-find10-binary-manifest.json","prior-excerpt-find10-custody-finished-lease.json","prior-excerpt-find10-independent-closure.json","prior-excerpt-find10-input-map.json","prior-excerpt-find10-log.json","prior-excerpt-find10-managed-finished-lease.json","prior-excerpt-find10-pointers-before.json","prior-excerpt-find10-receipt.json","prior-excerpt-find10-root-independent-closure.json","prior-excerpt-find10-root-proof.json","prior-excerpt-find10-sealer-independent-closure.json","prior-excerpt-find10-sealer-receipt.json","prior-fc4-dependency-manifest.json","prior-heading-hierarchy10-binary-manifest.json","prior-heading-hierarchy10-custody-finished-lease.json","prior-heading-hierarchy10-independent-closure.json","prior-heading-hierarchy10-input-map.json","prior-heading-hierarchy10-log.json","prior-heading-hierarchy10-managed-finished-lease.json","prior-heading-hierarchy10-pointers-before.json","prior-heading-hierarchy10-receipt.json","prior-heading-hierarchy10-root-independent-closure.json","prior-heading-hierarchy10-root-proof.json","prior-heading-hierarchy10-sealer-independent-closure.json","prior-heading-hierarchy10-sealer-receipt.json","prior-source-freeze.json","prior-source-stage-independent-closure.json","prior-source-stage-receipt.json","prior-source-study10-binary-manifest.json","prior-source-study10-custody-finished-lease.json","prior-source-study10-independent-closure.json","prior-source-study10-input-map.json","prior-source-study10-log.json","prior-source-study10-managed-finished-lease.json","prior-source-study10-pointers-before.json","prior-source-study10-receipt.json","prior-source-study10-root-independent-closure.json","prior-source-study10-root-proof.json","prior-source-study10-sealer-independent-closure.json","prior-source-study10-sealer-receipt.json","prior-topic-r1-independent-closure.json","prior-topic-r1-managed-finished-lease.json","prior-topic-r1-packet-binding.json","prior-topic-r1-products-manifest.json","prior-topic-r1-receipt.json","prior-topic-r2-no-dispatch-closure.json","prior-topic-r2-no-dispatch-packet.json","prior-topic-r2-no-dispatch-receipt.json","prior-topic-r3-no-dispatch-closure.json","prior-topic-r3-no-dispatch-packet.json","prior-topic-r3-no-dispatch-receipt.json","prior-topic-r3-no-dispatch-sealer.json","prior-topic-root-verification-inputs.json","prior-topic10-binary-manifest.json","prior-topic10-failed-sealer-r1.json","prior-topic10-finalReadback","prior-topic10-independent-closure.json","prior-topic10-log","prior-topic10-managed-finished-lease.json","prior-topic10-receipt.json","prior-topic10-root-proof.json","prior-topic10-sealerReceipt","progress.jsonl","source-before.json","source-contracts-before.json"],"ctimeNs":1796682831561309840,"device":16777232,"gid":20,"inode":126804565,"mode":493,"mtimeNs":1796682831561309840,"nlink":80,"size":2560,"type":"directory","uid":501},"differences":["mtimeNs"],"expected":{"device":16777232,"gid":20,"inode":126804565,"mode":493,"mtimeNs":1796672896829536529,"type":"directory","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-receipt.json":{"current":{"blocks512":2328,"bytes":1190763,"ctimeNs":1796682827126048119,"device":16777232,"gid":20,"inode":127088121,"mode":420,"mtimeNs":1796672895527342658,"nlink":1,"sha256":"9c2aa72a1cd25c2b1cb17d5d837f4636096a4fbad435256a9f337c3f928a3e71","size":1190763,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1190763,"device":16777232,"gid":20,"inode":126804579,"mode":420,"mtimeNs":1796672895527342658,"sha256":"9c2aa72a1cd25c2b1cb17d5d837f4636096a4fbad435256a9f337c3f928a3e71","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-root-proof.json":{"current":{"blocks512":2592,"bytes":1325339,"ctimeNs":1796682818429425834,"device":16777232,"gid":20,"inode":127086404,"mode":420,"mtimeNs":1796672895528139197,"nlink":1,"sha256":"a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a","size":1325339,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1325339,"device":16777232,"gid":20,"inode":126804583,"mode":420,"mtimeNs":1796672895528139197,"sha256":"a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-heading-hierarchy10-sealer-receipt.json":{"current":{"blocks512":2136,"bytes":1092485,"ctimeNs":1796682831561309798,"device":16777232,"gid":20,"inode":127088967,"mode":420,"mtimeNs":1796672895526957242,"nlink":1,"sha256":"48b8e41684c251a1f2912ef41f4fb1ba8e693b4745ba9cce26cf6dda059113e7","size":1092485,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1092485,"device":16777232,"gid":20,"inode":126804578,"mode":420,"mtimeNs":1796672895526957242,"sha256":"48b8e41684c251a1f2912ef41f4fb1ba8e693b4745ba9cce26cf6dda059113e7","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-stage-receipt.json":{"current":{"blocks512":3392,"bytes":1736604,"ctimeNs":1796682799791636796,"device":16777232,"gid":20,"inode":127083127,"mode":420,"mtimeNs":1796672896041040474,"nlink":1,"sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a","size":1736604,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1736604,"device":16777232,"gid":20,"inode":126804634,"mode":420,"mtimeNs":1796672896041040474,"sha256":"cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-receipt.json":{"current":{"blocks512":2400,"bytes":1228353,"ctimeNs":1796682825333212174,"device":16777232,"gid":20,"inode":127087771,"mode":420,"mtimeNs":1796672895638182551,"nlink":1,"sha256":"a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438","size":1228353,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1228353,"device":16777232,"gid":20,"inode":126804591,"mode":420,"mtimeNs":1796672895638182551,"sha256":"a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-root-proof.json":{"current":{"blocks512":3440,"bytes":1759484,"ctimeNs":1796682799543785383,"device":16777232,"gid":20,"inode":127083084,"mode":420,"mtimeNs":1796672895638891216,"nlink":1,"sha256":"9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb","size":1759484,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1759484,"device":16777232,"gid":20,"inode":126804595,"mode":420,"mtimeNs":1796672895638891216,"sha256":"9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-source-study10-sealer-receipt.json":{"current":{"blocks512":2224,"bytes":1135039,"ctimeNs":1796682829070026698,"device":16777232,"gid":20,"inode":127088526,"mode":420,"mtimeNs":1796672895637798260,"nlink":1,"sha256":"830d83f9c967f83ae9ff257caa1ff6d6abcd64c6100ce6bd9176acb5817e8d84","size":1135039,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1135039,"device":16777232,"gid":20,"inode":126804590,"mode":420,"mtimeNs":1796672895637798260,"sha256":"830d83f9c967f83ae9ff257caa1ff6d6abcd64c6100ce6bd9176acb5817e8d84","type":"file","uid":501}},"mac1-heading-destination-cold-r1/prior-topic10-root-proof.json":{"current":{"blocks512":2384,"bytes":1219183,"ctimeNs":1796682825774128941,"device":16777232,"gid":20,"inode":127087851,"mode":420,"mtimeNs":1796672895431765310,"nlink":1,"sha256":"1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a","size":1219183,"type":"file","uid":501},"differences":["inode"],"expected":{"bytes":1219183,"device":16777232,"gid":20,"inode":126804573,"mode":420,"mtimeNs":1796672895431765310,"sha256":"1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a","type":"file","uid":501}}}')
CURRENT_METADATA_PROVENANCE=json.loads('{"actualCompleteGCPValidation":{"bytes":24469,"gitBlob":"e85522748b664775be3bb40a91fcca2571779bd2","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/complete-actual-metadata-read-validation-r1.json","sha256":"01dc5f0b92bf54cf9e8140699271bccc1aea6df1469d9ce6739711d0f1ddf62e"},"actualMetadataRead":{"bytes":236682,"gitBlob":"dbaf896760b94ec490b6eab2da225014ecf5f469","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actual-heading-custody-initial-refusal-r1.json","sha256":"b33a42938b96a406bee8b43640b4b2001cb84d6b50cc5f92d19a50be01dd24cf"},"exactChangedRows":9,"metadataChangeCause":"UNATTRIBUTED","metadataReadFreshRemoteAbsenceObserved":false,"metadataReadPGID":70115,"metadataReadPID":70115,"metadataWrite":false,"nativeReplay":false,"observedHistoricalRows":112,"originalCustodyCurrentNumericClosureClaimed":false,"originalCustodyJob":"job_b54f0715df93","originalCustodyPID":null,"originalCustodyPIDReason":"Not emitted before the original prewrite assertion","originalCustodySourceSHA256":"84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd","originalHistoricalPhysicalIdentityContinuity":"FAILED","physicalIdentityContinuityAccepted":false,"rootActualMetadataReview":{"bytes":23390,"gitBlob":"508e529c5a434ad02a5b81e337558df961102219","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/root-complete-actual-refusal-metadata-review-r1.json","sha256":"1b2fe32b7345c26350dcd7b829086673cc8b818d98a7d65d2c64c7ae2a7a7f27"},"rootSourceAllocation":{"bytes":70769,"gitBlob":"13de3bc07541945ab9414154989375801f0f2afc","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/root-current-state-custody-successor-source-allocation-r1.json","sha256":"57d4dfdfaa05364f01da471d38c3d6bdd9168141205b558ccd1093c760088d18"},"schema":"pinkha-heading-cold-r2-current-metadata-profile/1","sparseExtentRestorationQualified":false,"unchangedHistoricalRows":103}')
START=time.monotonic();DEADLINE=START+480;HARD_DEADLINE=START+540
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
finalizing=False;cancel_requested=None;lease=None;small_number=0;budget_last=0
children=[];locks=[];retired_popen_identities={};child_rows={};libc=None
env=dict(os.environ,LC_ALL="C")
r={"schema":"pinkha.heading-destination-cold-r2-current-state-failure-custody/2","agent_id":AGENT,
   "conversation_id":CONVERSATION,"run":RUN,"attempt":ATTEMPT,"commands":[],
   "controller_pid":os.getpid(),"controller_pgid":os.getpgid(0),"nativeInvocations":0,
   "originalLeaseWrites":False,"originalReceiptWrites":False,"originalSourceWrites":False,
   "oldNativeResult":"BUILD_INTERRUPTED_AT_LOGICAL_BYTE_CEILING","oldNativeTests":None,"oldNativeObservedStartedMethods":0,"oldNativeObservedPassedMethods":0,"oldNativeObservedFailedMethods":0,
   "oldNativeExit":-15,"oldResolveExit":0,"actualCases":None,"oldNativeDispatched":True,
   "originalBudgetFailure":"cold disk observation ceiling; only observed logical bytes exceeded",
   "historicalPhysicalIdentityContinuity":"FAILED","historicalMetadataChangeCause":"UNATTRIBUTED",
   "originalCustodyJob":"job_b54f0715df93","originalCustodyStatus":"FAILED_PREWRITE_HISTORICAL_IDENTITY_CHECK",
   "currentStateCustodyProfile":"EXACT_NINE_PINNED_OBSERVATIONS_PLUS_103_ORIGINAL_BINDINGS",
   "cacheReuseAuthorized":False,"originalOwnersReleased":False,"status":"PREFLIGHT"}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def remaining(cap=2400):
    if not finalizing and cancel_requested is not None:
        raise InterruptedError("Owned finite controller cancellation requested")
    seconds = DEADLINE - time.monotonic()
    assert seconds > 0, "Finite overall native phase deadline"
    return max(0.01,min(float(cap),seconds))

def sha(path):
    h = hashlib.sha256()
    with P(path).open("rb") as f:
        for data in iter(lambda: f.read(MIB), b""):
            remaining()
            h.update(data)
    return h.hexdigest()

def put(path, value):
    path = P(path)
    temporary = path.with_name(path.name + ".next-" + str(os.getpid()))
    with temporary.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)

def save():
    put(phase / "receipt.json", r)

def lease_save():
    if lease is not None:
        put(leasepath, lease)

def absent(pid, group=False):
    try:
        (os.killpg if group else os.kill)(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def stop_owned(p):
    """Only the exact still-unreaped leader authorizes an owned group signal."""
    row = child_rows[id(p)]
    actions = []
    for sig, grace in [(signal.SIGTERM,10),(signal.SIGKILL,10)]:
        if id(p) in retired_popen_identities or time.monotonic() >= HARD_DEADLINE:
            break
        assert p.returncode is None
        try:
            os.killpg(p.pid,sig)
            actions.append(int(sig))
        except ProcessLookupError:
            pass
        until = min(time.monotonic()+grace,HARD_DEADLINE)
        while time.monotonic() < until:
            if reap_owned(p):
                break
            time.sleep(0.05)
    # After wait4 no numeric PID/PGID observation revives signal authority.
    until = min(time.monotonic()+2,HARD_DEADLINE)
    observation = current_child_closure(row["label"],p)
    while observation["parentReaped"] and not observation["groupAbsent"] and time.monotonic() < until:
        time.sleep(0.05)
        observation = current_child_closure(row["label"],p)
    return {**observation,"signals":actions}

def command(label, argv, limit=30, cleanup=False):
    assert re.fullmatch("[a-z0-9-]+",label)
    timeout = min(float(limit),HARD_DEADLINE-time.monotonic()) if cleanup else remaining(limit)
    assert timeout > 0, "Finite cleanup deadline"
    outpath, errpath = phase/(label+".stdout"), phase/(label+".stderr")
    row = {"label":label,"argv":argv,"started":now(),"timeoutSeconds":timeout,
           "parentReaped":False,"signalAuthorityRetired":False,"launchStarted":False}
    p = None
    stdout = stderr = None
    error = None
    r["commands"].append(row)
    save()
    try:
        # Cleanup covers output creation, spawning, registration and receipt writes.
        stdout = outpath.open("xb")
        stderr = errpath.open("xb")
        old = signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
        try:
            if not cleanup and not finalizing and cancel_requested is not None:
                raise InterruptedError("Cancellation was already observed before child launch")
            inherited = sorted(int(x) for x in old)
            bootstrap = ("import os,signal,sys; signal.pthread_sigmask(signal.SIG_SETMASK,"
                         + repr(inherited) + "); os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
            row["launchStarted"] = True
            p = subprocess.Popen([sys.executable,"-c",bootstrap,*argv],cwd=phase,env=env,
                                 stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                                 start_new_session=True)
            children.append((label,p))
            child_rows[id(p)] = row
            row.update(pid=p.pid,pgid=p.pid,samePIDExecEnvelope=True,inheritedSignalMask=inherited)
            if lease is not None:
                lease.setdefault("owned_children",[]).append({"phase":label,"pid":p.pid,"pgid":p.pid})
                lease["child_pid"] = p.pid
                lease["phase"] = label
                lease_save()
            save()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,old)
        end = min(time.monotonic()+timeout,HARD_DEADLINE if cleanup else DEADLINE)
        while True:
            observe_budget("owned-command-"+label)
            if not cleanup and not finalizing and cancel_requested is not None:
                raise InterruptedError("Owned controller received cooperative cancellation")
            if time.monotonic() >= end:
                raise TimeoutError("Actual owned command exceeded finite deadline")
            if outpath.stat().st_size + errpath.stat().st_size > 8*MIB:
                raise RuntimeError("Actual owned command exceeded retained log budget")
            if reap_owned(p):
                break
            time.sleep(0.1)
    except BaseException as caught:
        error = caught
        row["interruption"] = {"type":type(caught).__name__,"message":str(caught)}
        if row["launchStarted"] and p is None:
            row["launchIdentityUnknown"] = True
    finally:
        close_errors = []
        try:
            if p is not None and id(p) not in retired_popen_identities:
                row["cleanup"] = stop_owned(p)
        except BaseException as caught:
            row["cleanupError"] = repr(caught)
        finally:
            for handle in (stdout,stderr):
                if handle is not None:
                    try:
                        handle.close()
                    except BaseException as caught:
                        close_errors.append(repr(caught))
            row["outputCloseErrors"] = close_errors
            if p is not None:
                row.update(current_child_closure(label,p))
            row["finished"] = now()
            for key,path in (("stdout",outpath),("stderr",errpath)):
                if path.exists():
                    row[key+"Bytes"] = path.stat().st_size
            save()
    if error is not None:
        raise error
    assert p is not None
    assert row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"], "CLOSURE_PENDING"
    assert row["signalAuthorityRetired"] and not row["outputCloseErrors"]
    # Hashing occurs after actual closure and still respects the bounded phase.
    if not cleanup:
        row.update(stdoutSHA256=sha(outpath),stderrSHA256=sha(errpath))
    save()
    if lease is not None:
        lease.pop("child_pid",None)
        lease_save()
    return row,outpath,errpath

def run(argv, timeout=30):
    global small_number
    small_number += 1
    row, out, err = command("read-"+str(small_number), argv, timeout)
    assert out.stat().st_size <= 16*MIB and err.stat().st_size <= MIB
    assert row["exit"] == 0, {"argv": argv, "exit": row["exit"], "stderr": err.read_text()[-2000:]}
    return out.read_text().strip()

def acquire(path):
    path = P(path)
    assert path.parent.is_dir() and path.parent.resolve() == path.parent
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    st = os.fstat(fd)
    assert stat.S_ISREG(st.st_mode) and st.st_uid == 501
    f = os.fdopen(fd, "a+")
    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    locks.append(f)
    return str(path)

def interrupted(signum,frame):
    global cancel_requested
    if cancel_requested is None:
        cancel_requested = int(signum)
    r.setdefault("cooperativeCancellationSignals",[]).append({"signal":int(signum),"at":now(),
                                                            "duringCleanup":finalizing})

def reap_owned(p):
    """The only reaper. Retirement precedes unmasking and is permanent."""
    if id(p) in retired_popen_identities:
        return True
    row = child_rows[id(p)]
    old = signal.pthread_sigmask(signal.SIG_BLOCK, HANDLED)
    try:
        pid, status, usage = os.wait4(p.pid, os.WNOHANG)
        assert pid in (0,p.pid)
        if not pid:
            return False
        p.returncode = os.waitstatus_to_exitcode(status)
        history = {"label":row["label"],"pid":p.pid,"pgid":p.pid,
                   "exit":p.returncode,"waitStatus":status,"parentReaped":True,
                   "childMaxRSSBytes":int(usage.ru_maxrss),"signalAuthorityRetired":True,
                   "identityRetiredAt":now(),"futureSignalAuthority":False,
                   "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
        history["closureVerified"] = history["pidAbsent"] and history["groupAbsent"]
        # Strong Popen references remain in children; object identities cannot recycle.
        retired_popen_identities[id(p)] = history
        row.update(history)
        return True
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)

def current_child_closure(label, p):
    history = retired_popen_identities.get(id(p))
    if history is None:
        return {"label":label,"pid":p.pid,"pgid":p.pid,"exit":p.returncode,
                "parentReaped":False,"signalAuthorityRetired":False,
                "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
    numeric = {"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),
               "reacquiresOwnership":False}
    if not history["closureVerified"] and numeric["pidAbsent"] and numeric["groupAbsent"]:
        history.update(pidAbsent=True,groupAbsent=True,closureVerified=True,closureVerifiedAt=now())
    return {**history,"historicallyClosed":history["closureVerified"],
            "currentNumericObservation":numeric}


def stable(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,st.st_size,
            st.st_mtime_ns,st.st_ctime_ns,getattr(st,"st_birthtime",None),getattr(st,"st_flags",None))

def read_exact(path,expected=None,limit=16*MIB,owner=501):
    path=P(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and (owner is None or before.st_uid==owner)
    assert path.resolve()==path and before.st_size<=limit
    raw=path.read_bytes()
    assert stable(before)==stable(path.lstat()),"Stable file identity changed"
    if expected:assert hashlib.sha256(raw).hexdigest()==expected
    return raw

def observe_budget(label,force=False):
    global budget_last
    if not force and time.monotonic()-budget_last<0.5:return
    budget_last=time.monotonic();remaining()
    total=0
    if OUT.exists():
        for directory,dirs,files in os.walk(OUT,followlinks=False):
            for name in files:total+=(P(directory)/name).lstat().st_blocks*512
    peak=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)+int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    r["budgetObservation"]={"label":label,"allocatedOutputBytes":total,"kernelHighWaterSumBytes":peak,
        "allocationDiskBytes":1024*MIB,"allocationMemoryBytes":256*MIB,
        "withinStillHeldOriginalNativeAllocation":True,"notSimultaneousPhysicalPeak":True}
    assert total<=1024*MIB and peak<=232*MIB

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
def amount(v,keys):
    found=[]
    for key in keys:
        if key in v:
            x=v[key];assert type(x) is int and x>=0,"Invalid declared resource alias"
            found.append(x)
    return max(found) if found else None

def admission():
    helper=read_exact(OLD/"canonical-phase-accounting-r2.py","77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6")
    n={"__name__":"exact_failure_custody_accounting","__file__":str(OLD/"canonical-phase-accounting-r2.py")};exec(compile(helper,n["__file__"],"exec"),n)
    n["validate_proofs"](OLD/"canonical-phase-proof-inputs")
    dk=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes"]
    mk=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
    live=[];finished=[]
    for p in sorted((LEDGER/"leases").glob("*.json")):
        if p==leasepath:continue
        raw=read_exact(p,owner=None);v=json.loads(raw);h=hashlib.sha256(raw).hexdigest()
        c=n["classify_resource_phase"](v,p,h)
        if c["terminal"]:finished.append({"path":str(p),"sha256":h,"classification":c});continue
        d=amount(v,dk);m=amount(v,mk)
        device=(v.get("schema")=="cherri-app109-owned-device-reservation/1" and v.get("exclusiveDeviceScope") is True
            and v.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312" and v.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and v.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
        assert d is not None or device,"Unknown active disk remains held"
        live.append({"path":str(p),"sha256":h,"record":v,"classification":c,"disk":d,"memory":m,
                     "deviceOnly":device,"unknownMemory":m is None,"ownerReleased":False})
    d=sum(x["disk"] or 0 for x in live);m=sum(x["memory"] or 0 for x in live);peers=[]
    for peer in CUSTODY_PEERS:
        peer=dict(peer)
        matches=[x for x in live if x["record"].get("agent_id")==peer["agent_id"] and x["record"].get("conversation_id")==CONVERSATION]
        pd=max(0,peer["diskBytes"]-sum(x["disk"] or 0 for x in matches));pm=max(0,peer["memoryBytes"]-sum(x["memory"] or 0 for x in matches))
        d+=pd;m+=pm;peers.append({**peer,"additionalDisk":pd,"additionalMemory":pm})
    # All original nonterminal holds remain counted. Reserve the full still-held native forecast;
    # this custody's 1GiB/256MiB demand is contained within it, with separate source64/256.
    pressure=run(["/usr/bin/memory_pressure","-Q"])
    pct=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure);assert pct
    physical=int(run(["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(pct.group(1))/100)
    free=shutil.disk_usage("/System/Volumes/Data").free
    proof={"live":live,"finishedFinitePhases":finished,"peers":peers,"freeDisk":free,"availableMemoryEstimate":available,
           "requiredDisk":4*GIB+5*GIB//2+64*MIB+d,"requiredMemory":2*GIB+2*GIB+256*MIB+m,
           "originalAllocationStillHeld":True,"manualHeldNativeDiskBytes":5*GIB//2,
           "manualHeldNativeMemoryBytes":2*GIB,"custodyOutputDiskBytes":1024*MIB,
           "custodyMemoryBytes":256*MIB,"memoryPressure":pressure,
           "newCustodyPeerAuthority":"Current source-only Engine6c917 and PDFbce475; all live old/unknown obligations still independently retained.",
           "originalFrozenNativeForecastUnchanged":True}
    r["admission"]=proof;save()
    assert free>proof["requiredDisk"] and available>proof["requiredMemory"]

def hold_original_lock(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==501
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        f=os.fdopen(fd,"rb");locks.append(f)
    except BaseException:
        os.close(fd);raise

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
        remaining();observe_budget("strict-original-dependency");assert walked<4096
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

def inventory(prefix,path,rows):
    path=P(path)
    logical=sum(x["size"] for x in rows.values() if x["type"]=="file")
    def visit(p,name):
        nonlocal logical
        remaining();observe_budget("strict-original-inventory");assert len(rows)<120000
        a=p.lstat();assert a.st_uid==501
        row={"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"size":a.st_size,
             "mtime_ns":a.st_mtime_ns,"ctime_ns":a.st_ctime_ns,"birthtime":getattr(a,"st_birthtime",None),
             "flags":getattr(a,"st_flags",None),"dev":a.st_dev,"ino":a.st_ino,"nlink":a.st_nlink,
             "blocks512":a.st_blocks,"allocatedBytes":a.st_blocks*512}
        row["xattrsBase64"]=native_xattrs(p)
        if stat.S_ISREG(a.st_mode):
            assert a.st_size<=64*GIB
            logical+=a.st_size;assert logical<=64*GIB
            row["type"]="file";row["sha256"]=sha(p)
        elif stat.S_ISLNK(a.st_mode):
            row["type"]="symlink";row["target"]=os.readlink(p)
        elif stat.S_ISDIR(a.st_mode):
            row["type"]="directory";row["size"]=0
        else:raise AssertionError("Unsupported original node "+str(p))
        after=p.lstat();assert stable(after)==stable(a) and after.st_blocks==a.st_blocks
        rows[name]=row
        if row["type"]=="directory":
            for child in sorted(p.iterdir(),key=lambda x:x.name):visit(child,name+"/"+child.name)
    visit(path,prefix)
def snapshot():
    rows={}
    inventory("custody-profile/current-state-identity-profile.json",OUT/"current-state-identity-profile.json",rows)
    inventory("original-controls",OLD,rows)
    source=json.loads(read_exact(FAILED/"source-before.json",ACTUAL_DIRECT["source-before.json"]["sha256"]))
    assert len(source)==301
    for name in sorted(source):inventory("original-source/"+name,WORK/name,rows)
    contracts=json.loads(read_exact(FAILED/"source-contracts-before.json",ACTUAL_DIRECT["source-contracts-before.json"]["sha256"]))
    assert len(contracts)==13
    for name,row in sorted(contracts.items()):inventory("original-contracts/"+name,row["path"],rows)
    for name,row in sorted(EXTRA_FILES.items()):inventory("original-evidence/"+name,row["path"],rows)
    for name,row in sorted(HISTORY_PACKETS.items()):inventory("historical-packets/"+name,row["path"],rows)
    for name,path in sorted(ORIGINAL_LOCKS.items()):inventory("original-locks/"+name,path,rows)
    prep=json.loads(read_exact(FAILED/"cold-preparation.json",ACTUAL_DIRECT["cold-preparation.json"]["sha256"]))
    for group in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
        for path,row in sorted(prep[group].items()):
            if row is not None:inventory("historical-pointers/"+str(P(path).relative_to(ROOT)),path,rows)
    assert sum(x["size"] for x in rows.values() if x["type"]=="file")<=64*GIB
    return rows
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
def seal(rows):
    archive=OUT/"complete-original-failure.tar.gz"
    class BoundedInput:
        def __init__(self,handle):self.handle=handle
        def read(self,size=-1):
            remaining();observe_budget("archive-write-block")
            assert 0<=size<=MIB
            return self.handle.read(size)
    with tarfile.open(archive,"x:gz",format=tarfile.PAX_FORMAT,compresslevel=3) as tf:
        for name,row in sorted(rows.items()):
            remaining();observe_budget("archive-write")
            info=tarfile.TarInfo(name);info.mode=row["mode"];info.uid=row["uid"];info.gid=row["gid"]
            info.mtime=row["mtime_ns"]//1000000000
            info.pax_headers={"mtime":str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)}
            if row["type"]=="directory":info.type=tarfile.DIRTYPE;tf.addfile(info)
            elif row["type"]=="symlink":info.type=tarfile.SYMTYPE;info.linkname=row["target"];tf.addfile(info)
            else:
                info.type=tarfile.REGTYPE;info.size=row["size"]
                with native_path(name).open("rb") as f:tf.addfile(info,BoundedInput(f))
    seen=set();filebytes=0
    with tarfile.open(archive,"r|gz") as tf:
        for member in tf:
            remaining();observe_budget("archive-readback")
            assert member.name in rows and member.name not in seen;seen.add(member.name);row=rows[member.name]
            assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
            assert member.pax_headers["mtime"]==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
            if row["type"]=="directory":assert member.isdir()
            elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"]
            else:
                assert member.isfile() and member.size==row["size"]
                h=hashlib.sha256();count=0
                with tf.extractfile(member) as f:
                    for block in iter(lambda:f.read(MIB),b""):
                        remaining();observe_budget("archive-readback-block");h.update(block);count+=len(block)
                assert count==row["size"] and h.hexdigest()==row["sha256"];filebytes+=count
    assert seen==set(rows)
    assert snapshot()==rows,"Complete original content/stable metadata changed"
    return {"path":str(archive),"bytes":archive.stat().st_size,"sha256":sha(archive),"members":len(rows),
        "fileBytes":filebytes,"allMembersReadBack":True,"fullOriginalTreesStable":True,
        "sparseLogicalBytesPreserved":True,"originalAllocationMetadataRecorded":True,
        "hardlinkTopologyAndXattrsRecordedInManifest":True,"noSparseLayoutRestoreOrDeletionQualification":True}

def main():
    global lease,finalizing,DEADLINE,libc
    for number in HANDLED:signal.signal(number,interrupted)
    signal.alarm(480)
    original_before=original_bindings()
    libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
    libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
    libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
    for p in [P("/Users/m1"),P("/Users/m1/builds"),ROOT,OLD,WORK,FAILED,CONTRACTS,LEDGER/"leases",LEDGER/"locks"]:
        st=p.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and not p.is_symlink() and p.resolve()==p
    assert not os.path.lexists(OUT) and not os.path.lexists(leasepath)
    assert shutil.disk_usage("/System/Volumes/Data").free>4*GIB+64*MIB
    read_exact("/Users/m1/AGENTS.md","5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc")
    try:read_exact("/Users/m1/builds/AGENTS.md","a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76")
    except FileNotFoundError:pass
    read_exact("/Users/m1/.local/share/mac-storage/mac_storage.py","612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9")
    if not os.path.lexists(OUT.parent):OUT.parent.mkdir(mode=0o700)
    st=OUT.parent.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and OUT.parent.resolve()==OUT.parent
    OUT.mkdir(mode=0o700)
    (OUT/"executed-failure-custody.py").write_bytes(EXECUTED_SOURCE)
    put(OUT/"current-state-identity-profile.json",original_before["historicalIdentityContinuity"])
    r.update(started=now(),sourceSHA256=hashlib.sha256(EXECUTED_SOURCE).hexdigest(),originalBefore=original_before)
    save();error=None
    try:
        admission()
        for path in ORIGINAL_LOCKS.values():
            hold_original_lock(path)
        lease={"schema":"pinkha.heading-destination-cold-r2-current-state-custody-lease/2","agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
            "workspace":str(OUT),"phase":ATTEMPT+"-current-state-custody-r2","pid":os.getpid(),"pgid":os.getpgrp(),
            "state":"running","closure_pending":True,"closure_state":"pending","estimate_incremental_bytes":1024*MIB,
            "estimate_memory_bytes":256*MIB,"withinHeldOriginalAllocation":True,"started":now()}
        lease_save()
        assert original_bindings()==original_before
        r["originalPackageBefore"]=original_package()
        rows=snapshot();manifest={"schema":"pinkha.heading-destination-cold-r2-current-state-full-manifest/2",
            "attempt":ATTEMPT,"rows":rows,"members":len(rows),"noNativeReplay":True,
            "historicalPhysicalIdentityContinuity":"FAILED","historicalMetadataChangeCause":"UNATTRIBUTED",
            "currentStateIdentityProfileSHA256":sha(OUT/"current-state-identity-profile.json"),
            "accessTimeExcludedOnlyFromStabilityComparison":True,"metadataIncludesXattrsFlagsCreationAndHardlinkIdentity":True,
            "allocationBlocksRecorded":True,"maximumLogicalFileBytes":64*GIB,"maximumSingleLogicalFileBytes":64*GIB,
            "actualLogicalFileBytes":sum(x["size"] for x in rows.values() if x["type"]=="file"),
            "actualAllocatedPathBytes":sum(x["allocatedBytes"] for x in rows.values()),
            "allocatedBytesArePerPathNotUniqueExtentAccounting":True,
            "originalSparseFilesNotRewritten":True,"sparseExtentRestorationQualified":False}
        put(OUT/"complete-manifest.json",manifest)
        r["originalFailureArchive"]=seal(rows)
        r["manifestSHA256"]=sha(OUT/"complete-manifest.json")
        r["originalAfter"]=original_bindings();assert r["originalAfter"]==original_before
        r["originalPackageAfter"]=original_package();assert r["originalPackageAfter"]==r["originalPackageBefore"]
        r["originalFailureCustodyComplete"]=True
    except BaseException as caught:
        error=caught;r["error"]={"type":type(caught).__name__,"message":str(caught),"traceback":traceback.format_exc()}
    finally:
        finalizing=True;DEADLINE=HARD_DEADLINE
        closures=[]
        for label,p in children:
            if id(p) not in retired_popen_identities:stop_owned(p)
            closures.append(current_child_closure(label,p))
        closed=all(x.get("historicallyClosed") is True for x in closures) and not any(x.get("launchIdentityUnknown") for x in r["commands"])
        code=0 if error is None and closed and r.get("originalFailureCustodyComplete") else 1 if closed else 125
        r.update(status="CURRENT_STATE_BUILD_INTERRUPTION_SEALED_HISTORICAL_CONTINUITY_FAILED" if code==0 else "CUSTODY_FAILED" if closed else "CLOSURE_PENDING",
                 exit=code,finished=now(),actualChildClosure=closures,allOwnChildrenClosed=closed,closure_pending=not closed)
        if lease is not None:
            lease.update(state="finished" if closed else "running",closure_pending=not closed,
                         closure_state="verified" if closed else "pending",exit=code,finished=now() if closed else None)
            if closed:lease.pop("child_pid",None)
            lease_save()
        save()
        if closed:
            for f in reversed(locks):f.close()
        signal.alarm(0)
    print(json.dumps({"status":r["status"],"exit":code,"receipt":str(OUT/"receipt.json"),"lease":str(leasepath),
                      "allOwnChildrenClosed":closed,"originalFailureCustodyComplete":r.get("originalFailureCustodyComplete",False),
                       "archive":r.get("originalFailureArchive"),"error":r.get("error"),
                       "historicalPhysicalIdentityContinuity":"FAILED","historicalMetadataChangeCause":"UNATTRIBUTED",
                       "currentStateCustodyProfile":r["currentStateCustodyProfile"]}))
    raise SystemExit(code)
if __name__=="__main__":main()
