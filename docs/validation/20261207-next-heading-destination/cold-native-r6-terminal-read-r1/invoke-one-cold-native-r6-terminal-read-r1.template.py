import pathlib,hashlib,stat,os,json,datetime,shutil,sys
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r6-terminal-read-r1')
CHECKS=[('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r6-terminal-read-r1/root-one-original-cold-native-terminal-read-grant-r6.json', 0, 'UNBOUND_ROOT_READ_GRANT'), ('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r6-terminal-read-r1/read-cold-native-r6-terminal-r1.py', 21072, 'a02e6d72ac6ec6db77a00ae2c95d58b8c9a3a861867fb81fc22eeb3290444baf'), ('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r6-terminal-read-r1/launch-cold-native-r6-terminal-r1.py', 0, 'UNBOUND_BOUND_LAUNCHER'), ('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r6-current-roles-transport-final/complete-original-native-gcp-intake-r6.json', 12683, 'bff30e33ba82d6736942a3ab8df4a6a8ad7fee6b62de6d1eb56cca38b512a53c')]
for name,size,digest in CHECKS:
 p=pathlib.Path(name);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink();b=p.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==digest
for name in ('terminal-read-invocation-intent-r6.json', 'cold-native-r6-terminal-transport-r1.json', 'cold-native-r6-terminal-stdout-r1.bin', 'cold-native-r6-terminal-stderr-r1.bin', 'complete-selected-terminal-r6.json.gz', 'actual-selected-originals', 'actual-cold-native-r6-terminal-r1.json', 'controller-cold-r6-current-roles-dispatch.json', 'original-managed-lease.json'):
 assert not os.path.lexists(D/name),"The single diagnostic read has already started or has output"
assert sys.platform=="linux"
memory={line.split(":")[0]:int(line.split()[1])*1024 for line in pathlib.Path("/proc/meminfo").read_text().splitlines() if len(line.split())>=2 and line.split()[1].isdigit()}
disk=shutil.disk_usage(D)
assert disk.free>=4*1024**3 and memory["MemAvailable"]>=2*1024**3,"Fresh GCP capacity refused; no SSH launched"
intent={"schema":"pinkha-one-cold-r6-terminal-read-intent/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grantSHA256":'UNBOUND_ROOT_READ_GRANT',"count":1,"state":"ONE_EXACT_DIAGNOSTIC_READ_NOW","pid":os.getpid(),"pgid":os.getpgrp(),"freshGCP":{"freeDiskBytes":disk.free,"availableMemoryBytes":memory["MemAvailable"]},"temporaryGCPMiB":{"disk":256,"memory":512},"nativeReplay":False,"resourceRelease":False}
with (D/"terminal-read-invocation-intent-r6.json").open("x") as f:json.dump(intent,f,indent=2,sort_keys=True);f.write("\n")
os.execv("/usr/bin/python3",["/usr/bin/python3",str(D/"launch-cold-native-r6-terminal-r1.py")])
