package server

import (
    "context"
    "encoding/json"
    "net/http"
    "net/http/httptest"
    "os"
    "strings"
    "testing"
    "time"

    "github.com/anyproto/any-sync-sdk/space"
    "github.com/anyproto/any/internal/api"
    "github.com/anyproto/any/internal/editor"
    "github.com/labstack/echo/v4"
    "github.com/stretchr/testify/require"
)

func TestStructuralHTTPRejectsIncompleteDuplicateAndAliasedInputs(t *testing.T) {
    valid:=space.StructuralEditorReadRequest{Contract:space.StructuralEditorServiceContract,ObjectID:"object",EpochCID:"epoch"}
    raw,err:=json.Marshal(valid);require.NoError(t,err)
    var read space.StructuralEditorReadRequest
    require.NoError(t,structuralDecode(raw,&read));require.Equal(t,valid,read)
    for _,bad:=range []string{
        `{"Contract":"pinkha-structural-editor-service-v2","ObjectID":"object"}`,
        `{"Contract":"pinkha-structural-editor-service-v2","ObjectID":"object","EpochCID":null}`,
        `{"contract":"pinkha-structural-editor-service-v2","ObjectID":"object","EpochCID":"epoch"}`,
        `{"Contract":"a","Contract":"b","ObjectID":"object","EpochCID":"epoch"}`,
        string(raw)+string(raw),
    } { require.Error(t,structuralDecode([]byte(bad),&read)) }
    var group space.StructuralEditorGroupInput
    require.Error(t,structuralDecode([]byte(`{"Group":{"Kind":"edit","Kind":"structural"}}`),&group))
}

func TestStructuralHTTPPreservesNativeReceiptAlongsideError(t *testing.T) {
    e:=echo.New();rec:=httptest.NewRecorder()
    c:=e.NewContext(httptest.NewRequest(http.MethodPost,"/",nil),rec)
    receipt:=space.StructuralEditorGroupReceipt{Contract:space.StructuralEditorServiceContract,
        ChangeID:"actual-field-retention-codec-fixture",NativeRecordObserved:true,
        State:"stored-awaiting-current-read",ProjectionQualified:false}
    require.NoError(t,structuralHTTPResult(c,&receipt,context.Canceled))
    var wire struct{ Contract string;Result space.StructuralEditorGroupReceipt;Error structuralHTTPError }
    require.NoError(t,json.Unmarshal(rec.Body.Bytes(),&wire))
    require.Equal(t,structuralHTTPContract,wire.Contract);require.Equal(t,receipt,wire.Result)
    require.Equal(t,"cancelled",wire.Error.Kind);require.False(t,wire.Result.ProjectionQualified)
}

// Existing original isolated network/SDK fixture, with the same original run
// token minting and gate publication used by bootEngine. No account data from a
// real user and no synthetic service/provider/read is used.
func structuralHTTPNativeFixture(t *testing.T) (*deps,*echo.Echo,space.Space,string,string,string) {
    t.Helper()
    configured,err:=os.ReadFile(stagingPath);require.NoError(t,err,"selected test cannot skip a missing local network")
    local,err:=os.ReadFile("../pinkha/migrationnative/testdata/local.yml");require.NoError(t,err)
    require.Equal(t,local,configured,"only the original disposable local network is allowed")
    d,teardown:=newTestDeps(t);t.Cleanup(teardown)
    d.eng.networkID=d.networkId
    d.eng.runID,err=mintControlToken();require.NoError(t,err)
    d.gate.resetForEngine(d.eng)
    router:=buildEcho(d)
    spaceID,objectID:=setupBlocksFixture(t,router)
    ctx,cancel:=context.WithTimeout(context.Background(),30*time.Second);defer cancel()
    sp,err:=d.sdk.Spaces().Get(ctx,spaceID);require.NoError(t,err)
    created,err:=editor.CreateCurrentWriter(ctx,sp,objectID,editor.Dataset,editor.CreateInput{
        Type:editor.TypeParagraph,Text:"אב 🌱 tail",Pos:"m",Style:map[string]any{"unknown":true}})
    require.NoError(t,err);require.Empty(t,created.Rejections);require.Len(t,created.RecordIds,1)
    return d,router,sp,spaceID,objectID,created.RecordIds[0]
}

