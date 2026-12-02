package synctree

import (
	"context"
	"errors"
	"strings"
	"sync/atomic"

	"github.com/anyproto/any-sync/commonspace/object/acl/managedread"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/nodeconf"
)

// These are the existing immutable root classes. Creation-v2 is the document
// payload contract; it is not a third root class.
const (
	managedDocumentRootClass = "itorah-managed-document-v1"
	managedSourceRootClass   = "itorah-managed-source-document-v1"
)

var ErrManagedReadClassification = errors.New("managed tree read classification unavailable")

// managedRootClass uses the original codec solely for restrictive routing.
// It does not certify a complete managed bootstrap or mint document identity.
func managedRootClass(raw *treechangeproto.RawTreeChangeWithId) (class string, managed bool, err error) {
	if raw == nil || raw.Id == "" || len(raw.RawChange) == 0 {
		return "", false, ErrManagedReadClassification
	}
	root, err := objecttree.UnmarshallRoot(raw)
	if err != nil || root == nil {
		return "", false, ErrManagedReadClassification
	}
	switch root.ChangeType {
	case managedDocumentRootClass, managedSourceRootClass:
		if root.SpaceId == "" {
			return "", false, ErrManagedReadClassification
		}
		return root.ChangeType, true, nil
	default:
		if strings.HasPrefix(root.ChangeType, "itorah-managed-") {
			return "", false, ErrManagedReadClassification
		}
		// Other well-formed original classes keep the original transport
		// behavior. This is not a new claim that all such roots are encrypted.
		return root.ChangeType, false, nil
	}
}

type managedTreeReadState struct {
	tree          objecttree.ObjectTree
	spaceID       string
	configuration nodeconf.NodeConf
	managed       bool
	retired       atomic.Bool
}

func newManagedTreeReadState(t objecttree.ObjectTree, spaceID string, configuration nodeconf.NodeConf) (*managedTreeReadState, error) {
	if t == nil {
		return nil, ErrManagedReadClassification
	}
	class, managed, err := managedRootClass(t.Header())
	if err != nil {
		return nil, err
	}
	if !managed {
		// The original signed/derived-root validator did not require SpaceId
		// metadata on every historical class. This passive state adds no new
		// admission requirement to those original, already validated roots.
		return &managedTreeReadState{tree: t, spaceID: spaceID, configuration: configuration}, nil
	}
	root, err := objecttree.UnmarshallRoot(t.Header())
	if err != nil || root.SpaceId != spaceID || t.Id() != t.Header().Id ||
		t.ChangeInfo() == nil || t.ChangeInfo().ChangeType != class {
		return nil, ErrManagedReadClassification
	}
	// BuildSyncTree calls this only after the original native tree builder
	// has validated the stored root CID/signature and its Space binding.
	return &managedTreeReadState{tree: t, spaceID: spaceID, configuration: configuration, managed: managed}, nil
}

type managedTreeReadPermit struct {
	state     *managedTreeReadState
	authority *managedread.Permit
}

func (s *managedTreeReadState) capture() (*managedTreeReadPermit, error) {
	if s == nil {
		return nil, ErrManagedReadClassification
	}
	if !s.managed {
		return nil, nil
	}
	if s.retired.Load() {
		return nil, ErrSyncTreeClosed
	}
	p, err := managedread.Capture(s.spaceID, s.tree.AclList(), s.configuration)
	if err != nil {
		return nil, err
	}
	return &managedTreeReadPermit{state: s, authority: p}, nil
}

func (p *managedTreeReadPermit) CheckPeerSend(ctx context.Context) error {
	if p == nil || p.state == nil || p.authority == nil {
		return ErrManagedReadClassification
	}
	if p.state.retired.Load() {
		return ErrSyncTreeClosed
	}
	if err := p.authority.Check(ctx); err != nil {
		return err
	}
	if p.state.retired.Load() {
		return ErrSyncTreeClosed
	}
	return nil
}

func (s *syncTree) managedReadPermit() (*managedTreeReadPermit, error) {
	return s.managedRead.capture()
}

func captureManagedTreeRead(t objecttree.ObjectTree, spaceID string) (*managedTreeReadPermit, error) {
	if t == nil {
		return nil, ErrManagedReadClassification
	}
	_, managed, err := managedRootClass(t.Header())
	if err != nil {
		return nil, err
	}
	if !managed {
		return nil, nil
	}
	owner, ok := t.(*syncTree)
	if !ok || owner.managedRead == nil || owner.managedRead.spaceID != spaceID || !owner.managedRead.managed {
		return nil, ErrManagedReadClassification
	}
	return owner.managedReadPermit()
}

// Managed roots constructed outside the native owning SyncTree cannot bypass
// the fence by omitting its permit. Requests with no root are lookup-only.
func checkManagedTreeSend(ctx context.Context, root *treechangeproto.RawTreeChangeWithId, permit *managedTreeReadPermit, lookupOnly bool) error {
	if permit != nil {
		return permit.CheckPeerSend(ctx)
	}
	if root == nil && lookupOnly {
		return nil
	}
	_, managed, err := managedRootClass(root)
	if err != nil {
		return err
	}
	if managed {
		return ErrManagedReadClassification
	}
	return nil
}
