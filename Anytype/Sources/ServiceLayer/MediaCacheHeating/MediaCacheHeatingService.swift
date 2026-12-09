import Services

protocol MediaCacheHeatingServiceProtocol: AnyObject, Sendable {
    func updateVisibleMedia(attachmentDetails: [ObjectDetails]) async
    func cancelAll() async
}

actor MediaCacheHeatingService: MediaCacheHeatingServiceProtocol {
    private let fileService: any FileServiceProtocol

    private var scheduledDownloads = Set<String>()
    private var desiredDownloads = Set<String>()
    private var updateRevision: UInt64 = 0
    private var reconciliationInProgress = false
    private var reconciliationWaiters = [CheckedContinuation<Void, Never>]()

    init(fileService: any FileServiceProtocol) {
        self.fileService = fileService
    }

    func updateVisibleMedia(attachmentDetails: [ObjectDetails]) async {
        let imageIds = attachmentDetails
            .filter { $0.resolvedLayoutValue == .image }
            .map(\.id)
        desiredDownloads = Set(imageIds)
        updateRevision += 1
        await reconcile(revision: updateRevision)
    }

    func cancelAll() async {
        desiredDownloads.removeAll()
        updateRevision += 1
        await reconcile(revision: updateRevision)
    }

    private func reconcile(revision: UInt64) async {
        await acquireReconciliation()
        defer { releaseReconciliation() }

        guard revision == updateRevision else { return }
        // Take each finite attempt set once. A later explicit update may retry
        // a failed download without creating an implicit retry loop here.
        let toSchedule = desiredDownloads.subtracting(scheduledDownloads)
        for fileId in toSchedule {
            guard revision == updateRevision else { return }
            do {
                try await fileService.scheduleCacheDownload(fileObjectId: fileId)
                // The actual schedule succeeded even if intent changed while
                // it was suspended. The next holder must be able to cancel it.
                scheduledDownloads.insert(fileId)
            } catch {}
        }

        let toCancel = scheduledDownloads.subtracting(desiredDownloads)
        for fileId in toCancel {
            guard revision == updateRevision else { return }
            try? await fileService.cancelCacheDownload(fileObjectId: fileId)
            scheduledDownloads.remove(fileId)
        }
    }

    private func acquireReconciliation() async {
        if !reconciliationInProgress {
            reconciliationInProgress = true
            return
        }
        await withCheckedContinuation { continuation in
            reconciliationWaiters.append(continuation)
        }
    }

    private func releaseReconciliation() {
        if reconciliationWaiters.isEmpty {
            reconciliationInProgress = false
        } else {
            // Keep the permit reserved for the resumed caller. A new arrival
            // cannot start an ID-only operation before that caller returns it.
            reconciliationWaiters.removeFirst().resume()
        }
    }
}