func TestStructuralHTTPActualBoundEngineActivationKeyboardAndReadback(t *testing.T) {
    d,router,sp,spaceID,objectID,_:=structuralHTTPNativeFixture(t)
    ctx,cancel:=context.WithTimeout(context.Background(),30*time.Second);defer cancel()
    base:="/v1/pinkha/bound/spaces/"+spaceID+"/objects/"+objectID+"/structural"
    headers:=map[string]string{api.ExpectedAccountHeader:d.eng.account,api.ExpectedRunHeader:d.eng.runID}
    call:=func(role string,input any,target any) {
        t.Helper();body,marshalErr:=json.Marshal(input);require.NoError(t,marshalErr)
        response:=doJSONH(t,router,http.MethodPost,base+"/"+role,string(body),headers)
        require.Equal(t,http.StatusOK,response.Code,response.Body.String())
        require.Equal(t,d.eng.account,response.Header().Get(api.BoundAccountHeader))
        require.Equal(t,d.eng.runID,response.Header().Get(api.BoundRunHeader))
        var envelope struct{ Contract string;Result json.RawMessage;Error *structuralHTTPError }
        require.NoError(t,json.Unmarshal(response.Body.Bytes(),&envelope))
        require.Equal(t,structuralHTTPContract,envelope.Contract);require.Nil(t,envelope.Error)
        require.NoError(t,json.Unmarshal(envelope.Result,target))
    }
    cap:=doJSONH(t,router,http.MethodGet,base+"/capabilities","",headers)
    require.Equal(t,http.StatusOK,cap.Code)
    var capabilities map[string]any;require.NoError(t,json.Unmarshal(cap.Body.Bytes(),&capabilities))
    require.Equal(t,false,capabilities["runtimeQualified"]);require.Equal(t,false,capabilities["keyboardActivated"])
    var absent space.StructuralEditorDiscovery
    call("discover",space.StructuralEditorDiscoveryRequest{Contract:space.StructuralEditorDiscoveryContract,ObjectID:objectID},&absent)
    require.True(t,absent.EpochAbsent);require.Nil(t,absent.Read)
    var source space.StructuralActivationSource
    call("activation/capture",space.StructuralActivationCapture{Contract:space.StructuralActivationRecordServiceContract,
        ObjectID:objectID,OperationID:inlineHTTPHash([]byte("structural-http-seed"))},&source)
    seedInput:=space.StructuralActivationInput{Contract:space.StructuralActivationRecordServiceContract,
        Binding:source.Binding,ExpectedSeedSHA256:source.SeedSHA256}
    var seedPrepared,seed space.StructuralActivationReceipt
    call("activation/prepare",seedInput,&seedPrepared);call("activation/commit",seedInput,&seed)
    require.Equal(t,seedPrepared.ChangeID,seed.ChangeID);require.True(t,seed.NativeRecordObserved)
    require.False(t,seed.ProjectionQualified)
    epochBinding:=source.Binding;epochBinding.OperationID=inlineHTTPHash([]byte("structural-http-epoch"))
    epochInput:=space.StructuralEditorEpochInput{Contract:space.StructuralEditorServiceContract,Binding:epochBinding,
        SeedActivationCID:seed.ChangeID,ExpectedSeedSHA256:seed.SeedSHA256}
    var epochPrepared,epoch space.StructuralEditorEpochReceipt
    call("epoch/prepare",epochInput,&epochPrepared);call("epoch/commit",epochInput,&epoch)
    require.Equal(t,epochPrepared.ChangeID,epoch.ChangeID);require.False(t,epoch.ProjectionQualified)
    readInput:=space.StructuralEditorReadRequest{Contract:space.StructuralEditorServiceContract,ObjectID:objectID,EpochCID:epoch.ChangeID}
    var read space.StructuralEditorRead;call("read",readInput,&read);require.Len(t,read.Blocks,1)
    original:=read.Blocks[0]
    request:=editor.StructuralKeyboardRequest{Contract:editor.StructuralKeyboardContract,ObjectID:objectID,
        EpochCID:read.EpochCID,OperationID:inlineHTTPHash([]byte("structural-http-return")),Action:"return",
        ExpectedProjectionSHA256:read.ProjectionSHA256,ExpectedNativeParents:read.NativeFrontier,
        BlockID:original.ID,StateWriter:original.StateWriter,ContentSHA256:original.ContentSHA256,
        RawText:original.RawText,DraftText:original.RawText,SelectionUTF16:5,SelectionLengthUTF16:0}
    var proposal editor.StructuralKeyboardProposal;call("keyboard/capture",request,&proposal)
    wrong:=map[string]string{api.ExpectedAccountHeader:d.eng.account,api.ExpectedRunHeader:strings.Repeat("0",64)}
    body,err:=json.Marshal(proposal.Input);require.NoError(t,err)
    denied:=doJSONH(t,router,http.MethodPost,base+"/group/prepare",string(body),wrong)
    require.Equal(t,http.StatusConflict,denied.Code)
    var unchanged space.StructuralEditorRead;call("read",readInput,&unchanged)
    require.Equal(t,read.NativeFrontier,unchanged.NativeFrontier)
    var prepared,stored space.StructuralEditorGroupReceipt
    call("group/prepare",proposal.Input,&prepared);call("group/commit",proposal.Input,&stored)
    require.Equal(t,prepared.ChangeID,stored.ChangeID);require.True(t,stored.NativeRecordObserved)
    require.False(t,stored.ProjectionQualified)
    var result space.StructuralEditorRead;call("read",readInput,&result)
    require.Len(t,result.Blocks,2);require.Equal(t,"אב 🌱",result.Blocks[0].RawText)
    require.Equal(t," tail",result.Blocks[1].RawText)
    require.True(t,result.AtomicallyPublished);require.True(t,result.Provisional)
    actual,ok:=sp.Objects().(space.StructuralEditorService);require.True(t,ok)
    independently,err:=actual.ReadStructuralEditor(ctx,readInput)
    require.NoError(t,err);require.Equal(t,result.ProjectionSHA256,independently.ProjectionSHA256)
    require.Equal(t,result.Blocks,independently.Blocks)
    d.cancelEngine()
    closed:=doJSONH(t,router,http.MethodPost,base+"/read",string(body),headers)
    require.Equal(t,http.StatusUnauthorized,closed.Code)
}
