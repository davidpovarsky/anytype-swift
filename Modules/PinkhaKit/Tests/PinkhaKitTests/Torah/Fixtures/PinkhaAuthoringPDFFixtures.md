# Original platform-generated PDF fixtures

These are unmodified public sample exports produced by the original Pinkha CoreText/CoreGraphics path on Mac2 with Xcode 27.2. They contain no private draft or user data.

- `PinkhaAuthoringLegacyTagsPublic20261203.pdf`: R9 continuation output, SHA256 `75f22309598dfb279c71ac908f92cc9eb42317fffe1fd2dfeec14ece9758f035`. Its pages render, but native CoreGraphics and pypdf independently find unresolved ParentTree/IDTree references. The generated-structure control must reject it.
- `PinkhaAuthoringStructuredTagsPublic20261204.pdf`: R11 continuation output, SHA256 `99532d08f5fbd9addadb2e63aed2e449a238ee03b14a64643edd4a980ec0d5ec`. It uses the public CoreGraphics 27 structure hierarchy and has a real ParentTree. The generated-structure control must accept it.

These two controls test actual PDF structures. They do not replace the unchanged PDFKit mixed-language copy-order assertions or native app acceptance. Exact input/source/test receipts are preserved under docs/acceptance/pinkha-final04-authoring-20261203.
