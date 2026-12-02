#!/usr/bin/env python3
"""Narrow process and disk guard extracted from the reviewed original R17 owner.

The producer/compiler is not implemented here. Original identity predicates are
retained with a shared absolute observation/drain deadline; see source-inputs.json.
"""
from pathlib import Path
import datetime
import os
import shutil
import signal
import subprocess
import time

OBSERVATION_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"}
DRAIN_RESERVE_SECONDS = 125
FINAL_RECEIPT_RESERVE_SECONDS = 15
MAX_DRAIN_SECONDS = 30
POST_DRAIN_OBSERVATION_SECONDS = 32
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
RECEIPT_RESERVE_BYTES = 2 * MAX_RECEIPT_BYTES
MEASUREMENT_TIMEOUT = 12


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


class OwnedDeadlineExpired(RuntimeError):
    pass


def require_time(deadline):
    if deadline is not None and time.monotonic() >= deadline:
        raise OwnedDeadlineExpired("owned-absolute-deadline-exhausted")


def bounded_timeout(deadline, maximum):
    if deadline is None:
        return maximum
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise OwnedDeadlineExpired("owned-absolute-deadline-exhausted")
    return min(maximum, remaining)


def earlier_deadline(first, second):
    return second if first is None else first if second is None else min(first, second)


def process_snapshot(deadline=None):
    # Only identity, parent/group, state and basename; never arguments or env.
    env = dict(OBSERVATION_ENV, LC_ALL='C')
    p = subprocess.run(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,uid=,lstart=,stat=,comm='],
                       capture_output=True, text=True, timeout=bounded_timeout(deadline, 5), env=env)
    require_time(deadline)
    require(p.returncode == 0 and len(p.stdout.encode()) <= 4 * 1024 * 1024,
            'bounded-process-observation-unavailable')
    rows = {}
    for line in p.stdout.splitlines():
        require_time(deadline)
        f = line.split(None, 10)
        # Darwin can render unrelated system UIDs as signed decimal (for example -2).
        # Parsing is observation only; owned groups and descendants still require UID501.
        require(len(f) == 11 and all(x.isdecimal() for x in f[:3]) and
                (f[3].isdecimal() or (f[3].startswith('-') and f[3][1:].isdecimal())),
                'process-row-unparseable')
        pid, ppid, pgid, uid = map(int, f[:4])
        rows[pid] = {'pid': pid, 'ppid': ppid, 'pgid': pgid, 'uid': uid,
                     'start': ' '.join(f[4:9]), 'state': f[9], 'basename': Path(f[10]).name}
    return rows


def process_identity(row):
    return (row['pid'], row['uid'], row['start'])


