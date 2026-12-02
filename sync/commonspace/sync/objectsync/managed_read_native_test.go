package objectsync

import (
	"bytes"
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"net"
	"path/filepath"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store"
	stdlibyamux "github.com/hashicorp/yamux"
	"github.com/stretchr/testify/require"
	"go.uber.org/mock/gomock"
	"google.golang.org/protobuf/proto"
	"storj.io/drpc"

	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/list/listtest"
	"github.com/anyproto/any-sync/commonspace/object/acl/managedread"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/commonspace/spacesyncproto"
	"github.com/anyproto/any-sync/commonspace/sync/objectsync/objectmessages"
	"github.com/anyproto/any-sync/commonspace/sync/syncdeps"
	"github.com/anyproto/any-sync/commonspace/syncstatus"
	"github.com/anyproto/any-sync/net/connutil"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/rpc/rpctest"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/net/streampool"
	nativeyamux "github.com/anyproto/any-sync/net/transport/yamux"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/nodeconf/mock_nodeconf"
	"github.com/anyproto/any-sync/testutil/accounttest"
	"github.com/anyproto/any-sync/util/crypto"
)

// This cohort tests the native raw delivery boundary, not SDK logical-document
// bootstrap or live coordinator/consensus propagation. It uses the ORIGINAL
// signed Space/ACL/root builders, full ACL validator, anystore, SyncTree, Peer,
// TLS, yamux, DRPC and stream pool. The two managed root classes are restrictive
// routing fixtures; their synthetic payload is not a forged SDK identity/ACK.
// No principal or managed-capability context is constructed by the fixture.
func TestManagedTreeNativeTransportACLDeliveryFences(t *testing.T) {
	for _, class := range []string{"itorah-managed-document-v1", "itorah-managed-source-document-v1"} {
		t.Run(class, func(t *testing.T) {
			f := newManagedReadNativeFixture(t)
			tree, changes, bodies := f.createTree(t, class, false, 3)
			reader := f.connect(t, f.reader, true)
			foreign := f.connect(t, f.foreign, true)
			legacy := f.connect(t, f.reader, false)

			// A valid account signature and policy are insufficient without an
			// original current signed membership. Lookup requests carry no root;
			// the actual native responder, not the caller, refuses the bytes.
			messages, rpcErr, outcome := f.read(t, foreign, tree, false)
			require.Error(t, rpcErr)
			require.ErrorIs(t, outcome.err, managedread.ErrDenied)
			require.Empty(t, messages)
			require.Zero(t, outcome.sent)
			messages, rpcErr, outcome = f.read(t, reader, tree, true)
			require.Error(t, rpcErr)
			require.ErrorIs(t, outcome.err, managedread.ErrDenied)
			require.Empty(t, messages, "even a root-only probe must require membership")

			// Outgoing full-sync requests contain our root. The actual public
			// sender checks the acquired Peer, even if the caller supplies a
			// different, otherwise-valid member context.
			f.grant(t, f.reader)
			factory := synctree.NewRequestFactory(f.space.Id())
			outgoing, err := factory.CreateFullSyncRequest(foreign.ownerPeer.Id(), tree)
			require.NoError(t, err)
			before := foreign.sink.requests.Load()
			err = f.send(t, foreign, outgoing, reader.ownerPeer.Context())
			require.ErrorIs(t, err, managedread.ErrDenied)
			require.Equal(t, before, foreign.sink.requests.Load(), "root must not reach the foreign RPC endpoint")

			outgoing, err = factory.CreateFullSyncRequest(reader.ownerPeer.Id(), tree)
			require.NoError(t, err)
			require.NoError(t, f.send(t, reader, outgoing, f.ctx))
			captured := awaitManagedRead(t, f.ctx, reader.sink.received)
			var full treechangeproto.TreeSyncMessage
			require.NoError(t, full.UnmarshalVT(captured.Payload))
			require.True(t, proto.Equal(tree.Header(), full.RootChange), "original root bytes must be retained")

			// A policy-disabled original peer remains usable for encrypted
			// traffic but cannot receive managed bytes, even as a current reader.
			messages, rpcErr, outcome = f.read(t, legacy, tree, false)
			require.Error(t, rpcErr)
			require.ErrorIs(t, outcome.err, managedread.ErrPolicy)
			require.Empty(t, messages)

			messages, rpcErr, outcome = f.read(t, reader, tree, false)
			require.NoError(t, rpcErr)
			require.NoError(t, outcome.err)
			require.Greater(t, outcome.sent, 1, "real native response producer must split this raw body")
			assertManagedReadBodies(t, tree, changes, bodies, messages)

			// Revocation occurs after the FIRST actual response is written. A
			// later body batch is prepared by the original producer but denied
			// before the next transport handoff. Already admitted bytes are not
			// claimed to be recallable.
			f.rpc.afterSend = func(n int) error {
				if n == 1 {
					return f.changeMembership(f.reader, false)
				}
				return nil
			}
			messages, rpcErr, outcome = f.read(t, reader, tree, false)
			f.rpc.afterSend = nil
			require.Error(t, rpcErr)
			require.ErrorIs(t, outcome.err, managedread.ErrGeneration)
			require.Equal(t, 1, outcome.sent)
			require.Len(t, messages, 1)
			messages, rpcErr, outcome = f.read(t, reader, tree, false)
			require.Error(t, rpcErr)
			require.ErrorIs(t, outcome.err, managedread.ErrDenied)
			require.Empty(t, messages)
		})
	}

	t.Run("queue_revoke_regrant_retire_and_original_legacy", func(t *testing.T) {
		f := newManagedReadNativeFixture(t)
		managed, changes, _ := f.createTree(t, "itorah-managed-document-v1", false, 1)
		ordinary, _, _ := f.createTree(t, "original-encrypted-fixture", true, 1)
		f.grant(t, f.reader)
		connection := f.connect(t, f.reader, true)
		factory := synctree.NewRequestFactory(f.space.Id())
		pending, err := factory.CreateHeadUpdate(managed, "", changes)
		require.NoError(t, err)
		marker, err := factory.CreateHeadUpdate(ordinary, "", nil)
		require.NoError(t, err)
		queue := f.openQueue(t, connection)

		// The first ORIGINAL encrypted HeadUpdate is held at the real DRPC
		// send boundary. The managed update is already queued with its old
		// ACL generation before removal and a fresh signed re-add.
		queue.arm()
		require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
		awaitManagedRead(t, f.ctx, queue.entered)
		// A decoded or unknown-owner Tree envelope cannot be forwarded just
		// because it has valid wire bytes or inherited marshalling methods.
		pendingWire, err := pending.ProtoMessage()
		require.NoError(t, err)
		rawUpdate := &objectmessages.HeadUpdate{}
		require.NoError(t, rawUpdate.SetProtoMessage(pendingWire))
		unknownUpdate := &objectmessages.HeadUpdate{Meta: pending.Meta,
			Update: &managedReadUnknownHeadUpdate{InnerHeadUpdate: pending.Update}}
		require.NoError(t, queue.pool.Broadcast(f.ctx, rawUpdate, f.space.Id()))
		require.NoError(t, queue.pool.Broadcast(f.ctx, unknownUpdate, f.space.Id()))
		require.NoError(t, queue.pool.Broadcast(f.ctx, pending, f.space.Id()))
		f.revoke(t, f.reader)
		f.grant(t, f.reader)
		require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
		queue.release()
		require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId)
		require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId,
			"the following real native message proves the old managed queue item was skipped, not merely delayed")

		fresh, err := factory.CreateHeadUpdate(managed, "", changes)
		require.NoError(t, err)
		require.NoError(t, queue.pool.Broadcast(f.ctx, fresh, f.space.Id()))
		freshWire := queue.recv(t)
		require.Equal(t, managed.Id(), freshWire.ObjectId)
		var native treechangeproto.TreeSyncMessage
		require.NoError(t, native.UnmarshalVT(freshWire.Payload))
		require.True(t, proto.Equal(managed.Header(), native.RootChange))
		require.True(t, proto.Equal(changes[0], native.GetContent().GetHeadUpdate().Changes[0]))

		// A queued message cannot outlive its ORIGINAL owning SyncTree.
		queue.arm()
		require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
		awaitManagedRead(t, f.ctx, queue.entered)
		require.NoError(t, queue.pool.Broadcast(f.ctx, fresh, f.space.Id()))
		require.NoError(t, managed.Close())
		require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
		queue.release()
		require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId)
		require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId)
	})

	t.Run("owner_classification_and_original_encrypted_policy_disabled", func(t *testing.T) {
		f := newManagedReadNativeFixture(t)
		managed, _, _ := f.createTree(t, "itorah-managed-source-document-v1", false, 1)
		ordinary, changes, bodies := f.createTree(t, "original-encrypted-fixture", true, 1)
		legacy := f.connect(t, f.foreign, false)
		messages, rpcErr, outcome := f.read(t, legacy, ordinary, false)
		require.NoError(t, rpcErr)
		require.NoError(t, outcome.err)
		assertManagedReadBodies(t, ordinary, changes, bodies, messages)
		var raw treechangeproto.RawTreeChange
		require.NoError(t, raw.UnmarshalVT(changes[0].RawChange))
		var encrypted treechangeproto.TreeChange
		require.NoError(t, encrypted.UnmarshalVT(raw.Payload))
		require.NotEmpty(t, encrypted.ReadKeyId)
		require.False(t, bytes.Contains(changes[0].RawChange, bodies[0]), "the compatibility fixture really is encrypted")

		// Received bytes, unknown inner owners, missing native owners and
		// unknown reserved managed classes never acquire send authority.
		request := synctree.NewRequest(legacy.ownerPeer.Id(), f.space.Id(), managed.Id(), nil, nil, managed.Header())
		require.ErrorIs(t, f.send(t, legacy, request, f.ctx), synctree.ErrManagedReadClassification)
		wire, err := request.Proto()
		require.NoError(t, err)
		parsed := wire.(*spacesyncproto.ObjectSyncMessage)
		rawRequest := objectmessages.NewByteRequest(legacy.ownerPeer.Id(), parsed.SpaceId, parsed.ObjectId, parsed.Payload)
		require.ErrorIs(t, f.send(t, legacy, rawRequest, f.ctx), objectmessages.ErrRequestSendOwnerUnavailable)
		unknownRequest := objectmessages.NewRequest(legacy.ownerPeer.Id(), f.space.Id(), managed.Id(), &managedReadUnknownRequest{})
		require.ErrorIs(t, f.send(t, legacy, unknownRequest, f.ctx), objectmessages.ErrRequestSendOwnerUnavailable)
		require.Zero(t, legacy.sink.requests.Load())

		bare, err := objecttree.BuildObjectTree(managed.Storage(), f.acl)
		require.NoError(t, err)
		_, err = synctree.NewRequestFactory(f.space.Id()).CreateHeadUpdate(bare, "", nil)
		require.ErrorIs(t, err, synctree.ErrManagedReadClassification)
		require.NoError(t, bare.Close())
		badRoot := f.root(t, "itorah-managed-future-unrecognized", false, f.space.Id())
		_, err = f.buildTree(badRoot)
		require.ErrorIs(t, err, synctree.ErrManagedReadClassification)
		badScope := f.root(t, "itorah-managed-document-v1", false, "different-synthetic-space")
		_, err = f.buildTree(badScope)
		require.ErrorIs(t, err, synctree.ErrManagedReadClassification)
		corrupt := proto.Clone(managed.Header()).(*treechangeproto.RawTreeChangeWithId)
		corrupt.RawChange = append(corrupt.RawChange, 0xff)
		_, err = f.buildTree(corrupt)
		require.ErrorIs(t, err, objecttree.ErrIncorrectCid, "the original stored-root CID validator still owns authenticity")
		// Original signed/derived root validation allowed missing or
		// historically different SpaceId metadata outside managed classes.
		// Only the explicit managed classes receive the stronger new rule.
		for _, derived := range []bool{false, true} {
			legacyRoot := f.root(t, "original-legacy-root", derived, "")
			legacyTree, err := f.buildTree(legacyRoot)
			require.NoError(t, err)
			f.trees = append(f.trees, legacyTree)
			legacyUpdate, err := synctree.NewRequestFactory(f.space.Id()).CreateHeadUpdate(legacyTree, "", nil)
			require.NoError(t, err)
			require.NoError(t, legacyUpdate.CheckPeerSend(context.Background()))
		}
	})
}

