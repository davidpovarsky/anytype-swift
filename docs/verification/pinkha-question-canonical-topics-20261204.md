# Questions: filtering by existing canonical topic associations

Asana child: `1221184648176169` (IDEA03/06).
Declared base: `e23f112a009f69c563c3d1614293cd6d7f2fe426`, including the qualified comparison insertion and original Backlinks intake.

## Requirement and behavior

IDEA03 requests filtering by subject, document and status; IDEA06 depends on the original canonical source hierarchy. The initial free-text question grouping proposal was withdrawn after reading those requirements and the original association contracts. This change introduces no question field, metadata migration, duplicate store or new topic identity.

The questions section can filter by a topic already linked to the current document, the question's current block, or its original semantic anchor. The choice intersects existing search, question kind and resolution filters, retaining the current question order. All topics preserves the existing behavior. The source basket's independent grouping control is unchanged.

Choices retain original provider/canonical identity and the existing localized display formatter. A selected topic is not silently reset to All when it disappears or a read fails. Loading, an accepted empty snapshot, unavailable records and a failed read have distinct presentation. Unusable records do not justify an unassigned or completeness claim.

## Original authority

The existing Coordinator supplies `AnytypeTorahAssociationRepository.listAssociationRecords` with its original Space/document. Its original read validation runs before and after the supplier. The Model calls that supplier under its unchanged native `readNative` / `EditorDocumentWriteOwner.performRead` envelope and validates original ownership again before publishing.

The new transient projection consumes the original `TorahStoredAssociationRecord` values. Exact UTF8 Space/object/block/provider/key values and original question UUIDs determine membership. Semantic membership uses `TorahSemanticAnchorAssociation.decoding` and the original exact `PinkhaSemanticTextAnchor` identity; no display string or text offset becomes an anchor. The original canonical-key/external-ID fallback is a view key only, without changing a payload.

Malformed or future semantic metadata, ambiguous record IDs and foreign scopes cannot create membership. Source-quote roles, unrelated kinds and targets without a current question are excluded. Original association items, labels, provenance and unknown fields are retained. There is no provider fetch, topic assignment or association mutation.

## Request lifetime and preservation

The read identity includes the successful question-snapshot generation and exact current question locations. Display text/status/order is not target authority. A new request clears earlier rows; only its exact generation can accept completion or error. Failed and cancelled reads clear their result. Same-repository access invalidation and disappearance retire publication synchronously. Original owner retirement is revalidated without substituting an owner or inferring access from cancellation.

Only three existing consumers change: Coordinator's additive read supplier, the Research Workspace Model and its View. The new Core projection/request state is genuinely used by those consumers. An inverse of the declared edits reconstructs every existing file's complete base bytes. Original ResearchModels, ResearchRepository, native store, session, semantic decoder, owner, save/CAS, transfer/insertion and provider methods remain unchanged.

## Qualification cutoff

**Source implementation only. Seven new native methods and three exact App grammar parses are NOT_RUN at this cutoff.**

Prepared methods cover the original canonical codec and document/block/semantic targets; exact-byte provider/key/scope separation; malformed/future/foreign/ambiguous records; original board filter intersection and ordering; actual location/read-generation identity; superseded and duplicate completion; and failure/cancellation/retirement. Constructed negative records are explicit controls, not provider observations or real native-owner substitutes.

Mounted App topic reads, permissions/account/window transitions, accessibility, iPhone/iPad and release acceptance remain open. The bounded Core methods and grammar checks cannot close those original product gates.

## Source review follow-up

The exact question-location input is constructed once when the original question reload accepts its snapshot, and cleared synchronously when that reload starts. Repeated SwiftUI View/row reads reuse this same immutable input. This preserves the original successful snapshot UUID and all location/cancellation semantics while avoiding repeated location-Set construction in a long document. The Core projection, seven prepared test methods, Coordinator supplier and View are unchanged. Native qualification remains pending.

## Native qualification — 4 December 2026

Frozen code: `1be56c406eeb62acc030cc622ab36851277c6b9e` (the cached-input successor of `0886df9425b11fbe426beae653a6e4b71daa89c5`). The source-only statements above retain their historical cutoff.

The original full PinkhaKit package ran **exactly the seven new `PinkhaResearchQuestionTopicsTests` methods: 7 passed, 0 failed**, on Apple Swift 6.4.2 with the original clean TorahInspectorKit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. Native execution ran from 20:27:59 to 20:28:48 UTC. All **230 captured inputs** were byte-identical before and after the run. Earlier accepted methods were not selected.

The three exact App consumers each separately passed `swiftc -frontend -parse` (exit 0). This is grammar validation only. The entire job was terminal at 20:28:49 UTC; the shared native slot was then released.

The admission checks recorded complete `ps -axo pid=,comm=` output and classified the five exact compiler names (`swift-frontend`, `swiftc`, `xcodebuild`, `swift-build`, `swift-test`). No matching row was present at the initial, native-test or App-parser admissions. The full command occupies the final column; the earlier middle-column truncation issue is not used here. Fresh resource measurements, the existing isolated cache pin and the exact original dependency were also verified. This evidence describes those three observed admission instants, not continuous host monitoring.

### Exact source bindings

