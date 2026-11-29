package migrationnative

import (
    "bytes"
    "context"
    "encoding/json"
    "reflect"
    "testing"
    "time"
    "unicode/utf16"

    "github.com/anyproto/any-store/v2/anyenc"
    "github.com/anyproto/any-sync-sdk/space"
    "github.com/anyproto/any/internal/editor"
    "github.com/stretchr/testify/require"
)

// These are new source-only regressions, NOT_RUN. They reuse the original
// nativeConfig/seeds/real Store and current-writer providers. No fake native
// service, copied private DB, synthetic version or projection is admitted.
func structuralKeyboardUnactivatedFixture(t *testing.T) *structuralEditorStoreFixture {
    t.Helper()
    ctx,cancel:=context.WithTimeout(context.Background(),4*time.Minute)
    f:=&structuralEditorStoreFixture{t:t,ctx:ctx,cfg:nativeConfig(t.TempDir(),localNetwork(t)),
        seeds:newSeeds(t),originalText:"שָׁלוֹם 🌱 e\u0301"}
    t.Cleanup(func(){if f.sdk!=nil { _=f.sdk.Close() };cancel()})
    f.open()
    owner,err:=space.CreateCurrentWriter(ctx,f.sp,space.CreateObjectOpts{Type:"page"})
    require.NoError(t,err);f.objectID=owner.ObjectID
    created,err:=editor.CreateCurrentWriter(ctx,f.sp,f.objectID,editor.Dataset,editor.CreateInput{
        Type:editor.TypeParagraph,Text:f.originalText,Pos:"m",
        Style:map[string]any{"fixture":map[string]any{"retain":true,"unicode":"é e\u0301"}},
    })
    require.NoError(t,err);require.Empty(t,created.Rejections);require.Len(t,created.RecordIds,1)
    f.blockID=created.RecordIds[0]
    return f
}

func structuralKeyboardDiscovery(t *testing.T,f *structuralEditorStoreFixture) *space.StructuralEditorDiscovery {
    t.Helper()
    service,ok:=f.sp.Objects().(space.StructuralEditorDiscoveryService)
    require.True(t,ok,"the actual optional discovery extension is mandatory")
    value,err:=service.DiscoverStructuralEditor(f.ctx,space.StructuralEditorDiscoveryRequest{
        Contract:space.StructuralEditorDiscoveryContract,ObjectID:f.objectID,
    })
    require.NoError(t,err);require.NotNil(t,value)
    require.Equal(t,space.StructuralEditorDiscoveryContract,value.Contract)
    require.Equal(t,f.spaceID,value.Binding.SpaceID);require.Equal(t,f.objectID,value.Binding.ObjectID)
    require.Len(t,value.Binding.StoreID,64);require.NotEmpty(t,value.Binding.AccountID)
    require.Empty(t,value.Binding.OperationID,"discovery must not reserve a writer operation")
    require.True(t,value.CurrentSignedFrontierVerified)
    require.True(t,value.CurrentStoreWriterCheckedAtCapture)
    require.False(t,value.CurrentWriterLeaseGranted)
    return value
}

