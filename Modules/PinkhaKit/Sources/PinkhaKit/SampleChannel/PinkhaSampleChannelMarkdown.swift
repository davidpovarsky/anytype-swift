import Foundation

public extension PinkhaSampleChannel {
    /// Markdown for the Any engine. Our footnotes and study board exist only in Heart, so here the
    /// notes and questions become ordinary text at the end of the document instead of being lost.
    func markdown(for document: Document, link: (_ documentKey: String) throws -> String) throws -> String {
        var parts: [String] = []
        var notes: [String] = []
        var questions: [String] = []
        for block in document.blocks {
            if block.style == .table {
                parts.append(Self.table(block.rows ?? []))
                continue
            }
            let whole = block.text as NSString
            var line = ""
            var position = 0
            for phrase in try block.phrases(in: document.key) {
                line += Self.escape(whole.substring(with: NSRange(location: position,
                                                                  length: phrase.range.location - position)))
                let words = Self.escape(whole.substring(with: phrase.range))
                switch phrase.target {
                case .document(let key): line += "[\(words)](\(try link(key)))"
                case .note(let index):
                    notes.append((block.notes ?? [])[index].body)
                    line += "\(words) (הערה \(notes.count))"
                }
                position = NSMaxRange(phrase.range)
            }
            line += Self.escape(whole.substring(from: position))
            switch block.style {
            case .paragraph: parts.append(line)
            case .heading: parts.append("## " + line)
            case .quote:
                let label = try block.source.map { " (" + Self.escape(try source($0).label) + ")" } ?? ""
                parts.append("> " + line + label)
            case .bullet: parts.append("- " + line)
            case .checkbox: parts.append("- [ ] " + line)
            case .table: break
            }
            if let question = block.question {
                let answer = question.resolution.isEmpty ? "" : " תשובה: " + question.resolution
                questions.append(Self.escape(question.text + answer))
            }
        }
        if !document.board.isEmpty {
            parts.append("## מקורות")
            parts += try document.board.map { "- " + Self.escape(try source($0.source).label) }
        }
        if !questions.isEmpty { parts.append("## קושיות ותירוצים"); parts += questions.map { "- " + $0 } }
        if !notes.isEmpty {
            parts.append("## הערות")
            parts += notes.enumerated().map { "\($0 + 1). " + Self.escape($1) }
        }
        return parts.joined(separator: "\n\n") + "\n"
    }

    /// Any has no list that fills itself, so a list becomes links to the documents it shows.
    func markdown(for list: List, link: (_ documentKey: String) throws -> String) throws -> String {
        try documents.filter { $0.kind == list.kind }
            .map { "- [\(Self.escape($0.title))](\(try link($0.key)))" }.joined(separator: "\n\n") + "\n"
    }

    private static func table(_ rows: [[String]]) -> String {
        var lines = rows.map { "| " + $0.map(escape).joined(separator: " | ") + " |" }
        lines.insert("|" + String(repeating: " --- |", count: rows.first?.count ?? 0), at: min(1, lines.count))
        return lines.joined(separator: "\n")
    }

    private static func escape(_ text: String) -> String {
        text.reduce(into: "") { result, character in
            if "\\`*_[]<>#|".contains(character) { result.append("\\") }
            result.append(character)
        }
    }
}
