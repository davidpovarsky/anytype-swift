def original_importcfg_emissions(log_raw,work,expected_paths):
    need(type(log_raw) is bytes and len(log_raw)<=LOG_CAP and b'\0' not in log_raw,
         'bounded exact original importcfg trace')
    need(type(work) is str and re.fullmatch(
         re.escape(str(BUILD/'work'))+r'/go-build[0-9]+',work),
         'original importcfg work belongs to the fixed owned build')
    pattern=re.escape(work)+r'/b[0-9]{3}/importcfg(?:\.link)?'
    need(type(expected_paths) is list and 0<len(expected_paths)<=191 and
         all(type(p) is str and re.fullmatch(pattern,p) for p in expected_paths) and
         len(set(expected_paths))==len(expected_paths),
         'closed finite importcfg paths from actual compiler and linker arguments')
    expected=set(expected_paths);emitted={};records=0;body_bytes=0
    variants={r['id'] for r in MODEL['packages']}|{PACKAGE}
    for line in log_raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode())<=1048576,'bounded original importcfg event line')
        if not line.startswith('{"'):
            continue
        obj=parse(line.encode())
        if type(obj) is not dict or 'Action' not in obj:
            continue
        records+=1
        need(records<=20000,'bounded original importcfg event records')
        if obj['Action']!='build-output':
            continue
        output=obj.get('Output')
        need(type(output) is str,'original importcfg build output text')
        cat=re.fullmatch(r"cat >("+pattern+r") << 'EOF' # internal\n([\s\S]*)EOF\n",output)
        echo=re.fullmatch(r"echo '# import config' > \$WORK/(b[0-9]{3}/importcfg) # internal\n",
                          output)
        if cat is None and echo is None:
            continue
        need(set(obj)=={'ImportPath','Action','Output'} and
             type(obj['ImportPath']) is str and obj['ImportPath'] in variants,
             'exact admitted variant of original importcfg emission')
        path=cat.group(1) if cat is not None else work+'/'+echo.group(1)
        body=cat.group(2).encode() if cat is not None else b'# import config\n'
        need(path in expected and path not in emitted,
             'one exact original emission per declared importcfg')
        need(0<len(body)<=2097152 and b'\0' not in body,
             'finite complete original importcfg body')
        body_bytes+=len(body)
        need(body_bytes<=2097152,'bounded complete importcfg emission bodies')
        emitted[path]={'body':body,'bytes':len(body),
            'sha256':hashlib.sha256(body).hexdigest(),'jsonRecord':records,
            'variant':obj['ImportPath'],'kind':'cat' if cat is not None else 'echo'}
    need(set(emitted)==expected,'all declared importcfg bodies emitted exactly once')
    return emitted

