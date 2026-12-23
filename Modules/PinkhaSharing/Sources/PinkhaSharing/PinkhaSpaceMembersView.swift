import Foundation
import Observation
#if os(iOS)
import Assets
import DesignKit
import SwiftUI
#endif

@MainActor @Observable
final class PinkhaSharingViewModel {
    let service: any PinkhaSpaceSharingService
    private(set) var state: PinkhaSharingSnapshot?
    private(set) var problem: String?
    private(set) var busy = false
    private var active = false
    private var generation = UUID()
    private var operation: Task<Void, Never>?

    init(service: any PinkhaSpaceSharingService) { self.service = service }

    func observe() async {
        let current = UUID()
        generation = current
        active = true
        defer { if generation == current { close() } }
        while active && generation == current && !Task.isCancelled {
            await refresh()
            do { try await Task.sleep(for: .seconds(5)) }
            catch { return }
        }
    }

    func refresh() async {
        guard active, !busy else { return }
        let current = generation
        busy = true
        defer { if generation == current { busy = false } }
        do {
            let snapshot = try await service.snapshot()
            try Task.checkCancellation()
            guard active, generation == current else { return }
            guard snapshot.scope == service.scope else { throw PinkhaSharingError.invalidResponse }
            state = snapshot
            problem = nil
        } catch {
            guard active, generation == current, !Task.isCancelled else { return }
            problem = "Unable to refresh. Check the connection and try again."
            // Do not keep invitation secrets or grant controls after failed authority readback.
            state = nil
        }
    }

    func apply(_ mutation: PinkhaSharingMutation?) {
        guard active, !busy, let state else { return }
        if let mutation {
            do { try mutation.validate(in: state) }
            catch { problem = "Your permission changed. Refresh this space."; return }
        } else if !state.capabilities.canCreateInvitation { return }
        let current = generation
        busy = true
        operation = Task { [weak self] in
            guard let self else { return }
            defer {
                if self.generation == current { self.busy = false; self.operation = nil }
            }
            do {
                let result: PinkhaSharingSnapshot
                if let mutation { result = try await self.service.apply(mutation) }
                else {
                    _ = try await self.service.createInvitation()
                    result = try await self.service.snapshot()
                }
                try Task.checkCancellation()
                guard self.active, self.generation == current else { return }
                guard result.scope == self.service.scope else { throw PinkhaSharingError.invalidResponse }
                self.state = result
                self.problem = nil
            } catch {
                guard self.active, self.generation == current, !Task.isCancelled else { return }
                self.problem = "The action could not be confirmed. Refresh before trying again."
                self.state = nil
            }
        }
    }

    func close() {
        active = false
        generation = UUID()
        operation?.cancel()
        operation = nil
        busy = false
        state = nil
        problem = nil
    }
}

