import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(ImageIO)
import PDFKit
import CoreGraphics
import CoreText
import ImageIO
import CryptoKit

/// Separate preimage-only native capture and candidate comparison.
/// The original c394 document fixture and all existing controls stay unchanged.
/// The whole-paragraph compute opt-in below is TEST-ONLY. Production remains
/// default CoreText first, with the original 4096-unit bounded fallback.
final class PinkhaPDFHebrewPunctuationReferenceTests: XCTestCase {
    private static let schema = "pinkha-original-whole-hebrew-punctuation-reference-v1"
    private static let preimageCommit = "e148df2febb718d747ae2be9e33b81a598f0c040"
    private static let preimageWriterSHA256 = "b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1"
    private static let candidateWriterSHA256 = "1886c72939992e20db1c0a0248412c18f8af8ca8497d94408c5430f4bd332e7a"
    private static let documentFixtureSHA256 = "d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21"
    private static let longBodyFixtureSHA256 = "e86d7dda096d62bd16d38d8bbf139409515720e3434f58d0e6114a2296abe211"
    private static let maxReferenceBytes = 64 * 1024 * 1024
    private let firstWord = "תחילתפיסוקמקורי"
    private let lastWord = "סיוםפיסוקמקורי"

    private struct PunctuationCase {
        let id: String
        let scalar: UInt32
        let phrase: String
        let unitUTF16: Int
        let firstOffset: Int
        let shortUTF16: Int
        let shortSHA256: String
        let longUTF16: Int
        let longSHA256: String
    }
    private static let cases: [PunctuationCase] = [
        .init(id: "maqaf-05be", scalar: 0x05BE, phrase: "דברי\u{05BE}תורה",
              unitUTF16: 72, firstOffset: 81,
              shortUTF16: 102, shortSHA256: "8109ecfdae759aa54a1590a3582d5dd861fc3474b63792c0de78580b1abf9547",
              longUTF16: 14430, longSHA256: "3351b6c4608f1bfaafe63c855ed2af7a29c20848c50b2af9d5191c8159a9f5a1"),
        .init(id: "paseq-05c0", scalar: 0x05C0, phrase: "דברי \u{05C0} תורה",
              unitUTF16: 74, firstOffset: 82,
              shortUTF16: 104, shortSHA256: "22f3dda0719434ad3ccd2005281b001c18916809e75c7c1d11e8bcfba12208c7",
              longUTF16: 14830, longSHA256: "74909d4cedbe80810daa5fea894a281e3e689794471811ed072e2cab547545a2"),
        .init(id: "sof-pasuq-05c3", scalar: 0x05C3, phrase: "דברי תורה\u{05C3}",
              unitUTF16: 73, firstOffset: 86,
              shortUTF16: 103, shortSHA256: "e1eb3acb4bb1a00379ccaee01f52b83aa7b0976c85335911d1bdee8cf2fa2c19",
              longUTF16: 14630, longSHA256: "8e16454870030651b2fd125c386cc6552e9eec438bf5ce03f5edcbd80bc55e1b"),
        .init(id: "geresh-05f3", scalar: 0x05F3, phrase: "ר\u{05F3} אומר",
              unitUTF16: 70, firstOffset: 78,
              shortUTF16: 100, shortSHA256: "b2b98a8ae72b1eaaa8d1033d48735d0c4e055508670370fa584c7072df6c7c35",
              longUTF16: 14030, longSHA256: "323d9c74bfb8325234464752a7360afe2f55b1b6c7509ac419de835e2781612d"),
        .init(id: "gershayim-05f4", scalar: 0x05F4, phrase: "רש\u{05F4}י אומר",
              unitUTF16: 72, firstOffset: 79,
              shortUTF16: 102, shortSHA256: "f93977b3343a8ab9b1f266e6eed5e8e757b8b5586b8839506115a162be03236a",
              longUTF16: 14430, longSHA256: "f5a7801953a1aabc0bfc979efd482b778c26311b03d75626ce4c886251432702")
    ]
    private func sourceText(_ punctuation: PunctuationCase, repetitions: Int) -> String {
        let unit = "תוכן פסקה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה " +
            punctuation.phrase + ". "
        return firstWord + " " + String(repeating: unit, count: repetitions) + lastWord
    }


    private struct Corpus {
        let punctuation: PunctuationCase
        let text: String
        let boundary: Bool
        let prefixUTF16: Int
        let sha256: String
        var id: String { punctuation.id + (boundary ? "-offset4096" : "-original") }
    }

    private struct Geometry {
        let name: String
        let width: CGFloat
        let height: CGFloat
    }

