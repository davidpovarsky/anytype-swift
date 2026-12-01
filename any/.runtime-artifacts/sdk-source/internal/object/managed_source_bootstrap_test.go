package object

import (
	"bytes"
	"context"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// The pair verifier deliberately accepts signed DATA without claiming native
// storage membership/current ACL. The final prepared guard independently joins
// those facts. This tests the shared ORIGINAL codec/grammar/signature boundary.
func TestManagedSourceBootstrapPairUsesOriginalCodecAndClosedGrammar(t *testing.T) {
	f := newSourceReadFixture(t)
	f.input.Paragraph = strings.Repeat("שלום מקור ", 1024)
	pair := f.pair(t, f.input, f.owner)
	identity, originalProjection, err := managedsource.VerifyEnvelope(f.object.tree.Header(), pair[1])
	require.NoError(t, err)
	require.Equal(t, byte(anyenc.TypeCompressedObjectS2), originalProjection.Data[0],
		"exercise the original compressed native payload representation")
	originalHeader := bytes.Clone(f.object.tree.Header().RawChange)
	originalFirst, originalSecond := bytes.Clone(pair[0].RawChange), bytes.Clone(pair[1].RawChange)

	for _, mode := range []string{"valid compressed pair", "wrong source root", "foreign signed projection",
		"projection omits bootstrap", "wrong stable record", "unsupported rich field", "different operation trace",
		"content does not match signed trace", "duplicate source trace", "corrupt signed bytes",
		"oversized envelope", "oversized decoded payload"} {
		t.Run(mode, func(t *testing.T) {
			header := &treechangeproto.RawTreeChangeWithId{Id: f.object.Id(), RawChange: bytes.Clone(originalHeader)}
			first := &treechangeproto.RawTreeChangeWithId{Id: pair[0].Id, RawChange: bytes.Clone(originalFirst)}
			second := &treechangeproto.RawTreeChangeWithId{Id: pair[1].Id, RawChange: bytes.Clone(originalSecond)}
			change, _, err := managedsource.DecodePayload(bytes.Clone(originalProjection.Data), originalProjection.DataType)
			require.NoError(t, err)
			arena := &anyenc.Arena{}
			resign := false
			switch mode {
			case "wrong source root":
				key := identity.Scope.Key
				key.SourceID += "/another-original-source"
				other, e := managedsource.NewIdentity(identity.Scope.AccountID, identity.Scope.NetworkID, identity.Scope.SpaceID, key)
				require.NoError(t, e)
				header, err = managedsource.NativeRoot(other)
				require.NoError(t, err)
			case "foreign signed projection":
				foreign := blockAddWriter(t, f.object)
				second = f.signed(t, change, []string{first.Id}, foreign)
			case "projection omits bootstrap":
				second = f.signed(t, change, []string{header.Id}, f.owner)
			case "wrong stable record":
				change.Records[0].Id = "not-the-original-source-projection"
				resign = true
			case "unsupported rich field":
				change.Records[0].Ops[0].Payload.Set("unsupportedRichField", arena.NewObject())
				resign = true
			case "different operation trace":
				input := f.input
				input.OperationID = uuid.NewString()
				binding, e := managedsource.NewBinding(f.identity, input)
				require.NoError(t, e)
				change.TraceIds = managedsource.TraceIDs(binding, "projection")
				resign = true
			case "content does not match signed trace":
				change.Records[0].Ops[0].Payload.Set("text", arena.NewString("changed bytes with old content trace"))
				resign = true
			case "duplicate source trace":
				change.TraceIds = append(change.TraceIds, managedsource.Contract+"/scope/"+identity.Digest)
				resign = true
			case "corrupt signed bytes":
				second.RawChange[len(second.RawChange)-1] ^= 1
			case "oversized envelope":
				second.RawChange = make([]byte, managedsource.MaxEntryBytes+1)
			case "oversized decoded payload":
				change.Records[0].Ops[0].Payload.Set("text", arena.NewString(strings.Repeat("x", (1<<20)+1)))
				resign = true
			}
			if resign {
				second = f.signed(t, change, []string{first.Id}, f.owner)
			}
			evidence, err := managedsource.VerifyBootstrapPair(header, first, second)
			if mode == "valid compressed pair" {
				require.NoError(t, err)
				binding, e := managedsource.NewBinding(f.identity, f.input)
				require.NoError(t, e)
				require.Equal(t, f.identity, evidence.Identity)
				require.Equal(t, f.object.Id(), evidence.ObjectID)
				require.Equal(t, first.Id, evidence.BootstrapCID)
				require.Equal(t, second.Id, evidence.ProjectionCID)
				require.Equal(t, managedsource.Hash(f.input.OperationID), evidence.OperationDigest)
				require.Equal(t, binding.Fingerprint, evidence.Fingerprint)
				require.Equal(t, binding.ContentFingerprint, evidence.ContentFingerprint)
				require.Equal(t, f.input.PayloadHash, evidence.PayloadHash)
				require.Equal(t, f.input.SourceHash, evidence.SourceHash)
				require.Equal(t, f.input.Title, evidence.Title)
				require.Equal(t, f.input.Paragraph, evidence.Paragraph)
			} else {
				require.Error(t, err)
				require.Empty(t, evidence.ObjectID)
			}
			require.Equal(t, 1, f.object.tree.Len(),
				"signed unappended DATA must never be reported as native storage/operation acceptance")
		})
	}
	require.Equal(t, originalHeader, f.object.tree.Header().RawChange)
	require.Equal(t, originalFirst, pair[0].RawChange)
	require.Equal(t, originalSecond, pair[1].RawChange)
}

func TestManagedSourceStructuralAtTreeCaptureDuringOriginalConstruction(t *testing.T) {
	f, pair := sourceStructuralFixture(t)
	tree := f.object.tree
	seed, _ := sourceStructuralSeed(t, f, []string{pair[1].Id}, []string{tree.Id(), pair[0].Id, pair[1].Id}, nil)
	f.ingest(t, seed)
	original := f.object
	var captured ManagedSourceSnapshot
	called := false
	created, err := New(Config{SpaceId: original.spaceId, SignKey: original.signKey,
		Controller: original.ctrl, PlaintextSpecs: original.plaintextSpecs},
		func(listener updatelistener.UpdateListener) (objecttree.ObjectTree, error) {
			owner, ok := listener.(*Object)
			require.True(t, ok)
			require.Nil(t, owner.tree, "exercise the ORIGINAL Object.New pre-binding state")
			require.True(t, owner.buildingTree)
			tree.Lock()
			defer tree.Unlock()
			var captureErr error
			captured, captureErr = owner.captureManagedSourceAtTreeLocked(context.Background(), tree, f.identity)
			called = true
			return tree, captureErr
		})
	require.NoError(t, err)
	require.True(t, called)
	f.object = created
	require.Same(t, tree, created.tree)
	require.True(t, captured.HasBootstrap && captured.HasStructuralControls)
	require.Equal(t, f.identity, captured.Identity)
	require.Equal(t, tree.Id(), captured.ObjectID)
	binding, err := managedsource.NewBinding(f.identity, f.input)
	require.NoError(t, err)
	historical, found, err := captured.FindOperation(binding)
	require.NoError(t, err)
	require.True(t, found)
	require.Equal(t, pair[1].Id, historical.ChangeID)

	foreign := newSourceReadFixture(t)
	foreign.object.tree.Lock()
	_, err = created.captureManagedSourceAtTreeLocked(context.Background(), foreign.object.tree, foreign.identity)
	foreign.object.tree.Unlock()
	require.ErrorIs(t, err, managedsource.ErrScope, "a bound Object cannot borrow a different native tree")
}
