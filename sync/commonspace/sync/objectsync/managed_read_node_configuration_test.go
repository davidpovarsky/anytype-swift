package objectsync

import (
	"bytes"
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"net"
	"slices"
	"sync"
	"testing"
	"time"

	stdlibyamux "github.com/hashicorp/yamux"
	"github.com/stretchr/testify/require"
	"google.golang.org/protobuf/proto"

	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/managedread"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacesyncproto"
	"github.com/anyproto/any-sync/commonspace/syncstatus"
	"github.com/anyproto/any-sync/net/connutil"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/rpc/rpctest"
	"github.com/anyproto/any-sync/net/secureservice"
	nativeyamux "github.com/anyproto/any-sync/net/transport/yamux"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/testutil/accounttest"
)

// This separate cohort exercises the live ORIGINAL NodeConf Service and ring.
// Its synthetic configurations enter through the public Source/Store/update
// flow; no NodeTypes/NodeIds answer, service setter, principal or policy is
// fabricated. It does not prove a live coordinator's authenticated delivery.
func TestManagedTreeNativeNodeConfigurationFences(t *testing.T) {
	f := newManagedReadNativeFixture(t)
	initial := nodeconf.Configuration{Id: "synthetic-managed-node-revision-1", NetworkId: "synthetic-managed-node-network", Epoch: 1}
	nodeKeys := make(map[string]*accountdata.AccountKeys)
	for range 4 {
		keys, err := accountdata.NewRandom()
		require.NoError(t, err)
		nodeKeys[keys.PeerId] = keys
		initial.Nodes = append(initial.Nodes, nodeconf.Node{PeerId: keys.PeerId, Types: []nodeconf.NodeType{nodeconf.NodeTypeTree}})
	}
	initial.Nodes = append(initial.Nodes, nodeconf.Node{PeerId: f.reader.PeerId, Types: []nodeconf.NodeType{nodeconf.NodeTypeCoordinator}})
	owner := newManagedNodeNetwork(t, f.owner, initial, true)
	responsibleIDs := owner.nodes.NodeIds(f.space.Id())
	require.Len(t, responsibleIDs, nodeconf.ReplicationFactor)
	var responsible, otherTree *accountdata.AccountKeys
	for _, n := range initial.Nodes {
		if !n.HasType(nodeconf.NodeTypeTree) {
			continue
		}
		if slices.Contains(responsibleIDs, n.PeerId) {
			if responsible == nil {
				responsible = nodeKeys[n.PeerId]
			}
		} else {
			otherTree = nodeKeys[n.PeerId]
		}
	}
	require.NotNil(t, responsible)
	require.NotNil(t, otherTree, "original RF=3 ring must exclude one of the four Tree nodes")
	f.acl.RLock()
	aclHead := f.acl.Head().Id
	var initialNoPermissions []bool
	for _, keys := range []*accountdata.AccountKeys{responsible, otherTree, f.reader} {
		initialNoPermissions = append(initialNoPermissions, f.acl.AclState().Permissions(keys.SignKey.GetPublic()).NoPermissions())
	}
	f.acl.RUnlock()
	for _, denied := range initialNoPermissions {
		require.True(t, denied)
	}

	tr, changes, bodies := createManagedNodeTree(t, f, owner.nodes)
	ordinary, _, _ := f.createTree(t, "original-encrypted-node-marker", true, 1)
	allowed := connectManagedNodeNetwork(t, f, owner, newManagedNodeNetwork(t, responsible, initial, true))
	unassigned := connectManagedNodeNetwork(t, f, owner, newManagedNodeNetwork(t, otherTree, initial, true))
	otherRole := connectManagedNodeNetwork(t, f, owner, newManagedNodeNetwork(t, f.reader, initial, true))
	legacy := connectManagedNodeNetwork(t, f, owner, newManagedNodeNetwork(t, responsible, initial, false))
	identity, err := peer.CtxPubKey(allowed.ownerPeer.Context())
	require.NoError(t, err)
	require.Equal(t, responsible.SignKey.GetPublic().Account(), identity.Account())
	require.Equal(t, responsible.PeerId, allowed.ownerPeer.Id())
	require.NoError(t, managedread.CheckCurrent(allowed.ownerPeer.Context(), f.space.Id(), f.acl, owner.nodes))

	// Role alone and authenticated account alone are insufficient. A stock
	// configured responsible node without the exact bilateral policy fails too.
	for _, c := range []*managedReadConnection{unassigned, otherRole} {
		messages, rpcErr, outcome := f.read(t, c, tr, false)
		require.Error(t, rpcErr)
		require.ErrorIs(t, outcome.err, managedread.ErrDenied)
		require.Empty(t, messages)
		require.Zero(t, outcome.sent)
	}
	messages, rpcErr, outcome := f.read(t, legacy, tr, false)
	require.Error(t, rpcErr)
	require.ErrorIs(t, outcome.err, managedread.ErrPolicy)
	require.Empty(t, messages)
	messages, rpcErr, outcome = f.read(t, allowed, tr, false)
	require.NoError(t, rpcErr)
	require.NoError(t, outcome.err)
	require.Greater(t, outcome.sent, 1)
	assertManagedReadBodies(t, tr, changes, bodies, messages)

	factory := synctree.NewRequestFactory(f.space.Id())
	request, err := factory.CreateFullSyncRequest(unassigned.ownerPeer.Id(), tr)
	require.NoError(t, err)
	require.ErrorIs(t, f.send(t, unassigned, request, allowed.ownerPeer.Context()), managedread.ErrDenied)
	require.Zero(t, unassigned.sink.requests.Load())
	request, err = factory.CreateFullSyncRequest(allowed.ownerPeer.Id(), tr)
	require.NoError(t, err)
	require.NoError(t, f.send(t, allowed, request, f.ctx))
	wire := awaitManagedRead(t, f.ctx, allowed.sink.received)
	var received treechangeproto.TreeSyncMessage
	require.NoError(t, received.UnmarshalVT(wire.Payload))
	require.True(t, proto.Equal(tr.Header(), received.RootChange))

	pending, err := factory.CreateHeadUpdate(tr, "", changes)
	require.NoError(t, err)
	marker, err := factory.CreateHeadUpdate(ordinary, "", nil)
	require.NoError(t, err)
	queue := f.openQueue(t, allowed)
	queue.arm()
	require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
	awaitManagedRead(t, f.ctx, queue.entered)
	require.NoError(t, queue.pool.Broadcast(f.ctx, pending, f.space.Id()))
	removed := managedNodeRevision(initial, 2, responsible.PeerId, false)
	require.NoError(t, owner.publishAndObserve(f.ctx, removed))
	require.NotContains(t, owner.nodes.NodeTypes(responsible.PeerId), nodeconf.NodeTypeTree)
	require.NotContains(t, owner.nodes.NodeIds(f.space.Id()), responsible.PeerId)
	require.ErrorIs(t, pending.CheckPeerSend(allowed.ownerPeer.Context()), managedread.ErrGeneration)
	require.ErrorIs(t, managedread.CheckCurrent(allowed.ownerPeer.Context(), f.space.Id(), f.acl, owner.nodes), managedread.ErrDenied)
	freshDenied, err := factory.CreateHeadUpdate(tr, "", changes)
	require.NoError(t, err)
	require.ErrorIs(t, freshDenied.CheckPeerSend(allowed.ownerPeer.Context()), managedread.ErrDenied)
	messages, rpcErr, outcome = f.read(t, allowed, tr, false)
	require.Error(t, rpcErr)
	require.ErrorIs(t, outcome.err, managedread.ErrDenied)
	require.Empty(t, messages)
	require.NoError(t, queue.pool.Broadcast(f.ctx, marker, f.space.Id()))
	queue.release()
	require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId)
	require.Equal(t, ordinary.Id(), queue.recv(t).ObjectId, "following native marker proves the old queue item was refused")

	// A new original configuration can restore responsibility, but cannot
	// revive a permit captured before removal or a different configuration.
	restored := managedNodeRevision(initial, 3, responsible.PeerId, true)
	require.NoError(t, owner.publishAndObserve(f.ctx, restored))
	require.Contains(t, owner.nodes.NodeIds(f.space.Id()), responsible.PeerId)
	require.ErrorIs(t, pending.CheckPeerSend(allowed.ownerPeer.Context()), managedread.ErrGeneration)
	require.ErrorIs(t, freshDenied.CheckPeerSend(allowed.ownerPeer.Context()), managedread.ErrGeneration)
	fresh, err := factory.CreateHeadUpdate(tr, "", changes)
	require.NoError(t, err)
	require.NoError(t, queue.pool.Broadcast(f.ctx, fresh, f.space.Id()))
	freshWire := queue.recv(t)
	require.Equal(t, tr.Id(), freshWire.ObjectId)
	require.NoError(t, received.UnmarshalVT(freshWire.Payload))
	require.True(t, proto.Equal(changes[0], received.GetContent().GetHeadUpdate().Changes[0]))

	// The live Service pointer is also consulted between actual native body
	// batches. The original public source/store update completes while the
	// first response has been handed off, before the next send admission.
	f.rpc.afterSend = func(n int) error {
		if n == 1 {
			return owner.publishAndObserve(f.ctx, managedNodeRevision(initial, 4, responsible.PeerId, false))
		}
		return nil
	}
	messages, rpcErr, outcome = f.read(t, allowed, tr, false)
	f.rpc.afterSend = nil
	require.Error(t, rpcErr)
	require.ErrorIs(t, outcome.err, managedread.ErrGeneration)
	require.Equal(t, 1, outcome.sent)
	require.Len(t, messages, 1)
	require.ErrorIs(t, fresh.CheckPeerSend(allowed.ownerPeer.Context()), managedread.ErrGeneration)
	require.Equal(t, []uint64{2, 3, 4}, owner.store.savedEpochs())
	f.acl.RLock()
	finalACLHead := f.acl.Head().Id
	stillNoPermissions := f.acl.AclState().Permissions(responsible.SignKey.GetPublic()).NoPermissions()
	f.acl.RUnlock()
	require.Equal(t, aclHead, finalACLHead, "only original configuration changed; no ACL grant manufactured this authority")
	require.True(t, stillNoPermissions)
}

