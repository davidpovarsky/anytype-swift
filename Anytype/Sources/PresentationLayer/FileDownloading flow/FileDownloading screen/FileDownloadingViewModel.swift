import Foundation
import AnytypeCore
import UIKit

@MainActor
@Observable
final class FileDownloadingViewModel: NSObject {

    typealias SessionFactory = @MainActor (any URLSessionDownloadDelegate) -> URLSession

    private(set) var isErrorOccured: Bool = false
    private(set) var bytesLoaded: Double = 0
    private(set) var bytesExpected: Double = 0
    private(set) var errorMessage: String = Constants.defaultErrorMessage

    @ObservationIgnored
    private weak var task: URLSessionDownloadTask?

    @ObservationIgnored
    private var session: URLSession?

    @ObservationIgnored
    private var downloadState: DownloadState = .downloading

    @ObservationIgnored
    private weak var output: (any FileDownloadingModuleOutput)?
    
    init(
        url: URL,
        output: some FileDownloadingModuleOutput,
        sessionFactory: SessionFactory = { delegate in
            URLSession(configuration: .default, delegate: delegate, delegateQueue: .main)
        }
    ) {
        self.output = output
        
        super.init()
        
        self.downloadFileAt(url, sessionFactory: sessionFactory)
    }
    
}

extension FileDownloadingViewModel {
    
    func didTapCancelButton() {
        closeDownload()
    }
    
    func didTapDoneButton() {
        closeDownload()
    }
    
}

// MARK: - URLSessionDownloadDelegate

extension FileDownloadingViewModel: URLSessionDownloadDelegate {
    
    nonisolated func urlSession(_ session: URLSession, didBecomeInvalidWithError error: (any Error)?) {
        MainActor.assumeIsolated {
            guard self.session === session, downloadState == .downloading else { return }
            handleError(message: error?.localizedDescription)
        }
    }
    
    nonisolated func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: (any Error)?) {
        MainActor.assumeIsolated {
            guard isCurrentDownload(session, task: task) else { return }
            // A successful file handoff already finished this state in
            // didFinishDownloadingTo. Any remaining terminal callback cannot
            // leave an active presentation or retained session behind.
            handleError(message: error?.localizedDescription)
        }
    }
    
    nonisolated func urlSession(
        _ session: URLSession,
        downloadTask: URLSessionDownloadTask,
        didFinishDownloadingTo location: URL
    ) {
        MainActor.assumeIsolated {
            guard isCurrentDownload(session, task: downloadTask) else { return }
            handleDownloadTaskCompletion(url: location, response: downloadTask.response)
        }
    }
    
    nonisolated func urlSession(
        _ session: URLSession,
        downloadTask: URLSessionDownloadTask,
        didWriteData bytesWritten: Int64,
        totalBytesWritten: Int64,
        totalBytesExpectedToWrite: Int64
    ) {
        MainActor.assumeIsolated {
            guard isCurrentDownload(session, task: downloadTask) else { return }
            self.bytesLoaded = Double(totalBytesWritten)
            self.bytesExpected = Double(totalBytesExpectedToWrite)
        }
    }
    
}

// MARK: - Private extension

private extension FileDownloadingViewModel {
    
    private func downloadFileAt(_ url: URL, sessionFactory: SessionFactory) {
        let urlSession = sessionFactory(self)
        self.session = urlSession
        let task = urlSession.downloadTask(with: url)
        self.task = task
        task.resume()
    }

    private func isCurrentDownload(_ session: URLSession, task: URLSessionTask) -> Bool {
        downloadState == .downloading && self.session === session && self.task === task
    }

    private func closeDownload() {
        guard downloadState == .downloading || downloadState == .failed else { return }
        downloadState = .closed
        task?.cancel()
        finishSession(cancel: true)
        output?.didAskToClose()
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
    }

    private func finishSession(cancel: Bool) {
        let session = self.session
        self.session = nil
        task = nil
        if cancel {
            session?.invalidateAndCancel()
        } else {
            session?.finishTasksAndInvalidate()
        }
    }
    
    private func handleDownloadTaskCompletion(url: URL, response: URLResponse?) {
        guard let response = response else {
            handleError(message: nil)
            return
        }

        do {
            try FileDownloader.validateResponse(response)
        } catch {
            // HTTP failure is a normal request failure, not a file-system
            // assertion and never a document-picker handoff.
            handleError(message: error.localizedDescription)
            return
        }
        
        do {
            let localURL = try FileDownloader.moveDownloadedFile(
                at: url, suggestedFilename: response.suggestedFilename)
            downloadState = .succeeded
            finishSession(cancel: false)
            output?.didDownloadFileTo(localURL)
            UINotificationFeedbackGenerator().notificationOccurred(.success)
        } catch {
            handleError(message: error.localizedDescription)
            anytypeAssertionFailure(error.localizedDescription)
        }
    }
    
    func handleError(message: String?) {
        guard downloadState == .downloading else { return }
        downloadState = .failed
        finishSession(cancel: true)
        errorMessage = message ?? Constants.defaultErrorMessage
        isErrorOccured = true
        UINotificationFeedbackGenerator().notificationOccurred(.error)
    }
    
}

private extension FileDownloadingViewModel {

    enum DownloadState: Equatable {
        case downloading
        case succeeded
        case failed
        case closed
    }
    
    enum Constants {
        static let defaultErrorMessage = Loc.ErrorOccurred.pleaseTryAgain
    }
    
}
