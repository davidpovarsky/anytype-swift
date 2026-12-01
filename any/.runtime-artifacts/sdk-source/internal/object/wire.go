// Package object retains its original codec API. The implementation is the
// same original native wire codec, extracted once for lower-level proof reuse.
package object

import "github.com/anyproto/any-sync-sdk/internal/nativewire"

type Codec = nativewire.Codec

var ErrEmptyPayload = nativewire.ErrEmptyPayload

func NewCodec() *Codec { return nativewire.NewCodec() }
