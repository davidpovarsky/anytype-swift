package object

import (
    "context"
    "testing"

    "github.com/anyproto/any-sync-sdk/internal/crdt"
    "github.com/anyproto/any-sync-sdk/internal/migrationintent"
    "github.com/anyproto/any-sync-sdk/internal/structural"
    "github.com/stretchr/testify/require"
)

// Original encrypted native-tree fixture: negative records are genuinely
// signed/appended using the inherited fixture, never injected as a fake read.
func TestStructuralDiscoveryRejectsCompetingSignedEpochWithoutPublication(t *testing.T) {
    f,request:=editorEpochNativeFixture(t,"discovery-competing")
    stored:=editorEpochNativeCommit(t,f,request)
    original,err:=f.obj.DiscoverStructuralEditorProjection(f.ctx,DefaultStructuralHistoryLimits(),
        crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
    require.NoError(t,err);require.False(t,original.EpochAbsent)
    require.Equal(t,stored.ChangeID,original.Read.EpochCID)
    entry,err:=f.journal.LoadStructuralActivation(f.ctx,request.Binding)
    require.NoError(t,err)
    manifest,err:=structuralEditorEpochParse(entry.Payload);require.NoError(t,err)
    manifest.OperationID=migrationintent.Digest([]byte("second genuine signed discovery epoch"))
    manifest.NativeParents=append([]string(nil),f.obj.Tree().Heads()...)
    payload,err:=structuralEditorEpochEncode(manifest);require.NoError(t,err)
    position:=f.obj.Controller().StructuralProjectionPosition()
    raw:=activationReplayAppend(t,f,payload,StructuralEditorEpochDataset)
    value,err:=f.obj.DiscoverStructuralEditorProjection(f.ctx,DefaultStructuralHistoryLimits(),
        crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
    require.Error(t,err);require.ErrorIs(t,err,ErrStructuralEditorEpochAmbiguous);require.Nil(t,value)
    require.Equal(t,position,f.obj.Controller().StructuralProjectionPosition())
    retained,err:=f.obj.Tree().Storage().Get(f.ctx,raw.Id)
    require.NoError(t,err);require.Equal(t,raw.RawChange,retained.RawChange)
}

func TestStructuralDiscoveryRejectsMalformedSignedEpochAndCancelledOwner(t *testing.T) {
    f,request:=editorEpochNativeFixture(t,"discovery-malformed")
    cancelled,cancel:=context.WithCancel(f.ctx);cancel()
    stopped,stopErr:=f.obj.DiscoverStructuralEditorProjection(cancelled,DefaultStructuralHistoryLimits(),
        crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
    require.ErrorIs(t,stopErr,context.Canceled);require.Nil(t,stopped)
    _=editorEpochNativePrepared(t,f,request)
    entry,err:=f.journal.LoadStructuralActivation(f.ctx,request.Binding);require.NoError(t,err)
    manifest,err:=structuralEditorEpochParse(entry.Payload);require.NoError(t,err)
    manifest.SeedCheckpointSHA256=migrationintent.Digest([]byte("wrong checkpoint"))
    payload,err:=structuralEditorEpochEncode(manifest);require.NoError(t,err)
    _=activationReplayAppend(t,f,payload,StructuralEditorEpochDataset)
    position:=f.obj.Controller().StructuralProjectionPosition()
    value,err:=f.obj.DiscoverStructuralEditorProjection(f.ctx,DefaultStructuralHistoryLimits(),
        crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
    require.Error(t,err);require.Nil(t,value)
    require.Equal(t,position,f.obj.Controller().StructuralProjectionPosition())
}
