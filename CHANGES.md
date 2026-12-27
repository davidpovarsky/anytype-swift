# Changes

## 2026-12-27 — Welcome buttons

The fixed-height welcome buttons truncated English labels and crowded Hebrew letters at large text sizes. The welcome screen now lets both buttons grow around their labels and scrolls only when the content cannot fit. Preserve the original normal-size layout, headline treatment and fixed button heights elsewhere.

Two upstream connections are marked `Fork: PinkhaWelcomeLargeText.`

- `Anytype/Sources/PresentationLayer/Auth/PrimaryAuthView/PrimaryAuthView.swift` calls the layout helper on the private welcome stack. After a merge, check that only this screen opts in and that the terms remain reachable on short phones.
- `Modules/DesignKit/Sources/DesignKit/Components/StandardButton/StandardButton.swift` calls the frame modifier at the original height constraint. The private background and clipping shape must enclose the padded label. After a merge, keep this call before the background and check the default fixed height elsewhere.

See `docs/FORK_DECISIONS.md` and `AnytypeTests/PrimaryAuthLargeTextTests.swift` for the layout decision and regression coverage.
