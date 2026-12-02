package migrationnative

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

const (
	completeVectorSelector = "TestStructuralEditorCompleteActualANYStoreEditingAfterQuote"
	completeVectorParent   = "/mnt/development/projects/evidence/pro02-structural-complete-window-native-20261202"
	completeVectorMaxFile  = 12 << 20
	completeVectorMaxTotal = 64 << 20
)

var completeVectorRoles = [...]string{
	"beforeRead", "request", "proposal", "prepared", "stored", "read",
	"statusAfterReopen", "replayed", "readAfterReopen",
}

type completeVectorInput struct {
	Contract             string   `json:"contract"`
	SourceCommit         string   `json:"sourceCommit"`
	SourceManifestSHA256 string   `json:"sourceManifestSHA256"`
	GateInputSHA256      string   `json:"gateInputSHA256"`
	Selection            []string `json:"selection"`
}

type completeVectorFile struct {
	Role   string `json:"role"`
	Path   string `json:"path"`
	Bytes  int    `json:"bytes"`
	SHA256 string `json:"sha256"`
}

type completeVectorCaseManifest struct {
	RootKind string                        `json:"rootKind"`
	TestName string                        `json:"testName"`
	Binding  space.StructuralEditorBinding `json:"binding"`
	EpochCID string                        `json:"epochCID"`
	Files    []completeVectorFile          `json:"files"`
}

type completeStoreVectors struct {
	root  string
	input completeVectorInput
	cases []*completeStoreVectorCase
	total int
}

type completeStoreVectorCase struct {
	owner    *completeStoreVectors
	manifest completeVectorCaseManifest
	bodies   [][]byte
	spaceID  string
	objectID string
}

func completeVectorDigest(body []byte) string {
	digest := sha256.Sum256(body)
	return hex.EncodeToString(digest[:])
}

// Optional for an ordinary invocation. A reviewed producer supplies both paths
// and verifies these provenance values against its actual immutable inputs.
// This test never treats the labels as authority or manufactures a result hash.
func newCompleteStoreVectors(t *testing.T) *completeStoreVectors {
	t.Helper()
	root := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_PUBLIC_VECTOR_ROOT")
	inputPath := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_PUBLIC_VECTOR_INPUT")
	if root == "" && inputPath == "" {
		return nil
	}
	require.NotEmpty(t, root)
	require.NotEmpty(t, inputPath)
	require.Equal(t, completeVectorSelector, t.Name())
	require.LessOrEqual(t, len(root), 4096)
	require.True(t, filepath.IsAbs(root))
	require.Equal(t, filepath.Clean(root), root)
	relative, err := filepath.Rel(completeVectorParent, root)
	require.NoError(t, err)
	require.False(t, relative == "." || relative == ".." || strings.HasPrefix(relative, ".."+string(filepath.Separator)))
	parent := filepath.Dir(root)
	physical, err := filepath.EvalSymlinks(parent)
	require.NoError(t, err)
	require.Equal(t, parent, physical)
	parentInfo, err := os.Lstat(parent)
	require.NoError(t, err)
	require.True(t, parentInfo.IsDir())
	require.Equal(t, os.FileMode(0700), parentInfo.Mode().Perm())
	_, err = os.Lstat(root)
	require.True(t, os.IsNotExist(err), "the producer must supply a fresh export path")
	require.Equal(t, filepath.Join(parent, "public-vector-input.json"), inputPath)
	info, err := os.Lstat(inputPath)
	require.NoError(t, err)
	require.True(t, info.Mode().IsRegular())
	require.Equal(t, os.FileMode(0600), info.Mode().Perm())
	require.LessOrEqual(t, info.Size(), int64(8192))
	inputFile, err := os.Open(inputPath)
	require.NoError(t, err)
	openedInfo, statErr := inputFile.Stat()
	encoded, readErr := io.ReadAll(io.LimitReader(inputFile, 8193))
	closeErr := inputFile.Close()
	require.NoError(t, statErr)
	require.True(t, os.SameFile(info, openedInfo))
	require.NoError(t, readErr)
	require.NoError(t, closeErr)
	require.LessOrEqual(t, len(encoded), 8192)
	var input completeVectorInput
	decoder := json.NewDecoder(bytes.NewReader(encoded))
	decoder.DisallowUnknownFields()
	require.NoError(t, decoder.Decode(&input))
	var trailing any
	require.ErrorIs(t, decoder.Decode(&trailing), io.EOF)
	require.Equal(t, "pinkha-structural-complete-window-native-vector-input-v1", input.Contract)
	for _, value := range []struct {
		text string
		size int
	}{{input.SourceCommit, 20}, {input.SourceManifestSHA256, 32}, {input.GateInputSHA256, 32}} {
		decoded, decodeErr := hex.DecodeString(value.text)
		require.NoError(t, decodeErr)
		require.Len(t, decoded, value.size)
		require.Equal(t, hex.EncodeToString(decoded), value.text)
	}
	require.Equal(t, []string{completeVectorSelector}, input.Selection)
	vectors := &completeStoreVectors{root: root, input: input}
	// Registered before the subtests. testing.Run waits for each child's
	// cleanup; the parent cleanup also sees all propagated child failures.
	// No output directory or DTO file exists before this final callback.
	t.Cleanup(func() {
		if !t.Failed() {
			vectors.write(t)
		}
	})
	return vectors
}

