# Original Loc native Hebrew and English acceptance

This is component acceptance of the retained original `Loc` implementation and its complete Apple-compiled resources. It does not accept a mounted Anytype screen, VoiceOver, layout, the full App, UI4 or a physical device.

The source cohort is `f23b79b1b86c64e491ad318b267c5ca88915cbc6`. All five original Loc package/source/catalog files are byte-identical to the retained UI02/HE18 commit `202d977d536f23aa90cf691c530ec26b510570cd` and to the original compiled donor at `c2ab7fbb5b3e932f7a50cad0baf203903d54f428`. No production translation, formatter, resource accessor, package or source file was changed.

## What actually ran

The probe links the original `Loc.o` and `Loc.swiftmodule` produced by the old full App attempt using Xcode 27.2, Swift 6.4.2 and the iOS Simulator 27.2 SDK. The original full App attempt failed elsewhere; its complete Loc catalog compilation, generated source compilation and object link are independently recorded. The complete 135-file, 26-localization `Loc_Loc.bundle` was reused byte-for-byte, including the original generated `Bundle.module` accessor. There is no substitute formatter, injected resource bundle, stripped catalog or resource override.

Apple's `simctl spawn --standalone` executed the real simulator Foundation process on iOS 27.0 build 24A434. The specifically handed-off simulator remained shut down throughout. No peer job or simulator was stopped, modified or erased. Only tiny probe sources were compiled; Loc, its catalogs, SDKs and the App were not rebuilt.

## Results and preserved failures

| Round | Actual result | Meaning |
| --- | --- | --- |
| R1 | Scheduling admission refused; zero tests | The original conservative preflight found another owner's compiler. The refusal is retained. Root subsequently authorized a measured, normal-pressure single-source link. |
| R2 | Hebrew 47 failures of 47; English 4 failures of 47 | The bare CLI main bundle did not advertise the original App's supported languages. Its locale was Hebrew but resource selection remained English. Four English literals also omitted Foundation's directional isolation around string arguments. |
| R3 | 43 exact matches and 4 literal failures in each language | The exact same executable and 47 assertions ran with the original main `InfoPlist.strings` members selected from the actual PBXVariantGroup. Hebrew and English locale/resource selection then matched. All remaining failures were precisely inserted FSI/PDI boundaries around unchanged original arguments. |
| R4 | Four affected cases per language passed; zero failures | Only the eight affected observations were executed again, with strict literal expectations for exact FSI/PDI positions and unchanged arguments, prefixes and suffixes. The 86 already passing observations were not rerun. |

There are **94 distinct accepted observations across R3 and R4**, not one new 94-case passing run. All original source bytes and R2/R3 failure output remain in this directory. Inner process exit codes determine results; the Sentinel wrapper exit code is not test acceptance.

The aggregate covers all 18 retained Chat Activity keys, six plural APIs at 0/1/2/5 in each language, ten original editor placeholders, and exact pointed Hebrew, supplementary emoji, skin-tone modifier, ZWJ sequence and Latin-name preservation through the original formatted-name APIs. This does not claim that the separate seven existing `ChatActivityTextTests` ran.

## Exact oracle diagnosis

`isolation-oracle-diagnosis.json` records each of the eight scalar diffs. All differences are U+2068 FIRST STRONG ISOLATE and U+2069 POP DIRECTIONAL ISOLATE inserted at the original string argument boundaries. No input character, niqqud, emoji scalar, punctuation, prefix or suffix changed. The follow-up assertions compare full UTF-8 bytes. They do not strip, normalize or ignore controls.

The original generated `Loc.tr` uses `String(format: format, locale: Locale.current, arguments: args)`. Apple documents `localizedStringWithFormat:` as equivalent to `initWithFormat:locale:` with the current locale. Its WWDC21 code example at 5:36 explicitly describes RTL-variable isolation and identifies the previous API as `localizedStringWithFormat()`; the transcript explains this at 6:07. This is the localized format path, distinct from the plain no-locale `String(format:)` mentioned in that talk.

- [Apple API equivalence: localizedStringWithFormat Discussion](https://developer.apple.com/documentation/foundation/nsstring/localizedstringwithformat%3A?language=objc)
- [Apple WWDC21: RTL variable isolation, 5:36](https://developer.apple.com/videos/play/wwdc2021/10221/?time=336)
- [Apple bundle localization configuration](https://developer.apple.com/library/archive/documentation/General/Reference/InfoPlistKeyReference/Articles/CoreFoundationKeys.html)

## Evidence

`acceptance.json` is the scope-bound result index. `source-product-qualification.json` retains the original source/toolchain/object/resource/compilation evidence. `original-main-resource-membership.json` contains the actual 17-member original App variant group with source blobs and SHA-256. `native-r2`, `native-r3` and `native-r4` retain exact commands, process output and receipts. The original probe and all runner revisions are preserved alongside the separately corrected four-case probe.

Full original App/UI acceptance, mounted UI02/UI07, VoiceOver, UI4, document alignment/IME and physical-device gates remain open. The existing 22/34 gate is not recounted or replaced by this component result.
