"""Fixed native56 model reader and command-specific metadata binding.

No byte/tool/GNU/cache/release or runtime admission is granted by this module.
The preparation FD and full11 identity must be supplied from a future actual
qualified installation. No source, path, process or output is mutated here.
"""
import hashlib
import json
import os
from pathlib import PurePosixPath
import stat
import signal
from types import MappingProxyType

PREPARATION = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1"
LOAD_SPEC = json.loads("{\"schema\":\"pinkha-native56-current1742-frozen-model-load-spec-v2\",\"manifest\":{\"gitBlob\":\"212e0110490687a47401c2b389b49827e166eb3c\",\"bytes\":43988,\"sha256\":\"f1a6f35179920c876c9112b8e14ab1ca6099beedeb72d9c041959411623cfca8\"},\"metadataQualification\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"},\"models\":{\"SDK\":{\"pin\":{\"gitBlob\":\"9d39182c66687a629baf228cfde286bf0add8127\",\"bytes\":4295395,\"sha256\":\"f58ec8f60581811a13b3be3d85e6040bfad5bdfb8628dfa1f6373d9810085d9a\"},\"parts\":[{\"index\":0,\"path\":\"sdk/model.json.part000.txt\",\"byteOffset\":0,\"bytes\":262144,\"gitBlob\":\"d1385ef2ff3b0ec4e9c77ee817d64318ca4b4777\",\"sha256\":\"40433ae09966c41671f8e9a6093a6c8a314bff84bc45a2c8585f729698b7e343\"},{\"index\":1,\"path\":\"sdk/model.json.part001.txt\",\"byteOffset\":262144,\"bytes\":262144,\"gitBlob\":\"0db058fbcece220988fdc74a8ade21032aa7a03a\",\"sha256\":\"4692ad41dfcdd54044a1de7eb445424c33d7615680f9631395f032bf13e5ed78\"},{\"index\":2,\"path\":\"sdk/model.json.part002.txt\",\"byteOffset\":524288,\"bytes\":262144,\"gitBlob\":\"8bc93c326e2bc3e7c2a35b02af52bb42cb6907e6\",\"sha256\":\"cc5e9af2f4008133ede3bd14e769f681bf4996ac3799748bf3be7321b2af4ecb\"},{\"index\":3,\"path\":\"sdk/model.json.part003.txt\",\"byteOffset\":786432,\"bytes\":262144,\"gitBlob\":\"5d5f7eb6fea0583cf3071d3e94c4ec2d502fe1ae\",\"sha256\":\"b95afd3dbd890ab75374b4fdc67a467910fdb0b320895dbfc22d9e676c6e2cc9\"},{\"index\":4,\"path\":\"sdk/model.json.part004.txt\",\"byteOffset\":1048576,\"bytes\":262144,\"gitBlob\":\"59d91572a5100005dcc1036391fda2a613881f12\",\"sha256\":\"55cd901eaaadfc0647bba37db1a037095d81c90344cee81a952cd53af3a87076\"},{\"index\":5,\"path\":\"sdk/model.json.part005.txt\",\"byteOffset\":1310720,\"bytes\":262144,\"gitBlob\":\"7cefa173b50983f4b6e5fc8a6e9bb6e00e6b5bd7\",\"sha256\":\"51e213f2fc764f6747450f272168ac5c36d2f538fa3605f99ecff12df98e830b\"},{\"index\":6,\"path\":\"sdk/model.json.part006.txt\",\"byteOffset\":1572864,\"bytes\":262144,\"gitBlob\":\"27834b364e01abaa9f38a3ea95dcc618da507f46\",\"sha256\":\"68a51fd85d23240e2b634512cc0d1d1886a028b5de964019eabf644dc95807c8\"},{\"index\":7,\"path\":\"sdk/model.json.part007.txt\",\"byteOffset\":1835008,\"bytes\":262144,\"gitBlob\":\"89022e43ed5ce2c164d554472fd827f10f7bff77\",\"sha256\":\"4662291b58dda64957228d42c6d0d3219c910706bb9607681c08a0eb9ec6f544\"},{\"index\":8,\"path\":\"sdk/model.json.part008.txt\",\"byteOffset\":2097152,\"bytes\":262144,\"gitBlob\":\"d0271837d3a806180d8fee7f11419c11726896bb\",\"sha256\":\"f797179cb4980e56806e95de768ec558e268d9ca131387b7a024b3dc186d19a6\"},{\"index\":9,\"path\":\"sdk/model.json.part009.txt\",\"byteOffset\":2359296,\"bytes\":262144,\"gitBlob\":\"5f7adef40558ea78017671c185c8d188274aac2c\",\"sha256\":\"1d9eab44f6dd40118107f4f26533d45955adebac0893618068dca2cd1c50d30c\"},{\"index\":10,\"path\":\"sdk/model.json.part010.txt\",\"byteOffset\":2621440,\"bytes\":262144,\"gitBlob\":\"92f3f354692414ad616a47a14379ea9a702a8a37\",\"sha256\":\"fc46fc5a8a884538dbe54f249804a07870942f87c7247ef6b34b328a2ca22680\"},{\"index\":11,\"path\":\"sdk/model.json.part011.txt\",\"byteOffset\":2883584,\"bytes\":262144,\"gitBlob\":\"6df9154a003b29cce95b8d91701f28d3d223ca35\",\"sha256\":\"5f5c3337aa346ec64177b497c9e41a12cabb2bb8f497dba99b3b26b8565bf4fc\"},{\"index\":12,\"path\":\"sdk/model.json.part012.txt\",\"byteOffset\":3145728,\"bytes\":262144,\"gitBlob\":\"03d3f3976449f2e52d4cdb2ea086852ffa4b43bf\",\"sha256\":\"0935d311833ca7428bab7bb616545b53bf24723f2f0c797c106bb17aae9adbb8\"},{\"index\":13,\"path\":\"sdk/model.json.part013.txt\",\"byteOffset\":3407872,\"bytes\":262144,\"gitBlob\":\"86f74813aceede64db49c5d60753421cd47bca19\",\"sha256\":\"dc52c63ff8c143d31a9fb1dd7f39cae4b4fae8c7a357dcbbbec44495b62a24e2\"},{\"index\":14,\"path\":\"sdk/model.json.part014.txt\",\"byteOffset\":3670016,\"bytes\":262144,\"gitBlob\":\"4b05a1e8ca2346a7ea124f1ae28d8eeadb4a6ca1\",\"sha256\":\"e7b1e73b30c088cb0583f49b3ec70ef76b1dcde4d5908e6244d16f1fa13753c5\"},{\"index\":15,\"path\":\"sdk/model.json.part015.txt\",\"byteOffset\":3932160,\"bytes\":262144,\"gitBlob\":\"a0610dcc0e7244c29e0ae57eeecbfb9e296a2cf9\",\"sha256\":\"a6e37b183945c3b66357b308333b757b8eb2810ff3813b353e8f57abcc1fdf3e\"},{\"index\":16,\"path\":\"sdk/model.json.part016.txt\",\"byteOffset\":4194304,\"bytes\":101091,\"gitBlob\":\"ea51a91f8e0d6ceaef8c3ffd51be4d1d24e8e292\",\"sha256\":\"bdeac4fe3b56dbc817ed7926feb6d7ab92839ec7102ab3428b78f56204c8b85b\"}],\"packages\":592,\"modules\":70,\"directFiles\":3240,\"ignoredFiles\":2512,\"generatedMainCount\":2,\"metadataOnlyBuiltins\":[\"unsafe\"]},\"ANY\":{\"pin\":{\"gitBlob\":\"48e106c99ed2c9d13a6ee8e4d04142e2277aa026\",\"bytes\":6478977,\"sha256\":\"07f6137630a4e2f0187a7226c3dcecd5573ad63904fb5055398d1bd6d494117e\"},\"parts\":[{\"index\":0,\"path\":\"any/model.json.part000.txt\",\"byteOffset\":0,\"bytes\":262144,\"gitBlob\":\"58f057e38bb8a77aa27d632f06f88b19caa47372\",\"sha256\":\"b024700133122a1a3133ec4b80a5e9aa6c1e4f8e065c0011b04b5f18af72c21e\"},{\"index\":1,\"path\":\"any/model.json.part001.txt\",\"byteOffset\":262144,\"bytes\":262144,\"gitBlob\":\"f505a8a5b746f50db7f6c3838708ed13ee830848\",\"sha256\":\"e01cc73a0c0dde2efc1e292017f6dcb2db9cea8e85d8f5a31b3b749bc16d6d57\"},{\"index\":2,\"path\":\"any/model.json.part002.txt\",\"byteOffset\":524288,\"bytes\":262144,\"gitBlob\":\"578ae75772d181ebb0d9b49a9d918d20276ff58c\",\"sha256\":\"5797c7efbe2865966f0be112e856ea287ee57596bab9600696ae9bb686b49be0\"},{\"index\":3,\"path\":\"any/model.json.part003.txt\",\"byteOffset\":786432,\"bytes\":262144,\"gitBlob\":\"0fbd4df9abd33c028ce719c928440b2daea0af91\",\"sha256\":\"6b144241de2621462e655940524d31ab95535549500d31aacbd956bf9f1cbfaf\"},{\"index\":4,\"path\":\"any/model.json.part004.txt\",\"byteOffset\":1048576,\"bytes\":262144,\"gitBlob\":\"07f33b61fb1340bec630d0c84772c3ea967a1da4\",\"sha256\":\"929ede33a19c9b593db4ed296eab23179759e56d35f554956a0c2e9c22625975\"},{\"index\":5,\"path\":\"any/model.json.part005.txt\",\"byteOffset\":1310720,\"bytes\":262144,\"gitBlob\":\"745254f830e23b0ed6bbe00943f756435a094d54\",\"sha256\":\"c5f36f086ccdc8ab16fef980461bf92421a762d876d233ab14e7411d310d2646\"},{\"index\":6,\"path\":\"any/model.json.part006.txt\",\"byteOffset\":1572864,\"bytes\":262144,\"gitBlob\":\"0eed96740fbc9260d8a01bdaceba11dac1706904\",\"sha256\":\"52eb9810aae872aaa7e3c29633c2d49531b9ac2845214c8a01f9759e7017e233\"},{\"index\":7,\"path\":\"any/model.json.part007.txt\",\"byteOffset\":1835008,\"bytes\":262144,\"gitBlob\":\"e1802b8ca3e13525638a1a06c87c18acc50490e4\",\"sha256\":\"dc8dd141ab5325c9cc70b90f1e4c95767669944739345633a72ed3c01a25c0f1\"},{\"index\":8,\"path\":\"any/model.json.part008.txt\",\"byteOffset\":2097152,\"bytes\":262144,\"gitBlob\":\"f57d8a4bb2fff5aefb9ebf62808b68afadca3b14\",\"sha256\":\"5823ed970c9f90585b433f233c1085f4a71edd9a8a4a5a6688891db940f07869\"},{\"index\":9,\"path\":\"any/model.json.part009.txt\",\"byteOffset\":2359296,\"bytes\":262144,\"gitBlob\":\"bea2b980631d86343a295a2f20764a6f1199dc39\",\"sha256\":\"d6b380a46606b19abbd0da784359bee09abab6b5bbe7454ce8a3ff8ad3ac1d74\"},{\"index\":10,\"path\":\"any/model.json.part010.txt\",\"byteOffset\":2621440,\"bytes\":262144,\"gitBlob\":\"d82593b274919c294a11b921a92f1106c462bea1\",\"sha256\":\"0dc167b46022f8ed58df4ea35efaae733cf1428f2e287c60af8aea8031366140\"},{\"index\":11,\"path\":\"any/model.json.part011.txt\",\"byteOffset\":2883584,\"bytes\":262144,\"gitBlob\":\"a3c9934bbe7833f246824e49af7081db0913b908\",\"sha256\":\"87a800ac2030cb0fc3c43d2c2e2f662142c39036ff891a5682bf9372270ae1fd\"},{\"index\":12,\"path\":\"any/model.json.part012.txt\",\"byteOffset\":3145728,\"bytes\":262144,\"gitBlob\":\"46c4b26a25b35078b76079543ae9a663e88222e7\",\"sha256\":\"536d37bff3f17e074e8f4986c6b8698dfbd0938786955adbc71e432757e9568a\"},{\"index\":13,\"path\":\"any/model.json.part013.txt\",\"byteOffset\":3407872,\"bytes\":262144,\"gitBlob\":\"9862d34af7a0fad6d12909421bf42edf4f58b524\",\"sha256\":\"2ba68ffae1f85c3345ffcee1aad07b2591c504f7628364b581141bcff0698666\"},{\"index\":14,\"path\":\"any/model.json.part014.txt\",\"byteOffset\":3670016,\"bytes\":262144,\"gitBlob\":\"b92417c072328af757a4d9402526ba9e7edeb852\",\"sha256\":\"726f264d7e6557fb796f5d9147e5ca971ead72a3fa536fc90db7fb73b6aeebc6\"},{\"index\":15,\"path\":\"any/model.json.part015.txt\",\"byteOffset\":3932160,\"bytes\":262144,\"gitBlob\":\"6e66eb2b3f3e4a88323fc0f13558b0af62b32f91\",\"sha256\":\"dbb338480fd5d46034fb395ce74d228330824cd81200922068621c17c429b210\"},{\"index\":16,\"path\":\"any/model.json.part016.txt\",\"byteOffset\":4194304,\"bytes\":262144,\"gitBlob\":\"20168d1b2ad8946d458fbd56f57a0df8cc4a43d5\",\"sha256\":\"da38a2aa0e44f00ac2d65182bf4edce70f67721439b72c80e786cda1285e0d39\"},{\"index\":17,\"path\":\"any/model.json.part017.txt\",\"byteOffset\":4456448,\"bytes\":262144,\"gitBlob\":\"51b0a51014155eb92af580e857bb23dc1716a227\",\"sha256\":\"14b8c4a2f097861f5f834bf7e82d73a8925bac6ef38b1f5f47b7ad3e7417b61a\"},{\"index\":18,\"path\":\"any/model.json.part018.txt\",\"byteOffset\":4718592,\"bytes\":262144,\"gitBlob\":\"8e4a640f7254bc6024eabfcb34d73ee874847732\",\"sha256\":\"a14169866a94c456d329f27491133c83a0b225150dde822f001f9ca1483066a2\"},{\"index\":19,\"path\":\"any/model.json.part019.txt\",\"byteOffset\":4980736,\"bytes\":262144,\"gitBlob\":\"24747049331d39b09dfdfb2034ad7042f96305dc\",\"sha256\":\"dff749e7360acb490ce4e3e2384aa2e28b823f3fc53978e92f26eea62e058a9b\"},{\"index\":20,\"path\":\"any/model.json.part020.txt\",\"byteOffset\":5242880,\"bytes\":262144,\"gitBlob\":\"d36befab3028935f05448d45a8b05bd78d24475e\",\"sha256\":\"af5edfc52c4196654001d8a8dabebe98b8bb2acfc86727e2cdca6727c66909b7\"},{\"index\":21,\"path\":\"any/model.json.part021.txt\",\"byteOffset\":5505024,\"bytes\":262144,\"gitBlob\":\"ac704df69e19576d0b533c14c3093cb800d05199\",\"sha256\":\"57f21f9793d200004b7210dda481803a484e5fa4aebbee37352066ea01fe9f04\"},{\"index\":22,\"path\":\"any/model.json.part022.txt\",\"byteOffset\":5767168,\"bytes\":262144,\"gitBlob\":\"bc4f4d936fe195616d423290751207f05e078d7d\",\"sha256\":\"123330247f8464beaefa3616cf0236234e49ae35bc1eca7df92d9049f45e622d\"},{\"index\":23,\"path\":\"any/model.json.part023.txt\",\"byteOffset\":6029312,\"bytes\":262144,\"gitBlob\":\"624212374b28ed6a72d8c767f4a03aa2b4f94984\",\"sha256\":\"0aa31b92d9d9527ea447152f6c2000be37e8a641b1cfd4b0f8440396655a17f3\"},{\"index\":24,\"path\":\"any/model.json.part024.txt\",\"byteOffset\":6291456,\"bytes\":187521,\"gitBlob\":\"3a6c065238a720ae449273756f8438cc9b673614\",\"sha256\":\"722fd6e022744134f9c5ce03abd9518e6082c53569f9dcd4aa654453aacfafcd\"}],\"packages\":936,\"modules\":123,\"directFiles\":5018,\"ignoredFiles\":2817,\"generatedMainCount\":2,\"metadataOnlyBuiltins\":[\"unsafe\"]}},\"commands\":{\"sdk-object34\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"packages\":590,\"directFiles\":3203,\"ignoredFiles\":2512,\"selectedParents\":15,\"selectedChildren\":19,\"selectedEvents\":34,\"metadataDependencyEdges\":55721,\"packageIdentitySHA256\":\"acda2f3045c5ec22ce808b96b9c320a02d07f513cd90a277e58d1f0676512d8d\"},\"sdk-crdt13\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"packages\":275,\"directFiles\":1772,\"ignoredFiles\":1803,\"selectedParents\":5,\"selectedChildren\":8,\"selectedEvents\":13,\"metadataDependencyEdges\":17624,\"packageIdentitySHA256\":\"dc3d13264f2440782230b5aed31acf6ae3e7d06e1086d51d145b0f6c8af84db6\"},\"any-editor6\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/editor\",\"packages\":444,\"directFiles\":2483,\"ignoredFiles\":2381,\"selectedParents\":1,\"selectedChildren\":5,\"selectedEvents\":6,\"metadataDependencyEdges\":35919,\"packageIdentitySHA256\":\"360effb2d4747747788de3275a4da0ef4e22170b52c7e29e171a914bb69cc6af\"},\"any-migrationnative3\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"packages\":934,\"directFiles\":5014,\"ignoredFiles\":2817,\"selectedParents\":3,\"selectedChildren\":0,\"selectedEvents\":3,\"metadataDependencyEdges\":125943,\"packageIdentitySHA256\":\"72bce329130e6efd01a4b53647d1843183b0009731797b96001b8d4e740474d9\"}},\"modelPartsTotal\":42,\"modelBytesTotal\":10774372,\"maximumPartBytes\":262144,\"sourceMaps\":{\"SDK\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"},\"combined\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"}},\"canonicalRoots\":{\"sdk\":\"/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate\",\"any\":\"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/candidate\",\"module\":\"/root/go/pkg/mod\",\"goroot\":\"/mnt/development/toolchains/go1.27.4/go\"},\"modelAcceptance\":{\"externalBytes\":false,\"toolchainBytes\":false,\"gnuClosure\":false,\"sourceInputBeforeWholeWitnessRequired\":false,\"newSourceCopyOrMount\":false,\"assemblyIncludes\":false,\"cgoBuildTrace\":false,\"currentCompilerTrace\":false,\"originalRuntimeJob\":false,\"testEvents\":0,\"activeSourceAdoption\":false,\"historicalWholeSourceAuditBound\":true,\"metadataOnlyRootQualificationBound\":true},\"directFields\":[\"GoFiles\",\"CgoFiles\",\"CFiles\",\"CXXFiles\",\"MFiles\",\"HFiles\",\"FFiles\",\"SFiles\",\"SwigFiles\",\"SwigCXXFiles\",\"SysoFiles\",\"EmbedFiles\"],\"ignoredFields\":[\"IgnoredGoFiles\",\"IgnoredOtherFiles\"],\"requiredCurrentSourceState\":\"PENDING_CURRENT_CAPTURE_OR_QUALIFIED_REUSE\",\"sourceAudits\":{\"SDK\":{\"gitBlob\":\"694321dadb644154d3998573b4cbdb1bf6de71d5\",\"bytes\":739697,\"sha256\":\"b5e951e341fd6891988492d05ad831294c39420522100345500fb9e76b7123d8\"},\"ANY\":{\"gitBlob\":\"ee982cc561bb9b2c9032e717521c29970563a602\",\"bytes\":1618725,\"sha256\":\"9e358f223535eb85e3aafe8d2de3df8c7160dcfe2bb080831440bd6fde22c88e\"}},\"originalRootQualifications\":{\"SDK\":{\"gitBlob\":\"8b8b590421f7d7d4b91985e595aee6eb53152fb7\",\"bytes\":15376,\"sha256\":\"a27f0ef848d93fb60744accfc2eb4870698ec436309af7a2563090d4da36d84b\"},\"ANY\":{\"gitBlob\":\"63263773c726e86b39597475334423edd329a04a\",\"bytes\":21600,\"sha256\":\"6d83a5daec427f5e6f851b0a46b7a07f8dd691fbf5853a0d8264f52545397ca3\"}},\"fixedMetadataJobs\":{\"SDK\":\"job_c51bc4e2238a\",\"ANY\":\"job_14231d286207\"}}")
COMMANDS = json.loads("{\"sdk-object34\":{\"id\":\"sdk-object34\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\",\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"runRegexp\":\"^(TestStructuralEditorEpochSignedReservationAndCurrentProjection|TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar|TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes|TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch|TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse|TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup|TestStructuralEditorNativeHeaderBodyAndEpochMustAgree|TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec|TestStructuralEditorNativePermanentDeleteStillWins|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused|TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter|TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects)$\",\"cohorts\":[{\"name\":\"native27\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\"],\"eventCount\":27,\"selectionAuthority\":\"fff02472bba4d7c7bdd0abe7218edd77fa15c8e9\"},{\"name\":\"inverse7\",\"parents\":[\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"eventCount\":7,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]},\"sdk-crdt13\":{\"id\":\"sdk-crdt13\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"runRegexp\":\"^(TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger|TestEditorReplayProjectionExactFloat64MetadataBoundary|TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain)$\",\"cohorts\":[{\"name\":\"numeric13\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"eventCount\":13,\"selectionAuthority\":\"ff741ec87af0affa972cb2d4a74847de1148a452\"}]},\"any-editor6\":{\"id\":\"any-editor6\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/editor\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"runRegexp\":\"^(TestStructuralLegacyReplayUsesActualStatelessEditor)$\",\"cohorts\":[{\"name\":\"ANY-clone6\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"eventCount\":6,\"selectionAuthority\":\"a6610c91aea1a4b69f52f4b3dc1bfc9a3d19ce13\"}]},\"any-migrationnative3\":{\"id\":\"any-migrationnative3\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"runRegexp\":\"^(TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore|TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField|TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget)$\",\"cohorts\":[{\"name\":\"ANY-inverse3\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"eventCount\":3,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]}}")

