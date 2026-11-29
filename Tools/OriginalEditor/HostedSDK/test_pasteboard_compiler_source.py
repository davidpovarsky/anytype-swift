"""Counterexamples for the exact one-file source correction; no native credit."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hosted_compiler_source import AFTER, BEFORE, PATH, MANIFEST, validate_change, validate_source_entries

ROOT = Path(__file__).resolve().parents[3]
REVIEW = json.loads((ROOT / MANIFEST).read_bytes())
CURRENT = (ROOT / PATH).read_bytes()
ORIGINAL = CURRENT.replace(AFTER, BEFORE, 1)


class CompilerSource(unittest.TestCase):
    def test_exact_observed_original_correction(self):
        validate_change(ORIGINAL, CURRENT, REVIEW)

    def test_any_extra_source_edit_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_change(ORIGINAL, CURRENT + b'\n// unrelated change\n', REVIEW)

    def test_nonzero_read_flags_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_change(ORIGINAL, CURRENT.replace(AFTER, AFTER.replace(b'options: 0', b'options: 1')), REVIEW)

    def test_altered_original_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_change(ORIGINAL + b'\n', CURRENT, REVIEW)

    def test_acceptance_cannot_be_granted_by_review(self):
        review = copy.deepcopy(REVIEW)
        review['sdk_acceptance'] = True
        with self.assertRaises(ValueError):
            validate_change(ORIGINAL, CURRENT, review)

    def entries(self):
        path = PATH.removeprefix('Anytype/Sources/').encode()
        before = {path: ('100644 blob ' + REVIEW['before']['git_blob']).encode(), b'Other.swift': b'100644 blob unchanged'}
        after = {**before, path: ('100644 blob ' + REVIEW['after']['git_blob']).encode()}
        return before, after

    def test_only_the_exact_file_tree_entry_changes(self):
        before, after = self.entries()
        validate_source_entries(before, after, REVIEW)

    def test_other_native_or_app_source_cannot_change(self):
        before, after = self.entries()
        after[b'Other.swift'] = b'100644 blob changed'
        with self.assertRaises(ValueError):
            validate_source_entries(before, after, REVIEW)

    def test_added_file_cannot_hide_in_changed_tree(self):
        before, after = self.entries()
        after[b'New.swift'] = b'100644 blob added'
        with self.assertRaises(ValueError):
            validate_source_entries(before, after, REVIEW)


if __name__ == '__main__':
    unittest.main()
