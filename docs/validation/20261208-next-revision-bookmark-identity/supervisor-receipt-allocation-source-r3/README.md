# Original supervisor receipt allocation R3

The original supervisor now reads the complete receipt through a private anonymous buffer and closes those mapped pages before the standard JSON decoder builds the full object graph. The original producer compacts only receipt.json written by save(); every other writer keeps its byte-identical default formatting.

## Exact code

- Supervisor source: 22,332 bytes, SHA256 8782c23919816b4466b9f50fac41ca9dbabf8e5368f2e8f8779aa1823778d80a.
- Original producer derivative: 53,129 bytes, SHA256 576616651edccdabb93a1ef46a4b9aa22195e40d9932bed9f21221675127b23d.
- All eleven other supervisor helpers and the top-level lifecycle/24 MiB guard are unchanged.
- All thirty-four other producer functions and ten nonreceipt put callers are unchanged. Exclusive temporary creation, newline, flush, fsync and atomic replace remain original.
- The complete historical input changes from 3,883,719 to 2,461,327 bytes by removing formatting whitespace only. Every JSON value remains identical.

## Actual Mac function observations

These finite observations use the original Xcode Python 3.9, the original fifteen imports and argparse, and complete unmodified sha/regular/reconcile bodies. They are function controls, not whole-supervisor or Native acceptance.

| Input / implementation | Observed kernel maximum RSS after reconcile |
| --- | ---: |
| Original receipt / original implementation | 31,244,288 bytes |
| Original receipt / R2 string sharing | 29,605,888 bytes |
| Original receipt / R3 anonymous buffer | 25,886,720 bytes |
| Complete compact receipt / R3 anonymous buffer | 24,281,088 bytes |

The last observation is 23.15625 MiB, below the unchanged 25,165,824-byte limit by 884,736 bytes. This is one observation on the full retained historical receipt; it is not a whole-supervisor qualification or general maximum over future receipts.

The compact control first executed only the exact producer put in a new Root-owned private directory. The original receipt's complete bytes and file identity were unchanged. A separate process then measured the exact R3 function. Its control-only phase path adapter preserves the complete historical phase string and redirects only receipt.json to the owned compact copy. It does not alter the function under measurement or original source data.

Full value SHA256 is 49beec42a8892eea7b3833b8a15de788ce32331b8b7c5681775de7ad2738b689. The measured result truthfully records its new receipt path, bytes and hash. After only those provenance fields are normalized for comparison, the entire original result digest remains fcdb1ed47a6c551f88dc874dcf866dd8b8069a0f5a8c0ee065d93556ef2d5dc7. The actual unnormalized result has its separate digest in the evidence.

## Independent controls

Engine's complete source review 237ace8d found no requested correction. The original eleven rejection, eleven encoding and five sharing/aliasing cases, twelve additional real-file boundaries, three writer cases and two complete decoder cases passed. Actual partial reads, source truncation, path replacement, descriptor replacement, UID/path/size guards and the anonymous snapshot's independence are included.

Anonymous mapped pages are outside tracemalloc. The peer's traced control did not demonstrate a traced reduction and makes no such claim. Its frozen report predates the combined Mac observation; the separately dated Mac evidence above supplies that later result.

## Remaining acceptance and custody

The complete original supervisor and actual native lifecycle still require qualification under the original 24 MiB gate. No Bookmark candidate or replay is authorized by this source delivery. Original baseline 13 PASS / 2 FAIL, eight assertion events and the prior full wrapper memory failure remain preserved. App, device and TestFlight acceptance are not claimed.

This branch contains only the original source derivatives, explicit source-control code and safe own facts/hashes. Complete historical receipts, foreign lease values, private control fixtures and raw transport wires are excluded. Root owns the narrow memory and receipt-serialization continuation; original producers, source files, allocations, dependencies and all consumed phases remain protected.
