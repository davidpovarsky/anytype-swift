package managedsource

import (
	"bytes"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"
)

func testIdentity(t *testing.T) Identity {
	t.Helper()
	id, err := NewIdentity("synthetic-account", "synthetic-network", "synthetic-space",
		Key{"pinkha.anytype", "shared-workspace", "apple-notes-library", "native:source-id"})
	require.NoError(t, err)
	return id
}
func testInput(id Identity) Input {
	return Input{Source: id.Scope.Key, OperationID: "opaque-operation-id", PayloadHash: strings.Repeat("a", 64),
		SourceHash: strings.Repeat("b", 64), Title: "תורה", Paragraph: "בראשית"}
}
func TestSourceIdentityIsStableAcrossOperationsAndExactAcrossScopes(t *testing.T) {
	id := testIdentity(t)
	first, err := NativeRoot(id)
	require.NoError(t, err)
	input := testInput(id)
	binding, err := NewBinding(id, input)
	require.NoError(t, err)
	input.OperationID = "replacement-runtime-operation"
	input.SourceHash = strings.Repeat("c", 64)
	input.Paragraph = "עדכון"
	changed, err := NewBinding(id, input)
	require.NoError(t, err)
	require.Equal(t, binding.Identity, changed.Identity)
	require.NotEqual(t, binding.Fingerprint, changed.Fingerprint)
	again, err := NativeRoot(changed.Identity)
	require.NoError(t, err)
	require.Equal(t, first.Id, again.Id)
	require.True(t, bytes.Equal(first.RawChange, again.RawChange))
	for _, mutate := range []func(*Scope){
		func(s *Scope) { s.AccountID += "x" }, func(s *Scope) { s.NetworkID += "x" }, func(s *Scope) { s.SpaceID += "x" },
		func(s *Scope) { s.Key.ProviderID += "x" }, func(s *Scope) { s.Key.WorkspaceID += "x" },
		func(s *Scope) { s.Key.SourceNamespace += "x" }, func(s *Scope) { s.Key.SourceID += "x" },
	} {
		scope := id.Scope
		mutate(&scope)
		other, err := NewIdentity(scope.AccountID, scope.NetworkID, scope.SpaceID, scope.Key)
		require.NoError(t, err)
		root, err := NativeRoot(other)
		require.NoError(t, err)
		require.NotEqual(t, first.Id, root.Id)
	}
	key := id.Scope.Key
	key.SourceID = "caf\u00e9"
	nfc, err := NewIdentity(id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, key)
	require.NoError(t, err)
	key.SourceID = "cafe\u0301"
	nfd, err := NewIdentity(id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, key)
	require.NoError(t, err)
	require.NotEqual(t, nfc.Digest, nfd.Digest)
}
func TestSourceRevisionUsesNativeFrontierAndInputOwnsPrevious(t *testing.T) {
	id := testIdentity(t)
	root, err := NativeRoot(id)
	require.NoError(t, err)
	rev, err := Revision(id, root.Id, []string{"head-b", "head-a"})
	require.NoError(t, err)
	reordered, err := Revision(id, root.Id, []string{"head-a", "head-b"})
	require.NoError(t, err)
	require.Equal(t, rev, reordered)
	next, err := Revision(id, root.Id, []string{"head-after-a-b-a"})
	require.NoError(t, err)
	require.NotEqual(t, rev, next)
	input := testInput(id)
	input.Previous = &Reference{id.LogicalID, root.Id, id.ProjectionID, rev}
	binding, err := NewBinding(id, input)
	require.NoError(t, err)
	input.Previous.Revision = next
	require.Equal(t, rev, binding.Input.Previous.Revision)
	_, err = Revision(id, root.Id, []string{"same", "same"})
	require.Error(t, err)
}
func TestSourceRootIsCanonicalAndDoesNotProveSignedBootstrap(t *testing.T) {
	id := testIdentity(t)
	root, err := NativeRoot(id)
	require.NoError(t, err)
	got, err := VerifyRoot(root)
	require.NoError(t, err)
	require.Equal(t, id, got)
	_, _, err = VerifyEnvelope(root, root)
	require.Error(t, err)
	altered := *root
	altered.RawChange = append(bytes.Clone(root.RawChange), ' ')
	_, err = VerifyRoot(&altered)
	require.Error(t, err)
	raw, err := RootPayload(id)
	require.NoError(t, err)
	_, err = ParseRootPayload(append(raw, ' '))
	require.Error(t, err)
	key := id.Scope.Key
	key.SourceID = strings.Repeat("\x01", 8192)
	_, err = NewIdentity(strings.Repeat("\x01", 8192), id.Scope.NetworkID, id.Scope.SpaceID, key)
	require.Error(t, err)
}

func TestSourceForeignPreviousRootRejectedBeforeReservation(t *testing.T) {
	id := testIdentity(t)
	root, err := NativeRoot(id)
	require.NoError(t, err)
	revision, err := Revision(id, root.Id, []string{root.Id})
	require.NoError(t, err)
	input := testInput(id)
	input.Previous = &Reference{id.LogicalID, "another-valid-looking-native-root", id.ProjectionID, revision}
	_, err = NewBinding(id, input)
	require.ErrorIs(t, err, ErrScope)
}