type managedReadNativeFixture struct {
	ctx                    context.Context
	owner, reader, foreign *accountdata.AccountKeys
	space                  spacestorage.SpaceStorage
	acl                    list.AclList
	rpc                    *managedReadRPC
	trees                  []synctree.SyncTree
}

func newManagedReadNativeFixture(t *testing.T) *managedReadNativeFixture {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	t.Cleanup(cancel)
	owner, err := accountdata.NewRandom()
	require.NoError(t, err)
	reader, err := accountdata.NewRandom()
	require.NoError(t, err)
	foreign, err := accountdata.NewRandom()
	require.NoError(t, err)
	master, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
		SigningKey: owner.SignKey, SpaceType: "synthetic-managed-network-fence", MasterKey: master,
		ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("synthetic-owner"),
	})
	require.NoError(t, err)
	require.NoError(t, spacepayloads.ValidateSpaceStorageCreatePayload(payload))
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "original-native.db"), nil)
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	space, err := spacestorage.Create(ctx, db, payload)
	require.NoError(t, err)
	aclStorage, err := space.AclStorage()
	require.NoError(t, err)
	acl, err := list.BuildAclListWithIdentity(owner, aclStorage, recordverifier.NewValidateFull())
	require.NoError(t, err)
	f := &managedReadNativeFixture{ctx: ctx, owner: owner, reader: reader, foreign: foreign, space: space, acl: acl}
	f.rpc = &managedReadRPC{spaceID: space.Id(), trees: make(map[string]synctree.SyncTree), outcomes: make(chan managedReadOutcome, 32)}
	t.Cleanup(func() {
		for _, tr := range f.trees {
			_ = tr.Close()
		}
		require.NoError(t, acl.Close(context.Background()))
	})
	return f
}