type managedNodeConfig struct {
	initial nodeconf.Configuration
	policy  bool
}

func (*managedNodeConfig) Init(*app.App) error { return nil }
func (*managedNodeConfig) Name() string        { return "config" }
func (c *managedNodeConfig) GetNodeConf() nodeconf.Configuration {
	return cloneManagedNodeConfiguration(c.initial)
}
func (*managedNodeConfig) GetNodeConfUpdateInterval() int { return 1 }
func (c *managedNodeConfig) GetSecureService() secureservice.Config {
	return secureservice.Config{AdvertiseManagedReadPolicy: c.policy}
}
func (*managedNodeConfig) IsNetworkNeedsUpdate(ctx context.Context) (bool, error) {
	return false, ctx.Err()
}

type managedNodeSource struct {
	mu   sync.Mutex
	next nodeconf.Configuration
}

func (*managedNodeSource) Init(*app.App) error { return nil }
func (*managedNodeSource) Name() string        { return nodeconf.CNameSource }
func (s *managedNodeSource) GetLast(ctx context.Context, current string) (nodeconf.Configuration, error) {
	if err := ctx.Err(); err != nil {
		return nodeconf.Configuration{}, err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if current == s.next.Id {
		return nodeconf.Configuration{}, nodeconf.ErrConfigurationNotChanged
	}
	return cloneManagedNodeConfiguration(s.next), nil
}
func (s *managedNodeSource) publish(c nodeconf.Configuration) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.next = cloneManagedNodeConfiguration(c)
}

