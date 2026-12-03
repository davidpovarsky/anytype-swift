# Original native Torah property picker title

The original `TorahNativePropertyEditorView` passed the fixed Hebrew schema
`definition.name` to its navigation title. The same view already uses
`definition.kind.searchScope` to configure the original shared search presenter.
The title now reads that scope's existing localized `title`:
`Loc.Pinkha.Torah.sources`, `topics` or `words`.

No stored property name or value is translated. The three separate native writing
Types remain `chiddush` / חידוש, `article` / מאמר and `research` / מחקר.
The original bootstrap creates each native Type separately; the original Torah
native provisioner requires three nonempty, distinct Type IDs. The same shared
TorahSourcesSearchContentView, presenter, session/repository and Inspector routes
are retained. AnyNativePropertiesView retains its original native catalog/Type
picker and document-scoped shared Inspector layer. No hierarchy is created here.

The protected baseline586c98, currentd012 and FINAL03 peer0eab complete files are
byte-identical: blob60c5d0027a257bae83d99bfa7b296ee8d966e8ed,
SHA256db36e0f904895fb97726ee57312be1fc784db4d8696c96368f7661c694245a5f.
The complete preimage and literal one-line inverse are retained beside this file.
The inverse was applied and restores the whole source exactly.

There are no new strings or tests that merely duplicate this one-line expression.
The current original native UI title and complete Properties runtime acceptance
remain **NOT_RUN**. This source correction does not claim three-Type native
provisioning, persistence, eight-cell UI parity or any complete product gate.