func (f *managedReadNativeFixture) root(t *testing.T, class string, derived bool, spaceID string) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	builder := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), nil)
	var raw *treechangeproto.RawTreeChangeWithId
	var err error
	if derived {
		_, raw, err = builder.BuildDerivedRoot(objecttree.InitialDerivedContent{SpaceId: spaceID, ChangeType: class,
			ChangePayload: []byte("synthetic-root-class-routing-only"), ParentId: spaceID})
	} else {
		_, raw, err = builder.BuildRoot(objecttree.InitialContent{AclHeadId: f.acl.Head().Id, PrivKey: f.owner.SignKey,
			SpaceId: spaceID, ChangeType: class, ChangePayload: []byte("synthetic-root-class-routing-only"), Timestamp: 1})
	}
	require.NoError(t, err)
	return raw
}

func (f *managedReadNativeFixture) buildTree(raw *treechangeproto.RawTreeChangeWithId) (synctree.SyncTree, error) {
	_, err := f.space.CreateTreeStorage(f.ctx, treestorage.TreeStorageCreatePayload{RootRawChange: raw})
	if err != nil {
		return nil, err
	}
	return synctree.BuildSyncTreeOrGetRemote(f.ctx, raw.Id, synctree.BuildDeps{
		SpaceId: f.space.Id(), SpaceStorage: f.space, AclList: f.acl, BuildObjectTree: objecttree.BuildObjectTree,
		SyncClient: &managedReadNoNetworkClient{RequestFactory: synctree.NewRequestFactory(f.space.Id())},
		SyncStatus: syncstatus.NewNoOpSyncStatus(), OnClose: func(string) {},
	})
}

