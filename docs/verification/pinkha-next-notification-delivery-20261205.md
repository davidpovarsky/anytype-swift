# Original notification completion and expiry

Task1221195929989278; owner engine_editor / agent-3f0aa566e5f5467cb3a39b8f30884658; conversation conv-255b921ab603498188a57fe1ea49dfdb.

## Original behavior and correction

The original extension retains its callback after normal delivery, so expiry can invoke the handler again. It also exposes the mutable formatter content to expiry. If mutableCopy does not produce UNMutableNotificationContent, didReceive returns without invoking the original callback.

A complete helper inside the existing NotificationsCore package owns each request's immutable fallback and original callback. An NSLock protects updates and the terminal transition. Pending state is cleared before invocation, and the callback runs outside the lock. Normal result, error and expiry converge on the same completion. A coordinator keeps reused extension instances and late results bound to the correct original request. Finishing releases the callback's captured resources.

The original extension begins this delivery before requesting a mutable copy, and immediately returns the original fallback if that copy fails. Every original success/error path uses the same delivery. A complete body/userInfo/badge snapshot is stored before original Intents processing; expiry reads that copy instead of concurrently reading mutable formatter state.

Original formatting, attachment categories, plural/localization logic, signature validation, decryption/key services, badge policy, group/Intents helper, notification entitlement and AppGroup remain unchanged. Original manifests/dependencies are unchanged. This does not cancel an already-running original decrypt or redefine its side effects.

## Ownership and source integrity

All95 GCP worktrees were clean for the exact scope; the current Mac2 original extension matched the source bytes. Current Asana/Heartbeat showed no competing notification writer, and the parent allocated the narrow original repair. FullApp/SDK/Properties owners retain their scopes. Baseaee45c48a8393f35aead38ceca1583ba95489f3c preserves the required current shared ancestry.

Three product/test files change: original NotificationService.swift, complete new NotificationContentDelivery.swift under NotificationsCore/Center, and11 tests in the existing original test target. The original formatter and makeFakeUser source text were checked unchanged. Exact before/after SHA256, actual local path history, original manifest hash and grammar receipts are under docs/validation/20261205-next-notification-delivery/.

## Actual validation

Three real Swift grammar parses exited0. They are not module typechecking or runtime acceptance. Eleven XCTest methods are authored, using real Apple UNNotificationRequest, UNMutableNotificationContent and UserNotifications objects. They cover original fallback fields, exactly one callback, mutable/final copies, ignored late work, concurrent completion/expiry and snapshots, separate request identities, callback reentrancy, callback release and expiry before a new request.

All11 tests are NOT_RUN at this source handoff. The original empty Swift Testing example is preserved and is not counted as acceptance. The preferred native route is the complete original NotificationsCore package on an actual supported Catalyst destination, keeping manifests and original host pins. Original AnyCryptoSwift0d7429888f8ec60d1730341ff1122d5ddf0ff1ab depends on original BigInt/swift-crypto; SecureService has no external package dependencies. There is no substitute SDK module. Native dispatch waits for coordinated host admission.

Full extension integration, real system delivery/expiry, encrypted payload rendering, Intents presentation, badge interaction and iPhone/iPad/physical-device acceptance remain open. Helper fallback tests do not fabricate an operating-system mutableCopy failure and do not qualify that full extension branch.

Publication uses the existing strict-host-key GCP-to-Mac1 route after Sentinel new-script internal errors. The verified Mac1 source remains authoritative; no repository or build copy is created on GCP, and no resource limit, foreign job or service is changed.
