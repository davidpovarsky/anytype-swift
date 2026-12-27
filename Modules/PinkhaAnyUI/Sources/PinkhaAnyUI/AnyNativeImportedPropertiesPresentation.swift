#if canImport(SwiftUI)
import Foundation
import Observation
import SwiftUI
import PinkhaAnyEngine
import PinkhaAnyHost

/// Captured import values are independent of the destination's current fields.
/// nil means the field was absent in the captured source; .null is a value.
struct AnyNativeImportedPropertyValue: Identifiable, Equatable, Sendable {
    let role: AnyDestinationCanonicalPropertyBinding.DerivedRole
    let originalValue: AnyJSON?
    var id: String { role.rawValue }
}

struct AnyNativeImportedPropertiesSnapshot: Sendable {
    let sourceObjectID: String
    let values: [AnyNativeImportedPropertyValue]

    init(sourceObjectID: String, values: [AnyNativeImportedPropertyValue]) {
        self.sourceObjectID = sourceObjectID
        self.values = values
    }

    init(facts: AnyNativeImportedSourceFactsSnapshot, sourceObjectID: String) throws {
        guard Data(facts.entry.sourceObjectID.utf8) == Data(sourceObjectID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        self.sourceObjectID = sourceObjectID
        let roles: [AnyDestinationCanonicalPropertyBinding.DerivedRole] =
            [.author, .createdAt, .modifiedAt, .modifiedBy]
        values = roles.map { role in
            .init(role: role, originalValue: facts.original.historicalValues.first {
                $0.sourceRelationKey == role.sourceKey && $0.destinationPropertyID == role.rawValue
            }?.originalValue)
        }
    }
}

/// The existing imported mount supplies the only production reader. Each call
/// re-enters its original owner/withDocument and current native source-facts store.
struct AnyNativeImportedPropertiesSource: Sendable {
    let id: UUID
    let requireCurrent: @MainActor @Sendable () throws -> Void
    let read: @MainActor @Sendable () async throws -> AnyNativeImportedPropertiesSnapshot?
}

private struct AnyNativeImportedPropertiesSourceKey: EnvironmentKey {
    static let defaultValue: AnyNativeImportedPropertiesSource? = nil
}

extension EnvironmentValues {
    var anyNativeImportedPropertiesSource: AnyNativeImportedPropertiesSource? {
        get { self[AnyNativeImportedPropertiesSourceKey.self] }
        set { self[AnyNativeImportedPropertiesSourceKey.self] = newValue }
    }
}

/// Sheet-local publication ownership; it never caches admission or grants writes.
@MainActor @Observable
final class AnyNativeImportedPropertiesPresentation {
    private(set) var snapshot: AnyNativeImportedPropertiesSnapshot?
    private(set) var isLoading = false
    private(set) var failed = false
    @ObservationIgnored private var source: AnyNativeImportedPropertiesSource?
    @ObservationIgnored private var epoch = UUID()
    @ObservationIgnored private var requestID: UUID?
    @ObservationIgnored private var isActive = false
    @ObservationIgnored private var reads: [UUID: Task<AnyNativeImportedPropertiesSnapshot?, Error>] = [:]

    func activate(_ source: AnyNativeImportedPropertiesSource) {
        guard !isActive || self.source?.id != source.id else { return }
        deactivate()
        self.source = source
        isActive = true
    }

    func deactivate() {
        for read in reads.values { read.cancel() }
        isActive = false
        epoch = UUID()
        requestID = nil
        source = nil
        snapshot = nil
        isLoading = false
        failed = false
    }

    func load() async {
        guard isActive, let source, !Task.isCancelled else { return }
        let owner = epoch, request = UUID()
        requestID = request
        snapshot = nil
        failed = false
        isLoading = true
        defer {
            reads.removeValue(forKey: request)
            if owns(owner, request: request, sourceID: source.id) { isLoading = false }
        }
        do {
            try source.requireCurrent()
            let work = Task { try await source.read() }
            reads[request] = work
            let value = try await withTaskCancellationHandler {
                try await work.value
            } onCancel: {
                work.cancel()
            }
            try Task.checkCancellation()
            try source.requireCurrent()
            guard owns(owner, request: request, sourceID: source.id) else { return }
            snapshot = value
        } catch is CancellationError {
            // A cancelled read is neither an authoritative empty value nor an error.
        } catch {
            guard owns(owner, request: request, sourceID: source.id), !Task.isCancelled else { return }
            failed = true
        }
    }

    private func owns(_ owner: UUID, request: UUID, sourceID: UUID) -> Bool {
        isActive && epoch == owner && requestID == request && source?.id == sourceID
    }
}

enum AnyNativeImportedPropertyDisplay {
    static func title(_ role: AnyDestinationCanonicalPropertyBinding.DerivedRole, locale: Locale) -> String {
        switch role {
        case .author: text("Created by", locale: locale)
        case .createdAt: text("Created at", locale: locale)
        case .modifiedAt: text("Modified at", locale: locale)
        case .modifiedBy: text("Modified by", locale: locale)
        }
    }

    /// An imported author is a participant id of the old Space. Its name was not captured, so it cannot be shown.
    static func value(_ property: AnyNativeImportedPropertyValue, locale: Locale) -> String {
        let captured = property.originalValue.map { $0.array ?? [$0] } ?? []
        if [.author, .modifiedBy].contains(property.role),
           captured.contains(where: { $0.string?.isEmpty == false }) {
            return text("Name was not imported", locale: locale)
        }
        return value(property.originalValue, locale: locale)
    }

    static func value(_ value: AnyJSON?, locale: Locale) -> String {
        guard let value else { return text("Absent in original", locale: locale) }
        if case .null = value { return text("Empty value", locale: locale) }
        if let string = value.string {
            return string.isEmpty ? text("Empty text", locale: locale) : string
        }
        return (try? AnyNativePropertyValueCodec.text(value, kind: nil))
            ?? text("Value unavailable", locale: locale)
    }

    static func text(_ key: String.LocalizationValue, locale: Locale) -> String {
        String(localized: key, table: "PinkhaImportedProperties", bundle: .module, locale: locale)
    }
}
#endif