    private func corpora() throws -> [Corpus] {
        let boundary: [(String, Int, Int, String)] = [
            ("maqaf-05be", 55, 14485, "d6c0a3752ece40d37f94ea4873153310d26b02ff90a408e54cc5c3754f408dd6"),
            ("paseq-05c0", 18, 14848, "d4a6558ce88f6b779e809b775b0d364743f163b6815e526a223a737c49293a79"),
            ("sof-pasuq-05c3", 68, 14698, "13c0446f679606a5bd371f7d672354a506307af629c9be15b0457cd8cc393592"),
            ("geresh-05f3", 28, 14058, "e9a61c21b9d9889bfbc3fd786c10ab26023ee9ad5e05a0810d887cb2e03a526d"),
            ("gershayim-05f4", 57, 14487, "09296c78f46f0aaa783226aaa89ae4d9cac4437fba19278d1afbb985ce1784c3")
        ]
        var result: [Corpus] = []
        for (index, punctuation) in Self.cases.enumerated() {
            let original = sourceText(punctuation, repetitions: 200)
            let source = original as NSString
            try hprRequire(source.length == punctuation.longUTF16, "Original corpus length")
            try hprRequire(hprSHA(Data(original.utf8)) == punctuation.longSHA256, "Frozen c394 corpus bytes")
            try hprRequire(UInt32(source.character(at: punctuation.firstOffset)) == punctuation.scalar, "Original first scalar")
            result.append(.init(punctuation: punctuation, text: original, boundary: false,
                                prefixUTF16: 0, sha256: punctuation.longSHA256))
            let spec = boundary[index]
            let delta = (4096 - punctuation.firstOffset) % punctuation.unitUTF16
            try hprRequire(spec.0 == punctuation.id && spec.1 == delta, "Frozen boundary placement")
            let prefix: String
            if delta % 2 == 0 { prefix = String(repeating: "א ", count: delta / 2) }
            else if delta == 1 { prefix = " " }
            else { prefix = "אה " + String(repeating: "א ", count: (delta - 3) / 2) }
            let shifted = prefix + original
            let units = shifted as NSString
            try hprRequire((prefix as NSString).length == delta && units.length == spec.2, "Boundary corpus length")
            try hprRequire(UInt32(units.character(at: 4096)) == punctuation.scalar, "Punctuation must be at exact UTF16 offset 4096")
            try hprRequire(hprSHA(Data(shifted.utf8)) == spec.3, "Frozen boundary corpus bytes")
            result.append(.init(punctuation: punctuation, text: shifted, boundary: true,
                                prefixUTF16: delta, sha256: spec.3))
        }
        try hprRequire(result.count == 10 && Set(result.map(\.id)).count == 10, "Exact ten-corpus matrix")
        try hprRequire(result.allSatisfy { ($0.text as NSString).length + 1 < 15100 }, "Finite original-reference input cap")
        return result
    }

    private func inputRecord(_ corpus: Corpus, original: NSAttributedString) -> [String: Any] {
        ["id": corpus.id, "scalar": Int(corpus.punctuation.scalar), "boundary": corpus.boundary,
         "prefixUTF16": corpus.prefixUTF16, "sourceTextSHA256": corpus.sha256,
         "sourceUTF16": original.length, "sourceUTF8": hprHex(Data(original.string.utf8))]
    }

    private func fixedGeometries() -> [Geometry] {
        [.init(name: "body", width: 487.28, height: 721.89),
         .init(name: "two-column-cell", width: 231.64, height: 709)]
    }

