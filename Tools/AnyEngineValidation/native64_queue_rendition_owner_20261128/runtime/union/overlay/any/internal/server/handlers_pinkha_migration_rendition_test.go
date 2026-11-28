package server

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/labstack/echo/v4"
	"github.com/stretchr/testify/require"
)

func renditionHTTPDigest(body []byte) string {
	sum := sha256.Sum256(body)
	return hex.EncodeToString(sum[:])
}

func renditionHTTPHeader(t *testing.T, storeID, source string, spec []byte) string {
	t.Helper()
	request := api.MigrationPrepareRequest{Contract: space.PreparedMigrationContract, StoreID: storeID,
		PlanID: strings.Repeat("a", 64), PlanSHA256: strings.Repeat("b", 64), SourceKey: source,
		SpecBase64: base64.StdEncoding.EncodeToString(spec), SpecSHA256: renditionHTTPDigest(spec)}
	raw, err := json.Marshal(request)
	require.NoError(t, err)
	return base64.StdEncoding.EncodeToString(raw)
}

type renditionHTTPCountingReader struct {
	reader io.Reader
	calls int
}

func (r *renditionHTTPCountingReader) Read(p []byte) (int, error) {
	r.calls++
	return r.reader.Read(p)
}

func renditionHTTPContext(t *testing.T, raw []byte, size int64) (echo.Context, *renditionHTTPCountingReader) {
	t.Helper()
	reader := &renditionHTTPCountingReader{reader: bytes.NewReader([]byte("must remain unread by metadata parsing"))}
	request := httptest.NewRequest(http.MethodPut, "/rendition/prepare", reader)
	request.ContentLength = size
	request.Header.Set(echo.HeaderContentType, "application/octet-stream")
	request.Header.Set(api.MigrationFileMetadataHeader, renditionHTTPHeader(t, strings.Repeat("c", 64), "rendition/wire", raw))
	c := echo.New().NewContext(request, httptest.NewRecorder())
	c.SetParamNames("intentId")
	c.SetParamValues(strings.Repeat("d", 64))
	return c, reader
}

func renditionHTTPWireBase() map[string]any {
	return map[string]any{
		"ownerObjectId": "explicit-owner", "variant": "exif", "name": "", "mime": "image/jpeg",
		"size": int64(0), "contentSHA256": renditionHTTPDigest(nil),
		"original": map[string]any{"kind": "inlineFile", "intentId": strings.Repeat("e", 64),
			"fingerprint": strings.Repeat("f", 64), "fileId": "original-file",
			"sourceKey": "source/original", "specSHA256": strings.Repeat("a", 64)},
	}
}

