"""Structural Release signing regressions; no Apple or runtime acceptance.

The existing five signature-preservation refusals remain inherited unchanged.
The full historical DeviceRelease surface suite retains its own original scope.
"""
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from release_signing import preserve_thin, thin_layout
sys.path.append(str(HERE.parent / 'DeviceRelease'))
import test_release_controls as original_controls


def expanded_image(platform_number, signature=True, signature_bytes=64, extra_dylibs=0):
    original = original_controls.synthetic_image(platform_number, signature, signature_bytes)
    header = list(struct.unpack_from('<8I', original))
    old_end = 32 + header[5]
    commands = bytearray(original[32:old_end - (16 if signature else 0)])
    for index in range(extra_dylibs):
        dependency = ('@rpath/OriginalDependency' + str(index) + '.framework/OriginalDependency' + str(index)).encode() + b'\0'
        length = (24 + len(dependency) + 7) // 8 * 8
        commands += (struct.pack('<6I', 0xc, length, 24, 0, 0, 0)
                     + dependency + bytes(length - 24 - len(dependency)))
    if signature:
        commands += original[old_end - 16:old_end]
    section_offset = max(384, (32 + len(commands) + (0 if signature else 16) + 15) // 16 * 16)
    displacement = section_offset - 384
    struct.pack_into('<Q', commands, 32, 512 + displacement)
    struct.pack_into('<Q', commands, 48, 512 + displacement)
    struct.pack_into('<Q', commands, 72 + 32, section_offset)
    struct.pack_into('<I', commands, 72 + 48, section_offset)
    struct.pack_into('<Q', commands, 152 + 40, 512 + displacement)
    if signature:
        struct.pack_into('<I', commands, len(commands) - 8, 576 + displacement)
    header[4] += extra_dylibs
    header[5] = len(commands)
    return (struct.pack('<8I', *header) + commands
            + bytes(section_offset - 32 - len(commands)) + original[384:])


class ReleaseSigningControls(original_controls.ReleaseSigningControls):
    def test_real_original_editor_command_cardinality_is_structurally_admitted(self):
        for platform_name, number in [('iphoneos', 2), ('iphonesimulator', 7)]:
            before = expanded_image(number, extra_dylibs=135)
            after = expanded_image(number, signature_bytes=80, extra_dylibs=135)
            value = preserve_thin(before, after, 'Fixture', platform_name)
            self.assertEqual(value['before']['header'][4], 141)
            self.assertFalse(value['added_signature_command'])

    def test_large_image_first_signature_still_requires_exact_original_commands(self):
        before = expanded_image(2, False, extra_dylibs=135)
        after = expanded_image(2, extra_dylibs=135)
        value = preserve_thin(before, after, 'Fixture', 'iphoneos')
        self.assertEqual(value['before']['header'][4], 140)
        self.assertEqual(value['after']['header'][4], 141)
        self.assertTrue(value['added_signature_command'])

    def test_count_beyond_command_storage_and_partial_walk_are_refused(self):
        raw = expanded_image(7, extra_dylibs=135)
        for count in [struct.unpack_from('<I', raw, 20)[0] // 8 + 1, 140, 0]:
            with self.subTest(count=count):
                changed = bytearray(raw)
                struct.pack_into('<I', changed, 16, count)
                with self.assertRaises(RuntimeError):
                    thin_layout(bytes(changed), 'Fixture', 'iphonesimulator')

    def test_default_legacy_platform_and_unpinned_scope_are_refused(self):
        raw = bytearray(expanded_image(2))
        struct.pack_into('<II', raw, 32 + 152 + 72, 0x25, 16)
        with self.assertRaisesRegex(RuntimeError, 'Unreviewed Release build platform command'):
            thin_layout(bytes(raw), 'AmplitudeCore', 'iphoneos')
        with self.assertRaisesRegex(RuntimeError, 'Legacy platform admission is limited'):
            thin_layout(bytes(raw), 'Fixture', 'iphoneos', amplitude_device=True)
        with self.assertRaisesRegex(RuntimeError, 'Legacy platform admission is limited'):
            thin_layout(bytes(raw), 'AmplitudeCore', 'iphonesimulator', amplitude_device=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
