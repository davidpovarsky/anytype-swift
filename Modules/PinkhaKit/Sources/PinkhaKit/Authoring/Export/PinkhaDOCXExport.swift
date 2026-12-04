import Foundation

/// The one DOCX projection of native Pinkha blocks. Packaging uses the app's
/// existing ZIPFoundation dependency; this type does not implement a ZIP codec.
public enum PinkhaDOCXExport {
    public static func parts(for snapshot: PinkhaDocumentExportSnapshot) throws -> [String: Data] {
        let snapshot = try snapshot.validated()
        let containsCheckboxes = snapshot.blocks.contains {
            if case .checkbox = $0.style { return true }
            return false
        }
        let namespaces = Self.namespaces + (containsCheckboxes ? checkboxNamespaces : "")

        let footnotes = try PinkhaFootnoteProjection(snapshot: snapshot)
        guard footnotes.issues.isEmpty else { throw PinkhaDocumentExportError.unresolvedFootnotes }
        let blocks = snapshot.blocks.filter { !footnotes.bodyBlockIDs.contains($0.id) }
        guard !blocks.isEmpty || !snapshot.title.isEmpty else { throw PinkhaDocumentExportError.emptyDocument }
        var writer = Writer(snapshot: snapshot, footnotes: footnotes)
        var body = ""
        if !snapshot.title.isEmpty && !blocks.contains(where: { $0.style == .title }) {
            body += try writer.plainParagraph(snapshot.title, style: "Title", rtl: TorahAssociationDisplayFormatter.prefersHebrew(snapshot.locale))
        }
        for block in blocks {
            try Task.checkCancellation()
            body += try writer.paragraph(block)
        }
        let section = "<w:sectPr><w:pgSz w:w=\"11906\" w:h=\"16838\"/><w:pgMar w:top=\"1134\" w:right=\"1134\" w:bottom=\"1134\" w:left=\"1134\" w:header=\"567\" w:footer=\"567\"/><w:footnotePr><w:numFmt w:val=\"decimal\"/><w:numRestart w:val=\"continuous\"/></w:footnotePr></w:sectPr>"
        let document = declaration + "<w:document \(namespaces)><w:body>\(body)\(section)</w:body></w:document>"
        var notes = "<w:footnote w:type=\"separator\" w:id=\"-1\"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>"
        notes += "<w:footnote w:type=\"continuationSeparator\" w:id=\"0\"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>"
        for entry in footnotes.entries {
            try Task.checkCancellation()
            var paragraphs = ""
            for (index, block) in entry.bodyBlocks.enumerated() {
                paragraphs += try writer.paragraph(block, isFootnote: true, noteMarker: index == 0)
            }
            notes += "<w:footnote w:id=\"\(entry.number)\">\(paragraphs)</w:footnote>"
        }
        let footnotesXML = declaration + "<w:footnotes \(namespaces)>\(notes)</w:footnotes>"
        let rels = declaration + "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
        let relationships = try writer.links.map { url, id in
            "<Relationship Id=\"\(id)\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink\" Target=\"\(try xml(url))\" TargetMode=\"External\"/>"
        }.sorted().joined()
        let contentTypes = declaration + """
        <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Default Extension="xml" ContentType="application/xml"/>
        <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
        <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
        <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
        <Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>
        </Types>
        """
        let documentRelationships = rels + """
        <Relationship Id="styles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
        <Relationship Id="settings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
        <Relationship Id="numbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
        <Relationship Id="footnotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/>
        <Relationship Id="provenance" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" Target="../customXml/item1.xml"/>
        """ + relationships + "</Relationships>"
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
            return "<block id=\"\(try xml(block.id))\">\(sources)</block>"
        }.joined()
        let provenance = declaration + "<pinkhaExport xmlns=\"urn:pinkha:export:1\" spaceID=\"\(try xml(snapshot.spaceID))\" objectID=\"\(try xml(snapshot.objectID))\">\(provenanceBlocks)</pinkhaExport>"
        return [
            "[Content_Types].xml": Data(contentTypes.utf8),
            "_rels/.rels": Data(rootRelationships.utf8),
            "word/document.xml": Data(document.utf8),
            "word/_rels/document.xml.rels": Data(documentRelationships.utf8),
            "word/footnotes.xml": Data(footnotesXML.utf8),
            "word/_rels/footnotes.xml.rels": Data((rels + relationships + "</Relationships>").utf8),
            "word/styles.xml": Data(styles.utf8),
            "word/settings.xml": Data((declaration + "<w:settings xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:compat/><w:themeFontLang w:val=\"en-US\" w:bidi=\"he-IL\"/></w:settings>").utf8),
            "word/numbering.xml": Data(writer.numberingXML.utf8),
            "customXml/item1.xml": Data(provenance.utf8)
        ]
    }

    private static let declaration = "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
    private static let namespaces = "xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\" xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\""

    private static let checkboxNamespaces = " xmlns:w14=\"http://schemas.microsoft.com/office/word/2010/wordml\" xmlns:mc=\"http://schemas.openxmlformats.org/markup-compatibility/2006\" mc:Ignorable=\"w14\""

    private struct Writer {
        let snapshot: PinkhaDocumentExportSnapshot
        let footnotes: PinkhaFootnoteProjection
        var links: [String: String] = [:]
        var numberedStarts: [Int] = []
        var checkboxCount = 0
        var numberedSequence: (number: Int, id: Int)? = nil

        mutating func paragraph(_ block: PinkhaAuthoringBlock, isFootnote: Bool = false, noteMarker: Bool = false) throws -> String {
            let rtl = block.direction.isRightToLeft(locale: snapshot.locale)
            var properties = ""
            var nextNumberedSequence: (number: Int, id: Int)? = nil
            switch block.style {
            case .paragraph, .checkbox: break
            case .title: properties += "<w:pStyle w:val=\"Title\"/><w:keepNext/>"
            case .heading(let level):
                guard (1...6).contains(level) else { throw PinkhaDocumentExportError.invalidSnapshot }
                properties += "<w:pStyle w:val=\"Heading\(level)\"/><w:keepNext/><w:outlineLvl w:val=\"\(level - 1)\"/>"
            case .quote: properties += "<w:pStyle w:val=\"Quote\"/>"
            case .code: properties += "<w:pStyle w:val=\"Code\"/>"
            case .bullet: properties += "<w:numPr><w:ilvl w:val=\"0\"/><w:numId w:val=\"1\"/></w:numPr>"
            case .numbered(let start):
                guard start > 0 else { throw PinkhaDocumentExportError.invalidSnapshot }
                // Native ordinals describe the current items, not new lists.
                // Only adjacent consecutive items share an editable instance;
                // each real footnote starts its own independent sequence.
                let id: Int
                if !noteMarker, let previous = numberedSequence,
                   previous.number < Int.max, start == previous.number + 1 {
                    id = previous.id
                } else {
                    numberedStarts.append(start)
                    id = numberedStarts.count + 1
                }
                nextNumberedSequence = (start, id)
                properties += "<w:numPr><w:ilvl w:val=\"0\"/><w:numId w:val=\"\(id)\"/></w:numPr>"
            case .divider: properties += "<w:pBdr><w:bottom w:val=\"single\" w:sz=\"4\" w:space=\"6\" w:color=\"808080\"/></w:pBdr>"
            }
            numberedSequence = nextNumberedSequence
            if isFootnote && !properties.contains("<w:pStyle") { properties = "<w:pStyle w:val=\"FootnoteText\"/>" + properties }
            let alignment: String
            switch block.alignment {
            case .automatic: alignment = rtl ? "right" : "left"
            case .left: alignment = "left"
            case .right: alignment = "right"
            case .center: alignment = "center"
            case .justified: alignment = "both"
            }
            if rtl { properties += "<w:bidi/>" }
            properties += "<w:jc w:val=\"\(alignment)\"/>"
            var content = noteMarker ? "<w:r><w:rPr><w:rStyle w:val=\"FootnoteReference\"/></w:rPr><w:footnoteRef/></w:r><w:r><w:t xml:space=\"preserve\"> </w:t></w:r>" : ""
            if case .checkbox(let checked) = block.style {
                checkboxCount += 1
                content += checkbox(checked, id: checkboxCount, rtl: rtl)
                content += try run(" ", styles: [])
            }

            let references = isFootnote ? [] : footnotes.entries.filter { $0.referenceBlockID == block.id }
            var boundaries = Set([0, block.text.text.utf16.count])
            for span in block.inlineStyles { boundaries.insert(span.range.location); boundaries.insert(NSMaxRange(span.range)) }
            for reference in references { boundaries.insert(reference.referenceUTF16Offset) }
            let offsets = boundaries.sorted()
            for (start, end) in zip(offsets, offsets.dropFirst()) {
                let range = NSRange(location: start, length: end - start)
                let text = (block.text.text as NSString).substring(with: range)
                let spans = block.inlineStyles.filter { NSIntersectionRange($0.range, range).length == range.length }
                let styles = spans.reduce(into: PinkhaAuthoringInlineStyle()) { $0.formUnion($1.styles) }
                var rendered = try run(text, styles: styles)
                let activeLinks = Set(spans.compactMap(\.link).filter { !PinkhaSemanticTextAnchor.isReservedMarkerURL($0) })
                guard activeLinks.count <= 1 else { throw PinkhaDocumentExportError.invalidSnapshot }
                if let url = activeLinks.first {
                    let id = links[url.absoluteString] ?? "link\(links.count + 1)"
                    links[url.absoluteString] = id
                    rendered = "<w:hyperlink r:id=\"\(id)\">\(rendered)</w:hyperlink>"
                }
                content += rendered
                for note in references where note.referenceUTF16Offset == end {
                    content += "<w:r><w:rPr><w:rStyle w:val=\"FootnoteReference\"/></w:rPr><w:footnoteReference w:id=\"\(note.number)\"/></w:r>"
                }
            }
            if !block.citations.isEmpty {
                content += try run(" (" + block.citations.map { TorahAssociationDisplayFormatter.label(for: $0, locale: snapshot.locale, style: snapshot.citationStyle) }.joined(separator: "; ") + ")", styles: [.italic])
            }
            return "<w:p><w:pPr>\(properties)</w:pPr>\(content)</w:p>"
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

        func run(_ text: String, styles: PinkhaAuthoringInlineStyle) throws -> String {
            var properties = ""
            if styles.contains(.bold) { properties += "<w:b/><w:bCs/>" }
            if styles.contains(.italic) { properties += "<w:i/><w:iCs/>" }
            if styles.contains(.underline) { properties += "<w:u w:val=\"single\"/>" }
            if styles.contains(.strikethrough) { properties += "<w:strike/>" }
            if styles.contains(.code) { properties += "<w:rFonts w:ascii=\"Courier New\" w:hAnsi=\"Courier New\" w:cs=\"Courier New\"/>" }
            if TorahAssociationDisplayFormatter.containsHebrew(text) { properties += "<w:rtl/><w:lang w:bidi=\"he-IL\"/>" }
            let pieces = try text.components(separatedBy: "\n").map { line in
                try line.components(separatedBy: "\t").map { "<w:t xml:space=\"preserve\">\(try xml($0))</w:t>" }.joined(separator: "<w:tab/>")
            }.joined(separator: "<w:br/>")
            return "<w:r>\(properties.isEmpty ? "" : "<w:rPr>\(properties)</w:rPr>")\(pieces)</w:r>"
        }

        var numberingXML: String {
            declaration + "<w:numbering xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">" +
            "<w:abstractNum w:abstractNumId=\"0\"><w:lvl w:ilvl=\"0\"><w:start w:val=\"1\"/><w:numFmt w:val=\"bullet\"/><w:lvlText w:val=\"•\"/><w:pPr><w:ind w:left=\"360\" w:hanging=\"240\"/></w:pPr></w:lvl></w:abstractNum>" +
            "<w:abstractNum w:abstractNumId=\"1\"><w:lvl w:ilvl=\"0\"><w:start w:val=\"1\"/><w:numFmt w:val=\"decimal\"/><w:lvlText w:val=\"%1.\"/><w:pPr><w:ind w:left=\"360\" w:hanging=\"240\"/></w:pPr></w:lvl></w:abstractNum>" +
            "<w:num w:numId=\"1\"><w:abstractNumId w:val=\"0\"/></w:num>" + numberedStarts.enumerated().map { index, start in
                "<w:num w:numId=\"\(index + 2)\"><w:abstractNumId w:val=\"1\"/><w:lvlOverride w:ilvl=\"0\"><w:startOverride w:val=\"\(start)\"/></w:lvlOverride></w:num>"
            }.joined() + "</w:numbering>"
        }
    }

    private static func xml(_ value: String) throws -> String {
        // XML 1.0 cannot represent every valid Swift string. Reject an export
        // that would otherwise silently delete native document or source data.
        guard value.unicodeScalars.allSatisfy({
            $0.value == 9 || $0.value == 10 || $0.value == 13 || (0x20...0xD7FF).contains($0.value) ||
            (0xE000...0xFFFD).contains($0.value) || (0x10000...0x10FFFF).contains($0.value)
        }) else { throw PinkhaDocumentExportError.invalidSnapshot }
        return value.replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
            .replacingOccurrences(of: "\"", with: "&quot;")
            .replacingOccurrences(of: "'", with: "&apos;")
            // References survive XML line-ending and attribute normalization.
            .replacingOccurrences(of: "\t", with: "&#9;")
            .replacingOccurrences(of: "\n", with: "&#10;")
            .replacingOccurrences(of: "\r", with: "&#13;")
    }

    private static var styles: String {
        declaration + """
        <w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
        <w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-US" w:bidi="he-IL"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
        <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
        <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:bCs/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>
        <w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360" w:right="360"/></w:pPr><w:rPr><w:i/><w:iCs/></w:rPr></w:style>
        <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:style>
        <w:style w:type="paragraph" w:styleId="FootnoteText"><w:name w:val="footnote text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>
        <w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style>
        """ + (1...6).map { level in
            let size = max(24, 34 - level * 2)
            return "<w:style w:type=\"paragraph\" w:styleId=\"Heading\(level)\"><w:name w:val=\"heading \(level)\"/><w:basedOn w:val=\"Normal\"/><w:pPr><w:keepNext/><w:outlineLvl w:val=\"\(level - 1)\"/></w:pPr><w:rPr><w:b/><w:bCs/><w:sz w:val=\"\(size)\"/><w:szCs w:val=\"\(size)\"/></w:rPr></w:style>"
        }.joined() + "</w:styles>"
    }
}
