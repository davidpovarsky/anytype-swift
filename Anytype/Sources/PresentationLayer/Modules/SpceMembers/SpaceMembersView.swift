import Foundation
import SwiftUI
import PinkhaSharing

struct SpaceMembersView: View {

    @State private var model: SpaceMembersViewModel
    @State private var sharingService: HeartSpaceSharingService?
    @State private var showSharing = false

    init(data: SpaceMembersData) {
        _model = State(initialValue: SpaceMembersViewModel(data: data))
    }
    
    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            TitleView(title: Loc.SpaceShare.members) {
                Button {
                    if let service = try? model.makeSharingService() {
                        sharingService = service
                        showSharing = true
                    }
                } label: {
                    Image(asset: .X24.settings)
                        .foregroundStyle(Color.Control.secondary)
                        .frame(width: 44, height: 44)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(Loc.settings)
                .accessibilityIdentifier("pinkha.sharing.manage")
            }
            
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(model.rows) { participant in
                        SpaceShareParticipantView(participant: participant)
                    }
                }
                .padding(.horizontal, 16)
            }
        }
        .task {
            await model.startParticipantTask()
        }
        .task {
            await model.startSpacePermissionsTask()
        }
        .onAppear {
            model.onAppear()
        }
        .sheet(isPresented: $showSharing, onDismiss: { sharingService = nil }) {
            if let sharingService { PinkhaSpaceMembersView(service: sharingService) }
        }
        .anytypeSheet(item: $model.participantInfo) {
            ProfileView(info: $0)
        }
    }
}
