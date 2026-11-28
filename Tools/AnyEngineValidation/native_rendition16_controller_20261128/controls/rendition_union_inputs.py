#!/usr/bin/env python3
"""Admit the exact published native64/queue/rendition source union.

Import-only source composition. This module opens only the fixed public assets
through the caller's pinned reader. It does not create files, start processes,
read accounts or caches, select tests for execution, or release any runtime.
Call only after the unchanged N24, native64 and accepted-queue admission chain.
C's separate runtime preparation must explicitly adopt any later test-only
correction and its whole qualification-map inverse; this frozen union is not
silently rewritten by such a correction.
"""
import json
from pathlib import Path, PurePosixPath
import re

MIB = 1024**2
SDK_PREFIX = '.runtime-artifacts/sdk-source/'
PROTOCOL = 'pinkha-native64-queue-rendition16-frozen-union-admission-v1'
UNION_SOURCE_COMMIT = 'f0be6b439d369055138441d446a29600d13c7e49'
UNION_EVIDENCE_COMMIT = '53523ab734903fa8c284b697bcebf63b07fe1c84'
HELPER_PATH = 'internal/server/engine_binding_test.go'
HELPER_ASSET = 'retained/any/internal/server/engine_binding_test.go'
ASSETS = json.loads("{\"overlay/sdk/internal/migrationintent/rendition.go\":{\"bytes\":15621,\"sha256\":\"49dc75deb3b864670f26f698fb5ba10d73d244b9ae2a934a1f07b65332fd0e45\",\"mode\":384,\"gitBlob\":\"8d51ba18050cad598eb7d2a280f323248f36d8ad\"},\"overlay/sdk/space/migration_rendition.go\":{\"bytes\":2541,\"sha256\":\"6231d5644061e829b2581451e8dced1450dafd8bd98ed35299ab3764a978bd97\",\"mode\":384,\"gitBlob\":\"3840667d520b6d65143321e2c0eb27cae10f265c\"},\"overlay/sdk/internal/commitguard/prepared_rendition.go\":{\"bytes\":7254,\"sha256\":\"db4b6ad8d4ae43b9cf478e9c57abcc15e7e7aa045ce876b115a932c1f4fc6b28\",\"mode\":384,\"gitBlob\":\"2fe0dd83cfd67e7e3272e08f6f784ec4ff1061f3\"},\"overlay/sdk/internal/commitguard/guard.go\":{\"bytes\":11328,\"sha256\":\"e55f754e839707e8b03493bb6e8fdabc5e788743895b06feb365902b75bab990\",\"mode\":384,\"gitBlob\":\"90a30bcdb34dc713332fd3fbdc5853e3daea313f\"},\"overlay/sdk/internal/object/migration_rendition.go\":{\"bytes\":12671,\"sha256\":\"8814ee33063ef191b2ef9ae73ec1fdb1b3bfdf0c5660a7c5d190f1a20fc61116\",\"mode\":384,\"gitBlob\":\"95f63a3cff9cac821623d4ec96dc19e6f01071e9\"},\"overlay/sdk/internal/spaceobjects/migration_rendition.go\":{\"bytes\":8139,\"sha256\":\"adf0e89e8d1273bf8fe27cedbd9020c8f5f32f917a1d44fd87ae202982ed7ac8\",\"mode\":384,\"gitBlob\":\"ab2c5b88fc818336245cafe5139124c4d093c7c4\"},\"overlay/sdk/internal/spaceimpl/migration_rendition.go\":{\"bytes\":11572,\"sha256\":\"98de4c1520b7961aac66d27acd762aef2e15395215269f613d580235adbcb3b4\",\"mode\":384,\"gitBlob\":\"ab90fe8740242e96e5e401ec34bb95adb0f1fb65\"},\"overlay/any/internal/api/pinkha_migration_rendition.go\":{\"bytes\":1623,\"sha256\":\"7e36c8699a07554568db03dc5f261ce644469ccc42d1c8d4f3ed4f59f779c360\",\"mode\":384,\"gitBlob\":\"dccb28626d96ae32a5cbe7b6a636fd6a0c420619\"},\"overlay/any/internal/server/handlers_pinkha_migration_rendition.go\":{\"bytes\":7952,\"sha256\":\"09be6d954b0c596233238f9ab0ea8683d786de647730fbf5491a873b46f2b4b9\",\"mode\":384,\"gitBlob\":\"b4c60743d8c8987d91456aba05999d7c789e4cbc\"},\"overlay/any/internal/server/routes.go\":{\"bytes\":12678,\"sha256\":\"457295694b8aee9454444dd7bc89a38d73b04abeba2a8fa1b7413560811357b2\",\"mode\":384,\"gitBlob\":\"773a9e32faaa318010e30b37242c3f5407ed8c14\"},\"overlay/any/internal/server/engine_binding.go\":{\"bytes\":9536,\"sha256\":\"7ba54c7dc2addb5901dd27cfe2b22b7c7e9a28bd870c5e8dbe85d9f8b746cb04\",\"mode\":384,\"gitBlob\":\"0add285f6cc29aebda015a8f3f50264e2f1ab544\"},\"overlay/any/internal/pinkha/migrationnative/rendition_test.go\":{\"bytes\":23114,\"sha256\":\"b953fcf9b14ce8f78600379c00f5202064ee9e1d8f8324bcae1590d21a73384b\",\"mode\":384,\"gitBlob\":\"ed3d299092a1cb41637d662b789266526f8b292e\"},\"overlay/sdk/internal/migrationintent/rendition_test.go\":{\"bytes\":10457,\"sha256\":\"6ba8070ead5e322d8ed4239bdefd6d7c9fae79d5ef3d3dc9d0a1ee6f79f6e52f\",\"mode\":384,\"gitBlob\":\"508f90840de6eb17daabbf5a1b6d11b3aa5dd4d9\"},\"overlay/sdk/internal/commitguard/prepared_rendition_test.go\":{\"bytes\":10590,\"sha256\":\"07f0ed75f9cfd628bb59ed59e6e4900080ce199006d976c9b204b2ddfe0c515d\",\"mode\":384,\"gitBlob\":\"afbfb52db5d9115c2ecc76830d76e889b390a3df\"},\"overlay/any/internal/server/handlers_pinkha_migration_rendition_test.go\":{\"bytes\":20792,\"sha256\":\"35bd24c5b6713f2d2f9fab2a31bcf62562edc1e05c014be735b3212a4ce08272\",\"mode\":384,\"gitBlob\":\"fc8ff5ba0a4c3274225a9ad4c98668b440239b6c\"},\"retained/any/internal/server/engine_binding_test.go\":{\"bytes\":11342,\"sha256\":\"c75c8e751a907c350c67f1d9ebc92ef86ad839f79a7295e25c6f492380a0309d\",\"mode\":384,\"gitBlob\":\"a1ef226390cb016e9650fa027f5456402e511114\"},\"before/sdk/internal/commitguard/guard.go\":{\"bytes\":10669,\"sha256\":\"7c1599c8af423ed00661f6f0eb02d429f6313fdf50c1770e1b9546140a00a258\",\"mode\":384,\"gitBlob\":\"d446c7a573bc79e588fc53bcfdff22025d3730ba\"},\"before/any/internal/server/routes.go\":{\"bytes\":12555,\"sha256\":\"339f7e0ac87b1a49cc0ac351661c0071be228cdff3c8d9d07f396150c1948af2\",\"mode\":384,\"gitBlob\":\"2ccbdb15dcec66326ac644a225a3ecd61314b0ce\"},\"before/any/internal/server/engine_binding.go\":{\"bytes\":9246,\"sha256\":\"ae881af5bc244d6814e06b18f2c0e5a03d231479641f0ed29adb31f34e2b777c\",\"mode\":384,\"gitBlob\":\"422f2428e57f9434342f6458435224d79e2bec57\"},\"maps/NATIVE_PRODUCTION_SOURCE_MAP.json\":{\"bytes\":374407,\"sha256\":\"bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805\",\"mode\":384,\"gitBlob\":\"ab06110ff9c47ee68a451f68d21f1e42f18dc2b7\"},\"maps/NATIVE_QUALIFICATION_SOURCE_MAP.json\":{\"bytes\":377878,\"sha256\":\"9170a3c1e61d68241aa72019c327751703323d2003da90c1f47e1aa67ebb9ac9\",\"mode\":384,\"gitBlob\":\"8eec06322c734b760e5e5c1e956b24217e69f92e\"},\"maps/SDK_PRODUCTION_SOURCE_MAP.json\":{\"bytes\":149267,\"sha256\":\"8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d\",\"mode\":384,\"gitBlob\":\"89a9e84818b85dd3606f8fd84ef88a1cb27ce0a9\"},\"maps/SDK_QUALIFICATION_SOURCE_MAP.json\":{\"bytes\":150411,\"sha256\":\"e82e95ddb4bc66303e5d0be3183dc4ad55bc8d4b1dc654116c164546254aad5c\",\"mode\":384,\"gitBlob\":\"ce6d9d169d1da5121c0c71b49f5215c3c7c1af72\"},\"SOURCE_COMPOSITION.json\":{\"bytes\":102110,\"sha256\":\"5be4630fe110a62472868541764c2137113559a49b71b7dc6d7e08574e8e8268\",\"mode\":384,\"gitBlob\":\"ea9ea09b610b21879ad25755d41899ba1e2964d9\"},\"inputs/C16_SOURCE_COMPOSITION.json\":{\"bytes\":13120,\"sha256\":\"b9c0d0dbbc72df57b78607f96cf76784d6bffbbab0b32b76c3929ee6d80fcbf3\",\"mode\":384,\"gitBlob\":\"ab8c9c903d9ef4f7e74b0810945533a63af2a464\"},\"inputs/C16_QUALIFICATION_SOURCE_MAP.json\":{\"bytes\":375672,\"sha256\":\"8c8fbea7fd2dd2741e62dc8c07832d659f354c2219b49843b2443af1a787269d\",\"mode\":384,\"gitBlob\":\"38fcd8c65e1707d955eed5fae00e17d4c2ba0280\"},\"selection/NATIVE64_METHOD_SELECTION.json\":{\"bytes\":24225,\"sha256\":\"e58943629c5c6524e9b4ebe1a0b418842b1a87a4b8d9ebc81dfecafc7aaa1c07\",\"mode\":384,\"gitBlob\":\"b350a9cdc8ceac5c2d834d55fefd0f3f7fe76942\"},\"selection/RENDITION16_METHOD_SELECTION.json\":{\"bytes\":8276,\"sha256\":\"91fbcd3f0560ded4a7f7fbbacefa1f767d40ad54e090e6637ad9bf7c4d7f0582\",\"mode\":384,\"gitBlob\":\"dcb363fd4757d92077d0155404f1b707573fbef8\"},\"ADOPTION_MAP.json\":{\"bytes\":15581,\"sha256\":\"24f455389be63a0344a376e16344f664bd062a593905de4972b28df74d5d8377\",\"mode\":384,\"gitBlob\":\"25ea545696f5f37f8fee202db98ca7ad071bd006\"}}")
PREDECESSOR_MAPS = json.loads("{\"nativeProduction\":{\"gitBlob\":\"d7dcd890b9e5abeca73a0de673090fe4cbca5f7a\",\"bytes\":372320,\"sha256\":\"c948a53320f45cbfebb942c119256a92d323104bae0ec9578011b39953d1e8d6\",\"sourceFiles\":1648},\"nativeQualification\":{\"gitBlob\":\"8c97b62cd0069465d4a3edfa3ce658f71fee30a6\",\"bytes\":374737,\"sha256\":\"4a31ca1a1179347edb5eb45c2b2784b96312c1d44808ba117edbd0b0e32a628e\",\"sourceFiles\":1658},\"sdkProduction\":{\"gitBlob\":\"1b06748e5da2e1698ffc695cb0e4e16a99b56147\",\"bytes\":148000,\"sha256\":\"7cac078bba4b77c7cfff2403ca2f146b662e8c5644644ac68d6efd9bc3995ca9\",\"sourceFiles\":755},\"sdkQualification\":{\"gitBlob\":\"138d9360dc8715a487624119f3d768d737c5650d\",\"bytes\":148696,\"sha256\":\"434a3cff65edaeb48944ef5328621a131068f36be73326c825cccfbbed72a9ce\",\"sourceFiles\":758}}")
UNION_MAPS = json.loads("{\"nativeProduction\":{\"gitBlob\":\"ab06110ff9c47ee68a451f68d21f1e42f18dc2b7\",\"bytes\":374407,\"sha256\":\"bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805\",\"sourceFiles\":1656,\"asset\":\"maps/NATIVE_PRODUCTION_SOURCE_MAP.json\"},\"nativeQualification\":{\"gitBlob\":\"8eec06322c734b760e5e5c1e956b24217e69f92e\",\"bytes\":377878,\"sha256\":\"9170a3c1e61d68241aa72019c327751703323d2003da90c1f47e1aa67ebb9ac9\",\"sourceFiles\":1670,\"asset\":\"maps/NATIVE_QUALIFICATION_SOURCE_MAP.json\"},\"sdkProduction\":{\"gitBlob\":\"89a9e84818b85dd3606f8fd84ef88a1cb27ce0a9\",\"bytes\":149267,\"sha256\":\"8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d\",\"sourceFiles\":761,\"asset\":\"maps/SDK_PRODUCTION_SOURCE_MAP.json\"},\"sdkQualification\":{\"gitBlob\":\"ce6d9d169d1da5121c0c71b49f5215c3c7c1af72\",\"bytes\":150411,\"sha256\":\"e82e95ddb4bc66303e5d0be3183dc4ad55bc8d4b1dc654116c164546254aad5c\",\"sourceFiles\":766,\"asset\":\"maps/SDK_QUALIFICATION_SOURCE_MAP.json\"}}")
ACTIONS = json.loads("[{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/migrationintent/rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":15621,\"sha256\":\"49dc75deb3b864670f26f698fb5ba10d73d244b9ae2a934a1f07b65332fd0e45\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/space/migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":2541,\"sha256\":\"6231d5644061e829b2581451e8dced1450dafd8bd98ed35299ab3764a978bd97\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/commitguard/prepared_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":7254,\"sha256\":\"db4b6ad8d4ae43b9cf478e9c57abcc15e7e7aa045ce876b115a932c1f4fc6b28\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/commitguard/guard.go\",\"kind\":\"production\",\"action\":\"replace\",\"before\":{\"bytes\":10669,\"sha256\":\"7c1599c8af423ed00661f6f0eb02d429f6313fdf50c1770e1b9546140a00a258\",\"nativeMode\":384},\"after\":{\"bytes\":11328,\"sha256\":\"e55f754e839707e8b03493bb6e8fdabc5e788743895b06feb365902b75bab990\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/object/migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":12671,\"sha256\":\"8814ee33063ef191b2ef9ae73ec1fdb1b3bfdf0c5660a7c5d190f1a20fc61116\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/spaceobjects/migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":8139,\"sha256\":\"adf0e89e8d1273bf8fe27cedbd9020c8f5f32f917a1d44fd87ae202982ed7ac8\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/spaceimpl/migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":11572,\"sha256\":\"98de4c1520b7961aac66d27acd762aef2e15395215269f613d580235adbcb3b4\",\"nativeMode\":384}},{\"sourceRelativePath\":\"internal/api/pinkha_migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":1623,\"sha256\":\"7e36c8699a07554568db03dc5f261ce644469ccc42d1c8d4f3ed4f59f779c360\",\"nativeMode\":384}},{\"sourceRelativePath\":\"internal/server/handlers_pinkha_migration_rendition.go\",\"kind\":\"production\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":7952,\"sha256\":\"09be6d954b0c596233238f9ab0ea8683d786de647730fbf5491a873b46f2b4b9\",\"nativeMode\":384}},{\"sourceRelativePath\":\"internal/server/routes.go\",\"kind\":\"production\",\"action\":\"replace\",\"before\":{\"bytes\":12555,\"sha256\":\"339f7e0ac87b1a49cc0ac351661c0071be228cdff3c8d9d07f396150c1948af2\",\"nativeMode\":384},\"after\":{\"bytes\":12678,\"sha256\":\"457295694b8aee9454444dd7bc89a38d73b04abeba2a8fa1b7413560811357b2\",\"nativeMode\":384}},{\"sourceRelativePath\":\"internal/server/engine_binding.go\",\"kind\":\"production\",\"action\":\"replace\",\"before\":{\"bytes\":9246,\"sha256\":\"ae881af5bc244d6814e06b18f2c0e5a03d231479641f0ed29adb31f34e2b777c\",\"nativeMode\":420},\"after\":{\"bytes\":9536,\"sha256\":\"7ba54c7dc2addb5901dd27cfe2b22b7c7e9a28bd870c5e8dbe85d9f8b746cb04\",\"nativeMode\":420}},{\"sourceRelativePath\":\"internal/pinkha/migrationnative/rendition_test.go\",\"kind\":\"test\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":23114,\"sha256\":\"b953fcf9b14ce8f78600379c00f5202064ee9e1d8f8324bcae1590d21a73384b\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/migrationintent/rendition_test.go\",\"kind\":\"test\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":10457,\"sha256\":\"6ba8070ead5e322d8ed4239bdefd6d7c9fae79d5ef3d3dc9d0a1ee6f79f6e52f\",\"nativeMode\":384}},{\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/commitguard/prepared_rendition_test.go\",\"kind\":\"test\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":10590,\"sha256\":\"07f0ed75f9cfd628bb59ed59e6e4900080ce199006d976c9b204b2ddfe0c515d\",\"nativeMode\":384}},{\"sourceRelativePath\":\"internal/server/handlers_pinkha_migration_rendition_test.go\",\"kind\":\"test\",\"action\":\"add\",\"before\":null,\"after\":{\"bytes\":20792,\"sha256\":\"35bd24c5b6713f2d2f9fab2a31bcf62562edc1e05c014be735b3212a4ce08272\",\"nativeMode\":384}}]")
SOURCE_ASSETS = json.loads("{\".runtime-artifacts/sdk-source/internal/migrationintent/rendition.go\":{\"asset\":\"overlay/sdk/internal/migrationintent/rendition.go\",\"bytes\":15621,\"sha256\":\"49dc75deb3b864670f26f698fb5ba10d73d244b9ae2a934a1f07b65332fd0e45\",\"mode\":384,\"gitBlob\":\"8d51ba18050cad598eb7d2a280f323248f36d8ad\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/space/migration_rendition.go\":{\"asset\":\"overlay/sdk/space/migration_rendition.go\",\"bytes\":2541,\"sha256\":\"6231d5644061e829b2581451e8dced1450dafd8bd98ed35299ab3764a978bd97\",\"mode\":384,\"gitBlob\":\"3840667d520b6d65143321e2c0eb27cae10f265c\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/commitguard/prepared_rendition.go\":{\"asset\":\"overlay/sdk/internal/commitguard/prepared_rendition.go\",\"bytes\":7254,\"sha256\":\"db4b6ad8d4ae43b9cf478e9c57abcc15e7e7aa045ce876b115a932c1f4fc6b28\",\"mode\":384,\"gitBlob\":\"2fe0dd83cfd67e7e3272e08f6f784ec4ff1061f3\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/commitguard/guard.go\":{\"asset\":\"overlay/sdk/internal/commitguard/guard.go\",\"bytes\":11328,\"sha256\":\"e55f754e839707e8b03493bb6e8fdabc5e788743895b06feb365902b75bab990\",\"mode\":384,\"gitBlob\":\"90a30bcdb34dc713332fd3fbdc5853e3daea313f\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"replace\"},\".runtime-artifacts/sdk-source/internal/object/migration_rendition.go\":{\"asset\":\"overlay/sdk/internal/object/migration_rendition.go\",\"bytes\":12671,\"sha256\":\"8814ee33063ef191b2ef9ae73ec1fdb1b3bfdf0c5660a7c5d190f1a20fc61116\",\"mode\":384,\"gitBlob\":\"95f63a3cff9cac821623d4ec96dc19e6f01071e9\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/spaceobjects/migration_rendition.go\":{\"asset\":\"overlay/sdk/internal/spaceobjects/migration_rendition.go\",\"bytes\":8139,\"sha256\":\"adf0e89e8d1273bf8fe27cedbd9020c8f5f32f917a1d44fd87ae202982ed7ac8\",\"mode\":384,\"gitBlob\":\"ab2c5b88fc818336245cafe5139124c4d093c7c4\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/spaceimpl/migration_rendition.go\":{\"asset\":\"overlay/sdk/internal/spaceimpl/migration_rendition.go\",\"bytes\":11572,\"sha256\":\"98de4c1520b7961aac66d27acd762aef2e15395215269f613d580235adbcb3b4\",\"mode\":384,\"gitBlob\":\"ab90fe8740242e96e5e401ec34bb95adb0f1fb65\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\"internal/api/pinkha_migration_rendition.go\":{\"asset\":\"overlay/any/internal/api/pinkha_migration_rendition.go\",\"bytes\":1623,\"sha256\":\"7e36c8699a07554568db03dc5f261ce644469ccc42d1c8d4f3ed4f59f779c360\",\"mode\":384,\"gitBlob\":\"dccb28626d96ae32a5cbe7b6a636fd6a0c420619\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\"internal/server/handlers_pinkha_migration_rendition.go\":{\"asset\":\"overlay/any/internal/server/handlers_pinkha_migration_rendition.go\",\"bytes\":7952,\"sha256\":\"09be6d954b0c596233238f9ab0ea8683d786de647730fbf5491a873b46f2b4b9\",\"mode\":384,\"gitBlob\":\"b4c60743d8c8987d91456aba05999d7c789e4cbc\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"add\"},\"internal/server/routes.go\":{\"asset\":\"overlay/any/internal/server/routes.go\",\"bytes\":12678,\"sha256\":\"457295694b8aee9454444dd7bc89a38d73b04abeba2a8fa1b7413560811357b2\",\"mode\":384,\"gitBlob\":\"773a9e32faaa318010e30b37242c3f5407ed8c14\",\"nativeMode\":384,\"role\":\"production\",\"action\":\"replace\"},\"internal/server/engine_binding.go\":{\"asset\":\"overlay/any/internal/server/engine_binding.go\",\"bytes\":9536,\"sha256\":\"7ba54c7dc2addb5901dd27cfe2b22b7c7e9a28bd870c5e8dbe85d9f8b746cb04\",\"mode\":384,\"gitBlob\":\"0add285f6cc29aebda015a8f3f50264e2f1ab544\",\"nativeMode\":420,\"role\":\"production\",\"action\":\"replace\"},\"internal/pinkha/migrationnative/rendition_test.go\":{\"asset\":\"overlay/any/internal/pinkha/migrationnative/rendition_test.go\",\"bytes\":23114,\"sha256\":\"b953fcf9b14ce8f78600379c00f5202064ee9e1d8f8324bcae1590d21a73384b\",\"mode\":384,\"gitBlob\":\"ed3d299092a1cb41637d662b789266526f8b292e\",\"nativeMode\":384,\"role\":\"test\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/migrationintent/rendition_test.go\":{\"asset\":\"overlay/sdk/internal/migrationintent/rendition_test.go\",\"bytes\":10457,\"sha256\":\"6ba8070ead5e322d8ed4239bdefd6d7c9fae79d5ef3d3dc9d0a1ee6f79f6e52f\",\"mode\":384,\"gitBlob\":\"508f90840de6eb17daabbf5a1b6d11b3aa5dd4d9\",\"nativeMode\":384,\"role\":\"test\",\"action\":\"add\"},\".runtime-artifacts/sdk-source/internal/commitguard/prepared_rendition_test.go\":{\"asset\":\"overlay/sdk/internal/commitguard/prepared_rendition_test.go\",\"bytes\":10590,\"sha256\":\"07f0ed75f9cfd628bb59ed59e6e4900080ce199006d976c9b204b2ddfe0c515d\",\"mode\":384,\"gitBlob\":\"afbfb52db5d9115c2ecc76830d76e889b390a3df\",\"nativeMode\":384,\"role\":\"test\",\"action\":\"add\"},\"internal/server/handlers_pinkha_migration_rendition_test.go\":{\"asset\":\"overlay/any/internal/server/handlers_pinkha_migration_rendition_test.go\",\"bytes\":20792,\"sha256\":\"35bd24c5b6713f2d2f9fab2a31bcf62562edc1e05c014be735b3212a4ce08272\",\"mode\":384,\"gitBlob\":\"fc8ff5ba0a4c3274225a9ad4c98668b440239b6c\",\"nativeMode\":384,\"role\":\"test\",\"action\":\"add\"}}")
BEFORE_ASSETS = json.loads("{\".runtime-artifacts/sdk-source/internal/commitguard/guard.go\":{\"asset\":\"before/sdk/internal/commitguard/guard.go\",\"bytes\":10669,\"sha256\":\"7c1599c8af423ed00661f6f0eb02d429f6313fdf50c1770e1b9546140a00a258\",\"mode\":384,\"gitBlob\":\"d446c7a573bc79e588fc53bcfdff22025d3730ba\",\"nativeMode\":384},\"internal/server/routes.go\":{\"asset\":\"before/any/internal/server/routes.go\",\"bytes\":12555,\"sha256\":\"339f7e0ac87b1a49cc0ac351661c0071be228cdff3c8d9d07f396150c1948af2\",\"mode\":384,\"gitBlob\":\"2ccbdb15dcec66326ac644a225a3ecd61314b0ce\",\"nativeMode\":384},\"internal/server/engine_binding.go\":{\"asset\":\"before/any/internal/server/engine_binding.go\",\"bytes\":9246,\"sha256\":\"ae881af5bc244d6814e06b18f2c0e5a03d231479641f0ed29adb31f34e2b777c\",\"mode\":384,\"gitBlob\":\"422f2428e57f9434342f6458435224d79e2bec57\",\"nativeMode\":420}}")
HELPER_PARENTS = json.loads("[\"TestBoundEngineGateRejectsABAAndDrainsOriginalGeneration\",\"TestBoundEngineAdmissionPreservesOriginalOutcomeAfterRetirement\",\"TestBoundEngineHeadersFailBeforeDispatchAndBindingIsExplicit\",\"TestBoundEngineRequestAvoidsAuthMutexAndUsesCapturedCancellation\"]")
QUEUE_PARENTS = json.loads("[\"TestQueueKickDuringLimitedAttemptKeepsRetryDue\",\"TestQueueEnqueueDuringFailureKeepsRetryDue\",\"TestQueueActiveRetryRequestsCoalesce\",\"TestQueueRemovedAttemptCannotSettleReplacement\",\"TestQueueAcknowledgedRetrySurvivesReopen\",\"TestQueueRetryDuringSuccessCompletesOnce\",\"TestQueueBackoffAndManualKick\",\"TestQueueLimited\",\"TestQueueRemoveCancelsRunningJob\",\"TestQueueRunnerNilAfterJobContextEndedKeepsJob\"]")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)+'\n').encode('utf-8')