| Path | SHA256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift` | `6a81e0205988f5b87d32d60547dc0d7e131bd5802fd95400b652121b6c2b52e5` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `437506586131035f6e15cddbd6d06008750c338621b7ebaf7953ff4ec730b741` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `416a734c47c953e95775333e4f8f91772e676bf238e90dba7f9bfb810da11ec7` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionTopics.swift` | `95fe175d2f26352731cc073778536526d70325b825176e4f0d1d277b0134b0c7` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionTopicsTests.swift` | `abd33433ecfc5c6f6ebfce0b257214f244c749a4b691176c4928514e3655542f` |

### Preserved receipts

| Evidence | SHA256 |
| --- | --- |
| Native result | `4de936a7063147103fd30ff98295335907fa689dd2695f95eee7f40426116bc3` |
| Native log | `4bcdb4a7baba6d4d2bac99612efe57d6530cf3601d8b65c2750443cda4dc3ee8` |
| 230-input manifest | `c9b866fbc39e9fdd74a8933b9944b2610ad1ae681e9a3c7cc7416da50d00021a` |
| App grammar result | `65a50065c42d77ed6a548cb039e22036fe15824815265ec7fc207e7b1ce067ab` |
| Runner | `cd342d51732b679a83c94a981cbe4a38bf2798b66bd4949326c7dcb94d1d4f0f` |
| Admission | `3850ed8245aa763fe6e653efc1d046634b44b5c8b9b38efa8706d616cf5f6c62` |
| Closed private evidence packet | `8a205964b8b16907f5a5039379ad6eafee4b27a2161a6c06df22b96315254c51` |
| Packet member manifest | `ed4eb5f10a4d3fc97f92c9bfcc26db63a95e744fdcde67e23936d84cff5b8659` |
| Independent dual-host receipt | `367a066afaf1c81e792d53ede7d7c57a2ae5c12f57e048dabbf0263953d2ae7c` |

The closed packet is 140,781 bytes, with 16 regular members and 15 indexed inputs. The exact packet and every indexed member were read back on the Mac and development server; an independent second development-server read at 20:34:56 UTC verified the packet, receipt, member bytes and three compiler admissions. Private process records and operational paths remain outside the public repository. The encrypted archive was not retried after the known shared quota failure; both verified host copies are retained.

Independent source review accepted the canonical projection/read envelope and the final cached-input delta. Mounted App reads, real owner/permission/account/window transitions, accessibility and iPhone/iPad product acceptance remain open. No provider, native producer, persistence, canonical identity, original save/CAS or release gate is certified by this component result.

## Source review correction — accepted empty question snapshot

After the native cutoff above, root review found that the Model's cached-input assignment used nil for a successfully loaded empty question snapshot. With a topic still selected after deleting the last question, the consumer then showed an unavailable-topic message even though the question read had succeeded.

The bounded correction constructs the same exact input for every accepted question snapshot, including an empty one. This still triggers the original association read and requires its actual acknowledgement; it does not invent empty association records or infer read success. The selected topic, snapshot generation, cancellation, original ownership validation and read envelope are unchanged.

Only the App Model changes. The Core projection, seven native test methods, Coordinator and View retain their exact qualified bytes. Their historical receipts remain at the original cutoff without a replay. The changed Model's own syntax qualification is NOT_RUN at this source-only follow-up.

## Corrected Model syntax qualification

The exact follow-up Model `6c6ee9c3d49876e028839ff4e38f921a432954a2ee0bdd25da3e1548721f029e` at `7a81e753976c4b652b7e563981bd60f21d04edec` passed its single `swiftc -frontend -parse` invocation at **20:53:52 UTC**, exit 0, with an empty parser log. Source bytes were unchanged after execution. The earlier source-only follow-up remains historical.

The prior r2 wrapper failed with a Python `NameError` while writing admission metadata, before dispatching Swift. Its literal error and exact original request are preserved. The distinct r3 corrected wrapper executed only the one Model grammar check; it did not replay Core methods or the two unchanged App consumers. Its closed evidence also explicitly distinguishes a reconstructed old-script logging copy from the exact original request. Neither artifact changes the actual parser result or source binding.

Fresh measured preflight showed 49% system memory free and 67,201,523,712 free disk bytes; the final-column five-name compiler admission had no matching row. The original r1 frozen source and its 230-input manifest remain unchanged. The unchanged Core/test/dependency qualification and unchanged Coordinator/View grammar receipts are reused only at their original exact-byte cutoffs.

| Follow-up evidence | SHA256 |
| --- | --- |
| Exact one-file grammar receipt | `4f32c1447c43021984769614c9c11c75dd1d1237a6dd4464b2088fecf1d59971` |
| Closed 91,388-byte evidence packet | `b2ea57ec9f38f9363ffd6a4b2db996765104e4d6954d0e07071d42572ea50a55` |
| 12-member index | `49372452ecc77d62e912073ce3c0e059e18040c5b299db43584a9e6da738d6a8` |
| Independent dual-host receipt | `764cab681b1b2b9aee117b7e8a5a875abab018fc739cdf7157dce24e6742d182` |

The Mac and development-server copies contain 13 regular files, with all 12 indexed members verified byte-for-byte and independently read back again before this publication. No encrypted archive PUT was retried. This qualifies source and syntax, not a mounted empty-question/topic interaction or full App acceptance.
