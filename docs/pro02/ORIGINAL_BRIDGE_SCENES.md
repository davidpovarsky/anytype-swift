# Pinkha original bridge scene

The actual `SpaceHubCoordinatorView` owns the original P3 `HanlinBridgeHostScene`
above native editor/chat routes. Its existing custom navigation controller hides
the navigation bar, so this consumer explicitly selects `.topInset`: the original
`HanlinBridgeSettingsButton` stays visible and opens the same original settings
sheet, even when the disconnected strip is absent. No extra form, transport,
authentication flow or dispatcher is implemented in this application.

Both existing application targets link `HanlinExternalBridgeUI` through their
same local `HanlinSDK` reference. They require the coherent original root with
the checked retirement/owner-observation/top-inset source currently at
`b9469fb008e61a813a340feebdc8613f3da37c12`. PRO-03 owns the final combined SDK pin;
the earlier Torah-tools-only root is not a complete app dependency for this code.

The view's optional `makeBridgeInstallation` receives its original retained
`SpaceHubCoordinatorViewModel`. The scene only invokes that factory after the
user selects Connect. The original native owner must return the actual P3 client,
fresh SessionProvider, native permission/lifetime validation, synchronous
revocation and throwing native-effect drain. It must register the real account
lifetime and join the previous exact external registration before a fresh
activation. A local embedded session cannot be silently reused for external
control. Pending local work must pass the canonical native/store barrier before
an exclusive handoff.

No such connection factory is invented in the default application composition.
The original settings therefore show a truthful unconfigured state without
callable Connect/selection/write grants. Source/route changes synchronously revoke
and notify the original scene. Visibility uses original reversible suspension;
account replacement or an exclusive successor must await checked retirement and
must fail closed on missing or uncertain native receipts.

The root inherits the application's current theme and Hebrew locale. Live
connection, endpoint/account setup, device authority and signed acceptance are
separate original-owner gates. The parent native runner owns validation; the
original P3 host tests are reused rather than duplicated in this consumer.
