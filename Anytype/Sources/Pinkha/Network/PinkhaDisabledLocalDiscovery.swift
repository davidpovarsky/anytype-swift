import ProtobufMessages

/// Keeps Heart on its platform discovery path without advertising or finding LAN peers.
final class PinkhaDisabledLocalDiscovery: LocalDiscoveryProxy {
    func setObserver(_ observer: any LocalDiscoveryObserver) {}
    func removeObserver() {}
}
