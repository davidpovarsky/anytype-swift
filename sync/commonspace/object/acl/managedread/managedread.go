// Package managedread admits delivery of managed plaintext using the original
// authenticated peer, native ACL and network configuration. It does not replace
// ACL validation, classify a document, or grant authority from a wire request.
package managedread

import (
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/nodeconf"
)

var (
	ErrScope      = errors.New("managed read scope unavailable")
	ErrPolicy     = errors.New("managed read policy required")
	ErrPrincipal  = errors.New("managed read authenticated account required")
	ErrDenied     = errors.New("managed read denied")
	ErrGeneration = errors.New("managed read authority changed")
)

type configurationStamp struct {
	id      string
	network string
	epoch   uint64
}

func stamp(configuration nodeconf.NodeConf) configurationStamp {
	if configuration == nil {
		return configurationStamp{}
	}
	c := configuration.Configuration()
	return configurationStamp{id: c.Id, network: c.NetworkId, epoch: c.Epoch}
}

// Permit captures the original current authority generation. An ACL change
// invalidates this permit even if the same account is subsequently re-added.
// Construct it from the native Space, never from a caller-provided ACL or role.
type Permit struct {
	acl                list.AclList
	configuration      nodeconf.NodeConf
	spaceID            string
	aclID              string
	aclHead            string
	configurationStamp configurationStamp
}

func Capture(spaceID string, acl list.AclList, configuration nodeconf.NodeConf) (*Permit, error) {
	if spaceID == "" || acl == nil {
		return nil, ErrScope
	}
	acl.RLock()
	defer acl.RUnlock()
	head, state := acl.Head(), acl.AclState()
	if acl.Id() == "" || head == nil || head.Id == "" || state == nil || state.LastRecordId() != head.Id {
		return nil, ErrScope
	}
	return &Permit{acl: acl, configuration: configuration, spaceID: spaceID,
		aclID: acl.Id(), aclHead: head.Id, configurationStamp: stamp(configuration)}, nil
}

// Check is the final admission point before an individual network handoff.
// No ACL lock is held during I/O. Already admitted/in-flight bytes cannot be
// recalled; every later batch and queued delivery must check again.
func (p *Permit) Check(ctx context.Context) error {
	if p == nil || p.acl == nil || ctx == nil {
		return ErrScope
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	policy, ok := secureservice.CtxManagedReadPolicy(ctx)
	if !ok || policy != secureservice.ManagedReadPolicyV1 {
		return ErrPolicy
	}
	// CtxIdentity can return (nil, nil) for a legacy SkipVerify handshake.
	// Parsing the original verified public key is mandatory, including nodes.
	identity, err := peer.CtxPubKey(ctx)
	if err != nil || identity == nil {
		return ErrPrincipal
	}
	peerID, err := peer.CtxPeerId(ctx)
	if err != nil || peerID == "" {
		return ErrPrincipal
	}
	p.acl.RLock()
	defer p.acl.RUnlock()
	head, state := p.acl.Head(), p.acl.AclState()
	if head == nil || state == nil || p.acl.Id() != p.aclID || head.Id != p.aclHead || state.LastRecordId() != p.aclHead {
		return ErrGeneration
	}
	if stamp(p.configuration) != p.configurationStamp {
		return ErrGeneration
	}
	allowed := !state.Permissions(identity).NoPermissions()
	if !allowed && p.configuration != nil && p.configurationStamp.id != "" && p.configurationStamp.network != "" {
		// PeerId comes from the authenticated transport, not a claimed role.
		// A stock node with no explicit managed policy never reaches here.
		allowed = slices.Contains(p.configuration.NodeTypes(peerID), nodeconf.NodeTypeTree) &&
			slices.Contains(p.configuration.NodeIds(p.spaceID), peerID)
	}
	// NodeConf getters take their own native lock. Join the observations to
	// the same authenticated configuration identity before admitting bytes.
	if stamp(p.configuration) != p.configurationStamp {
		return ErrGeneration
	}
	if !allowed {
		return ErrDenied
	}
	return nil
}

// CheckCurrent is used for a new managed-capable Space subscription. A tag is
// only routing state; it never replaces the per-document/per-delivery permit.
func CheckCurrent(ctx context.Context, spaceID string, acl list.AclList, configuration nodeconf.NodeConf) error {
	p, err := Capture(spaceID, acl, configuration)
	if err != nil {
		return err
	}
	return p.Check(ctx)
}
