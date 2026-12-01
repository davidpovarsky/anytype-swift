package spaceimpl

import (
	"context"
	"time"

	"github.com/anyproto/any-sync/app/logger"
	"go.uber.org/zap"
)

const joinRequestRefreshInterval = time.Second
const joinRequestRefreshTimeout = 3 * time.Second

var memberRefreshLog = logger.NewNamed("spaceimpl.members.refresh")

// refreshJoinRequests repairs a missed ACL update before an online approval
// read. Offline and LAN-only reads keep using the local signed ACL. Concurrent
// readers share the existing cache while one bounded refresh runs; they never
// queue behind a slow network call. Failures preserve the cached view and are
// observable in the native log; accepting a request still goes through the
// authoritative ACL mutation path and its unchanged permission checks.
func (m *membersAPI) refreshJoinRequests(ctx context.Context) {
	if m.s.app.SyncStatus().Status(m.s.id).NetworkPeers == 0 {
		return
	}
	if !m.requestRefreshMu.TryLock() {
		return
	}
	defer m.requestRefreshMu.Unlock()
	if time.Since(m.requestRefreshAt) < joinRequestRefreshInterval {
		return
	}
	if ctx.Err() != nil {
		return
	}
	m.requestRefreshAt = time.Now()
	refreshCtx, cancel := context.WithTimeout(ctx, joinRequestRefreshTimeout)
	defer cancel()
	if err := m.s.app.RefreshACL(refreshCtx, m.s.id); err != nil {
		memberRefreshLog.Warn("could not refresh join requests; using the local signed ACL", zap.String("spaceId", m.s.id), zap.Error(err))
	}
}
