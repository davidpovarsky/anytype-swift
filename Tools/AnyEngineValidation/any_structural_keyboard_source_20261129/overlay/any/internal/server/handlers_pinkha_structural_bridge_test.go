//go:build pinkha_structural_http_bridge

package server

import (
    "context"
    "crypto/rand"
    "encoding/hex"
    "encoding/json"
    "net/http"
    "net/http/httptest"
    "os"
    "path/filepath"
    "strings"
    "sync/atomic"
    "testing"
    "time"

    "github.com/anyproto/any-sync-sdk/space"
    "github.com/stretchr/testify/require"
)

const structuralBridgeProtocol = "pinkha-native-structural-keyboard-http-v1"

// This is a separately selected acceptance fixture. It retains the actual
// production capability flags as FALSE and creates only disposable test data.
// The DEBUG-only Swift fixture constructor is not a production activation.
func TestStructuralKeyboardRealSwiftHTTPBridge(t *testing.T) {
    handshakePath,resultPath:=os.Getenv("PINKHA_STRUCTURAL_HANDSHAKE"),os.Getenv("PINKHA_STRUCTURAL_RESULT")
    require.True(t,filepath.IsAbs(handshakePath)&&filepath.IsAbs(resultPath)&&handshakePath!=resultPath)
    for _,path:=range []string{handshakePath,resultPath} {
        _,err:=os.Lstat(path);require.True(t,os.IsNotExist(err),"stale bridge output refused")
    }
    d,router,sp,spaceID,objectID,blockID:=structuralHTTPNativeFixture(t)
    base:="/v1/pinkha/bound/spaces/"+spaceID+"/objects/"+objectID+"/structural"
    var commits,dropped atomic.Int32
    server:=httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter,r *http.Request) {
        if r.Method==http.MethodPost && r.URL.Path==base+"/group/commit" {
            number:=commits.Add(1)
            if number==1 {
                // Run the REAL bound handler and commit first. Then close the
                // actual client socket before delivering its successful ACK.
                rec:=httptest.NewRecorder();router.ServeHTTP(rec,r)
                var envelope struct { Result space.StructuralEditorGroupReceipt; Error *structuralHTTPError }
                decodeErr:=json.Unmarshal(rec.Body.Bytes(),&envelope)
                if rec.Code==http.StatusOK && decodeErr==nil && envelope.Error==nil &&
                    envelope.Result.NativeRecordObserved && !envelope.Result.ProjectionQualified {
                    if hijacker,ok:=w.(http.Hijacker);ok {
                        conn,_,err:=hijacker.Hijack()
                        if err==nil { dropped.Add(1);_ = conn.Close();return }
                    }
                }
                for key,values:=range rec.Header() { for _,value:=range values { w.Header().Add(key,value) } }
                w.WriteHeader(rec.Code);_,_ = w.Write(rec.Body.Bytes());return
            }
        }
        router.ServeHTTP(w,r)
    }))
    defer server.Close()
    nonceBytes:=make([]byte,16);_,err:=rand.Read(nonceBytes);require.NoError(t,err)
    nonce:=hex.EncodeToString(nonceBytes)
    handshake:=map[string]any{"protocol":structuralBridgeProtocol,"nonce":nonce,"baseURL":server.URL,
        "accountID":d.eng.account,"networkID":d.eng.networkID,"spaceID":spaceID,"objectID":objectID,"blockID":blockID,
        "runtimeQualified":false,"keyboardActivated":false}
    raw,err:=json.Marshal(handshake);require.NoError(t,err);require.LessOrEqual(t,len(raw),8192)
    temporary,err:=os.CreateTemp(filepath.Dir(handshakePath),".structural-handshake-");require.NoError(t,err)
    defer os.Remove(temporary.Name())
    _,err=temporary.Write(raw);require.NoError(t,err);require.NoError(t,temporary.Sync());require.NoError(t,temporary.Close())
    require.NoError(t,os.Link(temporary.Name(),handshakePath),"publish complete owned handshake once")
    t.Log("actual disposable structural HTTP bridge is ready; production capability remains inactive")

    var client struct {
        Protocol string
        Nonce string
        Completed bool
        HandshakeSHA256 string
        Projection space.StructuralEditorRead
        Changes []string
        NoSecondCommitAfterLostACK bool
        ColdDiscoveryWithoutEpochIntent bool
        RevokedOwnerRefused bool
        ProductionActivation bool
    }
    deadline:=time.NewTimer(5*time.Minute);defer deadline.Stop()
    tick:=time.NewTicker(100*time.Millisecond);defer tick.Stop()
wait:
    for {
        select {
        case <-deadline.C:t.Fatal("owned Swift structural bridge timed out without a complete result")
        case <-tick.C:
            info,err:=os.Lstat(resultPath)
            if os.IsNotExist(err) { continue }
            require.NoError(t,err);require.True(t,info.Mode().IsRegular()&&info.Size()>0&&info.Size()<=65536)
            result,err:=os.ReadFile(resultPath);require.NoError(t,err)
            dec:=json.NewDecoder(strings.NewReader(string(result)));dec.DisallowUnknownFields()
            require.NoError(t,dec.Decode(&client))
            break wait
        }
    }
    require.Equal(t,structuralBridgeProtocol,client.Protocol);require.Equal(t,nonce,client.Nonce)
    require.Equal(t,inlineHTTPHash(raw),client.HandshakeSHA256)
    require.True(t,client.Completed);require.False(t,client.ProductionActivation)
    require.True(t,client.NoSecondCommitAfterLostACK);require.True(t,client.ColdDiscoveryWithoutEpochIntent)
    require.True(t,client.RevokedOwnerRefused)
    require.EqualValues(t,1,dropped.Load(),"one original successful commit ACK was actually lost")
    require.EqualValues(t,4,commits.Load(),"Return, join, undo, redo only; reconciliation cannot resend Return")
    require.Len(t,client.Changes,4)
    unique:=map[string]bool{}
    for _,id:=range client.Changes { require.NotEmpty(t,id);require.False(t,unique[id]);unique[id]=true }
    ctx,cancel:=context.WithTimeout(context.Background(),20*time.Second);defer cancel()
    native,ok:=sp.Objects().(space.StructuralEditorDiscoveryService);require.True(t,ok)
    current,err:=native.DiscoverStructuralEditor(ctx,space.StructuralEditorDiscoveryRequest{
        Contract:space.StructuralEditorDiscoveryContract,ObjectID:objectID})
    require.NoError(t,err);require.False(t,current.EpochAbsent);require.NotNil(t,current.Read)
    require.Equal(t,client.Projection,*current.Read,"independent native signed projection must match the Swift result")
    require.Len(t,current.Read.Blocks,1);require.Equal(t,blockID,current.Read.Blocks[0].ID)
    require.Equal(t,"אב 🌱 tail!",current.Read.Blocks[0].RawText)
    for _,id:=range client.Changes {
        seen:=0
        for _,outcome:=range current.Read.Outcomes { if outcome.ChangeID==id { seen++;require.Equal(t,"applied-provisionally",string(outcome.Status)) } }
        require.Equal(t,1,seen,"every actual Swift operation has one native provisional outcome")
    }
    require.True(t,current.Read.CurrentSignedFrontierVerified);require.True(t,current.Read.AtomicallyPublished)
    require.True(t,current.Read.Provisional);require.False(t,current.Read.CurrentWriterLeaseGranted)
    t.Log("qualified actual Swift Host round-trip with lost ACK, immutable reconciliation, inverse and cold discovery")
}
