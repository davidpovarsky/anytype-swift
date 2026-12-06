# Original Quick Capture storage validation

This explicitly named component compiles symlinks to the actual original QuickCaptureDraftStorage.swift and its actual regression test file, plus the full original AnytypeCore dependency graph. It is not the Anytype App or a substitute Services/Protobuf/SDK graph. The original App tests import Anytype; this component imports only OriginalQuickCaptureStorageValidation. Native results qualify storage/defaults behavior only.

The baseline changes only the original constructor to allow UUID-specific real UserDefaultStorage keys. Production key defaults and every original operation body are unchanged. The XCTest preferences are synthetic owned keys; no App defaults or user content is cleared. Baseline assertions require complete retention and expose the existing behavior; no expected-failure or skip annotations are used.
