"""Synthetic POSIX lock/lifetime controls only; no native or Darwin acceptance."""
import datetime as dt
import copy
import errno
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import signal
import tempfile
import unittest
from unittest import mock


SPEC = importlib.util.spec_from_file_location('reservation_under_test',
                                            Path(__file__).with_name('reserve_maintenance.py'))
holder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(holder)


class Clock:
    def __init__(self):
        self.seconds = 0.0
        self.wall_shift = 0.0
        self.epoch = dt.datetime(2026, 12, 3, 12, tzinfo=dt.timezone.utc)
        self.hook = lambda: None

    def monotonic(self):
        return self.seconds

    def utc(self):
        return self.epoch + dt.timedelta(seconds=self.seconds + self.wall_shift)

    def sleep(self, seconds):
        self.seconds += seconds
        self.hook()


class ReservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='pro02-synthetic-maintenance-')
        self.root = Path(self.temp.name)
        self.lock = self.root / 'synthetic.lock'
        self.lock.write_bytes(b'')
        self.lock.chmod(0o644)
        self.input = self.root / 'input'
        self.input.mkdir(mode=0o700)
        self.output = self.root / 'output'
        self.clock = Clock()
        self.identity = {'pid': os.getpid(), 'uid': os.getuid(),
                         'kernelStartSeconds': 1, 'kernelStartMicroseconds': 0,
                         'source': 'SYNTHETIC TEST IDENTITY; not Darwin libproc proof'}
        self.stopped = {'signal': None}
        self.admission = {'runID': 'r1', 'sourceSHA256': 'a' * 64,
                          'expiresUTC': (self.clock.utc() + dt.timedelta(seconds=20)).isoformat(),
                          'lockIdentity': {'path': str(self.lock),
                                           **holder.file_identity(self.lock.stat())}}
        self.admission_pin = self.write('admission.json', self.admission)
        self.calls = 0
        self.on_capacity = lambda: None

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, value):
        body = holder.encoded(value)
        path = self.input / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body)
        return {'path': str(path), 'bytes': len(body), 'sha256': holder.digest(body)}

    def commit(self, stem, value):
        pin = self.write(stem + '.json', value)
        fd = os.open(self.input / (stem + '.commit'), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        return pin

    def ready(self):
        path = self.output / 'ready.json'
        body = path.read_bytes()
        self.assertTrue(path.with_suffix('.commit').exists())
        return json.loads(body), {'path': str(path), 'bytes': len(body), 'sha256': holder.digest(body)}

    def release(self, ready_pin, *, wrong_ready=False):
        bound_sha = '0' * 64 if wrong_ready else ready_pin['sha256']
        review = {'schema': 'pro02-maintenance-sh-root-release-review-v1',
                  'state': 'ROOT_REVIEWED_RELEASE_ONLY', 'runID': 'r1',
                  'readySHA256': bound_sha, 'holder': self.identity,
                  'reason': 'root_reviewed_release', 'issuedUTC': self.clock.utc().isoformat(),
                  'nativeAcceptanceGranted': False}
        review_pin = self.write('root-release-review.json', review)
        self.commit('release-request', {'schema': 'pro02-maintenance-sh-release-request-v1',
                    'runID': 'r1', 'readySHA256': bound_sha, 'holder': self.identity,
                    'review': review_pin})

    def sample(self, required):
        self.calls += 1
        self.on_capacity()
        return {'observedUTC': self.clock.utc().isoformat(),
                'freeBytes': required + 1, 'requiredFreeBytes': required, 'fits': True}

    def run_core(self):
        with mock.patch.object(holder.time, 'monotonic', self.clock.monotonic), \
             mock.patch.object(holder.time, 'sleep', self.clock.sleep), \
             mock.patch.object(holder, 'utc', self.clock.utc), \
             mock.patch.object(holder, 'capacity', self.sample):
            return holder.run_holder(self.admission, self.admission_pin, self.input,
                                     self.output, 1000, 20, 5, self.identity, self.stopped)

    def exclusive_available(self, path=None):
        fd = os.open(path or self.lock, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(fd)

    def test_shared_coexistence_fresh_phase_ack_and_explicit_owned_release(self):
        other = os.open(self.lock, os.O_RDONLY)
        fcntl.flock(other, fcntl.LOCK_SH | fcntl.LOCK_NB)
        observed = []

        def step():
            ready, ready_pin = self.ready()
            fd = ready['descriptor']
            self.assertFalse(os.get_inheritable(fd))
            self.assertTrue(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
            with self.assertRaises(BlockingIOError):
                self.exclusive_available()
            if not observed:
                self.commit('phase-01-observer', {
                    'schema': 'pro02-maintenance-sh-phase-request-v1', 'runID': 'r1',
                    'phase': 'observer', 'readySHA256': ready_pin['sha256'],
                    'holder': self.identity, 'nonce': 'b' * 64,
                    'issuedUTC': self.clock.utc().isoformat(),
                    'expiresUTC': (self.clock.utc() + dt.timedelta(seconds=5)).isoformat()})
                observed.append(fd)
            elif (self.output / 'ack-phase-01-observer.commit').exists():
                ack = json.loads((self.output / 'ack-phase-01-observer.json').read_bytes())
                self.assertEqual(ack['nonce'], 'b' * 64)
                self.assertEqual(ack['holder'], self.identity)
                self.assertEqual(ack['lock'], self.admission['lockIdentity'])
                self.assertFalse(ack['phaseAdmissionGranted'])
                self.assertFalse(ack['phaseExecuted'])
                self.release(ready_pin)
                self.clock.hook = lambda: None

        self.clock.hook = step
        try:
            result = self.run_core()
            self.assertEqual(result['state'], 'RELEASED_ON_EXPLICIT_ROOT_REVIEW')
            self.assertEqual(result['phaseAcknowledgements'], 1)
            self.assertTrue(result['descriptorClosed'])
            self.assertFalse(result['nativeHandoffVerified'])
            self.assertEqual(result['producerInvocations'], 0)
            with self.assertRaises(BlockingIOError):
                self.exclusive_available()  # Independently opened other SH remains intact.
            with self.assertRaises(OSError) as caught:
                fcntl.fcntl(observed[0], fcntl.F_GETFD)
            self.assertEqual(caught.exception.errno, errno.EBADF)
        finally:
            os.close(other)
        self.exclusive_available()

    def test_capacity_refusal_before_acquisition_has_no_lock_or_ready(self):
        self.on_capacity = lambda: (_ for _ in ()).throw(holder.Refused('synthetic capacity refusal'))
        with mock.patch.object(holder.fcntl, 'flock', wraps=fcntl.flock) as acquire:
            result = self.run_core()
            self.assertEqual(acquire.call_count, 0)
        self.assertEqual(result['state'], 'FAILED_RELEASED')
        self.assertIsNone(result['ready'])
        self.assertIsNone(result['acquiredUTC'])
        self.exclusive_available()

    def test_existing_ex_owner_survives_finite_acquisition_failure(self):
        owner = os.open(self.lock, os.O_RDONLY)
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            result = self.run_core()
            self.assertEqual(result['state'], 'FAILED_RELEASED')
            self.assertIn('acquisition expired', result['error'])
            self.assertIsNone(result['acquiredUTC'])
            self.assertIsNone(result['ready'])
            self.assertLessEqual(self.clock.seconds, 5.25)
            probe = os.open(self.lock, os.O_RDONLY)
            try:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(probe, fcntl.LOCK_SH | fcntl.LOCK_NB)
            finally:
                os.close(probe)
        finally:
            os.close(owner)
        self.exclusive_available()

    def test_capacity_drop_after_acquire_or_during_hold_releases_owned_fd(self):
        for fail_at in (2, 3):
            with self.subTest(capacity_call=fail_at):
                self.output = self.root / ('output-capacity-' + str(fail_at))
                self.clock = Clock()
                self.calls = 0

                def drop():
                    if self.calls == fail_at:
                        raise holder.Refused('synthetic capacity dropped')

                self.on_capacity = drop
                result = self.run_core()
                self.assertEqual(result['state'], 'FAILED_RELEASED')
                self.assertTrue(result['descriptorClosed'])
                self.assertEqual((self.output / 'ready.commit').exists(), fail_at == 3)
                self.exclusive_available()

    def test_monotonic_expiry_survives_wall_clock_reversal(self):
        self.clock.hook = lambda: setattr(self.clock, 'wall_shift', -3600)
        result = self.run_core()
        self.assertEqual(result['state'], 'EXPIRED_RELEASED')
        self.assertLessEqual(self.clock.seconds, 17.25)
        self.assertEqual(result['phaseAcknowledgements'], 0)
        self.exclusive_available()

    def test_path_replacement_cannot_keep_a_reservation_on_a_new_inode(self):
        old = self.root / 'retained-original-synthetic.lock'

        def replace():
            self.lock.rename(old)
            self.lock.write_bytes(b'')
            self.lock.chmod(0o644)
            self.clock.hook = lambda: None

        self.clock.hook = replace
        result = self.run_core()
        self.assertEqual(result['state'], 'FAILED_RELEASED')
        self.assertIn('pathname/inode changed', result['error'])
        self.exclusive_available(old)
        self.exclusive_available(self.lock)

    def test_root_cancellation_releases_without_native_handoff(self):
        self.clock.hook = lambda: self.stopped.update(signal=signal.SIGTERM)
        result = self.run_core()
        self.assertEqual(result['state'], 'FAILED_RELEASED')
        self.assertEqual(result['signal'], signal.SIGTERM)
        self.assertFalse(result['nativeHandoffVerified'])
        self.exclusive_available()

    def test_uncommitted_request_is_ignored_and_other_ready_release_is_refused(self):
        (self.input / 'phase-01-observer.json').write_bytes(b'{partial')
        (self.input / 'phase-01-observer.json').chmod(0o600)

        def reject_other_generation():
            _, ready_pin = self.ready()
            self.release(ready_pin, wrong_ready=True)
            self.clock.hook = lambda: None

        self.clock.hook = reject_other_generation
        result = self.run_core()
        self.assertEqual(result['state'], 'FAILED_RELEASED')
        self.assertIn('release does not own this holder', result['error'])
        self.assertEqual(result['phaseAcknowledgements'], 0)
        self.exclusive_available()


class EvidenceJoinTests(unittest.TestCase):
    def test_fresh_wrapper_cannot_renew_or_contradict_original_capacity_and_peer_proofs(self):
        now = dt.datetime(2026, 12, 3, 12, tzinfo=dt.timezone.utc)
        observed = now.isoformat()
        expires = (now + dt.timedelta(seconds=20)).isoformat()
        root_pin = {'path': 'synthetic-root', 'bytes': 1, 'sha256': 'a' * 64}
        peer_pin = {'path': 'synthetic-peer', 'bytes': 1, 'sha256': 'b' * 64}
        owner_pin = {'path': 'synthetic-owner', 'bytes': 1, 'sha256': 'c' * 64}
        lock = {'path': str(holder.LEGACY_LOCK), 'device': 1, 'inode': 2,
                'uid': 501, 'gid': 20, 'mode': 0o644, 'nlink': 1}
        initial = 1000000
        required = holder.SYSTEM_MARGIN + holder.PEER_ALLOWANCE + holder.CAP - initial
        admission = {'runID': 'r1', 'sourceSHA256': 'd' * 64, 'expiresUTC': expires,
                     'originalRootDeadlineUTC': expires, 'lockIdentity': lock,
                     'capacity': {'observedUTC': observed, 'initialChargedROOTAndInputBytes': initial,
                                  'rootEvidence': root_pin, 'peerEvidence': peer_pin}}
        peer = {'schema': 'pro02-managed-complete-r5-current-peer-reconciliation-v1',
                'state': 'ROOT_RECONCILED_CURRENT_PEER_ALLOCATION', 'observedUTC': observed,
                'remainingPeerGrowthBytes': holder.PEER_ALLOWANCE,
                'cacheExclusiveUseReconciled': True, 'pairAllocationClosed': True,
                'uncertaintyAllowanceNotGlobalIdleness': True,
                'coordinationReference': 'synthetic current owner window; no actual authority'}
        proof = {'schema': 'pro02-maintenance-sh-root-preflight-v1',
                 'state': 'ROOT_OBSERVED_PREFLIGHT_ONLY_NOT_NATIVE_ADMISSION', 'observedUTC': observed,
                 'holderSourceSHA256': admission['sourceSHA256'], 'originalRootDeadlineUTC': expires,
                 'maintenanceLockIdentity': lock, 'peerEvidence': peer_pin,
                 'incrementalDiskBytes': holder.CAP, 'systemMarginBytes': holder.SYSTEM_MARGIN,
                 'remainingPeerGrowthBytes': holder.PEER_ALLOWANCE,
                 'initialChargedROOTAndInputBytes': initial, 'requiredFreeBytes': required,
                 'freeBytes': required + 1,
                 'allocatedBytesByPath': {holder.ORIGINAL_ROOT: 900000, holder.ORIGINAL_INPUT: 100000},
                 'holderOutput': {'path': str(holder.BASE / 'maintenance-reservation-r1'), 'exists': False},
                 'launchBarriers': [{'path': p, 'exists': False} for p in holder.LAUNCH_BARRIERS],
                 'staticStagingComplete': True, 'peerObservedUTC': observed,
                 'coordinationReference': peer['coordinationReference'],
                 'peerWindowReview': {'state': 'ROOT_RECONCILED_KNOWN_OWNER_GROWTH_FOR_THIS_WINDOW',
                    'observedUTC': observed, 'validThroughUTC': expires,
                    'knownOwnerRemainingGrowthBytes': 0, 'unallocatedAllowanceBytes': holder.PEER_ALLOWANCE,
                    'ownerEvidence': [owner_pin]}}

        def check(p, q):
            values = {'synthetic-root': p, 'synthetic-peer': q, 'synthetic-owner': {'synthetic': True}}
            with mock.patch.object(holder, 'read_pin', lambda pin, _uid: values[pin['path']]), \
                 mock.patch.object(holder.os.path, 'lexists', return_value=False):
                holder.validate_capacity_evidence(admission, now, required)

        check(proof, peer)
        stale = (now - dt.timedelta(seconds=31)).isoformat()

        def stale_peer(p, q):
            q['observedUTC'] = p['peerObservedUTC'] = stale

        def known_growth(p, _q):
            p['peerWindowReview']['knownOwnerRemainingGrowthBytes'] = 5 * (1 << 29)
            p['peerWindowReview']['unallocatedAllowanceBytes'] = -1 * (1 << 29)

        cases = [
            ('stale root behind fresh admission', lambda p, _q: p.update(observedUTC=stale)),
            ('stale peer behind fresh admission', stale_peer),
            ('changed allocation sum', lambda p, _q: p['allocatedBytesByPath'].update({holder.ORIGINAL_ROOT: 900001})),
            ('insufficient actual free', lambda p, _q: p.update(freeBytes=required - 1)),
            ('changed required free', lambda p, _q: p.update(requiredFreeBytes=required - 1)),
            ('peer policy broadened', lambda _p, q: q.update(remainingPeerGrowthBytes=5 * (1 << 29))),
            ('known owner exceeds peer window', known_growth),
            ('owner window expires early', lambda p, _q: p['peerWindowReview'].update(validThroughUTC=observed)),
            ('launch barrier present', lambda p, _q: p['launchBarriers'][0].update(exists=True)),
        ]
        for name, mutate in cases:
            with self.subTest(case=name):
                p, q = copy.deepcopy(proof), copy.deepcopy(peer)
                mutate(p, q)
                with self.assertRaises(holder.Refused):
                    check(p, q)


class EntryClockTests(unittest.TestCase):
    def test_main_proof_read_wall_reversal_cannot_renew_entry_caps(self):
        # Exercise the original main conversion boundary. File/identity/OS hooks
        # are synthetic; no Darwin CLI, lock, native phase or admission is run.
        for proof_seconds in (5, 21):
            with self.subTest(proof_seconds=proof_seconds):
                clock = Clock()
                entry_utc = clock.utc()
                expires = entry_utc + dt.timedelta(seconds=holder.MAX_SECONDS)
                acquire = entry_utc + dt.timedelta(seconds=holder.ACQUIRE_SECONDS)
                admission = {'runID': 'r1'}
                received_anchor = []

                def proof_read(_admission, _path, _sha, *anchor):
                    received_anchor.extend(anchor)
                    clock.seconds += proof_seconds
                    clock.wall_shift = -3600
                    return 1000, expires, acquire

                def bounded_core(_admission, _pin, _input, _output, _required,
                                 end, acquire_end, _identity, _stopped):
                    self.assertEqual(end, holder.MAX_SECONDS)
                    self.assertEqual(acquire_end, holder.ACQUIRE_SECONDS)
                    self.assertEqual(end - clock.seconds, holder.MAX_SECONDS - proof_seconds)
                    self.assertEqual(acquire_end - clock.seconds,
                                     holder.ACQUIRE_SECONDS - proof_seconds)
                    return {'state': 'RELEASED_ON_EXPLICIT_ROOT_REVIEW'}

                with mock.patch.object(holder.sys, 'argv', ['synthetic-holder', '/synthetic/admission.json']), \
                     mock.patch.object(holder.sys, 'platform', 'darwin'), \
                     mock.patch.object(holder.os, 'getuid', return_value=501), \
                     mock.patch.object(holder.os, 'getgid', return_value=20), \
                     mock.patch.object(holder.time, 'monotonic', clock.monotonic), \
                     mock.patch.object(holder, 'utc', clock.utc), \
                     mock.patch.object(holder, 'read_regular', return_value=holder.encoded(admission)), \
                     mock.patch.object(holder, 'validate_admission', side_effect=proof_read), \
                     mock.patch.object(holder, 'self_identity', return_value={'synthetic': True}) as identity, \
                     mock.patch.object(holder, 'run_holder', side_effect=bounded_core) as core, \
                     mock.patch.object(holder.signal, 'signal'), \
                     mock.patch.object(holder.signal, 'setitimer') as timer, \
                     mock.patch('builtins.print'):
                    if proof_seconds < holder.ACQUIRE_SECONDS:
                        self.assertEqual(holder.main(), 0)
                        core.assert_called_once()
                        self.assertEqual(timer.call_args_list[0].args,
                                         (holder.signal.ITIMER_REAL,
                                          holder.MAX_SECONDS - holder.FINAL_SECONDS - proof_seconds))
                        self.assertEqual(timer.call_args_list[-1].args,
                                         (holder.signal.ITIMER_REAL, 0))
                    else:
                        with self.assertRaisesRegex(holder.Refused, 'window expired before identity'):
                            holder.main()
                        identity.assert_not_called()
                        core.assert_not_called()
                        timer.assert_not_called()
                self.assertEqual(received_anchor, [entry_utc])


if __name__ == '__main__':
    unittest.main(verbosity=2)
