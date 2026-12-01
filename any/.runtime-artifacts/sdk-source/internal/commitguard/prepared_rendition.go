package commitguard

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"math"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/ipfs/go-cid"
)

// RenditionEnvelope is native-private preparation metadata. An RPC never
// supplies this token, signed bytes, ACL/key material or a validation callback.
// The Store holds both the same live owner and its payloads carrier through
// the original/unique-tag checks, this guard and the actual durable append.
type RenditionEnvelope struct {
	InlineFileEnvelope
	OriginalFileID string
	Variant        string
	Name           string
	Mime           string
	ContentSHA256  string
	Size           int64
	RootCID        string
	Key            []byte
	InlineContent  []byte
}

func validRenditionEnvelope(proof RenditionEnvelope) bool {
	if proof.OriginalFileID == "" || len(proof.OriginalFileID) > 512 || !utf8.ValidString(proof.OriginalFileID) ||
		strings.ContainsRune(proof.OriginalFileID, 0) || proof.Variant == "" || proof.Variant == "original" ||
		len(proof.Variant) > 128 || !utf8.ValidString(proof.Variant) ||
		!utf8.ValidString(proof.Name) || !utf8.ValidString(proof.Mime) ||
		len(proof.Name) > 1024 || len(proof.Mime) > 255 ||
		strings.ContainsRune(proof.Name, 0) || strings.ContainsRune(proof.Mime, 0) ||
		proof.Size < 0 || proof.Size > 512<<20 {
		return false
	}
	for _, r := range proof.Variant {
		if r < 0x20 || r == 0x7f {
			return false
		}
	}
	hash, err := hex.DecodeString(proof.ContentSHA256)
	return err == nil && len(hash) == 32 && hex.EncodeToString(hash) == proof.ContentSHA256
}

// The new mode accepts exactly one sealed sibling row, inline or full-tier.
// It does not broaden either existing original-file parser. Source EXIF MIME
// is opaque metadata: the native path verifies bytes and never decodes images.
func renditionPayloadLocked(acl list.AclList, proof RenditionEnvelope) (payloads.EncPayload, error) {
	bad := func() (payloads.EncPayload, error) { return payloads.EncPayload{}, ErrNativeCommitGuard }
	if !validRenditionEnvelope(proof) {
		return bad()
	}
	v, err := anyenc.Parse(proof.Payload)
	if err != nil || !exactInlineFields(v, "d", "v", "r") ||
		v.GetString("d") != payloads.Dataset || v.GetString("v") != payloads.HandlerVersion {
		return bad()
	}
	records := v.GetArray("r")
	if len(records) != 1 || !exactInlineFields(records[0], "u", "o") || !records[0].GetBool("u") {
		return bad()
	}
	ops := records[0].GetArray("o")
	if len(ops) != 1 || !exactInlineFields(ops[0], "t", "v") || ops[0].GetString("t") != string(crdt.OpSet) {
		return bad()
	}
	row := ops[0].Get("v")
	fields := []string{payloads.FieldSize, payloads.FieldObjectId, payloads.FieldEnc}
	full := proof.Size >= payloads.InlineMaxSize
	if full {
		fields = append(fields, payloads.FieldRootCid)
	}
	if !exactInlineFields(row, fields...) || row.GetString(payloads.FieldObjectId) != proof.OwnerID {
		return bad()
	}
	size := row.Get(payloads.FieldSize)
	if size.Type() != anyenc.TypeNumber || size.GetFloat64() < 0 || size.GetFloat64() > 512<<20 ||
		math.Trunc(size.GetFloat64()) != size.GetFloat64() || int64(size.GetFloat64()) != proof.Size {
		return bad()
	}
	if full {
		root, rootErr := cid.Decode(row.GetString(payloads.FieldRootCid))
		if rootErr != nil || !root.Defined() || root.String() != proof.RootCID ||
			row.GetString(payloads.FieldRootCid) != proof.RootCID || len(proof.Key) != 32 || len(proof.InlineContent) != 0 {
			return bad()
		}
	} else if proof.RootCID != "" || len(proof.Key) != 0 || int64(len(proof.InlineContent)) != proof.Size {
		return bad()
	}
	enc := row.Get(payloads.FieldEnc)
	if !exactInlineFields(enc, payloads.EncKeyId, payloads.EncKeyCiphertext) ||
		enc.GetString(payloads.EncKeyId) != proof.ReadKeyID || enc.Get(payloads.EncKeyCiphertext).Type() != anyenc.TypeBinary {
		return bad()
	}
	keys, ok := acl.AclState().Keys()[proof.ReadKeyID]
	if !ok || keys.ReadKey == nil {
		return payloads.EncPayload{}, list.ErrNoReadKey
	}
	key, err := payloads.DeriveEncKey(keys.ReadKey)
	if err != nil {
		return payloads.EncPayload{}, err
	}
	plain, err := payloads.UnsealEnc(key, enc.GetBytes(payloads.EncKeyCiphertext))
	if err != nil {
		return payloads.EncPayload{}, err
	}
	if plain.Variant != proof.Variant || plain.VariantOf != proof.OriginalFileID ||
		plain.Name != proof.Name || plain.Mime != proof.Mime ||
		len(plain.SHA256) != 32 || hex.EncodeToString(plain.SHA256) != proof.ContentSHA256 {
		return bad()
	}
	if full {
		if len(plain.Key) != 32 || !bytes.Equal(plain.Key, proof.Key) || len(plain.Inline) != 0 {
			return bad()
		}
	} else {
		hash := sha256.Sum256(plain.Inline)
		if len(plain.Key) != 0 || !bytes.Equal(plain.Inline, proof.InlineContent) ||
			int64(len(plain.Inline)) != proof.Size || hex.EncodeToString(hash[:]) != proof.ContentSHA256 {
			return bad()
		}
	}
	return plain, nil
}

