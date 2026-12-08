# Independent review of original ProfileStorage lifecycle

Root reviewed product `64230ae102b24ad94c58eb213d5b5f2847290e2d`, direct child of shared `83eac610282470663ef9ae493070ee4576f07d49`. Disposition: **source clear, original App acceptance pending**. No source correction was requested.

The original singleton retained the previous profile after stop, while its nonthrowing subscription service could return without a new snapshot. The candidate clears the original cached/published profile before suspension and rejects retired generation, account, space and object callbacks. One original account snapshot supplies the request targets. The original LoginStateService drain-before-stop contract, protocol, Container factories, publisher, subscription ID, requested key and four mapped fields are preserved.

All seven complete public product/evidence bodies (65,656 bytes) and all sixteen complete original contracts (102,587 bytes) were independently fetched and matched. The source checker completed 48 stable reads and all 45 whole-file forward/reverse operations. All fifteen genuine XCTest methods were read. The checker is source conservation, not a substitute for those tests.

**Not run:** Swift parse/typecheck, all fifteen App-hosted XCTest methods, simulator/device, mounted Settings/account-switch journey and real account-server behavior. Arbitrary unfenced concurrent provider start/stop and atomic cross-service account transitions are not qualified. SettingsViewModel's unchanged first-profile-name behavior is retained as an explicit UI boundary.

Five exact safe review files may be published by the original Engine owner: this REVIEW, the final semantic review, the mechanical review, the checker and the complete public readback. The fresh intake remains GCP-private. No producer source or physical workspace was edited; no Mac or Native operation was launched.