func (f *managedReadNativeFixture) createTree(t *testing.T, class string, encrypted bool, count int) (synctree.SyncTree, []*treechangeproto.RawTreeChangeWithId, [][]byte) {
	t.Helper()
	tr, err := f.buildTree(f.root(t, class, class == "itorah-managed-source-document-v1", f.space.Id()))
	require.NoError(t, err)
	f.trees = append(f.trees, tr)
	f.rpc.trees[tr.Id()] = tr
	var changes []*treechangeproto.RawTreeChangeWithId
	var bodies [][]byte
	for n := 0; n < count; n++ {
		body := make([]byte, 786433)
		_, err = rand.Read(body)
		require.NoError(t, err)
		copy(body, []byte(fmt.Sprintf("synthetic-native-inline-asset-bytes/%d/", n)))
		tr.Lock()
		result, addErr := tr.AddContent(f.ctx, objecttree.SignableChangeContent{Data: body, Key: f.owner.SignKey,
			DataType: "managed_document_assets", ShouldBeEncrypted: encrypted, Timestamp: int64(n + 2)})
		tr.Unlock()
		require.NoError(t, addErr)
		changes = append(changes, result.RawChanges()...)
		bodies = append(bodies, body)
	}
	return tr, changes, bodies
}

func (f *managedReadNativeFixture) changeMembership(keys *accountdata.AccountKeys, add bool) error {
	f.acl.Lock()
	defer f.acl.Unlock()
	if add {
		raw, err := f.acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{
			Identity: keys.SignKey.GetPublic(), Permissions: list.AclPermissionsReader, Metadata: []byte("synthetic-reader"),
		}}})
		if err != nil {
			return err
		}
		return f.acl.AddRawRecord(listtest.WrapAclRecord(raw))
	}
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	if err != nil {
		return err
	}
	raw, err := f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
		Identities: []crypto.PubKey{keys.SignKey.GetPublic()},
		Change:     list.ReadKeyChangePayload{MetadataKey: metadata, ReadKey: crypto.NewAES()},
	})
	if err != nil {
		return err
	}
	return f.acl.AddRawRecord(listtest.WrapAclRecord(raw))
}