func TestPreparedRenditionHTTPStrictMetadataBeforeAnyBodyRead(t *testing.T) {
	for _, size := range []int64{0, 4095, 4096, 512 << 20} {
		value := renditionHTTPWireBase()
		value["size"] = size
		raw, err := json.Marshal(value)
		require.NoError(t, err)
		c, reader := renditionHTTPContext(t, raw, size)
		input, spec, err := migrationRenditionInput(c)
		require.NoError(t, err)
		require.Equal(t, raw, input.SourceSpec)
		require.Equal(t, renditionHTTPDigest(raw), input.SpecSHA256)
		require.Equal(t, size, spec.Size)
		require.Equal(t, "exif", spec.Variant)
		require.Equal(t, "image/jpeg", spec.Mime, "metadata parsing must not infer image bytes")
		require.Zero(t, reader.calls)
	}
	tests := []struct { name, nested, field string; value any; omit bool }{
		{"missing-original", "", "original", nil, true},
		{"null-original", "", "original", nil, false},
		{"unknown-signed-bytes", "", "rawChange", "caller signed bytes", false},
		{"unknown-content-root", "", "rootCid", "caller root", false},
		{"missing-name", "", "name", nil, true},
		{"null-size", "", "size", nil, false},
		{"negative-size", "", "size", int64(-1), false},
		{"too-large", "", "size", int64(512<<20)+1, false},
		{"empty-variant", "", "variant", "", false},
		{"original-tag", "", "variant", "original", false},
		{"control-tag", "", "variant", "small\x00", false},
		{"long-tag", "", "variant", strings.Repeat("x", 129), false},
		{"foreign-owner-shape", "", "ownerObjectId", strings.Repeat("x", 257), false},
		{"long-UTF8-name", "", "name", strings.Repeat("א", 513), false},
		{"hash-uppercase", "", "contentSHA256", strings.ToUpper(renditionHTTPDigest(nil)), false},
		{"source-kind", "original", "kind", "fileRenditionV1", false},
		{"missing-original-intent", "original", "intentId", nil, true},
		{"null-original-fingerprint", "original", "fingerprint", nil, false},
		{"bad-original-intent", "original", "intentId", "not a digest", false},
		{"bad-original-source", "original", "sourceKey", "", false},
		{"unknown-original", "original", "parent", "foreign", false},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			value := renditionHTTPWireBase()
			target := value
			if test.nested != "" { target = value[test.nested].(map[string]any) }
			if test.omit { delete(target, test.field) } else { target[test.field] = test.value }
			raw, err := json.Marshal(value)
			require.NoError(t, err)
			c, reader := renditionHTTPContext(t, raw, 0)
			_, _, err = migrationRenditionInput(c)
			require.Error(t, err)
			require.Zero(t, reader.calls)
		})
	}
	raw, err := json.Marshal(renditionHTTPWireBase())
	require.NoError(t, err)
	for _, bad := range []string{
		strings.Replace(string(raw), "\"variant\":\"exif\"", "\"variant\":\"exif\",\"variant\":\"small\"", 1),
		strings.Replace(string(raw), "\"fingerprint\":", "\"Fingerprint\":", 1),
		string(raw) + " {}",
	} {
		c, reader := renditionHTTPContext(t, []byte(bad), 0)
		_, _, err := migrationRenditionInput(c)
		require.Error(t, err)
		require.Zero(t, reader.calls)
	}
	for _, mode := range []string{"duplicate-header", "noncanonical-header", "body-length", "content-type", "spec-digest"} {
		t.Run(mode, func(t *testing.T) {
			c, reader := renditionHTTPContext(t, raw, 0)
			switch mode {
			case "duplicate-header": c.Request().Header.Add(api.MigrationFileMetadataHeader, c.Request().Header.Get(api.MigrationFileMetadataHeader))
			case "noncanonical-header": c.Request().Header.Set(api.MigrationFileMetadataHeader, c.Request().Header.Get(api.MigrationFileMetadataHeader)+"\n")
			case "body-length": c.Request().ContentLength = 1
			case "content-type": c.Request().Header.Set(echo.HeaderContentType, "image/jpeg")
			case "spec-digest":
				metadata, err := base64.StdEncoding.DecodeString(c.Request().Header.Get(api.MigrationFileMetadataHeader))
				require.NoError(t, err)
				var request api.MigrationPrepareRequest
				require.NoError(t, json.Unmarshal(metadata, &request))
				request.SpecSHA256 = strings.Repeat("0", 64)
				metadata, err = json.Marshal(request)
				require.NoError(t, err)
				c.Request().Header.Set(api.MigrationFileMetadataHeader, base64.StdEncoding.EncodeToString(metadata))
			}
			_, _, err := migrationRenditionInput(c)
			require.Error(t, err)
			require.Zero(t, reader.calls)
		})
	}
}


func renditionHTTPBoundJSON(t *testing.T, handler http.Handler, eng *engine, method, path, body string) *httptest.ResponseRecorder {
	t.Helper()
	response := doJSONH(t, handler, method, path, body, map[string]string{
		api.ExpectedAccountHeader: eng.account,
		api.ExpectedRunHeader: eng.runID,
	})
	require.Equal(t, api.EngineBindingContract, response.Header().Get(api.BindingContractHeader))
	require.Equal(t, eng.account, response.Header().Get(api.BoundAccountHeader))
	require.Equal(t, eng.runID, response.Header().Get(api.BoundRunHeader))
	return response
}

