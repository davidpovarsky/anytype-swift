# Study27 source evidence classification and publication incident

The current tree contains a classified derivative of the source-stage and final source-read evidence. It includes16 original own-source/closure artifacts and explicit references to2 intact private originals. It does **not** contain the complete original source receipt or the complete final read wire.

Commit 08ddbb4ce72ec7d991d0915df40e598cc459ff79 published those2 originals as30 gzip/Base64 parts before their admission sections were correctly classified. The repository is public. The encoded original source receipt contains full resource lease metadata from other projects; the final read wire embeds that same receipt. Encoding did not remove or anonymize that data.

This normal descendant removes all30 parts and the misleading complete-public manifest from the current branch tree. It preserves the complete original files unchanged on GCP/Mac and identifies their exact private paths, sizes and SHA-256 digests in public-evidence-manifest-r2.json. Every one of the18 manifest originals was read and checked, including nested JSON and Base64 payloads. The other16 own-source/closure artifacts contain no such foreign payload according to that review.

**The original public commit remains reachable in Git history.** This correction does not erase prior exposure, revoke existing copies, rewrite history, delete the branch or change repository visibility. Root coordinates any separate follow-up. The original source/closure acceptance and remaining Native gates are unchanged; no new Mac read or test was performed for this correction.