func (f *managedReadNativeFixture) grant(t *testing.T, keys *accountdata.AccountKeys) {
	t.Helper()
	require.NoError(t, f.changeMembership(keys, true))
}
func (f *managedReadNativeFixture) revoke(t *testing.T, keys *accountdata.AccountKeys) {
	t.Helper()
	require.NoError(t, f.changeMembership(keys, false))
}

type managedReadNoNetworkClient struct{ synctree.RequestFactory }

func (*managedReadNoNetworkClient) Broadcast(context.Context, *objectmessages.HeadUpdate) error {
	return nil
}
func (*managedReadNoNetworkClient) QueueRequest(context.Context, syncdeps.Request) error {
	return errors.New("unexpected automatic request")
}
func (*managedReadNoNetworkClient) SendTreeRequest(context.Context, syncdeps.Request, syncdeps.ResponseCollector) error {
	return errors.New("unexpected automatic remote fetch")
}

type managedReadSecureConfig struct{ enabled bool }

func (*managedReadSecureConfig) Init(*app.App) error { return nil }
func (*managedReadSecureConfig) Name() string        { return "config" }
func (c *managedReadSecureConfig) GetSecureService() secureservice.Config {
	return secureservice.Config{AdvertiseManagedReadPolicy: c.enabled}
}

func newManagedReadSecureService(t *testing.T, keys *accountdata.AccountKeys, enabled bool) secureservice.StreamSecureService {
	t.Helper()
	ctrl := gomock.NewController(t)
	nodes := mock_nodeconf.NewMockService(ctrl)
	nodes.EXPECT().Name().Return(nodeconf.CName).AnyTimes()
	nodes.EXPECT().Init(gomock.Any()).Return(nil)
	nodes.EXPECT().Run(gomock.Any()).Return(nil)
	nodes.EXPECT().Close(gomock.Any()).Return(nil)
	// No configured node role is granted in this local-account fixture.
	// Actual ACL membership comes only from the original signed native list.
	nodes.EXPECT().NodeTypes(gomock.Any()).Return([]nodeconf.NodeType(nil)).AnyTimes()
	svc := secureservice.New()
	a := new(app.App)
	a.Register(accounttest.NewWithAcc(keys)).Register(&managedReadSecureConfig{enabled}).Register(nodes).Register(svc)
	require.NoError(t, a.Start(context.Background()))
	t.Cleanup(func() { require.NoError(t, a.Close(context.Background())) })
	stream, ok := svc.(secureservice.StreamSecureService)
	require.True(t, ok)
	return stream
}

type managedReadTLSResult struct {
	ctx  context.Context
	conn net.Conn
	err  error
}
type managedReadConnection struct {
	ownerPeer, remotePeer peer.Peer
	sink                  *managedReadSink
}

