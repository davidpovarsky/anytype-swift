package server

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"image"
	"image/png"
	"io"
	"math/rand"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestManagedAssetAuthenticatedHTTP(t *testing.T) {
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("a", 64)
	server := httptest.NewServer(buildEcho(d))
	defer server.Close()
	client := server.Client()
	client.Timeout = 45 * time.Second
	var binding api.EngineBindingResponse

	call := func(method, path string, content []byte, metadata string, bound api.EngineBindingResponse, want int) ([]byte, http.Header) {
		t.Helper()
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(content))
		require.NoError(t, err)
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		req.Header.Set("Content-Type", "application/json")
		if metadata != "" {
			req.Header.Set("Content-Type", "application/octet-stream")
			req.Header.Set(managedAssetMetadataHeader, metadata)
		}
		if bound.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, bound.AccountId)
			req.Header.Set(api.ExpectedRunHeader, bound.RunId)
		}
		resp, err := client.Do(req)
		require.NoError(t, err)
		defer resp.Body.Close()
		data, err := io.ReadAll(io.LimitReader(resp.Body, space.ManagedAssetMaximumBytes+(64<<10)))
		require.NoError(t, err)
		var failure api.ErrorEnvelope
		if resp.StatusCode != want {
			_ = json.Unmarshal(data, &failure)
		}
		require.Equal(t, want, resp.StatusCode, "%s, error=%s", method, failure.Error.Code)
		if bound.RunId != "" && resp.StatusCode == http.StatusOK {
			require.Equal(t, bound.RunId, resp.Header.Get(api.BoundRunHeader))
			require.Equal(t, bound.AccountId, resp.Header.Get(api.BoundAccountHeader))
		}
		return data, resp.Header
	}
	request := func(method, path string, payload any, want int) []byte {
		t.Helper()
		var data []byte
		if payload != nil {
			var err error
			data, err = json.Marshal(payload)
			require.NoError(t, err)
		}
		data, _ = call(method, path, data, "", binding, want)
		return data
	}

	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(request("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	createSpace := func() string {
		t.Helper()
		var result api.SpaceInfo
		require.NoError(t, json.Unmarshal(request("POST", "/v1/spaces", map[string]any{"name": "Synthetic managed assets"}, 201), &result))
		return result.Id
	}
	spaceID := createSpace()
	otherSpaceID := createSpace()
	managedBase := "/v1/pinkha/bound/spaces/" + spaceID + "/managed-documents"
	createObject := func(managed bool) string {
		t.Helper()
		var result api.ObjectsCreateResponse
		path := managedBase
		if !managed {
			path = "/v1/spaces/" + spaceID + "/pinkha/objects"
		}
		require.NoError(t, json.Unmarshal(request("POST", path, map[string]any{
			"type": "page", "managedPlaintext": managed,
			"initialProperties": map[string]any{"any": map[string]any{"name": "בדיקה"}},
		}, 201), &result))
		return result.ObjectId
	}
	root, otherRoot, ordinary := createObject(true), createObject(true), createObject(false)
	editor := managedBase + "/" + root + "/editor/editor_blocks"
	request("POST", editor+"/blocks", map[string]any{"type": "paragraph", "text": "בדיקה"}, 201)
	version := func() string {
		t.Helper()
		var doc api.MarkdownDocument
		require.NoError(t, json.Unmarshal(request("GET", editor+"/markdown", nil, 200), &doc))
		require.NotEmpty(t, doc.Version)
		return doc.Version
	}
	var added api.ModifyResult
	require.NoError(t, json.Unmarshal(request("POST", editor+"/blocks",
		map[string]any{"type": "paragraph", "text": "לפני"}, 201), &added))
	oldVersion := version()
	data, err := base64.StdEncoding.DecodeString("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgKD/zHwAEAQJDQpWkbwAAAABJRU5ErkJggg==")
	require.NoError(t, err)
	_, err = png.Decode(bytes.NewReader(data))
	require.NoError(t, err)
	size, digest := int64(len(data)), sha256.Sum256(data)
	input := managedAssetMetadata{MutationID: uuid.NewString(), Name: "תמונה.png", Mime: "image/png",
		Size: &size, SHA256: hex.EncodeToString(digest[:]), IfVersion: oldVersion,
		IfStartedAt: d.startedAt.Format(time.RFC3339Nano), Consent: true}
	header := func(metadata managedAssetMetadata) string {
		t.Helper()
		payload, err := json.Marshal(metadata)
		require.NoError(t, err)
		return base64.StdEncoding.EncodeToString(payload)
	}
	assets := managedBase + "/" + root + "/assets"
	if pinkhaMobileBuild {
		req, err := http.NewRequest("POST", server.URL+assets, bytes.NewReader(data))
		require.NoError(t, err)
		req.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
		req.Header.Set(api.ExpectedRunHeader, binding.RunId)
		req.Header.Set("Content-Type", "application/octet-stream")
		req.Header.Set(managedAssetMetadataHeader, header(input))
		rejected, err := client.Do(req)
		require.NoError(t, err)
		require.NoError(t, rejected.Body.Close())
		require.Equal(t, http.StatusForbidden, rejected.StatusCode)
	}
	unbound := api.EngineBindingResponse{}
	call("POST", assets, data, header(input), unbound, 400)
	wrongAccount := binding
	wrongAccount.AccountId = "123456789"
	call("POST", assets, data, header(input), wrongAccount, 409)
	wrongRun := binding
	wrongRun.RunId = strings.Repeat("0", 64)
	call("POST", assets, data, header(input), wrongRun, 409)
	call("POST", "/v1/pinkha/bound/spaces/"+otherSpaceID+"/managed-documents/"+root+"/assets",
		data, header(input), binding, 404)
	call("POST", managedBase+"/"+ordinary+"/assets", data, header(input), binding, 409)
	invalid := input
	invalid.Consent = false
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	invalid.SHA256 = strings.Repeat("0", 64)
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	wrongSize := size + 1
	invalid.Size = &wrongSize
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	invalid.IfStartedAt = "2000-01-01T00:00:00Z"
	call("POST", assets, data, header(invalid), binding, 409)
	invalid = input
	invalid.ReconcileOnly = true
	call("POST", assets, data, header(invalid), binding, 409)
	require.JSONEq(t, `{"assets":[],"nextAfterId":null}`, string(request("GET", assets, nil, 200)))

	var ref space.ManagedAssetReference
	payload, _ := call("POST", assets, data, header(input), binding, 200)
	require.NoError(t, json.Unmarshal(payload, &ref))
	require.True(t, space.ValidManagedAssetID(ref.FileID))
	require.Equal(t, root, ref.ObjectID)
	require.Equal(t, input.Name, ref.Name)
	require.Equal(t, input.SHA256, ref.SHA256)
	content := assets + "/" + ref.FileID + "/content"
	actual, response := call("GET", content, nil, "", binding, 200)
	require.Equal(t, data, actual)
	require.Equal(t, input.Mime, response.Get("Content-Type"))
	require.Equal(t, input.SHA256, response.Get(managedAssetDigestHeader))
	require.Equal(t, "no-store", response.Get("Cache-Control"))
	ctx := context.Background()
	sdkSpace, err := d.sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	checkManagedAssetAlternateReads(t, ctx, sdkSpace, root, ref.FileID)
	request("GET", managedBase+"/"+otherRoot+"/assets/"+ref.FileID+"/content", nil, 404)
	request("GET", assets+"?limit=1&limit=2", nil, 400)
	request("GET", content+"?variant=other", nil, 400)

	request("PATCH", editor+"/blocks/"+added.RecordIds[0], map[string]any{
		"set": map[string]string{"text": "אחרי"}, "ifVersion": oldVersion, "ifStartedAt": input.IfStartedAt,
	}, 200)
	require.NotEqual(t, oldVersion, version())
	invalid = input
	invalid.MutationID = uuid.NewString()
	call("POST", assets, data, header(invalid), binding, 409)
	invalid = input
	invalid.Name = "altered.png"
	call("POST", assets, data, header(invalid), binding, 409)
	input.ReconcileOnly = true
	duplicate, _ := call("POST", assets, data, header(input), binding, 200)
	require.JSONEq(t, string(payload), string(duplicate))

	next := input
	next.MutationID, next.IfVersion, next.ReconcileOnly = uuid.NewString(), version(), false
	rng := rand.New(rand.NewSource(459))
	edge := make([]byte, space.ManagedAssetMaximumBytes)
	_, err = rng.Read(edge)
	require.NoError(t, err)
	edgeSize, edgeDigest := int64(len(edge)), sha256.Sum256(edge)
	next.Name, next.Mime, next.Size, next.SHA256 = "edge.bin", "application/octet-stream", &edgeSize, hex.EncodeToString(edgeDigest[:])
	var edgeRef space.ManagedAssetReference
	edgeJSON, _ := call("POST", assets, edge, header(next), binding, 200)
	require.NoError(t, json.Unmarshal(edgeJSON, &edgeRef))
	edgeActual, _ := call("GET", assets+"/"+edgeRef.FileID+"/content", nil, "", binding, 200)
	require.Equal(t, edge, edgeActual)
	oversized := edgeSize + 1
	next.MutationID, next.Size = uuid.NewString(), &oversized
	call("POST", assets, append(edge, 'X'), header(next), binding, 400)
	var page space.ManagedAssetPage
	require.NoError(t, json.Unmarshal(request("GET", assets+"?limit=1", nil, 200), &page))
	require.Len(t, page.Assets, 1)
	require.NotNil(t, page.NextAfterID)
	first := page.Assets[0].FileID
	require.Equal(t, first, *page.NextAfterID)
	require.NoError(t, json.Unmarshal(request("GET", assets+"?limit=1&afterId="+first, nil, 200), &page))
	require.Len(t, page.Assets, 1)
	require.Nil(t, page.NextAfterID)
	require.Greater(t, page.Assets[0].FileID, first)

	// Decode a representative uncompressed PNG before sending it. The PDF
	// has a real xref and a grayscale image stream instead of padded text.
	imageData := image.NewNRGBA(image.Rect(0, 0, 768, 512))
	_, err = rng.Read(imageData.Pix)
	require.NoError(t, err)
	var imageBody bytes.Buffer
	require.NoError(t, (&png.Encoder{CompressionLevel: png.NoCompression}).Encode(&imageBody, imageData))
	_, err = png.Decode(bytes.NewReader(imageBody.Bytes()))
	require.NoError(t, err)
	pdfBody := managedAssetSyntheticPDF(edge[:1_200_000])
	for _, large := range []struct {
		name, mime string
		body       []byte
	}{
		{"תמונה גדולה.png", "image/png", imageBody.Bytes()},
		{"מסמך גדול.pdf", "application/pdf", pdfBody},
	} {
		require.Greater(t, len(large.body), 1<<20)
		size, digest := int64(len(large.body)), sha256.Sum256(large.body)
		metadata := managedAssetMetadata{MutationID: uuid.NewString(), Name: large.name, Mime: large.mime,
			Size: &size, SHA256: hex.EncodeToString(digest[:]), IfVersion: version(),
			IfStartedAt: input.IfStartedAt, Consent: true}
		var asset space.ManagedAssetReference
		encoded, _ := call("POST", assets, large.body, header(metadata), binding, 200)
		require.NoError(t, json.Unmarshal(encoded, &asset))
		require.Equal(t, metadata.Name, asset.Name)
		require.Equal(t, metadata.SHA256, asset.SHA256)
		actual, headers := call("GET", assets+"/"+asset.FileID+"/content", nil, "", binding, 200)
		require.Equal(t, metadata.Mime, headers.Get("Content-Type"))
		require.Equal(t, large.body, actual)
		t.Logf("verified %s native HTTP asset: %d bytes SHA256=%s", large.mime, len(actual), asset.SHA256)
	}
	t.Logf("verified binary native HTTP asset at exact cap: %d bytes SHA256=%s", len(edgeActual), edgeRef.SHA256)

	oldBinding := binding
	request("DELETE", "/v1/auth", nil, 204)
	binding = api.EngineBindingResponse{}
	request("POST", "/v1/auth", map[string]any{"mnemonic": auth.Mnemonic}, 200)
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, oldBinding.RunId, binding.RunId)
	call("GET", content, nil, "", oldBinding, 409)
	actual, _ = call("GET", content, nil, "", binding, 200)
	require.Equal(t, data, actual)
	input.IfStartedAt = d.startedAt.Format(time.RFC3339Nano)
	duplicate, _ = call("POST", assets, data, header(input), binding, 200)
	require.JSONEq(t, string(payload), string(duplicate))
}