READ_FLAGS = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NOATIME
MAX_READ = 65536
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
MODEL_MEMBERS = ('manifest.json', 'any', 'sdk')
RUNTIME_ROOTS = {
    'sdk': '/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/source/.runtime-artifacts/sdk-source',
    'any': '/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/source',
    'module': '/root/go/pkg/mod',
    'goroot': '/mnt/development/toolchains/go1.27.4/go'}


def need(value, message):
    if not value:
        raise RuntimeError('native56 model binding: '+message)


def full11(st):
    return [str(x) for x in (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
                            st.st_nlink, st.st_size, st.st_blocks, st.st_atime_ns,
                            st.st_mtime_ns, st.st_ctime_ns)]


def closed_identity(value):
    need(type(value) is list and len(value) == 11 and
         all(type(x) is str and 0 < len(x) <= 32 and x.isascii() and
             x.isdecimal() and str(int(x)) == x for x in value), 'actual full11 canonical decimal-string vector')
    return value


def closed_pin(pin):
    need(type(pin) is dict and set(pin) == {'gitBlob', 'bytes', 'sha256'} and
         type(pin['bytes']) is int and 0 < pin['bytes'] <= 8*1024*1024,
         'bounded whole model/control pin')
    for key, size in (('gitBlob', 40), ('sha256', 64)):
        need(type(pin[key]) is str and len(pin[key]) == size and
             all(x in '0123456789abcdef' for x in pin[key]), 'exact lowercase digest')
    return pin


