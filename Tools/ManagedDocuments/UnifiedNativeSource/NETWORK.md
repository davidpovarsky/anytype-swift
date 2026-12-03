# Signed native peer acceptance after Unified Documents v1

The production source remains d5279d963e2ae43d554956981fd7e484e19bdfe4.
This is a test-only successor, not another runtime build. The exact added test
is in network-test.patch, with source/command/log hashes in network.json and
the closed original attempts in network-evidence.zip.

One selected native test passed in 4.20 seconds. Two actual SDK peers with the
same synthetic account and distinct device keys exchanged signed Unified
Documents history receipts. A later peer edit stayed current while the
earlier operation was reconciled. After closing and reopening the receiving
SDK/database, an exact 4 MiB incompressible asset arrived, retained its native
reference/digest, and an exact retry created no duplicate.

The original ec3aba18 harness injects discovery only. The handshake, ACL,
signatures, data transport, native asset API, CAS and historical receipt
validation remain the original implementations. HTTP admission is separately
covered by the original d527 HTTP lifecycle test; this test invokes the same
bound mutation handler with the actual SDK account scope.

The first wrapper timed out during compilation and executed no test. The next
attempt exposed a test expectation error: native _addSeq is a per-host local
materialization sequence. The corrected replica comparison excludes ONLY
_addSeq; signed change CID, operation fingerprint, all native versions/traces
and content fields still must agree. The same-peer historical record remains
fully compared. Raw receipt JSON is not a global canonical hash or portable
projection/CAS token. No production verifier was relaxed.

This qualifies the new peer-history and large-asset inputs. It does not claim
a remote-server acknowledgement, global exactly-once semantics, installed
three-app acceptance or a physical device run. Existing unchanged controls
are reused, not rerun.
