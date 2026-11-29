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
LOAD_SPEC = json.loads("{\"schema\":\"pinkha-native56-frozen-model-load-spec-v1\",\"manifest\":{\"gitBlob\":\"b72a4765f2a699eb474b544030becc7841a1be09\",\"bytes\":23221,\"sha256\":\"12efcb725e52cc12b82120c355e909fcc7bcb8da14db34d7b7e2fc4bd213fbc3\"},\"metadataQualification\":{\"gitBlob\":\"d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d\",\"bytes\":340750,\"sha256\":\"f33cb4a65f69a7c69dde615df5c11c75c092cd3c25d146c29df4b62a2c5da81b\"},\"sourceAudit\":{\"gitBlob\":\"c1e871276b28fa9e915e9eedba1a5bb27e85e190\",\"bytes\":1596592,\"sha256\":\"d2140d21dfd4621d688264912888dd7c955f6422868c22b0adde272c21c75b22\"},\"models\":{\"SDK\":{\"pin\":{\"gitBlob\":\"d8a7ef37e08b446ede5ba8fca8869176a39ab022\",\"bytes\":4305992,\"sha256\":\"308579d30c5a58265af8430e0bef4fa7b115c8efac91ea799b4c765620d5876e\"},\"parts\":[{\"index\":0,\"path\":\"sdk/model.json.part000.txt\",\"byteOffset\":0,\"bytes\":262144,\"gitBlob\":\"77ad25d593cc11cd13782b6b9d8175c04ae831a2\",\"sha256\":\"2bb82425e1515dc097cf4f75ced49d47801685cfcacb6012b9bb22c40f7ea1bd\"},{\"index\":1,\"path\":\"sdk/model.json.part001.txt\",\"byteOffset\":262144,\"bytes\":262144,\"gitBlob\":\"b3a762de1f3e3fd9872a22c475e8c5e90f883a68\",\"sha256\":\"e8aea34407aadae414f92212f12362ce088c0913a51ec86a06911ea19e9e1e5d\"},{\"index\":2,\"path\":\"sdk/model.json.part002.txt\",\"byteOffset\":524288,\"bytes\":262144,\"gitBlob\":\"2fc1b631416abad983fcedf931952377ca503f1a\",\"sha256\":\"baa98a2c67b897028ec4c8f7ec03158cfcdf42602f1cf119399b6751535b27c1\"},{\"index\":3,\"path\":\"sdk/model.json.part003.txt\",\"byteOffset\":786432,\"bytes\":262144,\"gitBlob\":\"8cd6c6c20f61a7d3114cb5deb0bc4db616ae35fe\",\"sha256\":\"8417767511912c2d497b1f3dcf200c8c2c5cb6b4a619bbd191b95ff2795bc3cc\"},{\"index\":4,\"path\":\"sdk/model.json.part004.txt\",\"byteOffset\":1048576,\"bytes\":262144,\"gitBlob\":\"074b8f99b1677cdf8eb49ffd82e5e2d92c2963ef\",\"sha256\":\"6a94ea6de8a1c806a611c2f97e6eb89ac01a5d23c9d20850a8897a9c070fed1f\"},{\"index\":5,\"path\":\"sdk/model.json.part005.txt\",\"byteOffset\":1310720,\"bytes\":262144,\"gitBlob\":\"3df068c1d6871978e51be725a615ef5e9617beb9\",\"sha256\":\"c85bb49425ef1a0d17605b0a3a821692213aa103f58df7381415fe9df410d19b\"},{\"index\":6,\"path\":\"sdk/model.json.part006.txt\",\"byteOffset\":1572864,\"bytes\":262144,\"gitBlob\":\"6c9da8177177b2bfbcec0fb2c45ffff4035d87ea\",\"sha256\":\"d6874757694aaf788d7ae22b73033ced109b05c1e3bfedcf4e56e6c57f667ebb\"},{\"index\":7,\"path\":\"sdk/model.json.part007.txt\",\"byteOffset\":1835008,\"bytes\":262144,\"gitBlob\":\"6eb71e879a73136d36951d291137b1dc9c65f2b1\",\"sha256\":\"66ed949ccb242db69eb04027b780c88d9ae39ae02d0f6974d8568ccf1d8c00aa\"},{\"index\":8,\"path\":\"sdk/model.json.part008.txt\",\"byteOffset\":2097152,\"bytes\":262144,\"gitBlob\":\"ea1a55d61d3c1863a11880b7c60e65d9fd4fd456\",\"sha256\":\"10e6887147af6b3c49c0be3959597bb65e62c5761d10235c2730b1897172f878\"},{\"index\":9,\"path\":\"sdk/model.json.part009.txt\",\"byteOffset\":2359296,\"bytes\":262144,\"gitBlob\":\"f39255524f9ac1e82eb7973cd3c55382b8b57e50\",\"sha256\":\"72575466e1c005d8acc8671fb72d4805295bde0454f8764f690024974182a672\"},{\"index\":10,\"path\":\"sdk/model.json.part010.txt\",\"byteOffset\":2621440,\"bytes\":262144,\"gitBlob\":\"b14c51694d1d6881a42868f006f2f45443bc2302\",\"sha256\":\"53b7a4784b89c69a52cd9dade36400e758ea9f92092b866ed0247d2c9e9b7e34\"},{\"index\":11,\"path\":\"sdk/model.json.part011.txt\",\"byteOffset\":2883584,\"bytes\":262144,\"gitBlob\":\"810e67d26a6bf9e71b65349bd178002f8e36d839\",\"sha256\":\"31c5d15d94522b25df0861e5780c6c3a7f4482f481d73fd3796efdacdff1245a\"},{\"index\":12,\"path\":\"sdk/model.json.part012.txt\",\"byteOffset\":3145728,\"bytes\":262144,\"gitBlob\":\"8b4ae99161ed0d0b1d40d7eda1ad77eaf126bf47\",\"sha256\":\"f56b32773a931a37a80a7ca4b8787a65af55f071be9dc46fb115899ce0c9c309\"},{\"index\":13,\"path\":\"sdk/model.json.part013.txt\",\"byteOffset\":3407872,\"bytes\":262144,\"gitBlob\":\"90356d0f71e5a07f18998698ef79ce7fe0d0e856\",\"sha256\":\"9a4a9f24165d55651df3a898585572667fb3a134d3dbc10274217edbbd9a5de0\"},{\"index\":14,\"path\":\"sdk/model.json.part014.txt\",\"byteOffset\":3670016,\"bytes\":262144,\"gitBlob\":\"f70afb9e2be707d3588ce387122f7f0bfa1eb6df\",\"sha256\":\"77e47424e9441b985778a7c195c4941cec2138dfd1e058b88c3fdce83bfaceee\"},{\"index\":15,\"path\":\"sdk/model.json.part015.txt\",\"byteOffset\":3932160,\"bytes\":262144,\"gitBlob\":\"e46395110b6a3452563193923f66e8b757cbc9a2\",\"sha256\":\"2928e4fef0be4d2971a1de81b1bb4962eb5abe77ea4ebf45bf651adffa3e8aa7\"},{\"index\":16,\"path\":\"sdk/model.json.part016.txt\",\"byteOffset\":4194304,\"bytes\":111688,\"gitBlob\":\"e511f7a27c55ebc775dd0374bed95bc284bec413\",\"sha256\":\"cd99a79bc9df31fb34f0326c0547db204adddad03b4e207741566a1dd2eb2b1d\"}],\"packages\":592,\"modules\":70,\"directFiles\":3233,\"ignoredFiles\":2512,\"generatedMainCount\":2,\"metadataOnlyBuiltins\":[\"unsafe\"]},\"ANY\":{\"pin\":{\"gitBlob\":\"52e907037d00b86916b339eaee6929fd47d6cf5e\",\"bytes\":6385075,\"sha256\":\"c67c40297a046638989c04e637cb5b2f4c92b3f664a3dce4a09a522391aacab3\"},\"parts\":[{\"index\":0,\"path\":\"any/model.json.part000.txt\",\"byteOffset\":0,\"bytes\":262144,\"gitBlob\":\"c17911c29f50072aa7506890b4217f36e94a17e0\",\"sha256\":\"3d61d8c931f87be3c35d601251df48cced41d6e9bb1f0315798cea803e0c9d35\"},{\"index\":1,\"path\":\"any/model.json.part001.txt\",\"byteOffset\":262144,\"bytes\":262144,\"gitBlob\":\"fae5244208cd22f9b7bfc8d8d7203c05394ee985\",\"sha256\":\"c7fbc74732f09ab789b028558508c2c1a195a974194bdc2012ebc3892ea29ac2\"},{\"index\":2,\"path\":\"any/model.json.part002.txt\",\"byteOffset\":524288,\"bytes\":262144,\"gitBlob\":\"5f8f85d401ff826b61d72e78f7a8db45dc836041\",\"sha256\":\"df1fb3ecb98c63c58883a6a3b397064f80e2f2df2c2a50a427531543759f34f6\"},{\"index\":3,\"path\":\"any/model.json.part003.txt\",\"byteOffset\":786432,\"bytes\":262144,\"gitBlob\":\"97fc920ca8293d00d0014b1e88e201e947c5fcc7\",\"sha256\":\"7b187885302bda6311b566a257943fa384333805867e219f6b7ee236d216c1af\"},{\"index\":4,\"path\":\"any/model.json.part004.txt\",\"byteOffset\":1048576,\"bytes\":262144,\"gitBlob\":\"4ad766b2c606d30d66fb399992fc91f04f504cd0\",\"sha256\":\"b5b4f0b3c19656a68f973615c81154888fdfa42894cd34a4fa312474f6b50ac1\"},{\"index\":5,\"path\":\"any/model.json.part005.txt\",\"byteOffset\":1310720,\"bytes\":262144,\"gitBlob\":\"967455779ba9bb6c06a3f02ab7af1cfc45d07c48\",\"sha256\":\"ef98cbae923514291edd725cdd51d2d64f060a4cc3663157cbfb26a06c1a61bf\"},{\"index\":6,\"path\":\"any/model.json.part006.txt\",\"byteOffset\":1572864,\"bytes\":262144,\"gitBlob\":\"1aeba20db4fce732510b039d1dff2b3a8ec34272\",\"sha256\":\"321ddce0c0e7fc23c93c1b618fe56820351b34c8eae2014e50d1ff40cf7b80a3\"},{\"index\":7,\"path\":\"any/model.json.part007.txt\",\"byteOffset\":1835008,\"bytes\":262144,\"gitBlob\":\"06b4bf1305eac4833362e2aba74f1d32fc3ad605\",\"sha256\":\"520db05bc830d32ecf17e559b6e4532f05a1493419f1cc34754f40ea0d2c3287\"},{\"index\":8,\"path\":\"any/model.json.part008.txt\",\"byteOffset\":2097152,\"bytes\":262144,\"gitBlob\":\"681c22727ff5379c6803b0d26522072ae3e509e2\",\"sha256\":\"1e7f43d54ed4f8225a221c805e8537c5eb0e5923dc266ae7b7549d656730acb7\"},{\"index\":9,\"path\":\"any/model.json.part009.txt\",\"byteOffset\":2359296,\"bytes\":262144,\"gitBlob\":\"0ad0802036a6f52f048d146ac1bd2451e327ec9d\",\"sha256\":\"5bbe54ad1b6baa673761420326a5f820206c9bda323060e54eec0a3557420dea\"},{\"index\":10,\"path\":\"any/model.json.part010.txt\",\"byteOffset\":2621440,\"bytes\":262144,\"gitBlob\":\"3e4f4bdb0de156e1bcc0133c26a1b75ffbb5d383\",\"sha256\":\"38c1d286d9ead3c8b66b1a0c2885f36f79cb6585f58a3bfc58b63c81b234f802\"},{\"index\":11,\"path\":\"any/model.json.part011.txt\",\"byteOffset\":2883584,\"bytes\":262144,\"gitBlob\":\"57d9913d0940f6b5e02874b5242a1d7fc0c7bbb8\",\"sha256\":\"5742ecdfa82bfdf54b629d2e823884efaa5bb7b86efa71d1f17470727ebaa4f8\"},{\"index\":12,\"path\":\"any/model.json.part012.txt\",\"byteOffset\":3145728,\"bytes\":262144,\"gitBlob\":\"4c50b7dd4fb7ef673b236bd0366e02634106c0c6\",\"sha256\":\"de9fa27d20e3c6966aeced24a73b2889d6276cce9dd1bf2dfb44a129378a9db1\"},{\"index\":13,\"path\":\"any/model.json.part013.txt\",\"byteOffset\":3407872,\"bytes\":262144,\"gitBlob\":\"a39497322d7a91655558614f67da593f87141a9a\",\"sha256\":\"cc3b6cc1d480e3ac8b7247b95c3c060bf33598a01599528b5f1627648e500da8\"},{\"index\":14,\"path\":\"any/model.json.part014.txt\",\"byteOffset\":3670016,\"bytes\":262144,\"gitBlob\":\"dc68b34b04f0cdf6378c1049cb4493f0640a860b\",\"sha256\":\"53ef7d392e12d43626de8486fb28dc7d7087b2d5202b953e374de8316584ee29\"},{\"index\":15,\"path\":\"any/model.json.part015.txt\",\"byteOffset\":3932160,\"bytes\":262144,\"gitBlob\":\"a8bd4dcf06108c289a37f04967a2d6f97b2e1e18\",\"sha256\":\"dbfc17c8f91d59769802cd3b068cd07370d22d48f4efa644deca1013febcfd1a\"},{\"index\":16,\"path\":\"any/model.json.part016.txt\",\"byteOffset\":4194304,\"bytes\":262144,\"gitBlob\":\"607d046ad7c2e959bde3f154ce2a92979d8d6929\",\"sha256\":\"c663da0f3aa667c95a40f7b3c598fbc37c55c0ab7f13c3b78af04c505225f6de\"},{\"index\":17,\"path\":\"any/model.json.part017.txt\",\"byteOffset\":4456448,\"bytes\":262144,\"gitBlob\":\"2d1ed7c56cd4e728e51e9a475aedc2fe47129640\",\"sha256\":\"dd27244ca48e45fe209a627f757caa18a121617cbae9961749d96ec3b8dd8feb\"},{\"index\":18,\"path\":\"any/model.json.part018.txt\",\"byteOffset\":4718592,\"bytes\":262144,\"gitBlob\":\"e1a09fd23e6fe65ccc049fd28e83a43a3983dcfb\",\"sha256\":\"25f3e4d9e1137e35e809232131a5b2a7bce05bf8ed783dbc22c25283de58b712\"},{\"index\":19,\"path\":\"any/model.json.part019.txt\",\"byteOffset\":4980736,\"bytes\":262144,\"gitBlob\":\"47687574410f7dca94260a7ed8d378557d4afb7f\",\"sha256\":\"52b972968563f3d0202078c5968b194cb8b2ae4ab4105978b495fed8bff7c4d4\"},{\"index\":20,\"path\":\"any/model.json.part020.txt\",\"byteOffset\":5242880,\"bytes\":262144,\"gitBlob\":\"0996c64327126eab10a5f9d827d017ac05c9bd83\",\"sha256\":\"9b3b84eea1a5b0599a31d08c643c1b1241146bf69f7f47f9502beb6931b69026\"},{\"index\":21,\"path\":\"any/model.json.part021.txt\",\"byteOffset\":5505024,\"bytes\":262144,\"gitBlob\":\"6d2a06643e24605d399853d2184e2f60441614e2\",\"sha256\":\"1a085ee11a7ce553627beddf016533c49c68633d5457b1f59f3e54e576fa6e7c\"},{\"index\":22,\"path\":\"any/model.json.part022.txt\",\"byteOffset\":5767168,\"bytes\":262144,\"gitBlob\":\"bfaad111dabeab4eef473fde4b1ecff4c54c9233\",\"sha256\":\"353e9717d91129ecac8df90e1941669d1da601e9dca40a6249d34d3328680167\"},{\"index\":23,\"path\":\"any/model.json.part023.txt\",\"byteOffset\":6029312,\"bytes\":262144,\"gitBlob\":\"71315c25cc33963ac267a755fd5ce86643271680\",\"sha256\":\"a9bebe620d309042da7d6df76415b6a3784b968f8d7349c449cfc36279856f50\"},{\"index\":24,\"path\":\"any/model.json.part024.txt\",\"byteOffset\":6291456,\"bytes\":93619,\"gitBlob\":\"aa7b93ff6d88a5642c660694c03103dd68a19643\",\"sha256\":\"ac647b59588c333d827d9429f75a452d3abce81e508c71a02b95f48ea1c03093\"}],\"packages\":936,\"modules\":123,\"directFiles\":5005,\"ignoredFiles\":2817,\"generatedMainCount\":2,\"metadataOnlyBuiltins\":[\"unsafe\"]}},\"commands\":{\"sdk-object34\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"packages\":590,\"directFiles\":3196,\"ignoredFiles\":2512,\"selectedParents\":15,\"selectedChildren\":19,\"selectedEvents\":34,\"metadataDependencyEdges\":55719,\"packageIdentitySHA256\":\"acda2f3045c5ec22ce808b96b9c320a02d07f513cd90a277e58d1f0676512d8d\"},\"sdk-crdt13\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"packages\":275,\"directFiles\":1772,\"ignoredFiles\":1803,\"selectedParents\":5,\"selectedChildren\":8,\"selectedEvents\":13,\"metadataDependencyEdges\":17624,\"packageIdentitySHA256\":\"dc3d13264f2440782230b5aed31acf6ae3e7d06e1086d51d145b0f6c8af84db6\"},\"any-editor6\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/editor\",\"packages\":444,\"directFiles\":2479,\"ignoredFiles\":2381,\"selectedParents\":1,\"selectedChildren\":5,\"selectedEvents\":6,\"metadataDependencyEdges\":35911,\"packageIdentitySHA256\":\"360effb2d4747747788de3275a4da0ef4e22170b52c7e29e171a914bb69cc6af\"},\"any-migrationnative3\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"packages\":934,\"directFiles\":5001,\"ignoredFiles\":2817,\"selectedParents\":3,\"selectedChildren\":0,\"selectedEvents\":3,\"metadataDependencyEdges\":125937,\"packageIdentitySHA256\":\"72bce329130e6efd01a4b53647d1843183b0009731797b96001b8d4e740474d9\"}},\"modelPartsTotal\":42,\"modelBytesTotal\":10691067,\"maximumPartBytes\":262144,\"sourceMaps\":{\"SDK\":{\"gitBlob\":\"99c640567edea4134e0bea3eae2460353eb1e9b1\",\"bytes\":164235,\"sha256\":\"beaab7a0f5f97d1dbcb3e0cbb526663ffc652c4df22fb0a8ac18c12773963425\"},\"combined\":{\"gitBlob\":\"b7fd27ae1e4dc17371d609f35ab0e26a17aa4492\",\"bytes\":393850,\"sha256\":\"7b5c94e607f51234d0841103d07d66d8770c3fe2bb109e661a9bdd44d796b7f2\"}},\"canonicalRoots\":{\"sdk\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate\",\"any\":\"/var/lib/pinkha-w1-structural-native56-20261129-metadata1/candidate\",\"module\":\"/root/go/pkg/mod\",\"goroot\":\"/mnt/development/toolchains/go1.27.4/go\"},\"modelAcceptance\":{\"externalBytes\":false,\"toolchainBytes\":false,\"gnuClosure\":false,\"sourceInputBeforeWholeWitnessRequired\":false,\"newSourceCopyOrMount\":false,\"assemblyIncludes\":false,\"cgoBuildTrace\":false,\"currentCompilerTrace\":false,\"originalRuntimeJob\":false,\"testEvents\":0,\"activeSourceAdoption\":false,\"historicalWholeSourceAuditBound\":true,\"metadataOnlyRootQualificationBound\":true},\"directFields\":[\"GoFiles\",\"CgoFiles\",\"CFiles\",\"CXXFiles\",\"MFiles\",\"HFiles\",\"FFiles\",\"SFiles\",\"SwigFiles\",\"SwigCXXFiles\",\"SysoFiles\",\"EmbedFiles\"],\"ignoredFields\":[\"IgnoredGoFiles\",\"IgnoredOtherFiles\"],\"fixedMetadataJob\":\"job_b28f61b6bc97\",\"requiredCurrentSourceState\":\"PENDING_CURRENT_CAPTURE_OR_QUALIFIED_REUSE\"}")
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
                except BaseException as error:
                    self._fd_failed = True
                    if len(self._fd_errors) < 4:
                        self._fd_errors.append('owned close: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                    raise
                else:
                    del self.opened[fd]
                    self.labels.pop(fd, None)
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
    need(model['schema'] == 'pinkha-native56-separated-compiler-input-model-v2' and
         model['status'] == 'DESCRIPTIONS_AND_EXPECTED_SOURCE_ONLY_NOT_BYTE_OR_RUNTIME_ADMISSION' and
         model['moduleContext'] == context and
         model['actualMetadataJob'] == LOAD_SPEC['fixedMetadataJob'],
         'exact model context and original metadata job')
    need(model['sourceMaps'] == LOAD_SPEC['sourceMaps'] and
         model['canonicalRoots'] == LOAD_SPEC['canonicalRoots'] and
         model['acceptance'] == LOAD_SPEC['modelAcceptance'] and
         model['derivation']['metadataQualification'] == LOAD_SPEC['metadataQualification'] and
         model['derivation']['sourceAudit'] == LOAD_SPEC['sourceAudit'],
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
                 witness['auditGitBlob'] == LOAD_SPEC['sourceAudit']['gitBlob'] and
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
             'unchanged SDK827 and outer ANY897 source maps')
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
             manifest['bytesTotal'] == LOAD_SPEC['modelBytesTotal'] == 10691067 and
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