    /// A short complete original CoreText paragraph supplies these two widths.
    /// Its compound threshold and actual CTFrame wrap transition are measured
    /// without calling the candidate. Whole-long expected lines still come
    /// from the separately captured complete paragraph, not from this probe.
    private func maqafWrapProbe(_ corpus: Corpus) throws -> (geometries: [Geometry], record: [String: Any]) {
        try hprRequire(corpus.punctuation.scalar == 0x05BE && corpus.boundary, "Maqaf boundary probe only")
        let source = corpus.text as NSString
        var end = min(source.length, 1024)
        while end > 0 && source.character(at: end - 1) != 0x20 { end -= 1 }
        let short = hprOriginalParagraph(source.substring(to: end), size: 12)
        let setter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(short, nil))
        let maqaf = corpus.punctuation.firstOffset + corpus.prefixUTF16
        try hprRequire(maqaf < end && source.character(at: maqaf) == 0x05BE, "Original maqaf position")
        var compoundStart = maqaf
        while compoundStart > 0 && source.character(at: compoundStart - 1) != 0x20 { compoundStart -= 1 }
        var compoundEnd = maqaf + 1
        while compoundEnd < end && source.character(at: compoundEnd) != 0x20 { compoundEnd += 1 }
        try hprRequire(compoundStart < maqaf && maqaf + 1 < compoundEnd && compoundEnd < end,
                       "Complete original compound and context on both sides")
        // Measure through the compound, excluding its following ordinary space.
        // This also covers a native implementation that keeps maqaf's word whole.
        let prefix = CTTypesetterCreateLine(setter, CFRange(location: 0, length: compoundEnd))
        let threshold = CGFloat(CTLineGetTypographicBounds(prefix, nil, nil, nil))
        try hprRequire(threshold.isFinite && threshold > 68 && threshold < 1020,
                       "Finite independently measured compound threshold")
        let framesetter = CTFramesetterCreateWithTypesetter(setter)
        var attempts: [[String: Any]] = []
        // A fixed finite set of original native measurements, not an open search.
        // Select before any candidate call; at most eight short frames are made.
        let radii: [CGFloat] = [0.5, 1, 2, 4]
        for radius in radii {
            let geometries: [Geometry] = [
                .init(name: "maqaf-native-wrap-lower", width: threshold - radius, height: 721.89),
                .init(name: "maqaf-native-wrap-upper", width: threshold + radius, height: 721.89)
            ]
            var observations: [[String: Any]] = []
            var ends: [Int] = []
            for geometry in geometries {
                try Task.checkCancellation()
                let path = CGPath(rect: CGRect(x: 0, y: 0, width: geometry.width, height: geometry.height), transform: nil)
                let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: 0, length: 0), path, nil)
                let first = try XCTUnwrap((CTFrameGetLines(frame) as! [CTLine]).first)
                let range = CTLineGetStringRange(first)
                try hprRequire(range.location == 0 && range.length > 0 && range.length < short.length,
                               "Complete short native wrap observation")
                ends.append(range.length)
                observations.append(["name": geometry.name, "width": Double(geometry.width),
                    "firstLine": hprLineRecord(first),
                    "lineEndsAfterMaqaf": source.character(at: range.length - 1) == 0x05BE])
            }
            // A lower line may stop exactly before the compound. No assumption
            // is made that CoreText permits a break immediately after maqaf.
            let transition = ends[0] >= compoundStart && ends[0] < compoundEnd &&
                ends[1] >= compoundEnd && ends[1] <= compoundEnd + 1 && ends[1] > ends[0]
            attempts.append(["radius": Double(radius), "firstLineEnds": ends,
                             "validCompoundTransition": transition, "observations": observations])
            if transition {
                return (geometries, ["sourceUTF8": hprHex(Data(short.string.utf8)),
                    "sourceUTF16": short.length, "maqafOffsetUTF16": maqaf,
                    "compoundRange": [compoundStart, compoundEnd - compoundStart],
                    "thresholdEndUTF16": compoundEnd, "thresholdWidth": Double(threshold),
                    "prefixLine": hprLineRecord(prefix), "selectedRadius": Double(radius),
                    "wrapTransitionVerified": true, "attempts": attempts, "observations": observations])
            }
        }
        XCTFail("No real original native wrap transition near the maqaf compound within the fixed measurement set")
        throw PinkhaDocumentExportError.exportFailed
    }

    private func verifyWholeMaqafProbe(_ widths: [[String: Any]], probe: [String: Any]) throws {
        let observed = try XCTUnwrap(probe["observations"] as? [[String: Any]])
        try hprRequire(widths.count == 4 && observed.count == 2 &&
                       probe["wrapTransitionVerified"] as? Bool == true, "Actual original maqaf transition")
        for index in 0..<2 {
            let pages = try XCTUnwrap(widths[index + 2]["pages"] as? [[String: Any]])
            let firstPage = try XCTUnwrap(pages.first)
            let lines = try XCTUnwrap(firstPage["lines"] as? [[String: Any]])
            var whole = try XCTUnwrap(lines.first)
            _ = whole.removeValue(forKey: "origin")
            let short = try XCTUnwrap(observed[index]["firstLine"] as? [String: Any])
            try hprRequire(try hprJSON(whole) == hprJSON(short),
                           "Whole-long original first line must corroborate the actual short maqaf transition")
        }
    }

    /// Source identity is an additional phase guard. The coordinated original
    /// build must also bind its executable to these files; source hashing alone
    /// is not claimed as compiled-binary or runtime identity evidence.
    private func verifyPackageSources(writerSHA256: String) throws -> String {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<3 { root.deleteLastPathComponent() }
        let sourceFiles = [
            ("Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift", writerSHA256),
            ("Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift", Self.documentFixtureSHA256),
            ("Tests/PinkhaKitTests/PinkhaPDFLongBodyParagraphTests.swift", Self.longBodyFixtureSHA256)
        ]
        for (path, expected) in sourceFiles {
            let bytes = try Data(contentsOf: root.appendingPathComponent(path))
            try hprRequire(hprSHA(bytes) == expected, "Phase source mismatch: \(path)")
        }
        return hprSHA(try Data(contentsOf: URL(fileURLWithPath: #filePath)))
    }

    func testCaptureImmutableOriginalWholeHebrewPunctuationReference() throws {
        let environment = ProcessInfo.processInfo.environment
        guard let selector = environment["PINKHA_CAPTURE_HEBREW_PUNCTUATION_REFERENCE"] else {
            // Only an unselected phase is NOT_RUN. A supplied wrong selector
            // or any failure after explicit selection must fail.
            throw XCTSkip("Separate finite preimage capture was not selected")
        }
        try hprRequire(selector == "20261213" &&
            environment["PINKHA_COMPARE_HEBREW_PUNCTUATION_REFERENCE"] == nil,
            "Invalid or conflicting explicit capture selection")
        let fixtureSHA = try verifyPackageSources(writerSHA256: Self.preimageWriterSHA256)
        let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
        let directory = URL(fileURLWithPath: root)
        let target = directory.appendingPathComponent("whole-hebrew-punctuation-original-reference.json")
        let seal = directory.appendingPathComponent("whole-hebrew-punctuation-original-reference.sha256")
        try hprRequire(!FileManager.default.fileExists(atPath: target.path) &&
                       !FileManager.default.fileExists(atPath: seal.path), "Capture is create-only")
        let inputs = try corpora()
        var captured: [[String: Any]] = []
        var geometryCount = 0, defaultNilCount = 0
        for corpus in inputs {
            try Task.checkCancellation()
            let original = hprOriginalParagraph(corpus.text, size: 12)
            let defaultNil = CTTypesetterCreateWithAttributedStringAndOptions(original, nil) == nil
            if defaultNil { defaultNilCount += 1 }
            // Explicit TEST-ONLY whole reference. This is the original long-body
            // oracle mechanism; no production caller receives this option.
            let options = [kCTTypesetterOptionAllowUnboundedLayout: true] as CFDictionary
            let whole = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(original, options))
            let framesetter = CTFramesetterCreateWithTypesetter(whole)
            var geometries = fixedGeometries()
            var probe: [String: Any]? = nil
            if corpus.punctuation.scalar == 0x05BE && corpus.boundary {
                let measured = try maqafWrapProbe(corpus)
                geometries += measured.geometries
                probe = measured.record
            }
            var widths: [[String: Any]] = []
            for geometry in geometries {
                widths.append(try captureWhole(original, framesetter: framesetter, geometry: geometry))
                geometryCount += 1
            }
            var entry = inputRecord(corpus, original: original)
            entry["defaultTypesetterReturnedNil"] = defaultNil
            entry["widths"] = widths
            if let probe {
                try verifyWholeMaqafProbe(widths, probe: probe)
                entry["maqafWrapProbe"] = probe
                entry["wholeLongFirstLinesMatchShortProbe"] = true
            }
            captured.append(entry)
        }
        try hprRequire(captured.count == 10 && geometryCount == 22, "Exact capture matrix")
        let reference: [String: Any] = [
            "schema": Self.schema, "preimageCommit": Self.preimageCommit,
            "preimageWriterSHA256": Self.preimageWriterSHA256,
            "documentFixtureSHA256": Self.documentFixtureSHA256,
            "longBodyFixtureSHA256": Self.longBodyFixtureSHA256,
            "referenceFixtureSHA256": fixtureSHA,
            "testOnlyExplicitComputeOptIn": true, "productionUnboundedLayoutOption": false,
            "font": "Helvetica", "fontSize": 12, "paragraphSpacing": 8, "lineSpacing": 3,
            "corpusCount": 10, "geometryCount": geometryCount, "defaultNilCorpusCount": defaultNilCount,
            "corpora": captured
        ]
        // Compact container serialization bounds output size; the native record
        // fields and strict original comparison semantics are unchanged.
        let bytes = try JSONSerialization.data(withJSONObject: reference, options: [.sortedKeys])
        try hprRequire(bytes.count <= Self.maxReferenceBytes, "Reference exceeds the fixed 64 MiB file cap")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try bytes.write(to: target, options: [.withoutOverwriting])
        let readback = try Data(contentsOf: target)
        try hprRequire(readback == bytes, "Whole reference readback")
        let digest = hprSHA(readback)
        let sealBytes = Data((digest + "  " + target.lastPathComponent + "\n").utf8)
        try sealBytes.write(to: seal, options: [.withoutOverwriting])
        try hprRequire(try Data(contentsOf: seal) == sealBytes, "Reference seal readback")
        try FileManager.default.setAttributes([.posixPermissions: 0o444], ofItemAtPath: target.path)
        try FileManager.default.setAttributes([.posixPermissions: 0o444], ofItemAtPath: seal.path)
        print("PDF_PUNCTUATION_REFERENCE_CAPTURE corpora=10 geometries=22 defaultNil=\(defaultNilCount) bytes=\(bytes.count) sha256=\(digest)")
    }

    private func captureWhole(_ original: NSAttributedString, framesetter: CTFramesetter,
                              geometry: Geometry) throws -> [String: Any] {
        var pages: [[String: Any]] = []
        var offset = 0
        while offset < original.length {
            try Task.checkCancellation()
            try hprRequire(pages.count < 32, "Original whole-reference page cap")
            let path = CGPath(rect: CGRect(x: 0, y: 0, width: geometry.width, height: geometry.height), transform: nil)
            let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: offset, length: 0), path, nil)
            let visible = CTFrameGetVisibleStringRange(frame)
            try hprRequire(visible.location == offset && visible.length > 0 &&
                           visible.length <= original.length - offset, "Whole-reference visible range")
            let lines = CTFrameGetLines(frame) as! [CTLine]
            try hprRequire(!lines.isEmpty, "Whole-reference native lines")
            var origins = [CGPoint](repeating: .zero, count: lines.count)
            CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
            var cursor = offset
            var records: [[String: Any]] = []
            for (index, line) in lines.enumerated() {
                let range = CTLineGetStringRange(line)
                try hprRequire(range.location == cursor && range.length > 0 &&
                    range.length <= visible.location + visible.length - cursor &&
                    origins[index].x.isFinite && origins[index].y.isFinite, "Contiguous whole-reference line")
                var record = hprLineRecord(line)
                record["origin"] = [Double(origins[index].x), Double(origins[index].y)]
                records.append(record)
                cursor += range.length
            }
            try hprRequire(cursor == visible.location + visible.length, "Complete whole-reference page")
            pages.append(["range": hprRange(visible), "lines": records])
            offset += visible.length
        }
        try hprRequire(offset == original.length, "Whole-reference full source coverage")
        let suggested = CTFramesetterSuggestFrameSizeWithConstraints(framesetter,
            CFRange(location: 0, length: 0), nil,
            CGSize(width: geometry.width, height: .greatestFiniteMagnitude), nil)
        try hprRequire(suggested.width.isFinite && suggested.height.isFinite && suggested.height > 0,
                       "Original whole-reference planning height")
        return ["name": geometry.name, "width": Double(geometry.width), "height": Double(geometry.height),
            "sourceUTF16": original.length, "pages": pages,
            "suggestedSize": [Double(suggested.width), Double(suggested.height)],
            "originalPlanningHeight": Double(ceil(suggested.height + 8))]
    }

    func testBoundedHebrewPunctuationMatchesFrozenWholeReference() throws {
        let environment = ProcessInfo.processInfo.environment
        let selector = environment["PINKHA_COMPARE_HEBREW_PUNCTUATION_REFERENCE"]
        let suppliedReference = environment["PINKHA_PUNCTUATION_REFERENCE_PATH"] != nil ||
            environment["PINKHA_PUNCTUATION_REFERENCE_SHA256"] != nil
        if selector == nil && !suppliedReference {
            throw XCTSkip("Separate frozen-reference qualification was not selected")
        }
        try hprRequire(selector == "20261213" &&
            environment["PINKHA_CAPTURE_HEBREW_PUNCTUATION_REFERENCE"] == nil,
            "Invalid, partial or conflicting explicit comparison selection")
        let path = try XCTUnwrap(environment["PINKHA_PUNCTUATION_REFERENCE_PATH"],
                                "A separately captured preimage reference is required; it is never regenerated here")
        let expectedSHA = try XCTUnwrap(environment["PINKHA_PUNCTUATION_REFERENCE_SHA256"])
        try hprRequire(expectedSHA.count == 64 && expectedSHA.allSatisfy { "0123456789abcdef".contains($0) },
                       "Explicit frozen reference SHA256")
        let artifactRoot = try XCTUnwrap(environment["PINKHA_AUTHORING_ARTIFACTS"])
        let output = URL(fileURLWithPath: artifactRoot).appendingPathComponent("bounded-hebrew-punctuation-reference-comparison.json")
        try hprRequire(!FileManager.default.fileExists(atPath: output.path), "Comparison evidence is create-only")
        let fixtureSHA = try verifyPackageSources(writerSHA256: Self.candidateWriterSHA256)
        let attributes = try FileManager.default.attributesOfItem(atPath: path)
        let size = try XCTUnwrap(attributes[.size] as? NSNumber).intValue
        try hprRequire(size > 0 && size <= Self.maxReferenceBytes, "Frozen reference size cap")
        let bytes = try Data(contentsOf: URL(fileURLWithPath: path))
        try hprRequire(hprSHA(bytes) == expectedSHA, "Frozen reference hash mismatch")
        let reference = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
        try hprRequire(reference["schema"] as? String == Self.schema &&
            reference["preimageCommit"] as? String == Self.preimageCommit &&
            reference["preimageWriterSHA256"] as? String == Self.preimageWriterSHA256 &&
            reference["documentFixtureSHA256"] as? String == Self.documentFixtureSHA256 &&
            reference["longBodyFixtureSHA256"] as? String == Self.longBodyFixtureSHA256 &&
            reference["referenceFixtureSHA256"] as? String == "8d38bb9b4211ec59b2798bcea51fe85af03d3e6690e3da540b7ccf77cebe0ea4", "Reference source binding")
        try hprRequire(reference["testOnlyExplicitComputeOptIn"] as? Bool == true &&
            reference["productionUnboundedLayoutOption"] as? Bool == false &&
            reference["font"] as? String == "Helvetica" && reference["fontSize"] as? Int == 12 &&
            reference["paragraphSpacing"] as? Int == 8 && reference["lineSpacing"] as? Int == 3 &&
            reference["corpusCount"] as? Int == 10 && reference["geometryCount"] as? Int == 22,
            "Original reference profile and matrix")
        let frozen = try XCTUnwrap(reference["corpora"] as? [[String: Any]])
        let inputs = try corpora()
        try hprRequire(frozen.count == inputs.count, "All ten frozen corpora required")
        var observations: [[String: Any]] = []
        var failures: [String] = []
        var boundedCorpora = Set<String>()
        var geometryCount = 0, droppedLookahead = 0, boundaryLines = 0, pageEdges = 0
        for (index, corpus) in inputs.enumerated() {
            let original = hprOriginalParagraph(corpus.text, size: 12)
            let expected = frozen[index]
            for (key, value) in inputRecord(corpus, original: original) {
                let frozenValue = try XCTUnwrap(expected[key])
                let frozenBytes = try hprJSON(["value": frozenValue])
                let inputBytes = try hprJSON(["value": value])
                try hprRequire(frozenBytes == inputBytes, "Frozen corpus input field \(corpus.id)/\(key)")
            }
            let capturedDefaultNil = try XCTUnwrap(expected["defaultTypesetterReturnedNil"] as? Bool)
            let currentDefaultNil = CTTypesetterCreateWithAttributedStringAndOptions(original, nil) == nil
            try hprRequire(currentDefaultNil == capturedDefaultNil, "Default CoreText outcome changed since capture")
            var geometries = fixedGeometries()
            if corpus.punctuation.scalar == 0x05BE && corpus.boundary {
                let measured = try maqafWrapProbe(corpus)
                geometries += measured.geometries
                try hprRequire(expected["wholeLongFirstLinesMatchShortProbe"] as? Bool == true,
                               "Whole-long original corroboration of the actual maqaf transition")
                let frozenProbe = try XCTUnwrap(expected["maqafWrapProbe"] as? [String: Any])
                try hprRequire(try hprJSON(measured.record) == hprJSON(frozenProbe), "Independent original maqaf probe changed")
            }
            let widths = try XCTUnwrap(expected["widths"] as? [[String: Any]])
            try hprRequire(widths.count == geometries.count, "Frozen geometry count")
            for (geometryIndex, geometry) in geometries.enumerated() {
                try Task.checkCancellation()
                let widthReference = widths[geometryIndex]
                try hprRequire(widthReference["name"] as? String == geometry.name &&
                    widthReference["width"] as? Double == Double(geometry.width) &&
                    widthReference["height"] as? Double == Double(geometry.height) &&
                    widthReference["sourceUTF16"] as? Int == original.length, "Frozen original geometry")
                geometryCount += 1
                let label = "\(corpus.id)/\(geometry.name)"
                do {
                    let expectedPages = try XCTUnwrap(widthReference["pages"] as? [[String: Any]])
                    let expectedHeight = try XCTUnwrap(widthReference["originalPlanningHeight"] as? Double)
                    let actual = try PinkhaPDFExport.nativeParagraphPages(original, width: geometry.width,
                        height: geometry.height, paragraphSpacing: 8)
                    try hprRequire(actual.boundedParagraphs == (currentDefaultNil ? 1 : 0), "\(label): actual default-first route")
                    try hprRequire(Double(actual.measuredHeight) == expectedHeight, "\(label): original planning height")
                    try hprRequire(actual.pages.count == expectedPages.count, "\(label): page count")
                    var cursor = 0, records: [[String: Any]] = []
                    for (pageIndex, page) in actual.pages.enumerated() {
                        let expectedPage = expectedPages[pageIndex]
                        let expectedRange = try XCTUnwrap(expectedPage["range"] as? [Int])
                        try hprRequire(hprRange(page.range) == expectedRange && page.range.location == cursor,
                                       "\(label): native page range \(pageIndex)")
                        cursor += page.range.length
                        let expectedLines = try XCTUnwrap(expectedPage["lines"] as? [[String: Any]])
                        let traced = try actualLines(page, original: original, expectsBounded: currentDefaultNil)
                        try compare(traced.lines, with: expectedLines, label: "\(label)/page\(pageIndex)")
                        droppedLookahead += traced.droppedLookahead
                        if corpus.boundary {
                            boundaryLines += traced.lines.filter {
                                guard let range = $0["range"] as? [Int], range.count == 2 else { return false }
                                return range[0] <= 4096 && range[0] + range[1] > 4096
                            }.count
                        }
                        pageEdges += 1
                        records.append(["range": hprRange(page.range), "usedHeight": Double(page.usedHeight),
                                        "lines": traced.lines, "windows": traced.windows])
                    }
                    try hprRequire(cursor == original.length, "\(label): no skipped or duplicate source")
                    if currentDefaultNil { boundedCorpora.insert(corpus.id) }
                    observations.append(["id": label, "result": "MATCH", "boundedParagraphs": actual.boundedParagraphs,
                        "actualPlanningHeight": Double(actual.measuredHeight), "pages": records])
                } catch {
                    // Preserve the actual refusal/mismatch, including maqaf's
                    // original non-space line-end guard. Never weaken it here.
                    let message = "\(label): \(error)"
                    failures.append(message)
                    XCTFail(message)
                    observations.append(["id": label, "result": "FAILED", "error": message])
                }
            }
        }
        if geometryCount != 22 { failures.append("Expected exactly 22 geometry attempts") }
        if boundedCorpora != Set(inputs.map(\.id)) {
            failures.append("Genuine default-effort refusal plus successful bounded comparison was not observed for all ten corpora")
        }
        if droppedLookahead == 0 { failures.append("No actual undrawn lookahead was exercised") }
        if boundaryLines != 12 { failures.append("Each of the twelve boundary-corpus geometries must include exact source offset 4096") }
        let report: [String: Any] = [
            "referenceSHA256": expectedSHA, "candidateWriterSHA256": Self.candidateWriterSHA256,
            "comparisonFixtureSHA256": fixtureSHA,
            "geometryAttempts": geometryCount, "boundedCorpora": boundedCorpora.sorted(),
            "undrawnLookaheadLines": droppedLookahead, "offset4096Lines": boundaryLines,
            "nativePageEdgesCompared": pageEdges, "observations": observations, "failures": failures,
            "wholePDFPaintingClaim": false, "productionUnboundedLayoutOption": false
        ]
        let reportBytes = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
        try hprRequire(reportBytes.count <= Self.maxReferenceBytes, "Comparison evidence exceeds fixed file cap")
        try FileManager.default.createDirectory(at: output.deletingLastPathComponent(), withIntermediateDirectories: true)
        try reportBytes.write(to: output, options: [.withoutOverwriting])
        try hprRequire(try Data(contentsOf: output) == reportBytes, "Comparison evidence readback")
        print("PDF_PUNCTUATION_REFERENCE_COMPARISON geometries=\(geometryCount) failures=\(failures.count) sha256=\(hprSHA(reportBytes))")
        try hprRequire(failures.isEmpty, "Whole-original punctuation comparison failed; inspect the immutable report")
    }

    func testPunctuationDoesNotBroadenUnqualifiedProfiles() throws {
        _ = try verifyPackageSources(writerSHA256: Self.candidateWriterSHA256)
        var values: [(String, NSAttributedString, CGFloat)] = []
        for punctuation in Self.cases {
            let modified = NSMutableString(string: sourceText(punctuation, repetitions: 200))
            modified.insert("\u{05B0}", at: punctuation.firstOffset + 1)
            values.append(("\(punctuation.id)-orphan-mark-after-sign", hprOriginalParagraph(modified as String, size: 12), 8))
        }
        let base = sourceText(Self.cases[0], repetitions: 200)
        for name in ["late-bold-run", "late-underline-run", "late-strike-run"] {
            let value = NSMutableAttributedString(attributedString: hprOriginalParagraph(base, size: 12))
            let late = NSRange(location: value.length - 16, length: 3)
            if name == "late-bold-run" {
                let regular = CTFontCreateWithName("Helvetica" as CFString, 12, nil)
                let traits: CTFontSymbolicTraits = [.boldTrait]
                let bold = try XCTUnwrap(CTFontCreateCopyWithSymbolicTraits(regular, 12, nil, traits, traits))
                value.addAttribute(NSAttributedString.Key(kCTFontAttributeName as String), value: bold, range: late)
            } else {
                value.addAttribute(name == "late-underline-run" ? .underlineStyle : .strikethroughStyle,
                                   value: NSNumber(value: 1), range: late)
            }
            values.append((name, value, 8))
        }
        values.append(("footnote-9.5-with-maqaf", hprOriginalParagraph(base, size: 9.5), 5))
        try hprRequire(values.count == 9, "Exact additional negative-control count")
        var originalWholeAccepted = 0, refused = 0
        for (name, value, spacing) in values {
            try Task.checkCancellation()
            let complete = CTTypesetterCreateWithAttributedStringAndOptions(value, nil)
            if complete != nil {
                let actual = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                    height: 721.89, paragraphSpacing: spacing)
                try hprRequire(actual.boundedParagraphs == 0, "\(name): unchanged original whole path only")
                originalWholeAccepted += 1
            } else {
                do {
                    let unexpected = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                        height: 721.89, paragraphSpacing: spacing)
                    XCTFail("Unqualified profile \(name) returned without refusal; bounded=\(unexpected.boundedParagraphs)")
                } catch {
                    guard case PinkhaDocumentExportError.unsupportedBlock = error else {
                        XCTFail("Unexpected error for \(name), not an original unsupported-profile refusal: \(error)")
                        throw error
                    }
                    // Credit only the actual expected semantic refusal. A
                    // cancellation, I/O error or normal return receives none.
                    refused += 1
                }
            }
        }
        print("PDF_PUNCTUATION_NEGATIVE_CONTEXTS controls=9 wholeAccepted=\(originalWholeAccepted) refused=\(refused) forcedNil=false")
        try hprRequire(originalWholeAccepted + refused == 9, "Every additional negative control must return its actual original result")
    }

    private func actualLines(_ page: PinkhaPDFExport.NativeParagraphPageTrace,
                             original: NSAttributedString, expectsBounded: Bool)
        throws -> (lines: [[String: Any]], windows: [[String: Any]], droppedLookahead: Int) {
        var values: [[String: Any]] = [], windows: [[String: Any]] = []
        var cursor = page.range.location, dropped = 0
        let source = original.string as NSString
        for drawing in page.frames {
            if expectsBounded { try hprRequire(drawing.text.length <= 4096, "Original 4096 UTF16 window cap") }
            try hprRequire(drawing.sourceOffset >= 0 && drawing.sourceOffset <= original.length &&
                drawing.text.length <= original.length - drawing.sourceOffset, "Original source-window range")
            let expected = original.attributedSubstring(from:
                NSRange(location: drawing.sourceOffset, length: drawing.text.length))
            try hprRequire(drawing.text.isEqual(to: expected), "Every window preserves the original attributed substring")
            if expectsBounded && drawing.sourceOffset > 0 {
                try hprRequire(source.character(at: drawing.sourceOffset - 1) == 0x20, "Original ordinary-space window start")
            }
            let native = CTFrameGetLines(drawing.frame) as! [CTLine]
            try hprRequire(drawing.lineCount > 0 && drawing.lineCount <= native.count, "Actual drawn native line count")
            var origins = [CGPoint](repeating: .zero, count: drawing.lineCount)
            CTFrameGetLineOrigins(drawing.frame, CFRange(location: 0, length: drawing.lineCount), &origins)
            let box = CTFrameGetPath(drawing.frame).boundingBox
            for index in 0..<drawing.lineCount {
                let local = CTLineGetStringRange(native[index])
                try hprRequire(local.location >= 0 && local.length > 0 &&
                    local.location <= drawing.text.length && local.length <= drawing.text.length - local.location,
                    "Actual local native line range")
                let absolute = drawing.sourceOffset + local.location
                try hprRequire(absolute == cursor && local.length <= page.range.location + page.range.length - cursor,
                               "Only actually drawn lines advance page coverage")
                var line = try hprOffsetLineRecord(native[index], offset: drawing.sourceOffset)
                line["origin"] = [Double(box.minX + origins[index].x), Double(box.minY + origins[index].y)]
                values.append(line)
                cursor += local.length
            }
            let undrawn = native.count - drawing.lineCount
            dropped += undrawn
            let end = drawing.sourceOffset + drawing.text.length
            windows.append(["sourceRange": [drawing.sourceOffset, drawing.text.length],
                "nativeLineCount": native.count, "drawnLineCount": drawing.lineCount,
                "undrawnLookaheadLines": undrawn, "drawnSourceEnd": cursor,
                "artificialWindowEnd": end < original.length])
            if expectsBounded && end < original.length {
                try hprRequire(source.character(at: end - 1) == 0x20, "Original ordinary-space artificial window end")
            }
            if undrawn > 0 {
                let next = CTLineGetStringRange(native[drawing.lineCount])
                try hprRequire(drawing.sourceOffset + next.location == cursor,
                               "Undrawn native lookahead is not credited as output")
            }
        }
        try hprRequire(cursor == page.range.location + page.range.length, "Complete drawn native page range")
        return (values, windows, dropped)
    }

    private func compare(_ actual: [[String: Any]], with expected: [[String: Any]], label: String) throws {
        try hprRequire(actual.count == expected.count, "\(label): native line count")
        for index in actual.indices {
            var measured = actual[index], original = expected[index]
            let measuredOrigin = try XCTUnwrap(measured.removeValue(forKey: "origin") as? [Double])
            let originalOrigin = try XCTUnwrap(original.removeValue(forKey: "origin") as? [Double])
            try hprRequire(measuredOrigin.count == 2 && originalOrigin.count == 2, "\(label): native origin pair")
            // Original long-body semantics: every glyph/run/index/font/metric is
            // byte-exact. Only native frame translation uses its existing fixed
            // one-millionth-point tolerance, never a new or wider bound.
            try hprRequire(try hprJSON(measured) == hprJSON(original), "\(label)/line\(index): exact native record")
            for coordinate in 0..<2 {
                try hprRequire(measuredOrigin[coordinate].isFinite && originalOrigin[coordinate].isFinite &&
                    abs(measuredOrigin[coordinate] - originalOrigin[coordinate]) <= 0.000001,
                    "\(label)/line\(index)/origin\(coordinate): original native translation tolerance")
            }
        }
    }
}

