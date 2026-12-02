package syncacl

import (
	"context"

	"github.com/anyproto/any-sync/commonspace/sync/objectsync/objectmessages"
	"github.com/anyproto/any-sync/consensus/consensusproto"
)

type InnerRequest struct {
	head string
	root *consensusproto.RawRecordWithId
}

// The original ACL request carries the signed ACL protocol, with its original
// encrypted key/metadata fields. It contains no managed document root or body.
// It keeps the original transport behavior; document requests have a native
// tree-owned read guard of their own.
func (r *InnerRequest) CheckPeerSend(context.Context) error { return nil }

func (r *InnerRequest) MsgSize() uint64 {
	size := uint64(len(r.head))
	size += uint64(len(r.root.Id))
	size += uint64(len(r.root.Payload))
	return size
}

func NewRequest(peerId, objectId, spaceId, head string, root *consensusproto.RawRecordWithId) *objectmessages.Request {
	return objectmessages.NewRequest(peerId, spaceId, objectId, &InnerRequest{
		head: head,
		root: root,
	})
}

func (r *InnerRequest) Marshall() ([]byte, error) {
	req := &consensusproto.LogFullSyncRequest{
		Head: r.head,
	}
	fullSync := consensusproto.WrapFullRequest(req, r.root)
	return fullSync.MarshalVT()
}
