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

    enum State {
        case loading
        case failed(query: String, message: String)
        case searchResults([SectionData])
        case emptyScreen(query: String)
    }
}
