"""Return only identities registered in the new SDK58 execution scope."""
import os
import signal
import time


def install(m):
    def terminate_owned(child):
        identity = m.RUNTIME['identities'][child.pid]
        if identity['retired']:
            return {'verified': identity.get('verified', True), 'retired_identity': True,
                    'closure': identity['closure'], 'signal_authority_reacquired': False}
        seen = identity['seen']
        observations, signals, retired = [], [], set()
        try:
            # Register a final ancestry snapshot before the first cancellation.
            # A live direct child is bound by its unreaped Popen handle. Other
            # identities require their existing birth or that current ancestry.
            rows = m.processes()
            direct = child.poll() is None and child.pid in rows
            if direct:
                seen[child.pid] = rows[child.pid]
            owned = {pid: row for pid, row in rows.items()
                     if pid in seen and row['birth'] == seen[pid]['birth']}
            if direct:
                owned.update({pid: row for pid, row in rows.items() if row['pgid'] == child.pid})
            while True:
                descendants = {pid: row for pid, row in rows.items() if row['ppid'] in owned and pid not in owned}
                if not descendants:
                    break
                owned.update(descendants)
            seen.update(owned)
            # The signal target set is now frozen. It is never expanded after
            # TERM, and an identity once observed absent cannot be acquired again.
            frozen = dict(seen)
            groups = {child.pid} | {row['pgid'] for row in frozen.values()}

            def snapshot():
                current = m.processes()
                active = {}
                for pid, before in frozen.items():
                    row = current.get(pid)
                    if row is None or row['birth'] != before['birth']:
                        retired.add(pid)
                    else:
                        # Retirement removes signal authority, never the
                        # obligation to observe an exact identity for return.
                        active[pid] = row
                group_rows = [row for row in current.values() if row['pgid'] in groups]
                observation = {'at': m.utc(), 'exact_seen_alive_any_group': list(active.values()),
                               'known_group_members': group_rows, 'retired_pids': sorted(retired)}
                observations.append(observation)
                child.poll()
                return active, group_rows

            def closed_twice():
                active, group_rows = snapshot()
                if active or group_rows or child.returncode is None:
                    return False
                time.sleep(0.2)
                active, group_rows = snapshot()
                return not active and not group_rows and child.returncode is not None

            for signum, seconds in [(signal.SIGTERM, 8), (signal.SIGKILL, 5)]:
                if closed_twice():
                    identity.update(retired=True, verified=True, closure=observations)
                    return {'verified': True, 'closure': observations, 'signals': signals,
                            'signal_authority_reacquired': False}
                active, _ = snapshot()
                for pid in sorted(active, reverse=True):
                    # Re-read immediately before an individual signal. No
                    # numeric PG signal or unrelated membership is accepted.
                    latest = m.owned_snapshot(child.pid, {pid: frozen[pid]})
                    row = latest.get(pid)
                    if row is None or row['birth'] != frozen[pid]['birth']:
                        retired.add(pid)
                        continue
                    if pid in retired:
                        continue
                    try:
                        os.kill(pid, signum)
                        signals.append({'at': m.utc(), 'pid': pid, 'birth': row['birth'],
                                        'pgid_at_signal': row['pgid'], 'signal': int(signum)})
                    except ProcessLookupError:
                        retired.add(pid)
                deadline = time.monotonic() + seconds
                while time.monotonic() < deadline:
                    if closed_twice():
                        identity.update(retired=True, verified=True, closure=observations)
                        return {'verified': True, 'closure': observations, 'signals': signals,
                                'signal_authority_reacquired': False}
                    time.sleep(0.2)
            identity.update(retired=True, verified=False, closure=observations)
            return {'verified': False, 'closure': observations, 'signals': signals,
                    'error': 'Known scope did not return within the finite cancellation window',
                    'signal_authority_reacquired': False}
        except BaseException as error:
            identity.update(retired=True, verified=False, closure=observations)
            return {'verified': False, 'closure': observations, 'signals': signals,
                    'error': type(error).__name__ + ': ' + str(error), 'signal_authority_reacquired': False}
    m.stop_owned = terminate_owned
