package structural

import "encoding/json"

// CompleteRichOperation is closed intent DATA. It carries no native identity,
// guard, position, clock, writer lease or reducer implementation. All inactive
// payloads are explicit JSON null; exactly one payload must match Kind.
type CompleteRichOperation struct {
	Kind   string
	Inline *CompleteRichInline
	Style  *CompleteRichStyle
	Insert *CompleteRichInsert
	Move   *CompleteRichMove
	Remove *CompleteRichRemove
}

type CompleteRichInline struct {
	BlockID                   string
	SourceInlineMarkdown      string
	SourceStartUTF16          int
	SourceLengthUTF16         int
	ReplacementInlineMarkdown string
}

type CompleteRichStyle struct {
	BlockID string
	Type    *string
	Patch   map[string]json.RawMessage
}

type CompleteRichInsert struct {
	TargetID       string
	Placement      string
	Type           string
	InlineMarkdown string
	Style          map[string]json.RawMessage
}

type CompleteRichMove struct {
	BlockID   string
	TargetID  string
	Placement string
}

type CompleteRichRemove struct{ BlockID string }
