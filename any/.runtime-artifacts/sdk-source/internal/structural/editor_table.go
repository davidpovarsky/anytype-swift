package structural

// A single exact source replacement, never a cell/topology model or renderer.
type CompleteTableOperation struct {
	Kind                string
	BlockID             string
	SourceMarkdown      string
	ReplacementMarkdown string
}

// A compiled application-layer validator using the original ANY parser.
// It carries no JSON, mutable registration, native identity or writer authority.
type TableSourceValidator func(source string) error