class OwnedBuildProcesses:
    """Retain observed descendants of this newly created session, including reparenting."""
    def __init__(self, child, started_utc, deadline=None):
        self.child = child
        self.pgid = child.pid
        self.started = datetime.datetime.fromisoformat(started_utc).timestamp()
        self.known = {}
        self.observations = []
        self.actions = []
        self.origins = {}
        self.observation_count = 0
        self.omitted_observations = 0
        self.deadline = deadline
        require_time(deadline)
        require(os.getpgid(child.pid) == self.pgid, 'original-new-session-not-observed')

    def observe(self, deadline=None):
        deadline = earlier_deadline(self.deadline, deadline)
        require_time(deadline)
        rows = process_snapshot(deadline)
        live = {pid: rows[pid] for pid, old in self.known.items()
                if pid in rows and process_identity(rows[pid]) == process_identity(old)}
        # Popen's start_new_session is original ownership evidence for this group.
        for row in rows.values():
            require_time(deadline)
            if row['pgid'] == self.pgid:
                parts = row['start'].split()
                month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(parts[1]) + 1
                hour, minute, second = map(int, parts[3].split(':'))
                started = time.mktime((int(parts[4]), month, int(parts[2]), hour, minute, second, 0, 0, -1))
                require(row['uid'] == 501 and started >= self.started - 1,
                        'original-session-identity-ambiguous')
                live[row['pid']] = row
                self.origins.setdefault(row['pid'], {'proof': 'original-new-session', 'pgid': self.pgid})
        changed = True
        while changed:
            changed = False
            for row in rows.values():
                require_time(deadline)
                if row['pid'] not in live and row['ppid'] in live:
                    require(row['uid'] == 501, 'owned-descendant-uid-changed')
                    live[row['pid']] = row
                    self.origins.setdefault(row['pid'], {'proof': 'observed-parent-chain',
                        'parent': live[row['ppid']]})
                    changed = True
        for pid, row in live.items():
            require_time(deadline)
            if pid in self.known and process_identity(self.known[pid]) != process_identity(row):
                raise RuntimeError('owned-pid-start-identity-changed')
            self.known.setdefault(pid, row)
        current = [x for x in live.values() if not x['state'].startswith('Z')]
        require_time(deadline)
        self.observation_count += 1
        observation = {'utc': utc(), 'live': current}
        if len(self.observations) >= 64:
            self.observations.pop(1)  # Keep first and final bounded observations; identities/origins are never dropped.
            self.omitted_observations += 1
        self.observations.append(observation)
        require(len(self.known) <= 2048 and len(current) <= 256, 'owned-process-receipt-bound')
        return rows, current

    def signal_live(self, sig, label, deadline=None):
        deadline = earlier_deadline(self.deadline, deadline)
        rows, live = self.observe(deadline)
        group = [x for x in live if x['pgid'] == self.pgid]
        if group:
            require(all(x['pid'] in self.known and
                        process_identity(x) == process_identity(self.known[x['pid']]) for x in group),
                    'unowned-session-member')
            try:
                require_time(deadline)
                os.killpg(self.pgid, sig)
                self.actions.append({'signal': label, 'processGroup': self.pgid, 'members': group})
            except ProcessLookupError:
                pass
        for old in live:
            require_time(deadline)
            if old['pgid'] == self.pgid:
                continue
            # An observed child may detach/reparent. It remains eligible only
            # while its retained PID+UID+start tuple still matches right now.
            current = process_snapshot(deadline).get(old['pid'])
            if current is None or process_identity(current) != process_identity(old):
                continue
            require(current['pid'] != os.getpid() and current['uid'] == 501,
                    'foreign-or-runner-process-refused')
            try:
                require_time(deadline)
                os.kill(current['pid'], sig)
                self.actions.append({'signal': label, 'retainedDescendant': current})
            except ProcessLookupError:
                pass

    def drain(self):
        # Both passes, every final identity snapshot, and sleeps consume ONE
        # absolute window. Expiry never triggers an extra confirming snapshot.
        began = time.monotonic()
        deadline = earlier_deadline(self.deadline, began + MAX_DRAIN_SECONDS)
        live = list(self.known.values())
        errors = []
        cleared = False
        try:
            require(self.deadline is not None, 'absolute-drain-deadline-required')
            require_time(deadline)
            for sig, end_offset, label in ((signal.SIGTERM, 20, 'TERM'), (signal.SIGKILL, 30, 'KILL')):
                until = min(deadline, began + end_offset)
                require_time(until)
                self.child.poll()
                _, live = self.observe(until)
                if not live:
                    cleared = self.child.returncode is not None
                    break
                self.signal_live(sig, label, until)
                while time.monotonic() < until:
                    self.child.poll()
                    _, live = self.observe(until)
                    if not live:
                        cleared = self.child.returncode is not None
                        break
                    remaining = until - time.monotonic()
                    if remaining > 0:
                        time.sleep(min(0.2, remaining))
                if cleared:
                    break
            if not cleared:
                require_time(deadline)
                self.child.poll()
                _, live = self.observe(deadline)
                cleared = not live and self.child.returncode is not None
        except BaseException as error:
            errors.append({'type': type(error).__name__, 'message': str(error)[:1200]})
            cleared = False
        expired = time.monotonic() >= deadline
        if expired:
            cleared = False
            if not errors:
                errors.append({'type': 'OwnedDeadlineExpired', 'message': 'Final drain observation deadline exhausted.'})
        return {'ownedGroupAndObservedDescendantsGone': cleared,
                'remaining': live, 'known': list(self.known.values()),
                'observations': self.observations, 'observationCount': self.observation_count,
                'omittedIntermediateObservations': self.omitted_observations,
                'origins': self.origins, 'actions': self.actions,
                'absoluteDeadlineMonotonic': deadline,
                'deadlineExpired': expired,
                'remainingIdentityUnresolved': not cleared,
                'errors': errors,
                'resourceHandbackEligible': cleared and not errors,
                'ownershipLimit': 'Original new session and directly observed descendant chains only; no daemon-name ownership inference'}


