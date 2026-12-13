"""Process/capacity helpers extracted from the accepted DOCX execution envelope.
Only resource ceilings are parameterized for this different component phase.
The original DOCX test/acceptance protocol is not invoked or claimed here.
"""
import datetime, hashlib, json, os, re, resource, shutil, stat, subprocess, time
from pathlib import Path
GIB = 1024 ** 3
RUNTIME = None

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def atomic(path, value):
    temp = path.with_name(path.name + '.tmp-' + str(os.getpid()))
    with temp.open('x') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)

def query(command, timeout=10):
    return subprocess.check_output(command, text=True, timeout=timeout).strip()

def parse_processes(text):
    rows = {}
    for line in text.splitlines():
        fields = line.split(None, 9)
        if len(fields) == 10:
            pid = int(fields[0])
            rows[pid] = {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
                         'rss_bytes': int(fields[3]) * 1024, 'birth': ' '.join(fields[4:9]),
                         'command': fields[9]}
    return rows

def processes():
    return parse_processes(query(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,rss=,lstart=,args=']))

def owned_snapshot(pgid, seen):
    # Global ps has timed out on this host. Closure can select the original
    # process group plus every already witnessed PID, including moved groups.
    # A failed targeted observation is UNKNOWN, never an empty observation.
    rows = {}
    for selector, value in [('-g', str(pgid)), ('-p', ','.join(str(p) for p in sorted(set(seen) | {pgid})))]:
        result = subprocess.run(['/bin/ps', selector, value, '-o', 'pid=,ppid=,pgid=,rss=,lstart=,args='],
                                capture_output=True, text=True, timeout=3)
        assert result.returncode in (0, 1) and not result.stderr.strip(), 'targeted owned process observation failed'
        assert result.returncode == 0 or not result.stdout.strip(), 'nonempty unsuccessful process observation'
        rows.update(parse_processes(result.stdout))
    return rows

def capacity():
    memory = query(['/usr/bin/memory_pressure', '-Q'])
    match = re.search(r'memory free percentage:\s*(\d+)%', memory)
    assert match
    total = int(query(['/usr/sbin/sysctl', '-n', 'hw.memsize']))
    vm = query(['/usr/bin/vm_stat'])
    page_size = int(re.search(r'page size of (\d+) bytes', vm).group(1))
    counts = {k: int(v) for k, v in re.findall(r'^(Pages [^:]+):\s+(\d+)\.', vm, re.M)}
    available = sum(counts.get(k, 0) for k in ('Pages free', 'Pages inactive', 'Pages speculative')) * page_size
    return {'at': utc(), 'disk_free_bytes': shutil.disk_usage('/System/Volumes/Data').free,
            'memory_free_percent': int(match.group(1)),
            'memory_pressure_estimate_bytes': total * int(match.group(1)) // 100,
            'memory_available_estimate_bytes': available,
            'memory_available_basis': 'vm_stat free+inactive+speculative',
            'pressure_level': int(query(['/usr/sbin/sysctl', '-n', 'kern.memorystatus_vm_pressure_level']))}

def allocated(root):
    blocks = 0
    logical = 0
    seen = set()
    for parent, directories, files in os.walk(root):
        for name in ['.'] + directories + files:
            p = Path(parent) / name
            try:
                st = p.lstat()
            except FileNotFoundError:
                continue
            key = (st.st_dev, st.st_ino)
            if key in seen:
                continue
            seen.add(key)
            blocks += st.st_blocks * 512
            if stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
                logical += st.st_size
    return {'allocated_bytes': blocks, 'logical_bytes': logical, 'nodes': len(seen)}

def execute(command, label, logfile, seconds, runtime):
    record = {'label': label, 'command': command, 'started_at': utc()}
    runtime['receipt']['steps'].append(record)
    child = None
    seen = {}
    try:
        stderr_path = logfile.with_name(logfile.stem + '.stderr.log')
        with logfile.open('xb') as log, stderr_path.open('xb') as err:
            child = subprocess.Popen(command, cwd=runtime['work'], env=runtime['environment'],
                                     stdout=log, stderr=err, start_new_session=True)
            runtime['children'].append(child)
            runtime['identities'][child.pid] = {'seen': seen, 'retired': False, 'closure': []}
            record.update(pid=child.pid, pgid=child.pid)
            runtime['lease'].update(child_pid=child.pid)
            atomic(runtime['lease_path'], runtime['lease'])
            atomic(runtime['out'] / 'STATUS.json', {'at': utc(), 'phase': runtime['phase'], 'stage': label,
                                                  'pid': child.pid, 'controller_pid': os.getpid()})
            limit = min(runtime['work_deadline'], time.monotonic() + seconds)
            while child.poll() is None:
                if time.monotonic() >= limit:
                    raise TimeoutError(label + ': finite command/whole-operation deadline')
                rows = processes()
                own = {pid: row for pid, row in rows.items() if row['pgid'] == child.pid}
                own.update({pid: row for pid, row in rows.items() if pid in seen and row['birth'] == seen[pid]['birth']})
                while True:
                    descendants = {pid: row for pid, row in rows.items() if row['ppid'] in own and pid not in own}
                    if not descendants:
                        break
                    own.update(descendants)
                seen.update(own)
                rss = sum(row['rss_bytes'] for row in own.values()) + int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
                disk = allocated(runtime['work'])
                host = capacity()
                sample = {**host, **disk, 'label': label, 'owned_rss_bytes': rss}
                runtime['receipt']['peak_rss_bytes'] = max(runtime['receipt']['peak_rss_bytes'], rss)
                runtime['receipt']['peak_allocated_bytes'] = max(runtime['receipt']['peak_allocated_bytes'], disk['allocated_bytes'])
                runtime['receipt']['peak_logical_bytes'] = max(runtime['receipt']['peak_logical_bytes'], disk['logical_bytes'])
                with (runtime['out'] / 'resource-samples.jsonl').open('a') as f:
                    f.write(json.dumps(sample) + '\n')
                assert rss <= runtime['config']['own_peak_ram_bytes'], 'declared owned RAM ceiling'
                assert max(disk['allocated_bytes'], disk['logical_bytes']) <= runtime['disk_ceiling_bytes'], 'declared total phase disk ceiling'
                assert host['pressure_level'] == 1, 'actual memory pressure'
                assert host['disk_free_bytes'] >= runtime['config']['disk_reserve_bytes'] + runtime['config']['peer_new_bytes'], 'OS and peer disk reserve'
                assert host['memory_available_estimate_bytes'] >= runtime['config']['ram_reserve_bytes'] + runtime['config']['peer_ram_bytes'], 'OS and peer RAM reserve'
                time.sleep(0.5)
            record['exit_code'] = child.wait()
    except BaseException as exc:
        record['error'] = type(exc).__name__ + ': ' + str(exc)
        if child is not None:
            stop_owned(child)
            record['exit_code'] = child.returncode
        raise
    finally:
        record['finished_at'] = utc()
        record['log_sha256'] = digest(logfile) if logfile.exists() else None
        stderr_path = logfile.with_name(logfile.stem + '.stderr.log')
        record['stderr_sha256'] = digest(stderr_path) if stderr_path.exists() else None
        if child is not None:
            closure = []
            try:
                for _ in range(2):
                    rows = owned_snapshot(child.pid, seen)
                    alive = [row for row in rows.values() if row['pgid'] == child.pid]
                    exact = [row for pid, row in rows.items() if pid in seen and row['birth'] == seen[pid]['birth']]
                    closure.append({'at': utc(), 'group_members': alive, 'exact_seen_alive': exact})
                    time.sleep(0.1)
            except BaseException as exc:
                record['closure_error'] = type(exc).__name__ + ': ' + str(exc)
            record['closure'] = closure
            record['physical_return'] = len(closure) == 2 and not record.get('closure_error') and child.poll() is not None and all(not x['group_members'] and not x['exact_seen_alive'] for x in closure)
            if record['physical_return']:
                runtime['identities'][child.pid].update(retired=True, closure=closure)
        atomic(runtime['out'] / 'PROGRESS.json', runtime['receipt'])
    assert record.get('physical_return'), 'owned command closure incomplete'
    return record['exit_code']
