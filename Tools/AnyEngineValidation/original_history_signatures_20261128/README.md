# Original history: CID and public signature verification

## Actual result

Oracle job `job_eed887755857` completed normally in 0.73 seconds. The retained receipt reports `PASS_ORIGINAL315_CIDS_AND161_PUBLIC_SIGNATURES`:

- All 315 original change rows have an exact CIDv1 / dag-cbor / SHA2-256 / base32lower join to their retained raw bytes.
- All 161 signed changes pass Ed25519 verification over the original payload bytes: 3 ordinary roots and 158 non-roots. They declare one public key.
- The 154 derived roots have no signature/public identity under the original wire contract. They receive CID verification only.
- All 315 rows join the previously retained header receipt exactly. The witness, manifest, header/controller inputs and nine original public source bodies remain byte- and metadata-equal.

The verifier ran two positive and four negative RFC8032 controls, 315 raw-CID corruption controls, and six separate negative controls for each of the 161 signed changes: changed payload, changed signature, different public key, truncated signature, wrong key type and duplicate key data. These are actual cryptographic checks, not a source-only prediction.

## Native contract and source provenance

The original native change builder verifies raw CID integrity, decodes the original signed payload, and verifies the declared identity except for derived roots. The defining original public source bodies are retained under `reviewed-original-sources/`. Original source commit is `c005bd6cde8d8f8a6007c35f06894f3d89f9f07c`; each of the nine bodies joins the retained original manifest and current physical bytes. The receipt records the full correspondence.

RootChange uses identity field 6, TreeChange field 7. The key wire message uses type field 1 and data field 2; Ed25519 public type is 0. The verifier uses the original bounded pure wire-decoder block, without executing the historical controller main or opening its obsolete private archive.

Runtime: Python3.12.3, cryptography41.0.7, OpenSSL3.0.13. The exact runtime observation is retained in `actual_result.json`.

## Evidence

Actual directory: `/mnt/development/projects/evidence/pinkha-w1-original-history-signatures-20261128-attempt2`.

Actual receipt: `result.json`, 147853 bytes, SHA256 `5f47878a605e705fcb282d99b6e97a8f57e28f57467f14efbef75834d4cace03`, Git `fe0bee00e139cd0fee4675bc5b3edff186c687db`.

Executed controller: `verify_original_signatures.py`, 22746 bytes, SHA256 `ba0b7caff823159ca15dbd9ca4343023c2e442be68a21d8b939cee7374a37465`, Git `fd177700e2321c90fcf3bdfa435804a815bf1be1`.

`actual_verification_notification.json` is the original exact completed job response. `actual_result_readback.py` recovered the whole retained receipt, whose bytes and Git identity were independently checked. The publication retains only public source and hashes, not the raw account witness or private archive.

## Preserved failed fixture attempt

Initial job `job_38733ab6df03` stopped before original-corpus verification with an invalid public RFC test-vector hex string. No evidence output was created and no original source was mutated. Its complete controller and actual failure notification remain separate. The correction removes one duplicated hex digit and selects a fresh attempt2 output path. `SOURCE_DERIVATION.json` proves the exact two literal edits and complete inverse; no original assertion or acceptance condition was relaxed. Primary vector source: <https://www.rfc-editor.org/rfc/rfc8032#section-7.1>.

## Scope still open

Public signature validity establishes integrity under the declared key. It does not establish that the key had ACL authority in the original space. This run does not decrypt the 156 encrypted snapshots, execute NativeHistoryReader, prove their historical semantics, activate structural cutover, admit a new native source graph or qualify an Apple product.

The accepted original182 operations,159 heads,156 snapshots and332 archive rows are retained without replay. No account was opened/extracted, no private key or private archive was consumed, and this proof launched no child, compiler, native test or network operation. The prior header receipt remains unchanged with its historical independent-signature flag false; this is a new, separately scoped proof.

## Integration

This additive evidence branch leaves final integration to W3. Its sole parent is `0f15d072ca95aa191932fd3d0d43863a5f13a4f2`. Review the explicit scope above before using the result for C/E migration or signed-history acceptance. C's independent source/receipt peer is retained under `reviews/`; it did not replay the verifier.
