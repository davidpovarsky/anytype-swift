# GNU7 entry, action and loader custody correction

Status at this source commit: **received-source correction only**. Independent correction review and one new focused fake-I/O worker remain pending. Preparation7 is not installed, and the thirty-four remaining GNU observations have not run.

This additive folder preserves four concrete source findings against the prior `bba55b95b827f96b4710b511abab8a62d0e84b1e` carrier:

- The same-PID source entry could lose an acquired descriptor before list registration, retry an uncertain close, and stop cleanup early.
- `run_action` could retry an uncertain executable close and skip independent selector, stream and direct-child cleanup.
- The embedded supervisor loader still named the earlier supervisor byte size and hash.
- That loader's incremental old/next traversal could retry an uncertain old descriptor and lose the new descriptor when the old close raised.

The corrected entry and loader preallocate two custody records, mask descriptor ownership transitions, mark each close uncertain before its sole attempt, retain uncertainty, and attempt independent certain cleanup. Both require positive complete descriptor closure before the original same-PID execution handoff. The action supervisor keeps one executable record and independently attempts its original bounded final cleanup steps; all errors remain fatal.

The current parent embeds the exact corrected loader and binds the exact current supervisor. The entry and six-control installer carry the resulting source pins. The complete fifteen-rule forward/inverse proof reconstructs every changed whole source in both directions. The intermediate fourteen-rule literal-only checkpoint and every finding remain in this folder.

| Current control | Git blob | Bytes |
|---|---|---:|
| Core, unchanged | `8a94cb603657bbdbedec23333a9dec510815f7b0` | 120,332 |
| Supervisor | `f2c2a0878a4750890b97ce2ec60492b110e7a4b5` | 90,555 |
| Parent | `f35c730321451a635afc1d77cfc2d9bef0b5075e` | 69,621 |
| Entry | `20d30e5befa8b2b6626cca5a548d62681721d76d` | 6,844 |
| Installer | `6096d6f2d8e6efd01b5f9d2700c80e092e5d3cde` | 959,933 |

The six installed raw controls total 826,704 bytes. Rounded files plus the unchanged 131,072-byte directory/parent reserve total 970,752 bytes. The encoded payload is 936,635 bytes; payload, source and allocated reservation each remain under their original 1 MiB ceiling. The original individual limits, resource floors, deadlines, source checks, input policies, action vectors, output limits and outer f9 requirements remain in force.

The unchanged core and parent `opened()` methods retain their separate source peer and the one accepted focused26 result in the parent carrier. This change does not replay those26 cases, shared64, the original19 GNU observations or the earlier pure8 regression. N owns independent review and the new focused entry/action/loader fake-I/O source; Root owns review and any later actual call. Synthetic evidence cannot grant physical GNU, journal68 or native56 acceptance.

The mandatory installer basename remains `install_journal68_gnu_controls.py`. The exact mandatory arguments and current entry tuple are in `contract.json`; an actual independently qualified preparation7 owner is still required. No target call or source/cache mutation was performed while authoring this folder.
