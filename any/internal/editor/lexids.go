package editor

import "github.com/anyproto/any-sync-sdk/editorposition"

// Preserve the original public editor API while sharing its exact allocator
// with the native document-local quote capture. No alternate positions exist.
func NextPos(prev string) string { return editorposition.NextPos(prev) }
func AllocateRun(prev, next string, n int) ([]string, error) {
    return editorposition.AllocateRun(prev, next, n)
}
