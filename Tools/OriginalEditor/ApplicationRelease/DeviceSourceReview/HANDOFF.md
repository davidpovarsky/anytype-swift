# Original Device source identity adapter

This isolated controller keeps source f34, the original Device profile bytes (192fdd22 /9f7147cb), all container selection and strict signing algorithms, and the original dependency and binary declarations unchanged. It only binds the original Device profiles to the already installed published SDK50b instead of requiring a historical .pinkha-source marker.

The Python guard verifies the actual original installation and published catalog, its selected device binary identity, and every one of the 287 original profile files. The current archive and the historical profile archive are recorded separately; archive_identity_transferred is false. No historical ZIP checksum or acceptance is attributed to the new archive. The two native Device profiles retain the same original IOSSystemLite artifact declarations and use the already verified application source identity adapter.

The two original exporters reconstruct byte-for-byte to their f34 originals. Three source controls passed, including three rejected mutations of the original profile. Actual Device compilation, signing and consumer qualification remain NOT_RUN. The original Debug postbuild controller fb546 remains physically unchanged. Release compilers remain held by the integration owner while the real Debug application preparation is prioritized.

The Release runner changes only its two Device imports. The new helpers are used only after the original Release source/toolchain/ABI/Debug qualification gates. All original ownership, platform, strict signature and external consumer gates remain mandatory.
