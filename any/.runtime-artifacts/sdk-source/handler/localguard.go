package handler

import "github.com/anyproto/any-sync-sdk/internal/crdt"

// GuardedHandler and LocalReadView are native extension contracts, not wire
// options. Only compiled handlers can request a guarded commit.
type GuardedHandler = crdt.GuardedHandler
type LocalReadView = crdt.LocalReadView
type NativeReadView = crdt.NativeReadView
type NativeReadStamp = crdt.NativeReadStamp

// Re-export the existing batch preflight signature so embedders can implement
// it without importing an internal package.
type RecordGetter = crdt.RecordGetter
type LocalPreValidatorMulti = crdt.LocalPreValidatorMulti

type NativeTypeDefinitionView = crdt.NativeTypeDefinitionView