private func hprRequire(_ condition: Bool, _ message: String,
                        file: StaticString = #filePath, line: UInt = #line) throws {
    guard condition else {
        XCTFail(message, file: file, line: line)
        throw PinkhaDocumentExportError.exportFailed
    }
}

// Original long-body helpers, byte-preserved except their private lb -> hpr prefix.
private func hprSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func hprHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func hprRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func hprJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func hprGlyphRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func hprParagraphStyle(footnote: Bool) -> CTParagraphStyle {
    var direction: CTWritingDirection = .rightToLeft
    var alignment: CTTextAlignment = .right
    var spacing: CGFloat = footnote ? 5 : 8
    var lineSpacing: CGFloat = footnote ? 1.5 : 3
    var head: CGFloat = 0
    var tail: CGFloat = 0
    var firstLine: CGFloat = 0
    return withUnsafePointer(to: &direction) { directionPointer in
        withUnsafePointer(to: &alignment) { alignmentPointer in
            withUnsafePointer(to: &spacing) { spacingPointer in
                withUnsafePointer(to: &lineSpacing) { linePointer in
                    withUnsafePointer(to: &head) { headPointer in
                        withUnsafePointer(to: &tail) { tailPointer in
                            withUnsafePointer(to: &firstLine) { firstPointer in
                                let settings = [
                                    CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPointer),
                                    CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPointer),
                                    CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPointer),
                                    CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePointer),
                                    CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPointer),
                                    CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPointer),
                                    CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPointer)
                                ]
                                return CTParagraphStyleCreate(settings, settings.count)
                            }
                        }
                    }
                }
            }
        }
    }
}

