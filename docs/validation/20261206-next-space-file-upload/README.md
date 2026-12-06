# Original Space file-upload batch and access lifetime

Claim 1221198932668467; original source base e22d5471040920fb50530a0510b0aa37104555a7.

The original SpaceHub file-import result passes the complete URL array to SpaceFileUploadService. Its original uploadFiles method returns from the entire group on the first unsuccessful security-scope acquisition, then reports a successful terminal state. Successful acquisitions are never balanced. FileActionsService synchronously copies and reads source metadata before its asynchronous upload consumes the independent copy.

This baseline preserves every original service method. Its only product adaptation injects the already existing FileActionsServiceProtocol through the original singleton factory; the factory still resolves Container.shared.fileActionsService(). The nine source fixtures exercise the actual original service, native Foundation URLs/files, the original AsyncTools stream, and genuine original Services types. No protocol or SDK replacement is defined. The original-protocol mock has explicitly limited authority: it records owned filesystem copies and returns a unit response, not a remote mutation receipt.

Native baseline and candidate are NOT_RUN at this commit. The same frozen fixture will be used for both. Actual picker-issued successful security grants, the full App, all remote uploads and device behavior remain open. The candidate will attempt the original copy for each URL and balance only successful access around the complete synchronous copy/metadata lifetime. A failed grant is neither permission nor an upload success: the real file operation determines the outcome.

All native work requires the authentic f34 model/framework closure and original complete AsyncTools package/pins, same compiler and measured isolated resource admission. No current SDK producer or shared cache is modified.
