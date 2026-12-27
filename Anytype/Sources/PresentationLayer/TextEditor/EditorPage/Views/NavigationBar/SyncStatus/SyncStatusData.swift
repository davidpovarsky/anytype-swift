import Services
import UIKit

enum SyncStatusIconType {
    case image(UIImage)
    case animation(UIImage, UIImage)
}

struct SyncStatusData: Equatable {
    let status: SpaceSyncStatus
    let networkId: String
    let isHidden: Bool
    
    var isLocalOnly: Bool { networkId.isEmpty }
    var isNotLocalOnly: Bool { !isLocalOnly }

    var accessibilityTitle: String {
        guard isNotLocalOnly else { return Loc.localOnly }
        switch status {
        case .synced: return Loc.synced
        case .syncing: return Loc.syncing
        case .error: return Loc.error
        case .offline: return Loc.noConnection
        case .networkNeedsUpdate: return Loc.SyncStatus.Info.networkNeedsUpdate
        case .UNRECOGNIZED: return Loc.connecting
        }
    }
    
    @MainActor
    var icon: SyncStatusIconType {
        guard isNotLocalOnly else {
            return .image(makeIcon(color: .Control.secondary))
        }
        
        switch status {
        case .error:
            return .image(makeIcon(color: .Pure.red))
        case .networkNeedsUpdate:
            return .image(makeIcon(color: .Pure.yellow))
        case .syncing:
            return .animation(
                makeIcon(color: .Pure.green, diameter: 8),
                UIImage(asset: ImageAsset.SyncStatus.syncInProgress) ?? UIImage()
            )
        case .synced:
            return .image(makeIcon(color: .Pure.green))
        case .offline, .UNRECOGNIZED:
            return .image(makeIcon(color: .Control.secondary))
        }
    }
    
    @MainActor
    private func makeIcon(color: UIColor, diameter: Double = 8) -> UIImage {
        ImageBuilder(
            ImageGuideline(
                size: CGSize(width: diameter, height: diameter),
                radius: .point(diameter/2)
            )
        )
        .setImageColor(color).build()
    }
}

