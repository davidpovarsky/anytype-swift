import SwiftUI
import DesignKit
import PinkhaKit

struct HomepagePickerThumbnailCard: View {
    let option: HomepagePickerOption
    let isSelected: Bool

    @Environment(\.locale) private var locale

    var body: some View {
        VStack(spacing: 7) {
            Image(asset: option.thumbnailAsset)
                .resizable()
                .aspectRatio(contentMode: .fit)
                .flipsForRightToLeftLayoutDirection(option.pictureTitle != nil)
                .frame(width: 88, height: 176)
                .overlay(alignment: .topLeading) {
                    // The words used to be drawn into the pictures, always in English.
                    if let title = option.pictureTitle {
                        Text(title.text.string(hebrew: TorahAssociationDisplayFormatter.prefersHebrew(locale)))
                            .font(FontFamily.Inter.semiBold.swiftUIFont(fixedSize: 15.5))
                            .foregroundStyle(Color.Text.tertiary)
                            .lineLimit(1)
                            .minimumScaleFactor(0.7)
                            .alignmentGuide(.top) { $0[.firstTextBaseline] - title.baseline }
                            .padding(.horizontal, 10)
                            .accessibilityHidden(true)
                    }
                }

            AnytypeText(option.title, style: .caption1Medium)
                .foregroundStyle(Color.Text.primary)
                .lineLimit(1)
                .truncationMode(.tail)

            AnytypeCircleCheckbox(checked: isSelected, size: 20)
        }
        .frame(width: 88)
        .contentShape(Rectangle())
    }
}

private extension HomepagePickerOption {
    var pictureTitle: (text: PinkhaText, baseline: CGFloat)? {
        switch self {
        case .object(.chat): nil
        case .object(.page): ("Idea", 68)
        case .object(.collection): ("Tasks", 41)
        }
    }

    var thumbnailAsset: ImageAsset {
        switch self {
        case .object(let type):
            switch type {
            case .chat: return .HomepagePicker.chatThumbnail
            case .page: return .HomepagePicker.pageThumbnail
            case .collection: return .HomepagePicker.collectionThumbnail
            }
        }
    }
}

#Preview("Thumbnails") {
    HStack(spacing: 24) {
        ForEach(HomepagePickerOption.allCases) { option in
            VStack(spacing: 16) {
                HomepagePickerThumbnailCard(option: option, isSelected: true)
                HomepagePickerThumbnailCard(option: option, isSelected: false)
            }
        }
    }
    .padding()
}
