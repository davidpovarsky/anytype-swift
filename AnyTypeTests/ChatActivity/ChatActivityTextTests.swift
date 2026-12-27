import Foundation
import Testing
@testable import Anytype

@Suite
struct ChatActivityTextTests {

    // Format substitutions independently so Foundation includes the locale's bidi isolates.
    private func label(_ english: String, _ hebrew: String, _ arguments: String...) -> String {
        guard Locale.current.language.languageCode == .hebrew else { return english }
        return String(format: hebrew, locale: Locale.current, arguments: arguments)
    }

    private var agent: String { ListFormatter.localizedString(byJoining: ["Agent"]) }

    private func summary(
        toolCalls: Int,
        items: Int? = nil,
        running: Int = 0,
        failed: Int = 0,
        text: String? = nil,
        state: ActivityRunState = .running
    ) -> ActivityRunSummary {
        ActivityRunSummary(
            publishers: ["agent"],
            toolCallCount: toolCalls,
            itemCount: items ?? toolCalls,
            runningCount: running,
            failedCount: failed,
            latestText: text,
            state: state
        )
    }

    @Test func typingLabels() {
        #expect(ChatActivityText.typing(names: ["Anna"]) == label("Anna is typing", "%@ בהקלדה", "Anna"))
        #expect(ChatActivityText.typing(names: ["Anna", "Ben"]) == label("Anna and Ben are typing", "%@ וגם %@ בהקלדה", "Anna", "Ben"))
        #expect(ChatActivityText.typing(names: ["Anna", "Ben", "Cy", "Di"]) == label("Anna and 3 others are typing", "%@ וגם %@ בהקלדה", "Anna", "3 נוספים"))
    }

    @Test func runLine() {
        let line = ChatActivityText.runLine(
            names: ["Agent"],
            summary: summary(toolCalls: 3, running: 1, failed: 1, text: "Reading the timetable")
        )
        #expect(line == label("Agent · 3 tool calls · 1 running · 1 failed · Reading the timetable", "\(agent) · הפעלות כלים: 3 · בביצוע: 1 · נכשלו: 1 · Reading the timetable"))
    }

    @Test func runLineCountsActivitiesWhenMixed() {
        let line = ChatActivityText.runLine(names: ["Agent"], summary: summary(toolCalls: 3, items: 4))
        #expect(line == label("Agent · 4 activities", "\(agent) · פעילויות: 4"))
    }

    @Test func missingTextReadsTyping() {
        #expect(ChatActivityText.statusLine(name: "Agent", text: nil) == label("Agent · Typing", "Agent · בהקלדה"))
        #expect(ChatActivityText.statusLine(name: "Agent", text: "Searching docs") == "Agent · Searching docs")
    }

    @Test func callStatusLabels() {
        #expect(ChatActivityText.status(lifecycle: .inProgress, isFresh: true) == label("Running", "בביצוע"))
        #expect(ChatActivityText.status(lifecycle: .inProgress, isFresh: false) == label("No recent updates", "אין עדכונים אחרונים"))
        #expect(ChatActivityText.status(lifecycle: .complete, isFresh: false) == label("Completed", "הושלמה"))
        #expect(ChatActivityText.status(lifecycle: .error, isFresh: true) == label("Failed", "נכשלה"))
        #expect(ChatActivityText.status(lifecycle: nil, isFresh: true) == nil)
    }

    @Test func announcesFinishAndFailureOnly() {
        #expect(ChatActivityText.announcement(names: ["Agent"], state: .completed, previous: .running) == label("Agent finished", "הפעילות של %@ הסתיימה", agent))
        #expect(ChatActivityText.announcement(names: ["Agent"], state: .failed, previous: .running) == label("Agent: a tool call failed", "%@: הפעלת כלי נכשלה", agent))
        #expect(ChatActivityText.announcement(names: ["Agent"], state: .stale, previous: .running) == nil)
    }

    @Test func accessibilityLabelSpeaksTheGlyph() {
        let completed = ChatActivityText.runAccessibilityLabel(names: ["Agent"], summary: summary(toolCalls: 2, state: .completed))
        #expect(completed == label("Agent, 2 tool calls, Completed", "\(agent), הפעלות כלים: 2, הושלמה"))
        let stale = ChatActivityText.runAccessibilityLabel(names: ["Agent"], summary: summary(toolCalls: 1, running: 1, state: .stale))
        #expect(stale == label("Agent, 1 tool call, 1 running, No recent updates", "\(agent), הפעלות כלים: 1, בביצוע: 1, אין עדכונים אחרונים"))
    }
}