def closed_relative(name):
    require(isinstance(name, str) and bool(name), 'public relative path string')
    path = PurePosixPath(name)
    require(bool(path.parts) and not path.is_absolute() and
            str(path) == name and '..' not in path.parts and '\\' not in name,
            'closed public extension path')
    return path


def projected_sdk(source_map):
    return {
        'files': {name[len(SDK_PREFIX):]: row for name, row in source_map['files'].items()
                  if name.startswith(SDK_PREFIX)},
        'modes': {name[len(SDK_PREFIX):]: mode for name, mode in source_map['modes'].items()
                  if name.startswith(SDK_PREFIX)}
    }


def validate_map(source_map, count):
    require(set(source_map) == {'files', 'modes'} and
            len(source_map['files']) == len(source_map['modes']) == count and
            set(source_map['files']) == set(source_map['modes']),
            'complete exact source and mode membership')
    for name, row in source_map['files'].items():
        closed_relative(name)
        require(set(row) == {'bytes', 'sha256'} and type(row['bytes']) is int and
                0 <= row['bytes'] <= 32*MIB and isinstance(row['sha256'], str) and
                len(row['sha256']) == 64 and
                all(c in '0123456789abcdef' for c in row['sha256']) and
                type(source_map['modes'][name]) is int and
                0 <= source_map['modes'][name] <= 0o777,
                'bounded exact source identity and original mode')


