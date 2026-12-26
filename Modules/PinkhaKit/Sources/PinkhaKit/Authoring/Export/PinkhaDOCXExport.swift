import Foundation
#if canImport(ImageIO) && canImport(CoreGraphics)
import ImageIO
import CoreGraphics
#endif

/// The one DOCX projection of native Pinkha blocks. Packaging uses the app's
/// existing ZIPFoundation dependency; this type does not implement a ZIP codec.
public enum PinkhaDOCXExport {
    public static func parts(for snapshot: PinkhaDocumentExportSnapshot) throws -> [String: Data] {
        let snapshot = try snapshot.validated(supportsImages: true, supportsTextColors: true, supportsCallouts: true)
        let containsCheckboxes = snapshot.blocks.contains {
            if case .checkbox = $0.style { return true }
            return false
        }
        let containsImages = snapshot.blocks.contains { $0.image != nil }
        let namespaces = Self.namespaces + (containsCheckboxes ? checkboxNamespaces : "") +
            (containsImages ? imageNamespaces : "")

        let footnotes = try PinkhaFootnoteProjection(snapshot: snapshot)
        guard footnotes.issues.isEmpty else { throw PinkhaDocumentExportError.unresolvedFootnotes }
        let tableCellIDs = Set(snapshot.blocks.flatMap { $0.table?.materializedCellBlockIDs ?? [] })
        let blocks = snapshot.blocks.filter { !footnotes.bodyBlockIDs.contains($0.id) && !tableCellIDs.contains($0.id) }
        guard !blocks.isEmpty || !snapshot.title.isEmpty else { throw PinkhaDocumentExportError.emptyDocument }
        var writer = Writer(snapshot: snapshot, footnotes: footnotes,
                            blocksByID: Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) }))
        var body = ""
        if !snapshot.title.isEmpty && !blocks.contains(where: { $0.style == .title }) {
            body += try writer.plainParagraph(snapshot.title, style: "Title", rtl: TorahAssociationDisplayFormatter.prefersHebrew(snapshot.locale))
        }
        body += try writer.renderBlocks(blocks)
        let section = "<w:sectPr><w:footnotePr><w:numFmt w:val=\"decimal\"/><w:numRestart w:val=\"continuous\"/></w:footnotePr><w:pgSz w:w=\"11906\" w:h=\"16838\"/><w:pgMar w:top=\"1134\" w:right=\"1134\" w:bottom=\"1134\" w:left=\"1134\" w:header=\"567\" w:footer=\"567\"/></w:sectPr>"
        let document = declaration + "<w:document \(namespaces)><w:body>\(body)\(section)</w:body></w:document>"
        var notes = "<w:footnote w:type=\"separator\" w:id=\"-1\"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>"
        notes += "<w:footnote w:type=\"continuationSeparator\" w:id=\"0\"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>"
        for entry in footnotes.entries {
            try Task.checkCancellation()
            let paragraphs = try writer.renderBlocks(entry.bodyBlocks.filter { !tableCellIDs.contains($0.id) },
                                                      isFootnote: true, indentationRoot: entry.bodyBlocks.first)
            notes += "<w:footnote w:id=\"\(entry.number)\">\(paragraphs)</w:footnote>"
        }
        let footnotesXML = declaration + "<w:footnotes \(namespaces)>\(notes)</w:footnotes>"
        let rels = declaration + "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
        let relationships = try writer.links.map { url, id in
            "<Relationship Id=\"\(id)\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink\" Target=\"\(try xml(url))\" TargetMode=\"External\"/>"
        }.sorted().joined()
        let imageRelationships = writer.images.map { resource in
            let original = "<Relationship Id=\"\(resource.relationshipID)\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/image\" Target=\"\(resource.target)\"/>"
            guard resource.displayData != nil else { return original }
            return original + "<Relationship Id=\"\(resource.displayRelationshipID)\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/image\" Target=\"\(resource.displayTarget)\"/>"
        }.joined()
        let imageExtensions = writer.images.map { $0.image.format.fileExtension } +
            (writer.images.contains { $0.displayData != nil } ? ["png"] : [])
        let imageContentTypes = Set(imageExtensions).sorted().map { ext in
            let mime = ext == "png" ? "image/png" : "image/jpeg"
            return "<Default Extension=\"\(ext)\" ContentType=\"\(mime)\"/>"
        }.joined()
        let contentTypes = declaration + """
        <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Default Extension="xml" ContentType="application/xml"/>
        <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
        <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
        <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
        <Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>
        \(imageContentTypes)</Types>
        """
        let documentRelationships = rels + """
        <Relationship Id="styles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
        <Relationship Id="settings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
        <Relationship Id="numbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
        <Relationship Id="footnotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/>
        <Relationship Id="provenance" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" Target="../customXml/item1.xml"/>
        """ + relationships + imageRelationships + "</Relationships>"
        let rootRelationships = rels + "<Relationship Id=\"document\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument\" Target=\"word/document.xml\"/></Relationships>"
        let provenanceBlocks = try snapshot.blocks.map { block in
            try Task.checkCancellation()
            let sources = try block.citations.map { item in
                // Retain the existing Codable association payload, including
                // provenance and unknown fields. No parallel source codec.
                let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
                let payload = String(decoding: try encoder.encode(item), as: UTF8.self)
                return "<source id=\"\(try xml(item.id))\" provider=\"\(try xml(item.providerID))\" canonicalKey=\"\(try xml(item.canonicalKey))\" externalID=\"\(try xml(item.externalID))\" labelHe=\"\(try xml(item.labelHe))\" labelEn=\"\(try xml(item.labelEn ?? ""))\"><payload encoding=\"json\">\(try xml(payload))</payload></source>"
            }.joined()
            let imageMetadata: String
            if let image = block.image {
                guard let resource = writer.imagesByBlockID[block.id] else {
                    throw PinkhaDocumentExportError.invalidSnapshot
                }
                let orientationMetadata = image.orientation == .up ? "" :
                    " orientation=\"\(image.orientation.rawValue)\" displayPixelWidth=\"\(image.displayPixelWidth)\" displayPixelHeight=\"\(image.displayPixelHeight)\""
                let displayMetadata = resource.displayData == nil ? "" :
                    " displayMediaPart=\"word/\(resource.displayTarget)\" displayMimeType=\"image/png\" displayOrientation=\"1\" displayDerivation=\"native-CGContext-ImageIO-orientation\""
                imageMetadata = "<image nativeObjectID=\"\(try xml(image.nativeObjectID))\" fileName=\"\(try xml(image.fileName))\" mimeType=\"\(image.format.mimeType)\" pixelWidth=\"\(image.pixelWidth)\" pixelHeight=\"\(image.pixelHeight)\" mediaPart=\"word/\(resource.target)\" dataProvenance=\"native-provider-returned\"\(orientationMetadata)\(displayMetadata)/>"
            } else { imageMetadata = "" }
            return "<block id=\"\(try xml(block.id))\">\(sources)\(try tableProvenance(block.table))\(imageMetadata)\(try calloutProvenance(block.callout))</block>"
        }.joined()
        let provenance = declaration + "<pinkhaExport xmlns=\"urn:pinkha:export:1\" spaceID=\"\(try xml(snapshot.spaceID))\" objectID=\"\(try xml(snapshot.objectID))\">\(provenanceBlocks)</pinkhaExport>"
        var parts = [
            "[Content_Types].xml": Data(contentTypes.utf8),
            "_rels/.rels": Data(rootRelationships.utf8),
            "word/document.xml": Data(document.utf8),
            "word/_rels/document.xml.rels": Data(documentRelationships.utf8),
            "word/footnotes.xml": Data(footnotesXML.utf8),
            "word/_rels/footnotes.xml.rels": Data((rels + relationships + imageRelationships + "</Relationships>").utf8),
            "word/styles.xml": Data(styles.utf8),
            "word/settings.xml": Data((declaration + "<w:settings xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:compat/><w:themeFontLang w:val=\"en-US\" w:bidi=\"he-IL\"/></w:settings>").utf8),
            "word/numbering.xml": Data(writer.numberingXML.utf8),
            "customXml/item1.xml": Data(provenance.utf8)
        ]
        for resource in writer.images {
            try Task.checkCancellation()
            // These are the exact bytes returned by the original image provider.
            // The native file's display name is never a filesystem or ZIP path.
            parts["word/" + resource.target] = resource.image.data
            if let displayData = resource.displayData {
                parts["word/" + resource.displayTarget] = displayData
            }
        }
        return parts
    }

    /// Preserve the projected native presentation without editing the source
    /// block text or treating an icon image ID as a file-block object identity.
    private static func calloutProvenance(_ callout: PinkhaAuthoringCallout?) throws -> String {
        guard let callout else { return "" }
        switch callout.icon {
        case .emoji(let value):
            return "<callout iconKind=\"emoji\" iconText=\"\(try xml(value))\" backgroundRGB=\"\(callout.backgroundColor.hexRGB)\"/>"
        case .imageID:
            throw PinkhaDocumentExportError.unsupportedBlock("native callout image icon")
        }
    }

    /// Keep exact native row/column/cell identities alongside the existing source
    /// payload. Empty matrix positions have no fabricated native block identifier.
    private static func tableProvenance(_ table: PinkhaAuthoringTable?) throws -> String {
        guard let table else { return "" }
        let columns = try table.columnIDs.map { "<column id=\"\(try xml($0))\"/>" }.joined()
        let rows = try table.rows.map { row in
            try Task.checkCancellation()
            let cells = try row.cellBlockIDs.enumerated().map { index, id in
                let block = try id.map { " blockID=\"\(try xml($0))\"" } ?? ""
                return "<cell columnID=\"\(try xml(table.columnIDs[index]))\"\(block)/>"
            }.joined()
            return "<row id=\"\(try xml(row.id))\" isHeader=\"\(row.isHeader ? "true" : "false")\">\(cells)</row>"
        }.joined()
        return "<table>\(columns)\(rows)</table>"
    }

    private static let declaration = "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
    private static let namespaces = "xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\" xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\""

    private static let imageNamespaces = " xmlns:wp=\"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing\" xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\" xmlns:pic=\"http://schemas.openxmlformats.org/drawingml/2006/picture\""

    private static let checkboxNamespaces = " xmlns:w14=\"http://schemas.microsoft.com/office/word/2010/wordml\" xmlns:mc=\"http://schemas.openxmlformats.org/markup-compatibility/2006\" mc:Ignorable=\"w14\""

    private struct Writer {
        let snapshot: PinkhaDocumentExportSnapshot
        let footnotes: PinkhaFootnoteProjection
        let blocksByID: [String: PinkhaAuthoringBlock]
        let referencesByBlock: [String: [PinkhaFootnoteProjection.Entry]]

        init(snapshot: PinkhaDocumentExportSnapshot, footnotes: PinkhaFootnoteProjection,
             blocksByID: [String: PinkhaAuthoringBlock]) {
            self.snapshot = snapshot
            self.footnotes = footnotes
            self.blocksByID = blocksByID
            // Keep original projection order within each exact lookup group.
            referencesByBlock = Dictionary(grouping: footnotes.entries, by: \.referenceBlockID)
        }

        struct ImageResource {
            let image: PinkhaAuthoringImage
            let relationshipID: String
            let target: String
            let drawingID: Int
            /// A separate native rendered display view; never replaces provider data.
            let displayData: Data?
            var displayRelationshipID: String { relationshipID + "Display" }
            var displayTarget: String { "media/image\(drawingID)-display.png" }
        }
        var images: [ImageResource] = []
        var imagesByBlockID: [String: ImageResource] = [:]
        // One export may contain many occurrences of the same immutable native
        // image. Match opaque identity bytes before comparing the full capture.
        var imagesByNativeObjectID: [Data: [ImageResource]] = [:]
        var links: [String: String] = [:]
        var numberedStarts: [(level: Int, start: Int)] = []
        var maximumListLevel = 0
        var checkboxCount = 0
        var numberedSequences: [Int: (number: Int, id: Int)] = [:]

        /// Word coalesces adjacent same-style tables without an intervening paragraph.
        /// Keep this state local to one body or footnote; a native paragraph or table
        /// citation already provides separation. The empty structural paragraph has
        /// no source identity, run or text and does not change the canonical snapshot.
        mutating func renderBlocks(_ blocks: [PinkhaAuthoringBlock], isFootnote: Bool = false,
                                   indentationRoot: PinkhaAuthoringBlock? = nil) throws -> String {
            var result = ""
            var previousWasTable = false
            for (index, block) in blocks.enumerated() {
                try Task.checkCancellation()
                let rendered = try render(block, isFootnote: isFootnote,
                                          noteMarker: isFootnote && index == 0,
                                          indentationRoot: indentationRoot)
                if previousWasTable && rendered.hasPrefix("<w:tbl>") {
                    result += "<w:p><w:pPr><w:spacing w:before=\"0\" w:after=\"0\" w:line=\"1\" w:lineRule=\"exact\"/></w:pPr></w:p>"
                }
                result += rendered
                previousWasTable = block.table != nil
            }
            return result
        }

        /// Table cells stay in the canonical snapshot for anchors/provenance.
        /// Only this rendering traversal places them inside the native matrix.
        mutating func render(_ block: PinkhaAuthoringBlock, isFootnote: Bool = false,
                             noteMarker: Bool = false,
                             indentationRoot: PinkhaAuthoringBlock? = nil) throws -> String {
            guard let table = block.table else {
                return try paragraph(block, isFootnote: isFootnote, noteMarker: noteMarker,
                                     indentationRoot: indentationRoot)
            }
            // Word treats a row with more than 63 cells as invalid (MS-OI29500 17.4.78).
            guard (1...63).contains(table.columnIDs.count) else {
                throw PinkhaDocumentExportError.unsupportedBlock("DOCX tables support at most 63 columns")
            }
            let indentation = block.exportIndentation(relativeTo: indentationRoot)
            let inset = (indentation.points * 20).rounded()
            let contentWidth = 11906 - 1134 - 1134
            guard inset.isFinite, inset >= 0, inset < Double(contentWidth) else {
                throw PinkhaDocumentExportError.unsupportedBlock("DOCX table indentation exceeds the page text area")
            }
            let width = contentWidth - Int(inset)
            let count = table.columnIDs.count
            let minimumWidth = width / count
            guard minimumWidth > 0 else {
                throw PinkhaDocumentExportError.unsupportedBlock("DOCX table columns exceed the page text area")
            }
            let widths = (0..<count).map { minimumWidth + ($0 < width % count ? 1 : 0) }
            let padding = min(120, max(0, (minimumWidth - 1) / 2))
            if noteMarker { numberedSequences.removeAll(keepingCapacity: true) }
            numberedSequences = numberedSequences.filter { $0.key < indentation.level }
            let surroundingSequences = numberedSequences
            defer { numberedSequences = surroundingSequences }

            // A table-root note marker and canonical citations remain an ordinary
            // original paragraph. No source text is invented for the table root.
            var prefix = ""
            if noteMarker || !block.citations.isEmpty {
                prefix = try paragraph(block, isFootnote: isFootnote, noteMarker: noteMarker,
                                       indentationRoot: indentationRoot)
            }
            // Columns stay in their stored order; `bidiVisual` alone makes Word paint the
            // first one on the right. Word then measures `tblInd` from the right edge too, so
            // it is written only when the block's own indentation is on the table's first side.
            // bidi of the text belongs to each original cell paragraph.
            let blockIsRightToLeft = block.direction.isRightToLeft(locale: snapshot.locale)
            let leadingInset = blockIsRightToLeft == table.isRightToLeft ? Int(inset) : 0
            let tableIndent = leadingInset == 0 ? "" : "<w:tblInd w:w=\"\(leadingInset)\" w:type=\"dxa\"/>"
            let visualOrder = table.isRightToLeft ? "<w:bidiVisual/>" : ""
            let borders = ["top", "left", "bottom", "right", "insideH", "insideV"].map {
                "<w:\($0) w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"808080\"/>"
            }.joined()
            let properties = "<w:tblPr>\(visualOrder)<w:tblW w:w=\"\(width)\" w:type=\"dxa\"/>" +
                "<w:jc w:val=\"left\"/>\(tableIndent)<w:tblBorders>\(borders)</w:tblBorders>" +
                "<w:tblLayout w:type=\"fixed\"/><w:tblCellMar>" +
                "<w:top w:w=\"80\" w:type=\"dxa\"/><w:left w:w=\"\(padding)\" w:type=\"dxa\"/>" +
                "<w:bottom w:w=\"80\" w:type=\"dxa\"/><w:right w:w=\"\(padding)\" w:type=\"dxa\"/>" +
                "</w:tblCellMar></w:tblPr>"
            let grid = "<w:tblGrid>" + widths.map { "<w:gridCol w:w=\"\($0)\"/>" }.joined() + "</w:tblGrid>"
            var rows = ""
            var leadingHeaders = true
            for row in table.rows {
                try Task.checkCancellation()
                let repeats = leadingHeaders && row.isHeader
                if !row.isHeader { leadingHeaders = false }
                let rowProperties = repeats ? "<w:trPr><w:tblHeader/></w:trPr>" : ""
                var cells = ""
                for (column, id) in row.cellBlockIDs.enumerated() {
                    try Task.checkCancellation()
                    var content = "<w:p/>"
                    if let id {
                        guard let cell = blocksByID[id], cell.id.utf8.elementsEqual(id.utf8) else {
                            throw PinkhaDocumentExportError.invalidSnapshot
                        }
                        let local = cell.exportIndentation(relativeTo: block)
                        let native = (local.points * 20).rounded()
                        let intrinsic: Int
                        switch cell.style {
                        case .bullet, .numbered: intrinsic = 360
                        case .quote: intrinsic = 720
                        default: intrinsic = 0
                        }
                        guard native.isFinite, native >= 0,
                              native + Double(intrinsic) < Double(widths[column] - padding * 2) else {
                            throw PinkhaDocumentExportError.unsupportedBlock("DOCX cell indentation exceeds its text area")
                        }
                        // Preserve the native ordinal, but a distinct cell must not
                        // borrow a list sequence from another cell or surrounding text.
                        numberedSequences.removeAll(keepingCapacity: true)
                        content = try paragraph(cell, isFootnote: isFootnote, indentationRoot: block)
                    }
                    let header = row.isHeader ? "<w:shd w:val=\"clear\" w:color=\"auto\" w:fill=\"ECEFF1\"/>" : ""
                    cells += "<w:tc><w:tcPr><w:tcW w:w=\"\(widths[column])\" w:type=\"dxa\"/>" +
                        "\(header)<w:vAlign w:val=\"top\"/></w:tcPr>\(content)</w:tc>"
                }
                // Deliberately omit cantSplit/exact row heights. Word's documented
                // cantSplit deviation can cut off a row taller than a page; normal
                // editable row flow preserves long cell content (MS-OI29500 17.4.6).
                rows += "<w:tr>\(rowProperties)\(cells)</w:tr>"
            }
            return prefix + "<w:tbl>\(properties)\(grid)\(rows)</w:tbl>"
        }

        mutating func paragraph(_ block: PinkhaAuthoringBlock, isFootnote: Bool = false, noteMarker: Bool = false,
                                indentationRoot: PinkhaAuthoringBlock? = nil) throws -> String {
            let indentation = block.exportIndentation(relativeTo: indentationRoot)
            if noteMarker { numberedSequences.removeAll(keepingCapacity: true) }
            // A child list must not terminate its ancestor's editable sequence.
            // Returning to a shallower block closes only the deeper contexts.
            numberedSequences = numberedSequences.filter { $0.key <= indentation.level }
            let rtl = block.direction.isRightToLeft(locale: snapshot.locale)
            var properties = ""
            var nextNumberedSequence: (number: Int, id: Int)? = nil
            switch block.style {
            case .paragraph, .checkbox: break
            case .title: properties += "<w:pStyle w:val=\"Title\"/><w:keepNext/>"
            case .heading(let level):
                guard (1...6).contains(level) else { throw PinkhaDocumentExportError.invalidSnapshot }
                properties += "<w:pStyle w:val=\"Heading\(level)\"/><w:keepNext/>"
            case .quote:
                properties += "<w:pStyle w:val=\"Quote\"/>"
                // The native quote is regular text with an accent100 leading
                // marker. Paragraph borders are physical, independent of bidi.
                let edge = rtl ? "right" : "left"
                properties += "<w:pBdr><w:\(edge) w:val=\"single\" w:sz=\"16\" w:space=\"15\" w:color=\"377AFF\"/></w:pBdr>"
            case .code: properties += "<w:pStyle w:val=\"Code\"/>"
            case .bullet:
                try registerListLevel(indentation.level)
                properties += "<w:numPr><w:ilvl w:val=\"\(indentation.level)\"/><w:numId w:val=\"1\"/></w:numPr>"
            case .numbered(let start):
                guard start > 0 else { throw PinkhaDocumentExportError.invalidSnapshot }
                try registerListLevel(indentation.level)
                // Native ordinals are retained. Consecutive items at this depth
                // share an editable instance across deeper children; a real
                // restart, same-depth interruption, or new footnote starts anew.
                let id: Int
                if let previous = numberedSequences[indentation.level],
                   previous.number < Int.max, start == previous.number + 1 {
                    id = previous.id
                } else {
                    numberedStarts.append((indentation.level, start))
                    id = numberedStarts.count + 1
                }
                nextNumberedSequence = (start, id)
                properties += "<w:numPr><w:ilvl w:val=\"\(indentation.level)\"/><w:numId w:val=\"\(id)\"/></w:numPr>"
            case .divider: properties += "<w:pBdr><w:bottom w:val=\"single\" w:sz=\"4\" w:space=\"6\" w:color=\"808080\"/></w:pBdr>"
            }
            numberedSequences[indentation.level] = nextNumberedSequence
            if isFootnote && !properties.contains("<w:pStyle") { properties = "<w:pStyle w:val=\"FootnoteText\"/>" + properties }
            let alignment: String
            switch block.alignment {
            case .automatic: alignment = rtl ? "right" : "left"
            case .left: alignment = "left"
            case .right: alignment = "right"
            case .center: alignment = "center"
            case .justified: alignment = "both"
            }
            if let callout = block.callout {
                properties += "<w:shd w:val=\"clear\" w:color=\"auto\" w:fill=\"\(callout.backgroundColor.hexRGB)\"/>"
            }
            if rtl { properties += "<w:bidi/>" }
            properties += try indentationProperties(indentation, style: block.style)
            properties += "<w:jc w:val=\"\(alignment)\"/>"
            if case .heading(let level) = block.style {
                properties += "<w:outlineLvl w:val=\"\(level - 1)\"/>"
            }
            var content = noteMarker ? "<w:r><w:rPr><w:rStyle w:val=\"FootnoteReference\"/></w:rPr><w:footnoteRef/></w:r><w:r><w:t xml:space=\"preserve\"> </w:t></w:r>" : ""
            if let callout = block.callout {
                switch callout.icon {
                case .emoji(let value):
                    // A separate original run leaves every native UTF-16 span
                    // and footnote offset relative to the unchanged body text.
                    content += try run(value + " ", styles: [])
                case .imageID:
                    throw PinkhaDocumentExportError.unsupportedBlock("native callout image icon")
                }
            }
            if case .checkbox(let checked) = block.style {
                checkboxCount += 1
                content += checkbox(checked, id: checkboxCount, rtl: rtl)
                content += try run(" ", styles: [])
            }

            if let image = block.image {
                content += try imageDrawing(image, blockID: block.id, indentation: indentation)
            }
            let references = isFootnote ? [] : referencesByBlock[block.id] ?? []
            // Boundary lookup preserves the same order as the former filter.
            let referencesByOffset = Dictionary(grouping: references, by: \.referenceUTF16Offset)
            let nativeText = block.text.text as NSString
            var boundaries = Set([0, nativeText.length])
            var starts: [Int: [Int]] = [:]
            var ends: [Int: [Int]] = [:]
            for (index, span) in block.inlineStyles.enumerated() {
                let end = NSMaxRange(span.range)
                boundaries.insert(span.range.location)
                boundaries.insert(end)
                starts[span.range.location, default: []].append(index)
                ends[end, default: []].append(index)
            }
            let hasTextColors = block.textColor != nil || block.inlineStyles.contains { $0.textColor != nil }
            var referenceColorStarts: [Int: [Int]] = [:]
            var referenceColorProperties: [Int: String] = [:]
            for reference in references {
                boundaries.insert(reference.referenceUTF16Offset)
                if hasTextColors {
                    // Original mounted footnote display samples the START of
                    // the final reference fragment, while insertion stays at
                    // its END. A later run must not supply the marker's color.
                    guard let fragment = reference.fragments.last,
                          fragment.blockID.utf8.elementsEqual(block.id.utf8) else {
                        throw PinkhaDocumentExportError.unresolvedFootnotes
                    }
                    boundaries.insert(fragment.range.location)
                    referenceColorStarts[fragment.range.location, default: []].append(reference.number)
                }
            }
            let offsets = boundaries.sorted()
            var active = InlineState()
            for (start, end) in zip(offsets, offsets.dropFirst()) {
                // Validated nonempty spans leave before the next spans enter.
                // An enclosing duplicate trait/link remains active until its own end.
                for index in ends[start] ?? [] { active.change(block.inlineStyles[index], index: index, by: -1) }
                for index in starts[start] ?? [] { active.change(block.inlineStyles[index], index: index, by: 1) }
                let range = NSRange(location: start, length: end - start)
                let text = nativeText.substring(with: range)
                let color = active.currentTextColor() ?? block.textColor
                if let numbers = referenceColorStarts[start] {
                    let property = color.map { "<w:color w:val=\"\($0.hexRGB)\"/>" } ?? ""
                    for number in numbers { referenceColorProperties[number] = property }
                }
                var rendered = try run(text, styles: active.styles, textColor: color)
                guard active.links.count <= 1 else { throw PinkhaDocumentExportError.invalidSnapshot }
                if let url = active.links.keys.first {
                    let id = links[url.absoluteString] ?? "link\(links.count + 1)"
                    links[url.absoluteString] = id
                    rendered = "<w:hyperlink r:id=\"\(id)\">\(rendered)</w:hyperlink>"
                }
                content += rendered
                for note in referencesByOffset[end] ?? [] {
                    let color: String
                    if hasTextColors {
                        guard let captured = referenceColorProperties[note.number] else {
                            throw PinkhaDocumentExportError.unresolvedFootnotes
                        }
                        color = captured
                    } else { color = "" }
                    content += "<w:r><w:rPr><w:rStyle w:val=\"FootnoteReference\"/>\(color)</w:rPr><w:footnoteReference w:id=\"\(note.number)\"/></w:r>"
                }
            }
            if !block.citations.isEmpty {
                content += try run(" (" + block.citations.map { TorahAssociationDisplayFormatter.label(for: $0, locale: snapshot.locale, style: snapshot.citationStyle) }.joined(separator: "; ") + ")", styles: [.italic])
            }
            return "<w:p><w:pPr>\(properties)</w:pPr>\(content)</w:p>"
        }

        /// A native image remains one editable inline DrawingML picture. Fit its
        /// original aspect ratio within the A4 text area; never crop/re-encode it.
        /// 96 image pixels per inch and 914400 EMU per inch define the DOCX size.
        private mutating func imageDrawing(_ image: PinkhaAuthoringImage, blockID: String,
                                           indentation: (level: Int, points: Double)) throws -> String {
            try Task.checkCancellation()
            let contentWidth = Double(11906 - 1134 - 1134) / 20 - indentation.points
            // Leave the existing paragraph spacing and footnote marker room.
            let contentHeight = Double(16838 - 1134 - 1134 - 240) / 20
            let naturalWidth = Double(image.displayPixelWidth) * 0.75
            let naturalHeight = Double(image.displayPixelHeight) * 0.75
            guard contentWidth.isFinite, contentWidth > 0,
                  naturalWidth.isFinite, naturalHeight.isFinite else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            let scale = min(1, contentWidth / naturalWidth, contentHeight / naturalHeight)
            let width = max(1, Int((naturalWidth * scale * 12700).rounded()))
            let height = max(1, Int((naturalHeight * scale * 12700).rounded()))
            guard imagesByBlockID[blockID] == nil else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            // Drawing identity and geometry belong to each occurrence. Media
            // identity belongs to one complete, byte-equivalent native capture.
            let drawingID = imagesByBlockID.count + 1
            let nativeID = Data(image.nativeObjectID.utf8)
            let resource: ImageResource
            if let reused = imagesByNativeObjectID[nativeID]?.first(where: {
                $0.image == image &&
                $0.image.fileName.utf8.elementsEqual(image.fileName.utf8)
            }) {
                resource = reused
            } else {
                let number = images.count + 1
                resource = ImageResource(image: image, relationshipID: "image\(number)",
                    target: "media/image\(number).\(image.format.fileExtension)", drawingID: number,
                    displayData: image.orientation == .up ? nil : try Self.orientedDisplayPNG(image))
                images.append(resource)
                imagesByNativeObjectID[nativeID, default: []].append(resource)
            }
            imagesByBlockID[blockID] = resource
            let name = try xml(image.fileName.isEmpty ? "Image \(drawingID)" : image.fileName)
            let description = try xml(image.fileName)
            // A processed display bitmap avoids reader-dependent application of
            // intrinsic EXIF plus DrawingML transforms. MS-ODRAWXML 1.3.3 keeps
            // the unmodified original in imgProps; no invented editing effect.
            let blip: String
            if resource.displayData != nil {
                blip = "<a:blip r:embed=\"\(resource.displayRelationshipID)\"><a:extLst>" +
                    "<a:ext uri=\"{BEBA8EAE-BF5A-486c-A8C5-ECC9F3942E4B}\">" +
                    "<a14:imgProps xmlns:a14=\"http://schemas.microsoft.com/office/drawing/2010/main\">" +
                    "<a14:imgLayer r:embed=\"\(resource.relationshipID)\"/>" +
                    "</a14:imgProps></a:ext></a:extLst></a:blip>"
            } else {
                blip = "<a:blip r:embed=\"\(resource.relationshipID)\"/>"
            }
            let transform = "<a:xfrm><a:off x=\"0\" y=\"0\"/><a:ext cx=\"\(width)\" cy=\"\(height)\"/></a:xfrm>"
            return """
            <w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="\(width)" cy="\(height)"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="\(drawingID)" name="\(name)" descr="\(description)"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="\(name)"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill>\(blip)<a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr>\(transform)<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>
            """
        }


        /// Produce a separately labelled lossless display part through the
        /// ORIGINAL Apple decoder, CGContext and PNG encoder. Original media
        /// stays immutable. Unsupported native pixel/profile combinations fail
        /// explicitly; there is no 8-bit conversion, resampling or gamut fallback.
        private static func orientedDisplayPNG(_ image: PinkhaAuthoringImage) throws -> Data {
            try Task.checkCancellation()
            #if canImport(ImageIO) && canImport(CoreGraphics)
            let decode = [kCGImageSourceShouldCache as String: true,
                          kCGImageSourceShouldCacheImmediately as String: true] as CFDictionary
            guard let source = CGImageSourceCreateWithData(image.data as CFData, nil),
                  let raw = CGImageSourceCreateImageAtIndex(source, 0, decode),
                  raw.width == image.pixelWidth, raw.height == image.pixelHeight,
                  let space = raw.colorSpace,
                  space.model == .rgb || space.model == .monochrome,
                  raw.bitsPerComponent == 8 || raw.bitsPerComponent == 16,
                  !raw.bitmapInfo.contains(.floatComponents) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native image display cannot preserve this pixel format")
            }
            let hasAlpha: Bool
            switch raw.alphaInfo {
            case .first, .last, .premultipliedFirst, .premultipliedLast: hasAlpha = true
            case .none, .noneSkipFirst, .noneSkipLast: hasAlpha = false
            default:
                throw PinkhaDocumentExportError.unsupportedBlock("Native image display cannot preserve this alpha format")
            }
            let alpha: CGImageAlphaInfo = hasAlpha ? .premultipliedLast :
                (space.model == .rgb ? .noneSkipLast : .none)
            let byteOrder: CGBitmapInfo = raw.bitsPerComponent == 16 ? .byteOrder16Little :
                (space.model == .rgb ? .byteOrder32Big : [])
            let bitmapInfo = alpha.rawValue | byteOrder.rawValue
            let channels = space.numberOfComponents + (space.model == .rgb || hasAlpha ? 1 : 0)
            let componentBytes = raw.bitsPerComponent / 8
            let row = image.displayPixelWidth.multipliedReportingOverflow(by: channels * componentBytes)
            guard !row.overflow,
                  !row.partialValue.multipliedReportingOverflow(by: image.displayPixelHeight).overflow else {
                throw PinkhaDocumentExportError.invalidSnapshot
            }
            func context() throws -> CGContext {
                guard let value = CGContext(data: nil, width: image.displayPixelWidth,
                    height: image.displayPixelHeight, bitsPerComponent: raw.bitsPerComponent,
                    bytesPerRow: 0, space: space, bitmapInfo: bitmapInfo) else {
                    throw PinkhaDocumentExportError.unsupportedBlock("Native image display context cannot preserve the original color space and depth")
                }
                value.interpolationQuality = .none
                value.setShouldAntialias(false)
                value.setBlendMode(.copy)
                value.setRenderingIntent(raw.renderingIntent)
                return value
            }
            let display = try context()
            let width = CGFloat(raw.width), height = CGFloat(raw.height)
            let transform: CGAffineTransform
            switch image.orientation {
            case .up: transform = .identity
            case .upMirrored: transform = .init(a: -1, b: 0, c: 0, d: 1, tx: width, ty: 0)
            case .down: transform = .init(a: -1, b: 0, c: 0, d: -1, tx: width, ty: height)
            case .downMirrored: transform = .init(a: 1, b: 0, c: 0, d: -1, tx: 0, ty: height)
            case .leftMirrored: transform = .init(a: 0, b: -1, c: -1, d: 0, tx: height, ty: width)
            case .right: transform = .init(a: 0, b: -1, c: 1, d: 0, tx: 0, ty: width)
            case .rightMirrored: transform = .init(a: 0, b: 1, c: 1, d: 0, tx: 0, ty: 0)
            case .left: transform = .init(a: 0, b: 1, c: -1, d: 0, tx: height, ty: 0)
            }
            display.concatenate(transform)
            display.draw(raw, in: CGRect(x: 0, y: 0, width: width, height: height))
            try Task.checkCancellation()
            guard let upright = display.makeImage() else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native image display rendering failed")
            }
            let bytes = NSMutableData()
            guard let destination = CGImageDestinationCreateWithData(bytes as CFMutableData,
                    "public.png" as CFString, 1, nil) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native lossless image display encoder is unavailable")
            }
            CGImageDestinationAddImage(destination, upright,
                [kCGImagePropertyOrientation as String: 1] as CFDictionary)
            guard CGImageDestinationFinalize(destination) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native lossless image display encoding failed")
            }
            try Task.checkCancellation()
            let data = bytes as Data
            guard let checkSource = CGImageSourceCreateWithData(data as CFData, nil),
                  CGImageSourceGetType(checkSource) as String? == "public.png",
                  CGImageSourceGetCount(checkSource) == 1,
                  CGImageSourceGetStatus(checkSource) == .statusComplete,
                  let properties = CGImageSourceCopyPropertiesAtIndex(checkSource, 0, nil) as? [String: Any],
                  ((properties[kCGImagePropertyOrientation as String] as? NSNumber)?.intValue ?? 1) == 1,
                  let decoded = CGImageSourceCreateImageAtIndex(checkSource, 0, decode),
                  decoded.width == image.displayPixelWidth, decoded.height == image.displayPixelHeight,
                  decoded.bitsPerComponent == raw.bitsPerComponent,
                  let decodedSpace = decoded.colorSpace, CFEqual(space, decodedSpace),
                  (space.copyICCData() as Data?) == (decodedSpace.copyICCData() as Data?) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native image display changed dimensions, depth, orientation or color profile")
            }
            // Validate the encoder's actual decoded pixels, including alpha, in
            // the same original native profile/precision. Padding is not content.
            let check = try context()
            check.draw(decoded, in: CGRect(x: 0, y: 0,
                width: image.displayPixelWidth, height: image.displayPixelHeight))
            guard let expected = display.data, let actual = check.data else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native image display pixel validation is unavailable")
            }
            for y in 0..<image.displayPixelHeight {
                try Task.checkCancellation()
                let lhs = expected.advanced(by: y * display.bytesPerRow)
                let rhs = actual.advanced(by: y * check.bytesPerRow)
                if !hasAlpha && space.model == .rgb {
                    // The fourth component is explicitly unused padding, not
                    // original alpha. Compare every actual source component.
                    for x in 0..<image.displayPixelWidth {
                        let offset = x * channels * componentBytes
                        guard UnsafeRawBufferPointer(start: lhs.advanced(by: offset),
                            count: space.numberOfComponents * componentBytes).elementsEqual(
                            UnsafeRawBufferPointer(start: rhs.advanced(by: offset),
                                count: space.numberOfComponents * componentBytes)) else {
                            throw PinkhaDocumentExportError.unsupportedBlock("Native lossless image display changed decoded colors")
                        }
                    }
                } else {
                    guard UnsafeRawBufferPointer(start: lhs, count: row.partialValue).elementsEqual(
                        UnsafeRawBufferPointer(start: rhs, count: row.partialValue)) else {
                        throw PinkhaDocumentExportError.unsupportedBlock("Native lossless image display changed decoded colors or alpha")
                    }
                }
            }
            return data
            #else
            throw PinkhaDocumentExportError.unsupportedBlock("Image display export requires the original Apple ImageIO renderer")
            #endif
        }

        /// Each span contributes twice, independent of the number of text runs.
        /// Count individual option bits so overlapping and future traits preserve
        /// the exact union, including the high bit of the existing Int raw value.
        private struct InlineState {
            private var counts: [Int: Int] = [:]
            private var raw: UInt = 0
            var links: [URL: Int] = [:]
            private var colors: [Int: PinkhaAuthoringTextColor] = [:]
            private var colorHeap: [Int] = []
            var styles: PinkhaAuthoringInlineStyle { .init(rawValue: Int(bitPattern: raw)) }

            mutating func change(_ span: PinkhaAuthoringSpan, index: Int, by delta: Int) {
                if let color = span.textColor {
                    if delta > 0 {
                        colors[index] = color
                        colorHeap.append(index)
                        var child = colorHeap.count - 1
                        while child > 0 {
                            let parent = (child - 1) / 2
                            guard colorHeap[child] > colorHeap[parent] else { break }
                            colorHeap.swapAt(child, parent)
                            child = parent
                        }
                    } else {
                        colors.removeValue(forKey: index)
                    }
                }
                var bits = UInt(bitPattern: span.styles.rawValue)
                while bits != 0 {
                    let bit = bits.trailingZeroBitCount
                    let mask = UInt(1) << bit
                    let count = (counts[bit] ?? 0) + delta
                    if count == 0 {
                        counts.removeValue(forKey: bit)
                        raw &= ~mask
                    } else {
                        counts[bit] = count
                        raw |= mask
                    }
                    bits &= bits &- 1
                }
                guard let url = span.link, !PinkhaSemanticTextAnchor.isReservedMarkerURL(url) else { return }
                let count = (links[url] ?? 0) + delta
                if count == 0 { links.removeValue(forKey: url) }
                else { links[url] = count }
            }

            /// Last ORIGINAL mark wins, regardless of range start/end order.
            /// Lazy max-heap removal preserves O(spans log spans) processing;
            /// no text run scans every overlapping mark in a long document.
            mutating func currentTextColor() -> PinkhaAuthoringTextColor? {
                while let index = colorHeap.first {
                    if let color = colors[index] { return color }
                    let tail = colorHeap.removeLast()
                    guard !colorHeap.isEmpty else { break }
                    colorHeap[0] = tail
                    var parent = 0
                    while parent * 2 + 1 < colorHeap.count {
                        let left = parent * 2 + 1
                        let right = left + 1
                        let child = right < colorHeap.count && colorHeap[right] > colorHeap[left] ? right : left
                        guard colorHeap[child] > colorHeap[parent] else { break }
                        colorHeap.swapAt(child, parent)
                        parent = child
                    }
                }
                return nil
            }
        }

        private mutating func registerListLevel(_ level: Int) throws {
            // Word supports nine level definitions (MS-OI29500 2.1.280).
            // A deeper native list must not become a flattened or unreadable file.
            guard (0...8).contains(level) else {
                throw PinkhaDocumentExportError.unsupportedBlock("DOCX lists support at most nine nested levels")
            }
            maximumListLevel = max(maximumListLevel, level)
        }

        private func indentationProperties(_ indentation: (level: Int, points: Double),
                                           style: PinkhaAuthoringBlockStyle) throws -> String {
            // Flat documents keep their existing serialized paragraph properties.
            guard indentation.level != 0 || indentation.points != 0 else { return "" }
            let inset: Int
            let trailing: Int
            let hanging: String
            switch style {
            case .bullet, .numbered:
                inset = 360; trailing = 0; hanging = " w:hanging=\"240\""
            case .quote:
                inset = 360; trailing = 360; hanging = ""
            default:
                inset = 0; trailing = 0; hanging = ""
            }
            let nativeTwips = (indentation.points * 20).rounded()
            // Match the actual A4 section's width and margins above. Refuse an
            // inset outside the text area before converting a Double to Int.
            let contentWidth = 11906 - 1134 - 1134
            guard nativeTwips.isFinite, nativeTwips >= 0,
                  nativeTwips + Double(inset + trailing) < Double(contentWidth) else {
                throw PinkhaDocumentExportError.unsupportedBlock("DOCX indentation exceeds the page text area")
            }
            let leading = Int(nativeTwips) + inset
            let end = trailing == 0 ? "" : " w:end=\"\(trailing)\""
            // Logical edges keep Hebrew and English indentation independent of
            // explicit paragraph alignment. Existing quote/list insets remain.
            return "<w:ind w:start=\"\(leading)\"\(end)\(hanging)/>"
        }

        /// Keep the checkbox's single-character control separate from the native
        /// text runs, hyperlinks and footnote anchors. Older readers retain the
        /// visible symbol when ignoring the Office 2010 extension.
        func checkbox(_ checked: Bool, id: Int, rtl: Bool) -> String {
            let symbol = checked ? "☑" : "☐"
            let direction = rtl ? "<w:rtl/>" : ""
            return "<w:sdt><w:sdtPr><w:id w:val=\"\(id)\"/>" +
                "<w14:checkbox><w14:checked w14:val=\"\(checked ? "1" : "0")\"/>" +
                "<w14:checkedState w14:val=\"2611\" w14:font=\"Arial\"/>" +
                "<w14:uncheckedState w14:val=\"2610\" w14:font=\"Arial\"/>" +
                "</w14:checkbox></w:sdtPr><w:sdtContent><w:r>" +
                "<w:rPr><w:rFonts w:ascii=\"Arial\" w:hAnsi=\"Arial\" w:cs=\"Arial\"/>\(direction)</w:rPr>" +
                "<w:t>\(symbol)</w:t></w:r></w:sdtContent></w:sdt>"
        }

        func plainParagraph(_ text: String, style: String, rtl: Bool) throws -> String {
            "<w:p><w:pPr><w:pStyle w:val=\"\(style)\"/>\(rtl ? "<w:bidi/><w:jc w:val=\"right\"/>" : "")</w:pPr>\(try run(text, styles: []))</w:p>"
        }

        func run(_ text: String, styles: PinkhaAuthoringInlineStyle,
                 textColor: PinkhaAuthoringTextColor? = nil) throws -> String {
            var properties = ""
            if styles.contains(.code) { properties += "<w:rFonts w:ascii=\"Courier New\" w:hAnsi=\"Courier New\" w:cs=\"Courier New\"/>" }
            if styles.contains(.bold) { properties += "<w:b/><w:bCs/>" }
            if styles.contains(.italic) { properties += "<w:i/><w:iCs/>" }
            if styles.contains(.strikethrough) { properties += "<w:strike/>" }
            if let textColor { properties += "<w:color w:val=\"\(textColor.hexRGB)\"/>" }
            if styles.contains(.underline) { properties += "<w:u w:val=\"single\"/>" }
            if TorahAssociationDisplayFormatter.containsHebrew(text) {
                // OOXML 17.3.2.30 excludes strong LTR text from this run
                // override. Keep native boundaries and let Unicode bidi resolve
                // mixed text; retain the original complex-script formatting.
                if text.range(of: #"\p{Bidi_Class=L}"#, options: .regularExpression) == nil {
                    properties += "<w:rtl/>"
                }
                properties += "<w:lang w:bidi=\"he-IL\"/>"
            }
            let pieces = try text.components(separatedBy: "\n").map { line in
                try line.components(separatedBy: "\t").map { "<w:t xml:space=\"preserve\">\(try xml($0))</w:t>" }.joined(separator: "<w:tab/>")
            }.joined(separator: "<w:br/>")
            return "<w:r>\(properties.isEmpty ? "" : "<w:rPr>\(properties)</w:rPr>")\(pieces)</w:r>"
        }

        private func levels(numbered: Bool) -> String {
            (0...maximumListLevel).map { level in
                let format = numbered ? "decimal" : "bullet"
                let label = numbered ? "%\(level + 1)." : "•"
                return "<w:lvl w:ilvl=\"\(level)\"><w:start w:val=\"1\"/>" +
                    "<w:numFmt w:val=\"\(format)\"/><w:lvlText w:val=\"\(label)\"/>" +
                    "<w:pPr><w:ind w:left=\"\(360 + level * 400)\" w:hanging=\"240\"/></w:pPr></w:lvl>"
            }.joined()
        }

        var numberingXML: String {
            let type = maximumListLevel == 0 ? "" : "<w:multiLevelType w:val=\"multilevel\"/>"
            return declaration + "<w:numbering xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">" +
            "<w:abstractNum w:abstractNumId=\"0\">\(type)\(levels(numbered: false))</w:abstractNum>" +
            "<w:abstractNum w:abstractNumId=\"1\">\(type)\(levels(numbered: true))</w:abstractNum>" +
            "<w:num w:numId=\"1\"><w:abstractNumId w:val=\"0\"/></w:num>" + numberedStarts.enumerated().map { index, item in
                "<w:num w:numId=\"\(index + 2)\"><w:abstractNumId w:val=\"1\"/><w:lvlOverride w:ilvl=\"\(item.level)\"><w:startOverride w:val=\"\(item.start)\"/></w:lvlOverride></w:num>"
            }.joined() + "</w:numbering>"
        }
    }

    private static func xml(_ value: String) throws -> String {
        // XML 1.0 cannot represent every valid Swift string. Reject an export
        // that would otherwise silently delete native document or source data.
        var needsEscaping = false
        guard value.unicodeScalars.allSatisfy({
            switch $0.value {
            case 9, 10, 13, 34, 38, 39, 60, 62: needsEscaping = true
            default: break
            }
            return $0.value == 9 || $0.value == 10 || $0.value == 13 || (0x20...0xD7FF).contains($0.value) ||
                (0xE000...0xFFFD).contains($0.value) || (0x10000...0x10FFFF).contains($0.value)
        }) else { throw PinkhaDocumentExportError.invalidSnapshot }
        // Most native text needs no substitution. Return it only after the same
        // complete XML validity check; retain the literal substitutions below.
        guard needsEscaping else { return value }
        // Scan the original scalars once, including delimiters inside combining
        // sequences. Generated entity bytes are never scanned as source text.
        var escaped = ""
        escaped.reserveCapacity(value.utf8.count)
        for scalar in value.unicodeScalars {
            switch scalar.value {
            case 38: escaped += "&amp;"
            case 60: escaped += "&lt;"
            case 62: escaped += "&gt;"
            case 34: escaped += "&quot;"
            case 39: escaped += "&apos;"
            // References survive XML line-ending and attribute normalization.
            case 9: escaped += "&#9;"
            case 10: escaped += "&#10;"
            case 13: escaped += "&#13;"
            default: escaped.unicodeScalars.append(scalar)
            }
        }
        return escaped
    }

    private static var styles: String {
        declaration + """
        <w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
        <w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-US" w:bidi="he-IL"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
        <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
        <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:bCs/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>
        <w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360" w:right="360"/></w:pPr></w:style>
        <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:style>
        <w:style w:type="paragraph" w:styleId="FootnoteText"><w:name w:val="footnote text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>
        <w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style>
        """ + (1...6).map { level in
            let size = max(24, 34 - level * 2)
            return "<w:style w:type=\"paragraph\" w:styleId=\"Heading\(level)\"><w:name w:val=\"heading \(level)\"/><w:basedOn w:val=\"Normal\"/><w:pPr><w:keepNext/><w:outlineLvl w:val=\"\(level - 1)\"/></w:pPr><w:rPr><w:b/><w:bCs/><w:sz w:val=\"\(size)\"/><w:szCs w:val=\"\(size)\"/></w:rPr></w:style>"
        }.joined() + "</w:styles>"
    }
}