class OwnedDiskBudget:
    """One allocation baseline for the exact original cache paths and fresh evidence."""
    def __init__(self, reservation, evidence, candidates, charge_in_full, absolute_deadline=None):
        self.deadline = datetime.datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
        self.absolute_deadline = (time.monotonic() + self.deadline - time.time()
                                  if absolute_deadline is None else absolute_deadline)
        self.cap = reservation['incrementalDiskBytes']
        self.floor = reservation['systemMarginBytes'] + reservation['remainingPeerGrowthBytes']
        self.evidence = evidence
        self.charge_in_full = set(str(p) for p in charge_in_full)
        self.paths = []
        for p in candidates:
            if any(p == kept or kept in p.parents for kept in self.paths):
                continue
            self.paths = [kept for kept in self.paths if p not in kept.parents]
            self.paths.append(p)
        self.baseline = None

    def observe(self, reason, deadline=None):
        # Measurement failure is DATA retained in the receipt. It cannot escape
        # a caller's finally and erase an earlier process error or violation.
        result = {'reason': reason, 'atUTC': utc(), 'incrementalDiskBytes': self.cap,
                  'systemAndPeerFloorBytes': self.floor, 'receiptReserveBytes': RECEIPT_RESERVE_BYTES,
                  'scopedPaths': [str(p) for p in self.paths]}
        try:
            deadline = earlier_deadline(self.absolute_deadline, deadline)
            require_time(deadline)
            require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501 for p in self.paths),
                    'owned-budget-path-missing-symlink-or-owner-change')
            output = subprocess.check_output(['/usr/bin/du', '-sk', *(str(p) for p in self.paths)],
                text=True, stderr=subprocess.PIPE, timeout=bounded_timeout(deadline, MEASUREMENT_TIMEOUT))
            require_time(deadline)
            current = {}
            for line in output.splitlines():
                require_time(deadline)
                count, path = line.split('\t', 1)
                require(count.isdecimal() and path in result['scopedPaths'] and path not in current,
                        'owned-budget-du-output-mismatch')
                current[path] = int(count) * 1024
            require(set(current) == set(result['scopedPaths']), 'owned-budget-incomplete-measurement')
            if self.baseline is None:
                self.baseline = dict(current)
                # New source/input/evidence paths are charged in full, including
                # their initial allocation and every output written later.
                for path in self.charge_in_full:
                    require(path in current, 'fully-charged-path-not-in-deduplicated-scope')
                    self.baseline[path] = 0
            free = shutil.disk_usage('/System/Volumes/Data').free
            require_time(deadline)
            growth = max(0, sum(current.values()) - sum(self.baseline.values()))
            violations = []
            if growth + RECEIPT_RESERVE_BYTES > self.cap:
                violations.append('owned-scope-incremental-disk-exceeded')
            if free < self.floor + RECEIPT_RESERVE_BYTES:
                violations.append('system-or-peer-disk-margin-crossed')
            result.update(state='VIOLATION' if violations else 'WITHIN_ADMITTED_BOUNDS',
                allocatedBytesByPath=current, baselineAllocatedBytesByPath=dict(self.baseline),
                ownedGrowthBytes=growth, growthIncludingReceiptReserveBytes=growth + RECEIPT_RESERVE_BYTES,
                freeDiskBytes=free, requiredFreeBytes=self.floor + RECEIPT_RESERVE_BYTES,
                violations=violations)
        except BaseException as error:
            result.update(state='MEASUREMENT_UNAVAILABLE',
                          measurementError={'type': type(error).__name__, 'message': str(error)[:1200]})
        return result