func (f *managedReadNativeFixture) connect(t *testing.T, remoteKeys *accountdata.AccountKeys, remotePolicy bool) *managedReadConnection {
	t.Helper()
	server := newManagedReadSecureService(t, f.owner, true)
	client := newManagedReadSecureService(t, remoteKeys, remotePolicy)
	rawServer, rawClient := net.Pipe()
	t.Cleanup(func() { _ = rawServer.Close(); _ = rawClient.Close() })
	require.NoError(t, rawServer.SetDeadline(time.Now().Add(10*time.Second)))
	require.NoError(t, rawClient.SetDeadline(time.Now().Add(10*time.Second)))
	handshakeCtx, cancel := context.WithTimeout(f.ctx, 10*time.Second)
	defer cancel()
	done := make(chan managedReadTLSResult, 1)
	go func() {
		ctx, conn, err := server.SecureInboundTransport(handshakeCtx, rawServer)
		done <- managedReadTLSResult{ctx, conn, err}
	}()
	clientCtx, clientConn, err := client.SecureOutboundTransport(handshakeCtx, rawClient)
	require.NoError(t, err)
	accepted := awaitManagedRead(t, f.ctx, done)
	require.NoError(t, accepted.err)
	require.NoError(t, rawServer.SetDeadline(time.Time{}))
	require.NoError(t, rawClient.SetDeadline(time.Time{}))
	cancel()
	_, ok := secureservice.CtxManagedReadPolicy(accepted.ctx)
	require.Equal(t, remotePolicy, ok)
	_, ok = secureservice.CtxManagedReadPolicy(clientCtx)
	require.Equal(t, remotePolicy, ok)
	serverUsage := connutil.NewLastUsageConn(accepted.conn)
	clientUsage := connutil.NewLastUsageConn(clientConn)
	config := stdlibyamux.DefaultConfig()
	config.EnableKeepAlive = false
	config.LogOutput = io.Discard
	serverSession, err := stdlibyamux.Server(serverUsage, config)
	require.NoError(t, err)
	clientSession, err := stdlibyamux.Client(clientUsage, config)
	require.NoError(t, err)
	serverRPC := rpctest.NewTestServer()
	require.NoError(t, spacesyncproto.DRPCRegisterSpaceSync(serverRPC, f.rpc))
	sink := &managedReadSink{received: make(chan *spacesyncproto.ObjectSyncMessage, 16)}
	clientRPC := rpctest.NewTestServer()
	require.NoError(t, spacesyncproto.DRPCRegisterSpaceSync(clientRPC, sink))
	serverMulti := nativeyamux.NewMultiConn(accepted.ctx, serverUsage, "synthetic-reader", serverSession)
	clientMulti := nativeyamux.NewMultiConn(clientCtx, clientUsage, "synthetic-owner", clientSession)
	ownerPeer, err := peer.NewPeer(serverMulti, serverRPC)
	require.NoError(t, err)
	remotePeer, err := peer.NewPeer(clientMulti, clientRPC)
	require.NoError(t, err)
	t.Cleanup(func() {
		// Retire the pipe before closing TLS so a net.Pipe close_notify cannot
		// wait for an idle test reader. This is fixture-owned connection only.
		_ = rawServer.Close()
		_ = rawClient.Close()
		_ = ownerPeer.Close()
		_ = remotePeer.Close()
		_ = accepted.conn.Close()
		_ = clientConn.Close()
	})
	return &managedReadConnection{ownerPeer, remotePeer, sink}
}

type managedReadSink struct {
	spacesyncproto.DRPCSpaceSyncUnimplementedServer
	requests atomic.Int32
	received chan *spacesyncproto.ObjectSyncMessage
}

func (s *managedReadSink) ObjectSyncRequestStream(msg *spacesyncproto.ObjectSyncMessage, stream spacesyncproto.DRPCSpaceSync_ObjectSyncRequestStreamStream) error {
	s.requests.Add(1)
	s.received <- proto.Clone(msg).(*spacesyncproto.ObjectSyncMessage)
	return nil
}

type managedReadOutcome struct {
	sent int
	err  error
}
type managedReadRPC struct {
	spacesyncproto.DRPCSpaceSyncUnimplementedServer
	spaceID   string
	trees     map[string]synctree.SyncTree
	outcomes  chan managedReadOutcome
	afterSend func(int) error
	queue     *managedReadQueue
}

func (r *managedReadRPC) ObjectSyncRequestStream(msg *spacesyncproto.ObjectSyncMessage, stream spacesyncproto.DRPCSpaceSync_ObjectSyncRequestStreamStream) error {
	result := managedReadOutcome{}
	defer func() { r.outcomes <- result }()
	tr := r.trees[msg.ObjectId]
	if tr == nil || msg.SpaceId != r.spaceID {
		result.err = errors.New("native fixture object not found")
		return result.err
	}
	peerID, err := peer.CtxPeerId(stream.Context())
	if err != nil {
		result.err = err
		return err
	}
	request := objectmessages.NewByteRequest(peerID, msg.SpaceId, msg.ObjectId, msg.Payload)
	_, result.err = tr.HandleStreamRequest(stream.Context(), request, managedReadQueueSize{}, func(response proto.Message) error {
		if err := stream.Send(response.(*spacesyncproto.ObjectSyncMessage)); err != nil {
			return err
		}
		result.sent++
		if r.afterSend != nil {
			return r.afterSend(result.sent)
		}
		return nil
	})
	return result.err
}
func (r *managedReadRPC) ObjectSyncStream(stream spacesyncproto.DRPCSpaceSync_ObjectSyncStreamStream) error {
	if r.queue == nil {
		return errors.New("native fixture queue not opened")
	}
	wrapped := &managedReadHeldStream{Stream: stream, queue: r.queue}
	close(r.queue.opened)
	return r.queue.pool.ReadStream(wrapped, 32, r.spaceID)
}

