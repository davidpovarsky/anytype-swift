package markdown

import (
	"errors"
	"github.com/anyproto/any/internal/editor"
	"unicode/utf8"
)

// Classification only: never replace the caller's bytes with Split/ParseBlock
// output. This original recognizer accepts a leading-pipe block through the
// next blank line; it does not promise a cell, row or Heart topology grammar.
func ValidateStructuralTableSource(source string) error {
	if len(source) > 65536 || !utf8.ValidString(source) {
		return errors.New("markdown: bounded ANY table source required")
	}
	blocks := Split(source)
	if len(blocks) != 1 || ParseBlock(blocks[0]).Type != editor.TypeTable {
		return errors.New("markdown: one original ANY table source block required")
	}
	return nil
}
