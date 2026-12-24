#if canImport(SwiftUI)
import Foundation
import SwiftUI
import PinkhaAnyHost

/// Read-only presentation of a real source capture. A capture review is not
/// destination admission. The app owns capture/cancel/release and navigation.
public struct AnyHeartNativeSourceReviewView: View {
    private let review: AnyHeartNativeSourceCaptureReview
    private let spaceName: String
    private let objectNames: [Data: String]

    public init(review: AnyHeartNativeSourceCaptureReview, spaceName: String = "") {
        self.review = review; self.spaceName = spaceName
        objectNames = Dictionary(uniqueKeysWithValues: review.bundle.objects.map {
            (Data($0.sourceObjectID.utf8), $0.details["name"]?.string ?? "")
        })
    }

    public var body: some View {
        AnyNativePlainList {
            AnyNativeSectionHeader(AnyHostCopy.text("Source captured for review"))
                .accessibilityIdentifier("heart-source-review-status")
            AnyNativeNote(AnyHostCopy.text("Transfer pending. Source retained in the app. Destination unchanged."))
                .accessibilityIdentifier("heart-source-review-pending-migration")
            if !spaceName.isEmpty { AnyNativeValueRow(AnyHostCopy.text("Space"), value: spaceName) }

            AnyNativeSection(AnyHostCopy.text("Source verification")) {
                AnyNativeDisclosure(AnyHostCopy.text("Source and capture identity"),
                                    identifier: "heart-source-review-identity") {
                    identity(AnyHostCopy.text("Account"), review.descriptor.sourceAccountID, id: "account")
                    identity(AnyHostCopy.text("Space ID"), review.descriptor.sourceSpaceID, id: "space")
                    identity(AnyHostCopy.text("Capture ID"), review.descriptor.requestID, id: "capture-id")
                    identity(AnyHostCopy.text("Capture fingerprint"), review.descriptor.manifestSHA256, id: "fingerprint")
                    count(AnyHostCopy.text("Native trees"), review.descriptor.nativeTrees, id: "trees")
                    if let census = review.bundle.nativeStoreContext?.headCensus {
                        count(AnyHostCopy.text("Source records"),
                              census.sourceHeadIDs.count, id: "native-heads")
                    }
                }
            }

            AnyNativeSection(AnyHostCopy.text("Captured content")) {
                count(AnyHostCopy.text("Objects"), review.descriptor.capturedObjects, id: "objects")
                count(AnyHostCopy.text("Blocks"), review.bundle.objects.reduce(0) { $0 + $1.blocks.count }, id: "blocks")
                count(AnyHostCopy.text("Object types"), review.definitionPlan.catalog.types.count, id: "types")
                count(AnyNativeDocumentCopy.text("Properties"), review.definitionPlan.catalog.relations.count, id: "properties")
                count(AnyHostCopy.text("Choice options"), review.definitionPlan.catalog.options.count, id: "options")
                count(AnyNativeDocumentCopy.text("Attachments"), review.descriptor.capturedFiles, id: "files")
                AnyNativeNote(review.descriptor.currentFilePayloadCompleteness
                     ? AnyHostCopy.text("All file contents captured")
                     : AnyHostCopy.text("File contents incomplete. Capture again before transfer."))
                    .accessibilityIdentifier("heart-source-review-file-completeness")
            }

            sourceLimits
            pinkhaMappings
            definitions
            currentPages
            unmappedObjects
        }
        .anyNativeScreenTitle(AnyHostCopy.text("Review Heart space"))
        .accessibilityIdentifier("heart-source-review")
    }

    private var sourceLimits: some View {
        AnyNativeSection(AnyHostCopy.text("Source requirements")) {
            count(AnyHostCopy.text("Type and property mapping requirements"),
                  review.definitionPlan.issues.count, id: "definition-issues")
            count(AnyHostCopy.text("Pages with current content mapping"),
                  review.currentPagePlans.count, id: "page-plans")
            count(AnyHostCopy.text("Objects without a complete mapping"),
                  review.unmappedObjects.count, id: "unmapped")
            if !review.bundle.sourceGaps.isEmpty {
                count(AnyHostCopy.text("Capture gaps"), review.bundle.sourceGaps.count, id: "capture-gaps")
            }
            if !review.bundle.resolverUnmapped.isEmpty {
                count(AnyHostCopy.text("Source fields requiring mapping"),
                      review.bundle.resolverUnmapped.count, id: "resolver-gaps")
            }
            if !review.bundle.bundledDefinitionsUsed.isEmpty {
                AnyNativeDisclosure(AnyHostCopy.text("Built-in definitions requiring mapping")) {
                    ForEach(Array(review.bundle.bundledDefinitionsUsed.enumerated()), id: \.offset) { _, name in
                        AnyNativeNote(name)
                    }
                }
            }
            let collections = review.bundle.nativeStoreContext?.unmappedCollectionNames.count ??
                review.bundle.retainedOtherCollections.count
            if collections > 0 {
                count(AnyHostCopy.text("Additional source collections requiring mapping"),
                      collections, id: "collections")
            }
            if review.bundle.nativeStoreContext?.headCensus == nil {
                AnyNativeNote(AnyHostCopy.text("Source record count is unverified."))
                    .accessibilityIdentifier("heart-source-review-incomplete-census")
            }
            ForEach(Array(review.bundle.issues.enumerated()), id: \.offset) { index, issue in
                AnyNativeDisclosure(AnyHostCopy.text("Source detail requiring review"),
                                    identifier: "heart-source-review-source-issue-\(index)") {
                    AnyNativeNote(issue.code)
                    AnyNativeNote(issue.field)
                }
            }
        }
    }

