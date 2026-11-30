#!/usr/bin/env python3
"""Component controls for runner admission; no GitHub/native acceptance credit."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runner_route as route


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def descriptor():
    # Synthetic registrations exist only inside these temporary component cases.
    return {
        'schema': route.DESCRIPTOR_SCHEMA, 'route': route.ROUTE,
        'repository': route.REPOSITORY, 'repository_id': 1289863025,
        'workflow_path': route.WORKFLOW, 'head_branch': route.BRANCH,
        'event': 'push', 'run_attempt': 1, 'runner_environment': 'self-hosted',
        'runner_os': 'macOS', 'runner_arch': 'ARM64',
        'developer_dir': '/Applications/Xcode.app/Contents/Developer',
        'xcode': 'Xcode 27.0\nBuild version 27A266a', 'sdk_version': '27.0',
        'group_policy': 'observe_authenticated_job',
        'registrations': {role: {'runner_id': 1001 + number,
            'runner_name': 'component-only-' + str(number),
            'labels': sorted(route.COMMON_LABELS | {label}), 'ephemeral': True}
            for number, (role, label) in enumerate(route.ROLE_LABELS.items())},
    }


class RunnerRouteControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='sdk-route-component-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.value = descriptor()
        self.path = self.root / route.DESCRIPTOR_PATH
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(encoded(self.value))
        self.git('init', '-q')
        self.git('config', 'user.name', 'SDK route component control')
        self.git('config', 'user.email', 'component.invalid@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('add', route.DESCRIPTOR_PATH)
        self.git('commit', '-qm', 'Synthetic committed descriptor for isolated controls')
        self.reference = route.committed_descriptor(self.root, repository_id=self.value['repository_id'])

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'core.autocrlf=false', '-c', 'core.eol=lf',
            '-c', 'core.hooksPath=/dev/null', '-C', str(self.root), *args], stderr=subprocess.STDOUT)

    def environment(self, role='original-editor-framework'):
        return {route.SELECTION_VARIABLE: route.ROUTE,
            'GITHUB_ACTIONS': 'true', 'GITHUB_REPOSITORY': route.REPOSITORY,
            'GITHUB_REPOSITORY_ID': str(self.value['repository_id']),
            'RUNNER_ENVIRONMENT': 'self-hosted', 'RUNNER_OS': 'macOS', 'RUNNER_ARCH': 'ARM64',
            'RUNNER_NAME': self.value['registrations'][role]['runner_name'],
            'DEVELOPER_DIR': self.value['developer_dir']}

    def job(self, role='original-editor-framework'):
        registration = self.value['registrations'][role]
        return {'id': 2001, 'run_id': 3001, 'name': role, 'status': 'in_progress',
            'runner_id': registration['runner_id'], 'runner_name': registration['runner_name'],
            'labels': registration['labels'], 'runner_group_id': 0, 'runner_group_name': None}

    def observe(self, *, role='original-editor-framework', job=None, environment=None, repository_id=1289863025):
        return route.observe_runner(self.root, self.job(role) if job is None else job,
            job_name=role, repository_id=repository_id,
            environment=self.environment(role) if environment is None else environment)

    def test_unset_and_empty_keep_original_hosted_predicate_and_shape(self):
        original = {'runner_id': 4242, 'runner_group_name': 'GitHub Actions', 'labels': ['xcode-27']}
        for environment in ({'RUNNER_ENVIRONMENT': 'github-hosted'},
                            {'RUNNER_ENVIRONMENT': 'github-hosted', route.SELECTION_VARIABLE: ''}):
            with self.subTest(environment=environment):
                self.assertIsNone(route.observe_runner(self.root, original,
                    job_name='original-editor-framework', repository_id=None, environment=environment))
                self.assertEqual(route.route_fields(None), {})
                self.assertIsNone(route.validate_recorded_route(self.root, {}, original,
                    job_name='original-editor-framework', environment=environment))

    def test_absent_route_rejects_self_hosted_and_arbitrary_hosted_identity(self):
        with self.assertRaisesRegex(RuntimeError, 'actual hosted runner'):
            route.validate_environment(self.root, {'RUNNER_ENVIRONMENT': 'self-hosted'})
        original = {'runner_id': 4242, 'runner_group_name': 'GitHub Actions', 'labels': ['xcode-27']}
        for key, value in [('runner_id', 0), ('runner_id', True),
                           ('runner_group_name', 'Default'), ('labels', ['self-hosted', 'xcode-27-xlarge'])]:
            changed = {**original, key: value}
            with self.subTest(key=key, value=value), self.assertRaisesRegex(RuntimeError, 'hosted Apple execution'):
                route.validate_runner_identity(None, changed, job_name='original-editor-framework', repository_id=None)

    def test_unknown_selection_fails_closed(self):
        for value in ('xcode-27', 'self-hosted', route.ROUTE + ' ', None, True):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, 'Unknown original SDK'):
                route.selected_route({route.SELECTION_VARIABLE: value})

    def test_all_three_roles_bind_exact_committed_policy_and_real_job_fields(self):
        for role in route.ROLE_LABELS:
            with self.subTest(role=role):
                observed = self.observe(role=role)
                self.assertEqual(observed['descriptor'], self.reference)
                self.assertEqual(observed['job_name'], role)
                self.assertEqual(observed['runner_id'], self.job(role)['runner_id'])
                self.assertEqual(observed['runner_group_id'], 0)
                self.assertIsNone(observed['runner_group_name'])
                self.assertEqual(route.route_fields(observed), {'runner_route': observed})

    def test_selected_route_requires_actual_runner_environment(self):
        for key, value in [('RUNNER_ENVIRONMENT', 'github-hosted'), ('RUNNER_OS', 'Linux'),
                           ('RUNNER_ARCH', 'X64'), ('GITHUB_ACTIONS', 'false'),
                           ('GITHUB_REPOSITORY', 'other/repository'),
                           ('DEVELOPER_DIR', '/Applications/Xcode_27.app/Contents/Developer')]:
            environment = {**self.environment(), key: value}
            with self.subTest(key=key), self.assertRaisesRegex(RuntimeError, 'actual Apple runner environment'):
                self.observe(environment=environment)

    def test_actual_repository_id_must_match_authenticated_run_and_descriptor(self):
        with self.assertRaisesRegex(RuntimeError, 'authenticated repository'):
            self.observe(repository_id=123)
        for value in ('0', '-1', '1289863025 ', '', 'True'):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, 'real GitHub repository ID'):
                self.observe(environment={**self.environment(), 'GITHUB_REPOSITORY_ID': value})
        with self.assertRaisesRegex(RuntimeError, 'authenticated repository'):
            self.observe(repository_id=True)
        with self.assertRaisesRegex(RuntimeError, 'does not describe this actual'):
            self.observe(repository_id=None)

    def test_actual_runner_name_and_role_cannot_be_borrowed(self):
        with self.assertRaisesRegex(RuntimeError, 'reviewed registrations'):
            self.observe(environment={**self.environment(), 'RUNNER_NAME': 'unregistered'})
        other = 'original-editor-release-iphoneos'
        with self.assertRaisesRegex(RuntimeError, 'does not describe this actual'):
            self.observe(environment=self.environment(other))
        with self.assertRaisesRegex(RuntimeError, 'registration'):
            self.observe(job={**self.job(), 'runner_id': self.job(other)['runner_id']})
        with self.assertRaisesRegex(RuntimeError, 'route or role'):
            self.observe(job={**self.job(), 'name': other})

    def test_labels_must_be_exact_not_a_broad_self_hosted_match(self):
        for labels in ([*self.job()['labels'], 'legacy-queue-label'], self.job()['labels'][:-1],
                       [*self.job()['labels'], self.job()['labels'][0]]):
            with self.subTest(labels=labels), self.assertRaises(RuntimeError):
                self.observe(job={**self.job(), 'labels': labels})

    def test_group_omission_is_not_an_authenticated_null(self):
        for key in ('runner_group_id', 'runner_group_name'):
            job = self.job()
            del job[key]
            with self.subTest(key=key), self.assertRaisesRegex(RuntimeError, 'does not describe this actual'):
                self.observe(job=job)
        for key, value in [('runner_group_id', True), ('runner_group_id', -1),
                           ('runner_group_name', ''), ('runner_group_name', 'name\n')]:
            with self.subTest(key=key, value=value), self.assertRaisesRegex(RuntimeError, 'group observation'):
                self.observe(job={**self.job(), key: value})
        observed = self.observe(job={**self.job(), 'runner_group_id': None, 'runner_group_name': None})
        self.assertIsNone(observed['runner_group_id'])

    def test_uncommitted_even_canonical_registration_edit_is_refused(self):
        changed = copy.deepcopy(self.value)
        changed['registrations']['original-editor-framework']['runner_id'] += 100
        self.path.write_bytes(encoded(changed))
        with self.assertRaisesRegex(RuntimeError, 'differs from committed source'):
            self.observe()

    def test_missing_descriptor_is_not_a_placeholder_registration(self):
        self.path.unlink()
        with self.assertRaisesRegex(RuntimeError, 'Missing or aliased committed'):
            self.observe()

    def test_committed_noncanonical_json_is_refused(self):
        self.path.write_bytes(json.dumps(self.value).encode())
        self.git('add', route.DESCRIPTOR_PATH)
        self.git('commit', '-qm', 'Noncanonical negative control')
        with self.assertRaisesRegex(RuntimeError, 'canonical reviewed bytes'):
            self.observe()

    def test_registered_roles_must_be_unique_and_ephemeral(self):
        for mutation in ('duplicate_id', 'duplicate_name', 'not_ephemeral', 'role_missing'):
            changed = copy.deepcopy(self.value)
            first, second = list(changed['registrations'])[:2]
            if mutation.startswith('duplicate'):
                field = 'runner_id' if mutation == 'duplicate_id' else 'runner_name'
                changed['registrations'][second][field] = changed['registrations'][first][field]
            elif mutation == 'not_ephemeral':
                changed['registrations'][first]['ephemeral'] = False
            else:
                del changed['registrations'][first]
            raw = encoded(changed)
            reference = {'path': route.DESCRIPTOR_PATH, 'bytes': len(raw),
                         'sha256': hashlib.sha256(raw).hexdigest(), 'value': changed}
            with self.subTest(mutation=mutation), self.assertRaises(RuntimeError):
                route.validate_runner_descriptor(reference, repository_id=self.value['repository_id'])

    def test_release_reuses_same_descriptor_with_distinct_completed_debug_role(self):
        debug = self.observe()
        completed = {**self.job(), 'status': 'completed', 'conclusion': 'success'}
        record = {'runner_route': debug}
        source = {route.DESCRIPTOR_PATH: {key: self.reference[key] for key in ('bytes', 'sha256')}}
        for release_role in ('original-editor-release-iphoneos', 'original-editor-release-iphonesimulator'):
            with self.subTest(role=release_role):
                self.assertEqual(route.validate_recorded_route(self.root, record, completed,
                    job_name='original-editor-framework', source_inputs=source,
                    environment=self.environment(release_role)), debug)

    def test_cross_route_and_null_route_records_cannot_be_promoted(self):
        debug = self.observe()
        for record in ({}, {'runner_route': None}):
            with self.subTest(record=record), self.assertRaisesRegex(RuntimeError, 'selected runner route differ'):
                route.validate_recorded_route(self.root, record, self.job(),
                    job_name='original-editor-framework', environment=self.environment())
        with self.assertRaisesRegex(RuntimeError, 'selected runner route differ'):
            route.validate_recorded_route(self.root, {'runner_route': debug}, self.job(),
                job_name='original-editor-framework', environment={'RUNNER_ENVIRONMENT': 'github-hosted'})

    def test_record_cannot_change_descriptor_or_group_after_authenticated_observation(self):
        original = self.observe()
        for mutation in ('descriptor', 'group'):
            changed = copy.deepcopy(original)
            if mutation == 'descriptor':
                changed['descriptor']['value']['registrations']['original-editor-framework']['runner_id'] = 9999
            else:
                changed['runner_group_id'] = None
            with self.subTest(mutation=mutation), self.assertRaises(RuntimeError):
                route.validate_recorded_route(self.root, {'runner_route': changed}, self.job(),
                    job_name='original-editor-framework', environment=self.environment())

    def test_compiled_source_must_bind_exact_descriptor_bytes(self):
        observed = self.observe()
        correct = {key: self.reference[key] for key in ('bytes', 'sha256')}
        for source in ({}, {route.DESCRIPTOR_PATH: {**correct, 'bytes': correct['bytes'] + 1}},
                       {route.DESCRIPTOR_PATH: {**correct, 'sha256': '0' * 64}}):
            with self.subTest(source=source), self.assertRaisesRegex(RuntimeError, 'Compiled SDK source'):
                route.validate_recorded_route(self.root, {'runner_route': observed}, self.job(),
                    job_name='original-editor-framework', source_inputs=source, environment=self.environment())

    def release_contract(self):
        path = Path(__file__).resolve().parents[1] / 'HostedRelease/release_contract.py'
        spec = importlib.util.spec_from_file_location('sdk_route_component_release_contract', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def release_context(self, platform_name, *, hosted=False):
        role = 'original-editor-release-' + platform_name
        job = self.job(role)
        environment = self.environment(role)
        if hosted:
            job.update(runner_id=4242, runner_name='component-hosted', runner_group_id=2,
                       runner_group_name='GitHub Actions', labels=['xcode-27'])
            environment = {'RUNNER_ENVIRONMENT': 'github-hosted'}
        observed = route.observe_runner(self.root, job, job_name=role,
            repository_id=self.value['repository_id'], environment=environment)
        source = self.git('rev-parse', 'HEAD').decode().strip()
        tree = self.git('rev-parse', 'HEAD^{tree}').decode().strip()
        control = {'sha': source, 'tree': tree, 'root': str(self.root), 'files': {}}
        context = {'source_sha': source, 'run_id': job['run_id'], 'platform': platform_name,
                   'workflow_path': route.WORKFLOW, 'job': job, **route.route_fields(observed)}
        path = self.root / 'build/component-controller' / (platform_name + '-job.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded(context))
        environment.update(GITHUB_SHA=source, GITHUB_RUN_ID=str(job['run_id']), GITHUB_RUN_ATTEMPT='1',
            GITHUB_REPOSITORY=route.REPOSITORY, GITHUB_REF='refs/heads/' + route.BRANCH,
            GITHUB_WORKFLOW_REF=route.REPOSITORY + '/' + route.WORKFLOW + '@refs/heads/' + route.BRANCH,
            GITHUB_JOB='original-editor-release', OTZARIA_HOSTED_RELEASE_JOB_CONTEXT=str(path),
            OTZARIA_HOSTED_RELEASE_JOB_CONTEXT_SHA256=hashlib.sha256(path.read_bytes()).hexdigest())
        for name in ('PATH', 'SystemRoot', 'SYSTEMROOT', 'WINDIR', 'PATHEXT', 'TEMP', 'TMP'):
            if name in os.environ:
                environment[name] = os.environ[name]
        return control, context, environment

    def test_actual_release_descriptor_code_exports_each_validated_role(self):
        contract = self.release_contract()
        for platform_name in ('iphoneos', 'iphonesimulator'):
            control, context, environment = self.release_context(platform_name)
            with self.subTest(platform=platform_name), mock.patch.dict(os.environ, environment, clear=True), \
                    mock.patch.object(contract.platform, 'system', return_value='Darwin'), \
                    mock.patch.object(contract.platform, 'machine', return_value='arm64'), \
                    mock.patch.object(contract.sys, 'version_info', (3, 12, 0)):
                value, path = contract.create_execution(self.root, control,
                    self.root / ('build/' + platform_name + '-evidence'),
                    self.root / ('build/' + platform_name + '-work'), platform_name,
                    ['component-only-not-a-native-invocation'], control['sha'])
                self.assertEqual(value['runner_route'], context['runner_route'])
                self.assertEqual(json.loads(path.read_bytes()), value)
                contract.validate_execution(value, self.root, control, platform_name)
                self.assertEqual(contract.identity(value, path)['hosted_execution']['runner_route'],
                                 context['runner_route'])

    def test_release_descriptor_code_refuses_dropped_or_foreign_runner_route(self):
        contract = self.release_contract()
        control, context, environment = self.release_context('iphoneos')
        with mock.patch.dict(os.environ, environment, clear=True), \
                mock.patch.object(contract.platform, 'system', return_value='Darwin'), \
                mock.patch.object(contract.platform, 'machine', return_value='arm64'), \
                mock.patch.object(contract.sys, 'version_info', (3, 12, 0)):
            value, _ = contract.create_execution(self.root, control, self.root / 'build/evidence',
                self.root / 'build/work', 'iphoneos', ['component-only'], control['sha'])
            missing = {key: item for key, item in value.items() if key != 'runner_route'}
            with self.assertRaisesRegex(RuntimeError, 'selected runner route differ'):
                contract.validate_execution(missing, self.root, control, 'iphoneos')
            foreign = copy.deepcopy(value)
            foreign['runner_route']['job_name'] = 'original-editor-framework'
            with self.assertRaisesRegex(RuntimeError, 'route or role'):
                contract.validate_execution(foreign, self.root, control, 'iphoneos')

    def test_original_hosted_release_descriptor_keeps_absent_route(self):
        contract = self.release_contract()
        control, _, environment = self.release_context('iphoneos', hosted=True)
        with mock.patch.dict(os.environ, environment, clear=True), \
                mock.patch.object(contract.platform, 'system', return_value='Darwin'), \
                mock.patch.object(contract.platform, 'machine', return_value='arm64'), \
                mock.patch.object(contract.sys, 'version_info', (3, 12, 0)):
            value, path = contract.create_execution(self.root, control, self.root / 'build/evidence',
                self.root / 'build/work', 'iphoneos', ['component-only'], control['sha'])
            self.assertNotIn('runner_route', value)
            self.assertNotIn('runner_route', json.loads(path.read_bytes()))


if __name__ == '__main__':
    unittest.main(verbosity=2)