type managedReadQueueSize struct{}

func (managedReadQueueSize) UpdateQueueSize(uint64, int, bool) {}

func (f *managedReadNativeFixture) read(t *testing.T, c *managedReadConnection, tr synctree.SyncTree, probe bool) ([]*spacesyncproto.ObjectSyncMessage, error, managedReadOutcome) {
	t.Helper()
	request := synctree.NewRequest(c.remotePeer.Id(), f.space.Id(), tr.Id(), nil, nil, nil)
	if probe {
		request = synctree.NewProbeRequest(c.remotePeer.Id(), f.space.Id(), tr.Id())
	}
	wire, err := request.Proto()
	require.NoError(t, err)
	var messages []*spacesyncproto.ObjectSyncMessage
	err = c.remotePeer.DoDrpc(f.ctx, func(conn drpc.Conn) error {
		stream, err := spacesyncproto.NewDRPCSpaceSyncClient(conn).ObjectSyncRequestStream(f.ctx, wire.(*spacesyncproto.ObjectSyncMessage))
		if err != nil {
			return err
		}
		defer stream.Close()
		for {
			message, err := stream.Recv()
			if errors.Is(err, io.EOF) {
				return nil
			}
			if err != nil {
				return err
			}
			messages = append(messages, message)
		}
	})
	return messages, err, awaitManagedRead(t, f.ctx, f.rpc.outcomes)
}

func (f *managedReadNativeFixture) send(t *testing.T, c *managedReadConnection, request syncdeps.Request, caller context.Context) error {
	t.Helper()
	pool := rpctest.NewTestPool()
	require.NoError(t, pool.AddPeer(f.ctx, c.ownerPeer))
	sender := &objectSync{spaceId: f.space.Id(), pool: pool}
	return sender.SendStreamRequest(caller, request, func(stream drpc.Stream) error {
		defer stream.Close()
		message := &objectmessages.HeadUpdate{}
		err := stream.MsgRecv(message, nil)
		if errors.Is(err, io.EOF) {
			return nil
		}
		return err
	})
}

func assertManagedReadBodies(t *testing.T, tr synctree.SyncTree, expected []*treechangeproto.RawTreeChangeWithId, bodies [][]byte, messages []*spacesyncproto.ObjectSyncMessage) {
	t.Helper()
	actual := map[string]*treechangeproto.RawTreeChangeWithId{}
	for _, message := range messages {
		require.Equal(t, tr.Id(), message.ObjectId)
		var content treechangeproto.TreeSyncMessage
		require.NoError(t, content.UnmarshalVT(message.Payload))
		require.True(t, proto.Equal(tr.Header(), content.RootChange))
		for _, change := range content.GetContent().GetFullSyncResponse().Changes {
			actual[change.Id] = change
		}
	}
	// The original loader includes the common root in its first batch, in
	// addition to the RootChange header. Keep and verify that native shape.
	require.True(t, proto.Equal(tr.Header(), actual[tr.Id()]))
	delete(actual, tr.Id())
	require.Len(t, actual, len(expected))
	for i, change := range expected {
		require.True(t, proto.Equal(change, actual[change.Id]), "signed native change %d changed in transit", i)
		decoded, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tr.Header()).Unmarshall(change, true)
		require.NoError(t, err)
		if decoded.ReadKeyId == "" {
			require.True(t, bytes.Equal(bodies[i], decoded.Data), "inline native body must survive exactly")
		}
	}
}

type managedReadUnknownRequest struct{}

func (*managedReadUnknownRequest) Marshall() ([]byte, error) {
	return nil, errors.New("unknown owner must be refused before marshal")
}
func (*managedReadUnknownRequest) MsgSize() uint64 { return 0 }