def resources(budget, tracker, reason, maximum_rss, deadline=None):
    """Original bounded OS observations; only owned live PIDs enter RSS totals."""
    result = {"utc": utc(), "ownedDiskBudget": budget.observe(reason, deadline),
              "absoluteDeadlineMonotonic": deadline, "observationComplete": True}
    for name, argv in (
        ("memory", ["/usr/bin/memory_pressure", "-Q"]),
        ("swap", ["/usr/sbin/sysctl", "vm.swapusage"]),
    ):
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=bounded_timeout(deadline, 5),
                               env=OBSERVATION_ENV)
            require_time(deadline)
            result[name] = {"exit": p.returncode, "output": p.stdout[-1500:]}
        except Exception as error:
            result[name] = {"error": type(error).__name__}
            result["observationComplete"] = False
    result["ownedRSSBytes"] = 0
    if tracker is not None:
        try:
            _, live = tracker.observe(deadline)
            if live:
                pids = {r["pid"] for r in live}
                p = subprocess.run(["/bin/ps", "-o", "pid=,rss=", "-p",
                                    ",".join(str(n) for n in sorted(pids))],
                                   capture_output=True, text=True, timeout=bounded_timeout(deadline, 5),
                                   env=OBSERVATION_ENV)
                require_time(deadline)
                # A process may exit between identity and RSS observations.
                require(p.returncode in (0, 1), "owned-rss-observation-unavailable")
                seen = set()
                total = 0
                for line in p.stdout.splitlines():
                    require_time(deadline)
                    fields = line.split()
                    require(len(fields) == 2 and all(x.isdecimal() for x in fields),
                            "owned-rss-row-unparseable")
                    pid, rss = map(int, fields)
                    require(pid in pids and pid not in seen, "owned-rss-scope-changed")
                    seen.add(pid)
                    total += rss * 1024
                result["ownedRSSBytes"] = total
                result["ownedRSSPIDs"] = sorted(seen)
        except BaseException as error:
            result["ownedRSSObservationError"] = {"type": type(error).__name__, "message": str(error)[:1200]}
            result["observationComplete"] = False
    result["deadlineExpired"] = deadline is not None and time.monotonic() >= deadline
    result["maximumOwnedRSSBytes"] = maximum_rss
    return result


def require_resources(value):
    require(value.get("observationComplete", True) and not value.get("deadlineExpired", False),
            "resource-observation-incomplete-or-deadline-exhausted")
    require(value["ownedDiskBudget"]["state"] == "WITHIN_ADMITTED_BOUNDS",
            "owned-disk-observation-or-budget-refused")
    require(value["memory"].get("exit") == 0 and value["swap"].get("exit") == 0,
            "current-memory-or-swap-observation-unavailable")
    require(value["ownedRSSBytes"] <= value["maximumOwnedRSSBytes"],
            "owned-process-family-memory-ceiling-exceeded")