def whole_pin(raw, expected):
    closed_pin(expected)
    need(type(raw) is bytes and len(raw) == expected['bytes'], 'complete raw byte length')
    need(hashlib.sha256(raw).hexdigest() == expected['sha256'] and
         hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()
         == expected['gitBlob'], 'whole SHA256 and Git blob identity before parsing')
    return raw


def object_pairs(pairs):
    need(len(pairs) <= 16384, 'bounded JSON object')
    result = {}
    for key, value in pairs:
        need(type(key) is str and key not in result, 'no duplicate JSON field')
        result[key] = value
    return result


def no_constant(value):
    raise RuntimeError('native56 model binding: nonfinite JSON constant '+value)


def parse_whole(raw, expected):
    whole_pin(raw, expected)
    need(raw.endswith(b'\n') and not raw.endswith(b'\n\n'), 'exact original final LF')
    value = json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=object_pairs,
                       parse_constant=no_constant)
    need(type(value) is dict, 'one complete pinned JSON object')
    return value


def freeze(value, tick, budget=None, depth=0):
    if budget is None:
        budget = [0]
    budget[0] += 1
    need(budget[0] <= 1048576 and depth <= 32, 'bounded immutable model projection')
    if budget[0] % 256 == 0:
        tick()
    if type(value) is dict:
        return MappingProxyType({key: freeze(child, tick, budget, depth+1)
                                 for key, child in value.items()})
    if type(value) is list:
        return tuple(freeze(child, tick, budget, depth+1) for child in value)
    need(value is None or type(value) in (str, int, bool), 'closed model scalar types')
    return value