func (v *completeStoreVectors) newCase(t *testing.T, kind string) *completeStoreVectorCase {
	t.Helper()
	if v == nil {
		return nil
	}
	require.Less(t, len(v.cases), 2)
	require.Equal(t, []string{"creation-v2", "source-v1"}[len(v.cases)], kind)
	require.Equal(t, completeVectorSelector+"/"+kind, t.Name())
	c := &completeStoreVectorCase{owner: v, manifest: completeVectorCaseManifest{RootKind: kind, TestName: t.Name()}}
	v.cases = append(v.cases, c)
	return c
}

// Marshal the actual public value immediately, before the next owner action.
// No native envelope, config, DB, signing key, HTTP ACK or capability map is an
// accepted type. The read keeps its real local counters and opaque bytes.
func (c *completeStoreVectorCase) capture(t *testing.T, role string, value any) {
	t.Helper()
	if c == nil {
		return
	}
	require.Less(t, len(c.bodies), len(completeVectorRoles))
	require.Equal(t, completeVectorRoles[len(c.bodies)], role)
	switch role {
	case "beforeRead", "read", "readAfterReopen":
		read, ok := value.(*space.TorahQuoteAssociationRead)
		require.True(t, ok)
		require.NotNil(t, read)
		require.NotNil(t, read.Editor)
		if role == "beforeRead" {
			c.spaceID, c.objectID, c.manifest.EpochCID = read.Editor.SpaceID, read.Editor.ObjectID, read.Editor.EpochCID
		}
		require.Equal(t, c.spaceID, read.Editor.SpaceID)
		require.Equal(t, c.objectID, read.Editor.ObjectID)
		require.Equal(t, c.manifest.EpochCID, read.Editor.EpochCID)
	case "request":
		request, ok := value.(editor.StructuralKeyboardCompleteRequest)
		require.True(t, ok)
		require.Equal(t, space.StructuralEditorCompleteWindowContract, request.Contract)
		require.Equal(t, c.objectID, request.Request.ObjectID)
		require.Equal(t, c.manifest.EpochCID, request.Request.EpochCID)
	case "proposal":
		proposal, ok := value.(*editor.StructuralKeyboardCompleteProposal)
		require.True(t, ok)
		require.NotNil(t, proposal)
		requestBytes, err := json.Marshal(proposal.Request)
		require.NoError(t, err)
		require.Equal(t, c.bodies[1], requestBytes)
		c.manifest.Binding = proposal.Input.Input.Binding
		require.Equal(t, c.spaceID, c.manifest.Binding.SpaceID)
		require.Equal(t, c.objectID, c.manifest.Binding.ObjectID)
		require.Equal(t, c.manifest.EpochCID, proposal.Input.Input.EpochCID)
		require.NotEmpty(t, c.manifest.Binding.StoreID)
		require.NotEmpty(t, c.manifest.Binding.AccountID)
		require.NotEmpty(t, c.manifest.Binding.OperationID)
	case "prepared", "stored", "statusAfterReopen", "replayed":
		receipt, ok := value.(*space.StructuralEditorCompleteGroupReceipt)
		require.True(t, ok)
		require.NotNil(t, receipt)
		require.Equal(t, space.StructuralEditorCompleteWindowContract, receipt.Contract)
		require.NotNil(t, receipt.Record)
		require.Equal(t, space.StructuralEditorServiceContract, receipt.Record.Contract)
		require.Equal(t, c.manifest.Binding, receipt.Record.Binding)
		require.Equal(t, c.manifest.EpochCID, receipt.Record.EpochCID)
	default:
		t.Fatal("unsupported complete-window public vector role")
	}
	body, err := json.Marshal(value)
	require.NoError(t, err)
	require.LessOrEqual(t, len(body), completeVectorMaxFile)
	require.LessOrEqual(t, len(body), completeVectorMaxTotal-c.owner.total)
	c.owner.total += len(body)
	name := c.manifest.RootKind + "-" + role + ".json"
	c.manifest.Files = append(c.manifest.Files, completeVectorFile{role, name, len(body), completeVectorDigest(body)})
	c.bodies = append(c.bodies, body)
}