def apply_actions(source_map, actions, include_tests, inverse=False):
    result = {'files': dict(source_map['files']), 'modes': dict(source_map['modes'])}
    sequence = reversed(actions) if inverse else actions
    for row in sequence:
        if row['kind'] == 'test' and not include_tests:
            continue
        name = row['sourceRelativePath']
        closed_relative(name)
        require(row['kind'] in ('production', 'test') and
                (name.endswith('_test.go') == (row['kind'] == 'test')),
                'explicit production versus test overlay')
        wanted = row['after'] if inverse else row['before']
        if wanted is None:
            require(row['action'] == 'add' and name not in result['files'] and
                    name not in result['modes'], 'addition requires genuine absence')
        else:
            require(result['files'].get(name) == {k: wanted[k] for k in ('bytes', 'sha256')} and
                    result['modes'].get(name) == wanted['nativeMode'],
                    'full ordered source preimage or postimage')
        replacement = row['before'] if inverse else row['after']
        if replacement is None:
            require(inverse and row['action'] == 'add', 'inverse removes only an exact addition')
            del result['files'][name]
            del result['modes'][name]
        else:
            result['files'][name] = {k: replacement[k] for k in ('bytes', 'sha256')}
            result['modes'][name] = replacement['nativeMode']
    return result


def byte_row(value):
    return {key: value[key] for key in ('bytes', 'sha256')}


