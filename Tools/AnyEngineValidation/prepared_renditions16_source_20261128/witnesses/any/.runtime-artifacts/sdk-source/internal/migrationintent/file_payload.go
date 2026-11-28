package migrationintent

import (
	"encoding/hex"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/ipfs/go-cid"
)

const FileMaximumBytes int64 = 512 << 20

var ErrFileContent = errors.New("fileupload: prepared file content differs from its specification")

type FilePayload struct {
	RootCID     string `json:"rootCid"`
	Key         []byte `json:"key"`
	Size        int64  `json:"size"`
	SHA256      string `json:"sha256"`
	IntentID    string `json:"intentId"`
	Fingerprint string `json:"fingerprint"`
}

func (p FilePayload) Validate() error {
	root, err := cid.Decode(p.RootCID)
	if err != nil || !root.Defined() || root.String() != p.RootCID || len(p.Key) != 32 ||
		p.Size < payloads.InlineMaxSize || p.Size > FileMaximumBytes {
		return ErrFileContent
	}
	for _, value := range []string{p.SHA256, p.IntentID, p.Fingerprint} {
		raw, err := hex.DecodeString(value)
		if err != nil || len(raw) != 32 || hex.EncodeToString(raw) != value {
			return ErrFileContent
		}
	}
	return nil
}
