import Foundation
import Services

extension ObjectTypeSearchViewModel {
    enum SectionType {
        case pins
        case lists
        case objects
        case library
        
        var name: String {
            switch self {
            case .pins:
                Loc.pinned
            case .lists:
                Loc.lists
            case .objects:
                Loc.objects
            case .library:
                Loc.anytypeLibrary
            }
        }
    }
    
    struct ObjectTypeData {
        let type: ObjectType
        let isDefault: Bool
    }
    
    struct SectionData: Identifiable {
        let section: SectionType
        let types: [ObjectTypeData]
        // Captured by each rendered row; an old row cannot borrow the new
        // request's identity by reading a mutable ID at the time of its tap.
        let requestID: UUID
        
        var id: SectionType {
            section
        }
    }

    struct CreationPresentation: Identifiable {
        let id = UUID()
        let ownerID: UUID
        let data: CreateObjectTypeData
    }

    enum ManagementAction: Equatable {
        case pin
        case unpin
        case setDefault
        case delete

        var title: String {
            switch self {
            case .pin: Loc.pinOnTop
            case .unpin: Loc.unpin
            case .setDefault: Loc.setAsDefault
            case .delete: Loc.delete
            }
        }
    }

    struct ManagementSnapshot {
        let type: ObjectType
        let section: SectionType
        let requestID: UUID
        let isDefault: Bool
    }

    struct DeletionConfirmation: Identifiable {
        let id = UUID()
        let snapshot: ManagementSnapshot
    }

    struct ManagementFailure {
        let snapshot: ManagementSnapshot
        let action: ManagementAction
        let message: String
        let deletionOutcomeIsUncertain: Bool
    }


    /// Private presentation identity for focus/scroll only. Object IDs and the
    /// original default-type indication retain their existing meanings.
    struct KeyboardRowID: Hashable {
        let requestID: UUID
        let sectionIndex: Int
        let typeIDUTF8: [UInt8]
        let spaceIDUTF8: [UInt8]

        init(type: ObjectType, section: SectionType, requestID: UUID) {
            self.requestID = requestID
            switch section {
            case .pins: sectionIndex = 0
            case .lists: sectionIndex = 1
            case .objects: sectionIndex = 2
            case .library: sectionIndex = 3
            }
            typeIDUTF8 = Array(type.id.utf8)
            spaceIDUTF8 = Array(type.spaceId.utf8)
        }
    }

    struct KeyboardRow {
        let type: ObjectType
        let section: SectionType
        let requestID: UUID

        var id: KeyboardRowID {
            KeyboardRowID(type: type, section: section, requestID: requestID)
        }
    }

    /// Constructed from the SAME SectionData array that the View renders.
    /// It never substitutes the VM's later mutable rows for an old callback.
    struct KeyboardSnapshot {
        let presentationID: UUID
        let requestID: UUID
        let queryUTF8: [UInt8]
        let ownerSpaceUTF8: [UInt8]
        let sections: [SectionData]
        let rows: [KeyboardRow]

        init(presentationID: UUID, requestID: UUID, query: String,
             spaceID: String, sections: [SectionData]) {
            self.presentationID = presentationID
            self.requestID = requestID
            queryUTF8 = Array(query.utf8)
            ownerSpaceUTF8 = Array(spaceID.utf8)
            self.sections = sections
            rows = sections.flatMap { section in
                section.types.map {
                    KeyboardRow(type: $0.type, section: section.section,
                                requestID: section.requestID)
                }
            }
        }
    }

    enum KeyboardCommand {
        case previous
        case next
        case activate
    }

    enum State {
        case loading
        case failed(query: String, message: String)
        case searchResults([SectionData])
        case emptyScreen(query: String)
    }
}
