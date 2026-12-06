# Bounded pure-Hebrew paragraph investigation — rejected

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`
Agent: `agent-ebb7b5e133444fe2b05edab1e3730b6d`
[Original open requirement](https://app.asana.com/0/1219604672449660/1221175029626881)

## Result

The exact original valid pointed-Hebrew source still cannot be laid out by the bounded native constructor. The narrowly proposed forced level-one option was **rejected by actual native evidence**. No production exporter, renderer, test assertion or source text was changed.

All 18 short controls have byte-identical complete output between the default constructor and the forced-level constructor. The records compare fonts, glyph IDs, source indices, advances, positions, matrices, run status, typographic/glyph bounds, line breaks, frame origins and complete consumed source ranges.

For the exact original 12,430 UTF-16-unit / 12,430-scalar text (12,431 units with the writer's final newline), **both constructors return nil**. The proposed option therefore provides no fix and must not be adopted.

| Native fact | Result |
| --- | --- |
| Mac1 installed toolchain | Xcode27.0, build27A266a, Swift6.4, macOS27.0 SDK |
| Frozen probe SHA-256 | `1b8bd69e91fcecc538b160e9d6cda5c8bb6d862583602cdf56ee094d1ab7b81f` |
| Compile | Exit0, 01:23:30–01:23:32 UTC on2026-12-06 |
| Probe execution | Exit1, 01:23:32–01:23:33 UTC; rejection is intentional |
| Default options | nil; Apple's work limit remains enabled |
| Candidate options | ForcedEmbeddingLevel1, AllowUnboundedLayout=false |
| Short controls | 18/18 complete output hashes equal |
| Exact original long paragraph | Default nil, candidate nil |
| Default/candidate constructor durations | Approximately3.53ms /3.23ms; one local observation |
| Source UTF-8 SHA-256 | `c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235` |
| Native JSON SHA-256 | `bd18806be57e2d8015daded902368ae51c5af36f92defa16cdda3e6247d33033` |
| Native stdout SHA-256 | `0c93b1da3908239cf30bb503bc8d8e97eee888f69756350d9060ef7b3596d74d` |
| Executed binary SHA-256 | `1639958336440e1f1fe8711f7f2981d4ba699dc754318f1d529d65b1474c5d4f` |

## Original source and scope

The exact initial failure was recovered read-only from the original r0 indentation fixture, SHA-256cfed2261d4dfc41d60664da8ee109c154147cd449ffc93138c45824338c90cb9. It is one complete child paragraph of a real anchored native footnote, not an invented long-input surrogate.

The retained original compact and full packets are72f86ffce26b8e0ae51dab2cfed180d30d29927b7234c84ca1dce9dd4a720ed3 and2a2c20655b61573214cd2b9a954b1bd75915b96003aa01e69e475925ef122d97. They were hashed again without mutation. The original failure and the separate four-paragraph geometry acceptance remain distinct.

Read-only searches covered2,177 relevant text files in the earlier export/probe trees and1,161 in the original indentation tree. No earlier forced-embedding/unbounded/disabled-bidi experiment was found in that scoped search. The original Asana audit expressly stated that it had not run one. This does not claim an exhaustive search of every historical artifact.

The current original writer supplies an explicit paragraph base direction and native Helvetica fallback at9.5pt for footnotes. The probe preserves those original font/style values and the complete paragraph. Its candidate set is deliberately restricted to Hebrew letters/marks, ordinary spaces/full stops and the final newline; Latin, digits, directional controls, emoji, tabs and internal newlines are excluded. No production admission helper is introduced.

The hypothesis followed the level-resolution rules of [Unicode UAX9](https://www.unicode.org/reports/tr9/tr9-52.html): for this restricted RTL subset, marks and neutrals can resolve to the same odd level. This was an inference to test, not proof that CoreText would accept the long paragraph. The native result rejects it.

The installed original CTTypesetter.h is SHA-256eb20e3035f3b5e9ada9265b020d4d0918c1e488e8cb90f6fb7e2e04f781523f0. [Apple's typesetter documentation](https://developer.apple.com/documentation/coretext/cttypesettercreatewithattributedstringandoptions(_:_:)) describes the default effort boundary. AllowUnboundedLayout=true remains excluded.

## Ownership and custody

The isolated evidence branch descends from the current qualified root14801e80176c86f80ccb45a08c7ba995430641cf. Its production writer remains byte-identical, SHA-256d86e94faef3f755763ef59131826dd75aa2ee247de9301d939b63aafdf840936.

The actual run used a private Mac1 source/cache and no simulator. Fresh admission recorded UID2953/3500,3159global processes,39%memory available and32,156,565,504disk bytes. Root and Quick Capture native lanes had already closed. No foreign process, lease, limit, permission or cache was changed.

The closed private evidence includes source, controller, original-read audit, original headers, exact executed binary, all36 short-control layout records, complete original long text, logs, source hashes and native admission/postflight. Its external receipt records the final packet hash and independent full member readback. Root owns encrypted archive upload.

This is a rejected hypothesis, not PDF feature acceptance. The long-paragraph issue, strict mixed-copy/color gates, full App and device/release acceptance remain open. No prior accepted suite was replayed.
