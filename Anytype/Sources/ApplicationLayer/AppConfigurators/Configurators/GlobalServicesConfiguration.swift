import Foundation
import AnytypeCore
import Services
import ProtobufMessages

final class GlobalServicesConfiguration: AppConfiguratorProtocol {
    
    @Injected(\.middlewareEventsListener)
    private var eventListener: any MiddlewareEventsListenerProtocol
    @Injected(\.accountEventHandler)
    private var accountEventHandler: any AccountEventHandlerProtocol
    @Injected(\.fileErrorEventHandler)
    private var fileErrorEventHandler: any FileErrorEventHandlerProtocol
    @Injected(\.deviceSceneStateListener)
    private var deviceSceneStateListener: any DeviceSceneStateListenerProtocol
    @Injected(\.appVersionUpdateService)
    private var appVersionUpdateService: any AppVersionUpdateServiceProtocol
    @Injected(\.debugService)
    private var debugService: any DebugServiceProtocol
    @Injected(\.bonjourDiscoveryService)
    private var bonjourDiscoveryService: any BonjourDiscoveryServiceProtocol

    func configure() {
        #if PINKHA_DUAL_ENGINE_RUNTIME
        // The Any SDK has its own observer lifetime and service type. Install
        // its host before either start route can open the embedded runtime.
        do {
            try AnyDiscoveryProxyAdapter.shared.install(AnyBonjourDiscoveryHost())
        } catch {
            anytypeAssertionFailure("Native Any discovery host installation failed",
                info: ["error": error.localizedDescription])
        }
        #endif

        // Before any account starts: middleware picks native discovery or its zeroconf fallback at account start
        if Bundle.main.object(forInfoDictionaryKey: "PinkhaDisableLocalPeerDiscovery") as? String == "YES" {
            DiscoveryProxyAdapter.shared.install(PinkhaDisabledLocalDiscovery())
        } else if FeatureFlags.nativeLocalDiscovery {
            DiscoveryProxyAdapter.shared.install(bonjourDiscoveryService)
            bonjourDiscoveryService.start()
        }

        // Global listeners
        eventListener.startListening()
        Task {
            await accountEventHandler.startSubscription()
            await fileErrorEventHandler.startSubscription()
        }
        deviceSceneStateListener.start()
        appVersionUpdateService.prepareData()
        debugService.startDebugRunProfilerOnStartupIfNeeded()
    }
}
