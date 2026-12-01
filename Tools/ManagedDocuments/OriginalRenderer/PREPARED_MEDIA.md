# Prepared native media presentation

Status: SOURCE_ONLY_NOT_COMPILED. The three new UIKit component cases are NOT_RUN.
Native attachment/asset receipts retain their previous source scope; this slice
does not re-label them as original-renderer media acceptance.

## Existing native authority

ManagedAnyAttachmentPresentationProvider is a read-only helper over an existing
AnyNativeManagedWorkspace and exact UnifiedDocumentReference. It awaits the
existing performEditorOperation callback, constructs the existing SDK adapter
inside that borrow, checks its exact scope and invokes its original assets/readAsset
methods. Metadata selections come only from the authenticated native asset listing
in this exact provider lifetime. Their private ticket is presentation state, not a
native identifier or bearer capability. The subsequent content read independently
checks current identity/account/run/Space, MIME, size and SHA256. That content
endpoint does not itself return the filename: display metadata remains the exact
immutable native listing record. Caller-constructed asset DTOs and selections from
a different provider lifetime cannot enter this helper's presentation read. The helper creates no runtime, journal,
cache, local file, native row, attachment identity or document copy.

The mount owns the helper and must retire it in its existing revoke path. All
pending reads must be awaited/drained; use the existing mounted owner rather than
starting a detached task. A later retired/cancelled owner refuses presentation.
The internal assets method returns a page of opaque selections and the original
next cursor; read accepts one of those selections. The returned immutable data is
a native asset readback, not an edit, source-import
ACK, remote convergence proof or continuing authority to access the account.

## Original visual components

The original BlockFileView accepts an explicit prepared metadata presentation.
Its ordinary BlockFileConfiguration(data:) constructor still selects the original
document provider. The prepared constructor never resolves that provider and
never casts a managed file ID into Heart targetObjectId. Unavailable prepared
content clears the previous image/name/size, cancels the old subscription and
retires its delivery generation so an already-queued old callback cannot replace
new prepared metadata.

The original BlockImageContentView accepts an explicit UIImage or unavailable
state. Entering prepared mode cancels, hides and detaches the old downloader-owned
UIImageView and installs a fresh UIImageView with the identical original layout.
An already queued Kingfisher completion or fade can only mutate the retired view,
which no longer participates in the visible/accessibility hierarchy. Cancellation
alone was insufficient in the original pinned Kingfisher8.2.0 path because a queued
retrieval or already-started transition can still assign old pixels. Repeated
prepared updates reuse only the new direct-image view. The existing tap closure
reads the current imageView property. Returning to ordinary mode clears prepared
pixels and uses the original Heart image path; the next prepared transition again
retires that downloader-owned view. No wrapper or downloader implementation changed.
The native helper can derive a display thumbnail bounded to at most4096 pixels
per side from the exact original asset bytes. It does not convert/rewrite storage.

## Caller integration still required

The original mount/model/projection/viewmodel builder stays with native_editor.
The mount must provide the metadata/image through these explicit configuration
constructors, retain the original native attachment identity separately and clear
prepared media when the owner/document/view retires. Do not pass a native managed
file ID to Heart FileDetails, targetObjectId, ImageMetadata or PreviewRemoteItem.

Native managed attachments are a separate original signed dataset. The inspected
Any editor schema has image/table kinds but no canonical file-kind mapping.
This slice therefore does not invent a body row, URI, Heart file object or table
identity, and does not advertise a richer editable block capability.

PDF and arbitrary-file bytes are available through the same original read.
A coherent original preview/export callback remains to be integrated; the current
PreviewRemoteItem owns the Heart downloader and cannot be reused by substituting
a native asset ID. Retain these bytes and original metadata without flattening
the PDF or silently converting it into another body format.

## Qualification

Select ManagedAnyMediaPresentationTests.swift explicitly in the derived original
framework test target. It exercises the actual existing file/image UIKit views
with prepared fixtures, exact Hebrew/Unicode filenames, replacement, explicit
unavailable clearing, and an old callback target that cannot repaint current pixels. It is not a native/live/three-application acceptance test.

The original frozen55f42/d527 framework R2 inputs and tests stay unchanged.
The four changed original visual leaves plus new adapter/model/test/documentation
form a separate successor that needs actual Apple compilation and then the
original mounted native asset round trip. No unchanged cohort is repeated.