// CheckPreparedRendition checks the original deterministic root and reserved
// signed envelope under current Writer authority. A known historical CID may
// retain its old read key; current authority is still required.
func CheckPreparedRendition(ctx context.Context, acl list.AclList, author crypto.PubKey,
	root, raw *treechangeproto.RawTreeChangeWithId, proof RenditionEnvelope, current bool) (payloads.EncPayload, error) {
	if ctx == nil || acl == nil {
		return payloads.EncPayload{}, ErrNativeCommitGuard
	}
	ch, err := inlineEnvelope(root, raw, author, proof.InlineFileEnvelope)
	if err != nil {
		return payloads.EncPayload{}, err
	}
	acl.RLock()
	defer acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return payloads.EncPayload{}, err
	}
	if !acl.AclState().Permissions(author).CanWrite() {
		return payloads.EncPayload{}, list.ErrInsufficientPermissions
	}
	if current && (acl.Head() == nil || ch.AclHeadId != acl.Head().Id || proof.ReadKeyID != acl.AclState().CurrentReadKeyId()) {
		return payloads.EncPayload{}, ErrNativeACLChanged
	}
	return renditionPayloadLocked(acl, proof)
}

func PreparedRenditionContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, proof RenditionEnvelope) (context.Context, *Guard, error) {
	appendCtx, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
	}
	if _, err = CheckPreparedRendition(ctx, tree.AclList(), author, tree.Header(), raw, proof, true); err != nil {
		return nil, nil, err
	}
	ch, err := inlineEnvelope(tree.Header(), raw, author, proof.InlineFileEnvelope)
	if err != nil {
		return nil, nil, err
	}
	if !sameHeads(ch.PreviousIds, tree.Heads()) {
		return nil, nil, ErrNativeCommitGuard
	}
	proof.Payload = bytes.Clone(proof.Payload)
	proof.Key = bytes.Clone(proof.Key)
	proof.InlineContent = bytes.Clone(proof.InlineContent)
	guard.rendition = &proof
	guard.preparedRaw = &treechangeproto.RawTreeChangeWithId{Id: raw.Id, RawChange: bytes.Clone(raw.RawChange)}
	return appendCtx, guard, nil
}
