"""Structural install-name controls; synthetic images are not native acceptance."""
import plistlib
from pathlib import Path
import struct
import tempfile
import unittest

import release_install_names as gate


def string_command(command, name):
    minimum = 12 if command == gate.RPATH else 24
    value = name.encode() + b'\0'
    size = (minimum + len(value) + 7) & ~7
    header = struct.pack('<3I', command, size, minimum)
    return header + bytes(minimum - len(header)) + value + bytes(size - minimum - len(value))


def fixture_image(platform, filetype, commands):
    version = struct.pack('<6I', gate.BUILD_VERSION, 24, platform, 0x1b0000, 0x1b0000, 0)
    body = version + b''.join(commands)
    return struct.pack('<8I', 0xfeedfacf, 0x100000c, 0, filetype,
                       len(commands) + 1, len(body), 0, 0) + body


def fixture_app(root, platform, *, debug=False, framework_platform=None,
                debug_platform=None, load_command=gate.LOAD, duplicate=False):
    app = root / 'OriginalEditorConsumer.app'
    framework = app / 'Frameworks' / (gate.TARGET + '.framework')
    framework.mkdir(parents=True)
    (app / 'Info.plist').write_bytes(plistlib.dumps({
        'CFBundleIdentifier': 'org.otzaria.acceptance.original-editor',
        'CFBundleExecutable': gate.CONSUMER}))
    target = string_command(load_command, gate.INSTALL_NAME)
    target_commands = [target] * (2 if duplicate else 1)
    main = [string_command(gate.RPATH, '@executable_path/Frameworks')]
    if debug:
        main += [string_command(gate.RPATH, '@executable_path'),
                 string_command(gate.LOAD, gate.DEBUG_NAME)]
        (app / (gate.CONSUMER + '.debug.dylib')).write_bytes(fixture_image(
            platform if debug_platform is None else debug_platform, 6,
            [string_command(gate.IDENTITY, gate.DEBUG_NAME), *target_commands]))
    else:
        main += target_commands
    (app / gate.CONSUMER).write_bytes(fixture_image(platform, 2, main))
    (framework / gate.TARGET).write_bytes(fixture_image(
        platform if framework_platform is None else framework_platform, 6,
        [string_command(gate.IDENTITY, gate.INSTALL_NAME)]))
    return app


class ReleaseInstallNameControls(unittest.TestCase):
    def test_explicit_device_and_simulator_prefixes_keep_their_actual_platform(self):
        for name, platform in [('iphoneos', 2), ('iphonesimulator', 7)]:
            with self.subTest(platform=name):
                prefix = fixture_image(platform, 6, [string_command(gate.IDENTITY, gate.INSTALL_NAME)])
                value = gate.parse_load_commands(prefix, len(prefix), platform_name=name)
                self.assertEqual(value['build_versions'][0]['platform'], platform)
                gate.require_framework_identity(value)

    def test_each_platform_rejects_the_other_platform(self):
        for requested, actual in [('iphoneos', 7), ('iphonesimulator', 2)]:
            prefix = fixture_image(actual, 6, [string_command(gate.IDENTITY, gate.INSTALL_NAME)])
            with self.subTest(requested=requested), self.assertRaisesRegex(ValueError, 'selected iOS Release platform'):
                gate.parse_load_commands(prefix, len(prefix), platform_name=requested)

    def test_missing_or_unknown_platform_is_not_a_fallback(self):
        prefix = fixture_image(2, 6, [string_command(gate.IDENTITY, gate.INSTALL_NAME)])
        with self.assertRaises(TypeError):
            gate.parse_load_commands(prefix, len(prefix))
        for name in ['ios', '', None, 2]:
            with self.subTest(platform=name), self.assertRaisesRegex(ValueError, 'explicit original Release platform'):
                gate.parse_load_commands(prefix, len(prefix), platform_name=name)

    def test_direct_and_debug_consumers_thread_the_same_platform_to_every_image(self):
        for name, platform in [('iphoneos', 2), ('iphonesimulator', 7)]:
            for debug in [False, True]:
                with self.subTest(platform=name, debug=debug), tempfile.TemporaryDirectory() as directory:
                    app = fixture_app(Path(directory).resolve(), platform, debug=debug)
                    result = gate.verify_consumer_install_name(app, platform_name=name)
                    self.assertEqual(result['status'], 'ACTUAL_CONSUMER_RELOCATABLE_LOAD_PASS')
                    self.assertEqual(len(result['reachable_consumer_images']), 2 if debug else 1)
                    self.assertFalse(result['runtime_execution'])

    def test_cross_platform_embedded_framework_is_rejected(self):
        for name, platform, embedded in [('iphoneos', 2, 7), ('iphonesimulator', 7, 2)]:
            with self.subTest(platform=name), tempfile.TemporaryDirectory() as directory:
                app = fixture_app(Path(directory).resolve(), platform, framework_platform=embedded)
                with self.assertRaisesRegex(ValueError, 'selected iOS Release platform'):
                    gate.verify_consumer_install_name(app, platform_name=name)

    def test_cross_platform_reachable_debug_image_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            app = fixture_app(Path(directory).resolve(), 2, debug=True, debug_platform=7)
            with self.assertRaisesRegex(ValueError, 'selected iOS Release platform'):
                gate.verify_consumer_install_name(app, platform_name='iphoneos')

    def test_original_strong_unique_target_load_rule_is_retained(self):
        for name, platform in [('iphoneos', 2), ('iphonesimulator', 7)]:
            for options in [{'load_command': 0x80000018}, {'duplicate': True}]:
                with self.subTest(platform=name, options=options), tempfile.TemporaryDirectory() as directory:
                    app = fixture_app(Path(directory).resolve(), platform, **options)
                    with self.assertRaisesRegex(ValueError, 'nonrelocatable, weak, duplicate'):
                        gate.verify_consumer_install_name(app, platform_name=name)


if __name__ == '__main__':
    unittest.main()