type managedReadUnknownHeadUpdate struct{ objectmessages.InnerHeadUpdate }

func awaitManagedRead[T any](t *testing.T, ctx context.Context, values <-chan T) T {
	t.Helper()
	select {
	case value := <-values:
		return value
	case <-ctx.Done():
		t.Fatal("original native fence fixture exceeded deadline: ", ctx.Err())
		var zero T
		return zero
	}
}

// The barrier wraps only the actual DRPC send. It does not change a native
// message, peer context, guard, queue or serialization. A following original
// encrypted native message is the positive witness that the queue advanced.
type managedReadQueue struct {
	ctx      context.Context
	pool     streampool.StreamPool
	client   spacesyncproto.DRPCSpaceSync_ObjectSyncStreamClient
	opened   chan struct{}
	mu       sync.Mutex
	armed    bool
	entered  chan struct{}
	released chan struct{}
}

func (q *managedReadQueue) arm() {
	q.mu.Lock()
	defer q.mu.Unlock()
	q.armed = true
	q.entered = make(chan struct{})
	q.released = make(chan struct{})
}

func (q *managedReadQueue) release() {
	q.mu.Lock()
	defer q.mu.Unlock()
	select {
	case <-q.released:
	default:
		close(q.released)
	}
}

func (q *managedReadQueue) recv(t *testing.T) *spacesyncproto.ObjectSyncMessage {
	t.Helper()
	message, err := q.client.Recv()
	require.NoError(t, err)
	return message
}

type managedReadHeldStream struct {
	drpc.Stream
	queue *managedReadQueue
}

func (s *managedReadHeldStream) MsgSend(message drpc.Message, encoding drpc.Encoding) error {
	s.queue.mu.Lock()
	armed := s.queue.armed
	entered, released := s.queue.entered, s.queue.released
	if armed {
		s.queue.armed = false
	}
	s.queue.mu.Unlock()
	if armed {
		close(entered)
		select {
		case <-released:
		case <-s.Context().Done():
			return s.Context().Err()
		}
	}
	return s.Stream.MsgSend(message, encoding)
}

type managedReadQueueHandler struct{}

func (*managedReadQueueHandler) Init(*app.App) error          { return nil }
func (*managedReadQueueHandler) Name() string                 { return "synthetic.managed-read-queue" }
func (*managedReadQueueHandler) NewReadMessage() drpc.Message { return &objectmessages.HeadUpdate{} }
func (*managedReadQueueHandler) HandleMessage(context.Context, string, drpc.Message) error {
	return nil
}
func (*managedReadQueueHandler) OpenStream(context.Context, peer.Peer) (drpc.Stream, []string, int, error) {
	return nil, nil, 0, errors.New("this fixture uses the original incoming DRPC stream")
}

func (f *managedReadNativeFixture) openQueue(t *testing.T, c *managedReadConnection) *managedReadQueue {
	t.Helper()
	q := &managedReadQueue{ctx: f.ctx, opened: make(chan struct{})}
	q.pool = streampool.NewStreamPool(&managedReadQueueHandler{}, streampool.StreamConfig{SendQueueSize: 32, DialQueueWorkers: 1, DialQueueSize: 1})
	require.NoError(t, q.pool.Run(f.ctx))
	f.rpc.queue = q
	conn, err := c.remotePeer.AcquireDrpcConn(f.ctx)
	require.NoError(t, err)
	q.client, err = spacesyncproto.NewDRPCSpaceSyncClient(conn).ObjectSyncStream(f.ctx)
	require.NoError(t, err)
	// Force the original RPC stream to be visible to the server before
	// waiting for its routing registration. The handler ignores this ordinary
	// subscription-free control input; no capability or ACL is added by it.
	require.NoError(t, q.client.Send(&spacesyncproto.ObjectSyncMessage{}))
	awaitManagedRead(t, f.ctx, q.opened)
	require.Eventually(t, func() bool { return len(q.pool.Streams(f.space.Id())) == 1 }, 3*time.Second, time.Millisecond)
	t.Cleanup(func() {
		q.mu.Lock()
		released := q.released
		q.mu.Unlock()
		if released != nil {
			q.release()
		}
		_ = q.client.Close()
		c.remotePeer.ReleaseDrpcConn(context.Background(), conn)
		require.NoError(t, q.pool.Close(context.Background()))
	})
	return q
}