func TestPreparedRenditionHTTPNativeReceiptAndAmbiguity(t *testing.T) {
	d, router, sp, owner, capability := inlineHTTPFixture(t)
	// The unchanged fixture builds a real engine but predates explicit HTTP
	// binding publication. Finish that hand-built boot with its actual SDK,
	// account and pinned network, one fresh run token, and a drained old gate.
	eng := d.eng
	require.NotNil(t, eng)
	require.Same(t, d.sdk, eng.sdk)
	require.Equal(t, capability.AccountID, eng.account)
	require.NotEmpty(t, d.networkId)
	require.Empty(t, eng.runID)
	eng.networkID = d.networkId
	var err error
	eng.runID, err = mintControlToken()
	require.NoError(t, err)
	require.True(t, validExpectedAccount(eng.account))
	require.True(t, validExpectedRun(eng.runID))
	requireBoundTestClosed(t, d.gate.close())
	d.gate.resetForEngine(eng)
	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()
	base := "/v1/spaces/" + capability.SpaceID + "/pinkha/migration"
	// A stale process-global SDK must not be consulted by either route
	// middleware or the handler: only the admitted engine supplies it.
	response := func() *httptest.ResponseRecorder {
		global := d.sdk
		d.sdk = nil
		defer func() { d.sdk = global }()
		return renditionHTTPBoundJSON(t, router, eng, http.MethodGet, base+"/rendition/capabilities", "")
	}()
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var caps api.MigrationRenditionCapabilities
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &caps))
	require.Equal(t, capability.Contract, caps.Contract)
	require.Equal(t, space.PreparedRenditionContract, caps.RenditionContract)
	require.Equal(t, capability.AccountID, caps.AccountID)
	require.Equal(t, capability.SpaceID, caps.SpaceID)
	require.Equal(t, capability.StoreID, caps.StoreID)
	require.Equal(t, 1, caps.PreparedRendition)
	require.True(t, caps.SamePlanOriginalOnly && caps.ObservedUniqueTag)
	require.Equal(t, 4095, caps.MaximumInlineBytes)
	require.Equal(t, 512<<20, caps.MaximumBytes)
	require.Zero(t, caps.ImageType)
	require.False(t, caps.NetworkVerified)

	originalBody := []byte("real SDK original for wire fixture")
	originalSpec := space.MigrationInlineFileSpec{OwnerObjectID: owner, Name: "original.bin", Mime: "application/octet-stream",
		Content: originalBody, ContentSHA256: renditionHTTPDigest(originalBody)}
	raw, err := json.Marshal(originalSpec)
	require.NoError(t, err)
	originalInput := space.MigrationInput{Contract: capability.Contract, StoreID: capability.StoreID,
		PlanID: strings.Repeat("a", 64), PlanSHA256: strings.Repeat("b", 64),
		IntentID: renditionHTTPDigest([]byte("http/rendition/original")), SourceKey: "http/rendition/original",
		SpecSHA256: renditionHTTPDigest(raw), SourceSpec: raw}
	originalNative := sp.Files().(space.PreparedInlineFileService)
	original, err := originalNative.PrepareMigrationInlineFile(ctx, originalInput, originalSpec)
	require.NoError(t, err)
	originalCommit := space.MigrationCommit{Contract: original.Contract, StoreID: original.StoreID, PlanID: original.PlanID,
		PlanSHA256: original.PlanSHA256, IntentID: original.IntentID, Fingerprint: original.Fingerprint}
	require.Equal(t, "file-prepared", original.Stage)
	root, err := originalNative.CommitMigrationInlineFile(ctx, originalCommit)
	require.NoError(t, err)
	require.Equal(t, "file-root-committed", root.Stage)
	original, err = originalNative.CommitMigrationInlineFile(ctx, originalCommit)
	require.NoError(t, err)
	require.Equal(t, "committed", original.Outcome)
	body := []byte("{\"opaque\":\"EXIF fixture retains image MIME\"}")
	spec := space.MigrationRenditionSpec{OwnerObjectID: owner, Variant: "exif", Name: "exif.json", Mime: "image/jpeg",
		Size: int64(len(body)), ContentSHA256: renditionHTTPDigest(body),
		Original: space.MigrationRenditionOriginal{Kind: original.Kind, IntentID: original.IntentID,
			Fingerprint: original.Fingerprint, FileID: original.FileID,
			SourceKey: original.SourceKey, SpecSHA256: original.SpecSHA256}}
	raw, err = json.Marshal(spec)
	require.NoError(t, err)
	source := "http/rendition/exif"
	intentID := renditionHTTPDigest([]byte(source))
	prepare := func(source string, raw []byte, reader io.Reader) *httptest.ResponseRecorder {
		request := httptest.NewRequest(http.MethodPut, base+"/intents/"+renditionHTTPDigest([]byte(source))+"/rendition/prepare", reader)
		request.ContentLength = int64(len(body))
		request.Header.Set(echo.HeaderContentType, "application/octet-stream")
		request.Header.Set(api.MigrationFileMetadataHeader, renditionHTTPHeader(t, capability.StoreID, source, raw))
		request.Header.Set(api.ExpectedAccountHeader, eng.account)
		request.Header.Set(api.ExpectedRunHeader, eng.runID)
		result := httptest.NewRecorder()
		router.ServeHTTP(result, request)
		require.Equal(t, api.EngineBindingContract, result.Header().Get(api.BindingContractHeader))
		require.Equal(t, eng.account, result.Header().Get(api.BoundAccountHeader))
		require.Equal(t, eng.runID, result.Header().Get(api.BoundRunHeader))
		return result
	}
	bad := spec
	bad.Original.Fingerprint = strings.Repeat("0", 64)
	badRaw, err := json.Marshal(bad)
	require.NoError(t, err)
	counter := &renditionHTTPCountingReader{reader: bytes.NewReader(body)}
	rejected := prepare("http/rendition/bad-original", badRaw, counter)
	require.Equal(t, http.StatusConflict, rejected.Code, rejected.Body.String())
	require.Contains(t, rejected.Body.String(), "pinkha.migration_collision")
	require.Zero(t, counter.calls)
	missing := renditionHTTPBoundJSON(t, router, eng, http.MethodGet, base+"/intents/"+renditionHTTPDigest([]byte("http/rendition/bad-original"))+"/rendition", "")
	require.Equal(t, http.StatusNotFound, missing.Code, missing.Body.String())

	preparedResponse := prepare(source, raw, bytes.NewReader(body))
	require.Equal(t, http.StatusOK, preparedResponse.Code, preparedResponse.Body.String())
	var prepared space.MigrationRenditionReceipt
	require.NoError(t, json.Unmarshal(preparedResponse.Body.Bytes(), &prepared))
	require.Equal(t, "prepared", prepared.Outcome)
	require.Equal(t, "rendition-prepared", prepared.Stage)
	require.Equal(t, original.ObjectID, prepared.ObjectID)
	require.Equal(t, original.FileID, prepared.OriginalFileID)
	require.NotEqual(t, original.FileID, prepared.FileID)
	counter = &renditionHTTPCountingReader{reader: bytes.NewReader(body)}
	retried := prepare(source, raw, counter)
	require.Equal(t, http.StatusOK, retried.Code, retried.Body.String())
	require.Zero(t, counter.calls, "known prepare retries must never re-read bytes")
	var identical space.MigrationRenditionReceipt
	require.NoError(t, json.Unmarshal(retried.Body.Bytes(), &identical))
	require.Equal(t, prepared, identical)
	commit := space.MigrationCommit{Contract: prepared.Contract, StoreID: prepared.StoreID,
		PlanID: prepared.PlanID, PlanSHA256: prepared.PlanSHA256, Fingerprint: prepared.Fingerprint}
	commitBytes, err := json.Marshal(commit)
	require.NoError(t, err)
	completedResponse := renditionHTTPBoundJSON(t, router, eng, http.MethodPost, base+"/intents/"+intentID+"/rendition/commit", string(commitBytes))
	require.Equal(t, http.StatusOK, completedResponse.Code, completedResponse.Body.String())
	var complete space.MigrationRenditionReceipt
	require.NoError(t, json.Unmarshal(completedResponse.Body.Bytes(), &complete))
	require.Equal(t, prepared.ChangeID, complete.ChangeID)
	require.Equal(t, prepared.RecordIDs, complete.RecordIDs)
	require.Equal(t, "committed", complete.Outcome)
	require.True(t, complete.LocalFileComplete && complete.Inline)
	require.False(t, complete.NetworkVerified)
	content := doJSON(t, router, http.MethodGet, "/v1/spaces/"+capability.SpaceID+"/files/"+original.FileID+"/content?variant=exif", "")
	require.Equal(t, http.StatusOK, content.Code, content.Body.String())
	require.Equal(t, body, content.Body.Bytes())

	_, err = sp.Files().Attach(ctx, owner, bytes.NewReader([]byte("ordinary duplicate")),
		space.AttachOpts{Name: "duplicate", Variant: space.Variant("exif"), VariantOf: original.FileID})
	require.NoError(t, err)
	ambiguous := renditionHTTPBoundJSON(t, router, eng, http.MethodGet, base+"/intents/"+intentID+"/rendition", "")
	require.Equal(t, http.StatusConflict, ambiguous.Code, ambiguous.Body.String())
	require.Contains(t, ambiguous.Body.String(), "pinkha.migration_rendition_ambiguous")
	ambiguous = renditionHTTPBoundJSON(t, router, eng, http.MethodPost, base+"/intents/"+intentID+"/rendition/commit", string(commitBytes))
	require.Equal(t, http.StatusConflict, ambiguous.Code, ambiguous.Body.String())
	require.Contains(t, ambiguous.Body.String(), "pinkha.migration_rendition_ambiguous")
}

