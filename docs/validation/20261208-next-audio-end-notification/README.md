# Original audio completion belongs to the current item

The original AnytypeAudioPlayer observed every AVPlayerItem end notification and always reset its own current item and notified its delegate. A different player's item, a retired item, or a non-item sender could therefore trigger the current audio completion path.

This change stays in the original player. It retains one original Combine notification subscription, uses the existing receiveOnMain() operator, and checks exact AVPlayerItem identity after main delivery. Only the identical current item reaches the unchanged original seek-to-zero and delegate handler. The original interruption observer, periodic time observer, AVPlayer, shared audio player, audio session, playback commands and all other original functions are preserved.

The original sinkOnMain helper chooses its behavior from the subscription thread, so it cannot guarantee later background notification delivery for this MainActor-created owner. The existing receiveOnMain operator explicitly schedules every emission on DispatchQueue.main; its implementation is unchanged. The MainActor.assumeIsolated pattern is already used by the same original player's periodic observer.

Eight original App-target tests use the real player, real local PCM AVPlayerItems and actual NotificationCenter delivery. They cover current completion and actual seek, different same-URL item identity, retired delegate/item, nil/non-item/no-current cases, background delivery, a queued stale notification across replacement, and valid completion after ignored foreign events. Background posting threads and readiness/seek waits are finite. The full fixture is identical in the paired baseline and candidate.

Source permission follows the user's original-editor/media scope and Root's exact two-path continuation after current Asana/Git/Heartbeat and the original bounded three-host observations. Unknown registrations remain unknown. No global ownership map, SDK, renderer, test host, runner, current App producer or other owner's source was changed.

Swift compilation, all eight App methods, devices, shared integration and runtime acceptance are NOT_RUN. The existing original AnytypeTests / Anytype.app route and its retained owner/resource gates are required. Source capacity remains160MiB disk/256MiB RAM; no Native allocation is introduced.

Primary Apple contract: https://developer.apple.com/documentation/avfoundation/avplayeritem/didplaytoendtimenotification — the emitting item is the notification object, and delivery may use a different thread from registration. Public documents contain only original code and this worker's own source evidence; private ownership records are referenced by hash.
