# Changes

This log records changes to the app, why they were needed and which behavior future edits must preserve.

## 2026-12-27

- Renaming add-on descriptions rebuilt each catalog item without its host declarations. Preserve `hosts` along with the other metadata so eligible add-ons remain visible after localization.
- The Heart and Any pickers and the Settings catalog could show add-ons intended for other apps. Use the `anytype` host for listing and catalog imports, including standalone builds. The engine must add that host only to the installed manifest. Keep package management unfiltered and preserve the original source identity, authorization and request lookup when reopening saved work.
- Manage imports could miss the Anytype declaration when the standalone editor's bundle ID was unknown. Pass `anytype` explicitly for imports in both editors. Keep the listing host nil for Manage and `anytype` for Settings. Preserve the real bundle ID for callbacks.
- Added regression checks for picker, Manage and Settings calls and for English and Hebrew description replacement. Keep host declarations intact when replacing the assistant name.
- The engine pin is unchanged. Apple compilation and testing require an engine version with the host-aware bridge and `embeddedPackageManagement(host:importHost:onDismiss:)`.