func TestPreparedRenditionHTTPExpectedBindingRoutesRejectBeforeBody(t *testing.T) {
	first := newBoundGateTestEngine(t, "AAAA")
	d := &deps{cfg: config.Defaults()}
	d.gate.resetForEngine(first)
	t.Cleanup(func() { requireBoundTestClosed(t, d.gate.close()) })
	router := buildEcho(d)
	staleRun := strings.Repeat("0", 64)
	if staleRun == first.runID { staleRun = strings.Repeat("1", 64) }
	routes := []struct { method, path, contentType string }{
		{http.MethodGet, "/v1/spaces/unresolved/pinkha/migration/rendition/capabilities", echo.MIMEApplicationJSON},
		{http.MethodPut, "/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare", "application/octet-stream"},
		{http.MethodGet, "/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition", echo.MIMEApplicationJSON},
		{http.MethodPost, "/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit", echo.MIMEApplicationJSON},
	}
	for _, route := range routes {
		for _, test := range []struct {
			name string
			accounts, runs []string
			status int
			code string
		}{
			{"missing", nil, nil, http.StatusBadRequest, "request.invalid_binding"},
			{"duplicate-account", []string{first.account, first.account}, []string{first.runID}, http.StatusBadRequest, "request.invalid_binding"},
			{"duplicate-run", []string{first.account}, []string{first.runID, first.runID}, http.StatusBadRequest, "request.invalid_binding"},
			{"foreign-account", []string{"BBBB"}, []string{first.runID}, http.StatusConflict, "auth.binding_mismatch"},
			{"stale-run", []string{first.account}, []string{staleRun}, http.StatusConflict, "auth.binding_mismatch"},
		} {
			t.Run(route.method+route.path+"/"+test.name, func(t *testing.T) {
				reader := &renditionHTTPCountingReader{reader: strings.NewReader("{")}
				request := httptest.NewRequest(route.method, route.path, reader)
				request.ContentLength = 1
				request.Header.Set(echo.HeaderContentType, route.contentType)
				for _, value := range test.accounts { request.Header.Add(api.ExpectedAccountHeader, value) }
				for _, value := range test.runs { request.Header.Add(api.ExpectedRunHeader, value) }
				response := httptest.NewRecorder()
				router.ServeHTTP(response, request)
				require.Equal(t, test.status, response.Code, response.Body.String())
				require.Equal(t, test.code, boundTestErrorCode(t, response.Body.Bytes()))
				require.Empty(t, response.Header().Get(api.BoundRunHeader))
				require.Zero(t, reader.calls, "the new route must refuse its binding before parsing a body or resolving any SDK")
			})
		}
	}
	requireBoundTestClosed(t, d.gate.close())
	for _, route := range routes {
		reader := &renditionHTTPCountingReader{reader: strings.NewReader("{")}
		request := httptest.NewRequest(route.method, route.path, reader)
		request.ContentLength = 1
		request.Header.Set(echo.HeaderContentType, route.contentType)
		request.Header.Set(api.ExpectedAccountHeader, first.account)
		request.Header.Set(api.ExpectedRunHeader, first.runID)
		response := httptest.NewRecorder()
		router.ServeHTTP(response, request)
		require.Equal(t, http.StatusUnauthorized, response.Code, response.Body.String())
		require.Equal(t, "auth.required", boundTestErrorCode(t, response.Body.Bytes()))
		require.Zero(t, reader.calls)
	}
}

