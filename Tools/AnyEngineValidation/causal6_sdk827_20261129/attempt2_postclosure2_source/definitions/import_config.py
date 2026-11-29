def import_config(path,work,proofs,linked=False):
    raw=keep_generated(path,work,proofs)
    emission=IMPORTCFG_EMITTED.get(str(path))
    need(type(emission) is dict and set(emission)=={
         'body','bytes','sha256','jsonRecord','variant','kind'} and
         raw==emission['body'] and len(raw)==emission['bytes'] and
         hashlib.sha256(raw).hexdigest()==emission['sha256'],
         'current whole importcfg equals its exact original trace emission')
    seen={};repeated=[];modules=[];main_seen=False
    for body_line,line in enumerate(raw.decode('utf-8').splitlines(),1):
        now()
        if not line or line.startswith('#'):
            continue
        if line.startswith('packagefile '):
            key,value=line[len('packagefile '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES,'closed actual imported package')
            if key in seen:
                need(not linked and seen[key]==value,
                     'only identical repeated compiler archive mappings, no conflicts')
                repeated.append({'key':key,'archive':value,'bodyLine':body_line})
            else:
                seen[key]=value
            generated_path(value,work)
            st=metadata(value)
            need(stat.S_ISREG(st[2]) and st[0]==SHM_OWNER[0] and st[3:6]==[0,0,1],
                 'actual generated import archive exists')
        elif line.startswith('importmap '):
            key,value=line[len('importmap '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES and base_package(value) in MODEL_PACKAGES,
                 'only frozen import remapping')
        elif line.startswith('modinfo '):
            need(linked and not main_seen,'one link module-info record')
            main_seen=True
            quoted=line[len('modinfo '):]
            need(len(quoted)<262144 and quoted.startswith('"') and quoted.endswith('"'),
                 'bounded Go-quoted module info')
            decoded=ast.literal_eval(quoted)
            need(type(decoded) is str,'module info is literal string only')
            known={m['path']:m for m in MODEL['modules']}
            for record in decoded.splitlines():
                if record.startswith('dep\t'):
                    fields=record.split('\t')
                    need(len(fields)==4 and fields[1] in known and
                         fields[2]==known[fields[1]]['version'] and
                         fields[3]==known[fields[1]]['sum'],'exact admitted dependency module')
                    modules.append(fields[1])
                elif record.startswith('mod\t'):
                    fields=record.split('\t')
                    need(len(fields)>=3 and fields[1]=='github.com/anyproto/any-sync-sdk' and
                         fields[2]=='(devel)','current main SDK module')
                elif record.startswith('=>\t'):
                    raise RuntimeError('unexpected module replacement')
        else:
            raise RuntimeError('unknown actual import configuration record')
    if linked:
        need(main_seen and len(modules)==len(set(modules)) and
             set(modules)=={m['path'] for m in MODEL['modules'] if not m['main']},
             'exact twelve non-main modules in generated link metadata')
    return {'path':str(path),'packageFiles':sorted(seen),'modules':sorted(modules),
            'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'identicalRepeatedPackageFiles':repeated,
            'originalEmission':{k:emission[k] for k in
                ('bytes','sha256','jsonRecord','variant','kind')}}