def private_directory(st):
    need(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700 and
         st.st_uid == st.st_gid == 0 and st.st_nlink >= 1,
         'one physical owned private directory')


def private_leaf(st, size):
    need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and
         st.st_uid == st.st_gid == 0 and st.st_nlink == 1 and
         st.st_size == size and st.st_blocks >= 0,
         'one installed private exact-sized regular model file')


class FixedModelReader:
    """Own only temporary read FDs; caller retains the qualified preparation FD."""
    def __init__(self, preparation_fd, actual_identity, deadline, resource_guard):
        need(type(preparation_fd) is int and preparation_fd >= 0 and
             callable(deadline) and callable(resource_guard),
             'actual owned preparation FD and inherited guards')
        self.preparation_fd = preparation_fd
        self.preparation_identity = list(closed_identity(actual_identity))
        self.deadline, self.resource_guard = deadline, resource_guard
        self.payload_bytes, self.probe_bytes, self.read_calls = 0, 0, 0
        self.identities, self.opened, self.directories = [], {}, []
        self._fd_pending, self._fd_failed, self._fd_errors = None, False, []
        self.labels = {preparation_fd: ''}
        self.closed = False
        self.tick()
        st = os.fstat(preparation_fd)
        private_directory(st)
        need(not os.get_inheritable(preparation_fd) and
             full11(st) == self.preparation_identity,
             'exact actual installed preparation identity; no future inode invention')

    def tick(self):
        self.deadline()
        self.resource_guard()
        need(not self.closed and not self._fd_failed and
             full11(os.fstat(self.preparation_fd)) == self.preparation_identity,
             'same preparation identity throughout fixed reads')

    def acquire(self, operation):
        self.tick()
        need(not self._fd_failed and self._fd_pending is None and
             len(self.opened) < 4,
             'prospective owned descriptor bound and empty emergency custody')
        # Allocate the custody record before the OS acquisition. Registration
        # failure cannot discard its number, including when cleanup-close fails.
        entry = {'fd': None, 'uncertainClose': False}
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._fd_pending = entry
            try:
                fd = operation()
            except BaseException:
                self._fd_pending = None
                raise
            entry['fd'] = fd
            try:
                self.opened[fd] = entry
            except BaseException:
                self._fd_failed = True
                entry['uncertainClose'] = True
                try:
                    os.close(fd)
                except BaseException as error:
                    if len(self._fd_errors) < 4:
                        self._fd_errors.append('registration cleanup: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                else:
                    self._fd_pending = None
                raise
            self._fd_pending = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        return fd

    def open_directory(self, parent, name):
        self.tick()
        need(parent in self.labels and name in ('models', 'sdk', 'any'),
             'one fixed private directory component')
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        private_directory(before)
        fd = self.acquire(lambda: os.open(name, DIR_FLAGS, dir_fd=parent))
        self.labels[fd] = '/'.join(x for x in (self.labels[parent], name) if x)
        try:
            need(full11(os.fstat(fd)) == full11(before) ==
                 full11(os.stat(name, dir_fd=parent, follow_symlinks=False)) and
                 not os.get_inheritable(fd), 'directory before/open/name full11')
            need(len(self.directories) < 3, 'only three fixed model directories')
            self.directories.append({'path': PREPARATION+'/'+self.labels[fd],
                                     'full11': full11(before)})
            self.tick()
            return fd, full11(before)
        except BaseException:
            self.close_fd(fd)
            raise

    def close_fd(self, fd):
        need(fd != self.preparation_fd, 'never close the caller-owned borrowed root')
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            if fd in self.opened:
                entry = self.opened[fd]
                need(not entry['uncertainClose'],
                     'never retry an uncertain close of a possibly reused descriptor')
                # The existing record is marked before close, without allocating
                # new custody after a syscall that may already release the FD.
                entry['uncertainClose'] = True
                try:
                    os.close(fd)
                    del self.opened[fd]
                    self.labels.pop(fd, None)
                except BaseException as error:
                    self._fd_failed = True
                    if len(self._fd_errors) < 4:
                        self._fd_errors.append('owned close or bookkeeping: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                    raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _cleanup_fds(self):
        # This bounded failure path performs no fresh resource/deadline work.
        # Uncertain registered or emergency custody is retained, never retried.
        for fd in tuple(reversed(self.opened)):
            if self.opened[fd]['uncertainClose']:
                continue
            try:
                self.close_fd(fd)
            except BaseException as error:
                self._fd_failed = True
                if (not self.opened.get(fd, {}).get('uncertainClose', False) and
                        len(self._fd_errors) < 4):
                    self._fd_errors.append(type(error).__name__ + ': ' + str(error)[:256])

    def _fd_custody(self):
        held = tuple(self.opened.values()) + (
            () if self._fd_pending is None else (self._fd_pending,))
        return {'ownedDescriptors': len(held),
                'registeredDescriptors': list(self.opened),
                'emergencyDescriptor': (None if self._fd_pending is None else
                                        self._fd_pending['fd']),
                'uncertainDescriptors': [entry['fd'] for entry in held
                                         if entry['uncertainClose']],
                'failed': self._fd_failed, 'closeErrors': list(self._fd_errors)}

    def exact_names(self, fd, expected):
        self.tick()
        expected = tuple(expected)
        need(0 < len(expected) <= 32 and len(set(expected)) == len(expected),
             'finite fixed directory membership')
        before, found = full11(os.fstat(fd)), []
        entries = None
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
            try:
                entries = os.scandir(fd)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            with entries:
                for entry in entries:
                    self.tick()
                    need(len(found) < len(expected) and entry.name in expected and
                         entry.name not in found, 'incremental bounded exact names')
                    found.append(entry.name)
        finally:
            if entries is not None:
                entries.close()
        need(set(found) == set(expected) and full11(os.fstat(fd)) == before,
             'all fixed names and unchanged directory identity')

    def read(self, parent, name, expected):
        self.tick()
        expected = dict(closed_pin(dict(expected)))
        need(parent in self.labels and type(name) is str and
             '/' not in name and '\\' not in name and '\0' not in name and
             name not in ('', '.', '..'), 'one fixed file component')
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        private_leaf(before, expected['bytes'])
        fd = self.acquire(lambda: os.open(name, READ_FLAGS, dir_fd=parent))
        try:
            need(full11(os.fstat(fd)) == full11(before) ==
                 full11(os.stat(name, dir_fd=parent, follow_symlinks=False)) and
                 not os.get_inheritable(fd), 'leaf before/open/name full11')
            data = bytearray()
            cap = LOAD_SPEC['modelBytesTotal']+LOAD_SPEC['manifest']['bytes']
            while len(data) < expected['bytes']:
                self.tick()
                count = min(MAX_READ, expected['bytes']-len(data))
                need(self.payload_bytes+count <= cap, 'prospective whole model read cap')
                block = os.read(fd, count)
                self.read_calls += 1
                need(0 < len(block) <= count, 'complete regular-file model read')
                self.payload_bytes += len(block)
                data.extend(block)
            self.tick()
            need(self.probe_bytes < 43, 'one bounded one-byte EOF request per file')
            self.probe_bytes += 1
            extra = os.read(fd, 1)
            self.read_calls += 1
            need(extra == b'', 'no bytes beyond the exact model member')
            need(full11(os.fstat(fd)) ==
                 full11(os.stat(name, dir_fd=parent, follow_symlinks=False)) ==
                 full11(before), 'leaf after/name full11 unchanged')
            raw = whole_pin(bytes(data), expected)
            need(len(self.identities) < 43, 'prospective fixed member readback count')
            self.identities.append({'path': PREPARATION+'/'+self.labels[parent]+'/'+name,
                                    'pin': expected, 'full11': full11(before)})
            self.tick()
            return raw
        finally:
            self.close_fd(fd)

    def finish(self):
        self.tick()
        need(self.payload_bytes == LOAD_SPEC['modelBytesTotal']+
             LOAD_SPEC['manifest']['bytes'] and len(self.identities) == 43 and
             self.probe_bytes == 43 and len(self.directories) == 3 and not self.opened and
             self._fd_pending is None and not self._fd_errors and not self._fd_failed,
             'manifest+42 parts complete, all bounded EOFs and owned FDs closed')
        self.closed = True
        return {'schema': 'pinkha-native56-fixed-model-physical-read-v1',
                'payloadBytes': self.payload_bytes, 'EOFProbeRequestedBytes': self.probe_bytes,
                'fileCount': 43, 'readCalls': self.read_calls,
                'preparationFull11': self.preparation_identity,
                'directories': self.directories, 'files': self.identities,
                'ownedFDsClosed': True, 'sourcePayloadOrCompilerAdmission': False}

    def abort(self):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._cleanup_fds()
            clean = (not self.opened and self._fd_pending is None and
                     not self._fd_errors and not self._fd_failed)
            self.closed = clean
            need(clean, 'complete owned-FD abort closure; custody=' + str(self._fd_custody()))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def _part_pin(row):
    return {key: row[key] for key in ('gitBlob', 'bytes', 'sha256')}


def _sorted_unique(values, limit, label):
    need(type(values) is list and len(values) <= limit and
         all(type(x) is str and 0 < len(x) <= 4096 and '\0' not in x for x in values) and
         values == sorted(set(values)), 'exact sorted bounded '+label)
    return values


def _validate_model(context, model, tick):
    tick()
    declared = LOAD_SPEC['models'][context]
    need(model['schema'] == 'pinkha-native56-current1742-separated-compiler-input-model-v3' and
         model['status'] == 'DESCRIPTIONS_AND_EXPECTED_SOURCE_ONLY_NOT_BYTE_OR_RUNTIME_ADMISSION' and
         model['moduleContext'] == context and
         model['actualMetadataJob'] == LOAD_SPEC['fixedMetadataJobs'][context],
         'exact model context and original metadata job')
    need(model['sourceMaps'] == LOAD_SPEC['sourceMaps'] and
         model['canonicalRoots'] == LOAD_SPEC['canonicalRoots'] and
         model['acceptance'] == LOAD_SPEC['modelAcceptance'] and
         model['derivation']['metadataQualification'] == LOAD_SPEC['metadataQualification'] and
         model['derivation']['sourceAudit'] == LOAD_SPEC['sourceAudits'][context] and
         model['derivation']['originalRootQualification'] ==
         LOAD_SPEC['originalRootQualifications'][context],
         'whole metadata/source authority; runtime admission flags stay false')
    need(model['packageCount'] == declared['packages'] == len(model['packages']) and
         model['moduleCount'] == declared['modules'] == len(model['modules']) and
         len(model['sourceFiles']) == declared['directFiles'] and
         len(model['ignoredAnalyzerFiles']) == declared['ignoredFiles'],
         'exact model counts, not another module context or subset')
    fields = LOAD_SPEC['directFields']
    need(model['sourceFieldPolicy']['direct'] == fields and
         model['sourceFieldPolicy']['ignoredAnalyzerOnly'] == LOAD_SPEC['ignoredFields'],
         'direct compilation and ignored analyzer roles remain separate')
    packages = {}
    for package in model['packages']:
        tick()
        identity = package['id']
        need(type(identity) is str and 0 < len(identity) <= 4096 and
             identity not in packages and package['moduleContext'] == context,
             'unique whole ordinary/synthetic current identity')
        packages[identity] = package
    package_ids = frozenset(packages)
    need(list(packages) == sorted(packages) and
         [x['id'] for x in packages.values() if x['metadataOnlyBuiltin']] ==
         declared['metadataOnlyBuiltins'] == ['unsafe'] and
         sum(x['generatedTestMain'] for x in packages.values()) ==
         declared['generatedMainCount'] == 2,
         'only exact unsafe metadata-only builtin and two generated main descriptions')
    indexed = {}
    for file in model['sourceFiles']:
        tick()
        path = file['path']
        need(type(path) is str and path.startswith('/') and
             str(PurePosixPath(path)) == path and '..' not in PurePosixPath(path).parts and
             '\\' not in path and '\0' not in path and path not in indexed,
             'unique canonical direct source path')
        need(file['role'] in ('sdk', 'any', 'module', 'goroot') and
             file['byteAdmission'] == LOAD_SPEC['requiredCurrentSourceState'],
             'source declaration does not supply a current byte witness')
        _sorted_unique(file['metadataFields'], 12, 'source roles')
        _sorted_unique(file['packages'], 1024, 'source package identities')
        need(file['packages'] and set(file['packages']) <= package_ids and
             set(file['metadataFields']) <= set(fields), 'exact field/package relationships')
        need(path == model['canonicalRoots'][file['role']]+'/'+file['relativePath'],
             'exact canonical root for each source role')
        if file['role'] in ('sdk', 'any'):
            source = file['expectedSource']
            authority = model['sourceMaps']['SDK' if file['role'] == 'sdk' else 'combined']
            witness = file['historicalSourceWitness']
            need(type(source) is dict and source['mapGitBlob'] == authority['gitBlob'] and
                 source['actualPrivateStageMode'] == 0o600 and
                 source['authority'] == 'EXPECTED_MAP_PIN_REQUIRES_CURRENT_BYTE_WITNESS' and
                 witness['auditGitBlob'] == LOAD_SPEC['sourceAudits'][context]['gitBlob'] and
                 witness['identityFieldCount'] == 10 and
                 witness['exactRawIdentityRetainedByReference'] is True and
                 witness['currentByteOrQualifiedMetadataRevalidationRequired'] is True,
                 'historical source provenance is not current physical byte admission')
        else:
            need(file['expectedSource'] is None, 'no invented external byte pin')
        indexed[path] = file
    need(list(indexed) == sorted(indexed) and len(model['commands']) == 2,
         'stable whole source order and two selected commands')
    command_views = {}
    for command in model['commands']:
        tick()
        found = [key for key, spec in COMMANDS.items()
                 if spec['moduleContext'] == context and spec['package'] == command['target']]
        need(len(found) == 1, 'exact command selector authority')
        command_id, = found
        spec, expected = COMMANDS[command_id], LOAD_SPEC['commands'][command_id]
        identities = _sorted_unique(command['exactAdmittedPackageIdentities'], 1024,
                                    'per-command complete dependency identities')
        selected = frozenset(identities)
        identity_digest = hashlib.sha256(json.dumps(identities, ensure_ascii=True,
                                                   separators=(',', ':')).encode('ascii')).hexdigest()
        need(identity_digest == expected['packageIdentitySHA256'],
             'complete current command identity list hash, not only its count')
        need(len(selected) == expected['packages'] and selected <= package_ids and
             {command['target'], command['target']+'.test',
              command['target']+' ['+command['target']+'.test]'} <= selected and
             command['moduleContext'] == context and
             command['selectedParents'] == spec['parents'] and
             command['selectedChildren'] == spec['children'] and
             command['selectedEvents'] == expected['selectedEvents'] and
             command['metadataDependencyEdges'] == expected['metadataDependencyEdges'],
             'unchanged tests and exact per-command package graph')
        direct = [row for row in model['sourceFiles']
                  if any(identity in selected for identity in row['packages'])]
        ignored = [row for row in model['ignoredAnalyzerFiles']
                   if any(identity in selected for identity in row['packages'])]
        need(len(direct) == expected['directFiles'] and len(ignored) == expected['ignoredFiles'],
             'exact command direct/analyzer subsets')
        by_path = {row['path']: row for row in direct}
        for identity in identities:
            tick()
            package = packages[identity]
            for imported in package['imports']:
                actual = package['importMap'].get(imported, imported)
                if actual == 'C':
                    need(package['files']['CgoFiles'], 'C edge only for actual Cgo source')
                else:
                    need(actual in selected, 'no package imported from another command/context')
            if package['generatedTestMain']:
                need(package['generatedMain']['requiresOwnedCurrentDriverGeneratedSource'] is True and
                     package['generatedMain']['reusableCacheOrSourceAdmission'] is False,
                     'old generated testmain is not reusable source or cache authority')
            for field in fields:
                for path in package['files'][field]:
                    need(path in by_path and field in by_path[path]['metadataFields'] and
                         identity in by_path[path]['packages'], 'exact direct source membership')
        command_views[command_id] = {
            'schema': 'pinkha-native56-command-model-description-v1',
            'command': command_id, 'moduleContext': context, 'modelPin': dict(declared['pin']),
            'exactPackageIdentities': selected, 'packageIdentitySHA256': identity_digest,
            'packages': {identity: packages[identity] for identity in identities},
            'directSources': direct, 'ignoredAnalyzerSources': ignored,
            'selectedParents': list(spec['parents']), 'selectedChildren': list(spec['children']),
            'currentSourceBytesQualified': False, 'currentBuildOrGNUQualified': False}
    need(set(command_views) == {key for key, spec in COMMANDS.items()
                               if spec['moduleContext'] == context},
         'both exact command views present')
    tick()
    return package_ids, command_views


class Native56ModelSet:
    """Immutable metadata descriptions; all current execution authority stays separate."""
    def __init__(self, raws, physical_read, tick):
        need(type(raws) is dict and set(raws) == {'SDK', 'ANY'} and callable(tick),
             'both whole model contexts and inherited guards')
        self._models, self._identities, self._commands = {}, {}, {}
        self._tick, self._read = tick, freeze(physical_read, tick)
        for context in ('SDK', 'ANY'):
            tick()
            model = parse_whole(raws[context], LOAD_SPEC['models'][context]['pin'])
            identities, views = _validate_model(context, model, tick)
            self._identities[context], self._models[context] = identities, freeze(model, tick)
            for command_id, view in views.items():
                selected = view.pop('exactPackageIdentities')
                immutable = dict(freeze(view, tick))
                immutable['exactPackageIdentities'] = selected
                self._commands[command_id] = MappingProxyType(immutable)
        need(set(self._commands) == set(COMMANDS), 'all four command views')
        tick()

    def qualified_model_packages(self, context, pin):
        self._tick()
        need(context in self._models and dict(pin) == LOAD_SPEC['models'][context]['pin'],
             'the exact whole model pin in its own module context')
        return self._identities[context]

    def qualified_command_packages(self, command_id, pin):
        self._tick()
        need(command_id in self._commands, 'one fixed command')
        view = self._commands[command_id]
        need(dict(pin) == dict(view['modelPin']), 'exact command model pin')
        return view['exactPackageIdentities']

    def command_view(self, command_id, pin):
        self.qualified_command_packages(command_id, pin)
        return self._commands[command_id]

    def metadata_model(self, context, pin):
        self.qualified_model_packages(context, pin)
        return self._models[context]

    def runtime_source_path(self, command_id, pin, canonical_path):
        view = self.command_view(command_id, pin)
        found = [row for row in view['directSources'] if row['path'] == canonical_path]
        need(len(found) == 1, 'only an exact current command direct source may be translated')
        row = found[0]
        relative = row['relativePath']
        need(type(relative) is str and relative and not relative.startswith('/') and
             str(PurePosixPath(relative)) == relative and
             '..' not in PurePosixPath(relative).parts,
             'bounded declared relative source path')
        return RUNTIME_ROOTS[row['role']]+'/'+relative

    def physical_read_receipt(self):
        self._tick()
        return self._read

    def check_binding(self, binding):
        self._tick()
        need(type(binding) is dict and
             binding.get('metadataQualification') == LOAD_SPEC['metadataQualification'] and
             type(binding.get('moduleModels')) is dict and
             set(binding['moduleModels']) == {'SDK', 'ANY'},
             'actual metadata qualification and both current model contexts')
        for context in ('SDK', 'ANY'):
            row = binding['moduleModels'][context]
            need(type(row) is dict and set(row) == {'pin', 'exactImportPaths'} and
                 row['pin'] == LOAD_SPEC['models'][context]['pin'] and
                 row['exactImportPaths'] == sorted(self._identities[context]),
                 'exact whole context identity set with command subsets retained')
        need(binding.get('sourceMaps', {}).get('SDK') == LOAD_SPEC['sourceMaps']['SDK'] and
             binding.get('sourceMaps', {}).get('combined') == LOAD_SPEC['sourceMaps']['combined'],
             'exact current SDK838 and outer ANY904 source maps')
        return {'schema': 'pinkha-native56-model-binding-only-v1',
                'status': 'METADATA_DESCRIPTIONS_AND_COMMAND_VIEWS_BOUND',
                'currentInputGNUReleaseOrRuntimeAdmission': False}


def load_native56_models(preparation_fd, actual_preparation_identity, deadline, resource_guard):
    """Read only models/manifest.json plus the42 exact private part files."""
    reader = FixedModelReader(preparation_fd, actual_preparation_identity, deadline, resource_guard)
    roots, raws = [], {}
    try:
        model_fd, identity = reader.open_directory(preparation_fd, 'models')
        roots.append((preparation_fd, 'models', model_fd, identity))
        reader.exact_names(model_fd, MODEL_MEMBERS)
        manifest = parse_whole(reader.read(model_fd, 'manifest.json', LOAD_SPEC['manifest']),
                               LOAD_SPEC['manifest'])
        need(manifest['partsTotal'] == LOAD_SPEC['modelPartsTotal'] == 42 and
             manifest['bytesTotal'] == LOAD_SPEC['modelBytesTotal'] == 10774372 and
             manifest['maximumPartBytes'] == LOAD_SPEC['maximumPartBytes'] == 262144,
             'whole42-part manifest and aggregate byte bound')
        for context in ('SDK', 'ANY'):
            declared, actual = LOAD_SPEC['models'][context], manifest['models'][context]
            need(actual['bytes'] == declared['pin']['bytes'] and
                 actual['sha256'] == declared['pin']['sha256'] and
                 actual['computedGitBlob'] == declared['pin']['gitBlob'] and
                 actual['wholeRemoteBlobCreated'] is False and
                 actual['partCount'] == len(declared['parts']) and
                 [{key: row[key] for key in
                   ('index', 'path', 'byteOffset', 'bytes', 'gitBlob', 'sha256')}
                  for row in actual['parts']] == declared['parts'],
                 'literal pieces and computed whole identity, no remote whole-blob claim')
            directory = context.lower()
            directory_fd, identity = reader.open_directory(model_fd, directory)
            roots.append((model_fd, directory, directory_fd, identity))
            names = [PurePosixPath(row['path']).name for row in declared['parts']]
            reader.exact_names(directory_fd, names)
            parts, offset = [], 0
            for index, row in enumerate(declared['parts']):
                reader.tick()
                need(row['index'] == index and row['byteOffset'] == offset and
                     row['path'] == directory+'/'+names[index] and
                     0 < row['bytes'] <= LOAD_SPEC['maximumPartBytes'],
                     'fixed contiguous offsets and exact relative names')
                part = reader.read(directory_fd, names[index], _part_pin(row))
                parts.append(part)
                offset += len(part)
                need(offset <= declared['pin']['bytes'], 'bounded whole model assembly')
            raw = b''.join(parts)
            need(offset == declared['pin']['bytes'], 'complete assembled model')
            raws[context] = whole_pin(raw, declared['pin'])
            need(full11(os.fstat(directory_fd)) ==
                 full11(os.stat(directory, dir_fd=model_fd, follow_symlinks=False)) ==
                 identity, 'context final descriptor and name identity')
            reader.close_fd(directory_fd)
        for parent, name, fd, identity in roots:
            reader.tick()
            need(full11(os.stat(name, dir_fd=parent, follow_symlinks=False)) == identity,
                 'all fixed directories retain final named identity')
            if fd in reader.opened:
                need(full11(os.fstat(fd)) == identity, 'open directory final identity')
        reader.close_fd(model_fd)
        physical = reader.finish()

        def tick():
            deadline()
            resource_guard()

        tick()
        result = Native56ModelSet(raws, physical, tick)
        tick()
        return result
    except BaseException:
        reader.abort()
        raise