func TestPreparedRenditionHTTPCancellationPrecedesContentAndAmbiguity(t *testing.T) {
	for _, test := range []struct {
		name string
		err error
		status int
		code string
	}{
		{"content", space.ErrMigrationFileContent, http.StatusBadRequest, "request.invalid_field"},
		{"ambiguous", space.ErrMigrationRenditionAmbiguous, http.StatusConflict, "pinkha.migration_rendition_ambiguous"},
	} {
		for _, state := range []string{"live", "cancelled", "deadline"} {
			t.Run(test.name+"/"+state, func(t *testing.T) {
				ctx := context.Background()
				cancel := func() {}
				switch state {
				case "cancelled":
					ctx, cancel = context.WithCancel(ctx)
					cancel()
					require.ErrorIs(t, ctx.Err(), context.Canceled)
				case "deadline":
					ctx, cancel = context.WithDeadline(ctx, time.Now().Add(-time.Second))
					require.ErrorIs(t, ctx.Err(), context.DeadlineExceeded)
				}
				defer cancel()
				reader := &renditionHTTPCountingReader{reader: strings.NewReader("never read on error response")}
				request := httptest.NewRequest(http.MethodPut, "/rendition/prepare", reader).WithContext(ctx)
				response := httptest.NewRecorder()
				c := echo.New().NewContext(request, response)
				require.NoError(t, renditionError(c, test.err))
				if state == "live" {
					require.Equal(t, test.status, response.Code, response.Body.String())
					require.Equal(t, test.code, boundTestErrorCode(t, response.Body.Bytes()))
				} else {
					require.Equal(t, http.StatusServiceUnavailable, response.Code, response.Body.String())
					require.Equal(t, "server.unavailable", boundTestErrorCode(t, response.Body.Bytes()))
					require.Contains(t, response.Body.String(), "request cancelled")
				}
				require.Zero(t, reader.calls)
			})
		}
	}
}
