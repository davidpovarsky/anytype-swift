# Native ACL errors at the shared HTTP boundary

The independent mixed-version owner/member scenarios reached signed writer, reader,
restored writer, and revoked-reader assertions on both original runtime orientations.
A revoked write was correctly refused by the native tree with
object: AddContent: insufficient permissions, but the generic HTTP operation mapper
returned500 internal. Native authorization itself was not bypassed.

The shared sdkOpError now recognizes the typed list.ErrInsufficientPermissions,
including wrapped and joined errors, and returns the existing403 acl.forbidden
envelope with a static public message. Current reader and cancellation mappings remain
unchanged. An untyped lookalike still returns a sanitized internal error.

Oracle Go1.27.4 compiled the complete server package against exact Any base41c07bd
and SDKc1fd59 (713 byte-verified SDK source files). Four test methods passed:
three existing mapping methods and the new six-case native boundary method.
There are nine leaf cases, ten Go pass records including the parameterized parent,
zero failures and zero skips. Source bytes stayed unchanged; the owned process group
was absent at original completion. See original JSON log and result.

This is a focused component qualification. The original mixed-peer failures remain
preserved; the new runtime binaries and post-fix native peer scenarios are pending.
No Apple build, full T2 acceptance, or physical device acceptance is claimed here.