func (v *completeStoreVectors) write(t *testing.T) {
	t.Helper()
	require.Len(t, v.cases, 2)
	cases := make([]completeVectorCaseManifest, len(v.cases))
	for i, c := range v.cases {
		require.Len(t, c.bodies, len(completeVectorRoles))
		require.Len(t, c.manifest.Files, len(completeVectorRoles))
		cases[i] = c.manifest
	}
	manifest := struct {
		Contract             string                       `json:"contract"`
		SourceCommit         string                       `json:"sourceCommit"`
		SourceManifestSHA256 string                       `json:"sourceManifestSHA256"`
		GateInputSHA256      string                       `json:"gateInputSHA256"`
		Selection            []string                     `json:"selection"`
		Cases                []completeVectorCaseManifest `json:"cases"`
	}{"pinkha-structural-complete-window-native-vectors-v1", v.input.SourceCommit, v.input.SourceManifestSHA256,
		v.input.GateInputSHA256, v.input.Selection, cases}
	manifestBytes, err := json.Marshal(manifest)
	require.NoError(t, err)
	require.LessOrEqual(t, len(manifestBytes), 64<<10)
	// Recheck the private physical parent immediately before the only write.
	parent := filepath.Dir(v.root)
	physical, err := filepath.EvalSymlinks(parent)
	require.NoError(t, err)
	require.Equal(t, parent, physical)
	parentInfo, err := os.Lstat(parent)
	require.NoError(t, err)
	require.True(t, parentInfo.IsDir())
	require.Equal(t, os.FileMode(0700), parentInfo.Mode().Perm())
	require.NoError(t, os.Mkdir(v.root, 0700), "never reuse an earlier output directory")
	write := func(name string, body []byte) {
		require.Equal(t, filepath.Base(name), name)
		file, openErr := os.OpenFile(filepath.Join(v.root, name), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		require.NoError(t, openErr)
		n, writeErr := file.Write(body)
		syncErr := file.Sync()
		closeErr := file.Close()
		require.NoError(t, writeErr)
		require.Equal(t, len(body), n)
		require.NoError(t, syncErr)
		require.NoError(t, closeErr)
	}
	for _, c := range v.cases {
		for i, body := range c.bodies {
			write(c.manifest.Files[i].Path, body)
		}
	}
	// A failed DTO write leaves its private partial output in place and cannot
	// create this final manifest. Only an external successful runner receipt
	// and review may qualify a manifest that was actually written.
	write("manifest.json", manifestBytes)
	directory, err := os.Open(v.root)
	require.NoError(t, err)
	syncErr := directory.Sync()
	closeErr := directory.Close()
	require.NoError(t, syncErr)
	require.NoError(t, closeErr)
}