private func hprOriginalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let base = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let traits: CTFontSymbolicTraits = []
    let font = CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
    let style = hprParagraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}

private func hprLineRecord(_ line: CTLine) -> [String: Any] {
    var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
    let width = CTLineGetTypographicBounds(line, &ascent, &descent, &leading)
    let runs = (CTLineGetGlyphRuns(line) as! [CTRun]).map { run -> [String: Any] in
        let count = CTRunGetGlyphCount(run)
        var glyphs = [CGGlyph](repeating: 0, count: count)
        var positions = [CGPoint](repeating: .zero, count: count)
        var advances = [CGSize](repeating: .zero, count: count)
        var indices = [CFIndex](repeating: 0, count: count)
        CTRunGetGlyphs(run, CFRange(location: 0, length: 0), &glyphs)
        CTRunGetPositions(run, CFRange(location: 0, length: 0), &positions)
        CTRunGetAdvances(run, CFRange(location: 0, length: 0), &advances)
        CTRunGetStringIndices(run, CFRange(location: 0, length: 0), &indices)
        let attributes = CTRunGetAttributes(run) as NSDictionary
        let font = attributes[kCTFontAttributeName] as! CTFont
        let matrix = CTRunGetTextMatrix(run)
        return [
            "range": hprRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": hprRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": hprGlyphRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}


private func hprRange(_ value: CFRange) -> [Int] { [value.location, value.length] }

private func hprOffsetLineRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = hprLineRecord(line)
    var lineRange = try XCTUnwrap(record["range"] as? [Int])
    guard lineRange.count == 2, lineRange[0] >= 0 else { throw PinkhaDocumentExportError.exportFailed }
    lineRange[0] += offset; record["range"] = lineRange
    var runs = try XCTUnwrap(record["runs"] as? [[String: Any]])
    for index in runs.indices {
        var range = try XCTUnwrap(runs[index]["range"] as? [Int])
        let indices = try XCTUnwrap(runs[index]["indices"] as? [Int])
        guard range.count == 2, range[0] >= 0, indices.allSatisfy({ $0 >= 0 }) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        range[0] += offset; runs[index]["range"] = range
        runs[index]["indices"] = indices.map { $0 + offset }
    }
    record["runs"] = runs
    return record
}

#endif