// The screens use the original iOS design system; macOS builds only the service and model.
#if os(iOS)
@MainActor
public struct PinkhaSpaceMembersView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var model: PinkhaSharingViewModel
    @State private var proposed: PinkhaSharingMutation?
    @State private var createProposed = false
    @State private var confirming = false

    public init(service: any PinkhaSpaceSharingService) {
        _model = State(initialValue: PinkhaSharingViewModel(service: service))
    }

    public var body: some View {
        SharingSheet(title: tr("Members and invitations"), closeIdentifier: "pinkha.sharing.members.close",
                     isLoading: model.busy, onClose: { dismiss() }) {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    if let problem = model.problem {
                        SharingMessage(text: tr(String.LocalizationValue(problem)))
                            .accessibilityIdentifier("pinkha.sharing.members.error")
                        StandardButton(tr("Refresh"), style: .secondaryMedium) { Task { await model.refresh() } }
                            .accessibilityIdentifier("pinkha.sharing.members.refresh")
                    }
                    if let state = model.state {
                        invitationsSection(state)
                        let requests = state.members.filter { $0.status == .joining }
                        if !requests.isEmpty {
                            SharingSectionHeader(title: tr("Requests to join"))
                            ForEach(requests) { member in requestRow(member, state: state) }
                        }
                        SharingSectionHeader(title: tr("Members"))
                        ForEach(state.members.filter { $0.status != .joining }) { member in
                            memberRow(member, state: state)
                        }
                    } else if model.problem == nil {
                        CircleLoadingView()
                            .frame(width: 32, height: 32)
                            .padding(30)
                            .frame(maxWidth: .infinity)
                    }
                }
                .padding(.horizontal, 16)
                .padding(.bottom, 20)
            }
            .disabled(model.busy)
            .refreshable { await model.refresh() }
            .alert(Text("Confirm access change", bundle: .module), isPresented: $confirming) {
                Button(role: .cancel) { proposed = nil; createProposed = false } label: {
                    Text("Cancel", bundle: .module)
                }
                .accessibilityIdentifier("pinkha.sharing.confirmation.cancel")
                Button {
                    if createProposed { model.apply(nil) }
                    else if let proposed { model.apply(proposed) }
                    proposed = nil
                    createProposed = false
                } label: { Text("Confirm", bundle: .module) }
                .accessibilityIdentifier("pinkha.sharing.confirmation.confirm")
            } message: {
                confirmationText
            }
            .task { await model.observe() }
            .onDisappear { model.close() }
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.sharing.members")
    }

    @ViewBuilder
    private func invitationsSection(_ state: PinkhaSharingSnapshot) -> some View {
        SharingSectionHeader(title: tr("Invitations"))
        ForEach(state.invitations) { invitation in
            VStack(alignment: .leading, spacing: 8) {
                if let value = invitation.shareValue {
                    ShareLink(item: value) { SharingPrimaryLabel(title: tr("Share invitation")) }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("pinkha.sharing.shareInvitation")
                } else {
                    SharingMessage(text: tr("The invitation is held by another account."))
                }
                if state.capabilities.canRevokeInvitation {
                    StandardButton(tr("Revoke invitation"), style: .warningMedium) {
                        propose(.revokeInvitation(id: invitation.id))
                    }
                    .accessibilityIdentifier("pinkha.sharing.invitation.revoke.\(invitation.id)")
                }
            }
            .accessibilityElement(children: .contain)
            .accessibilityIdentifier("pinkha.sharing.invitation.row.\(invitation.id)")
        }
        if state.capabilities.canCreateInvitation {
            StandardButton(tr("Create invitation"), style: .primaryMedium) {
                proposed = nil
                createProposed = true
                confirming = true
            }
            .accessibilityIdentifier("pinkha.sharing.createInvitation")
        }
        if state.invitations.isEmpty && !state.capabilities.canCreateInvitation {
            SharingMessage(text: tr("There are no invitations to display."))
        }
        AnytypeText(tr("New members request access. Their role is chosen when the request is approved."),
                    style: .relation2Regular)
            .foregroundStyle(Color.Text.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .padding(.top, 8)
    }

    /// Port of SpaceShareParticipantView (Anytype/Sources/PresentationLayer/Modules/SpaceShare).
    private func memberRow(_ member: PinkhaSharingMember, state: PinkhaSharingSnapshot) -> some View {
        HStack(spacing: 12) {
            SharingAvatar(name: member.name)
            VStack(alignment: .leading, spacing: 0) {
                AnytypeText(member.name.isEmpty ? member.id : member.name, style: .uxTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .truncationMode(.middle)
                    .textSelection(.enabled)
                HStack(spacing: 4) {
                    if member.status != .active {
                        AnytypeText(tr(String.LocalizationValue(member.status.rawValue)), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha.sharing.member.status.\(member.id)")
                    }
                    if member.id == state.currentIdentity {
                        AnytypeText(tr("You"), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
            }
            Spacer(minLength: 0)
            memberRole(member, state: state)
        }
        .lineLimit(1)
        .frame(height: 72)
        .sharingDivider()
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.sharing.member.row.\(member.id)")
    }

    @ViewBuilder
    private func memberRole(_ member: PinkhaSharingMember, state: PinkhaSharingSnapshot) -> some View {
        let role = tr(String.LocalizationValue(member.role.rawValue))
        if state.capabilities.editableMemberIDs.contains(member.id)
            || state.capabilities.removableMemberIDs.contains(member.id) {
            Menu {
                if state.capabilities.editableMemberIDs.contains(member.id) {
                    ForEach(state.capabilities.rolesForMemberChange(member.id).filter { $0 != member.role }, id: \.rawValue) { role in
                        Button { propose(.changeRole(identity: member.id, role: role)) } label: {
                            Text(LocalizedStringKey(role.rawValue), bundle: .module)
                        }
                        .accessibilityIdentifier("pinkha.sharing.member.changeRole.\(member.id).\(role.rawValue)")
                    }
                }
                if state.capabilities.removableMemberIDs.contains(member.id) {
                    Button(role: .destructive) { propose(.remove(identity: member.id)) } label: {
                        Text("Remove member", bundle: .module)
                    }
                    .accessibilityIdentifier("pinkha.sharing.member.remove.\(member.id)")
                }
            } label: { SharingMenuLabel(title: role) }
            .accessibilityLabel(Text("Change access", bundle: .module))
            .accessibilityValue(role)
            .accessibilityIdentifier("pinkha.sharing.member.actions.\(member.id)")
        } else {
            AnytypeText(role, style: .uxTitle2Regular)
                .foregroundStyle(Color.Text.primary)
                .accessibilityIdentifier("pinkha.sharing.member.role.\(member.id)")
        }
    }

    private func requestRow(_ member: PinkhaSharingMember, state: PinkhaSharingSnapshot) -> some View {
        HStack(spacing: 12) {
            SharingAvatar(name: member.name)
                .overlay(alignment: .topTrailing) {
                    AttentionDotView()
                        .padding(.trailing, 2)
                        .padding(.top, 2)
                }
            AnytypeText(member.name.isEmpty ? member.id : member.name, style: .uxTitle2Medium)
                .foregroundStyle(Color.Text.primary)
                .truncationMode(.middle)
            Spacer(minLength: 0)
            if state.capabilities.canApproveRequests, let requestID = member.requestID {
                StandardButton(tr("Decline"), style: .secondarySmall) { propose(.decline(identity: member.id)) }
                    .accessibilityIdentifier("pinkha.sharing.request.decline.\(member.id)")
                Menu {
                    ForEach(state.capabilities.grantableRoles, id: \.rawValue) { role in
                        Button { propose(.approve(identity: member.id, requestID: requestID, role: role)) } label: {
                            Text(LocalizedStringKey(role.rawValue), bundle: .module)
                        }
                        .accessibilityIdentifier("pinkha.sharing.request.approveAs.\(member.id).\(role.rawValue)")
                    }
                } label: { SharingMenuLabel(title: tr("Approve as")) }
                .accessibilityIdentifier("pinkha.sharing.request.approve.\(member.id)")
            }
        }
        .lineLimit(1)
        .frame(height: 72)
        .sharingDivider()
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.sharing.request.row.\(member.id)")
    }

    private func tr(_ key: String.LocalizationValue) -> String { String(localized: key, bundle: .module) }

    private var confirmationText: Text {
        if createProposed {
            return Text("Create an invitation that allows someone to request access to this space?", bundle: .module)
        }
        func name(_ identity: String) -> String {
            let member = model.state?.members.first { $0.id == identity }
            return member?.name.isEmpty == false ? member!.name : identity
        }
        func role(_ value: PinkhaSharingRole) -> String {
            NSLocalizedString(value.rawValue, bundle: .module, comment: "Membership role")
        }
        switch proposed {
        case let .approve(identity, _, value):
            return Text("Allow \(name(identity)) to join as \(role(value))?", bundle: .module)
        case let .changeRole(identity, value):
            return Text("Change the role of \(name(identity)) to \(role(value))?", bundle: .module)
        case let .remove(identity):
            return Text("Remove \(name(identity)) from this space?", bundle: .module)
        case let .decline(identity):
            return Text("Decline the request from \(name(identity))?", bundle: .module)
        case .revokeInvitation:
            return Text("Revoke this invitation? It will no longer allow requests to join.", bundle: .module)
        case nil:
            return Text("Refresh this space before changing access.", bundle: .module)
        }
    }

    private func propose(_ mutation: PinkhaSharingMutation) {
        proposed = mutation
        createProposed = false
        confirming = true
    }
}

@MainActor
public struct PinkhaJoinSpaceView: View {
    @Environment(\.dismiss) private var dismiss
    private let join: @MainActor @Sendable (String) async throws -> PinkhaSharingJoinResult
    private let joined: @MainActor @Sendable (PinkhaSharingJoinResult) -> Void
    @State private var invitation = ""
    @State private var result: PinkhaSharingJoinResult?
    @State private var failed = false
    @State private var work: Task<Void, Never>?
    @State private var generation = UUID()
    @FocusState private var isInvitationFocused: Bool

    public init(join: @escaping @MainActor @Sendable (String) async throws -> PinkhaSharingJoinResult,
                joined: @escaping @MainActor @Sendable (PinkhaSharingJoinResult) -> Void = { _ in }) {
        self.join = join
        self.joined = joined
    }

    public var body: some View {
        SharingSheet(title: tr("Join a space"), closeIdentifier: "pinkha.sharing.join.close",
                     isLoading: false, onClose: { dismiss() }) {
            VStack(alignment: .leading, spacing: 0) {
                if let result {
                    switch result.status {
                    case .active: SharingMessage(text: tr("You have joined the space."))
                        .accessibilityIdentifier("pinkha.sharing.join.result.active")
                    case .awaitingApproval: SharingMessage(text: tr("Your request was sent. Waiting for approval."))
                        .accessibilityIdentifier("pinkha.sharing.join.result.awaitingApproval")
                    case .loading: SharingMessage(text: tr("The space is loading. Refresh the space list to continue."))
                        .accessibilityIdentifier("pinkha.sharing.join.result.loading")
                    }
                    Spacer(minLength: 0)
                } else {
                    // Field geometry from FramedTextField in the app target.
                    AnytypeTextField(placeholder: tr("Invitation"), font: .bodyRegular, axis: .vertical,
                                     text: $invitation)
                        .focused($isInvitationFocused)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                        .accessibilityLabel(tr("Invitation"))
                        .accessibilityIdentifier("pinkha.sharing.invitationInput")
                        .padding(.horizontal, 16)
                        .padding(.vertical, 14)
                        .background(
                            RoundedRectangle(cornerRadius: 16)
                                .fill(isInvitationFocused ? Color.Shape.transparentSecondary : Color.Shape.transparentTertiary)
                        )
                    if failed {
                        SharingMessage(text: tr("The request could not be confirmed. Check the space list before trying again."))
                            .accessibilityIdentifier("pinkha.sharing.join.error")
                    }
                    Spacer(minLength: 16)
                    StandardButton(tr("Request to join"), inProgress: work != nil, style: .primaryLarge, action: submit)
                        .disabled(work != nil || invitation.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        .accessibilityIdentifier("pinkha.sharing.join")
                }
            }
            .padding(.horizontal, 16)
            .padding(.top, 8)
            .padding(.bottom, 16)
            .onDisappear {
                generation = UUID()
                work?.cancel()
                work = nil
                invitation = ""
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.sharing.join.screen")
    }

    private func tr(_ key: String.LocalizationValue) -> String { String(localized: key, bundle: .module) }

    private func submit() {
        guard work == nil else { return }
        let current = generation, value = invitation
        failed = false
        work = Task {
            defer { if generation == current { work = nil } }
            do {
                let response = try await join(value)
                try Task.checkCancellation()
                guard generation == current else { return }
                invitation = ""
                result = response
                joined(response)
            } catch {
                guard generation == current, !Task.isCancelled else { return }
                failed = true
            }
        }
    }
}

/// DragIndicator + TitleView as in SpaceMembersView. TitleView belongs to the app target, so the
/// title sits in the native bar, which also keeps the bar the UI tests query.
private struct SharingSheet<Content: View>: View {
    let title: String
    let closeIdentifier: String
    let isLoading: Bool
    let onClose: () -> Void
    @ViewBuilder let content: Content

    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            NavigationStack {
                content
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .background(Color.Background.secondary)
                    .navigationTitle(title)
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbarBackground(.hidden, for: .navigationBar)
                    .toolbar {
                        ToolbarItem(placement: .principal) {
                            AnytypeText(title, style: .uxTitle1Semibold)
                                .foregroundStyle(Color.Text.primary)
                        }
                        if #available(iOS 26.0, *) {
                            ToolbarItem(placement: .cancellationAction) { closeButton }
                                .sharedBackgroundVisibility(.hidden)
                        } else {
                            ToolbarItem(placement: .cancellationAction) { closeButton }
                        }
                        if isLoading {
                            if #available(iOS 26.0, *) {
                                ToolbarItem(placement: .primaryAction) { loadingIndicator }
                                    .sharedBackgroundVisibility(.hidden)
                            } else {
                                ToolbarItem(placement: .primaryAction) { loadingIndicator }
                            }
                        }
                    }
            }
        }
        .background(Color.Background.secondary)
    }

    private var closeButton: some View {
        Button(action: onClose) {
            AnytypeText(String(localized: "Close", bundle: .module), style: .uxBodyRegular)
                .foregroundStyle(Color.Control.secondary)
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier(closeIdentifier)
    }

    private var loadingIndicator: some View {
        CircleLoadingView().frame(width: 24, height: 24)
    }
}

/// Port of SectionHeaderView (Anytype/Sources/PresentationLayer/Common/SwiftUI/List).
private struct SharingSectionHeader: View {
    let title: String

    var body: some View {
        AnytypeText(title, style: .uxTitle2Medium)
            .foregroundStyle(Color.Text.transparentSecondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.top, 22)
            .padding(.bottom, 12)
    }
}

private struct SharingMessage: View {
    let text: String

    var body: some View {
        AnytypeText(text, style: .uxCalloutRegular)
            .foregroundStyle(Color.Text.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, 8)
    }
}

/// The name placeholder of ProfileIconView (Anytype/Sources/PresentationLayer/Common/SwiftUI/IconView).
private struct SharingAvatar: View {
    let name: String

    var body: some View {
        AnytypeText(name.prefix(1).uppercased(), style: .title)
            .foregroundStyle(Color.Control.secondary)
            .dynamicTypeSize(.large)
            .frame(width: 48, height: 48)
            .background(Color.Background.highlightedMedium)
            .clipShape(Circle())
            .accessibilityHidden(true)
    }
}

private struct SharingMenuLabel: View {
    let title: String

    var body: some View {
        HStack(spacing: 4) {
            AnytypeText(title, style: .uxTitle2Regular)
                .foregroundStyle(Color.Text.primary)
            Image(asset: .X18.Disclosure.down)
                .foregroundStyle(Color.Text.primary)
        }
        .padding([.vertical, .leading])
        .fixTappableArea()
    }
}

/// StandardButton's primaryMedium look for ShareLink, which supplies its own button.
private struct SharingPrimaryLabel: View {
    let title: String

    var body: some View {
        AnytypeText(title, style: .button1Medium)
            .foregroundStyle(Color.Text.white)
            .frame(maxWidth: .infinity)
            .frame(height: 44)
            .background(Color.Control.accent100)
            .clipShape(.rect(cornerRadius: 22, style: .continuous))
    }
}

private extension View {
    /// Port of newDivider (Anytype/Sources/PresentationLayer/Common/SwiftUI/BasicComponents/Divider.swift).
    func sharingDivider() -> some View {
        modifier(SharingDividerModifier())
    }
}

private struct SharingDividerModifier: ViewModifier {
    @Environment(\.displayScale) private var displayScale

    func body(content: Content) -> some View {
        content.overlay(alignment: .bottom) {
            Color.Shape.primary.frame(height: 1 / displayScale)
        }
    }
}
#endif
