import Foundation

public struct PinkhaSpaceOpenQuestion: Sendable, Equatable {
    public let question: PinkhaOpenQuestion
    public let documentTitle: String

    public init(question: PinkhaOpenQuestion, documentTitle: String) {
        self.question = question
        self.documentTitle = documentTitle
    }
}

public struct PinkhaDocumentStudySummary: Sendable, Equatable {
    public let openQuestionCount: Int
    public let sourceCount: Int

    public init(openQuestionCount: Int, sourceCount: Int) {
        self.openQuestionCount = openQuestionCount
        self.sourceCount = sourceCount
    }
}

public struct PinkhaSpaceStudySnapshot: Sendable, Equatable {
    public let spaceID: String
    public let questions: [PinkhaSpaceOpenQuestion]
    public let summaries: [String: PinkhaDocumentStudySummary]
    public let isComplete: Bool
    public let failedDocumentCount: Int

    public init(spaceID: String, questions: [PinkhaSpaceOpenQuestion],
                summaries: [String: PinkhaDocumentStudySummary], isComplete: Bool, failedDocumentCount: Int) {
        self.spaceID = spaceID
        self.questions = questions
        self.summaries = summaries
        self.isComplete = isComplete
        self.failedDocumentCount = failedDocumentCount
    }
}

public struct PinkhaStudyDocument: Sendable {
    public let objectID: String
    public let title: String
    public let lastModifiedDate: Date?

    public init(objectID: String, title: String, lastModifiedDate: Date?) {
        self.objectID = objectID
        self.title = title
        self.lastModifiedDate = lastModifiedDate
    }
}

public enum PinkhaStudyReadError: Error {
    case removed
}

public struct PinkhaStudyRead: Sendable {
    let questions: [PinkhaOpenQuestion]
    let sourceCount: Int?

    public init(questions: [PinkhaOpenQuestion], sourceCount: Int?) {
        self.questions = questions.filter { $0.state == .open }
        self.sourceCount = sourceCount
    }

    @MainActor
    public static func read(spaceID: String, objectID: String, store: any PinkhaResearchBatchMetadataStore,
                            associations: any TorahAssociationRepository) async throws -> Self {
        let repository = try PinkhaResearchRepository(spaceID: spaceID, objectID: objectID,
                                                       store: store, associations: associations)
        let questions: [PinkhaOpenQuestion]
        do {
            questions = try await repository.questions()
        } catch is CancellationError {
            throw CancellationError()
        } catch {
            throw PinkhaResearchError.malformedMetadata
        }
        try Task.checkCancellation()
        do {
            let basket = try await store.read(blockID: objectID, key: PinkhaResearchRepository.basketKey)
            let count = basket == nil ? 0 : try await repository.sources().count
            return Self(questions: questions, sourceCount: count)
        } catch is CancellationError {
            throw CancellationError()
        } catch {
            return Self(questions: questions, sourceCount: nil)
        }
    }
}