def admit_composition(admitted, asset_root, pin, identity, result):
    """Return a new source composition, preserving the caller's predecessor."""
    asset_root = Path(asset_root)
    raw = {}
    for name, row in ASSETS.items():
        closed_relative(name)
        value = pin(asset_root/name, row['sha256'], row['bytes'], mode=row['mode'])
        require(identity(value) == byte_row(row), 'whole exact published union asset')
        raw[name] = value

    prior_production = admitted['production']
    prior_candidate = admitted['candidate']
    predecessors = {
        'nativeProduction': prior_production,
        'nativeQualification': prior_candidate,
        'sdkProduction': projected_sdk(prior_production),
        'sdkQualification': projected_sdk(prior_candidate)}
    for key, value in predecessors.items():
        wanted = PREDECESSOR_MAPS[key]
        validate_map(value, wanted['sourceFiles'])
        require(identity(canonical(value)) == byte_row(wanted),
                'exact complete already-admitted native64 and queue predecessor')
    queue = result['queueSourceAdmission']
    require(queue['protocol'] == 'pinkha-native64-accepted-queue-source-admission-v1' and
            queue['completeForwardAndInverse'] is True and queue['fullSDKProjections'] is True and
            queue['sourceFiles'] == 1658 and queue['productionFiles'] == 1648 and
            queue['sdkSourceFiles'] == 758 and queue['sdkProductionFiles'] == 755 and
            queue['effectiveOverlayPaths'] == 32 and queue['queueMethodsSelectedAgain'] == 0,
            'unchanged accepted-queue source admission is a prerequisite')
    retained = queue['retainedComponent']
    require(retained == result['retainedQueueComponent'] and retained['actualPasses'] == 10 and
            retained['reexecutedMethods'] == 0 and retained['originalNegativeExit'] == 1 and
            retained['provisionalStatusesPreserved'] is True and retained['nativeOrCloudAcceptance'] is False,
            'accepted queue10 stays separately attributed without replay')

    composition = json.loads(raw['SOURCE_COMPOSITION.json'])
    adoption = json.loads(raw['ADOPTION_MAP.json'])
    require(composition['schema'] == 'pinkha-native64-queue-rendition16-union-source-v1' and
            composition['status'] == 'PROSPECTIVE_SOURCE_ONLY_NOT_INSTALLED_NOT_FORMATTED_NOT_COMPILED_NOT_RUN' and
            composition['predecessorMaps'] == PREDECESSOR_MAPS and
            len(composition['orderedActions']) == 48 and len(composition['finalOrigins']) == 45 and
            composition['basis'] == adoption['basis'],
            'exact published source-only lineage is preserved')
    expected_actions = []
    for item in composition['changes']['qualification']:
        if item['action'] == 'deduplicate-identical':
            continue
        expected_actions.append({
            'sourceRelativePath': item['path'], 'kind': item['kind'], 'action': item['action'],
            'before': None if item['before'] is None else dict(item['before'], nativeMode=item['beforeMode']),
            'after': dict(item['after'], nativeMode=item['afterMode'])})
    require(expected_actions == ACTIONS and len(ACTIONS) == 15 and
            len({item['sourceRelativePath'] for item in ACTIONS}) == 15 and
            sum(item['kind'] == 'production' for item in ACTIONS) == 11 and
            sum(item['kind'] == 'test' for item in ACTIONS) == 4 and
            sum(item['action'] == 'replace' for item in ACTIONS) == 3 and
            sum(item['action'] == 'add' for item in ACTIONS) == 12,
            'only the fifteen declared C source actions are admitted')
    for item in ACTIONS:
        name = item['sourceRelativePath']
        asset = SOURCE_ASSETS[name]
        require(asset['role'] == item['kind'] and asset['action'] == item['action'] and
                asset['nativeMode'] == item['after']['nativeMode'] and
                identity(raw[asset['asset']]) == byte_row(item['after']),
                'complete source body and target mode for every C action')
        if item['action'] == 'replace':
            old = BEFORE_ASSETS[name]
            require(old['nativeMode'] == item['before']['nativeMode'] and
                    identity(raw[old['asset']]) == byte_row(item['before']),
                    'complete retained beforeimage for each replacement')

    union = {}
    for key, wanted in UNION_MAPS.items():
        value = json.loads(raw[wanted['asset']])
        validate_map(value, wanted['sourceFiles'])
        require(identity(canonical(value)) == byte_row(wanted) and
                composition['maps'][key] == {k: wanted[k] for k in ('gitBlob', 'bytes', 'sha256', 'sourceFiles')},
                'exact complete published union map')
        union[key] = value
    production, candidate = union['nativeProduction'], union['nativeQualification']
    require(apply_actions(prior_production, ACTIONS, False) == production and
            apply_actions(prior_candidate, ACTIONS, True) == candidate and
            apply_actions(production, ACTIONS, False, inverse=True) == prior_production and
            apply_actions(candidate, ACTIONS, True, inverse=True) == prior_candidate and
            projected_sdk(production) == union['sdkProduction'] and
            projected_sdk(candidate) == union['sdkQualification'],
            'complete fifteen-action forward/inverse and both SDK projections')

    overlay = dict(admitted['overlay'])
    require(len(overlay) == 32 and all(name in prior_candidate['files'] and
            identity(value) == prior_candidate['files'][name] for name, value in overlay.items()),
            'all thirty-two inherited native64/queue overlay bodies remain exact')
    helper = raw[HELPER_ASSET]
    require(HELPER_PATH in overlay and overlay[HELPER_PATH] == helper and
            prior_candidate['files'][HELPER_PATH] == identity(helper) and
            candidate['files'][HELPER_PATH] == identity(helper) and
            prior_candidate['modes'][HELPER_PATH] == candidate['modes'][HELPER_PATH] == 0o644 and
            HELPER_PATH not in {item['sourceRelativePath'] for item in ACTIONS},
            'identical existing bound-engine test helper is deduplicated')
    for item in ACTIONS:
        name = item['sourceRelativePath']
        if name in overlay:
            require(item['action'] == 'replace' and identity(overlay[name]) == byte_row(item['before']),
                    'existing overlay replacement has its exact full beforeimage')
        overlay[name] = raw[SOURCE_ASSETS[name]['asset']]
    require(len(overlay) == 45 and all(identity(value) == candidate['files'][name]
            for name, value in overlay.items()), 'all forty-five final source overlay bodies are complete')

    old_selection = json.loads(raw['selection/NATIVE64_METHOD_SELECTION.json'])
    current_source_selection = result['combinedSourceSelection']
    event_key = lambda row: (row['package'], row['test'])
    require(old_selection['counts'] == {'parents': 31, 'children': 33, 'totalEvents': 64} and
            current_source_selection['counts'] == {'parents': 31, 'children': 33, 'events': 64} and
            current_source_selection['sourceOnlyWasNotAnExecution'] is True and
            sorted(old_selection['events'], key=event_key) ==
            sorted(current_source_selection['events'], key=event_key),
            'complete native64 source selection stays unchanged and separately attributed')
    old_parents = {row['test'] for row in old_selection['events'] if row['kind'] == 'parent'}
    require(set(HELPER_PARENTS) <= old_parents, 'four helper methods retain their N24 attribution')
    selection = json.loads(raw['selection/RENDITION16_METHOD_SELECTION.json'])
    require(selection['schema'] == 'pinkha-c-prepared-rendition16-method-selection-v1' and
            selection['status'] == 'SOURCE_ONLY_16_TOP_LEVEL_METHODS_NOT_RUN' and
            selection['topLevelCount'] == 16 and len(selection['groups']) == 4 and
            selection['oldMethodsSelected'] == [] and selection['mandatoryNoSkip'] is True and
            selection['excludedCompiledHelperMethods'] == HELPER_PARENTS,
            'separate four-package C16 source selection, without event-count inference')
    new_parents = []
    for group in selection['groups']:
        name = group['path']
        require(name in SOURCE_ASSETS and SOURCE_ASSETS[name]['role'] == 'test',
                'selected C parents come from one of four exact new test files')
        body = overlay[name]
        require(identity(body) == byte_row(group['source']), 'selected C whole test source identity')
        declared = re.findall(r'^func (Test[A-Za-z0-9_]+)\(t \*testing\.T\)', body.decode('utf-8'), re.MULTILINE)
        require(declared == group['selectedTopLevelMethods'] and len(declared) == 4 and
                group['runRegex'] == '^('+'|'.join(declared)+')$',
                'four exact declared parent names and anchored package filter')
        new_parents.extend(declared)
    require(len(new_parents) == len(set(new_parents)) == 16 and
            not set(new_parents).intersection(old_parents) and
            not set(new_parents).intersection(QUEUE_PARENTS),
            'new C parents are disjoint from native64 and accepted queue10')
    proof = {
        'protocol': PROTOCOL, 'sourceCommit': UNION_SOURCE_COMMIT, 'evidenceCommit': UNION_EVIDENCE_COMMIT,
        'sourceOnlyWasNotAnExecution': True, 'publicAssets': ASSETS,
        'completeUnionDeltaForwardAndInverse': True, 'fullSDKProjections': True,
        'preservedFullLineageProof': ASSETS['SOURCE_COMPOSITION.json'],
        'predecessorMaps': PREDECESSOR_MAPS, 'maps': UNION_MAPS,
        'productionFiles': 1656, 'qualificationFiles': 1670,
        'sdkProductionFiles': 761, 'sdkQualificationFiles': 766,
        'effectiveOverlayPaths': 45, 'newProductionActions': 11, 'newQualificationActions': 15,
        'boundEngineTestHelperDeduplicated': True, 'preservedNative64Parents': 31,
        'preservedNative64Children': 33, 'preservedNative64Events': 64,
        'C16ParentNames': new_parents, 'C16ParentCount': 16,
        'C16ChildEventAcceptanceOwnedBySeparateController': True,
        'queueMethodsRequestedAgain': 0, 'noRuntimeOrCacheRelease': True}
    result['renditionUnionSourceAdmission'] = proof
    manifest = {
        'protocol': PROTOCOL, 'status': 'SOURCE_COMPOSED_REQUIRES_SEPARATE_C16_RUNTIME_ADOPTION',
        'priorNative64QueueManifest': admitted['manifest'], 'publishedRenditionUnion': proof}
    return dict(admitted, production=production, candidate=candidate, overlay=overlay,
                manifest=manifest, renditionSelection=selection)
