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
        List {
            Section {
                Label(AnyHostCopy.text("Source captured for review"), systemImage: "doc.text.magnifyingglass")
                    .font(.headline)
                    .accessibilityIdentifier("heart-source-review-status")
                Text(AnyHostCopy.text("Transfer pending. Source retained in the app. Destination unchanged."))
                .font(.callout).foregroundStyle(.secondary)
                .accessibilityIdentifier("heart-source-review-pending-migration")
                if !spaceName.isEmpty { LabeledContent(AnyHostCopy.text("Space"), value: spaceName) }
            }

            Section(AnyHostCopy.text("Source verification")) {
                DisclosureGroup {
                    identity(AnyHostCopy.text("Account"), review.descriptor.sourceAccountID, id: "account")
                    identity(AnyHostCopy.text("Space ID"), review.descriptor.sourceSpaceID, id: "space")
                    identity(AnyHostCopy.text("Capture ID"), review.descriptor.requestID, id: "capture-id")
                    identity(AnyHostCopy.text("Capture fingerprint"), review.descriptor.manifestSHA256, id: "fingerprint")
                    count(AnyHostCopy.text("Native trees"), review.descriptor.nativeTrees, id: "trees")
                    if let census = review.bundle.nativeStoreContext?.headCensus {
                        count(AnyHostCopy.text("Source records"),
                              census.sourceHeadIDs.count, id: "native-heads")
                    }
                } label: {
                    Text(AnyHostCopy.text("Source and capture identity"))
                        .accessibilityIdentifier("heart-source-review-identity")
                }
            }

            Section(AnyHostCopy.text("Captured content")) {
                count(AnyHostCopy.text("Objects"), review.descriptor.capturedObjects, id: "objects")
                count(AnyHostCopy.text("Blocks"), review.bundle.objects.reduce(0) { $0 + $1.blocks.count }, id: "blocks")
                count(AnyHostCopy.text("Object types"), review.definitionPlan.catalog.types.count, id: "types")
                count(AnyNativeDocumentCopy.text("Properties"), review.definitionPlan.catalog.relations.count, id: "properties")
                count(AnyHostCopy.text("Choice options"), review.definitionPlan.catalog.options.count, id: "options")
                count(AnyNativeDocumentCopy.text("Attachments"), review.descriptor.capturedFiles, id: "files")
                Text(review.descriptor.currentFilePayloadCompleteness
                     ? AnyHostCopy.text("All file contents captured")
                     : AnyHostCopy.text("File contents incomplete. Capture again before transfer."))
                    .font(.footnote).foregroundStyle(.secondary)
                    .accessibilityIdentifier("heart-source-review-file-completeness")
            }

            sourceLimits
            pinkhaMappings
            definitions
            currentPages
            unmappedObjects
        }
        .navigationTitle(AnyHostCopy.text("Review Heart space"))
        .accessibilityIdentifier("heart-source-review")
    }

    private var sourceLimits: some View {
        Section(AnyHostCopy.text("Source requirements")) {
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
                DisclosureGroup(AnyHostCopy.text("Built-in definitions requiring mapping")) {
                    ForEach(Array(review.bundle.bundledDefinitionsUsed.enumerated()), id: \.offset) { _, name in
                        Text(name).font(.footnote).textSelection(.enabled)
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
                Text(AnyHostCopy.text("Source record count is unverified."))
                    .font(.footnote).foregroundStyle(.secondary)
                    .accessibilityIdentifier("heart-source-review-incomplete-census")
            }
            ForEach(Array(review.bundle.issues.enumerated()), id: \.offset) { index, issue in
                DisclosureGroup(AnyHostCopy.text("Source detail requiring review")) {
                    Text(issue.code).font(.footnote).textSelection(.enabled)
                    Text(issue.field).font(.footnote).textSelection(.enabled)
                }
                .accessibilityIdentifier("heart-source-review-source-issue-\(index)")
            }
        }
    }

    @ViewBuilder
    private var pinkhaMappings: some View {
        if let source = review.pinkhaSource {
            Section(AnyHostCopy.text("Pinkha structure and sources")) {
                count(AnyHostCopy.text("Hierarchy items"), source.hierarchy.count, id: "pinkha-hierarchy")
                count(AnyHostCopy.text("Documents with a source field"),
                      source.canonicalDocuments.count, id: "pinkha-source-documents")
                count(AnyHostCopy.text("Source associations"),
                      source.canonicalDocuments.reduce(0) { $0 + $1.records.count }, id: "pinkha-associations")
                count(AnyHostCopy.text("Structure mapping requirements"),
                      source.issues.count, id: "pinkha-issues")
            }
        } else if let issue = review.pinkhaSourceIssue {
            Section(AnyHostCopy.text("Pinkha structure requires review")) {
                Text(AnyHostCopy.text("Source definitions are incomplete or ambiguous. Source data was kept.")).font(.callout)
                DisclosureGroup(AnyHostCopy.text("Review details")) {
                    Text(issue).font(.footnote).textSelection(.enabled)
                }
            }
            .accessibilityIdentifier("heart-source-review-pinkha-schema-issue")
        }
    }

    private var definitions: some View {
        Section(AnyHostCopy.text("Types and properties")) {
            DisclosureGroup(AnyHostCopy.text("Captured object types")) {
                ForEach(Array(review.definitionPlan.types.enumerated()), id: \.offset) { _, binding in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(binding.definition.name)
                        Text(binding.definition.recommendedLayout == 0
                             ? AnyHostCopy.text("Page layout")
                             : AnyHostCopy.text("Layout still requires mapping"))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
            ForEach(Array(review.definitionPlan.issues.enumerated()), id: \.offset) { index, issue in
                DisclosureGroup {
                    identity(AnyHostCopy.text("Source object"), issue.sourceObjectID)
                    Text(issue.field).font(.footnote).textSelection(.enabled)
                    Text(issue.reason).font(.footnote).textSelection(.enabled)
                } label: {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(objectName(issue.sourceObjectID))
                        Text(requirementLabel(field: issue.field)).font(.caption).foregroundStyle(.secondary)
                    }
                }
                .accessibilityIdentifier("heart-source-review-definition-issue-\(index)")
            }
        }
    }

    private var currentPages: some View {
        Section(AnyHostCopy.text("Draft page mappings")) {
            ForEach(Array(review.currentPagePlans.enumerated()), id: \.offset) { index, page in
                DisclosureGroup(objectName(page.sourceObjectID)) {
                    identity(AnyHostCopy.text("Source object"), page.sourceObjectID)
                    count(AnyHostCopy.text("Present property values"), page.presentDetailKeys.count,
                          id: "page-\(index)-values")
                    ForEach(Array(page.sourceIssues.enumerated()), id: \.offset) { _, issue in
                        Text(issue).font(.footnote).textSelection(.enabled)
                    }
                }
                .accessibilityIdentifier("heart-source-review-page-\(index)")
            }
        }
    }

    private var unmappedObjects: some View {
        Section(AnyHostCopy.text("Objects still requiring mapping")) {
            ForEach(Array(review.unmappedObjects.enumerated()), id: \.offset) { index, object in
                DisclosureGroup(objectName(object.sourceObjectID)) {
                    identity(AnyHostCopy.text("Source object"), object.sourceObjectID)
                    Text(object.reason).font(.footnote).textSelection(.enabled)
                }
                .accessibilityIdentifier("heart-source-review-unmapped-\(index)")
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
        LabeledContent(label, value: value.formatted())
            .accessibilityElement(children: .combine)
            .accessibilityIdentifier("heart-source-review-" + id)
            .accessibilityValue(String(value))
    }

    @ViewBuilder
    private func identity(_ label: String, _ value: String, id: String? = nil) -> some View {
        let row = VStack(alignment: .leading, spacing: 4) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.footnote.monospaced()).textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
        }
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

