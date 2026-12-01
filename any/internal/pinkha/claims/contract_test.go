package claims

import (
	"encoding/json"
	"fmt"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/stretchr/testify/require"
)

func fixtureOperation(n int, payload string) Operation {
	return Operation{Version: 1, SpaceID: "disposable-space", OperationID: fmt.Sprintf("%032x", n),
		AuthorID: "disposable-account", Kind: Add,
		Target: Target{ObjectID: "disposable-document", BlockID: "stable-block"},
		Source: Source{ProviderID: "sefaria", CanonicalRef: "Genesis.1.1"}, Payload: []byte(payload), Observed: []string{}}
}

func fixtureClaim(t *testing.T, op Operation) Claim {
	t.Helper()
	c, err := Make(op)
	require.NoError(t, err)
	return c
}

func fixtureChange(t *testing.T, op Operation) handler.Change {
	t.Helper()
	c := fixtureClaim(t, op)
	raw, err := json.Marshal(EncodeRecord(c))
	require.NoError(t, err)
	v, err := anyenc.ParseJson(string(raw))
	require.NoError(t, err)
	return handler.Change{SpaceId: op.SpaceID, ObjectId: "native-carrier", Dataset: Dataset,
		DataVersion: DataVersion, ChangeId: "native-signed-change", ACLHeadId: "native-acl-head",
		Creator: op.AuthorID, ObjectDerived: true, ObjectRootPayload: RootSeed(),
		Records: []handler.RecordChange{{Id: c.RecordID(), Upsert: true,
			Ops: []handler.Op{{Type: handler.OpSet, Payload: v}}}}}
}

func TestCanonicalBytesRemainHeartAndSwiftCompatible(t *testing.T) {
	c := fixtureClaim(t, fixtureOperation(1, "א<>&\n"))
	require.Equal(t, "89344c7ac74f7d5df8ef2a94f9592a7ed86a9dccc47084f8ce27d98080c29263/3652b732b88752a35184fcf1af80f8d3e499fb5e5e4132a8064e6236a54cd589", c.ID)
	canonical, err := c.Operation.CanonicalBytes()
	require.NoError(t, err)
	require.Len(t, canonical, 188)
	raw, err := json.Marshal(EncodeRecord(c))
	require.NoError(t, err)
	decoded, err := DecodeRecord(c.RecordID(), raw)
	require.NoError(t, err)
	require.Equal(t, c, decoded)
	_, err = DecodeRecord(c.RecordID(), append(raw, []byte(" {}")...))
	require.Error(t, err)
}

func TestSignedNativeEnvelopeRejectsForgedIdentityAndPayload(t *testing.T) {
	h := NativeHandler{}
	valid := fixtureChange(t, fixtureOperation(1, "opaque"))
	require.NoError(t, h.ValidateNative(&valid))
	cases := map[string]func(*handler.Change){
		"wrong signer":                     func(ch *handler.Change) { ch.Creator = "other-account" },
		"wrong space":                      func(ch *handler.Change) { ch.SpaceId = "other-space" },
		"other derived carrier":            func(ch *handler.Change) { ch.ObjectRootPayload = []byte("builtin:bundleRoot:other") },
		"ordinary created carrier":         func(ch *handler.Change) { ch.ObjectDerived = false },
		"missing ACL provenance":           func(ch *handler.Change) { ch.ACLHeadId = "" },
		"missing change provenance":        func(ch *handler.Change) { ch.ChangeId = "" },
		"future protocol":                  func(ch *handler.Change) { ch.DataVersion = "unknown" },
		"foreign record id":                func(ch *handler.Change) { ch.Records[0].Id = strings.Repeat("0", 128) },
		"edit instead of immutable append": func(ch *handler.Change) { ch.Records[0].Upsert = false },
		"partial field write":              func(ch *handler.Change) { ch.Records[0].Ops[0].Path = []string{"payload"} },
		"null observed":                    func(ch *handler.Change) { ch.Records[0].Ops[0].Payload.Set("observed", (&anyenc.Arena{}).NewNull()) },
		"null target block": func(ch *handler.Change) {
			ch.Records[0].Ops[0].Payload.Set("targetBlockId", (&anyenc.Arena{}).NewNull())
		},
		"missing observed": func(ch *handler.Change) { ch.Records[0].Ops[0].Payload.Del("observed") },
		"delete":           func(ch *handler.Change) { ch.Records[0].Ops[0].Type = handler.OpDelete },
	}
	for name, change := range cases {
		t.Run(name, func(t *testing.T) {
			ch := fixtureChange(t, fixtureOperation(1, "opaque"))
			change(&ch)
			require.Error(t, h.ValidateNative(&ch))
		})
	}
	c := fixtureClaim(t, fixtureOperation(1, "opaque"))
	r := EncodeRecord(c)
	r.Payload = "Zm9yZ2Vk"
	raw, err := json.Marshal(r)
	require.NoError(t, err)
	_, err = DecodeRecord(c.RecordID(), raw)
	require.Error(t, err, "hash must bind the actual payload")
}

func TestProjectionQuarantinesCrossTargetCollisionBeforeRemove(t *testing.T) {
	old := fixtureClaim(t, fixtureOperation(1, "old"))
	remove := fixtureOperation(2, "")
	remove.Kind = Remove
	remove.Source = Source{}
	remove.Observed = []string{old.ID}
	removeClaim := fixtureClaim(t, remove)
	variant := fixtureOperation(2, "different target")
	variant.Target.ObjectID = "another-document"
	variantClaim := fixtureClaim(t, variant)
	for _, order := range [][]Claim{{old, removeClaim, variantClaim}, {variantClaim, removeClaim, old}} {
		p := Fold(old.Operation.Target, order)
		require.Equal(t, []Claim{old}, p.Live)
		require.Len(t, p.Conflicts, 1)
	}
}

func TestObservedRemovePreservesConcurrentAddsAndBothReplacements(t *testing.T) {
	old := fixtureClaim(t, fixtureOperation(1, "old"))
	newAdd := fixtureClaim(t, fixtureOperation(2, "unseen"))
	a := fixtureOperation(3, "replacement A")
	a.Kind = Replace
	a.Observed = []string{old.ID}
	b := fixtureOperation(4, "replacement B")
	b.Kind = Replace
	b.Observed = []string{old.ID}
	p := Fold(old.Operation.Target, []Claim{fixtureClaim(t, b), old, newAdd, fixtureClaim(t, a)})
	require.Len(t, p.Live, 3)
	for _, c := range p.Live {
		require.NotEqual(t, old.ID, c.ID)
	}
	missing := Fold(old.Operation.Target, []Claim{fixtureClaim(t, a)})
	require.Equal(t, []string{old.ID}, missing.PendingObserved)
}
