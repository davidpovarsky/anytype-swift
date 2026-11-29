package editor

import "github.com/anyproto/any-sync-sdk/handler"

// The actual editor handler is a stateless value. Return that exact handler,
// including its original validation and index methods, for the SDK's isolated
// native-prefix replay. Do not substitute DefaultHandler or retain a live
// Controller, object, callback, DB handle or mutable application state.
//
// This opt-in only enables historical prefix reproduction. It does not change
// the ordinary wire version, advertise structural editing or certify a view.
func (blocksHandler) NewStructuralLegacyReplayHandler() handler.StructuralLegacyReplayHandler {
	return blocksHandler{}
}

var _ handler.StructuralLegacyReplayProvider = blocksHandler{}