type managedNodeStore struct {
	mu    sync.Mutex
	saved []nodeconf.Configuration
}

func (*managedNodeStore) Init(*app.App) error { return nil }
func (*managedNodeStore) Name() string        { return nodeconf.CNameStore }
func (s *managedNodeStore) GetLast(ctx context.Context, network string) (nodeconf.Configuration, error) {
	if err := ctx.Err(); err != nil {
		return nodeconf.Configuration{}, err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if len(s.saved) == 0 || s.saved[len(s.saved)-1].NetworkId != network {
		return nodeconf.Configuration{}, nodeconf.ErrConfigurationNotFound
	}
	return cloneManagedNodeConfiguration(s.saved[len(s.saved)-1]), nil
}
func (s *managedNodeStore) SaveLast(ctx context.Context, c nodeconf.Configuration) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.saved = append(s.saved, cloneManagedNodeConfiguration(c))
	return nil
}
func (s *managedNodeStore) savedEpochs() []uint64 {
	s.mu.Lock()
	defer s.mu.Unlock()
	var out []uint64
	for _, c := range s.saved {
		out = append(out, c.Epoch)
	}
	return out
}

type managedNodeNetwork struct {
	nodes   nodeconf.Service
	secure  secureservice.StreamSecureService
	source  *managedNodeSource
	store   *managedNodeStore
	changes chan nodeconf.Configuration
	policy  bool
}

