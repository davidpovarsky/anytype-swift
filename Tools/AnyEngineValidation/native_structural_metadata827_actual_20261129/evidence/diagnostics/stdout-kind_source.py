import os,stat,json
print(json.dumps({"schema":"pinkha-provider-stdout-kind-v1","stdoutKind":stat.S_IFMT(os.fstat(1).st_mode),"stdoutIsTTY":os.isatty(1),"stdoutIsPipe":stat.S_ISFIFO(os.fstat(1).st_mode),"stdoutIsSocket":stat.S_ISSOCK(os.fstat(1).st_mode),"filesRead":0,"targetWrites":0,"children":0},sort_keys=True),flush=True)