    @ViewBuilder
    private var pinkhaMappings: some View {
        if let source = review.pinkhaSource {
            AnyNativeSection(AnyHostCopy.text("Document structure and sources")) {
                count(AnyHostCopy.text("Hierarchy items"), source.hierarchy.count, id: "pinkha-hierarchy")
                count(AnyHostCopy.text("Documents with a source field"),
                      source.canonicalDocuments.count, id: "pinkha-source-documents")
                count(AnyHostCopy.text("Source associations"),
                      source.canonicalDocuments.reduce(0) { $0 + $1.records.count }, id: "pinkha-associations")
                count(AnyHostCopy.text("Structure mapping requirements"),
                      source.issues.count, id: "pinkha-issues")
            }
        } else if let issue = review.pinkhaSourceIssue {
            AnyNativeSection(AnyHostCopy.text("Document structure requires review")) {
                AnyNativeNote(AnyHostCopy.text("Source definitions are incomplete or ambiguous. Source data was kept."))
                AnyNativeDisclosure(AnyHostCopy.text("Review details")) {
                    AnyNativeNote(issue)
                }
            }
            .accessibilityIdentifier("heart-source-review-pinkha-schema-issue")
        }
    }

    private var definitions: some View {
        AnyNativeSection(AnyHostCopy.text("Types and properties")) {
            AnyNativeDisclosure(AnyHostCopy.text("Captured object types")) {
                ForEach(Array(review.definitionPlan.types.enumerated()), id: \.offset) { _, binding in
                    AnyNativeValueRow(binding.definition.name, value: binding.definition.recommendedLayout == 0
                                      ? AnyHostCopy.text("Page layout")
                                      : AnyHostCopy.text("Layout still requires mapping"))
                }
            }
            ForEach(Array(review.definitionPlan.issues.enumerated()), id: \.offset) { index, issue in
                AnyNativeDisclosure(objectName(issue.sourceObjectID),
                                    subtitle: requirementLabel(field: issue.field),
                                    identifier: "heart-source-review-definition-issue-\(index)") {
                    identity(AnyHostCopy.text("Source object"), issue.sourceObjectID)
                    AnyNativeNote(issue.field)
                    AnyNativeNote(issue.reason)
                }
            }
        }
    }

    private var currentPages: some View {
        AnyNativeSection(AnyHostCopy.text("Draft page mappings")) {
            ForEach(Array(review.currentPagePlans.enumerated()), id: \.offset) { index, page in
                AnyNativeDisclosure(objectName(page.sourceObjectID),
                                    identifier: "heart-source-review-page-\(index)") {
                    identity(AnyHostCopy.text("Source object"), page.sourceObjectID)
                    count(AnyHostCopy.text("Present property values"), page.presentDetailKeys.count,
                          id: "page-\(index)-values")
                    ForEach(Array(page.sourceIssues.enumerated()), id: \.offset) { _, issue in
                        AnyNativeNote(issue)
                    }
                }
            }
        }
    }

    private var unmappedObjects: some View {
        AnyNativeSection(AnyHostCopy.text("Objects still requiring mapping")) {
            ForEach(Array(review.unmappedObjects.enumerated()), id: \.offset) { index, object in
                AnyNativeDisclosure(objectName(object.sourceObjectID),
                                    identifier: "heart-source-review-unmapped-\(index)") {
                    identity(AnyHostCopy.text("Source object"), object.sourceObjectID)
                    AnyNativeNote(object.reason)
                }
            }
        }
    }

    private func objectName(_ id: String) -> String {
        let name = objectNames[Data(id.utf8)] ?? ""
        return name.isEmpty ? AnyHostCopy.text("Unnamed object") : name
    }

    private func requirementLabel(field: String) -> String {
        if field.contains("Layout") || field.contains("recommend") {
            return AnyHostCopy.text("Layout and property presentation")
        }
        if field == "relationDefaultValue" {
            return AnyHostCopy.text("Default-value behavior")
        }
        if field == "relationReadonlyValue" || field == "isReadonly" {
            return AnyHostCopy.text("Derived or read-only values")
        }
        if field == "isArchived" { return AnyHostCopy.text("Archive state") }
        return AnyHostCopy.text("Definition mapping")
    }

    private func count(_ label: String, _ value: Int, id: String) -> some View {
        AnyNativeValueRow(label, value: value.formatted())
            .accessibilityElement(children: .combine)
            .accessibilityIdentifier("heart-source-review-" + id)
            .accessibilityValue(String(value))
    }

    @ViewBuilder
    private func identity(_ label: String, _ value: String, id: String? = nil) -> some View {
        let row = AnyNativeStackedRow(label, value: value)
        if let id {
            row.accessibilityElement(children: .combine)
                .accessibilityLabel(Text(label))
                .accessibilityValue(Text(value))
                .accessibilityIdentifier("heart-source-review-" + id)
        } else {
            row
        }
    }
}
#endif

