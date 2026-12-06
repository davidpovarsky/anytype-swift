# Original Darwin creation-time source contract

This is a static read of Apple's original xnu declarations and manuals. It does not identify the installed Mac SDK ABI and does not execute a native method. The exact source blobs and SHA-256 values are recorded in `darwin-creation-time-source-contract.json` so the host reader can compare the actual installed declarations.

The original API represents creation time as a native `timespec` through `ATTR_CMN_CRTIME`. The getter's attribute buffer starts with a uint32 length and packs returned attributes at four-byte boundaries, including64-bit fields. The setter receives only the attribute payload, without that leading length. The actual native time_t/long widths and layout must be established from the installed headers; the earlier Python float is not a source of nanoseconds.

Both operations can use `FSOPT_NOFOLLOW` for the final component. Ancestor/root identity checks remain necessary. The original setter manual also documents that an earlier MODTIME assignment can lower CRTIME, so extraction and other metadata restoration must finish before replaying captured creation time. Native errors or unsupported attributes remain failures.

For the owned cache restoration, the proposed read must bind every original node to the retained inventory and actual before/after stat and floating-point birth observations. Replay is limited to the separate restored copy, followed by the unchanged full content/metadata verifier and an additional exact native-timespec comparison. R5's genuine birthtime failure remains preserved. Nothing in this source contract authorizes a source-cache write, deletion, retransmission, relaxed timestamp check or ownership release.

Primary sources:

- [Apple xnu attr.h](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/attr.h), blob11fd4909cf21ecf3a7fd2cbab34c456ce8c7cc0a.
- [Apple xnu getattrlist manual](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/getattrlist.2), blob8429aa7b281b4b39966639e95e2ab99a25bfb9a9.
- [Apple xnu setattrlist manual](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/setattrlist.2), blobeaac65e102e80477c55cc5857a33c301a33864ca.