func newManagedNodeNetwork(t *testing.T, keys *accountdata.AccountKeys, initial nodeconf.Configuration, policy bool) *managedNodeNetwork {
	t.Helper()
	source := &managedNodeSource{next: cloneManagedNodeConfiguration(initial)}
	store := new(managedNodeStore)
	nodes := nodeconf.New()
	secure := secureservice.New()
	a := new(app.App)
	a.Register(accounttest.NewWithAcc(keys)).Register(&managedNodeConfig{initial, policy}).Register(source).Register(store).Register(nodes).Register(secure)
	require.NoError(t, a.Start(context.Background()))
	t.Cleanup(func() { require.NoError(t, a.Close(context.Background())) })
	stream, ok := secure.(secureservice.StreamSecureService)
	require.True(t, ok)
	n := &managedNodeNetwork{nodes: nodes, secure: stream, source: source, store: store, changes: make(chan nodeconf.Configuration, 8), policy: policy}
	nodes.ObserveChanges(func(_, current nodeconf.NodeConf) {
		n.changes <- cloneManagedNodeConfiguration(current.Configuration())
	})
	return n
}
func (n *managedNodeNetwork) publishAndObserve(ctx context.Context, c nodeconf.Configuration) error {
	n.source.publish(c)
	select {
	case actual := <-n.changes:
		stored, err := n.store.GetLast(ctx, c.NetworkId)
		if err != nil {
			return err
		}
		if actual.Id != c.Id || actual.Epoch != c.Epoch || stored.Id != c.Id || stored.Epoch != c.Epoch || n.nodes.Configuration().Id != c.Id {
			return errors.New("original node configuration update did not persist and publish the selected revision")
		}
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}
func cloneManagedNodeConfiguration(c nodeconf.Configuration) nodeconf.Configuration {
	c.Nodes = slices.Clone(c.Nodes)
	for i := range c.Nodes {
		c.Nodes[i].Types = slices.Clone(c.Nodes[i].Types)
		c.Nodes[i].Addresses = slices.Clone(c.Nodes[i].Addresses)
	}
	return c
}
func managedNodeRevision(initial nodeconf.Configuration, epoch uint64, selected string, present bool) nodeconf.Configuration {
	c := cloneManagedNodeConfiguration(initial)
	c.Id = fmt.Sprintf("synthetic-managed-node-revision-%d", epoch)
	c.Epoch = epoch
	if !present {
		for i := range c.Nodes {
			if c.Nodes[i].PeerId == selected {
				c.Nodes[i].Types = []nodeconf.NodeType{nodeconf.NodeTypeCoordinator}
			}
		}
	}
	return c
}

func createManagedNodeTree(t *testing.T, f *managedReadNativeFixture, configuration nodeconf.Service) (synctree.SyncTree, []*treechangeproto.RawTreeChangeWithId, [][]byte) {
	t.Helper()
	raw := f.root(t, "itorah-managed-document-v1", false, f.space.Id())
	_, err := f.space.CreateTreeStorage(f.ctx, treestorage.TreeStorageCreatePayload{RootRawChange: raw})
	require.NoError(t, err)
	tr, err := synctree.BuildSyncTreeOrGetRemote(f.ctx, raw.Id, synctree.BuildDeps{SpaceId: f.space.Id(), SpaceStorage: f.space, AclList: f.acl, Configuration: configuration, BuildObjectTree: objecttree.BuildObjectTree,
		SyncClient: &managedReadNoNetworkClient{RequestFactory: synctree.NewRequestFactory(f.space.Id())}, SyncStatus: syncstatus.NewNoOpSyncStatus(), OnClose: func(string) {}})
	require.NoError(t, err)
	f.trees = append(f.trees, tr)
	f.rpc.trees[tr.Id()] = tr
	var changes []*treechangeproto.RawTreeChangeWithId
	var bodies [][]byte
	for i := 0; i < 3; i++ {
		body := make([]byte, 786433)
		_, err = rand.Read(body)
		require.NoError(t, err)
		copy(body, []byte("synthetic-native-node-responsibility-body/"))
		tr.Lock()
		result, addErr := tr.AddContent(f.ctx, objecttree.SignableChangeContent{Data: body, Key: f.owner.SignKey, DataType: "managed_document_assets", Timestamp: int64(i + 2)})
		tr.Unlock()
		require.NoError(t, addErr)
		changes = append(changes, result.RawChanges()...)
		bodies = append(bodies, bytes.Clone(body))
	}
	return tr, changes, bodies
}

func connectManagedNodeNetwork(t *testing.T, f *managedReadNativeFixture, server, client *managedNodeNetwork) *managedReadConnection {
	t.Helper()
	rawServer, rawClient := net.Pipe()
	t.Cleanup(func() { _ = rawServer.Close(); _ = rawClient.Close() })
	require.NoError(t, rawServer.SetDeadline(time.Now().Add(10*time.Second)))
	require.NoError(t, rawClient.SetDeadline(time.Now().Add(10*time.Second)))
	handshakeCtx, cancel := context.WithTimeout(f.ctx, 10*time.Second)
	defer cancel()
	done := make(chan managedReadTLSResult, 1)
	go func() {
		ctx, conn, err := server.secure.SecureInboundTransport(handshakeCtx, rawServer)
		done <- managedReadTLSResult{ctx, conn, err}
	}()
	clientCtx, clientConn, err := client.secure.SecureOutboundTransport(handshakeCtx, rawClient)
	require.NoError(t, err)
	accepted := awaitManagedRead(t, f.ctx, done)
	require.NoError(t, accepted.err)
	require.NoError(t, rawServer.SetDeadline(time.Time{}))
	require.NoError(t, rawClient.SetDeadline(time.Time{}))
	cancel()
	_, ok := secureservice.CtxManagedReadPolicy(accepted.ctx)
	require.Equal(t, server.policy && client.policy, ok)
	_, ok = secureservice.CtxManagedReadPolicy(clientCtx)
	require.Equal(t, server.policy && client.policy, ok)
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
	serverMulti := nativeyamux.NewMultiConn(accepted.ctx, serverUsage, "synthetic-configured-node", serverSession)
	clientMulti := nativeyamux.NewMultiConn(clientCtx, clientUsage, "synthetic-space-owner", clientSession)
	ownerPeer, err := peer.NewPeer(serverMulti, serverRPC)
	require.NoError(t, err)
	remotePeer, err := peer.NewPeer(clientMulti, clientRPC)
	require.NoError(t, err)
	t.Cleanup(func() {
		_ = rawServer.Close()
		_ = rawClient.Close()
		_ = ownerPeer.Close()
		_ = remotePeer.Close()
		_ = accepted.conn.Close()
		_ = clientConn.Close()
	})
	return &managedReadConnection{ownerPeer, remotePeer, sink}
}
