package handler

import "github.com/anyproto/any-sync-sdk/internal/crdt"

// StructuralLegacyReplayHandler is the actual original CRDT lifecycle
// interface. This alias permits a native editor implementation outside the SDK
// to return an independently initialized clone without importing an internal
// package. It carries no account, object or feature-activation authority.
type StructuralLegacyReplayHandler = crdt.Handler

// StructuralLegacyReplayProvider is an opt-in implementation contract used
// only by the bounded legacy-prefix verifier. A module which cannot construct
// a fresh, stateless copy of its SAME handler must not implement it.
type StructuralLegacyReplayProvider = crdt.StructuralLegacyReplayProvider
