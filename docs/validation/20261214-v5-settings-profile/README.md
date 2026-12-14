# Settings account lifetime and RPC admission

The original Settings screen deferred a profile-name write, then looked up the mutable current account when dispatching. A retained screen could therefore target a replacement account. A pre-service guard alone also did not cover suspension before the original native invocation.

The screen now captures its original AccountData, original EditorDocumentWriteLifetime, and token. Identity comparisons use exact UTF-8 bytes. Profile events, debounce entry, and dispatch must still belong to that context. The name is captured at the event, and the original account profileObjectID remains the target. The original account dispatch binding also validates admission after service suspension, including logout/login ABA. If the original account manager provides no lifetime, an inherited dispatch binding is preserved.

Noam reviewed the original Settings/Coordinator callers and original Invocation/EditorDocumentWriteCapture mechanisms. No stricter inherited editor binding was found on this Settings path. This does not claim arbitrary future binding composition.

The eight existing Settings regression fixtures are unchanged. Source review is complete; native baseline/candidate acceptance is pending. A separate original Invocation admission fixture is being prepared. No build or runtime PASS is claimed by this commit.
