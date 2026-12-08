# Current split Debug source: original Release package cache

The original package cache and artifact relocation implementations are unchanged. The new generator derives separately named helpers using literal policy, source, owner, Hanlin and import substitutions. Both helpers reconstruct byte-for-byte to the committed 3d6309 original. The existing native-profile generator projects only the Release cache import to the new helper. Strict dependency resolution, current source observation, compile, public API, symbol ownership, signing and consumer runtime checks remain in the original Release runner.

## Actual preview and tests

The read-only preview binds source 917570b6e00a86235f62261ea31e4f0277f0a42d, compiler local-ee2fdc2e-75c0-4631-8535-a05bed8266fc and installed Hanlin 284b54803ab9708526cb19afcd5b89f36b72b141. The exact source-before SHA is 744e49e266b9b485adba33737a432f4b1dfd11280fd19f5688c924a4bb1d5af1, lock SHA d3010d548a4bbffc77331a50bf33ce48bfa20f05b04c9caef1b75fea94e04d97, and retained workspace metadata SHA 6ed6634e4ae17460344c23761e22e3e3dc9f4ac7c162d759bd0c78cfeb9b4afb.

All 79 exact pins, 47 artifact records, 17 local artifacts and six filesystem dependencies match the original metadata after owner-path substitution. SwiftPM serialized identical artifact rows in a different order; the generator compares complete uniquely keyed records and preserves the actual current serialized state and its hash. The original stage validator still requires exact current state equality. The initial order-sensitive rejection is retained in preview01.stderr.

All 45 focused controls pass: 19 original cache and native-clone fixture controls, 17 existing native-profile controls and nine source-binding/inverse controls. The original Release control inverses also pass. Activation without an actual completed qualification fails before an output directory is created. The preview directory contains only two JSON files, never loadable cache helpers. The frozen controller and source, lock and retained metadata were verified unchanged after tests. Small native clone tests use isolated unit fixtures; no actual SourcePackages clone, resolver, SDK build or native acceptance occurred.

## Final binding after actual runtime qualification

Run the committed generate_split_release_package_cache.py with --root /Users/m1/builds/otz-sdk-successor-475cf768/source, --evidence /Users/m1/builds/otz-sdk-successor-475cf768/source/build/split-compiler01-evidence, --control set to this committed controller, a fresh --destination, and --qualification /Users/m1/builds/otz-sdk-successor-475cf768/source/build/split-compiler01-work/distribution/QUALIFICATION.json. Do not pass --preview for activation.

The generator reads the actual COMPLETE qualification and applies the unchanged current split provenance verifier plus the original cache validator before emitting the final hash-bound policy and helpers. The qualification SHA and final policy/helper identities are intentionally pending in this preview. Source/control/owner substitutions cannot turn a nonterminal consumer result into acceptance.

Put the freshly generated cache helper directory on the Release Python import path alongside the generated native-profile directory. Use the original run_application_split_release.py invocation and its --package-cache-seed /Users/m1/builds/otz-sdk-successor-475cf768/source/build/split-compiler01-work/producer-derived-preserved. Do not mix the preview fixture files into execution.

Only SourcePackages is privately APFS-cloned; Build/Products and compiler caches are not copied. The measured donor uses 7,486,764 KiB. This is input size, not measured physical savings. Native clonefile has no byte-copy fallback, verifies independent inode and exact inventories, and leaves the protected donor unchanged. Recheck actual phase capacity before launching. The current source and controller used by the completed Debug build stay frozen; this separately committed Release controller must retain its own identity.
