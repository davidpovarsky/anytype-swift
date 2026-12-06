"""The unchanged original Device profiles on the actually installed SDK50b."""
import copy,unittest
from pathlib import Path
import application_native_device_export as native
import application_python_device_export as python
P=Path('/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer')
class DeviceSourceTests(unittest.TestCase):
    def test_original_native_profiles_bind_actual_application_install(self):
        profile=native.read_profiles(P);proof=native.source_identity(P,profile)
        self.assertEqual(set(profile['profiles']),{'libssh2.framework','openssl.framework'})
        self.assertEqual(proof['application_revision'],'50b69740252c519d46a46ec0e766b17cf25c8064')
        self.assertTrue(proof['original_seal_algorithm_and_profiles_unchanged'])
    def test_exact_287_original_python_files_and_actual_archive_are_distinct(self):
        profile=python.read_profile(P);proof=python.source_identity(P,profile)
        self.assertEqual(proof['matched_prepared_source_files'],287)
        self.assertIsNone(proof['selected_original_signature'])
        self.assertFalse(proof['archive_identity_transferred'])
        self.assertNotEqual(proof['device_archive']['checksum'],proof['native_profile_device_archive']['checksum'])
        self.assertEqual(proof['native_profile_device_archive'],profile['artifact'])
        self.assertFalse(proof['sdk_accepted'])
    def test_mutable_profile_cannot_retarget_original_files_or_source(self):
        original=python.read_profile(P)
        for mutate in [lambda p:p.update(prepared_framework_path='Vendor/Python/../other'),lambda p:p['profile']['files']['Python'].update(sha256='0'*64),lambda p:p['artifact'].update(checksum='0'*64)]:
            with self.subTest(mutation=repr(mutate)):
                profile=copy.deepcopy(original);mutate(profile)
                with self.assertRaises(ValueError):python.source_identity(P,profile)
if __name__=='__main__':unittest.main(verbosity=2)