func TestStructuralDiscoveryActualANYStoreAbsenceActivationAndColdOpen(t *testing.T) {
    f:=structuralKeyboardUnactivatedFixture(t)
    before,err:=editor.Get(f.ctx,f.sp,f.objectID,editor.Dataset,f.blockID)
    require.NoError(t,err)
    absent:=structuralKeyboardDiscovery(t,f)
    require.True(t,absent.EpochAbsent);require.Nil(t,absent.Read)
    captured,err:=f.activation.CaptureStructuralActivation(f.ctx,space.StructuralActivationCapture{
        Contract:space.StructuralActivationRecordServiceContract,ObjectID:f.objectID,
        OperationID:structuralStoreDigest("keyboard-discovery-seed"),
    })
    require.NoError(t,err)
    require.Equal(t,absent.Binding.StoreID,captured.Binding.StoreID)
    seedInput:=space.StructuralActivationInput{Contract:space.StructuralActivationRecordServiceContract,
        Binding:captured.Binding,ExpectedSeedSHA256:captured.SeedSHA256}
    prepared,err:=f.activation.PrepareStructuralActivation(f.ctx,seedInput)
    require.NoError(t,err);require.False(t,prepared.NativeRecordObserved);require.False(t,prepared.ProjectionQualified)
    seed,err:=f.activation.CommitStructuralActivation(f.ctx,seedInput)
    require.NoError(t,err);require.Equal(t,prepared.ChangeID,seed.ChangeID)
    require.True(t,seed.NativeRecordObserved);require.False(t,seed.ProjectionQualified)
    seedOnly:=structuralKeyboardDiscovery(t,f)
    require.True(t,seedOnly.EpochAbsent);require.Nil(t,seedOnly.Read,"a seed is not an epoch/read")
    binding:=captured.Binding;binding.OperationID=structuralStoreDigest("keyboard-discovery-distinct-epoch")
    f.epochInput=space.StructuralEditorEpochInput{Contract:space.StructuralEditorServiceContract,
        Binding:binding,SeedActivationCID:seed.ChangeID,ExpectedSeedSHA256:seed.SeedSHA256}
    epochPrepared,err:=f.api.PrepareStructuralEditorEpoch(f.ctx,f.epochInput)
    require.NoError(t,err);require.False(t,epochPrepared.ProjectionQualified)
    f.epoch,err=f.api.CommitStructuralEditorEpoch(f.ctx,f.epochInput)
    require.NoError(t,err);require.Equal(t,epochPrepared.ChangeID,f.epoch.ChangeID)
    require.False(t,f.epoch.ProjectionQualified)
    current:=structuralKeyboardDiscovery(t,f)
    require.False(t,current.EpochAbsent);require.NotNil(t,current.Read)
    require.Equal(t,f.epoch.ChangeID,current.Read.EpochCID)
    require.Equal(t,seed.ChangeID,current.Read.SeedActivationCID)
    require.Equal(t,seed.SeedSHA256,current.Read.SeedSHA256)
    require.Equal(t,f.originalText,current.Read.Blocks[0].RawText)
    old:=f.sp.Objects().(space.StructuralEditorDiscoveryService)
    f.close()
    refused,err:=old.DiscoverStructuralEditor(f.ctx,space.StructuralEditorDiscoveryRequest{
        Contract:space.StructuralEditorDiscoveryContract,ObjectID:f.objectID})
    require.Error(t,err);require.Nil(t,refused)
    // A newly opened client supplies NO remembered epoch CID. The public
    // optional capture discovers the actual unique signed epoch and read.
    f.open()
    cold:=structuralKeyboardDiscovery(t,f)
    require.False(t,cold.EpochAbsent)
    require.Equal(t,current.Binding.StoreID,cold.Binding.StoreID)
    require.Equal(t,current.Read.EpochCID,cold.Read.EpochCID)
    require.Equal(t,current.Read.ProjectionSHA256,cold.Read.ProjectionSHA256)
    require.Equal(t,current.NativeFrontier,cold.NativeFrontier)
    after,err:=editor.Get(f.ctx,f.sp,f.objectID,editor.Dataset,f.blockID)
    require.NoError(t,err);require.Equal(t,before,after,"derived reads never rewrite ordinary CRDT/_ver")
}

func structuralKeyboardRequestFor(t *testing.T,f *structuralEditorStoreFixture,view *space.StructuralEditorRead,
    id,action,draft string,location,length int,label string) editor.StructuralKeyboardRequest {
    t.Helper()
    var block *space.StructuralEditorBlock
    for i:=range view.Blocks { if view.Blocks[i].ID==id { block=&view.Blocks[i] } }
    require.NotNil(t,block)
    return editor.StructuralKeyboardRequest{
        Contract:editor.StructuralKeyboardContract,ObjectID:f.objectID,EpochCID:view.EpochCID,
        OperationID:structuralStoreDigest(label),Action:action,
        ExpectedProjectionSHA256:view.ProjectionSHA256,ExpectedNativeParents:append([]string(nil),view.NativeFrontier...),
        BlockID:id,StateWriter:block.StateWriter,ContentSHA256:block.ContentSHA256,RawText:block.RawText,
        DraftText:draft,SelectionUTF16:location,SelectionLengthUTF16:length,
    }
}

func structuralKeyboardUnknownFields(t *testing.T,view *space.StructuralEditorRead) {
    t.Helper()
    for _,block:=range view.Blocks {
        value,err:=(&anyenc.Parser{}).Parse(block.CanonicalContent)
        require.NoError(t,err)
        require.True(t,value.GetBool("style","fixture","retain"))
        require.Equal(t,"é e\u0301",value.GetString("style","fixture","unicode"))
        require.Nil(t,value.Get("_ver"),"derived content never invents a native legacy version")
    }
}

