//go:build pinkha_loaded_account_witness

package objectcache

import (
	"context"
	"errors"
	"sync"
	"testing"
	"time"

	"github.com/anyproto/any-sync/app/ocache"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"

	"github.com/anyproto/anytype-heart/core/block/editor/smartblock"
	"github.com/anyproto/anytype-heart/core/block/simple"
	"github.com/anyproto/anytype-heart/core/block/simple/base"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

type managedObservationSpace struct {
	smartblock.Space
	id string
}

func (s *managedObservationSpace) Id() string { return s.id }

type managedObservationACL struct{ list.AclList }

type managedObservationTree struct {
	objecttree.ObjectTree
	id     string
	acl    list.AclList
	header *treechangeproto.RawTreeChangeWithId
	heads  []string
}

func (t *managedObservationTree) Id() string                                   { return t.id }
func (t *managedObservationTree) AclList() list.AclList                        { return t.acl }
func (t *managedObservationTree) Header() *treechangeproto.RawTreeChangeWithId { return t.header }
func (t *managedObservationTree) Heads() []string                              { return t.heads }

type managedObservationObject struct {
	smartblock.SmartBlock
	mu               sync.Mutex
	owner            smartblock.Space
	tree             objecttree.ObjectTree
	blocks           map[string]simple.Block
	closing, deleted bool
}

func (o *managedObservationObject) Id() string                           { return "object" }
func (o *managedObservationObject) SpaceID() string                      { return o.owner.Id() }
func (o *managedObservationObject) Space() smartblock.Space              { return o.owner }
func (o *managedObservationObject) Tree() objecttree.ObjectTree          { return o.tree }
func (o *managedObservationObject) RootId() string                       { return "object" }
func (o *managedObservationObject) ChangeId() string                     { return "original-document-change" }
func (o *managedObservationObject) Pick(id string) simple.Block          { return o.blocks[id] }
func (o *managedObservationObject) IsClosing() bool                      { return o.closing }
func (o *managedObservationObject) IsDeleted() bool                      { return o.deleted }
func (o *managedObservationObject) TryLock() bool                        { return o.mu.TryLock() }
func (o *managedObservationObject) Lock()                                { o.mu.Lock() }
func (o *managedObservationObject) Unlock()                              { o.mu.Unlock() }
func (o *managedObservationObject) Close() error                         { return nil }
func (o *managedObservationObject) TryClose(time.Duration) (bool, error) { return false, nil }

type managedObservationCacheForwarder struct{ Cache }

// This fixture tests the real private cache/Peek/TryLock fences. Its minimal
// object/tree are not a claim of real account, ACL, signature or runtime proof.
func TestManagedTableLoadedCacheAdmission(t *testing.T) {
	ctx := context.Background()
	owner := &managedObservationSpace{id: "space"}
	acl := &managedObservationACL{}
	tree := &managedObservationTree{id: "object", acl: acl,
		header: &treechangeproto.RawTreeChangeWithId{Id: "object", RawChange: []byte("fixture-native-root")},
		heads:  []string{"fixture-head"}}
	target := &managedObservationObject{owner: owner, tree: tree, blocks: map[string]simple.Block{
		"object": base.NewBase(&model.Block{Id: "object", ChildrenIds: []string{"table"}}),
		"table":  base.NewBase(&model.Block{Id: "table", Content: &model.BlockContentOfTable{Table: &model.BlockContentTable{}}}),
	}}
	loads := 0
	c := &objectCache{space: owner, closing: make(chan struct{}), cache: ocache.New(func(context.Context, string) (ocache.Object, error) {
		loads++
		return nil, errors.New("observation must never load")
	})}
	t.Cleanup(func() { _ = c.cache.Close() })
	request := contract.Request{Contract: contract.ObservationContract, AccountID: "account",
		SpaceID: "space", ObjectID: "object", TableID: "table"}
	if got, err := CaptureLoadedTable(ctx, c, owner, acl, request); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("absent object was loaded or admitted:", got, err)
	}
	if err := c.cache.Add("object", target); err != nil {
		t.Fatal(err)
	}
	got, err := CaptureLoadedTable(ctx, c, owner, acl, request)
	if err != nil || got == nil || got.Revision.DocumentChangeID != "original-document-change" ||
		got.Capabilities.AccountSessionAuthorizedAtCapture || got.Capabilities.ACLReadAuthorizedAtCapture {
		t.Fatal("cache read failed or invented upper-layer authority:", got, err)
	}
	if loads != 0 {
		t.Fatal("read invoked original loader:", loads)
	}
	got.Revision.RootRaw[0] ^= 0xff
	got.Revision.HeadIDs[0] = "changed-response"
	if string(tree.header.RawChange) != "fixture-native-root" || tree.heads[0] != "fixture-head" {
		t.Fatal("revision response aliases the live original tree")
	}
	if got, err := CaptureLoadedTable(ctx, managedObservationCacheForwarder{c}, owner, acl, request); got != nil || !errors.Is(err, contract.ErrOwner) {
		t.Fatal("forwarding cache supplied native authority:", got, err)
	}
	otherOwner := &managedObservationSpace{id: "space"}
	if got, err := CaptureLoadedTable(ctx, c, otherOwner, acl, request); got != nil || !errors.Is(err, contract.ErrOwner) {
		t.Fatal("same-spelled replacement Space was admitted:", got, err)
	}
	target.mu.Lock()
	busy, busyErr := CaptureLoadedTable(ctx, c, owner, acl, request)
	target.mu.Unlock()
	if busy != nil || !errors.Is(busyErr, contract.ErrBusy) {
		t.Fatal("busy original object was waited on or admitted:", busyErr)
	}
	target.closing = true
	if got, err := CaptureLoadedTable(ctx, c, owner, acl, request); got != nil || !errors.Is(err, contract.ErrOwner) {
		t.Fatal("closing object admitted:", got, err)
	}
	target.closing = false
	target.deleted = true
	if got, err := CaptureLoadedTable(ctx, c, owner, acl, request); got != nil || !errors.Is(err, contract.ErrOwner) {
		t.Fatal("deleted object admitted:", got, err)
	}
	target.deleted = false
	if _, err := c.cache.Remove(ctx, "object"); err != nil {
		t.Fatal(err)
	}
	replacement := &managedObservationObject{owner: owner, tree: tree, blocks: target.blocks}
	if err := c.cache.Add("object", replacement); err != nil {
		t.Fatal(err)
	}
	target.Lock()
	currentErr := c.managedTableCurrent(ctx, c.cache.(ocache.Peeker), target, owner, request)
	target.Unlock()
	if !errors.Is(currentErr, contract.ErrOwner) {
		t.Fatal("replaced original object remained current:", currentErr)
	}
	close(c.closing)
	if got, err := CaptureLoadedTable(ctx, c, owner, acl, request); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("closing native cache admitted:", got, err)
	}
	if loads != 0 {
		t.Fatal("a refusal invoked the loader:", loads)
	}
}
