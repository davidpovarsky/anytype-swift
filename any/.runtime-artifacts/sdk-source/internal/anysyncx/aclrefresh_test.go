package anysyncx

import (
	"context"
	"errors"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/list/listtest"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/stretchr/testify/require"
)

type aclReadFunc func(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error)

func (f aclReadFunc) AclGetRecords(ctx context.Context, spaceID, head string) ([]*consensusproto.RawRecordWithId, error) {
	return f(ctx, spaceID, head)
}

type refreshFixture struct {
	local   list.AclList
	request *consensusproto.RawRecordWithId
	before  string
	member  string
}

func newRefreshFixture(t *testing.T) refreshFixture {
	t.Helper()
	return newRefreshFixtureForSpace(t, "refresh-space")
}

func newRefreshFixtureForSpace(t *testing.T, spaceID string) refreshFixture {
	t.Helper()
	ownerKeys, err := accountdata.NewRandom()
	require.NoError(t, err)
	memberKeys, err := accountdata.NewRandom()
	require.NoError(t, err)
	owner, err := list.NewInMemoryDerivedAcl(spaceID, ownerKeys)
	require.NoError(t, err)
	inv, err := owner.RecordBuilder().BuildInvite()
	require.NoError(t, err)
	invite := listtest.WrapAclRecord(inv.InviteRec)
	require.NoError(t, owner.AddRawRecord(invite))
	storage, err := list.NewInMemoryStorage(owner.Id(), []*consensusproto.RawRecordWithId{owner.Root(), invite})
	require.NoError(t, err)
	member, err := list.BuildAclListWithIdentity(memberKeys, storage, recordverifier.NewValidateFull())
	require.NoError(t, err)
	request, err := member.RecordBuilder().BuildRequestJoin(list.RequestJoinPayload{InviteKey: inv.InviteKey, Metadata: []byte("refresh regression fixture")})
	require.NoError(t, err)
	return refreshFixture{local: owner, request: listtest.WrapAclRecord(request), before: invite.Id, member: memberKeys.SignKey.GetPublic().Account()}
}

func TestRefreshACLRecoversSignedPendingRequestExactlyOnce(t *testing.T) {
	f := newRefreshFixture(t)
	calls := 0
	source := aclReadFunc(func(_ context.Context, spaceID, head string) ([]*consensusproto.RawRecordWithId, error) {
		require.Equal(t, "refresh-space", spaceID)
		if calls == 0 {
			require.Equal(t, f.before, head)
		} else {
			require.Equal(t, f.request.Id, head)
		}
		calls++
		return []*consensusproto.RawRecordWithId{f.request}, nil
	})
	require.NoError(t, refreshACLRecords(context.Background(), "refresh-space", f.local, source))
	require.NoError(t, refreshACLRecords(context.Background(), "refresh-space", f.local, source))
	require.Equal(t, 3, len(f.local.Records()))
	require.Equal(t, f.request.Id, f.local.Head().Id)
	requests, err := f.local.AclState().JoinRecords(false)
	require.NoError(t, err)
	require.Len(t, requests, 1)
	require.Equal(t, f.request.Id, requests[0].RecordId)
	require.Equal(t, f.member, requests[0].RequestIdentity.Account())
	require.True(t, f.local.AclState().Permissions(requests[0].RequestIdentity).NoPermissions(), "refreshing a request must not grant membership")
}

func TestRefreshACLDoesNotHoldLockAcrossNetworkAndToleratesConcurrentSync(t *testing.T) {
	f := newRefreshFixture(t)
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	source := aclReadFunc(func(ctx context.Context, _, _ string) ([]*consensusproto.RawRecordWithId, error) {
		applied := make(chan error, 1)
		go func() {
			f.local.Lock()
			defer f.local.Unlock()
			applied <- f.local.AddRawRecord(f.request)
		}()
		select {
		case err := <-applied:
			return []*consensusproto.RawRecordWithId{f.request}, err
		case <-ctx.Done():
			return nil, ctx.Err()
		}
	})
	require.NoError(t, refreshACLRecords(ctx, "refresh-space", f.local, source))
	require.Equal(t, 3, len(f.local.Records()))
	require.Equal(t, f.request.Id, f.local.Head().Id)
}

func TestRefreshACLCancellationDoesNotApplyFetchedRecords(t *testing.T) {
	f := newRefreshFixture(t)
	ctx, cancel := context.WithCancel(context.Background())
	source := aclReadFunc(func(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error) {
		cancel()
		return []*consensusproto.RawRecordWithId{f.request}, nil
	})
	require.ErrorIs(t, refreshACLRecords(ctx, "refresh-space", f.local, source), context.Canceled)
	require.Equal(t, f.before, f.local.Head().Id)
	require.Len(t, f.local.Records(), 2)
}

func TestRefreshACLRefusesTamperedSignedRecord(t *testing.T) {
	f := newRefreshFixture(t)
	tampered := &consensusproto.RawRecordWithId{Id: f.request.Id, Payload: append([]byte(nil), f.request.Payload...)}
	tampered.Payload[len(tampered.Payload)/2] ^= 1
	source := aclReadFunc(func(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error) {
		return []*consensusproto.RawRecordWithId{tampered}, nil
	})
	require.Error(t, refreshACLRecords(context.Background(), "refresh-space", f.local, source))
	require.Equal(t, f.before, f.local.Head().Id)
	require.Len(t, f.local.Records(), 2)
}

func TestRefreshACLRefusesAnotherSpaceSignedChain(t *testing.T) {
	f := newRefreshFixture(t)
	foreign := newRefreshFixtureForSpace(t, "foreign-space")
	source := aclReadFunc(func(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error) {
		return []*consensusproto.RawRecordWithId{foreign.request}, nil
	})
	require.Error(t, refreshACLRecords(context.Background(), "refresh-space", f.local, source))
	require.Equal(t, f.before, f.local.Head().Id)
	require.Len(t, f.local.Records(), 2)
}

func TestRefreshACLTransportFailurePreservesLocalSignedState(t *testing.T) {
	f := newRefreshFixture(t)
	unavailable := errors.New("test network unavailable")
	source := aclReadFunc(func(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error) {
		return nil, unavailable
	})
	require.ErrorIs(t, refreshACLRecords(context.Background(), "refresh-space", f.local, source), unavailable)
	require.Equal(t, f.before, f.local.Head().Id)
	require.Len(t, f.local.Records(), 2)
}
