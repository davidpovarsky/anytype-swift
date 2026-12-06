# Original AnytypeURL identity
Base: 5380ec83f4948eade265b09c421f93fd5c2f6f4a. Original production API and six compatibility methods remain unchanged.
The original component reader globally decoded escaped delimiters before parsing. A real full-package Catalyst control reproduced ten failing identity methods (33 assertions) while all six existing methods passed.
The repair establishes native URLComponents boundaries first, decodes readable data only within those boundaries and preserves encoded separator/percent/control bytes. It reuses the original Foundation parser and serializer; no new URL scheme or canonical identifier normalizer is introduced.
BookmarkService persists absoluteString. URLInputView and ProtobufSupport reconstruct from that representation, so URL-based bookmarks must retain the same target through a save/edit/read round trip.
One new mixed-Unicode fixture now constructs its native URL from an explicit ASCII-encoded literal; the prior raw-Unicode URL(string:) fixture itself encoded existing percent escapes twice. All expected readable strings and identity assertions remain intact. Two additional methods protect encoded versus literal plus and escaped path-dot segments.
Apple documentation: https://developer.apple.com/documentation/foundation/urlcomponents and https://developer.apple.com/documentation/foundation/urlcomponents/percentencodedquery .
Native candidate19: NOT_RUN. Additional opaque mailto/URN cases retain encoded data without adding any scheme policy. App/extension/device consumers: NOT_RUN.