// Minimal deterministic PDF with a 1200 by 1000 grayscale image.
func managedAssetSyntheticPDF(gray []byte) []byte {
	var buffer bytes.Buffer
	buffer.WriteString("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n")
	offsets := make([]int, 0, 5)
	object := func(dict string, stream []byte) {
		offsets = append(offsets, buffer.Len())
		fmt.Fprintf(&buffer, "%d 0 obj\n%s", len(offsets), dict)
		if stream != nil {
			buffer.WriteString("\nstream\n")
			buffer.Write(stream)
			buffer.WriteString("\nendstream")
		}
		buffer.WriteString("\nendobj\n")
	}
	object("<< /Type /Catalog /Pages 2 0 R >>", nil)
	object("<< /Type /Pages /Kids [3 0 R] /Count 1 >>", nil)
	object("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 500] /Resources << /XObject << /Image 4 0 R >> >> /Contents 5 0 R >>", nil)
	object(fmt.Sprintf("<< /Type /XObject /Subtype /Image /Width 1200 /Height 1000 /ColorSpace /DeviceGray /BitsPerComponent 8 /Length %d >>", len(gray)), gray)
	command := []byte("q 600 0 0 500 0 0 cm /Image Do Q")
	object(fmt.Sprintf("<< /Length %d >>", len(command)), command)
	xref := buffer.Len()
	buffer.WriteString("xref\n0 6\n0000000000 65535 f \n")
	for _, offset := range offsets {
		fmt.Fprintf(&buffer, "%010d 00000 n \n", offset)
	}
	fmt.Fprintf(&buffer, "trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n", xref)
	return buffer.Bytes()
}

