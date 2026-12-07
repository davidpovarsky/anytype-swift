# SpaceRecency warm candidate proposal

The original baseline ran all nine unchanged fixtures: five passed and four failed, with five native assertions. Its full source, dependencies, compiler artifacts, Products, xcresult, 20 native text witnesses and 14 encoded-defaults witnesses are sealed in the 154,194,451-byte archive 2fc6882baca6c9f4fb464fea599157a2989f66e0a052aa59982c59a2f5eee617. No baseline replay is planned.

The measured warm-cache growth model totals 925,385,235 bytes inside a 1 GiB increment, leaving 148,356,589 bytes of headroom. This is a conservative incremental allowance, not an estimate of exclusive APFS physical usage or deletable storage. It includes a complete existing-derived-size growth, a complete same-size failed phase, a complete same-size archive, 32 MiB metadata and 1 MiB component. The measured record is be0a393d03706281b58693b02bead57d067b9332c361c3da33a9f9c6d3ee9a12.

Only the controller OWN_DISK literal changes from 2560 MiB to 1024 MiB. Every function and all other controller bytes are recovered by the recorded one-replacement inverse. Memory remains 2 GiB; the canonical 4 GiB disk floor, 2 GiB dynamic memory margin, foreign ownership, future reservations, genuine resolver graph, deadlines, test assertions and full custody rules remain. The unchanged generator still consumes the entire original AnytypeCore, Logger and AppTarget graph. The wrapper must require the exact fully sealed warm baseline before invocation.

The candidate is not allocated or run. A normal private-source merge with qualified root e57f1c8a285f48cc01b2230bca735d9894173aea, exact source closure, final wrapper review and fresh resource admission remain required. The fixture stays d684d6f7c3326057c81dacdd4e7a73321f4c1502 and candidate product stays 89dabea641dca102a47b65be2d8cd15de37a925f.

The scope is the original per-instance storage read-modify-write race. Full App, mounted UI, RPC, cross-instance/cross-process atomicity and durability remain unqualified.
