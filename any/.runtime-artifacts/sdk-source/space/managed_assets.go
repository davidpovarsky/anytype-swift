package space

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"mime"
	"strings"
	"unicode"
	"unicode/utf8"

	"github.com/google/uuid"
)

// ManagedAssetMaximumBytes is the bounded signed-tree attachment tier. The
// independent FilesV2 format and its encrypted storage tiers are unchanged.
const ManagedAssetMaximumBytes = 64 << 10
const ManagedAssetMaximumPage = 40

var (
	ErrManagedAssetInvalid  = errors.New("managed asset metadata or content is invalid")
	ErrManagedAssetConflict = errors.New("managed asset intent differs from the committed original")
	ErrManagedAssetStale    = errors.New("managed asset requires the captured document version")
)

type ManagedAssetReference struct {
	FileID   string `json:"fileId"`
	ObjectID string `json:"objectId"`
	Name     string `json:"name"`
	Mime     string `json:"mime"`
	Size     int64  `json:"size"`
	SHA256   string `json:"sha256"`
}

type ManagedAssetPage struct {
	Assets      []ManagedAssetReference `json:"assets"`
	NextAfterID *string                 `json:"nextAfterId"`
}

type ManagedAssetUpload struct {
	MutationID string
	Name       string
	Mime       string
	Size       int64
	SHA256     string
	IfVersion  string
	Consent    bool
}

func (u ManagedAssetUpload) Validate() error {
	id, err := uuid.Parse(u.MutationID)
	if err != nil || id == uuid.Nil || id.String() != u.MutationID ||
		u.Size < 0 || u.Size > ManagedAssetMaximumBytes || !ValidManagedAssetID(u.SHA256) ||
		!u.Consent || !assetToken(u.IfVersion, 1024) || !utf8.ValidString(u.Name) ||
		u.Name == "" || u.Name == "." || u.Name == ".." || len(u.Name) > 255 ||
		strings.ContainsAny(u.Name, "/\\") || strings.IndexFunc(u.Name, unicode.IsControl) >= 0 ||
		!assetToken(u.Mime, 255) {
		return ErrManagedAssetInvalid
	}
	media, params, err := mime.ParseMediaType(u.Mime)
	if err != nil || media != u.Mime || !strings.Contains(media, "/") || len(params) != 0 {
		return ErrManagedAssetInvalid
	}
	return nil
}

func (u ManagedAssetUpload) ValidateContent(data []byte) error {
	digest := sha256.Sum256(data)
	if int64(len(data)) != u.Size || hex.EncodeToString(digest[:]) != u.SHA256 {
		return ErrManagedAssetInvalid
	}
	return nil
}

func assetToken(value string, max int) bool {
	if len(value) == 0 || len(value) > max {
		return false
	}
	for i := range len(value) {
		if b := value[i]; b < 0x21 || b > 0x7e {
			return false
		}
	}
	return true
}

func ValidManagedAssetID(value string) bool {
	if len(value) != 64 {
		return false
	}
	for i := range len(value) {
		if b := value[i]; !(b >= '0' && b <= '9') && !(b >= 'a' && b <= 'f') {
			return false
		}
	}
	return true
}

// ManagedDocumentAssets is available on a captured account Space. The
// sequence is from that root's editor snapshot in the current engine run.
// A nil sequence permits reconciliation of the exact original only.
type ManagedDocumentAssets interface {
	AttachManagedAsset(ctx context.Context, root string, upload ManagedAssetUpload, data []byte, sequence *uint64) (ManagedAssetReference, error)
	ListManagedAssets(ctx context.Context, root string, after string, limit int) (ManagedAssetPage, error)
	ReadManagedAsset(ctx context.Context, root, fileID string) (ManagedAssetReference, []byte, error)
}