func checkManagedAssetAlternateReads(t *testing.T, ctx context.Context, sdkSpace space.Space, root, assetID string) {
	t.Helper()
	const dataset = "managed_document_assets"
	const nativeOnly = "requires its current-authority snapshot API"
	for _, query := range []space.Query{sdkSpace.Query(root, dataset), sdkSpace.QueryDataset(dataset)} {
		value, err := query.All(ctx)
		require.ErrorContains(t, err, nativeOnly)
		require.Nil(t, value)
		summary, err := query.Snapshot(ctx, space.QueryOpts{})
		require.ErrorContains(t, err, nativeOnly)
		require.Nil(t, summary)
		subscription, err := query.Subscribe(ctx, space.QueryOpts{})
		require.ErrorContains(t, err, nativeOnly)
		require.Nil(t, subscription)
	}
	for _, agg := range []space.Agg{sdkSpace.Aggregate(root, dataset, nil), sdkSpace.AggregateDataset(dataset, nil)} {
		records, err := agg.All(ctx)
		require.ErrorContains(t, err, nativeOnly)
		require.Nil(t, records)
	}
	debug, err := sdkSpace.Debug().Object(ctx, root)
	require.NoError(t, err)
	require.Len(t, debug.Heads, 1)
	version := debug.Heads[0]
	raw, err := sdkSpace.History().RecordAt(ctx, root, dataset, assetID, version)
	require.ErrorContains(t, err, nativeOnly)
	require.Nil(t, raw)
	_, err = sdkSpace.History().ListChanges(ctx, root, space.HistoryFilter{Dataset: dataset}, 10, "")
	require.ErrorContains(t, err, nativeOnly)
	_, err = sdkSpace.History().Diff(ctx, root, "", version, space.DiffFilter{Dataset: dataset})
	require.ErrorContains(t, err, nativeOnly)
	view, err := sdkSpace.History().ViewAt(ctx, root, version)
	require.NoError(t, err)
	defer view.Close()
	require.NotContains(t, view.Datasets(), dataset)
	require.Contains(t, view.Datasets(), "editor_blocks")
	row, err := view.Record(ctx, dataset, assetID)
	require.NoError(t, err)
	require.Nil(t, row)
	diff, err := sdkSpace.History().Diff(ctx, root, "", version, space.DiffFilter{})
	require.NoError(t, err)
	for _, item := range diff.Datasets {
		require.NotEqual(t, dataset, item.Dataset)
	}
}