func TestStructuralKeyboardActualANYStoreReturnBackspaceAndColdIntent(t *testing.T) {
    f:=newStructuralEditorStoreFixture(t,"keyboard-return-join")
    first:=f.read();draft:=f.originalText+" tail"
    request:=structuralKeyboardRequestFor(t,f,first,f.blockID,"return",draft,
        len(utf16.Encode([]rune(f.originalText))),0,"keyboard-return")
    proposal,err:=editor.CaptureStructuralKeyboard(f.ctx,f.api,request)
    require.NoError(t,err);require.NotNil(t,proposal)
    require.True(t,reflect.DeepEqual(request,proposal.Request))
    require.Len(t,proposal.Input.Group.Births,1);require.Len(t,proposal.Input.Group.Writes,1)
    require.Empty(t,proposal.Input.Group.Consumes);require.NotNil(t,proposal.FocusBirth)
    require.False(t,proposal.CurrentWriterLeaseGranted)
    frozen,err:=json.Marshal(proposal.Input);require.NoError(t,err)
    prepared,err:=f.api.PrepareStructuralEditorGroup(f.ctx,proposal.Input)
    require.NoError(t,err);require.False(t,prepared.NativeRecordObserved);require.False(t,prepared.ProjectionQualified)
    f.close();f.open()
    var same space.StructuralEditorGroupInput
    require.NoError(t,json.Unmarshal(frozen,&same))
    status,err:=f.api.StructuralEditorGroupStatus(f.ctx,same)
    require.NoError(t,err);require.Equal(t,prepared.ChangeID,status.ChangeID)
    stored,err:=f.api.CommitStructuralEditorGroup(f.ctx,same)
    require.NoError(t,err);require.True(t,stored.NativeRecordObserved);require.False(t,stored.ProjectionQualified)
    split:=f.read()
    require.Len(t,split.Blocks,2)
    require.Equal(t,f.blockID,split.Blocks[0].ID)
    require.Equal(t,f.originalText,split.Blocks[0].RawText);require.Equal(t," tail",split.Blocks[1].RawText)
    require.Len(t,stored.NativeRecordIDs,2)
    require.Equal(t,stored.NativeRecordIDs[1],split.Blocks[1].ID,"birth comes from the actual signed native record")
    structuralKeyboardUnknownFields(t,split)
    joined:=structuralKeyboardRequestFor(t,f,split,split.Blocks[1].ID,"backspace"," tail!",0,0,"keyboard-backspace")
    previous:=split.Blocks[0]
    joined.PreviousID=previous.ID;joined.PreviousStateWriter=previous.StateWriter
    joined.PreviousContentSHA256=previous.ContentSHA256
    joined.PreviousRawText=previous.RawText;joined.PreviousDraftText=previous.RawText
    merge,err:=editor.CaptureStructuralKeyboard(f.ctx,f.api,joined)
    require.NoError(t,err)
    require.Len(t,merge.Input.Group.Guards,2);require.Len(t,merge.Input.Group.Writes,1)
    require.Equal(t,[]string{split.Blocks[1].ID},merge.Input.Group.Consumes)
    require.Empty(t,merge.Input.Group.Births)
    receipt:=f.commit(merge.Input)
    result:=f.read();require.Len(t,result.Blocks,1)
    require.True(t,bytes.Equal([]byte(draft+"!"),[]byte(result.Blocks[0].RawText)))
    structuralKeyboardUnknownFields(t,result)
    f.close();f.open()
    recovered,err:=f.api.StructuralEditorGroupStatus(f.ctx,merge.Input)
    require.NoError(t,err);require.Equal(t,receipt.ChangeID,recovered.ChangeID)
    require.Equal(t,result.ProjectionSHA256,f.read().ProjectionSHA256)
}

func TestStructuralKeyboardActualANYStoreRefusesStaleUTF16AndForeignBinding(t *testing.T) {
    f:=newStructuralEditorStoreFixture(t,"keyboard-guard")
    before:=f.read()
    seed:=structuralKeyboardRequestFor(t,f,before,f.blockID,"return","A🌱B",3,0,"keyboard-valid")
    for _,mode:=range []string{"surrogate","source","frontier","whole-text"} {
        in:=seed;in.OperationID=structuralStoreDigest("keyboard-refusal-"+mode)
        switch mode {
        case "surrogate":in.SelectionUTF16=2
        case "source":in.ContentSHA256=structuralStoreDigest("different")
        case "frontier":in.ExpectedNativeParents=[]string{f.objectID}
        case "whole-text":in.RawText="different rendered text"
        }
        result,err:=editor.CaptureStructuralKeyboard(f.ctx,f.api,in)
        require.Error(t,err,mode);require.Nil(t,result)
        current:=f.read();require.Equal(t,before.NativeFrontier,current.NativeFrontier)
        require.Equal(t,before.ProjectionSHA256,current.ProjectionSHA256)
    }
    proposal,err:=editor.CaptureStructuralKeyboard(f.ctx,f.api,seed);require.NoError(t,err)
    foreign:=structuralStoreCloneInput(t,proposal.Input)
    foreign.Binding.StoreID=structuralStoreDigest("foreign Store generation")
    refused,err:=f.api.PrepareStructuralEditorGroup(f.ctx,foreign)
    require.Error(t,err);require.Nil(t,refused)
    require.Equal(t,before.NativeFrontier,f.read().NativeFrontier)
}

func TestStructuralKeyboardActualANYStoreRefusesMarkedBindingsWithoutLoss(t *testing.T) {
    f:=newStructuralEditorStoreFixture(t,"keyboard-marked")
    stored:=f.commit(f.captureInput("keyboard-marked-original"))
    before:=f.read();structuralStoreCaptureView(t,f,before,stored.ChangeID)
    input:=structuralKeyboardRequestFor(t,f,before,f.blockID,"return",before.Blocks[0].DisplayText,0,0,"keyboard-marked-refusal")
    proposal,err:=editor.CaptureStructuralKeyboard(f.ctx,f.api,input)
    require.Error(t,err);require.Nil(t,proposal)
    after:=f.read();require.Equal(t,before.Blocks,after.Blocks);require.Equal(t,before.Bindings,after.Bindings)
    require.Equal(t,before.NativeFrontier,after.NativeFrontier)
}