def wait_owned_producer(argv, cwd, environment, log, result, budget,
                        maximum_work_seconds, maximum_rss, fence, write_result, stop=None,
                        *, role="producer", absolute_deadline=None,
                        work_reserve_seconds=DRAIN_RESERVE_SECONDS):
    """One separately counted closed role, with remembered nested descendants.

    The only cancellation handler marks a request. It raises no asynchronous
    exception, disarms an inherited alarm on the first request, and does not
    interrupt the original TERM20/KILL10 drain on later signals.
    """
    child = None
    tracker = None
    errors, samples = [], []
    timed_out = False
    phase_began = time.monotonic()
    command_began = None
    previous_drains_known = result.get("ownedDrainKnown", True)
    if absolute_deadline is None:
        absolute_deadline = getattr(budget, "absolute_deadline",
                                    time.monotonic() + budget.deadline - time.time())
    observation_deadline = absolute_deadline - FINAL_RECEIPT_RESERVE_SECONDS
    require(role in ("producer", "before-source", "postflight"), "closed-owned-role-required")
    require(work_reserve_seconds >= MAX_DRAIN_SECONDS + FINAL_RECEIPT_RESERVE_SECONDS,
            "owned-role-must-preserve-final-drain-and-receipt-time")
    if stop is None:
        stop = {"signal": None}
    old_handlers = {}

    def receive(sig, frame):
        if stop["signal"] is None:
            stop["signal"] = sig
            signal.alarm(0)

    def sample(reason):
        sample_deadline = min(observation_deadline, time.monotonic() + POST_DRAIN_OBSERVATION_SECONDS)
        require_time(sample_deadline)
        fence()
        require_time(sample_deadline)
        value = resources(budget, tracker, reason, maximum_rss, sample_deadline)
        samples.append(value)
        require_resources(value)
        result["lastResourceObservation"] = value
        write_result(result)

    try:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
            old_handlers[sig] = signal.signal(sig, receive)
        sample("before-owned-" + role)
        require(stop["signal"] is None, "cancelled-before-owned-producer")
        remaining = absolute_deadline - time.monotonic() - work_reserve_seconds
        maximum = min(maximum_work_seconds, remaining)
        require(maximum > 0, "owned-deadline-exhausted-before-producer")
        require(role not in result.get("roleInvocations", {}), "owned-role-may-not-be-retried")
        with log.open("xb") as stream:
            started = utc()
            command_began = time.monotonic()
            child = subprocess.Popen(argv, cwd=cwd, env=environment,
                                     stdin=subprocess.DEVNULL, stdout=stream,
                                     stderr=subprocess.STDOUT, start_new_session=True)
            result.setdefault("roleInvocations", {})[role] = {"pid": child.pid, "startedUTC": started}
            result["roleInvocations"][role]["commandTimeoutSeconds"] = maximum
            if role == "producer":
                result["producerInvocations"] = result.get("producerInvocations", 0) + 1
                result["producerPID"] = child.pid
                result["producerStartedUTC"] = started
                result["actualCommandTimeoutSeconds"] = maximum
            else:
                result["verificationInvocations"] = result.get("verificationInvocations", 0) + 1
            result["ownedDrainKnown"] = False
            tracker = OwnedBuildProcesses(child, started, observation_deadline)
            tracker.observe()
            write_result(result)
            next_resource = time.monotonic() + 10
            while True:
                tracker.observe()
                code = child.poll()
                if stop["signal"] is not None:
                    raise RuntimeError("owned-controller-stop-requested:" + str(stop["signal"]))
                if time.monotonic() - command_began > maximum:
                    timed_out = True
                    raise RuntimeError("bounded-native-producer-timeout")
                if code is not None:
                    break
                if time.monotonic() >= next_resource:
                    sample("during-owned-" + role)
                    next_resource = time.monotonic() + 10
                time.sleep(1)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException as error:
        errors.append({"stage": "owned-producer", "type": type(error).__name__,
                       "message": str(error)[:1200]})
    finally:
        drain = {"ownedGroupAndObservedDescendantsGone": child is None,
                 "remaining": [], "actions": []}
        if tracker is not None:
            try:
                drain = tracker.drain()
            except BaseException as error:
                drain.update(ownedGroupAndObservedDescendantsGone=False,
                    known=list(tracker.known.values()), origins=tracker.origins,
                    observations=tracker.observations, actions=tracker.actions,
                    remainingIdentityUnresolved=True)
                errors.append({"stage": "owned-drain", "type": type(error).__name__,
                               "message": str(error)[:1200]})
        elif child is not None:
            drain["ownedGroupAndObservedDescendantsGone"] = False
            drain["remainingIdentityUnresolved"] = True
            errors.append({"stage": "owned-drain", "type": "IdentityUnavailable",
                           "message": "new child exists but original identity tracker unavailable"})
        try:
            sample("after-owned-" + role + "-drain")
        except BaseException as error:
            errors.append({"stage": "post-drain-observation", "type": type(error).__name__,
                           "message": str(error)[:1200]})
        if stop["signal"] is not None and not any(e["stage"] == "owned-producer" for e in errors):
            errors.append({"stage": "owned-producer", "type": "Cancelled",
                           "message": "cancellation remained marked after original drain"})
        if drain.get("errors"):
            errors.extend({"stage": "owned-drain", **e} for e in drain["errors"])
        if not drain["ownedGroupAndObservedDescendantsGone"]:
            errors.append({"stage": "owned-drain", "type": "OwnershipUnresolved",
                           "message": "No conclusive bounded final process observation; resource handback refused."})
        result["ownedDrainKnown"] = previous_drains_known and drain["ownedGroupAndObservedDescendantsGone"]
        # Keep the mark-only handlers installed until the outer owner has
        # sealed terminal evidence and released its locks.
        result.setdefault("ownedRoleDrains", {})[role] = drain
        handback = drain["ownedGroupAndObservedDescendantsGone"] and not errors and not timed_out and stop["signal"] is None
        result["resourceHandbackEligible"] = result.get("resourceHandbackEligible", True) and handback
        process = {"schema": "pinkha-managed-complete-owned-producer-process-v1",
            "role": role, "absoluteDeadlineMonotonic": absolute_deadline,
            "actualCommandTimeoutSeconds": None if command_began is None else maximum,
            "resourceHandbackEligible": handback,
            "command": argv, "pid": child.pid if child is not None else None,
            "processGroup": tracker.pgid if tracker is not None else None,
            "exitCode": child.poll() if child is not None else None,
            "phaseSeconds": time.monotonic() - phase_began,
            "commandSeconds": None if command_began is None else time.monotonic() - command_began,
            "timedOut": timed_out, "controllerSignal": stop["signal"],
            "errors": errors, "drain": drain, "resourceSamples": samples}
    return process, stop, old_handlers
