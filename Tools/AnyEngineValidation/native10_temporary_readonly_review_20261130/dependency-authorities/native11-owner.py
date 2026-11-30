#!/usr/bin/env python3
"""Complete Native117 with twenty source-qualified retained events and97 new.

All seven actual failures and96 earlier historical unit events remain intact.
The original offline dependency graph still qualifies only four Torahops events.
The separate completed source audit binds sixteen actual anystorage events from
the seventh failed attempt; its interrupted application command stays failed.
Seven remaining unit packages execute90 events through Go-managed temporary
executables and the same OS namespace runner. Two acceptance builds then run
all seven missing fresh phases. Thus20 retained plus97 new cover all117.
The complete effective4954 source and every original physical map stay exact.
No old accepted core40/RPC5/E17 suites or retained external accounts are used.
This successor uses the reviewed child-only private-cache overlay, explicit new
plain-copy origin proof and v2 live-Go unit ownership protocol. The T2 lower is
read-only; all private output stays inside the original build/evidence caps.
Neither old overlay restoration nor cache hit/build fit is inferred. A primary
receipt is provisional until the final terminal/readback/resource gate closes.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
MIB = 1024**2
CACHE_PREPARATION = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
CACHE_SUPPORT = CACHE_PREPARATION/'native11_cache_parent.py'
CACHE_SUPPORT_SHA = 'f326f50f4b561b863d3345d2e1f7b23e47bdd6011278ef7671d38c518c2e86fe'
CACHE_ORIGIN_LIBRARY = CACHE_PREPARATION/'plain_cache_origin_transition.py'
CACHE_ORIGIN_LIBRARY_SHA = 'd708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294'
CACHE_ORIGIN_RECEIPT = CACHE_PREPARATION/'cache-origin-admission.json'
FAILED_LOWER_LIBRARY = CACHE_PREPARATION/'failed_native10_plain_lower.py'
FAILED_LOWER_LIBRARY_SHA = '03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461'
FAILED_LOWER_LIBRARY_GIT = 'b3d816109a8fa756146eab91c021591069416af6'
FAILED_LOWER_RECEIPT = CACHE_PREPARATION/'failed-native10-plain-lower-admission.json'
FAILED_LOWER_MANIFEST = CACHE_PREPARATION/'failed-native10-plain-lower-manifest.json'
CACHE_UNIT_EXEC = CACHE_PREPARATION/'go_unit_exec_cache_native11_v2.py'
CACHE_UNIT_EXEC_SHA = 'a76c626feb344f762c69f869125974839a08412b3c9283e82c2d6e57e62e3293'
CACHE_WRAPPER = CACHE_PREPARATION/'readonly_go_cache_native11.py'
CACHE_WRAPPER_SHA = 'aa6f6ba7990aa09f72db0f26ac8cb623db49bcd7114ab5b39dc1434b517e9309'
CACHE_VIEW = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127/cache-view')
_cache_support = None
HISTORICAL_CUSTODY_ROOT = Path('/mnt/development/projects/evidence/pinkha-e-historical-native-binary-full-custody-preparation-20261128-attempt2')
HISTORICAL_CUSTODY_HELPER = HISTORICAL_CUSTODY_ROOT/'historical_binary_custody.py'
HISTORICAL_CUSTODY_HELPER_SHA = '9c394d8e6dccc074c2bfbf9eff77e5276baf8cdcf8d5277f50db3fc9f7a769a0'
HISTORICAL_CUSTODY_RECEIPT = Path('/mnt/development/projects/evidence/pinkha-e-historical-native-binary-custody-20261128-attempt1/result.json')
HERE = Path('/mnt/development/projects/worktrees/anytype-cutover-final-20261127/Tools/TorahNativeOperations/legacy_cutover/account_run_binding_source_draft_20261127/runtime')
PACKAGE = HERE.parent
SUPPORT = PACKAGE.parent
PARENT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127')
SEVENTH = PARENT/'runtime-attempt7'
SEVENTH_SHA = '9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e'
SEVENTH_CONTROLLER = HISTORICAL_CUSTODY_ROOT/'qualify_final_engine_native_historical_custody.py'
SEVENTH_CONTROLLER_SHA = '8033fbb2f4949a9992a23f4f07748402f50be215e7f179cb239f543e5ed60468'
SEVENTH_AUDIT = Path('/mnt/development/projects/evidence/pinkha-e-native7-closure-audit-20261128-attempt1')
SEVENTH_AUDIT_SHA = '7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c'
SEVENTH_AUDIT_CONTROLLER = Path('/mnt/development/projects/evidence/pinkha-e-native7-recovery-preparation-20261128-attempt1/audit_native7.py')
SEVENTH_AUDIT_CONTROLLER_SHA = '49dbf68c3dac130bad96672feb1e4ba2970577d4cb4c7d51a07d26b7b12599cb'
PRIOR = PARENT/'runtime-attempt1'
PRIOR_SHA = '5f07c99fb5954cf547cbd18d39a5a6c1d60b0e96df18fee450f689626694ca6e'
PRIOR_CONTROLLER_SHA = '0071ae7c4893e47f94444756c54281eae3660d5b2f80c434daf7613fd84d8bd0'
PRIOR_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt1-20261127')
SECONDARY = PARENT/'runtime-attempt2'
SECONDARY_SHA = '35b928428d3031dbd92d66cac74dd52fffc5263f7c2b3d6953d9a5cc55ccca2c'
SECONDARY_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt2-20261127')
SECONDARY_CONTROLLER_SHA = '35e800ffb8971b0e02f92e61bf7a7071c123d71c3bb9793f396f131b46cf6c3d'
ORIGINAL_SOURCE = PARENT/'source-attempt1/source'
ORIGINAL_SOURCE_SHA = 'cdc0b5df1d2b2bd62152c6be2dda16fc61533aabbdf01032babee1046f62797a'
ORIGINAL_SOURCE_RECEIPT_SHA = 'd925b696550ef178b00cd18ab5e295cd98531135783f59904c172016859ab03a'
FIXTURE_MATERIALIZER_SHA = '986105d7ed051d0b4b8e32725aeb27063e48e7b98c5732ab6098745776a77309'
FIXED_TEST = 'heart/pkg/lib/localstore/objectstore/spaceindex/pinkha_native_admission_test.go'
FIXTURE_BEFORE = {'bytes': 6840, 'sha256': '8e291166166fc0c0dbfd2f3c1937984500be63ac9b1486f666d9ed2fbc4b0ebb'}
FIXTURE_AFTER = {'bytes': 6848, 'sha256': '6445606937897c46d27d815ab83495c2556a3ea81d2ed8863de1b7cae757c8d7'}
THIRD = PARENT/'runtime-attempt3'
THIRD_SHA = '01e84caa20da9a290041e0c3785dbea956ad6bcb3540d74b1d9318c1839b90a3'
THIRD_CONTROLLER_SHA = '5f9e12a39c7b8f74a674c6ffcdba33b20e393331fd5bb178009aa3cbbbe17a96'
THIRD_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt3-20261127')
PREVIOUS_SOURCE = PARENT/'source-attempt2/source'
PREVIOUS_SOURCE_SHA = 'b0c224f476339bea28b76bffe9889de38daa8ac7c100d4bfcc8cade9eb753b6c'
PREVIOUS_SOURCE_RECEIPT_SHA = 'aa39281fa7cbcd8625438f7fe46b211d11d04be07a5769ce364ada007f174837'
CLIPBOARD_FIX_MATERIALIZER_SHA = 'ae6663def388c72ebdc0fea321765f4b2de2603323a4e81470f177e1d856fbf8'
CLIPBOARD_TEST = 'heart/core/block/editor/clipboard/pinkha_semantic_clipboard_test.go'
CLIPBOARD_BEFORE = {'bytes': 15380, 'sha256': 'c23402476830ffbd482461a74952eaf9170ce99eaa1cf36272404fb7fe69dc03'}
CLIPBOARD_AFTER = {'bytes': 15815, 'sha256': '1dc1fc6e82f2430258a1648f16d7d47b5017406841b63c7cb04101493fd79559'}
CLIPBOARD_CUT_METHOD = 'TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity'
CLIPBOARD_FAILED_LOG_SHA = '0fff7f24be6819783b92fa822dd2daa1f175649a580cce0ace581f85b4d1ce3a'
CLIPBOARD_NAMESPACE_SHA = 'a0959f17de2c0f764d91c2f75936f612061ea2adf69bdf03281a6fd6ff67d59a'
CLIPBOARD_OLD_IMPORT = b'\t"github.com/anyproto/anytype-heart/core/block/editor/basic"\n'
CLIPBOARD_NEW_IMPORT = b'\t"github.com/anyproto/anytype-heart/core/block/editor/basic"\n\t"github.com/anyproto/anytype-heart/core/block/editor/smartblock"\n'
CLIPBOARD_ANCHOR = b'\t\t\tsb := pinkhaClipboardDocument("source", a, b, c, block("kept", "unrelated"))\n'
CLIPBOARD_INITIALIZATION = b'\t\t\t// AddBlock bypasses the original native Apply normalization. Establish\n\t\t\t// the native model shape before the exact Cut/Undo snapshots.\n\t\t\tinitial := sb.NewState()\n\t\t\tfor _, blockModel := range sb.Blocks() {\n\t\t\t\tinitial.Set(simple.New(proto.Clone(blockModel).(*model.Block)))\n\t\t\t}\n\t\t\trequire.NoError(t, sb.Apply(initial, smartblock.NoHistory, smartblock.NoEvent))\n'
FOURTH = PARENT/'runtime-attempt4'
FOURTH_SHA = '1ffea46b38c217fbc4f8fc88e99bd293282202803ea69ec067c3ab0b5635da44'
FOURTH_CONTROLLER_SHA = '8fd22f2b95d349c57185c5449cc35aed7f176156241d8f7821735ed29a9afcb1'
FOURTH_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt4-20261127')
CLIPBOARD_SOURCE = PARENT/'source-attempt3/source'
CLIPBOARD_SOURCE_SHA = 'e970b955ba2427b43a52e844f369ee88ad259ed9f47df3bee3e1042b9045dabb'
CLIPBOARD_SOURCE_RECEIPT_SHA = '03fd47fe6790c1fe75c6c2022d4fd546667798c35c9e8d9ad44b1f6db89c7fe0'
JSON_FIX_MATERIALIZER_SHA = '1cc0d34d7073d8c88d31505567bcd9fd37e192671508ee5bd1cc404dde6e584f'
JSON_FIX_BEFORE = {'bytes': 6848, 'sha256': '6445606937897c46d27d815ab83495c2556a3ea81d2ed8863de1b7cae757c8d7'}
JSON_FIX_AFTER = {'bytes': 6961, 'sha256': '04d5534783e4c9a23b014ca41d81067933983c70a2725d7ca5237ef00aeaebde'}
JSON_FIX_BEFORE_BODY = b'\tfor n := 0; n <= contract.MaxObjects; n++ {\n\t\trequire.NoError(t, c.Insert(tx.Context(), anyenc.MustParse([]byte(fmt.Sprintf(`{"id":"%05d","v":"retained"}`, n)))))\n\t}'
JSON_FIX_AFTER_BODY = b'\tdefer func() {\n\t\tif err := tx.Rollback(); err != nil {\n\t\t\tt.Errorf("release fixture transaction: %v", err)\n\t\t}\n\t}()\n\tfor n := 0; n <= contract.MaxObjects; n++ {\n\t\trequire.NoError(t, c.Insert(tx.Context(), anyenc.MustParseJson(fmt.Sprintf(`{"id":"%05d","v":"retained"}`, n))))\n\t}'
BOUND_METHOD = 'TestPinkhaCollectionBoundNeverSucceedsWithPrefix'
FOURTH_UNIT_EVIDENCE = {'commands/unit-clipboard-cut-undo/original.log': {'bytes': 10037, 'sha256': '2073a16aa15a36be569ce41c2b0a03d9932c6eaeadf1af3dd1bc1df097be6707'}, 'commands/unit-clipboard-cut-undo/result.json': {'bytes': 1150, 'sha256': '3bd9f579ff5af1cdb2ec4503b432394f373944972a1c37b50f647865b8a20d32'}, 'commands/unit-clipboard-cut-undo/started.json': {'bytes': 815, 'sha256': '475483515e1f653874e1a97f1a896e256c1f9b57f287023cda0d152d5d00a3d0'}, 'commands/unit-core/original.log': {'bytes': 29206, 'sha256': '179b5119685e7fc1be56d38c517ac8898e6be743065302c6984afcfc9c9f8b58'}, 'commands/unit-core/result.json': {'bytes': 1531, 'sha256': '2e451c2a7b991de79cd4828d67d379180f50811b8952507463d4ba39cdd2903d'}, 'commands/unit-core/started.json': {'bytes': 1195, 'sha256': 'd07ac4c1e1fbe5815ea66706f7a4c4d433b1c1e58810b20a37a4695c698ce077'}, 'commands/unit-indexer/original.log': {'bytes': 14198, 'sha256': '10fbf49bca663d31ded3082f3f69c37266fddbcf9b47171a7ac72355abc20e02'}, 'commands/unit-indexer/result.json': {'bytes': 1263, 'sha256': '8f4b6dd25ea437acea0939965d55e7d71907d079dbfa1a25afce1e5a5279c694'}, 'commands/unit-indexer/started.json': {'bytes': 928, 'sha256': '9a5bfc338fdac1c96ef4390e8d7c5afbc185c97fcad3a815b490712619ce1fac'}, 'commands/unit-service/original.log': {'bytes': 2260, 'sha256': 'c036b2c3676be64d9d3b18001921b8c71349e7c045b120cfdfbf1830ff51b60c'}, 'commands/unit-service/result.json': {'bytes': 1196, 'sha256': '9943bf31937af1aee36768ad0ac4c0bf2b34c9b73d51344cf4389674acd3e48a'}, 'commands/unit-service/started.json': {'bytes': 860, 'sha256': 'a27abdfdee9e6d6a158db54c4ed21ef070cd8c0d41fa0fd06971aaf46857fa00'}, 'commands/unit-spaceindex/original.log': {'bytes': 26748, 'sha256': 'd840c23cb05838320abfedd5362ef5abb8b7e168c355db6d58bff95faa20a842'}, 'commands/unit-spaceindex/result.json': {'bytes': 1281, 'sha256': 'b235325c076bad751e7985019058deb0387bb76be980997bc7cf9a6f70779410'}, 'commands/unit-spaceindex/started.json': {'bytes': 947, 'sha256': '6dbe60ef5509ae05ab707756c5819682134040636af071c14e42af4cc202cdc6'}, 'private/namespaces/unit-clipboard-cut-undo-namespace.json': {'bytes': 131, 'sha256': 'bcf4efc6dbe1d4429caac40a684258c0f53b94b8c59846117e49d5bd1448ac7d'}, 'private/namespaces/unit-core-namespace.json': {'bytes': 131, 'sha256': '7240d8099dafe227289494dd083cf33fde8770dbc0dddd9cc49184b9c8f2c7f4'}, 'private/namespaces/unit-indexer-namespace.json': {'bytes': 131, 'sha256': '78fa4da7c209a486b558a85455a222b2084c3e405c2e1cb961e17fbfa5e2240d'}, 'private/namespaces/unit-service-namespace.json': {'bytes': 131, 'sha256': '1e034444dbc74d8c170247f4917cb9f9e1a269dc2950f59d6e7ad02d2374119a'}, 'private/namespaces/unit-spaceindex-namespace.json': {'bytes': 131, 'sha256': '9f80533784cf2be0da0433fb7fd13421f39198c79b88dba784171d539ebf9462'}}
GO_OVERLAY_PRIMARY = {'src/cmd/go/internal/fsys/fsys.go': 'fb2a4ad0fcb9a4be756001a2123eae5273c7fdc7190f7544e8bb560f1c7eb458', 'src/cmd/go/internal/work/build.go': '42ee70dc662499a36dc527b7590ae4df2e55bdc43c3a6ecea6cf06f3e838a353'}
DEPENDENCY = Path('/mnt/development/projects/evidence/pinkha-e-mock-dependency-20261127')
MODULE_INSTALLER_SHA = 'cf1824ea35336ffeb2370e29356420ad6e94938fa268da9442a056c732b9663e'
MODULE_MANIFEST_SHA = '3d4298ef83a20de6ed363c741d92d0698079869e33abd0904a8d14784251b873'
MODULE_RECEIPT_SHA = '2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20'
MODULE_ROOT = Path('/root/go/pkg/mod/go.uber.org/mock@v0.6.0')
INITIAL_PACKAGES = ('anystorage', 'application', 'clipboard', 'core')
REUSED_PACKAGES = INITIAL_PACKAGES+('indexer', 'service')
REUSED_FILES = {
    'anystorage': {'bytes': 70629904, 'sha256': '772f37c2b6089e79382d499aea6ce1d81575f122b3882e28050933ec0f59e9f0'},
    'application': {'bytes': 166262808, 'sha256': '6aa0c8dcda7f2266824de9c7050a85f462c7da7e76cc1c6f7071445cb8e67c83'},
    'clipboard': {'bytes': 110639904, 'sha256': '1fb1d7fafe283d109516bfa14599685a243e58d38640fabdc183103d1dce7fb3'},
    'core': {'bytes': 168863528, 'sha256': 'c268fc855dbd64bc238bfb272b6a01d50cf2bdc252114712ae376e1e7096fb7c'},
    'indexer': {'bytes': 114919040, 'sha256': '17fe7535f8b0acc2fb03c4958f24d31373560b38fa496e598cd1b4c46f7b770c'},
    'service': {'bytes': 168516936, 'sha256': 'b92eb4468b8d6f50317d18ea0e6d6b188d70f18b9306e55f33419b4dc3f83e6e'},
}
RETAINED = Path('/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127')
RUN = RETAINED/'retained/current8ac'
GO = Path('/mnt/development/toolchains/go1.27.4/go/bin/go')
GOROOT = GO.parent.parent
GO_SHA = '59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005'
GO_TOOLS = {
    'compile': '4070e0e743ba23672219a3687a1f9bfb489fa5c95bfb6584b4f33932339f92ef',
    'link': 'c119b682a4c1ba107279fe3ec0f0317518e5d21900f1f75941528b65b8d47590',
}
HISTORICAL_CACHE = Path('/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache')
CACHE = Path('/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127')
CACHE_IDENTITY = (2064, 168240, 16832, 0, 0)
CACHE_ORIGIN = {
    "schema": "pinkha-e-explicit-shared-go-cache-origin-v1",
    "path": "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127",
    "physicalOwner": [
        2064,
        168240,
        16832,
        0,
        0
    ],
    "previousConfiguredPath": "/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache",
    "priorMetadataCachePath": "/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache",
    "previousPathAbsenceObservation": {
        "gitBlob": "15ab179afda32ee058c3d73475555522dc2a6396",
        "bytes": 21504,
        "sha256": "f1f910b691ad15fd844fa8b76962aa3c9f1d87c8e5af121d33e61c7cac5bae58"
    },
    "previousCachePathCreatedByThisController": False,
    "oldCacheRelocationClaim": False,
    "sharedMutableCache": True,
    "freshAllocationBaselineRequired": True,
    "wholeCacheContentQualification": False,
    "cacheHitAssumed": False
}
FIXTURE = Path('/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-host/shared-fixture-attempt1/swift-build/out/Products/Debug-linux-aarch64/CutoverSharedFixture')
FIXTURE_SHA = '6d7003d580ef253c5666b14c4bef9b9e712cafa9349ba9830ed1e5faa9b0d2a7'
MATERIALIZER_SHA = 'fbf306c5c741e86ff5e7fe239842701c56fe683a504d5bc618abf491f5354bb4'
INVENTORY_SHA = '2fd27694a9ee9de00b5b93f466ecee3f1bfacb3d04b2345eb1a2179aa9551a96'
CLIPBOARD_MANIFEST_SHA = '25618f268de358ceb6cf2e81a1440ae2d38b1a798c5167f27d57ce22806e60a2'
CLIPBOARD_INVENTORY_SHA = '614748054aa96a574d3850c702704c5e8bbf7946d10a03d611ab18df731ab0b7'
PREDECESSORS = {
    'qualify_fullspace_native_retained.py': '74ef5d6efdb01d765f1ce2ac01985502d08dab639117e36d9138f5cb3d52e646',
    'qualify_fullspace_swift_retained.py': '7dbc6dd7f035c2f48af4cc5b1bd6dc49c47a7a5ba396f9702c29005effb65f64',
    'qualify_native_account_run.py': 'addb2d8936e276493ec0dd304d7936fe89eb72d74be27453137d35a1954cb6d4',
}
BASE_RECEIPT_SHA = '9a12c8456fb6ce12cb1f0075eed33dd96c58753d0d51eb8e057a4a58c7e02e41'
BASE_MANIFEST_SHA = '173d77cd01e36c6d6cfff5127544eafe5adc57fb18b470203188508bb9eec094'
HANDWRITTEN_SHA = '42518ac5abf7f2fd53667abe95cc7a385c0ce1a78c3e9900dd3769dd5badda8e'
PRODUCT_MANIFEST_SHA = '64d4ee40a748065175dd723f9b262dfab052795205c8c42ebb1357b097b04dff'
OWNED_SHA = 'f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56'
LIFECYCLE = RETAINED/'swift-lifecycle-controls1/result.json'
LIFECYCLE_SHA = '040ffa3fcf93094369e24928732aeba9eb10fdb673db76ab7540a887748aa27d'
OFFLINE = RUN/'rpc-core-attempt5/private/crash/offline-exec.py'
OFFLINE_SHA = 'cc8e57648682fddfe497eda2b5c21147558c84ac6a707d4869df057fe23260b8'
OFFLINE_PROOF = RUN/'rpc-core-attempt5/receipt.json'
OFFLINE_PROOF_SHA = '73478d7b445484746b2504cd0e0136735a3893143e83230ced242394fdbc7bfb'
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
BUILD_CAP, EVIDENCE_CAP, CACHE_GROWTH_CAP = 800*MIB, 128*MIB, 64*MIB
MEMORY_ADMISSION = 3*1024**3
TAGS = 'pinkha_loaded_account_witness,pinkha_cutover_acceptance,pinkha_torah_index_acceptance,pinkha_native_run_acceptance'
UNIT_METHODS = {'anystorage': ('./space/spacecore/storage/anystorage', ['TestPinkhaNativeRootPreservesSignedAndUnsignedDerivedIdentity', 'TestPinkhaNativeRootRefusesRehashedForgeryAndNoncanonicalDerivedWrapper']), 'application': ('./core/application', ['TestPinkhaAccountRunRotatesSameAppAndRejectsOldBinding', 'TestPinkhaAccountRunPendingRetirementCannotRepublish', 'TestPinkhaAccountRunSupersessionAndClosePreserveOnlyNewestPending', 'TestPinkhaAccountRunFailedActivationStaysRetiredUntilExplicitSuccess', 'TestPinkhaAccountSelectionCaptureClaimsOnlyItsOriginalInvocation', 'TestPinkhaAccountSelectionLateFailureRetiresOnlyItsOwnActivation', 'TestPinkhaAccountRunAdmittedLeaseDrainsBeforeReplacement', 'TestPinkhaAccountRunRejectsMalformedCancelledAndUnpublishedBindings', 'TestPinkhaAppLeaseExcludesStopAndReleasesOnce', 'TestPinkhaAppLeaseRejectsCancelledContextWithoutLock', 'TestService_AccountSelect', 'TestService_AccountStop', 'TestService_AccountStopRemoveData', 'TestStartFailure']), 'clipboard': ('./core/block/editor/clipboard', ['TestPinkhaClipboard_TransportModelsDetachReservedMarks', 'TestPinkhaClipboard_CopyDetachesFullPartialAndMultipleRanges', 'TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity', 'TestPinkhaClipboard_PasteAnyStripsSuppliedAnchorsWithoutChangingSource', 'TestPinkhaClipboard_PasteMalformedTextAndMarksUsesOriginalSanitizer', 'TestPinkhaClipboard_PasteHTMLStripsReservedHrefKeepsOrdinaryLink', 'TestPinkhaClipboard_CodeHTMLRoundTripPreservesLiteralText']), 'core': ('./core', ['TestPinkhaTorahSpaceIndexWireRequestRefusesInvalidAndVersionedInput', 'TestPinkhaTorahSpaceIndexWireRoundTripAndIncompleteProjection', 'TestPinkhaTorahSpaceIndexWireRejectsUncorrelatedOrContradictorySnapshot', 'TestPinkhaTorahSpaceIndexWireWithholdsAllSnapshotAfterJoinedAuthorityError', 'TestPinkhaNativeRequestIdentityBindsScopeOperationAndExactBytes', 'TestPinkhaNativeRunWireRefusesBeforeOriginalInvocation', 'TestPinkhaNativeRunWireErrorNeverPublishesNativePrivateText']), 'indexer': ('./core/indexer', ['TestPinkhaIndexerEveryTransactionFailureSettlesAcceptedTasks', 'TestPinkhaIndexerPerTaskFailureDoesNotPoisonCommittedNeighbor', 'TestPinkhaIndexerCanceledCallerCannotBlockTransactionWorker']), 'service': ('./clientlibrary/service', ['TestPinkhaTorahSpaceIndexGeneratedByteBoundary', 'TestPinkhaNativeRunOriginalGeneratedByteBoundaryRefusesBeforeInvoke']), 'spaceindex': ('./pkg/lib/localstore/objectstore/spaceindex', ['TestPinkhaNativeMetadataHeadsAndAdmissionShareTheOriginalTransaction', 'TestPinkhaTerminalAdmissionRequiresOriginalTombstoneAndPreservesDeletionAudit', 'TestPinkhaCollectionBoundNeverSucceedsWithPrefix']), 'spaceloader': ('./space/internal/components/spaceloader', ['TestPinkhaReadinessLoadedFenceDoesNotStartOrWait', 'TestPinkhaReadinessLoadedFenceBusyAndRetirement', 'TestPinkhaReadinessCloseDuringNativeLoading']), 'torahops': ('./core/block/editor/torahops', ['TestCutoverNativeCommittedBeginRetainsReceiptAfterIndexFailure', 'TestCutoverNativeCommittedImportRetainsReceiptAfterIndexFailure', 'TestCutoverNativeCommittedAssociationRetainsReceiptAfterIndexFailure', 'TestNativeReadinessCurrentACLWithholdsCallbackAfterRealRevocation'])}
SUBTESTS = {'TestPinkhaIndexerEveryTransactionFailureSettlesAcceptedTasks': ['space-begin', 'common-begin', 'bind', 'space-commit', 'common-commit', 'fulltext-queue'], 'TestPinkhaTorahSpaceIndexWireRequestRefusesInvalidAndVersionedInput': ['protocol', 'schema', 'space', 'key', 'oversize', 'nil'], 'TestPinkhaTorahSpaceIndexWireRejectsUncorrelatedOrContradictorySnapshot': ['foreign-space', 'foreign-key', 'contract', 'schema', 'readiness-version', 'generation-case', 'generation-grammar', 'negative-count', 'count-overflow', 'indexed-overflow', 'eligible-overflow', 'unknown-state', 'incomplete-hidden', 'unknown-reason', 'duplicate-reason', 'missing-reason'], 'TestPinkhaAccountRunPendingRetirementCannotRepublish': ['cancellable-start', 'legacy-uncancellable-start'], 'TestService_AccountSelect': ['account_select_finish_with_error'], 'TestService_AccountStop': ['nothing_running_and_nothing_starting:_the_account_is_not_running', 'stop_before_the_start_is_cancellable_is_not_dropped', 'stop_during_the_start_returns_at_once,_and_the_start_unwinds_on_its_own', 'a_stop_the_start_hears_too_late:_the_start_closes_the_app_it_published', 'a_start_that_finished_cleanly_keeps_its_app_and_its_context', 'a_newer_start_supersedes_the_one_in_flight,_and_only_the_newest_can_be_stopped', 'process_shutdown_cancels_a_start_in_flight_instead_of_waiting_for_it'], 'TestService_AccountStopRemoveData': ['a_plain_stop_of_a_start_in_flight_still_succeeds_without_the_lock', 'a_removal_request_on_a_cancelled_start_reports_that_it_did_not_happen'], 'TestStartFailure': ['space_not_exists_is_joined_with_the_account-not-found_sentinel', 'a_start_that_returns_after_its_context_was_cancelled_is_a_cancel,_whatever_the_component_reported', 'other_errors_pass_through_unchanged'], 'TestPinkhaClipboard_CopyDetachesFullPartialAndMultipleRanges': ['full', 'partial', 'multiple'], 'TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity': ['full', 'partial', 'multiple'], 'TestPinkhaClipboard_PasteAnyStripsSuppliedAnchorsWithoutChangingSource': ['same-object', 'different-object']}
NATIVE_RUN_METHODS = {'prepare': 'TestPinkhaNativeRunActualQueuedWriteActivationAndDrain', 'cold': 'TestPinkhaNativeRunActualColdProcessRejectsPreviousBindings', 'byte-copy': 'TestPinkhaNativeRunActualGeneratedBytesColdCopy'}
FULLSPACE_NATIVE_METHODS = {'prepare': 'TestPinkhaTorahSpaceIndexActualNativeTransitions', 'cold': 'TestPinkhaTorahSpaceIndexActualColdProcess', 'read-wire': 'TestPinkhaTorahSpaceIndexActualGeneratedRPCAndByteColdSnapshot', 'failed-index-wire': 'TestPinkhaTorahCutoverGeneratedRPCAndByteRetainIndexFailure'}
KV_PACKAGE = DEPENDENCY/'empty-kv-prepared1'
UPSERT_PACKAGE = DEPENDENCY/'empty-kv-upsert-prepared1'
UPSERT_MANIFEST_SHA = '1a25b34df033faaa296fdf5a19115110cfd16e1ba58c5575af2b6990a79b4bf1'
UPSERT_TEST = 'heart/space/spacecore/storage/anystorage/pinkha_empty_default_keyvalue_test.go'
UPSERT_FIXED = {'bytes': 9463, 'sha256': 'a7559d202550d74b535cb6eeb64677fa2be9344cd7f6b2e97017b5b6cf49359a'}
SIXTH = PARENT/'runtime-attempt6'
SIXTH_SHA = '39c5653c0594ca57c2621679e7e0d5fc6aa4924c56cb20d177fe88476fbe809f'
SIXTH_CONTROLLER = DEPENDENCY/'empty-kv-owned-controls1/qualify_final_engine_native_empty_kv_owned.py'
SIXTH_CONTROLLER_SHA = 'e55d7b1b62d02d3448db001739c40c36a799967d581076478849b3cd37f94e36'
FIFTH = PARENT/'runtime-attempt5'
FIFTH_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt5-20261127')
FIFTH_SHA = 'b64e92a63c861ca671ad901b58dd6259062a9057611c5964d66558c53afe6d4d'
FIFTH_CONTROLLER_SHA = 'b2c0e5232fc5c93e43230e6e6b00021f7155b0438bdfbe85d91964d3101f39e2'
FIFTH_SPACEINDEX_BINARY = {'bytes': 93915544, 'sha256': 'e8214ee57beeb6a2d77ebc3353d8d47b4d673ddba6c346ebdb62461cf5aa62e5'}
JSON_SOURCE_SHA = '0f7285da4ccba81c4e04bbb135374b82e24c516b051e4e4799fa0f2451d8ce4a'
JSON_SOURCE_RECEIPT_SHA = 'e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a'
KV_MANIFEST_SHA = 'b6f922c4d9bb3e0a13353368e034161a10de89343dabbb7a9b096e53333c523d'
KV_FORMAT_SHA = '9627f461d6e0ed9748b4eecf8cc74965272fd918f5ecbf1be0d193d29bccc06a'
KV_DIAGNOSTIC_SHA = '090e38e70d5cec6980392b5b53959978812b03aedb83561539b5224b798ce362'
UNIT_EXEC_SHA = '26c01fa58f7a208e1158a03dcc24e998306abb13b32f9ce2a863169792749f9f'
KV_FILES = {'heart/core/indexer/reindex.go': {'after': {'bytes': 36485, 'sha256': '8279d72fe111fa7489248fc984c6d7e3449f8a6095db5ac6e824eb3daf6152c6'}, 'before': {'bytes': 36861, 'sha256': '58c9fc2bf49d589a3b41673eb5527f3e3da06fe644668fafcc15abae0c5da13f'}}, 'heart/pkg/lib/pinkha/torahindexcontract/snapshot.go': {'after': {'bytes': 10580, 'sha256': '154f74e9e01e834ace0fafcd9b71dee9464b1a58d8e187440ed0966e5edc6bae'}, 'before': {'bytes': 9391, 'sha256': 'd40217191c78c22ba31630d63ba91237893393e251d13f4d044e337b4c27dfe1'}}, 'heart/space/spacecore/storage/anystorage/pinkha_empty_default_keyvalue.go': {'after': {'bytes': 5674, 'sha256': 'c57f32001d628e7bcb8146ad8448fc3a5ee0aa424d0fd654e55224ce571afea0'}, 'before': None}, 'heart/space/spacecore/storage/anystorage/pinkha_empty_default_keyvalue_test.go': {'after': {'bytes': 9466, 'sha256': '93490b75dd322c63fcd260537c857eb677b988710698dcf42af8b35e7b273542'}, 'before': None}, 'heart/space/spacecore/storage/anystorage/pinkha_heads_snapshot.go': {'after': {'bytes': 7597, 'sha256': 'eda04b55ed41eef9114512ffb5c547ae5cf5b433ba39a7fc9a6a4876e6535418'}, 'before': {'bytes': 7326, 'sha256': '7efb72a9e617a963939ec48e4f550158fc1b25b7d7f317835901755b214931f0'}}}
KV_METHODS = ['TestPinkhaEmptyDefaultKeyValueWitnessBindsReadinessAndReindex', 'TestPinkhaEmptyDefaultKeyValueRejectsUnprovenProtocol', 'TestPinkhaEmptyDefaultKeyValueDoesNotExcludeOtherMissingRoots', 'TestPinkhaEmptyDefaultKeyValueUnavailableNeverReturnsSnapshot']
KV_SUBTESTS = {'TestPinkhaEmptyDefaultKeyValueRejectsUnprovenProtocol': ['missing-collection', 'nonempty', 'wrong-hash', 'extra-head-field', 'root-present', 'missing-root-collection'], 'TestPinkhaEmptyDefaultKeyValueDoesNotExcludeOtherMissingRoots': ['arbitrary-id', 'foreign-space-default-id'], 'TestPinkhaEmptyDefaultKeyValueUnavailableNeverReturnsSnapshot': ['cancelled', 'closed-database']}
IMPACT_CHAINS = {'anystorage': [], 'indexer': [], 'application': [('heart/core/application/app_start.go', 'github.com/anyproto/anytype-heart/core/anytype'), ('heart/core/anytype/bootstrap.go', 'github.com/anyproto/anytype-heart/core/indexer')], 'clipboard': [('heart/core/block/editor/clipboard/clipboard.go', 'github.com/anyproto/anytype-heart/core/block/editor/smartblock'), ('heart/core/block/editor/smartblock/pinkha_native_index.go', 'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract')], 'core': [('heart/core/pinkha_torah_space_index_rpc.go', 'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract')], 'service': [('heart/clientlibrary/service/lib.go', 'github.com/anyproto/anytype-heart/core'), ('heart/core/pinkha_torah_space_index_rpc.go', 'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract')], 'spaceindex': [('heart/pkg/lib/localstore/objectstore/spaceindex/pinkha_torah_snapshot.go', 'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract')], 'spaceloader': [('heart/space/internal/components/spaceloader/pinkha_loaded.go', 'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract')]}
GO_EXEC_PRIMARY = {'src/cmd/go/internal/test/test.go': 'ce0bfdd1686ff4d58fd013848066a27b509d76ada665712fbb2746d101537172', 'src/cmd/go/internal/work/exec.go': '2fb323edc6a7643afd74aa757b01e528f6da4857de5984e8e1e66c461b29b534'}
SUBTESTS.update(KV_SUBTESTS)

_journal = 0


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def physical(path, directory=False):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink(),
            'fixed physical input required: '+str(path))
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode),
            'unexpected input kind: '+str(path))
    return info


def current_cache_owner():
    info = physical(CACHE, True)
    identity = (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
    require(identity == CACHE_IDENTITY, 'exact independently selected physical T2 cache owner')
    return list(identity)


def row(path):
    before = physical(path)
    descriptor = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
    try:
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        require(os.fstat(descriptor) == before == path.lstat(), 'input changed while hashing: '+str(path))
    finally:
        os.close(descriptor)
    return {'bytes': before.st_size, 'sha256': digest}


def read_json(path, maximum=16*MIB):
    before = row(path)
    require(before['bytes'] <= maximum, 'bounded JSON input')
    descriptor = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
    try:
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            raw = stream.read(maximum+1)
    finally:
        os.close(descriptor)
    require(len(raw) == before['bytes'] and hashlib.sha256(raw).hexdigest() == before['sha256'],
            'JSON input changed')
    return json.loads(raw)


def save(path, value):
    global _journal
    _journal += 1
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    require(len(raw) < 16*MIB, 'bounded qualification receipt')
    temporary = path.with_name(path.name+'.owned-next-'+str(os.getpid())+'-'+str(_journal))
    with temporary.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)
    descriptor = os.open(path.parent, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def allocated(folder, transient=False, maximum_entries=200000):
    require(_cache_support is not None, 'source-pinned bounded allocation helper loaded')
    return _cache_support.allocated(folder, transient, maximum_entries)


def memory_available():
    with Path('/proc/meminfo').open('rb') as stream:
        raw = stream.read(16385)
    require(len(raw) <= 16384, 'bounded kernel memory observation')
    values = re.findall(rb'^MemAvailable:[ \t]+([0-9]+)[ \t]+kB$', raw, re.M)
    require(len(values) == 1, 'one actual MemAvailable kernel value')
    return int(values[0])*1024


def source_inventory(source):
    physical(source, True)
    result = {}
    require(_cache_support is not None, 'bounded original source census helper')
    for path, info in _cache_support.regular_files(source, 4952, 200000):
        result[path.relative_to(source).as_posix()] = row(path)
        require(len(result) <= 4952, 'unadmitted additional native source')
    require(len(result) == 4952, 'complete exact native source required')
    return result


def module_inventory():
    physical(MODULE_ROOT, True)
    result = {}
    require(_cache_support is not None, 'bounded original module census helper')
    for path, info in _cache_support.regular_files(MODULE_ROOT, 181, 200000):
        require(info.st_nlink == 1, 'admitted public module files remain independent')
        result[path.relative_to(MODULE_ROOT).as_posix()] = dict(row(path),
            mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid, mtimeNS=info.st_mtime_ns)
        require(path.lstat() == info and len(result) <= 181, 'stable closed public module inventory')
    require(len(result) == 181 and sum(value['bytes'] for value in result.values()) == 439735,
            'exact single acquired public module only')
    return result


def normal_commands(commands):
    return all(command['exitCode'] == 0 and command['processGroupAbsent'] is True and
               command['forcedCleanup'] is False and command['cleanupErrors'] == [] and
               command['signals'] == [] and command['stopReason'] is None for command in commands)


def test_events(path, methods):
    expected = list(methods)
    for method in methods:
        expected.extend(method+'/'+name for name in SUBTESTS.get(method, []))
    events = []
    for line in path.read_text().splitlines():
        if line.strip():
            events.append(json.loads(line))
    actual = {}
    for action in ['run', 'pass']:
        actual[action] = sorted(event['Test'] for event in events if event.get('Action') == action and event.get('Test'))
        require(actual[action] == sorted(expected), 'exact selected test '+action+' event set')
    require(not any(event.get('Action') in ['skip', 'fail'] for event in events), 'skipped or failed test cannot qualify')
    require(sum(event.get('Action') == 'pass' and not event.get('Test') for event in events) == 1,
            'one complete successful native test package required')
    return {'topLevelMethods': methods, 'events': actual, 'skips': 0, 'failures': 0}


def ready_result(value, state_name='ready-local-snapshot'):
    require(value['contract'] == 'pinkha-heart-torah-space-index-v1' and value['version'] == 1,
            'exact native readiness contract')
    require(value['complete'] is True and not value.get('reasons'), 'complete current local index required')
    require(value['readiness']['version'] == 1 and value['readiness']['state'] == state_name,
            'explicit current-local readiness state')
    require(re.fullmatch('[0-9a-f]{64}', value['readiness']['generation']) is not None,
            'canonical native generation')
    require(0 < value['eligibleDocumentCount'] <= value['indexedObjectCount'] ==
            value['authoritativeObjectCount'] <= 10000, 'complete authoritative native object counts')
    require(value['spaceId'] and value['canonicalKey'], 'exact native request binding')


def public_bytes(path, maximum=16*MIB):
    identity = row(path)
    require(identity['bytes'] <= maximum, 'bounded exact public input')
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
    try:
        chunks, count = [], 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            count += len(chunk)
            require(count <= maximum, 'bounded exact public input')
            chunks.append(chunk)
        raw = b''.join(chunks)
    finally:
        os.close(fd)
    require({'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()} == identity and row(path) == identity,
            'exact public input stable while reading')
    return raw


def unaffected_torahops_graph(path, effective_source):
    raw = public_bytes(path)
    decoder = json.JSONDecoder()
    text = raw.decode('utf-8')
    offset, packages = 0, {}
    while offset < len(text):
        while offset < len(text) and text[offset].isspace():
            offset += 1
        if offset == len(text):
            break
        package, offset = decoder.raw_decode(text, offset)
        require(isinstance(package, dict) and package.get('ImportPath') and
                not package.get('Error') and not package.get('DepsErrors') and not package.get('Incomplete'),
                'complete actual offline Go package metadata')
        name = package['ImportPath']
        require(name not in packages and len(packages) < 3000, 'bounded unique Go dependency graph')
        packages[name] = package
    target = 'github.com/anyproto/anytype-heart/core/block/editor/torahops'
    require(target in packages and target+'.test' in packages and
            target+' ['+target+'.test]' in packages, 'original package, actual test variant and test executable graph')
    main = packages[target+'.test']
    dependencies = main.get('Deps')
    require(isinstance(dependencies, list) and len(dependencies) == len(set(dependencies)) and
            target+' ['+target+'.test]' in dependencies, 'complete selected test executable dependencies')
    required = set(dependencies)|{target+'.test'}
    require(required <= set(packages), 'every transitive test dependency has actual metadata')
    changed = {'github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage',
               'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract',
               'github.com/anyproto/anytype-heart/core/indexer'}
    normalized = {name.split(' [', 1)[0] for name in required}
    require(not normalized & changed, 'torahops production/test dependency intersects changed producer; new plan required')
    members = {}
    for name in sorted(required):
        package = packages[name]
        directory = Path(package.get('Dir', ''))
        normalized_name = name.split(' [', 1)[0]
        if normalized_name.startswith('github.com/anyproto/anytype-heart/') and not name.endswith('.test'):
            require(directory.is_relative_to(PREVIOUS_SOURCE/'heart'), 'Heart dependency must use the exact source2 workspace')
        if not directory.is_absolute() or not directory.is_relative_to(PREVIOUS_SOURCE) or name.endswith('.test'):
            continue
        for field in ['GoFiles', 'CgoFiles', 'CFiles', 'CXXFiles', 'MFiles', 'HFiles', 'FFiles', 'SFiles', 'SwigFiles', 'SwigCXXFiles', 'SysoFiles', 'EmbedFiles']:
            for filename in package.get(field, []):
                source_file = Path(filename)
                if not source_file.is_absolute():
                    source_file = directory/source_file
                require(source_file.is_relative_to(PREVIOUS_SOURCE), 'workspace dependency stays in the exact source2 map')
                relative = source_file.relative_to(PREVIOUS_SOURCE).as_posix()
                require(relative in effective_source and relative not in KV_FILES and
                        relative not in [CLIPBOARD_TEST, FIXED_TEST], 'retained executable has no overlaid input')
                members[relative] = effective_source[relative]
    require(any(name.startswith('heart/core/block/editor/torahops/') and name.endswith('_test.go') for name in members),
            'actual test/helper input membership observed')
    return {'metadataFile': row(path), 'target': target, 'testExecutable': target+'.test',
            'packageCount': len(packages), 'testDependencyCount': len(required),
            'changedProductionPackages': sorted(changed), 'observedChangedProductionPackages': [],
            'workspaceInputMembers': members, 'workspaceInputCount': len(members),
            'source2AndEffectiveSourceInputsIdentical': True,
            'allSelectedProductionAndTestDependenciesObserved': True,
            'originalBinaryAndFourEventsRetainedOnlyAfterThisProof': True}



def main():
    global _cache_support
    if sys.flags.optimize:
        raise RuntimeError('qualification guards must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--source-receipt', required=True, type=Path)
    parser.add_argument('--source-receipt-sha', required=True)
    parser.add_argument('--module-receipt-sha', required=True)
    parser.add_argument('--historical-custody-sha', required=True)
    parser.add_argument('--source-completion-sha', required=True)
    parser.add_argument('--plain-cache-origin-bytes', required=True, type=int)
    parser.add_argument('--plain-cache-origin-sha', required=True)
    parser.add_argument('--failed-cache-lower-receipt-bytes', required=True, type=int)
    parser.add_argument('--failed-cache-lower-receipt-sha', required=True)
    parser.add_argument('--failed-cache-lower-manifest-bytes', required=True, type=int)
    parser.add_argument('--failed-cache-lower-manifest-sha', required=True)
    args = parser.parse_args()
    require(os.geteuid() == 0 and os.uname().nodename == 'torah-social', 'authorized Oracle host')
    require(args.root == PARENT/'runtime-attempt11', 'one exact exclusive retained20 continuation with explicit private-cache origin')
    require(0 < args.plain_cache_origin_bytes <= 32768 and re.fullmatch('[0-9a-f]{64}', args.plain_cache_origin_sha),
            'mandatory bounded exact actual new-origin receipt, never source-only or fallback')
    require(0 < args.failed_cache_lower_receipt_bytes <= 32768 and
            re.fullmatch('[0-9a-f]{64}', args.failed_cache_lower_receipt_sha) and
            0 < args.failed_cache_lower_manifest_bytes <= 4*MIB and
            re.fullmatch('[0-9a-f]{64}', args.failed_cache_lower_manifest_sha),
            'mandatory original successful lower-admission job and complete manifest pins')
    require(args.source_completion_sha == SEVENTH_AUDIT_SHA, 'caller-pinned actual seventh-attempt source completion')
    require(args.source_receipt == PARENT/'source-attempt4/receipt.json' and args.source_receipt_sha == JSON_SOURCE_RECEIPT_SHA,
            'exact caller-pinned unchanged source4 physical baseline')
    require(args.module_receipt_sha == MODULE_RECEIPT_SHA, 'exact caller-pinned actual public dependency admission')
    require(args.source_receipt.name == 'receipt.json' and args.source_receipt.parent.parent == PARENT and
            re.fullmatch(r'source-attempt[1-9][0-9]{0,2}', args.source_receipt.parent.name),
            'fixed source materialization receipt')
    require(re.fullmatch('[0-9a-f]{64}', args.source_receipt_sha), 'caller-pinned actual source receipt')
    physical(PARENT, True)
    os.umask(0o077)
    root = args.root
    build = Path('/mnt/development/projects/caches')/('pinkha-e-final-engine-'+root.name+'-20261127')
    owned_root, owned_build, receipt_retained = False, False, False
    began = time.monotonic()
    lifecycle_deadline = [began+2400]
    final_started = None
    terminal_gate = None
    result = {'status': 'FAIL', 'protocol': 'pinkha-heart-final-engine-qualification-v1',
        'sourceReceipt': str(args.source_receipt), 'sourceReceiptSHA256': args.source_receipt_sha,
        'commands': [], 'errors': [], 'completionErrors': [], 'source': None, 'binaries': {},
        'retainedAccountOpens': 0, 'declaredFreshAccountRoots': 4, 'declaredFreshQualifiedAccountCopies': 2,
        'declaredTestEvents': 117, 'declaredParentMethods': 56, 'declaredSubcases': 61,
        'oldFullSpace52AndSwift8ControllersRemainNotRun': True,
        'standaloneAccountRun36ControllerRemainsNotRun': True,
        'existingLifecycleRegressionParents': 6, 'existingCutoverSemanticSuitesReplayed': False,
        'oldCutoverAcceptanceReplayed': False, 'peerConvergenceClaim': False,
        'relatedQueryCompletenessClaim': False, 'appleAcceptance': False, 'swiftClientAcceptance': False,
        'resourcePolicy': {'rootAdmissionBytes': ROOT_FLOOR+128*MIB,
            'developmentAdmissionBytes': DEV_FLOOR+BUILD_CAP+EVIDENCE_CAP+CACHE_GROWTH_CAP,
            'rootLiveFloorBytes': ROOT_FLOOR, 'developmentLiveFloorBytes': DEV_FLOOR,
            'ownedBuildCapBytes': BUILD_CAP, 'ownedEvidenceCapBytes': EVIDENCE_CAP,
            'minimumAdmissionMemAvailableBytes': MEMORY_ADMISSION,
            'sharedCacheGrowthCapBytes': CACHE_GROWTH_CAP, 'controllerSeconds': 2400, 'finalVerificationSeconds': 90,
            'freshCacheBaselineRequired': True, 'cacheHitOrSufficiencyAssumed': False,
            'buildCapChangeFromSeventhBytes': 32*MIB, 'additionalCacheCapChangeFromSeventhBytes': -448*MIB,
            'observedSeventhFailedBuildPeakBytes': 807120305, 'observedSeventhCacheGrowthBytes': 503439360},
        'actualTestEvents': {}, 'historicalTestEvents': {}, 'retainedTestEvents': {}, 'nativeNamespaceProofs': {},
        'historicalNativeNamespaceProofs': {}, 'retainedNativeNamespaceProofs': {}, 'buildRoot': str(build),
        'declaredNewTestEvents': 97, 'declaredRetainedPassingTestEvents': 20,
        'declaredHistoricalPassingTestEvents': 96, 'retainedPassingTestEventCount': 0,
        'ownedOutputCreated': False, 'ownedBuildCreated': False, 'commandResourceObservations': {}}
    immutable = {}
    historical_custody = None
    owned, source, expected, cache_before = None, None, None, None
    admitted_module, prior, original_expected, previous_expected, clipboard_expected = None, None, None, None, None
    effective_overlay, effective_expected = None, None
    native_pids = []
    copy_source_manifests = {}
    shared_cache_sample, shared_cache_sample_at = 0, 0.0
    active_command_label = None
    cache_origin, cache_owner = None, None
    cache_origin_before = False
    failed_lower = None
    failed_lower_binding = None
    failed_lower_before, failed_lower_after = False, False
    origin_guard_at = [0.0]

    def lifecycle_checkpoint():
        require(time.monotonic() < lifecycle_deadline[0], 'same bounded native/final lifecycle deadline')

    def origin_checkpoint():
        lifecycle_checkpoint()
        if time.monotonic()-origin_guard_at[0] >= 1:
            guard(final=final_started is not None)
            origin_guard_at[0] = time.monotonic()

    def keep(path, digest=None):
        observed = historical_custody.row(path) if historical_custody is not None and str(path) in historical_custody.paths else row(path)
        require(digest is None or observed['sha256'] == digest, 'qualified input differs: '+str(path))
        require(immutable.setdefault(str(path), observed) == observed, 'input changed since admission')
        return observed

    def historical_executable(path):
        if historical_custody is not None and str(path) in historical_custody.paths:
            return historical_custody.executable_provenance(path)
        return os.access(path, os.X_OK)

    def pinned_json(path, digest):
        keep(path, digest)
        return read_json(path)

    def observe(final=False):
        nonlocal shared_cache_sample, shared_cache_sample_at
        current_cache_owner()
        free = {name: shutil.disk_usage(name).free for name in ['/', '/mnt/development']}
        available = memory_available()
        result['minimumObservedMemAvailableBytes'] = min(available, result.get('minimumObservedMemAvailableBytes', available))
        result['minimumFreeBytes'] = {name: min(value, result.get('minimumFreeBytes', {}).get(name, value))
                                      for name, value in free.items()}
        if free['/'] < ROOT_FLOOR: return 'unchanged root emergency floor'
        if free['/mnt/development'] < DEV_FLOOR: return 'unchanged development emergency floor'
        if not final and time.monotonic()-began >= 2400: return 'bounded combined native117 qualification deadline'
        if owned_root and (root/'abort').exists(): return 'owned combined native117 abort'
        build_bytes = allocated(build, transient=lambda path: any(path.is_relative_to(role) for role in
            (build/'temporary', build/'cache-upper', build/'cache-work'))) if owned_build else 0
        evidence_bytes = allocated(root, transient=lambda path: path.is_relative_to(root/'private')) if owned_root else 0
        result['sampledBuildPeakBytes'] = max(build_bytes, result.get('sampledBuildPeakBytes', 0))
        result['sampledEvidencePeakBytes'] = max(evidence_bytes, result.get('sampledEvidencePeakBytes', 0))
        if active_command_label is not None:
            phase_resources = result['commandResourceObservations'][active_command_label]
            phase_resources.setdefault('buildBeforeBytes', build_bytes)
            phase_resources.setdefault('evidenceBeforeBytes', evidence_bytes)
            phase_resources['buildLastObservedBytes'] = build_bytes
            phase_resources['evidenceLastObservedBytes'] = evidence_bytes
            phase_resources['buildPeakBytes'] = max(build_bytes, phase_resources.get('buildPeakBytes', 0))
            phase_resources['evidencePeakBytes'] = max(evidence_bytes, phase_resources.get('evidencePeakBytes', 0))
        if build_bytes >= BUILD_CAP: return 'owned native product and compiler temporary allocation cap'
        if evidence_bytes >= EVIDENCE_CAP: return 'owned evidence and fresh native fixture allocation cap'
        if cache_before is not None:
            if final or time.monotonic()-shared_cache_sample_at >= 5:
                shared_cache_sample = allocated(CACHE, transient=True)
                shared_cache_sample_at = time.monotonic()
            growth = max(0, shared_cache_sample-cache_before)
            result['sampledSharedCacheGrowthPeakBytes'] = max(growth, result.get('sampledSharedCacheGrowthPeakBytes', 0))
            if active_command_label is not None:
                phase_resources.setdefault('sharedCacheGrowthBeforeBytes', growth)
                phase_resources['sharedCacheGrowthLastObservedBytes'] = growth
                phase_resources['sharedCacheGrowthPeakBytes'] = max(growth, phase_resources.get('sharedCacheGrowthPeakBytes', 0))
            if growth >= CACHE_GROWTH_CAP: return 'shared reproducible Go cache growth allocation cap'
        return None

    def guard(final=False):
        reason = observe(final)
        require(reason is None, reason or 'resource guard')

    def command(label, argv, env, seconds, cwd=None):
        nonlocal active_command_label, shared_cache_sample_at
        require(active_command_label is None and label not in result['commandResourceObservations'],
                'one finite owned command at a time with distinct resource attribution')
        before_count = len(result['commands'])
        result['commandResourceObservations'][label] = {'normalClosureObserved': False,
            'buildCapBytes': BUILD_CAP, 'cacheGrowthCapBytesFromFreshBaseline': CACHE_GROWTH_CAP,
            'cacheHitAssumed': False, 'activeCompilerTemporaryDeletion': False}
        active_command_label = label
        shared_cache_sample_at = 0.0
        try:
            guard()
            require(cache_owner is not None, 'actual separately admitted private-cache parent owner')
            command_cwd = source/'heart' if cwd is None else cwd
            wrapped_argv = cache_owner.prepare(label, argv, command_cwd, env)
            log, actual_command_row = owned.run(root/'commands'/label, wrapped_argv, command_cwd, env, seconds,
                               observe, save, lambda path: row(path)['sha256'], result['commands'])
            cache_owner.finish(label, actual_command_row)
        finally:
            active_command_label = None
            observed_commands = result['commands'][before_count:]
            result['commandResourceObservations'][label]['ownedCommandsRecorded'] = len(observed_commands)
            result['commandResourceObservations'][label]['normalClosureObserved'] = (
                len(observed_commands) == 1 and normal_commands(observed_commands))
        save(root/'progress.json', result)
        return log

    def native_test(label, package, methods, env):
        selector = '^('+'|'.join(methods)+')$'
        phase_env = dict(env, PINKHA_CUTOVER_CRASH_ROOT=str(root/'private/namespaces'),
                         PINKHA_CUTOVER_CRASH_PHASE=label)
        argv = [str(GO), 'tool', 'test2json', '-t', '-p', 'final-engine-'+label,
                environment['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--',
                environment['PINKHA_NATIVE_RUN_PYTHON'], '-B', str(OFFLINE), result['binaries'][package]['path'],
                '-test.v', '-test.count=1', '-test.timeout=540s', '-test.run='+selector]
        log = command(label, argv, phase_env, 600)
        result['actualTestEvents'][label] = test_events(log, methods)
        namespace_path = root/'private/namespaces'/(label+'-namespace.json')
        namespace = read_json(namespace_path)
        require(namespace['interfaces'] == ['lo'] and namespace['externalRoutes'] == 0 and
                namespace['parentNamespace'] == environment['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                namespace['namespace'] != namespace['parentNamespace'], 'actual external-network isolation')
        require(type(namespace['pid']) is int and namespace['pid'] > 1 and namespace['pid'] not in native_pids,
                'a new actual test process for every phase')
        native_pids.append(namespace['pid'])
        result['nativeNamespaceProofs'][label] = {'proof': namespace, 'file': row(namespace_path)}
        return namespace['pid']

    def fresh_copy_inventory(folder):
        physical(folder, True)
        values = {}
        require(_cache_support is not None, 'bounded original fresh-account copy census helper')
        for path, info in _cache_support.regular_files(folder, 20000, 200000):
            require(info.st_nlink == 1, 'fresh fixture copy admits only independent regular files')
            values[path.relative_to(folder).as_posix()] = dict(row(path), mode=stat.S_IMODE(info.st_mode),
                uid=info.st_uid, gid=info.st_gid, mtimeNS=info.st_mtime_ns)
            require(len(values) <= 20000, 'bounded fresh synthetic account copy')
        require(sum(value['bytes'] for value in values.values()) <= 64*MIB, 'bounded newly created account bytes')
        return values

    try:
        keep(Path(__file__))
        require(current_cache_owner() == CACHE_ORIGIN['physicalOwner'], 'new cache origin before output creation')
        result['buildCacheOrigin'] = dict(CACHE_ORIGIN)
        support_pin = {'path': str(CACHE_SUPPORT), **keep(CACHE_SUPPORT, CACHE_SUPPORT_SHA)}
        support_spec = importlib.util.spec_from_file_location('native11_cache_parent', CACHE_SUPPORT)
        _cache_support = importlib.util.module_from_spec(support_spec)
        support_spec.loader.exec_module(_cache_support)
        _cache_support.configure_checkpoint(lifecycle_checkpoint)
        require(_cache_support.ROOT == root and _cache_support.BUILD == build and
                _cache_support.BUILD_CAP == BUILD_CAP and _cache_support.EVIDENCE_CAP == EVIDENCE_CAP and
                _cache_support.SHARED_GROWTH_CAP == CACHE_GROWTH_CAP and
                _cache_support.ROOT_FLOOR == ROOT_FLOOR and _cache_support.DEV_FLOOR == DEV_FLOOR,
                'exact source-pinned parent helper and every unchanged resource limit')
        origin_library_pin = {'path': str(CACHE_ORIGIN_LIBRARY), **keep(CACHE_ORIGIN_LIBRARY, CACHE_ORIGIN_LIBRARY_SHA)}
        origin_spec = importlib.util.spec_from_file_location('native10_plain_cache_origin', CACHE_ORIGIN_LIBRARY)
        origin_module = importlib.util.module_from_spec(origin_spec)
        origin_raw, origin_loaded = _cache_support.read_control(CACHE_ORIGIN_LIBRARY, 131072, origin_library_pin)
        exec(compile(origin_raw, str(CACHE_ORIGIN_LIBRARY), 'exec'), origin_module.__dict__)
        origin_receipt_pin = {'path': str(CACHE_ORIGIN_RECEIPT), 'bytes': args.plain_cache_origin_bytes,
                              'sha256': args.plain_cache_origin_sha}
        cache_origin = origin_module.PlainCacheOrigin(origin_receipt_pin, origin_library_pin, origin_checkpoint)
        for item in cache_origin.input_pins.values():
            require(keep(Path(item['path']), item['sha256']) == {key: item[key] for key in ('bytes', 'sha256')},
                    'every exact independently qualified new-origin public input')
        result['plainCacheOrigin'] = cache_origin.summary()
        result['privateCacheParentControl'] = support_pin
        result['privateCacheOriginControl'] = origin_library_pin
        result['privateCacheOriginReceipt'] = origin_receipt_pin
        failed_library_pin = {'path': str(FAILED_LOWER_LIBRARY), 'gitBlob': FAILED_LOWER_LIBRARY_GIT,
                              **keep(FAILED_LOWER_LIBRARY, FAILED_LOWER_LIBRARY_SHA)}
        failed_spec = importlib.util.spec_from_file_location('native11_failed_cache_lower', FAILED_LOWER_LIBRARY)
        failed_module = importlib.util.module_from_spec(failed_spec)
        failed_raw, failed_loaded = _cache_support.read_control(
            FAILED_LOWER_LIBRARY, 131072, failed_library_pin)
        exec(compile(failed_raw, str(FAILED_LOWER_LIBRARY), 'exec'), failed_module.__dict__)
        failed_lower_pins = {
            'receipt': {'path': str(FAILED_LOWER_RECEIPT),
                        'bytes': args.failed_cache_lower_receipt_bytes,
                        'sha256': args.failed_cache_lower_receipt_sha},
            'manifest': {'path': str(FAILED_LOWER_MANIFEST),
                         'bytes': args.failed_cache_lower_manifest_bytes,
                         'sha256': args.failed_cache_lower_manifest_sha}}
        failed_lower = failed_module.FailedNative10Lower(
            failed_lower_pins['receipt'], failed_lower_pins['manifest'],
            failed_library_pin, origin_checkpoint)
        failed_inputs = failed_lower.input_pins
        expected_failed_paths = {
            str(FAILED_LOWER_LIBRARY), str(FAILED_LOWER_RECEIPT), str(FAILED_LOWER_MANIFEST),
            str(CACHE_PREPARATION/'failed-native10-plain-lower-candidate.json'),
            str(CACHE_PREPARATION/'native10-failed-original-job.json'),
            str(PARENT/'runtime-attempt10/cache-requests/00-unit-application.json'),
            str(PARENT/'runtime-attempt10/cache-receipts/00-unit-application.json'),
            str(PARENT/'runtime-attempt10/commands/unit-application/started.json'),
            str(PARENT/'runtime-attempt10/commands/unit-application/result.json'),
            str(PARENT/'runtime-attempt10/terminal-failure.json')}
        require(type(failed_inputs) is dict and len(failed_inputs) == 10 and
                {item['path'] for item in failed_inputs.values()} == expected_failed_paths,
                'all and only ten independent failed-lower current input controls')
        for item in failed_inputs.values():
            require(keep(Path(item['path']), item['sha256']) ==
                    {key: item[key] for key in ('bytes', 'sha256')},
                    'every exact independently qualified failed-lower input')
        result['failedNative10LowerInputs'] = failed_inputs
        result['failedNative10Lower'] = failed_lower.summary()
        result['failedNative10LowerControl'] = failed_library_pin
        result['failedNative10LowerPins'] = failed_lower_pins
        predecessor = KV_PACKAGE/'qualify_final_engine_native_empty_kv.py'
        result['ownedSetupPredecessor'] = {'path': str(predecessor), 'identity': keep(predecessor,
            '7eb4f4a5c55ac62cee7dc1e17d9e5065c6d688d13cbdf33a5dca747b8db413a9'),
            'originalInstalledNineFilePacketUnmodified': True, 'ownedSetupLifecycleUnchanged': True}
        helper = SUPPORT/'owned_swift_commands.py'
        keep(helper, OWNED_SHA)
        specification = importlib.util.spec_from_file_location('native_run_owned_commands', helper)
        candidate_owner = importlib.util.module_from_spec(specification); specification.loader.exec_module(candidate_owner)
        owned = candidate_owner
        owned.install_interrupt_handlers()
        physical(build.parent, True)
        require(not os.path.lexists(root) and not os.path.lexists(build), 'preserve every existing output')
        result['initialOutputAdmission'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        result['initialOutputMemAvailableBytes'] = memory_available()
        require(result['initialOutputMemAvailableBytes'] >= MEMORY_ADMISSION, 'unchanged memory admission before output creation')
        require(result['initialOutputAdmission']['/'] > result['resourcePolicy']['rootAdmissionBytes'] and
                result['initialOutputAdmission']['/mnt/development'] > result['resourcePolicy']['developmentAdmissionBytes'],
                'unchanged native117 allocation unavailable before output creation')
        # Establish exclusive ownership and its durable receipt reservation while
        # TERM/INT are masked. Any pending signal is delivered within the outer
        # receipt-producing try, with the fully loaded f9 helper already active.
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
        try:
            root.mkdir(mode=0o700, exist_ok=False)
            owned_root = True
            result['ownedOutputCreated'] = True
            with (root/'receipt.json').open('xb') as stream:
                stream.write(b'{}\n'); stream.flush(); os.fsync(stream.fileno())
            for directory in (root, root.parent):
                descriptor = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            build.mkdir(mode=0o700, exist_ok=False)
            owned_build = True
            result['ownedBuildCreated'] = True
            for folder in [build/'binaries', build/'temporary', root/'private', root/'private/namespaces']:
                folder.mkdir(mode=0o700)
            for directory in (build/'binaries', build/'temporary', build, build.parent,
                              root/'private/namespaces', root/'private', root):
                descriptor = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        keep(HISTORICAL_CUSTODY_HELPER, HISTORICAL_CUSTODY_HELPER_SHA)
        custody_specification = importlib.util.spec_from_file_location('e_historical_binary_custody', HISTORICAL_CUSTODY_HELPER)
        custody_module = importlib.util.module_from_spec(custody_specification)
        custody_specification.loader.exec_module(custody_module)
        historical_custody = custody_module.HistoricalBinaryCustody(
            HISTORICAL_CUSTODY_RECEIPT, args.historical_custody_sha, guard)
        result['historicalBinaryCustody'] = historical_custody.summary()
        result['historicalBinaryStorageIsExplicitCustody'] = True
        life = pinned_json(LIFECYCLE, LIFECYCLE_SHA)
        require(life['status'] == 'PASS_FIVE_ACTUAL_OWNED_PROCESS_LIFECYCLE_CONTROLS' and
                life['helperSHA256'] == OWNED_SHA and life['allOwnedGroupsPositivelyAbsent'] is True,
                'reuse actual qualified command ownership')
        result['processOwnershipReuse'] = {'helperSHA256': OWNED_SHA, 'receiptSHA256': LIFECYCLE_SHA, 'controlsReplayed': False}
        keep(HERE/'prepare_final_engine_source.py', MATERIALIZER_SHA)
        for name, digest in PREDECESSORS.items():
            keep(HERE/'predecessors'/name, digest)
        qualification_inventory = pinned_json(HERE/'final-qualification-inventory.json', INVENTORY_SHA)
        require(qualification_inventory['expectedUniqueRunAndPassEvents'] == 103 and
                qualification_inventory['expectedUniqueParentMethods'] == 52 and
                qualification_inventory['expectedUniqueSubcases'] == 51 and
                qualification_inventory['wholeNativeSourceFiles'] == 4952 and
                qualification_inventory['productionUnitPackages'] == {k: [v[0], v[1]] for k, v in UNIT_METHODS.items()},
                'exact reviewed final scope inventory')
        for scope, value in qualification_inventory['scopes'].items():
            require(value['expectedRunAndPassEvents'] == len(value['parents'])+len(value['children']),
                    'exact declared parent/subcase scope')
        all_expected_events = [name for value in qualification_inventory['scopes'].values() for key in ['parents', 'children'] for name in value[key]]
        require(len(all_expected_events) == len(set(all_expected_events)) == 103, 'disjoint full acceptance obligations')
        keep(PACKAGE/'clipboard-input/clipboard-source-only-manifest.json', CLIPBOARD_MANIFEST_SHA)
        keep(PACKAGE/'clipboard-input/clipboard-selected-methods.json', CLIPBOARD_INVENTORY_SHA)
        corrected = pinned_json(PREVIOUS_SOURCE.parent/'receipt.json', PREVIOUS_SOURCE_RECEIPT_SHA)
        keep(DEPENDENCY/'controls/prepare_native_fixture_source.py', FIXTURE_MATERIALIZER_SHA)
        require(corrected['status'] == 'PASS_SINGLE_TEST_FIX_SOURCE_ONLY_NOT_COMPILED_NOT_TESTED' and
                corrected['controller']['sha256'] == FIXTURE_MATERIALIZER_SHA and corrected['sourceFiles'] == 4952 and
                corrected['allRecordedInputsUnchanged'] and corrected['completeOriginalSourceUnchanged'] and
                corrected['completeCorrectedSourceVerified'] and corrected['errors'] == corrected['completionErrors'] == [] and
                corrected['compilerInvocations'] == corrected['nativeInvocations'] == corrected['childInvocations'] == 0 and
                corrected['oldSourceMutations'] == 0 and corrected['changedFiles'] == [FIXED_TEST] and
                corrected['before'] == FIXTURE_BEFORE and corrected['after'] == FIXTURE_AFTER and
                corrected['productionSourceBytesChanged'] is False and corrected['everyTestAssertionRetained'] is True and
                corrected['originalSourceManifestSHA256'] == ORIGINAL_SOURCE_SHA and
                corrected['originalMaterializationReceiptSHA256'] == ORIGINAL_SOURCE_RECEIPT_SHA and
                corrected['originalFailedQualificationSHA256'] == SECONDARY_SHA,
                'actual one-test-only corrected source with original tree and failures retained')
        for path, original_row in corrected['immutableInputs'].items():
            require(keep(Path(path), original_row['sha256']) == original_row, 'corrected materializer inputs unchanged')
        materialized = pinned_json(ORIGINAL_SOURCE.parent/'receipt.json', ORIGINAL_SOURCE_RECEIPT_SHA)
        require(materialized['status'] == 'PASS_EXACT_FINAL_ENGINE_SOURCE_MATERIALIZATION_ONLY_NOT_COMPILED_NOT_RUN' and
                materialized['allUsedOriginalInputsUnchanged'] is True and materialized['compilerInvocations'] == 0 and
                materialized['nativeInvocations'] == 0 and materialized['errors'] == materialized['completionErrors'] == [],
                'actual exact source materialization required')
        require(materialized['controller']['sha256'] == MATERIALIZER_SHA and materialized['sourceFiles'] == 4952,
                'reviewed complete materializer closure')
        require(materialized['baseSourceReceiptSHA256'] == BASE_RECEIPT_SHA and materialized['baseSourceManifestSHA256'] == BASE_MANIFEST_SHA and
                materialized['productManifestSHA256'] == PRODUCT_MANIFEST_SHA and materialized['handwrittenManifestSHA256'] == HANDWRITTEN_SHA and
                materialized['nativeHandwrittenAdditions'] == 16 and materialized['nativeHandwrittenReplacements'] == 7 and
                materialized['generatedNativeAdditions'] == 1 and materialized['generatedNativeReplacements'] == 2 and
                materialized['clipboardManifestSHA256'] == CLIPBOARD_MANIFEST_SHA and
                materialized['clipboardAdditions'] == 2 and materialized['clipboardReplacements'] == 1,
                'complete original4933 plus native account/run and Clipboard source')
        keep(PACKAGE/'handwritten-inputs.json', HANDWRITTEN_SHA)
        keep(PACKAGE/'account-run-source.draft8.json', PRODUCT_MANIFEST_SHA)
        source = PREVIOUS_SOURCE
        require(materialized['source'] == str(ORIGINAL_SOURCE) and corrected['source'] == str(source),
                'fixed physical original and corrected source locations')
        original_expected = pinned_json(ORIGINAL_SOURCE.parent/'source-before.json', ORIGINAL_SOURCE_SHA)
        expected = pinned_json(PREVIOUS_SOURCE.parent/'source-before.json', PREVIOUS_SOURCE_SHA)
        require(corrected['sourceManifest']['sha256'] == PREVIOUS_SOURCE_SHA, 'exact previously compiled source2 manifest')
        require(original_expected[FIXED_TEST] == FIXTURE_BEFORE and expected[FIXED_TEST] == FIXTURE_AFTER and
                set(original_expected) == set(expected) and
                [name for name in expected if expected[name] != original_expected[name]] == [FIXED_TEST],
                'one known package-specific test correction and every other4951 original file exact')
        require(source_inventory(ORIGINAL_SOURCE) == original_expected and source_inventory(source) == expected,
                'complete producer and corrected source trees freshly qualified')
        keep(ORIGINAL_SOURCE.parent/'layers.json', materialized['layerManifest']['sha256'])
        result['source'] = str(source); result['sourceManifest'] = corrected['sourceManifest']
        result['sourceFileCount'] = len(expected)
        result['originalSourceQualification'] = {'receipt': str(ORIGINAL_SOURCE.parent/'receipt.json'),
            'receiptSHA256': ORIGINAL_SOURCE_RECEIPT_SHA, 'sourceManifestSHA256': ORIGINAL_SOURCE_SHA,
            'correctedSourceReceiptSHA256': PREVIOUS_SOURCE_RECEIPT_SHA, 'changedTestFile': FIXED_TEST,
            'before': FIXTURE_BEFORE, 'after': FIXTURE_AFTER}
        clipboard_source = pinned_json(CLIPBOARD_SOURCE.parent/'receipt.json', CLIPBOARD_SOURCE_RECEIPT_SHA)
        keep(DEPENDENCY/'controls/prepare_clipboard_fixture_source.py', CLIPBOARD_FIX_MATERIALIZER_SHA)
        require(clipboard_source['status'] == 'PASS_CLIPBOARD_INITIALIZATION_FIX_SOURCE_ONLY_NOT_COMPILED_NOT_TESTED' and
                clipboard_source['controller']['sha256'] == CLIPBOARD_FIX_MATERIALIZER_SHA and
                clipboard_source['sourceFiles'] == 4952 and clipboard_source['allRecordedInputsUnchanged'] and
                clipboard_source['completeOriginalSourceUnchanged'] and clipboard_source['completeCorrectedSourceVerified'] and
                clipboard_source['errors'] == clipboard_source['completionErrors'] == [] and
                clipboard_source['compilerInvocations'] == clipboard_source['nativeInvocations'] == clipboard_source['childInvocations'] == 0 and
                clipboard_source['oldSourceMutations'] == 0 and clipboard_source['changedFiles'] == [CLIPBOARD_TEST] and
                clipboard_source['before'] == CLIPBOARD_BEFORE and clipboard_source['after'] == CLIPBOARD_AFTER and
                clipboard_source['productionSourceBytesChanged'] is False and clipboard_source['everyTestAssertionRetained'] and
                clipboard_source['everySharedClipboardHelperRetained'] and clipboard_source['sixPassingClipboardMethodBodiesRetained'] and
                clipboard_source['originalSourceManifestSHA256'] == PREVIOUS_SOURCE_SHA and
                clipboard_source['originalMaterializationReceiptSHA256'] == PREVIOUS_SOURCE_RECEIPT_SHA and
                clipboard_source['originalFailedQualificationSHA256'] == THIRD_SHA,
                'actual one-method initialization correction without changing any passing method/helper/assertion')
        for path, input_row in clipboard_source['immutableInputs'].items():
            require(keep(Path(path), input_row['sha256']) == input_row, 'clipboard materializer inputs unchanged')
        previous_expected = expected
        source = CLIPBOARD_SOURCE
        require(clipboard_source['source'] == str(source), 'exact final source3 physical location')
        expected = pinned_json(CLIPBOARD_SOURCE.parent/'source-before.json', CLIPBOARD_SOURCE_SHA)
        require(clipboard_source['sourceManifest']['sha256'] == CLIPBOARD_SOURCE_SHA, 'actual source3 manifest pin')
        require(previous_expected[CLIPBOARD_TEST] == CLIPBOARD_BEFORE and expected[CLIPBOARD_TEST] == CLIPBOARD_AFTER and
                set(expected) == set(previous_expected) and
                [name for name in expected if expected[name] != previous_expected[name]] == [CLIPBOARD_TEST],
                'one known clipboard fixture correction and every other4951 source member exact')
        before = (PREVIOUS_SOURCE/CLIPBOARD_TEST).read_bytes()
        after = (source/CLIPBOARD_TEST).read_bytes()
        require(before.count(CLIPBOARD_OLD_IMPORT) == after.count(CLIPBOARD_NEW_IMPORT) == 1 and
                before.count(CLIPBOARD_ANCHOR) == after.count(CLIPBOARD_ANCHOR+CLIPBOARD_INITIALIZATION) == 1 and
                before.replace(CLIPBOARD_OLD_IMPORT, CLIPBOARD_NEW_IMPORT).replace(CLIPBOARD_ANCHOR, CLIPBOARD_ANCHOR+CLIPBOARD_INITIALIZATION) == after and
                after.replace(CLIPBOARD_NEW_IMPORT, CLIPBOARD_OLD_IMPORT).replace(CLIPBOARD_ANCHOR+CLIPBOARD_INITIALIZATION, CLIPBOARD_ANCHOR) == before,
                'full exact inverse proves all assertions/helpers/other method bodies are unchanged')
        require(source_inventory(source) == expected, 'complete newest source freshly qualified')
        result['source'] = str(source); result['sourceManifest'] = clipboard_source['sourceManifest']
        result['clipboardSourceQualification'] = {'receipt': str(CLIPBOARD_SOURCE.parent/'receipt.json'),
            'receiptSHA256': CLIPBOARD_SOURCE_RECEIPT_SHA, 'sourceManifestSHA256': clipboard_source['sourceManifest']['sha256'],
            'previousSourceReceiptSHA256': PREVIOUS_SOURCE_RECEIPT_SHA, 'previousSourceManifestSHA256': PREVIOUS_SOURCE_SHA,
            'changedTestFile': CLIPBOARD_TEST, 'before': CLIPBOARD_BEFORE, 'after': CLIPBOARD_AFTER,
            'completeExactInverseVerified': True, 'sharedHelperOrPassingMethodBodyChanged': False}
        clipboard_expected = expected
        json_source = pinned_json(args.source_receipt, args.source_receipt_sha)
        keep(DEPENDENCY/'controls/prepare_spaceindex_json_fixture_source.py', JSON_FIX_MATERIALIZER_SHA)
        require(json_source['status'] == 'PASS_SPACEINDEX_JSON_AND_TX_FIX_SOURCE_ONLY_NOT_COMPILED_NOT_TESTED' and
                json_source['controller']['sha256'] == JSON_FIX_MATERIALIZER_SHA and json_source['sourceFiles'] == 4952 and
                json_source['allRecordedInputsUnchanged'] and json_source['completeOriginalSourceUnchanged'] and
                json_source['completeCorrectedSourceVerified'] and json_source['errors'] == json_source['completionErrors'] == [] and
                json_source['compilerInvocations'] == json_source['nativeInvocations'] == json_source['childInvocations'] == 0 and
                json_source['oldSourceMutations'] == 0 and json_source['changedFiles'] == [FIXED_TEST] and
                json_source['before'] == JSON_FIX_BEFORE and json_source['after'] == JSON_FIX_AFTER and
                json_source['productionSourceBytesChanged'] is False and json_source['everyTestAssertionRetained'] and
                json_source['everySharedSpaceindexHelperRetained'] and json_source['firstTwoPassingSpaceindexMethodBodiesRetained'] and
                json_source['literalJSONParserAndDeferredTransactionReleaseOnly'] and
                json_source['originalSourceManifestSHA256'] == CLIPBOARD_SOURCE_SHA and
                json_source['originalMaterializationReceiptSHA256'] == CLIPBOARD_SOURCE_RECEIPT_SHA and
                json_source['originalFailedQualificationSHA256'] == FOURTH_SHA,
                'actual one-method JSON/release correction with every passing input and assertion preserved')
        for path, input_row in json_source['immutableInputs'].items():
            require(keep(Path(path), input_row['sha256']) == input_row, 'JSON fixture materializer inputs unchanged')
        source = args.source_receipt.parent/'source'
        require(json_source['source'] == str(source), 'exact final source4 physical location')
        expected = pinned_json(args.source_receipt.parent/'source-before.json', json_source['sourceManifest']['sha256'])
        require(clipboard_expected[FIXED_TEST] == JSON_FIX_BEFORE and expected[FIXED_TEST] == JSON_FIX_AFTER and
                set(expected) == set(clipboard_expected) and
                [name for name in expected if expected[name] != clipboard_expected[name]] == [FIXED_TEST],
                'one bound-test correction and every other4951 source member exact')
        before, after = (CLIPBOARD_SOURCE/FIXED_TEST).read_bytes(), (source/FIXED_TEST).read_bytes()
        require(before.count(JSON_FIX_BEFORE_BODY) == after.count(JSON_FIX_AFTER_BODY) == 1 and
                before.replace(JSON_FIX_BEFORE_BODY, JSON_FIX_AFTER_BODY) == after and
                after.replace(JSON_FIX_AFTER_BODY, JSON_FIX_BEFORE_BODY) == before,
                'full inverse preserves the first two methods, helper, counts, byte and cancellation assertions')
        require(source_inventory(source) == expected, 'complete source4 freshly qualified')
        result['source'] = str(source); result['sourceManifest'] = json_source['sourceManifest']
        result['spaceindexJSONSourceQualification'] = {'receipt': str(args.source_receipt),
            'receiptSHA256': args.source_receipt_sha, 'sourceManifestSHA256': json_source['sourceManifest']['sha256'],
            'previousSourceReceiptSHA256': CLIPBOARD_SOURCE_RECEIPT_SHA, 'previousSourceManifestSHA256': CLIPBOARD_SOURCE_SHA,
            'changedTestFile': FIXED_TEST, 'before': JSON_FIX_BEFORE, 'after': JSON_FIX_AFTER,
            'completeExactInverseVerified': True, 'sharedHelperOrPassingMethodBodyChanged': False}
        go_test_primary = GOROOT/'src/cmd/go/internal/test/test.go'
        keep(go_test_primary, 'ce0bfdd1686ff4d58fd013848066a27b509d76ada665712fbb2746d101537172')
        require(FIXED_TEST.endswith('_test.go') and all(UNIT_METHODS[name][0] !=
                './pkg/lib/localstore/objectstore/spaceindex' for name in REUSED_PACKAGES),
                'changed test file belongs only to the one not-yet-built package')
        result['historicalBinaryInputEquivalence'] = {'productionFilesByteIdentical': True,
            'changedPackageSpecificTest': FIXED_TEST, 'changedPackageRebuilt': 'spaceindex',
            'reusedPackages': list(REUSED_PACKAGES), 'GoTestPrimarySource': keep(go_test_primary),
            'reusedBinariesWereBuiltFromCorrectedTestBytes': False}
        # This admission is a fresh source/toolchain attestation of exact
        # historical products. It never probes or signals historical groups.
        prior = pinned_json(PRIOR/'receipt.json', PRIOR_SHA)
        keep(HERE/'qualify_final_engine_native.py', PRIOR_CONTROLLER_SHA)
        require(prior['status'] == 'FAIL' and prior['errors'] == [{'type': 'RuntimeError',
                'message': 'owned command did not finish normally: compile-production-indexer'}] and
                prior['completionErrors'] == [] and prior['allOwnedGroupsPositivelyAbsent'] is True and
                prior['allRecordedInputsUnchanged'] is True and prior['completeNativeSourceUnchanged'] is True and
                prior['actualTestEvents'] == {} and prior['nativeNamespaceProofs'] == {} and
                prior.get('actualFreshAccountRoots', 0) == prior.get('actualFreshQualifiedAccountCopies', 0) == 0,
                'original dependency-only failure before every test or account')
        require(prior['source'] == str(ORIGINAL_SOURCE) and prior['sourceReceipt'] == str(ORIGINAL_SOURCE.parent/'receipt.json') and
                prior['sourceReceiptSHA256'] == ORIGINAL_SOURCE_RECEIPT_SHA and prior['sourceFileCount'] == 4952 and
                prior['sourceManifest'] == materialized['sourceManifest'], 'exact preserved complete native source producer')
        require(len(prior['commands']) == 6 and normal_commands(prior['commands'][:5]),
                'exact five normally closed original command attestations')
        failed = prior['commands'][5]
        failed_argv = [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                       '-o', str(PRIOR_BUILD/'binaries/indexer.test'), UNIT_METHODS['indexer'][0]]
        require(failed['argv'] == failed_argv and failed['cwd'] == str(ORIGINAL_SOURCE/'heart') and
                failed['exitCode'] == 1 and failed['processGroupAbsent'] is True and
                failed['forcedCleanup'] is False and failed['cleanupErrors'] == [] and failed['signals'] == [],
                'preserve exact original unaccepted dependency setup command')
        require(failed['logSHA256'] == '8d926353a64915fe1a00516b8a68a32d14f6f31c3f6796eafe4ff3dd59a69642',
                'original offline dependency diagnosis, never relabelled a pass')
        for path, original_row in prior['immutableInputManifest'].items():
            require(keep(Path(path), original_row['sha256']) == original_row, 'all retained prior producer inputs unchanged')
        for index, package in enumerate(INITIAL_PACKAGES, 1):
            binary = PRIOR_BUILD/'binaries'/(package+'.test')
            expected_argv = [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                             '-o', str(binary), UNIT_METHODS[package][0]]
            command_row = prior['commands'][index]
            require(command_row['argv'] == expected_argv and command_row['cwd'] == str(ORIGINAL_SOURCE/'heart'),
                    'exact prior package, production flags, source and output')
            require(prior['binaries'][package] == {'path': str(binary), 'file': REUSED_FILES[package],
                    'acceptanceTags': False} and keep(binary) == REUSED_FILES[package] and historical_executable(binary),
                    'same executable bytes for every reused original production binary')
            result['binaries'][package] = prior['binaries'][package]
        require(set(prior['binaries']) == set(INITIAL_PACKAGES), 'only four original products were accepted')
        for index, label in enumerate(['go-toolchain']+['compile-production-'+name for name in INITIAL_PACKAGES]+['compile-production-indexer']):
            keep(PRIOR/'commands'/label/'original.log', prior['commands'][index]['logSHA256'])
        result['historicalCommandEvidence'] = {'receipt': str(PRIOR/'receipt.json'), 'receiptSHA256': PRIOR_SHA,
            'commands': prior['commands'][:5], 'failedSetupCommand': failed, 'failedCommandIncludedAsPass': False,
            'historicalProcessActions': 0, 'acceptedTestEventsFromPriorAttempt': 0,
            'recompiledOriginalBinaries': False, 'newCommandsRequired': 23}
        second = pinned_json(SECONDARY/'receipt.json', SECONDARY_SHA)
        keep(DEPENDENCY/'controls/qualify_final_engine_native_continuation.py', SECONDARY_CONTROLLER_SHA)
        require(second['status'] == 'FAIL' and second['errors'] == [{'type': 'RuntimeError',
                'message': 'owned command did not finish normally: compile-production-spaceindex'}] and
                second['completionErrors'] == [] and second['allOwnedGroupsPositivelyAbsent'] and
                second['allRecordedInputsUnchanged'] and second['completeNativeSourceUnchanged'] and
                second['completeAdmittedPublicModuleUnchanged'] and second['actualTestEvents'] == {} and
                second['nativeNamespaceProofs'] == {} and
                second.get('actualFreshAccountRoots', 0) == second.get('actualFreshQualifiedAccountCopies', 0) == 0 and
                second['source'] == str(ORIGINAL_SOURCE) and second['sourceReceiptSHA256'] == ORIGINAL_SOURCE_RECEIPT_SHA and
                second['sourceManifest'] == materialized['sourceManifest'] and
                second['reusedCommandEvidence'] == result['historicalCommandEvidence'],
                'exact second closed failure, original source and first five attestations')
        require(len(second['commands']) == 3 and normal_commands(second['commands'][:2]) and
                set(second['binaries']) == set(REUSED_PACKAGES), 'two further actual closed production compiles only')
        for path, original_row in second['immutableInputManifest'].items():
            require(keep(Path(path), original_row['sha256']) == original_row, 'all second producer inputs unchanged')
        for package in INITIAL_PACKAGES:
            require(second['binaries'][package] == prior['binaries'][package], 'same first four original executable identities')
        for index, package in enumerate(['indexer', 'service']):
            binary = SECONDARY_BUILD/'binaries'/(package+'.test')
            expected_argv = [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                             '-o', str(binary), UNIT_METHODS[package][0]]
            command_row = second['commands'][index]
            require(command_row['argv'] == expected_argv and command_row['cwd'] == str(ORIGINAL_SOURCE/'heart') and
                    second['binaries'][package] == {'path': str(binary), 'file': REUSED_FILES[package], 'acceptanceTags': False} and
                    keep(binary) == REUSED_FILES[package] and historical_executable(binary), 'two exact further successful binary producers')
            result['binaries'][package] = second['binaries'][package]
        second_failed = second['commands'][2]
        require(second_failed['argv'] == [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                '-o', str(SECONDARY_BUILD/'binaries/spaceindex.test'), UNIT_METHODS['spaceindex'][0]] and
                second_failed['cwd'] == str(ORIGINAL_SOURCE/'heart') and second_failed['exitCode'] == 1 and
                second_failed['processGroupAbsent'] and not second_failed['forcedCleanup'] and
                second_failed['cleanupErrors'] == [] and second_failed['signals'] == [] and
                second_failed['logSHA256'] == '73b3fd731da31eda7556a263f14850c92fa1bff8d40d9d5f6d7c81ebc3705c4c',
                'preserve original failed test-only compile as failure')
        for index, package in enumerate(['indexer', 'service', 'spaceindex']):
            keep(SECONDARY/'commands'/('compile-production-'+package)/'original.log', second['commands'][index]['logSHA256'])
        require(second['goToolchain'] == prior['goToolchain'] and second['environment'] ==
                dict(prior['environment'], GOTMPDIR=str(SECONDARY_BUILD/'temporary'), TMPDIR=str(SECONDARY_BUILD/'temporary'),
                     PINKHA_CUTOVER_NATIVE_WORK=str(SECONDARY/'private')) and
                second['explicitNativeCompilerEnvironment'] == {key: prior['goToolchain']['actualEnvironment'][key] for key in ['CC', 'CXX', 'AR']},
                'same second-producer original toolchain and explicit compilation environment')
        result['historicalCommandEvidence']['laterProducer'] = {'receipt': str(SECONDARY/'receipt.json'),
            'receiptSHA256': SECONDARY_SHA, 'commands': second['commands'][:2],
            'failedCompileCommand': second_failed, 'failedCommandIncludedAsPass': False}
        result['historicalCommandEvidence']['commands'] = prior['commands'][:5]+second['commands'][:2]
        result['historicalCommandEvidence']['newCommandsRequired'] = 21
        third = pinned_json(THIRD/'receipt.json', THIRD_SHA)
        keep(DEPENDENCY/'controls/qualify_final_engine_native_fixture_continuation.py', THIRD_CONTROLLER_SHA)
        require(third['status'] == 'FAIL' and third['errors'] == [{'type': 'RuntimeError',
                'message': 'owned command did not finish normally: unit-clipboard'}] and
                third['completionErrors'] == [] and third['allOwnedGroupsPositivelyAbsent'] and
                third['allRecordedInputsUnchanged'] and third['completeNativeSourceUnchanged'] and
                third['completeOriginalProducerSourceUnchanged'] and third['completeAdmittedPublicModuleUnchanged'] and
                third.get('actualFreshAccountRoots', 0) == third.get('actualFreshQualifiedAccountCopies', 0) == 0 and
                third['source'] == str(PREVIOUS_SOURCE) and third['sourceReceiptSHA256'] == PREVIOUS_SOURCE_RECEIPT_SHA and
                third['sourceManifest'] == corrected['sourceManifest'] and third['sourceFileCount'] == 4952 and
                third['reusedCommandEvidence'] == result['historicalCommandEvidence'] and
                len(third['commands']) == 8 and normal_commands(third['commands'][:7]) and
                set(third['actualTestEvents']) == set(third['nativeNamespaceProofs']) == {'unit-anystorage', 'unit-application'},
                'exact third closed failure with five successful builds and two complete passing packages')
        for path, input_row in third['immutableInputManifest'].items():
            require(keep(Path(path), input_row['sha256']) == input_row, 'all third producer/test inputs remain exact')
        require(set(third['binaries']) == set(UNIT_METHODS)|{'core-acceptance', 'service-acceptance'},
                'all eleven exact original executable products')
        for package in REUSED_PACKAGES:
            require(third['binaries'][package] == result['binaries'][package], 'first six binaries unchanged in third attempt')
        for index, package in enumerate(['spaceindex', 'spaceloader', 'torahops', 'core-acceptance', 'service-acceptance']):
            tagged = package.endswith('-acceptance')
            base_package = package.removesuffix('-acceptance')
            binary = THIRD_BUILD/'binaries'/(package+'.test')
            expected_argv = [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags='+(TAGS if tagged else ''),
                             '-o', str(binary), UNIT_METHODS[base_package][0]]
            command_row = third['commands'][index]
            require(command_row['argv'] == expected_argv and command_row['cwd'] == str(PREVIOUS_SOURCE/'heart') and
                    third['binaries'][package] == {'path': str(binary), 'file': keep(binary), 'acceptanceTags': tagged} and
                    historical_executable(binary), 'exact remaining production/tagged binary producer')
            label = ('compile-acceptance-'+base_package) if tagged else ('compile-production-'+package)
            keep(THIRD/'commands'/label/'original.log', command_row['logSHA256'])
            result['binaries'][package] = third['binaries'][package]
        require(third['goToolchain'] == prior['goToolchain'] and third['environment'] ==
                dict(prior['environment'], GOTMPDIR=str(THIRD_BUILD/'temporary'), TMPDIR=str(THIRD_BUILD/'temporary'),
                     PINKHA_CUTOVER_NATIVE_WORK=str(THIRD/'private'), GOWORK=str(PREVIOUS_SOURCE/'go.work'),
                     CGO_LDFLAGS='-L'+str(PREVIOUS_SOURCE/'heart/deps/libs/linux-arm64-musl')) and
                third['explicitNativeCompilerEnvironment'] == second['explicitNativeCompilerEnvironment'],
                'same third-producer toolchain and exactly qualified source/output environment changes')
        for index, package in enumerate(['anystorage', 'application', 'clipboard'], 5):
            label = 'unit-'+package
            methods = UNIT_METHODS[package][1]
            command_row = third['commands'][index]
            old_env = third['environment']
            expected_argv = [str(GO), 'tool', 'test2json', '-t', '-p', 'final-engine-'+label,
                old_env['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--', old_env['PINKHA_NATIVE_RUN_PYTHON'],
                '-B', str(OFFLINE), third['binaries'][package]['path'], '-test.v', '-test.count=1',
                '-test.timeout=540s', '-test.run=^('+'|'.join(methods)+')$']
            require(command_row['argv'] == expected_argv and command_row['cwd'] == str(PREVIOUS_SOURCE/'heart'),
                    'exact original selected methods, byte-pinned executable and isolated command')
            log = THIRD/'commands'/label/'original.log'; keep(log, command_row['logSHA256'])
            namespace_path = THIRD/'private/namespaces'/(label+'-namespace.json')
            namespace = read_json(namespace_path)
            namespace_row = keep(namespace_path, CLIPBOARD_NAMESPACE_SHA if package == 'clipboard' else
                                 third['nativeNamespaceProofs'][label]['file']['sha256'])
            require(namespace['interfaces'] == ['lo'] and namespace['externalRoutes'] == 0 and
                    namespace['parentNamespace'] == old_env['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    namespace['namespace'] != namespace['parentNamespace'] and type(namespace['pid']) is int and
                    namespace['pid'] > 1 and namespace['pid'] not in native_pids,
                    'actual original distinct isolated test process, without probing historical PID')
            native_pids.append(namespace['pid'])
            result['historicalNativeNamespaceProofs'][label] = {'proof': namespace, 'file': namespace_row}
            if package != 'clipboard':
                actual = test_events(log, methods)
                require(actual == third['actualTestEvents'][label] and
                        third['nativeNamespaceProofs'][label] == result['historicalNativeNamespaceProofs'][label],
                        'complete original run/pass and namespace receipts independently revalidated')
                result['historicalTestEvents'][label] = actual
                continue
            require(command_row['exitCode'] == 1 and command_row['processGroupAbsent'] and
                    command_row['forcedCleanup'] is False and command_row['cleanupErrors'] == command_row['signals'] == [] and
                    command_row['logSHA256'] == CLIPBOARD_FAILED_LOG_SHA, 'original clipboard package remains failed')
            keep(THIRD/'commands/unit-clipboard/started.json', '4551e85870ee91703ebd4edc0f813bf3c62c5ca8f6cc1efc71319eeac7c3ba45')
            keep(THIRD/'commands/unit-clipboard/result.json', '713de7646aca0c6c799449ca7f6a3cde8b826122461dd2b669089e0ddc2877e9')
            raw_events = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
            expected_all, expected_pass, expected_fail = [], [], [CLIPBOARD_CUT_METHOD]+[
                CLIPBOARD_CUT_METHOD+'/'+name for name in SUBTESTS[CLIPBOARD_CUT_METHOD]]
            retained_methods = [method for method in methods if method != CLIPBOARD_CUT_METHOD]
            for method in methods:
                names = [method]+[method+'/'+name for name in SUBTESTS.get(method, [])]
                expected_all.extend(names)
                if method != CLIPBOARD_CUT_METHOD:
                    expected_pass.extend(names)
            for action, selected in [('run', expected_all), ('pass', expected_pass), ('fail', expected_fail)]:
                require(sorted(event['Test'] for event in raw_events if event.get('Action') == action and event.get('Test')) == sorted(selected),
                        'exact original clipboard '+action+' inventory, including every failed event')
            require(not any(event.get('Action') == 'skip' for event in raw_events) and
                    sum(event.get('Action') == 'fail' and not event.get('Test') for event in raw_events) == 1 and
                    not any(event.get('Action') == 'pass' and not event.get('Test') for event in raw_events) and
                    len(expected_pass) == 11 and len(expected_fail) == 4, 'partial pass is never a successful package claim')
            result['historicalTestEvents']['unit-clipboard-passed-six'] = {'topLevelMethods': retained_methods,
                'events': {'run': sorted(expected_pass), 'pass': sorted(expected_pass)}, 'skips': 0, 'failures': 0,
                'qualificationScope': 'only these six unchanged method bodies; original package remains FAIL'}
            result['retainedFailedClipboardEvidence'] = {'receipt': str(THIRD/'receipt.json'), 'receiptSHA256': THIRD_SHA,
                'command': command_row, 'rawLog': keep(log), 'rawRunEvents': sorted(expected_all),
                'rawPassedEvents': sorted(expected_pass), 'rawFailedEvents': sorted(expected_fail),
                'packageStatus': 'FAIL', 'failedCommandIncludedAsPass': False,
                'completeMethodHelperAndProductionInputEquivalence': True, 'historicalProcessActions': 0,
                'originalBinary': third['binaries']['clipboard']}
        retained_events = [name for value in result['historicalTestEvents'].values() for name in value['events']['run']]
        require(len(retained_events) == len(set(retained_events)) == 42 and
                sum(len(value['topLevelMethods']) for value in result['historicalTestEvents'].values()) == 22,
                'exact42 retained passing events,22 parents, no completed test replay')
        result['historicalPassingTestEventCount'] = 42
        result['historicalSixBinaryInputEquivalence'] = result['historicalBinaryInputEquivalence']
        result['historicalBinaryInputEquivalence'] = {'productionFilesByteIdentical': True,
            'changedPackageSpecificTest': CLIPBOARD_TEST, 'changedPackageRebuilt': 'clipboard',
            'reusedPackages': sorted(set(third['binaries'])-{'clipboard'}), 'GoTestPrimarySource': keep(go_test_primary),
            'tenUnaffectedBinaryBytesUnchanged': True, 'oldClipboardBinaryRetainedForOnlySixUnchangedMethods': True}
        result['historicalCommandEvidence']['thirdProducer'] = {'receipt': str(THIRD/'receipt.json'), 'receiptSHA256': THIRD_SHA,
            'commands': third['commands'][:7], 'failedClipboardCommand': third['commands'][7], 'failedCommandIncludedAsPass': False}
        result['historicalCommandEvidence']['commands'] = prior['commands'][:5]+second['commands'][:2]+third['commands'][:7]
        result['historicalCommandEvidence']['newCommandsRequired'] = 15
        result['historicalCommandEvidence']['acceptedTestEventsFromThirdAttempt'] = 42
        fourth_reuse_expected = dict(result['historicalCommandEvidence'], recompiledOriginalBinaries=True,
                                     recompiledOriginalPackageNames=['clipboard'], unaffectedOriginalBinariesRecompiled=False)
        fourth = pinned_json(FOURTH/'receipt.json', FOURTH_SHA)
        keep(DEPENDENCY/'controls/qualify_final_engine_native_clipboard_continuation.py', FOURTH_CONTROLLER_SHA)
        require(fourth['status'] == 'FAIL' and fourth['errors'] == [{'type': 'RuntimeError',
                'message': 'owned command did not finish normally: unit-spaceindex'}] and
                fourth['completionErrors'] == [] and fourth['allOwnedGroupsPositivelyAbsent'] and
                fourth['allRecordedInputsUnchanged'] and fourth['completeNativeSourceUnchanged'] and
                fourth['completeOriginalProducerSourceUnchanged'] and fourth['completePreviousProducerSourceUnchanged'] and
                fourth['completeAdmittedPublicModuleUnchanged'] and
                fourth.get('actualFreshAccountRoots', 0) == fourth.get('actualFreshQualifiedAccountCopies', 0) == 0 and
                fourth['source'] == str(CLIPBOARD_SOURCE) and fourth['sourceReceiptSHA256'] == CLIPBOARD_SOURCE_RECEIPT_SHA and
                fourth['sourceManifest'] == clipboard_source['sourceManifest'] and fourth['sourceFileCount'] == 4952 and
                fourth['reusedCommandEvidence'] == fourth_reuse_expected and
                fourth['retainedTestEvents'] == result['historicalTestEvents'] and
                fourth['retainedNativeNamespaceProofs'] == result['historicalNativeNamespaceProofs'] and
                len(fourth['commands']) == 6 and normal_commands(fourth['commands'][:5]) and
                set(fourth['actualTestEvents']) == set(fourth['nativeNamespaceProofs']) ==
                    {'unit-clipboard-cut-undo', 'unit-core', 'unit-indexer', 'unit-service'},
                'exact fourth closed failure, completed compile and four complete passing commands')
        for path, input_row in fourth['immutableInputManifest'].items():
            require(keep(Path(path), input_row['sha256']) == input_row, 'all fourth producer/test inputs unchanged')
        require(set(fourth['binaries']) == set(third['binaries']), 'same eleven package identities')
        for package in set(third['binaries'])-{'clipboard'}:
            require(fourth['binaries'][package] == result['binaries'][package], 'all ten unaffected binary bytes remained exact')
        clipboard_binary = FOURTH_BUILD/'binaries/clipboard.test'
        require(fourth['commands'][0]['argv'] == [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                    '-o', str(clipboard_binary), UNIT_METHODS['clipboard'][0]] and
                fourth['commands'][0]['cwd'] == str(CLIPBOARD_SOURCE/'heart') and
                fourth['binaries']['clipboard'] == {'path': str(clipboard_binary), 'file': keep(clipboard_binary), 'acceptanceTags': False} and
                historical_executable(clipboard_binary), 'exact corrected Clipboard producer and executable')
        keep(FOURTH/'commands/compile-production-clipboard/original.log', fourth['commands'][0]['logSHA256'])
        result['binaries']['clipboard'] = fourth['binaries']['clipboard']
        require(fourth['goToolchain'] == prior['goToolchain'] and fourth['environment'] ==
                dict(prior['environment'], GOTMPDIR=str(FOURTH_BUILD/'temporary'), TMPDIR=str(FOURTH_BUILD/'temporary'),
                     PINKHA_CUTOVER_NATIVE_WORK=str(FOURTH/'private'), GOWORK=str(CLIPBOARD_SOURCE/'go.work'),
                     CGO_LDFLAGS='-L'+str(CLIPBOARD_SOURCE/'heart/deps/libs/linux-arm64-musl')) and
                fourth['explicitNativeCompilerEnvironment'] == second['explicitNativeCompilerEnvironment'],
                'same fourth producer toolchain and only admitted source/output environment locators')
        for relative, expected_row in FOURTH_UNIT_EVIDENCE.items():
            require(keep(FOURTH/relative, expected_row['sha256']) == expected_row,
                    'exact closed original public unit evidence bytes')
        labels = [('unit-clipboard-cut-undo', 'clipboard', [CLIPBOARD_CUT_METHOD]),
                  ('unit-core', 'core', UNIT_METHODS['core'][1]),
                  ('unit-indexer', 'indexer', UNIT_METHODS['indexer'][1]),
                  ('unit-service', 'service', UNIT_METHODS['service'][1]),
                  ('unit-spaceindex', 'spaceindex', UNIT_METHODS['spaceindex'][1])]
        for index, (label, package, methods) in enumerate(labels, 1):
            command_row = fourth['commands'][index]; old_env = fourth['environment']
            expected_argv = [str(GO), 'tool', 'test2json', '-t', '-p', 'final-engine-'+label,
                old_env['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--', old_env['PINKHA_NATIVE_RUN_PYTHON'], '-B', str(OFFLINE),
                fourth['binaries'][package]['path'], '-test.v', '-test.count=1', '-test.timeout=540s',
                '-test.run=^('+'|'.join(methods)+')$']
            require(command_row['argv'] == expected_argv and command_row['cwd'] == str(CLIPBOARD_SOURCE/'heart'),
                    'exact original executable, methods, production flags and OS isolation')
            started = read_json(FOURTH/'commands'/label/'started.json')
            closed = read_json(FOURTH/'commands'/label/'result.json')
            require(closed == command_row and started['argv'] == command_row['argv'] and
                    started['cwd'] == command_row['cwd'] and started['pid'] == command_row['pid'],
                    'original launch and positive closure belong to the same owned command; no PID probing')
            log = FOURTH/'commands'/label/'original.log'
            require(row(log)['sha256'] == command_row['logSHA256'], 'exact complete original unit log')
            namespace_path = FOURTH/'private/namespaces'/(label+'-namespace.json')
            namespace = read_json(namespace_path)
            require(namespace['interfaces'] == ['lo'] and namespace['externalRoutes'] == 0 and
                    namespace['parentNamespace'] == old_env['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    namespace['namespace'] != namespace['parentNamespace'] and type(namespace['pid']) is int and
                    namespace['pid'] > 1 and namespace['pid'] not in native_pids,
                    'historically observed distinct OS-isolated test process, without live probing')
            native_pids.append(namespace['pid'])
            result['historicalNativeNamespaceProofs'][label] = {'proof': namespace, 'file': row(namespace_path)}
            if package != 'spaceindex':
                actual = test_events(log, methods)
                require(actual == fourth['actualTestEvents'][label] and
                        fourth['nativeNamespaceProofs'][label] == result['historicalNativeNamespaceProofs'][label],
                        'complete original run/pass and namespace proof revalidated')
                result['historicalTestEvents'][label] = actual
                continue
            require(command_row['exitCode'] == 1 and command_row['processGroupAbsent'] and
                    command_row['forcedCleanup'] is False and command_row['cleanupErrors'] == command_row['signals'] == [] and
                    command_row['stopReason'] is None, 'original timed-out test package remains failed and closed')
            raw_events = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
            retained_methods = [method for method in methods if method != BOUND_METHOD]
            for action, selected in [('run', methods), ('pass', retained_methods), ('fail', [BOUND_METHOD])]:
                require(sorted(event['Test'] for event in raw_events if event.get('Action') == action and event.get('Test')) == sorted(selected),
                        'exact original spaceindex '+action+' inventory including timeout failure')
            require(len(retained_methods) == 2 and not any(event.get('Action') == 'skip' for event in raw_events) and
                    not any(event.get('Action') in ['pass', 'fail'] and not event.get('Test') for event in raw_events),
                    'only two completed methods qualify; original incomplete package never becomes a PASS')
            result['historicalTestEvents']['unit-spaceindex-passed-two'] = {'topLevelMethods': retained_methods,
                'events': {'run': sorted(retained_methods), 'pass': sorted(retained_methods)}, 'skips': 0, 'failures': 0,
                'qualificationScope': 'only these two unchanged method/helper bodies; original package remains FAIL'}
            result['retainedFailedSpaceindexEvidence'] = {'receipt': str(FOURTH/'receipt.json'), 'receiptSHA256': FOURTH_SHA,
                'command': command_row, 'rawLog': keep(log), 'rawRunEvents': sorted(methods),
                'rawPassedEvents': sorted(retained_methods), 'rawFailedEvents': [BOUND_METHOD], 'packageStatus': 'FAIL',
                'failedCommandIncludedAsPass': False, 'completeMethodHelperAndProductionInputEquivalence': True,
                'historicalProcessActions': 0, 'originalBinary': fourth['binaries']['spaceindex']}
        retained_events = [name for value in result['historicalTestEvents'].values() for name in value['events']['run']]
        require(len(retained_events) == len(set(retained_events)) == 88 and
                sum(len(value['topLevelMethods']) for value in result['historicalTestEvents'].values()) == 37,
                'exact88 retained passing events,37 parents and all51 subcases; no completed method replay')
        result['historicalPassingTestEventCount'] = 88
        result['historicalTenBinaryInputEquivalence'] = result['historicalBinaryInputEquivalence']
        result['historicalBinaryInputEquivalence'] = {'productionFilesByteIdentical': True,
            'changedPackageSpecificTest': FIXED_TEST, 'changedPackageRebuilt': 'spaceindex',
            'reusedPackages': sorted(set(fourth['binaries'])-{'spaceindex'}), 'GoTestPrimarySource': keep(go_test_primary),
            'tenUnaffectedBinaryBytesUnchanged': True, 'oldSpaceindexBinaryRetainedForOnlyTwoUnchangedMethods': True}
        result['historicalCommandEvidence'] = fourth_reuse_expected
        result['historicalCommandEvidence']['fourthProducer'] = {'receipt': str(FOURTH/'receipt.json'), 'receiptSHA256': FOURTH_SHA,
            'commands': fourth['commands'][:5], 'failedSpaceindexCommand': fourth['commands'][5], 'failedCommandIncludedAsPass': False}
        result['historicalCommandEvidence']['commands'] += fourth['commands'][:5]
        result['historicalCommandEvidence']['newCommandsRequired'] = 11
        result['historicalCommandEvidence']['acceptedTestEventsFromFourthAttempt'] = 46
        # These five failures and all96 passes are historical evidence. Only the
        # four torahops events may qualify the new producer, after its actual
        # compiler-selected dependency graph proves complete byte equivalence.
        fifth = pinned_json(FIFTH/'receipt.json', FIFTH_SHA)
        keep(DEPENDENCY/'controls/qualify_final_engine_native_spaceindex_bounded.py', FIFTH_CONTROLLER_SHA)
        require(fifth['status'] == 'FAIL' and fifth['completionErrors'] == [] and
                fifth['errors'] == [{'type': 'RuntimeError', 'message': 'owned command did not finish normally: fullspace-prepare'}] and
                fifth['allOwnedGroupsPositivelyAbsent'] is True and len(fifth['commands']) == 5 and
                normal_commands(fifth['commands'][:4]), 'exact fifth failure with four normal commands and no fabricated native pass')
        failed_fresh = fifth['commands'][4]
        require(failed_fresh['exitCode'] == 1 and failed_fresh['processGroupAbsent'] is True and
                not failed_fresh['forcedCleanup'] and failed_fresh['cleanupErrors'] == failed_fresh['signals'] == [] and
                failed_fresh['stopReason'] is None and failed_fresh['unreapedLeaderDuringGroupCleanup'] is True,
                'original fresh preparation assertion failure and positive owned closure remain separate')
        for flag in ['allRecordedInputsUnchanged', 'completeAdmittedPublicModuleUnchanged',
                     'completeOriginalProducerSourceUnchanged', 'completePreviousProducerSourceUnchanged',
                     'completeClipboardProducerSourceUnchanged', 'completeNativeSourceUnchanged',
                     'completeEffectiveOverlaySourceUnchanged']:
            require(fifth[flag] is True, 'exact fifth final source/producer audit: '+flag)
        require(fifth['source'] == str(source) and fifth['sourceManifest'] == json_source['sourceManifest'] and
                fifth['sourceReceiptSHA256'] == args.source_receipt_sha and
                fifth['reusedCommandEvidence']['commands'] == result['historicalCommandEvidence']['commands'] and
                fifth['retainedTestEvents'] == result['historicalTestEvents'] and
                fifth['unitScopeActualPass'] == {'affectedOriginalLifecycleParents': 6, 'newPassingEvents': 8,
                    'passEvents': 96, 'productionBuildTags': [], 'retainedPassingEvents': 88, 'runEvents': 96,
                    'skips': 0, 'subcases': 51, 'topLevelMethods': 45},
                'fifth exact source4 and96 prior production unit events')
        require(fifth['commands'][0]['argv'] == [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags=',
                '-overlay='+str(FIFTH/'source-overlay.json'), '-o', str(FIFTH_BUILD/'binaries/spaceindex.test'),
                UNIT_METHODS['spaceindex'][0]] and fifth['commands'][0]['cwd'] == str(PREVIOUS_SOURCE/'heart'),
                'original fifth source2 overlay compile identity')
        require(fifth['binaries']['spaceindex'] == {'path': str(FIFTH_BUILD/'binaries/spaceindex.test'),
                    'file': FIFTH_SPACEINDEX_BINARY, 'acceptanceTags': False} and
                keep(FIFTH_BUILD/'binaries/spaceindex.test') == FIFTH_SPACEINDEX_BINARY,
                'fifth spaceindex executable retained exactly')
        for name in set(fifth['binaries'])-{'spaceindex'}:
            require(fifth['binaries'][name] == result['binaries'][name], 'ten earlier original products remained exact')
        result['binaries']['spaceindex'] = fifth['binaries']['spaceindex']
        require(read_json(FIFTH/'source-overlay.json') == {'Replace': {
                str(PREVIOUS_SOURCE/CLIPBOARD_TEST): str(CLIPBOARD_SOURCE/CLIPBOARD_TEST),
                str(PREVIOUS_SOURCE/FIXED_TEST): str(source/FIXED_TEST)}}, 'exact fifth two-test overlay preserved')
        keep(FIFTH/'source-overlay.json', fifth['effectiveSourceOverlay']['fileIdentity']['sha256'])
        historical_methods = [('unit-spaceindex-bound', 'spaceindex', [BOUND_METHOD]),
                              ('unit-spaceloader', 'spaceloader', UNIT_METHODS['spaceloader'][1]),
                              ('unit-torahops', 'torahops', UNIT_METHODS['torahops'][1])]
        for index, (label, package, methods) in enumerate(historical_methods, 1):
            old_command = fifth['commands'][index]
            old_environment = fifth['environment']
            expected_argv = [str(GO), 'tool', 'test2json', '-t', '-p', 'final-engine-'+label,
                old_environment['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--', old_environment['PINKHA_NATIVE_RUN_PYTHON'],
                '-B', str(OFFLINE), fifth['binaries'][package]['path'], '-test.v', '-test.count=1',
                '-test.timeout=540s', '-test.run=^('+'|'.join(methods)+')$']
            require(old_command['argv'] == expected_argv and old_command['cwd'] == str(source/'heart'),
                    'exact historical selected methods and executable')
            old_log = FIFTH/'commands'/label/'original.log'
            keep(old_log, old_command['logSHA256'])
            observed_events = test_events(old_log, methods)
            require(observed_events == fifth['actualTestEvents'][label] and label not in result['historicalTestEvents'],
                    'original raw passing events and original receipt agree without overlap')
            result['historicalTestEvents'][label] = observed_events
            namespace_path = FIFTH/'private/namespaces'/(label+'-namespace.json')
            namespace_entry = fifth['nativeNamespaceProofs'][label]
            require(keep(namespace_path) == namespace_entry['file'] and read_json(namespace_path) == namespace_entry['proof'],
                    'exact retained namespace evidence; no historical process probe')
            proof = namespace_entry['proof']
            require(proof['interfaces'] == ['lo'] and proof['externalRoutes'] == 0 and
                    proof['parentNamespace'] == old_environment['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    proof['namespace'] != proof['parentNamespace'] and type(proof['pid']) is int and proof['pid'] > 1 and
                    proof['pid'] not in native_pids, 'original isolated namespace identity')
            native_pids.append(proof['pid'])
            result['historicalNativeNamespaceProofs'][label] = namespace_entry
        require(set(fifth['actualTestEvents']) == {item[0] for item in historical_methods},
                'no successful fresh native method appeared in the failed fifth attempt')
        for label, item in zip(['compile-production-spaceindex', 'unit-spaceindex-bound', 'unit-spaceloader',
                                'unit-torahops', 'fullspace-prepare'], fifth['commands']):
            keep(FIFTH/'commands'/label/'original.log', item['logSHA256'])
        require(failed_fresh['argv'][-1] == '-test.run=^('+FULLSPACE_NATIVE_METHODS['prepare']+')$' and
                failed_fresh['argv'][12] == fifth['binaries']['core-acceptance']['path'],
                'exact original failed fresh preparation, not a completed native obligation')
        historical_events = [name for value in result['historicalTestEvents'].values() for name in value['events']['run']]
        expected_old_units = [method for _, methods in UNIT_METHODS.values() for method in methods]
        expected_old_unit_events = expected_old_units+[method+'/'+child for method in expected_old_units for child in SUBTESTS.get(method, [])]
        require(len(historical_events) == len(set(historical_events)) == 96 and
                sorted(historical_events) == sorted(expected_old_unit_events), 'all96 exact original passing unit events preserved')
        result['historicalCommandEvidence']['commands'] += fifth['commands'][:4]
        require(len(result['historicalCommandEvidence']['commands']) == 23 and
                normal_commands(result['historicalCommandEvidence']['commands']), 'exact23 historical normal commands, excluding five failed commands')
        result['historicalCommandEvidence']['fifthProducer'] = {'receiptSHA256': FIFTH_SHA,
            'successfulCommands': fifth['commands'][:4], 'failedNativePreparation': failed_fresh,
            'failedCommandIncludedAsPass': False}
        result['historicalPassingTestEventCount'] = 96
        result['historicalIsolatedTestPIDCount'] = len(native_pids)
        require(len(native_pids) == 11, 'eleven observed historical namespace receipts; failed fresh receipt not invented')
        result['historicalBinaries'] = result['binaries']
        result['binaries'] = {}
        native_pids = []
        result['retainedTestEvents'] = {}
        result['retainedNativeNamespaceProofs'] = {}
        result['retainedPassingTestEventCount'] = 0
        retained_events = []
        result['originalFailedAttemptReceiptsPreserved'] = [PRIOR_SHA, SECONDARY_SHA, THIRD_SHA, FOURTH_SHA, FIFTH_SHA]

        keep(DEPENDENCY/'controls/install_go_mock.py', MODULE_INSTALLER_SHA)
        module_receipt = pinned_json(DEPENDENCY/'default-install1/receipt.json', args.module_receipt_sha)
        require(module_receipt['status'] == 'PASS_EXACT_PUBLIC_GO_MOCK_DEFAULT_ADMISSION_NOT_COMPILED_NOT_TESTED' and
                module_receipt['errors'] == module_receipt['completionErrors'] == [] and
                module_receipt['allRecordedInputsUnchanged'] and module_receipt['existingDefaultMetadataUnchanged'] and
                module_receipt['originalAcquiredModuleUnchanged'] and module_receipt['allThreeAbsentNamesExclusivelyInstalled'] and
                module_receipt['sourceFiles'] == 181 and module_receipt['sourceBytes'] == 439735 and
                module_receipt['module'] == str(MODULE_ROOT) and module_receipt['existingDefaultFilesOverwritten'] == 0 and
                module_receipt['compilerInvocations'] == module_receipt['nativeInvocations'] == module_receipt['testInvocations'] ==
                module_receipt['networkInvocations'] == module_receipt['childInvocations'] == 0,
                'actual exact offline dependency installation, no behavioural acceptance')
        require(module_receipt['immutableInputs'][str(DEPENDENCY/'controls/install_go_mock.py')]['sha256'] == MODULE_INSTALLER_SHA and
                module_receipt['acquisitionReceiptSHA256'] == '07d34e26cf77e685a4c8f62d75583a5aaaa969fac402363096a26cf6ce54b5bb',
                'reviewed installer and actual canonical acquisition chain')
        admitted_module = pinned_json(DEPENDENCY/'acquisition1/module-source-manifest.json', MODULE_MANIFEST_SHA)
        require(module_inventory() == admitted_module, 'every installed module byte and stated metadata before compile')
        for path, original_row in module_receipt['immutableInputs'].items():
            observed_row = keep(Path(path), original_row['sha256'])
            require(observed_row == {key: original_row[key] for key in ['bytes', 'sha256']}, 'public admission inputs remain exact')
        for value in module_receipt['installedFiles'].values():
            require(keep(Path(value['path'])) == {key: value[key] for key in ['bytes', 'sha256']}, 'installed ZIP/checksum bytes remain exact')
        result['publicModuleAdmission'] = {'receipt': str(DEPENDENCY/'default-install1/receipt.json'),
            'receiptSHA256': args.module_receipt_sha, 'manifestSHA256': MODULE_MANIFEST_SHA,
            'offlineTestNetworkPolicyChanged': False, 'sourceFiles': 181, 'sourceBytes': 439735}
        keep(GO, GO_SHA)
        for name, digest in GO_TOOLS.items():
            keep(GOROOT/'pkg/tool/linux_arm64'/name, digest)
        keep(FIXTURE, FIXTURE_SHA)
        keep(OFFLINE, OFFLINE_SHA)
        offline = pinned_json(OFFLINE_PROOF, OFFLINE_PROOF_SHA)
        require(offline['status'] == 'PASS_GENERATED_GRPC_AND_OFFLINE_PROCESS_CRASH_NOT_PEER_OR_APPLE' and
                offline['osNetworkIsolated'] is True and offline['newProcessReopen'] is True,
                'reuse already-qualified loopback-only private namespace runner')
        result['osIsolationReuse'] = {'runnerSHA256': OFFLINE_SHA, 'priorReceiptSHA256': OFFLINE_PROOF_SHA,
            'newNamespaceProofPerActualTestCommand': True, 'hostNetworkModified': False}
        require(current_cache_owner() == result['buildCacheOrigin']['physicalOwner'], 'same cache owner before fresh allocation baseline')
        cache_before = allocated(CACHE, transient=False)
        result['sharedCacheAllocatedBefore'] = cache_before
        environment = {key: value for key, value in os.environ.items()
            if not key.startswith(('GO', 'CGO_', 'PINKHA_', 'ANY_', 'LD_', 'DYLD_', 'SWIFT_', 'SWIFTPM_')) and key != 'PYTHONOPTIMIZE'}
        environment.update(GOWORK=str(source/'go.work'), GOROOT=str(GOROOT), GOTOOLCHAIN='local',
            GOENV='off', GOMAXPROCS='2', GOMEMLIMIT='2GiB', GOCACHE=str(CACHE_VIEW), GOMODCACHE='/root/go/pkg/mod',
            GOPROXY='off', GOSUMDB='off', CGO_ENABLED='1',
            CGO_LDFLAGS='-L'+str(source/'heart/deps/libs/linux-arm64-musl'),
            GOTMPDIR=str(build/'temporary'), TMPDIR=str(build/'temporary'), GOFLAGS='', GOEXPERIMENT='',
            PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0',
            PINKHA_CUTOVER_SHARED_FIXTURE=str(FIXTURE), PINKHA_CUTOVER_SHARED_FIXTURE_SHA256=FIXTURE_SHA,
            PINKHA_CUTOVER_PARENT_NET_NAMESPACE=os.readlink('/proc/self/ns/net'),
            PINKHA_CUTOVER_NATIVE_WORK=str(root/'private'))
        for name, executable in [('UNSHARE', 'unshare'), ('IP', 'ip')]:
            selected = shutil.which(executable)
            require(selected is not None, 'original namespace tool is required')
            selected = Path(selected).resolve(); keep(selected)
            environment['PINKHA_NATIVE_RUN_'+name] = str(selected)
        python = Path(sys.executable).resolve(); keep(python)
        environment['PINKHA_NATIVE_RUN_PYTHON'] = str(python)
        environment['PINKHA_CUTOVER_IP'] = environment['PINKHA_NATIVE_RUN_IP']
        result['environment'] = {key: value for key, value in environment.items()
            if key.startswith(('GO', 'CGO_', 'PINKHA_')) or key in ['TMPDIR', 'PYTHONDONTWRITEBYTECODE', 'GIT_OPTIONAL_LOCKS']}
        result['resourceAdmission'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        result['admissionMemAvailableBytes'] = memory_available()
        require(result['admissionMemAvailableBytes'] >= MEMORY_ADMISSION, 'fresh three-GiB available memory allocation')
        require(result['resourceAdmission']['/'] > result['resourcePolicy']['rootAdmissionBytes'] and
                result['resourceAdmission']['/mnt/development'] > result['resourcePolicy']['developmentAdmissionBytes'],
                'fresh reviewed native allocation unavailable')
        guard()
        location_changes = {'GOCACHE': str(CACHE_VIEW), 'GOTMPDIR': str(build/'temporary'), 'TMPDIR': str(build/'temporary'),
                            'PINKHA_CUTOVER_NATIVE_WORK': str(root/'private'),
                            'GOWORK': str(source/'go.work'),
                            'CGO_LDFLAGS': '-L'+str(source/'heart/deps/libs/linux-arm64-musl')}
        expected_environment = dict(prior['environment'], **location_changes)
        require(result['environment'] == expected_environment, 'identical original environment except the declared new cache origin, three output paths and two qualified source-copy locators')
        metadata_argv = [str(GO), 'env', '-json', 'GOVERSION', 'GOROOT', 'GOTOOLDIR',
            'GOOS', 'GOARCH', 'GOHOSTOS', 'GOHOSTARCH', 'CC', 'CXX', 'AR', 'CGO_ENABLED', 'GOMODCACHE', 'GOCACHE']
        require(prior['commands'][0]['argv'] == metadata_argv and prior['commands'][0]['cwd'] == str(ORIGINAL_SOURCE/'heart'),
                'exact original metadata observation')
        metadata = PRIOR/'commands/go-toolchain/original.log'
        observed = read_json(metadata)
        require(observed == prior['goToolchain']['actualEnvironment'], 'original toolchain log and original receipt agree')
        for key in ['CC', 'CXX', 'AR']:
            require(environment.get(key, observed[key]) == observed[key], 'incoming native compiler override differs: '+key)
            environment[key] = observed[key]
        result['explicitNativeCompilerEnvironment'] = {key: environment[key] for key in ['CC', 'CXX', 'AR']}
        require(observed['GOVERSION'] == 'go1.27.4' and observed['GOROOT'] == str(GOROOT) and
                observed['GOTOOLDIR'] == str(GOROOT/'pkg/tool/linux_arm64') and
                observed['GOOS'] == observed['GOHOSTOS'] == 'linux' and observed['GOARCH'] == observed['GOHOSTARCH'] == 'arm64' and
                observed['GOCACHE'] == str(HISTORICAL_CACHE) and observed['GOMODCACHE'] == '/root/go/pkg/mod' and
                observed['CGO_ENABLED'] == '1', 'actual qualified Go toolchain and placement')
        result['goToolchain'] = {'actualEnvironment': observed, 'driver': keep(GO, GO_SHA), 'nativeCompilers': {}}
        for key in ['CC', 'CXX', 'AR']:
            require(re.fullmatch(r'[A-Za-z0-9_./+-]+', observed[key]) is not None, 'one native compiler executable required')
            native_compiler = shutil.which(observed[key])
            require(native_compiler is not None, 'native compiler executable unavailable')
            path = Path(native_compiler).resolve()
            result['goToolchain']['nativeCompilers'][key] = {'path': str(path), 'file': keep(path)}
        require(result['goToolchain'] == prior['goToolchain'], 'same original driver and native compiler/linker inputs')
        result['goToolchainObservationReused'] = {'metadataReexecuted': False, 'originalReceiptSHA256': PRIOR_SHA}
        # The public baseline stays physical and unchanged. Two known test
        # corrections plus these five explicit backing files form one complete
        # effective4954 map; there is no new full source copy or alias fallback.
        draft = pinned_json(KV_PACKAGE/'source-draft2.json', KV_MANIFEST_SHA)
        require(draft['status'] == 'SOURCE_ONLY_FORMATTED_NOT_COMPILED_OR_RUN' and
                draft['baseSourceManifestSHA256'] == JSON_SOURCE_SHA and draft['files'] == KV_FILES and
                (draft['newTestMethods'], draft['newTestChildren'], draft['newTestEvents']) == (4, 10, 14),
                'exact source-reviewed positive empty-default-KV delta')
        keep(KV_PACKAGE/'gofmt-source-only-receipt.json', KV_FORMAT_SHA)
        require(draft['gofmtReceiptSHA256'] == KV_FORMAT_SHA and draft['actualDiagnosticSHA256'] == KV_DIAGNOSTIC_SHA,
                'canonical formatting and actual metadata diagnosis provenance')
        diagnostic = pinned_json(PARENT/'runtime5-missing-head-metadata4/receipt.json', KV_DIAGNOSTIC_SHA)
        require(diagnostic['defaultKeyValueProof']['positiveEmptyDefaultKVClassification'] is True and
                diagnostic['errors'] == diagnostic['completionErrors'] == [], 'actual strict empty-default-KV diagnosis')
        keep(KV_PACKAGE/'go_unit_exec.py', UNIT_EXEC_SHA)
        for relative, digest in {**GO_OVERLAY_PRIMARY, **GO_EXEC_PRIMARY}.items():
            keep(GOROOT/relative, digest)
        effective_overlay = {str(PREVIOUS_SOURCE/CLIPBOARD_TEST): str(CLIPBOARD_SOURCE/CLIPBOARD_TEST),
                             str(PREVIOUS_SOURCE/FIXED_TEST): str(source/FIXED_TEST)}
        effective_expected = dict(expected)
        for relative, item in KV_FILES.items():
            require(expected.get(relative) == item['before'], 'exact original KV delta before-image')
            backing = KV_PACKAGE/'overlay'/relative
            require(keep(backing) == item['after'], 'exact formatted KV source backing bytes')
            if item['before'] is None:
                require(not os.path.lexists(PREVIOUS_SOURCE/relative) and not os.path.lexists(source/relative),
                        'new virtual Go source member is absent from every physical baseline')
            effective_overlay[str(PREVIOUS_SOURCE/relative)] = str(backing)
            effective_expected[relative] = item['after']
        require(len(effective_overlay) == 7 and len(effective_expected) == 4954 and
                sum(item['bytes'] for item in effective_expected.values()) == 141942211,
                'exact seven backing substitutions and effective4954 complete source')
        effective = dict(previous_expected)
        effective[CLIPBOARD_TEST] = keep(CLIPBOARD_SOURCE/CLIPBOARD_TEST)
        effective[FIXED_TEST] = keep(source/FIXED_TEST)
        for relative, item in KV_FILES.items():
            effective[relative] = keep(KV_PACKAGE/'overlay'/relative)
        require(effective == effective_expected, 'entire effective source2 overlay equals source4 plus exactly five declared files')
        # Admit the sixth actual FAIL without replaying its metadata command.
        # Its sole failed compile supplied no method or account acceptance.
        sixth = pinned_json(SIXTH/'receipt.json', SIXTH_SHA)
        keep(SIXTH_CONTROLLER, SIXTH_CONTROLLER_SHA)
        require(sixth['status'] == 'FAIL' and sixth['errors'] == [
                    {'type': 'RuntimeError', 'message': 'owned command did not finish normally: unit-anystorage'}] and
                sixth['completionErrors'] == [] and sixth['allOwnedGroupsPositivelyAbsent'] is True and
                sixth['actualTestEvents'] == {} and sixth.get('actualFreshAccountRoots') is None and
                sixth.get('actualFreshQualifiedAccountCopies') is None and sixth['retainedAccountOpens'] == 0 and
                sixth['retainedPassingTestEventCount'] == 4 and len(sixth['commands']) == 2 and
                normal_commands(sixth['commands'][:1]) and sixth['commands'][1]['exitCode'] == 1 and
                sixth['commands'][1]['processGroupAbsent'] is True and sixth['commands'][1]['forcedCleanup'] is False and
                sixth['commands'][1]['cleanupErrors'] == sixth['commands'][1]['signals'] == [] and
                sixth['commands'][1]['stopReason'] is None,
                'exact original metadata success and first-package compile failure; no test/account acceptance')
        require(all(sixth.get(key) is True for key in [
                    'completeNativeSourceUnchanged', 'completeOriginalProducerSourceUnchanged',
                    'completePreviousProducerSourceUnchanged', 'completeClipboardProducerSourceUnchanged',
                    'completeEffectiveOverlaySourceUnchanged', 'completeAdmittedPublicModuleUnchanged',
                    'allRecordedInputsUnchanged']) and
                sixth['immutableInputManifest'][str(SIXTH_CONTROLLER)]['sha256'] == SIXTH_CONTROLLER_SHA and
                sixth['sourceManifest']['sha256'] == JSON_SOURCE_SHA and
                sixth['goToolchain'] == result['goToolchain'] and
                sixth['explicitNativeCompilerEnvironment'] == result['explicitNativeCompilerEnvironment'],
                'original physical/effective source and exact driver/native compiler attribution remain explicit')
        for command_index, command_name in enumerate(['metadata-torahops-dependencies', 'unit-anystorage']):
            command_root = SIXTH/'commands'/command_name
            command_row = sixth['commands'][command_index]
            require(pinned_json(command_root/'result.json', keep(command_root/'result.json')['sha256']) == command_row,
                    'both original completed command journals remain exact; no historical PID action')
            require(keep(command_root/'original.log')['sha256'] == command_row['logSHA256'],
                    'original metadata and compiler-failure logs unchanged')
        require(sixth['commands'][1]['logSHA256'] == '739b8c8ca0f543efa1d8e97cea5b551189b1025a5df462e8d95772148661b7a0',
                'exact diagnostic before source correction')
        original_effective = pinned_json(SIXTH/'effective-source-manifest.json', sixth['effectiveSourceManifest']['sha256'])
        original_overlay = pinned_json(SIXTH/'source-overlay.json', sixth['effectiveSourceOverlay']['fileIdentity']['sha256'])
        require(original_effective == effective_expected and original_overlay == {'Replace': effective_overlay} and
                sixth['effectiveSourceOverlay']['replace'] == effective_overlay and
                sixth['effectiveSourceManifest'] == keep(SIXTH/'effective-source-manifest.json'),
                'entire original4954 effective source and seven backing locators before the one test override')
        correction_manifest = pinned_json(UPSERT_PACKAGE/'source-fixture-correction-v2.json', UPSERT_MANIFEST_SHA)
        require(correction_manifest['files'] == {UPSERT_TEST: {'before': KV_FILES[UPSERT_TEST]['after'], 'after': UPSERT_FIXED}} and
                correction_manifest['actualNative6Failure']['sha256'] == SIXTH_SHA and
                correction_manifest['actualCompilerLog']['sha256'] == sixth['commands'][1]['logSHA256'] and
                correction_manifest['productionChanges'] == 0 and correction_manifest['deletedBytes'] == 3 and
                correction_manifest['allFourMethodsTenSubcasesAndAssertionsUnchanged'] is True and
                correction_manifest['baseEffectiveSourceManifest']['sha256'] == sixth['effectiveSourceManifest']['sha256'],
                'exact one-test correction and original actual failure provenance')
        api = Path('/root/go/pkg/mod/github.com/anyproto/any-store@v1.0.3/collection.go')
        require(keep(api, '31b49656d9ad9257df190874d01b6861de478b16e3db3b1c74771178275141c0')['bytes'] == 20854 and
                diagnostic['originalInputsBefore'][str(api)]['sha256'] == keep(api)['sha256'],
                'original source-qualified single-error Collection.UpsertOne API')
        corrected_test = UPSERT_PACKAGE/'overlay'/UPSERT_TEST
        require(keep(corrected_test) == UPSERT_FIXED, 'exact corrected test bytes')
        before_test = public_bytes(KV_PACKAGE/'overlay'/UPSERT_TEST)
        after_test = public_bytes(corrected_test)
        old_assignment = b'\t\t\t\t_, err := f.heads.UpsertOne('
        new_assignment = b'\t\t\t\terr := f.heads.UpsertOne('
        require(before_test.count(old_assignment) == after_test.count(new_assignment) == 1 and
                before_test.replace(old_assignment, new_assignment) == after_test and
                after_test.replace(new_assignment, old_assignment) == before_test,
                'exact three-byte fixture-only inverse; all method bodies and assertions otherwise unchanged')
        effective_overlay[str(PREVIOUS_SOURCE/UPSERT_TEST)] = str(corrected_test)
        effective_expected[UPSERT_TEST] = UPSERT_FIXED
        require(len(effective_expected) == 4954 and len(effective_overlay) == 7 and
                sum(item['bytes'] for item in effective_expected.values()) == 141942208 and
                {name for name in effective_expected if effective_expected[name] != original_effective[name]} == {UPSERT_TEST},
                'one corrected test and all4953 other effective members unchanged; no full source copy')
        result['upsertSourceCorrection'] = {'manifest': keep(UPSERT_PACKAGE/'source-fixture-correction-v2.json'),
            'originalFailedReceipt': {'path': str(SIXTH/'receipt.json'), 'sha256': SIXTH_SHA},
            'originalEffectiveSourceManifest': keep(SIXTH/'effective-source-manifest.json'),
            'originalOverlayFile': keep(SIXTH/'source-overlay.json'), 'originalControllerSHA256': SIXTH_CONTROLLER_SHA,
            'testPath': UPSERT_TEST, 'before': KV_FILES[UPSERT_TEST]['after'], 'after': UPSERT_FIXED,
            'exactThreeByteInverse': True, 'otherEffectiveFilesUnchanged': 4953,
            'productionFilesChangedByCorrection': 0, 'originalFailedCompileCommand': sixth['commands'][1],
            'failedCompileIncludedAsPass': False, 'testsAcceptedFromSixthAttempt': 0,
            'eventsRequiredAfterSixthAttempt': 113, 'newEventsStillRequired': 97, 'historicalProcessActions': 0}
        result['originalFailedAttemptReceiptsPreserved'] = [PRIOR_SHA, SECONDARY_SHA, THIRD_SHA, FOURTH_SHA, FIFTH_SHA, SIXTH_SHA, SEVENTH_SHA]
        overlay_file = root/'source-overlay.json'
        save(overlay_file, {'Replace': effective_overlay})
        effective_manifest = root/'effective-source-manifest.json'
        save(effective_manifest, effective_expected)
        result['effectiveSourceManifest'] = keep(effective_manifest)
        result['effectiveSourceOverlay'] = {'file': str(overlay_file), 'fileIdentity': keep(overlay_file),
            'replace': effective_overlay, 'physicalBuildSource': str(PREVIOUS_SOURCE),
            'physicalBuildSourceManifestSHA256': PREVIOUS_SOURCE_SHA, 'source3ManifestSHA256': CLIPBOARD_SOURCE_SHA,
            'source4ManifestSHA256': JSON_SOURCE_SHA, 'effectiveSourceManifest': result['effectiveSourceManifest'],
            'effectiveFiles': 4954, 'effectiveBytes': 141942208, 'newPhysicalWholeSourceCopy': False,
            'productionSourceFilesOverlaid': True, 'moduleOrCgoInputsOverlaid': False,
            'newGoFilesProvidedByOriginalReadDirOverlaySemantics': 2,
            'GoPrimarySourcePins': {**GO_OVERLAY_PRIMARY, **GO_EXEC_PRIMARY}, 'cacheHitAssumed': False}
        result['positiveEmptyDefaultKVSource'] = {'sourceManifestSHA256': KV_MANIFEST_SHA,
            'formatReceiptSHA256': KV_FORMAT_SHA, 'actualDiagnosticSHA256': KV_DIAGNOSTIC_SHA,
            'objectReadinessExclusionsWithoutPositiveProof': False, 'newTestParents': 4, 'newTestSubcases': 10,
            'publicReadinessWireSchemaChanged': False, 'witnessRetainedInNativeSnapshotEqualityAndGeneration': True}
        impact = {}
        for package, chain in IMPACT_CHAINS.items():
            entries = []
            for relative, imported in chain:
                current = keep(PREVIOUS_SOURCE/relative)
                require(current == previous_expected[relative] == expected[relative], 'exact unchanged import-chain source')
                text = public_bytes(PREVIOUS_SOURCE/relative).decode('utf-8')
                require('//go:build' not in text.split('package ', 1)[0] and not relative.endswith('_test.go') and
                        ('"'+imported+'"') in text, 'original unconditional production import edge')
                entries.append({'source': relative, 'file': current, 'imports': imported})
            impact[package] = entries
        require(set(impact) == set(UNIT_METHODS)-{'torahops'} and impact['anystorage'] == impact['indexer'] == [],
                'eight affected selected packages, including the two directly modified packages')
        result['productionSourceImpact'] = {'changedProductionPackages': [
            'github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage',
            'github.com/anyproto/anytype-heart/pkg/lib/pinkha/torahindexcontract',
            'github.com/anyproto/anytype-heart/core/indexer'], 'affectedUnitImportChains': impact,
            'affectedPreviouslyPassingEventsToExecuteAgain': 90,
            'affectedOldEventsRetainedFromSeventhAfterSourceCompletion': 2,
            'historicalTorahopsEquivalenceNotYetProved': True}
        build_environment = dict(environment, GOWORK=str(PREVIOUS_SOURCE/'go.work'),
                                 CGO_LDFLAGS='-L'+str(PREVIOUS_SOURCE/'heart/deps/libs/linux-arm64-musl'))
        recorded_build_environment = {key: value for key, value in build_environment.items()
            if key.startswith(('GO', 'CGO_', 'PINKHA_')) or key in ['TMPDIR', 'PYTHONDONTWRITEBYTECODE', 'GIT_OPTIONAL_LOCKS']}
        require(recorded_build_environment == dict(fifth['overlayBuildEnvironment'], GOCACHE=str(CACHE_VIEW), GOTMPDIR=str(build/'temporary'),
                TMPDIR=str(build/'temporary'), PINKHA_CUTOVER_NATIVE_WORK=str(root/'private')) and
                {key: build_environment[key] for key in ['CC', 'CXX', 'AR']} == fifth['explicitNativeCompilerEnvironment'],
                'same source2 build locators and verified original tools except the declared cache origin and new owned output paths')
        result['overlayBuildEnvironment'] = recorded_build_environment
        require(recorded_build_environment == dict(sixth['overlayBuildEnvironment'], GOCACHE=str(CACHE_VIEW), GOTMPDIR=str(build/'temporary'),
                    TMPDIR=str(build/'temporary'), PINKHA_CUTOVER_NATIVE_WORK=str(root/'private')) and
                {key: build_environment[key] for key in ['CC', 'CXX', 'AR']} == sixth['explicitNativeCompilerEnvironment'],
                'actual retained graph toolchain/environment equivalent apart from the declared cache origin and new owned outputs')
        graph_log = SIXTH/'commands/metadata-torahops-dependencies/original.log'
        metadata_command = sixth['commands'][0]
        require(metadata_command['argv'] == [str(GO), 'list', '-deps', '-test', '-json', '-mod=readonly', '-tags=',
                    '-overlay='+str(SIXTH/'source-overlay.json'), UNIT_METHODS['torahops'][0]] and
                metadata_command['cwd'] == str(PREVIOUS_SOURCE/'heart') and
                keep(graph_log) == sixth['torahopsDependencyProof']['metadataFile'],
                'exact original successful offline metadata command and complete output')
        result['torahopsDependencyProof'] = unaffected_torahops_graph(graph_log, effective_expected)
        require(result['torahopsDependencyProof'] == sixth['torahopsDependencyProof'] and
                UPSERT_TEST not in result['torahopsDependencyProof']['workspaceInputMembers'],
                'same complete actual dependency proof; changed test is absent from every retained input')
        for relative, observed_input in result['torahopsDependencyProof']['workspaceInputMembers'].items():
            require(keep(PREVIOUS_SOURCE/relative) == observed_input == effective_expected[relative] == original_effective[relative],
                    'all227 actual retained workspace inputs are still exact')
        result['retainedMetadataCommand'] = metadata_command
        result['retainedMetadataProof'] = {'receipt': str(SIXTH/'receipt.json'), 'receiptSHA256': SIXTH_SHA,
            'originalLog': {'path': str(graph_log), **keep(graph_log)},
            'originalEffectiveSourceManifest': sixth['effectiveSourceManifest'],
            'changedTestExcludedFromCompleteDependencyGraph': True, 'graphReexecuted': False,
            'newProcesses': 0, 'historicalProcessActions': 0, 'currentWorkspaceInputsEqual': True}
        result['productionSourceImpact']['historicalTorahopsEquivalenceNotYetProved'] = False
        result['retainedTestEvents'] = {'unit-torahops': result['historicalTestEvents']['unit-torahops']}
        result['retainedNativeNamespaceProofs'] = {'unit-torahops': result['historicalNativeNamespaceProofs']['unit-torahops']}
        result['retainedCurrentProducerBinary'] = {'torahops': result['historicalBinaries']['torahops']}
        result['retainedCurrentProducerCommand'] = fifth['commands'][3]
        retained_events = list(result['retainedTestEvents']['unit-torahops']['events']['run'])
        require(len(retained_events) == 4, 'exact four graph-qualified historical events; no other current-producer reuse')
        result['retainedPassingTestEventCount'] = 4
        new_events = list(KV_METHODS)+[parent+'/'+child for parent in KV_METHODS for child in SUBTESTS.get(parent, [])]
        require(len(new_events) == len(set(new_events)) == 14 and not set(new_events)&set(all_expected_events),
                'four new parents and ten new subcases are distinct from all original103 obligations')
        all_expected_events += new_events
        require(len(all_expected_events) == len(set(all_expected_events)) == 117, 'complete original103 plus explicit14 new obligations')

        # The failed seventh attempt is never promoted. Its sixteen completed
        # anystorage events require the separately completed full source audit.
        keep(SEVENTH_CONTROLLER, SEVENTH_CONTROLLER_SHA)
        keep(SEVENTH_AUDIT_CONTROLLER, SEVENTH_AUDIT_CONTROLLER_SHA)
        seventh = pinned_json(SEVENTH/'receipt.json', SEVENTH_SHA)
        source_completion = pinned_json(SEVENTH_AUDIT/'receipt.json', args.source_completion_sha)
        require(keep(SEVENTH/'receipt.json') == {'bytes': 313517, 'sha256': SEVENTH_SHA} and
                keep(SEVENTH_AUDIT/'receipt.json') == {'bytes': 2444, 'sha256': SEVENTH_AUDIT_SHA},
                'exact original failed attempt and separate completed source audit')
        require(seventh['status'] == 'FAIL' and seventh['errors'] == seventh['completionErrors'] ==
                [{'type': 'RuntimeError', 'message': 'owned native product and compiler temporary allocation cap'}] and
                seventh['allOwnedGroupsPositivelyAbsent'] is True and len(seventh['commands']) == 2 and
                seventh['binaries'] == {} and set(seventh['actualTestEvents']) == {'unit-anystorage'} and
                not seventh.get('actualFreshAccountRoots') and not seventh.get('actualFreshQualifiedAccountCopies'),
                'two closed original commands; failed application and all missing fresh phases remain unaccepted')
        require(seventh['sampledBuildPeakBytes'] == 807120305 and seventh['sampledSharedCacheGrowthPeakBytes'] == 503439360 and
                seventh['resourcePolicy']['ownedBuildCapBytes'] == 768*MIB and
                seventh['resourcePolicy']['sharedCacheGrowthCapBytes'] == 512*MIB and
                BUILD_CAP == 800*MIB and CACHE_GROWTH_CAP == 64*MIB,
                'finite measured-link successor policy; stricter new cache growth is a safety cap, not a cache-hit claim')
        require(source_completion['status'] ==
                'PASS_NATIVE7_SOURCE_COMPLETION_AND_GENERATED_SCRATCH_INVENTORY_NOT_NATIVE117' and
                source_completion['protocol'] == 'pinkha-native7-completion-audit-v1' and
                source_completion['originalFailedReceipt'] ==
                    {'bytes': 313517, 'path': str(SEVENTH/'receipt.json'), 'sha256': SEVENTH_SHA} and
                source_completion['originalFailedReceiptUnmodified'] is True and
                source_completion['allSourceAndHistoricalCustodyInputsUnchanged'] is True and
                source_completion['retainedTorahopsFourSourceGraphRechecked'] is True and
                source_completion['futureNative117OrSwiftAcceptance'] is False and
                source_completion['errors'] == source_completion['completionErrors'] == [] and
                all(source_completion[name] == 0 for name in
                    ['children', 'compilerInvocations', 'nativeInvocations', 'testInvocations',
                     'accountFilesRead', 'retirements', 'archiveOrRestoreOperations', 'historicalProcessActions']),
                'source-completion audit has no test replay or aggregate native acceptance')
        require(source_completion['sourceCompletion'] ==
                {'physicalSourceFiles': {'1': 4952, '2': 4952, '3': 4952, '4': 4952},
                 'effectiveSourceFiles': 4954, 'effectiveSourceManifest': result['effectiveSourceManifest'],
                 'immutableInputCount': 409, 'installedModuleFiles': 181, 'historicalArchiveFiles': 12} and
                seventh['effectiveSourceManifest'] == result['effectiveSourceManifest'] and
                seventh['effectiveSourceOverlay']['replace'] == effective_overlay and
                seventh['sourceReceiptSHA256'] == args.source_receipt_sha and
                seventh['goToolchain'] == result['goToolchain'] and
                seventh['explicitNativeCompilerEnvironment'] == result['explicitNativeCompilerEnvironment'] and
                seventh['historicalBinaryCustody'] == result['historicalBinaryCustody'] and
                seventh['torahopsDependencyProof'] == result['torahopsDependencyProof'],
                'same complete source, module, compiler, historical bytes and actual dependency proof')
        require(recorded_build_environment == dict(seventh['overlayBuildEnvironment'],
                GOCACHE=str(CACHE_VIEW), GOTMPDIR=str(build/'temporary'), TMPDIR=str(build/'temporary'),
                PINKHA_CUTOVER_NATIVE_WORK=str(root/'private')),
                'exact original anystorage build environment apart from the declared cache origin and new owned output roots')
        audit_inputs_path = SEVENTH_AUDIT/'admitted-inputs.json'
        require(keep(audit_inputs_path) == source_completion['admittedInputs'] ==
                {'bytes': 245222, 'sha256': '34cbcbc9cd80cb691e771cd8b794a9a5e0a6a415e0cdc4e3c9656fbcc4670416'},
                'exact full source audit input ledger')
        audited_inputs = read_json(audit_inputs_path)
        require(len(seventh['immutableInputManifest']) == 409, 'all original seventh-attempt inputs')
        for input_path, observed_input in seventh['immutableInputManifest'].items():
            require(keep(Path(input_path), observed_input['sha256']) == observed_input,
                    'every seventh-attempt source and evidence input remains byte-exact')
            if input_path not in historical_custody.paths:
                require({name: audited_inputs[input_path][name] for name in ['bytes', 'sha256']} == observed_input,
                        'source-completion audit covers the same physical input')
        retained_command = seventh['commands'][0]
        failed_application = seventh['commands'][1]
        require(normal_commands([retained_command]) and failed_application['exitCode'] == -15 and
                failed_application['forcedCleanup'] is True and failed_application['signals'] == [15] and
                failed_application['cleanupErrors'] == [] and failed_application['processGroupAbsent'] is True and
                failed_application['stopReason'] == 'owned native product and compiler temporary allocation cap',
                'one normal retained command; interrupted application compile stays failed')
        anystorage_methods = list(UNIT_METHODS['anystorage'][1])+list(KV_METHODS)
        anystorage_selector = '^('+'|'.join(anystorage_methods)+')$'
        require(retained_command['argv'] == [str(GO), 'test', '-json', '-count=1', '-timeout=540s',
                '-run='+anystorage_selector, '-vet=off', '-mod=readonly', '-p', '1', '-tags=',
                '-overlay='+str(SEVENTH/'source-overlay.json'),
                '-exec='+environment['PINKHA_NATIVE_RUN_PYTHON']+' -B '+str(KV_PACKAGE/'go_unit_exec.py'),
                UNIT_METHODS['anystorage'][0]] and retained_command['cwd'] == str(PREVIOUS_SOURCE/'heart'),
                'exact original test selection, offline wrapper and physical source2 build location')
        original_started = None
        for command_index, command_label in enumerate(['unit-anystorage', 'unit-application']):
            command_directory = SEVENTH/'commands'/command_label
            terminal = read_json(command_directory/'result.json')
            started_record = read_json(command_directory/'started.json')
            require(terminal == seventh['commands'][command_index] and
                    started_record['pid'] == terminal['pid'] and started_record['argv'] == terminal['argv'] and
                    started_record['cwd'] == terminal['cwd'], 'original start and terminal journals correlate')
            for filename in ['result.json', 'started.json', 'original.log']:
                keep(command_directory/filename)
            require(keep(command_directory/'original.log')['sha256'] == terminal['logSHA256'],
                    'exact original command log')
            if command_index == 0:
                original_started = keep(command_directory/'started.json')
            else:
                require(keep(command_directory/'original.log')['bytes'] == 0, 'no unaccepted application test output')
        original_unit_log = SEVENTH/'commands/unit-anystorage/original.log'
        require(keep(original_unit_log) == {'bytes': 18615,
                'sha256': '038d40dfaff67083f1c7ee08d4e3194d103340b6cf4af56cc24a57816c768c3f'},
                'actual successful sixteen-event raw stream')
        retained_log = root/'retained-anystorage-original.log'
        with retained_log.open('xb') as stream:
            stream.write(public_bytes(original_unit_log, 128*1024)); stream.flush(); os.fsync(stream.fileno())
        require(keep(retained_log) == keep(original_unit_log), 'owned exact log copy; original NOATIME bytes retained')
        observed_anystorage = test_events(retained_log, anystorage_methods)
        require(observed_anystorage == seventh['actualTestEvents']['unit-anystorage'] and
                len(observed_anystorage['topLevelMethods']) == 6 and
                len(observed_anystorage['events']['run']) == 16, 'six original parents and ten subcases, no replay')
        original_execution_path = SEVENTH/'private/unit-executions/unit-anystorage.json'
        original_namespace_path = SEVENTH/'private/namespaces/unit-anystorage-namespace.json'
        execution = read_json(original_execution_path)
        namespace = read_json(original_namespace_path)
        require(keep(original_execution_path) == seventh['temporaryUnitExecutions']['unit-anystorage']['file'] and
                keep(original_namespace_path) == seventh['nativeNamespaceProofs']['unit-anystorage']['file'] and
                execution == seventh['temporaryUnitExecutions']['unit-anystorage']['proof'] and
                namespace == seventh['nativeNamespaceProofs']['unit-anystorage']['proof'] and
                execution['protocol'] == 'pinkha-go-temporary-unit-exec-v1' and execution['phase'] == 'unit-anystorage' and
                execution['shimSHA256'] == UNIT_EXEC_SHA and execution['controllerOwnedGroup'] is True and
                execution['descriptorRetainedThroughOriginalNamespaceRunner'] is True and execution['signalsSent'] == 0 and
                execution['owner']['pid'] == execution['owner']['pgid'] == execution['owner']['sid'] == retained_command['pid'] and
                execution['self']['pgid'] == execution['self']['sid'] == retained_command['pid'] and
                execution['ownerJournalSHA256'] == original_started['sha256'] and
                execution['workingDirectory'] == str(PREVIOUS_SOURCE/'heart/space/spacecore/storage/anystorage') and
                execution['executable']['bytes'] == 50174912 and execution['executable']['sha256'] ==
                    'feea045624019005be5609c4f62b736ce2820d6aa50467a2cf503ba6fd692750' and
                namespace['pid'] == execution['pid'] and namespace['interfaces'] == ['lo'] and namespace['externalRoutes'] == 0 and
                namespace['parentNamespace'] == environment['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                namespace['namespace'] != namespace['parentNamespace'],
                'original retained executable, owner and OS namespace evidence without historical PID or binary reads')
        audit_event_path = SEVENTH_AUDIT/'retained-anystorage-evidence.json'
        require(keep(audit_event_path) == source_completion['retainedAnystorageEvidence'] ==
                {'bytes': 3086, 'sha256': '47a659f724e4a2147773862a73d9c704dd2278cc3b65962c6d853062553266b0'},
                'exact separately audited original anystorage event evidence')
        audited_events = read_json(audit_event_path)
        require(audited_events == {'events': observed_anystorage['events']['run'], 'parents': 6, 'subcases': 10,
                'runEvents': 16, 'passEvents': 16, 'skips': 0, 'failedApplicationCommandStillFailed': True,
                'ownedCommand': retained_command, 'executionFile': keep(original_execution_path),
                'namespaceFile': keep(original_namespace_path)}, 'all audit event and ownership joins')
        result['retainedTestEvents']['unit-anystorage'] = observed_anystorage
        result['retainedNativeNamespaceProofs']['unit-anystorage'] = seventh['nativeNamespaceProofs']['unit-anystorage']
        result['retainedAnystorageCommand'] = retained_command
        result['retainedAnystorageExecution'] = seventh['temporaryUnitExecutions']['unit-anystorage']
        result['seventhAttemptSourceCompletion'] = {'originalFailedReceipt': {'path': str(SEVENTH/'receipt.json'),
            **keep(SEVENTH/'receipt.json')}, 'auditReceipt': {'path': str(SEVENTH_AUDIT/'receipt.json'),
            **keep(SEVENTH_AUDIT/'receipt.json')}, 'auditController': keep(SEVENTH_AUDIT_CONTROLLER),
            'auditInputLedger': keep(audit_inputs_path), 'auditedAnystorageEvidence': keep(audit_event_path),
            'originalFailedApplicationCommand': failed_application, 'originalFailurePromoted': False,
            'completeEffectiveSourceAndToolchainEqual': True, 'sameExecutedProductionAndTestInputs': True,
            'retainedEvents': 16, 'retainedParents': 6, 'retainedSubcases': 10,
            'anystorageReplayed': False, 'historicalProcessActions': 0}
        retained_events = [name for value in result['retainedTestEvents'].values() for name in value['events']['run']]
        require(len(retained_events) == len(set(retained_events)) == 20 and
                set(result['retainedTestEvents']) == {'unit-torahops', 'unit-anystorage'},
                'exact four graph-qualified plus sixteen source-audited retained events')
        result['retainedPassingTestEventCount'] = 20

        origin_checkpoint()
        result['plainCacheOriginBeforeCommands'] = cache_origin.verify_before()
        cache_origin_before = True
        result['failedNative10LowerBeforeCommands'] = failed_lower.verify_before()
        failed_lower_before = True
        copy_summary = failed_lower.summary()
        require(copy_summary['schema'] == 'pinkha-failed-native10-ordinary-copy-lower-reuse-v1' and
                copy_summary['status'] == 'BEFORE_VERIFIED' and copy_summary['failures'] == [] and
                copy_summary['root'] == '/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1' and
                copy_summary['sourceRoot'] == '/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper' and
                copy_summary['sourceRootOwner'] == [2064, 185102, 16832, 0, 0],
                'separate original source and qualified actual ordinary-copy destination')
        failed_lower_binding = dict(failed_lower_pins, root=copy_summary['root'],
                                    rootOwner=list(copy_summary['rootOwner']))
        cache_tools = {
            'driver': {'path': str(GO), **keep(GO, GO_SHA)},
            'python': {'path': environment['PINKHA_NATIVE_RUN_PYTHON'],
                       **keep(Path(environment['PINKHA_NATIVE_RUN_PYTHON']))},
            'unshare': {'path': environment['PINKHA_NATIVE_RUN_UNSHARE'],
                        **keep(Path(environment['PINKHA_NATIVE_RUN_UNSHARE']))},
            'unitShim': {'path': str(CACHE_UNIT_EXEC), **keep(CACHE_UNIT_EXEC, CACHE_UNIT_EXEC_SHA)},
            'wrapperSource': {'path': str(CACHE_WRAPPER), **keep(CACHE_WRAPPER, CACHE_WRAPPER_SHA)}}
        cache_owner = _cache_support.PrivateCacheOwner(origin_receipt_pin, failed_lower_binding, cache_tools, guard, keep)
        result['privateCacheTools'] = cache_tools
        result['privateCacheCommands'] = cache_owner.audit
        result['privateCacheScope'] = {'buildCapBytes': BUILD_CAP, 'evidenceCapBytes': EVIDENCE_CAP,
            'sharedCacheGrowthCapBytes': CACHE_GROWTH_CAP, 'priorNative9FailureUnchanged': True,
            'priorNative10FailureUnchanged': True, 'failedNative10CompletionOrTestCredit': False,
            'failedNative10CacheLowerCurrentByteAdmissionRequired': True,
            'cacheHitOrBuildFitClaim': False, 'oldUnitV1AndTwentyRetainedEventsReinterpreted': False}
        unit_exec_root = root/'private/unit-executions'
        unit_exec_root.mkdir(mode=0o700)
        result['temporaryUnitExecutions'] = {}
        selected_units = {name: (package, list(methods)) for name, (package, methods) in UNIT_METHODS.items()
                          if name not in ('torahops', 'anystorage')}
        for package, (package_path, methods) in selected_units.items():
            label = 'unit-'+package
            selector = '^('+'|'.join(methods)+')$'
            phase_environment = dict(build_environment,
                PINKHA_CUTOVER_CRASH_ROOT=str(root/'private/namespaces'), PINKHA_CUTOVER_CRASH_PHASE=label,
                PINKHA_UNIT_EXEC_SHA256=CACHE_UNIT_EXEC_SHA, PINKHA_UNIT_BUILD_ROOT=str(build),
                PINKHA_UNIT_RECEIPT_ROOT=str(unit_exec_root), PINKHA_UNIT_OWNER_RECORD=str(root/'commands'/label/'started.json'),
                PINKHA_UNIT_BUILD_CWD=str(PREVIOUS_SOURCE/'heart'), PINKHA_UNIT_GO=str(GO),
                PINKHA_UNIT_PACKAGE_CWD=str(PREVIOUS_SOURCE/'heart'/package_path.removeprefix('./')),
                PINKHA_UNIT_TEST_SELECTOR=selector, PINKHA_UNIT_OFFLINE_RUNNER=str(OFFLINE))
            exec_command = ' '.join([environment['PINKHA_NATIVE_RUN_PYTHON'], '-B', str(CACHE_UNIT_EXEC)])
            require(all(re.fullmatch(r'[A-Za-z0-9_./+-]+', item) is not None for item in
                    [environment['PINKHA_NATIVE_RUN_PYTHON'], str(CACHE_UNIT_EXEC)]), 'fixed safe Go -exec words')
            argv = [str(GO), 'test', '-json', '-count=1', '-timeout=540s', '-run='+selector,
                    '-vet=off', '-mod=readonly', '-p', '1', '-tags=', '-overlay='+str(overlay_file),
                    '-exec='+exec_command, package_path]
            log = command(label, argv, phase_environment, 600, cwd=PREVIOUS_SOURCE/'heart')
            result['actualTestEvents'][label] = test_events(log, methods)
            execution_path = unit_exec_root/(label+'.json')
            execution = read_json(execution_path)
            command_row = result['commands'][-1]
            started_path = root/'commands'/label/'started.json'
            require(execution['protocol'] == 'pinkha-go-temporary-unit-exec-private-cache-v2' and execution['phase'] == label and
                    execution['shimSHA256'] == CACHE_UNIT_EXEC_SHA and execution['controllerOwnedGroup'] is True and
                    execution['owner']['pid'] == execution['owner']['pgid'] == execution['owner']['sid'] == command_row['pid'] and
                    execution['self']['pgid'] == execution['self']['sid'] == command_row['pid'] and
                    execution['ownerJournalSHA256'] == keep(started_path)['sha256'] and
                    execution['signalsSent'] == 0 and execution['descriptorRetainedThroughOriginalNamespaceRunner'] is True and
                    execution['workingDirectory'] == phase_environment['PINKHA_UNIT_PACKAGE_CWD'],
                    'actual temporary unit executable belonged to the same owned Go command')
            cache_owner.qualify_unit(execution, label)
            require(execution['executable']['bytes'] > 0 and execution['executable']['bytes'] <= 256*MIB and
                    re.fullmatch('[0-9a-f]{64}', execution['executable']['sha256']) and
                    Path(execution['originalExecutable']).is_relative_to(build/'temporary'), 'bounded actual produced unit executable')
            namespace_path = root/'private/namespaces'/(label+'-namespace.json')
            namespace = read_json(namespace_path)
            require(namespace['interfaces'] == ['lo'] and namespace['externalRoutes'] == 0 and
                    namespace['parentNamespace'] == environment['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    namespace['namespace'] != namespace['parentNamespace'] and namespace['pid'] == execution['pid'] and
                    type(namespace['pid']) is int and namespace['pid'] > 1 and namespace['pid'] not in native_pids,
                    'same attested test process executed only in the original fresh isolated namespace')
            native_pids.append(namespace['pid'])
            result['nativeNamespaceProofs'][label] = {'proof': namespace, 'file': keep(namespace_path)}
            result['temporaryUnitExecutions'][label] = {'proof': execution, 'file': keep(execution_path),
                'GoManagesTemporaryExecutableLifetime': True, 'retainedBinaryCopyCreated': False,
                'testResultCacheDisabled': True, 'goVetNotAddedToOriginalAcceptanceScope': True}
        qualified_units = list(result['retainedTestEvents'].values())+list(result['actualTestEvents'].values())
        require(sum(len(value['events']['run']) for value in qualified_units) == 110 and
                sum(len(value['topLevelMethods']) for value in qualified_units) == 49 and
                sum(len(value['events']['run']) for value in result['actualTestEvents'].values()) == 90,
                'all49 unit parents and61 subcases qualified:20 source-qualified retained plus90 new')
        result['unitScopeActualPass'] = {'topLevelMethods': 49, 'subcases': 61, 'runEvents': 110,
            'passEvents': 110, 'skips': 0, 'affectedOriginalLifecycleParents': 6, 'productionBuildTags': [],
            'retainedPassingEvents': 20, 'newPassingEvents': 90, 'historicalEventsRetainedSeparately': 96,
            'affectedOldEventsRequalified': 92, 'affectedOldEventsRequalifiedInSeventhAttempt': 2,
            'affectedOldEventsExecutedNow': 90, 'newEmptyDefaultKVEvents': 14,
            'emptyDefaultKVEventsRetainedFromSeventh': 14, 'emptyDefaultKVEventsReplayed': 0}
        for package, package_path in [('core-acceptance', './core'), ('service-acceptance', './clientlibrary/service')]:
            binary = build/'binaries'/(package+'.test')
            command('compile-'+package, [str(GO), 'test', '-c', '-mod=readonly', '-p', '1', '-tags='+TAGS,
                '-overlay='+str(overlay_file), '-o', str(binary), package_path], build_environment, 600,
                cwd=PREVIOUS_SOURCE/'heart')
            require(os.access(binary, os.X_OK), 'actual affected acceptance executable')
            result['binaries'][package] = {'path': str(binary), 'file': keep(binary), 'acceptanceTags': True}
        require(set(result['binaries']) == {'core-acceptance', 'service-acceptance'},
                'only two new retained acceptance executables; all unit executable lifetime belongs to Go')

        native_root = root/'private/current-index'
        native_root.mkdir(mode=0o700)
        owner = {'Protocol': 'pinkha-heart-torah-fullspace-v1', 'Nonce': secrets.token_hex(24), 'SyntheticOnly': True}
        save(native_root/'ownership.json', owner)
        owner_wire = (native_root/'ownership.json').read_text()
        native_env = dict(environment, PINKHA_TORAH_INDEX_ROOT=str(native_root), PINKHA_TORAH_INDEX_OWNER=owner_wire)
        prepare_pid = native_test('fullspace-prepare', 'core-acceptance', [FULLSPACE_NATIVE_METHODS['prepare']],
                                  dict(native_env, PINKHA_TORAH_INDEX_PHASE='prepare'))
        prepare = read_json(native_root/'prepare-proof.json')
        checkpoint = read_json(native_root/'checkpoint.json')
        require(prepare['pid'] == checkpoint['CreatePID'] == prepare_pid and checkpoint['Nonce'] == owner['Nonce'] and
                prepare['retiredOwnerRefused'] is True and prepare['foreignSpaceRefused'] is True and
                checkpoint['AccountID'], 'actual fresh account and retired-owner preparation')
        ready_result(prepare['final']); require(prepare['final'] == checkpoint['Final'], 'exact prepared final snapshot')
        result['actualFreshAccountRoots'] = result.get('actualFreshAccountRoots', 0)+1
        result.setdefault('actualFreshAccountCreationProofs', []).append(keep(native_root/'prepare-proof.json'))
        cold_pid = native_test('fullspace-cold', 'core-acceptance', [FULLSPACE_NATIVE_METHODS['cold']],
                               dict(native_env, PINKHA_TORAH_INDEX_PHASE='cold'))
        cold = read_json(native_root/'cold-proof.json')
        require(cold['pid'] == cold_pid and cold['previousPID'] == prepare_pid and
                cold['originalAccount'] == checkpoint['AccountID'] and cold['noSourceRewrite'] is True,
                'new-process reopening of the same fresh account')
        ready_result(cold['readiness'])
        require(cold['readiness']['readiness']['generation'] != prepare['final']['readiness']['generation'],
                'cold owner must not inherit the prepared generation')
        result['freshNativeTransitionProof'] = {'preparation': prepare, 'cold': cold,
            'checkpoint': keep(native_root/'checkpoint.json'), 'retainedUserOrTestAccountUsed': False}

        # The original fresh fixture is closed. Copy only its account, exact
        # checkpoint and private key; never select a retained external account.
        read_root = root/'private/read-wire'
        read_root.mkdir(mode=0o700)
        copy_root = read_root/'qualified-copy'
        copy_root.mkdir(mode=0o700)
        source_account = native_root/'account'
        copy_source_manifest = fresh_copy_inventory(source_account)
        copy_source_manifests[str(source_account)] = copy_source_manifest
        save(root/'fullspace-fresh-copy-source-before.json', copy_source_manifest)
        shutil.copytree(source_account, copy_root/'account', copy_function=shutil.copy2)
        require(fresh_copy_inventory(copy_root/'account') == copy_source_manifest and
                fresh_copy_inventory(source_account) == copy_source_manifest, 'every newly created account byte and file metadata copied')
        for name in ['checkpoint.json', 'account-key.private']:
            shutil.copy2(native_root/name, copy_root/name)
            require(row(copy_root/name) == row(native_root/name), 'exact owned copy control')
        copy_owner = {'Protocol': 'pinkha-heart-fullspace-generated-read-wire-v1', 'Nonce': secrets.token_hex(24),
            'SourceNonce': owner['Nonce'], 'SourceCheckpointSHA256': row(native_root/'checkpoint.json')['sha256'],
            'SyntheticOnly': True, 'QualifiedSourceCopied': True}
        save(read_root/'ownership.json', copy_owner)
        result['actualFreshQualifiedAccountCopies'] = result.get('actualFreshQualifiedAccountCopies', 0)+1
        read_pid = native_test('fullspace-read-wire', 'service-acceptance', [FULLSPACE_NATIVE_METHODS['read-wire']], dict(environment,
            PINKHA_TORAH_INDEX_READ_WIRE_ROOT=str(read_root),
            PINKHA_TORAH_INDEX_READ_WIRE_OWNER=(read_root/'ownership.json').read_text()))
        read_output = read_root/FULLSPACE_NATIVE_METHODS['read-wire']
        read_proof = read_json(read_output/'proof.json')
        require(read_proof['status'] == 'PASS_ACTUAL_GENERATED_FULLSPACE_READ_RPC_AND_BYTES' and
                read_proof['pid'] == read_pid and read_proof['previousPID'] == prepare_pid and
                read_proof['sourceCheckpointSHA256'] == copy_owner['SourceCheckpointSHA256'],
                'actual generated read transport and copied account binding')
        require(read_proof['generatedTransports'] == ['original gRPC', 'original gomobile bytes'] and
                read_proof['calls'] == 13+read_proof['pendingObservations'] and read_proof['newDomainMutationRequests'] == 0 and
                read_proof['accountStopped'] is True and read_proof['zeroTestInitiatedIndexRepairCalls'] is True and
                read_proof['crossProcessGenerationChanged'] is True and read_proof['allPeerConvergenceClaim'] is False and
                read_proof['relatedQueryCompletenessClaim'] is False, 'complete generated read proof')
        ready_result(read_proof['currentLocalSnapshot'], state_name=2)
        read_frames = sorted(read_output.glob('*.pb'))
        require(len(read_frames) == 2*read_proof['calls'] and all(path.stat().st_size <= 16*1024 for path in read_frames),
                'all bounded actual generated read request/response frames retained')
        require(fresh_copy_inventory(source_account) == copy_source_manifest,
                'original fresh account remained closed and unchanged during wire-copy qualification')
        result['generatedReadProof'] = {'proof': read_proof, 'frames': {path.name: keep(path) for path in read_frames},
            'originalFreshAccountUnchanged': True, 'copySourceManifest': keep(root/'fullspace-fresh-copy-source-before.json')}

        failure_root = root/'private/failed-index-wire'
        failure_root.mkdir(mode=0o700)
        failed_pid = native_test('fullspace-failed-index-wire', 'service-acceptance', [FULLSPACE_NATIVE_METHODS['failed-index-wire']],
            dict(environment, PINKHA_TORAH_INDEX_WIRE_ROOT=str(failure_root)))
        failed_output = failure_root/FULLSPACE_NATIVE_METHODS['failed-index-wire']
        failed_proof = read_json(failed_output/'proof.json')
        require(failed_proof['status'] == 'PASS_REAL_SIGNED_POST_INDEX_FAILURE_RPC_AND_BYTES' and
                failed_proof['pid'] == failed_pid and failed_proof['postFailureCreatedChanges'] == 9,
                'actual physical index failure after nine retained native effects')
        for key in ['physicalIndexDBClosed', 'signedCRDTDBDistinct', 'privateResolutionsWithheld',
                    'exactFrozenRetriesDidNotAppend', 'sourcePropertyUnchanged', 'onlyExpectedClosedIndexCleanupError', 'accountStopped']:
            require(failed_proof[key] is True, 'required signed-effect proof: '+key)
        require(failed_proof['automaticReplay'] is False and
                failed_proof['writeMethods'] == ['Append', 'Import', 'AssociationAppend'] and
                failed_proof['generatedTransports'] == ['original gRPC', 'original gomobile bytes'],
                'all existing generated write boundaries preserve committed acknowledgements')
        result['actualFreshAccountRoots'] += 1
        result['actualFreshAccountCreationProofs'].append(keep(failed_output/'proof.json'))
        failed_frames = sorted(failed_output.glob('*.pb'))
        require(len(failed_frames) == 18, 'all nine exact post-index-failure request/response pairs')
        result['postIndexFailureProof'] = {'proof': failed_proof,
            'frames': {path.name: keep(path) for path in failed_frames},
            'finalSignedSnapshot': keep(failed_output/'final-signed-snapshot.json')}

        native_root = root/'private/fresh-accounts'
        native_root.mkdir(mode=0o700)
        owner = {'Protocol': 'pinkha-native-account-run-fresh-v1', 'Nonce': secrets.token_hex(24), 'SyntheticOnly': True}
        save(native_root/'ownership.json', owner)
        native_env = dict(environment, PINKHA_NATIVE_RUN_ROOT=str(native_root),
            PINKHA_NATIVE_RUN_OWNER=(native_root/'ownership.json').read_text())
        prepare_pid = native_test('native-run-prepare', 'core-acceptance', [NATIVE_RUN_METHODS['prepare']],
            dict(native_env, PINKHA_NATIVE_RUN_PHASE='prepare'))
        prepare = read_json(native_root/'prepare-proof.json')
        checkpoint = read_json(native_root/'checkpoint.json')
        require(prepare['protocol'] == 'pinkha-native-account-run-fresh-v1' and prepare['nonce'] == owner['Nonce'] == checkpoint['Nonce'] and
                prepare['pid'] == checkpoint['PreparePID'] == prepare_pid and prepare['freshAccounts'] == 2 and
                checkpoint['Account']['AccountID'] != checkpoint['OtherAccountID'], 'actual two fresh distinct native accounts')
        require(prepare['queuedWriteInvoked'] is False and prepare['signedMetadataClaims'] == 1 and not prepare['apple'],
                'original queued write refused before invoke and exactly one new signed effect')
        for key in ['bothAccountsPrivateRootsAbsentAfterQueuedRefusal', 'sameAccountGenerationRotated',
                    'stopReselectGenerationRotated', 'failedOriginalRestartRetiredBinding',
                    'delayedReplyKeptOwnBinding', 'stopWaitedForAdmittedOriginalReadLease', 'sameOriginalRetryDidNotAppend']:
            require(prepare[key] is True, 'required actual native binding control: '+key)
        require(len(checkpoint['RetiredBindings']) == 8 and
                len({item['runId'] for item in checkpoint['RetiredBindings']}) == 8,
                'eight distinct frozen historical native bindings')
        signed_wire = keep(native_root/'final-signed-snapshot.pb')
        require(signed_wire['sha256'] == checkpoint['FinalWireSHA256'] and
                prepare['committedClaimID'] == checkpoint['CommittedClaimID'] and
                prepare['committedChangeID'] == checkpoint['CommittedChangeID'], 'exact signed native effect checkpoint')
        result['actualFreshAccountRoots'] = result.get('actualFreshAccountRoots', 0)+2
        result.setdefault('actualFreshAccountCreationProofs', []).append(keep(native_root/'prepare-proof.json'))
        cold_pid = native_test('native-run-cold', 'core-acceptance', [NATIVE_RUN_METHODS['cold']],
            dict(native_env, PINKHA_NATIVE_RUN_PHASE='cold'))
        cold = read_json(native_root/'cold-proof.json')
        require(cold['protocol'] == owner['Protocol'] and cold['nonce'] == owner['Nonce'] and cold['pid'] == cold_pid and
                cold['previousPID'] == prepare_pid and cold['retiredBindingsRefusedBeforeInvoke'] == 8 and
                cold['exactSignedSnapshotPreserved'] is True and cold['signedMetadataClaims'] == 1 and not cold['apple'],
                'new actual native process rejects every old run while preserving exact signed state')
        require(cold['newNativeRun'] not in {item['runId'] for item in checkpoint['RetiredBindings']}, 'new process cannot inherit an old token')
        core_frames = sorted((native_root/'frames').glob('*.pb'))
        require(len(core_frames) == 8 and all(path.stat().st_size <= 1024*1024 for path in core_frames), 'four exact captured gRPC request/response pairs')
        result['freshNativeBindingProof'] = {'preparation': prepare, 'cold': cold,
            'checkpoint': keep(native_root/'checkpoint.json'), 'signedSnapshot': signed_wire,
            'frames': {path.name: keep(path) for path in core_frames}, 'retainedAccountUsed': False,
            'getInfoFailureIsUnitBranchControl': True, 'newSIGKILLClaim': False}

        # Copy only the first new account after both owning native processes
        # exited normally. This is not a copy of any retained external account.
        byte_root = root/'private/generated-byte-copy'; byte_root.mkdir(mode=0o700)
        copy_root = byte_root/'qualified-copy'; copy_root.mkdir(mode=0o700)
        source_account = native_root/'account-a'
        copy_source_manifest = fresh_copy_inventory(source_account)
        copy_source_manifests[str(source_account)] = copy_source_manifest
        save(root/'native-run-fresh-copy-source-before.json', copy_source_manifest)
        shutil.copytree(source_account, copy_root/'account-a', copy_function=shutil.copy2)
        require(fresh_copy_inventory(copy_root/'account-a') == copy_source_manifest and
                fresh_copy_inventory(source_account) == copy_source_manifest, 'every fresh account byte and stated file metadata copied')
        for name in ['checkpoint.json', 'account-a-key.private', 'final-signed-snapshot.pb']:
            shutil.copy2(native_root/name, copy_root/name)
            require(row(copy_root/name) == row(native_root/name), 'exact newly created account copy control')
        copy_owner = {'Protocol': 'pinkha-native-account-run-byte-copy-v1', 'Nonce': secrets.token_hex(24),
            'SourceNonce': owner['Nonce'], 'SourceCheckpointSHA256': row(native_root/'checkpoint.json')['sha256'],
            'SyntheticOnly': True, 'QualifiedCoreWarmAndCold': True}
        save(byte_root/'ownership.json', copy_owner)
        result['actualFreshQualifiedAccountCopies'] = result.get('actualFreshQualifiedAccountCopies', 0)+1
        byte_pid = native_test('native-run-byte-copy', 'service-acceptance', [NATIVE_RUN_METHODS['byte-copy']], dict(environment,
            PINKHA_NATIVE_RUN_BYTE_ROOT=str(byte_root), PINKHA_NATIVE_RUN_BYTE_OWNER=(byte_root/'ownership.json').read_text()))
        byte_proof = read_json(byte_root/'proof.json')
        require(byte_proof['protocol'] == copy_owner['Protocol'] and byte_proof['nonce'] == copy_owner['Nonce'] and
                byte_proof['pid'] == byte_pid and byte_proof['sourcePreparePID'] == prepare_pid and
                byte_proof['sourceCheckpointSHA256'] == copy_owner['SourceCheckpointSHA256'], 'actual generated-byte copy identity')
        require(byte_proof['actualGeneratedByteActivations'] == 1 and byte_proof['actualGeneratedByteDispatches'] == 14 and
                byte_proof['priorProcessBindingsRefusedBeforeInvoke'] == 8 and byte_proof['originalRetainedAccountsUsed'] == 0 and
                byte_proof['newNativeRun'] != cold['newNativeRun'] and not byte_proof['apple'], 'one actual activation and fourteen original generated-byte calls')
        for key in ['exactSignedSnapshotPreserved', 'originalCommittedRetryDidNotAppend', 'foreignAccountRefusedBeforeInvoke', 'accountStopped']:
            require(byte_proof[key] is True, 'required byte-boundary proof: '+key)
        byte_frames = sorted((byte_root/'frames').glob('*.pb'))
        require(len(byte_frames) == 30 and all(path.stat().st_size <= 1024*1024 for path in byte_frames), 'all fifteen exact byte request/response pairs')
        require(fresh_copy_inventory(source_account) == copy_source_manifest, 'first fresh account stayed closed and unchanged during byte-copy run')
        result['generatedByteBindingProof'] = {'proof': byte_proof, 'frames': {path.name: keep(path) for path in byte_frames},
            'originalFreshAccountUnchanged': True, 'copySourceManifest': keep(root/'native-run-fresh-copy-source-before.json')}
        actual_events = [name for value in result['actualTestEvents'].values() for name in value['events']['run']]
        require(len(actual_events) == len(set(actual_events)) == 97 and len(retained_events) == 20 and
                not set(actual_events)&set(retained_events) and
                sorted(actual_events+retained_events) == sorted(all_expected_events),
                'all117 exact named obligations:20 source-qualified retained and97 actual new passes')
        require(len(result['commands']) == 16 and len(result['historicalCommandEvidence']['commands']) == 23 and
                len(native_pids) == 14 and len(result['temporaryUnitExecutions']) == 7 and
                result['actualFreshAccountRoots'] == 4 and result['actualFreshQualifiedAccountCopies'] == 2,
                'one retained dependency observation,two retained unit commands,seven new temporary units,two builds,seven fresh phases')
        require(normal_commands([result['retainedCurrentProducerCommand'], result['retainedMetadataCommand'], result['retainedAnystorageCommand']]),
                'two source-qualified historical unit commands plus exact retained metadata')
        result['actualScopePasses'] = {
            name: {'parentMethods': value['parents'], 'subcases': value['children'],
                   'runEvents': value['expectedRunAndPassEvents'], 'passEvents': value['expectedRunAndPassEvents'], 'skips': 0,
                   'producerAttribution': 'current producer with four dependency-qualified Torahops and sixteen source-audited anystorage events'}
            for name, value in qualification_inventory['scopes'].items()}
        result['actualScopePasses']['positiveEmptyDefaultKeyValue'] = {'parentMethods': KV_METHODS,
            'subcases': [parent+'/'+child for parent in KV_METHODS for child in SUBTESTS.get(parent, [])],
            'runEvents': 14, 'passEvents': 14, 'skips': 0, 'producerAttribution': 'fourteen actual seventh-attempt events retained through exact source completion; zero replay'}
        require(len(result['commandResourceObservations']) == 16 and
                all(entry['normalClosureObserved'] and entry['ownedCommandsRecorded'] == 1 and
                    entry['buildPeakBytes'] < BUILD_CAP and entry['sharedCacheGrowthPeakBytes'] < CACHE_GROWTH_CAP
                    for entry in result['commandResourceObservations'].values()),
                'each new phase stayed within the finite build and fresh-baseline cache budget')
        result['actualNewCommandCount'] = 16
        result['retainedCurrentProducerCommandCount'] = 3
        result['qualifiedCurrentProducerCommandCount'] = 19
        result['historicalSuccessfulCommandCount'] = 25
        result['earlierFiveAttemptHistoricalCommandCount'] = 23
        result['retainedSixthMetadataCommandCount'] = 1
        result['retainedSeventhAnystorageCommandCount'] = 1
        result['actualNewTestEventCount'] = 97
        result['retainedPassingTestEventCount'] = 20
        result['actualIsolatedTestPIDCount'] = 14
        result['newIsolatedTestPIDCount'] = 14
        result['retainedIsolatedTestPIDCount'] = 2
        qualified_namespace_pids = native_pids+[entry['proof']['pid'] for entry in result['retainedNativeNamespaceProofs'].values()]
        require(len(qualified_namespace_pids) == len(set(qualified_namespace_pids)) == 16,
                'fourteen current and two historical OS-isolated namespace identities are distinct; no historical probing')
        result['qualifiedNamespaceObservationCount'] = 16
        result['unqualifiedOriginalClipboardFailuresPreserved'] = 4
        result['unqualifiedOriginalSpaceindexTimeoutPreserved'] = 1
        result['unqualifiedOriginalFreshPreparationFailurePreserved'] = 1
        result['originalFailedAttemptReceiptsPreserved'] = [PRIOR_SHA, SECONDARY_SHA, THIRD_SHA, FOURTH_SHA, FIFTH_SHA, SIXTH_SHA, SEVENTH_SHA]
        result['qualificationInventorySHA256'] = INVENTORY_SHA
        result['emptyDefaultKVSourceManifestSHA256'] = KV_MANIFEST_SHA
        result['status'] = 'PASS_ACTUAL_NATIVE117_POSITIVE_EMPTY_KV_FULLSPACE_ACCOUNT_RUN_CLIPBOARD_NOT_SWIFT_OR_APPLE'
        result['actualTopLevelMethods'], result['actualSubcases'] = 56, 61
        result['actualNewTopLevelMethods'], result['actualNewSubcases'] = 46, 51
        result['retainedTopLevelMethods'], result['retainedSubcases'] = 10, 10
    except BaseException as error:
        result['errors'].append({'type': type(error).__name__, 'message': str(error)})
    finally:
        if owned is not None:
            try:
                owned.ignore_interrupts()
            except BaseException as error:
                result['completionErrors'].append({'type': type(error).__name__, 'message': 'final interrupt fence: '+str(error)})
        result['allOwnedGroupsPositivelyAbsent'] = all(process.get('processGroupAbsent') is True for process in result['commands'])
        final_started = time.monotonic()
        lifecycle_deadline[0] = min(began+2490, final_started+90)
        try:
            if historical_custody is not None:
                def historical_final_guard():
                    require(time.monotonic()-final_started < 90, 'bounded final historical custody verification')
                    guard(final=True)
                result['historicalBinaryCustodyInputsUnchanged'] = historical_custody.validate_after(historical_final_guard)
            for path, expected_row in immutable.items():
                require(time.monotonic()-final_started < 90, 'bounded final input verification')
                final_row = historical_custody.row(Path(path)) if historical_custody is not None and path in historical_custody.paths else row(Path(path))
                require(final_row == expected_row, 'immutable used input changed: '+path)
            result['allRecordedInputsUnchanged'] = True
            if 'buildCacheOrigin' in result:
                require(current_cache_owner() == result['buildCacheOrigin']['physicalOwner'], 'same selected cache owner at final verification')
                result['buildCacheOwnerUnchanged'] = True
            if admitted_module is not None:
                require(module_inventory() == admitted_module, 'complete newly admitted module unchanged after all work')
                result['completeAdmittedPublicModuleUnchanged'] = True
            if original_expected is not None:
                require(source_inventory(ORIGINAL_SOURCE) == original_expected, 'complete original producer source unchanged at completion')
                result['completeOriginalProducerSourceUnchanged'] = True
            if previous_expected is not None:
                require(source_inventory(PREVIOUS_SOURCE) == previous_expected, 'complete prior source2 unchanged at completion')
                result['completePreviousProducerSourceUnchanged'] = True
            if clipboard_expected is not None:
                require(source_inventory(CLIPBOARD_SOURCE) == clipboard_expected, 'complete source3 unchanged at completion')
                result['completeClipboardProducerSourceUnchanged'] = True
            if source is not None and expected is not None:
                require(source_inventory(source) == expected, 'complete native source changed during qualification')
                result['completeNativeSourceUnchanged'] = True
            if effective_overlay is not None:
                require(read_json(root/'source-overlay.json') == {'Replace': effective_overlay}, 'exact build overlay unchanged')
                effective = dict(previous_expected)
                effective[CLIPBOARD_TEST] = row(CLIPBOARD_SOURCE/CLIPBOARD_TEST)
                effective[FIXED_TEST] = row(source/FIXED_TEST)
                for relative, item in KV_FILES.items():
                    require(row(KV_PACKAGE/'overlay'/relative) == item['after'], 'every KV backing source unchanged')
                    effective[relative] = item['after']
                require(row(UPSERT_PACKAGE/'overlay'/UPSERT_TEST) == UPSERT_FIXED, 'corrected test unchanged at completion')
                effective[UPSERT_TEST] = UPSERT_FIXED
                require(effective == effective_expected and len(effective) == 4954 and
                        read_json(root/'effective-source-manifest.json') == effective_expected,
                        'whole effective4954 overlay source unchanged at completion')
                result['completeEffectiveOverlaySourceUnchanged'] = True
            for path, original_copy in copy_source_manifests.items():
                require(fresh_copy_inventory(Path(path)) == original_copy,
                        'fresh original account changed after copy qualification')
            if copy_source_manifests:
                result['freshCopySourcesUnchangedAtCompletion'] = sorted(copy_source_manifests)
            # Public receipts contain hashes/proofs only; actual command logs
            # remain private and cannot be published if they contain a seed.
            needles = []
            if owned_root:
                for label in ['a', 'b']:
                    needle_file = root/'private/fresh-accounts'/('account-'+label+'-sensitive.private')
                    if needle_file.exists():
                        values = read_json(needle_file)
                        require(isinstance(values, list) and len(values) == 2, 'both fresh account seed scan values')
                        needles.extend(values)
                fullspace_needles = root/'private/current-index/sensitive-needles.private'
                if fullspace_needles.exists():
                    needles.extend(read_json(fullspace_needles))
                fullspace_wallet = root/'private/failed-index-wire'/FULLSPACE_NATIVE_METHODS['failed-index-wire']/'private-wallet.json'
                if fullspace_wallet.exists():
                    wallet = read_json(fullspace_wallet)
                    needles.extend(value for key, value in wallet.items()
                                   if isinstance(value, str) and value and key.lower() in ['mnemonic', 'accountkey'])
                if needles:
                    require(all(isinstance(needle, str) and needle for needle in needles), 'valid private seed scan inputs')
                    for path in (root/'commands').glob('*/original.log'):
                        require(time.monotonic()-final_started < 90, 'bounded final log verification')
                        raw = path.read_bytes()
                        require(not any(needle.encode() in raw for needle in needles), 'private credential in retained command log')
                    result['secretLogScanPassed'] = True
            if result['status'].startswith('PASS_'):
                require(len(needles) >= 8, 'all four new accounts credential log scans required')
                require(result['allOwnedGroupsPositivelyAbsent'] and len(result['commands']) == 16 and
                        len(result['historicalCommandEvidence']['commands']) == 23 and
                        normal_commands(result['historicalCommandEvidence']['commands']) and
                        normal_commands(result['commands']) and
                        normal_commands([result['retainedCurrentProducerCommand'], result['retainedMetadataCommand'], result['retainedAnystorageCommand']]),
                        'every current owned command must finish normally; historical failures stay excluded')
            require(time.monotonic()-final_started < 90, 'bounded final verification')
            guard(final=True)
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__, 'message': str(error)})
        try:
            if cache_owner is not None:
                if result['status'].startswith('PASS_') and not result['errors'] and not result['completionErrors']:
                    result['privateCacheFinal'] = cache_owner.verify_final()
                else:
                    cache_owner.check_parent()
                    result['privateCacheParentClosureAfterFailure'] = True
                result['privateCacheCommands'] = cache_owner.audit
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__,
                'message': 'private cache closure: '+str(error)})
        try:
            if cache_origin_before:
                result['plainCacheOriginAfterCommands'] = cache_origin.verify_after()
            if cache_origin is not None:
                result['plainCacheOrigin'] = cache_origin.summary()
            if result['status'].startswith('PASS_'):
                require(cache_origin_before and result['plainCacheOrigin']['completedPairs'] == 1 and
                        result['plainCacheOrigin']['completeMetadataPasses'] == 2 and
                        result['plainCacheOrigin']['beforeAwaitingAfter'] is False and
                        result['plainCacheOrigin']['failed'] is False and
                        result['privateCacheFinal']['commands'] == 16 and
                        result['privateCacheFinal']['unitV2Owners'] == 7,
                        'actual complete origin pair and all new cache/owner boundaries')
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__,
                'message': 'plain cache origin closure: '+str(error)})
        try:
            if failed_lower_before:
                result['failedNative10LowerAfterCommands'] = failed_lower.verify_after()
                failed_lower_after = True
            if failed_lower is not None:
                result['failedNative10Lower'] = failed_lower.summary()
                require(failed_lower.input_pins == result['failedNative10LowerInputs'],
                        'same full eleven-field current-use input metadata through the final pair')
            if result['status'].startswith('PASS_'):
                require(failed_lower_before and failed_lower_after and
                        result['failedNative10Lower']['status'] == 'VERIFIED_COMPLETE_PAIR' and
                        result['failedNative10Lower']['completedPair'] is True and
                        result['failedNative10Lower']['failures'] == [] and
                        result['failedNative10Lower']['inputPinCount'] == 10 and
                        result['failedNative10Lower']['schema'] ==
                            'pinkha-failed-native10-ordinary-copy-lower-reuse-v1' and
                        failed_lower_binding is not None and
                        result['failedNative10Lower']['root'] == failed_lower_binding['root'] and
                        result['failedNative10Lower']['rootOwner'] == failed_lower_binding['rootOwner'],
                        'complete ordinary-copy metadata pair and identical qualified owner around all commands')
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__,
                'message': 'failed Native10 lower closure: '+str(error)})
        if result['errors'] or result['completionErrors']:
            result['status'] = 'FAIL'
        result['immutableInputManifest'] = immutable
        try:
            result['seconds'] = round(time.monotonic()-began, 3)
            result['completedUTC'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            result['freeAfter'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__, 'message': 'final observation: '+str(error)})
            result['status'] = 'FAIL'
        if owned_root:
            try:
                require(_cache_support is not None, 'reviewed terminal retention helper available')
                terminal_gate = _cache_support.persist_final(result, save, guard, lifecycle_checkpoint)
                receipt_retained = True
            except BaseException as error:
                result['completionErrors'].append({'type': type(error).__name__,
                    'message': 'qualified terminal retention: '+str(error)})
                result['status'] = 'FAIL'
                terminal_gate = None
                if _cache_support is not None:
                    try:
                        result['terminalRetentionFailure'] = _cache_support.retain_terminal_failure(
                            error, {'candidatePath': str(root/'receipt.json'), 'qualified': False},
                            lifecycle_checkpoint, result)
                    except BaseException as secondary:
                        result['completionErrors'].append({'type': type(secondary).__name__,
                            'message': 'bounded terminal failure retention: '+str(secondary)})
    final_status = terminal_gate['status'] if terminal_gate is not None else 'FAIL'
    summary = {'schema': 'pinkha-native117-private-cache-qualified-controller-stdout-v1',
        'status': final_status, 'receipt': str(root/'receipt.json') if receipt_retained else None,
        'errors': result['errors'], 'completionErrors': result['completionErrors'],
        'ownedOutputCreated': owned_root, 'ownedBuildCreated': owned_build,
        'allOwnedGroupsPositivelyAbsent': result['allOwnedGroupsPositivelyAbsent'],
        'terminalGate': terminal_gate, 'primaryReceiptAloneIsAcceptance': False,
        'terminalRetentionFailure': result.get('terminalRetentionFailure')}
    summary_raw = json.dumps(summary, sort_keys=True, allow_nan=False)
    require(len(summary_raw.encode()) <= 65536, 'bounded complete final controller stdout')
    print(summary_raw, flush=True)
    return 0 if final_status.startswith('PASS_') and terminal_gate['terminalReceiptQualified'] is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
