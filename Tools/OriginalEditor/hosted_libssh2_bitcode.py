"""Verify the one observed, unsealed libssh2 arm64 bitcode-removal transform.

Pure bytes -> receipt: no file access, mutation, subprocess, signing, or build.
This is not a general Mach-O rewriter or an SDK/App Store acceptance oracle.
The semantic checks precede the additional exact original/observed byte pins.

Format references (field interpretation only; implementation is original):
https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h
https://github.com/apple-oss-distributions/dyld/blob/main/include/mach-o/fixup-chains.h
Actual installed fixup-chains.h SHA256:
64836772232f1a90c5dea06e9592a0e632bf167120612991d4d4a1f4051eb67d
"""

import hashlib
import struct


BEFORE_BYTES = 970464
AFTER_BYTES = 298720
BEFORE_SHA256 = '7313a44e91163d64e7eb8e9141c374074b8468a823133b6ae7ffb2c524c002b2'
AFTER_SHA256 = 'f9df33d34879f7e48e483e3787b2c1ff41e05a084ee2b9d2b58deb63380e80e3'
SEGMENT = 0x19
CHAINED_FIXUPS = 0x80000034
EXPORTS_TRIE = 0x80000033
SYMTAB = 0x2
DYSYMTAB = 0xB
FUNCTION_STARTS = 0x26
DATA_IN_CODE = 0x29
DATA_COMMANDS = {CHAINED_FIXUPS, EXPORTS_TRIE, FUNCTION_STARTS, DATA_IN_CODE}
RUNTIME_SEGMENTS = ('__TEXT', '__DATA_CONST', '__DATA')
ORIGINAL_COMMANDS = (SEGMENT,) * 5 + (
    0xD, CHAINED_FIXUPS, EXPORTS_TRIE, SYMTAB, DYSYMTAB, 0x1B,
    0x32, 0x2A, 0x2C, 0xC, 0xC, 0xC, 0xC, FUNCTION_STARTS, DATA_IN_CODE)


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def record(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def read(raw, offset, size, label):
    require(0 <= offset <= len(raw) and 0 <= size <= len(raw) - offset,
            'Out-of-bounds ' + label)
    return raw[offset:offset + size]


def unpack(format_, raw, offset, label):
    return struct.unpack(format_, read(raw, offset, struct.calcsize(format_), label))


def name(raw):
    text, separator, padding = raw.partition(b'\0')
    require(text and separator and not any(padding), 'Noncanonical segment/section name')
    return text.decode('ascii')


def parse(raw, *, original):
    require(type(raw) is bytes and len(raw) == (BEFORE_BYTES if original else AFTER_BYTES),
            'Expected the bounded immutable unsealed libssh2 arm64 bytes')
    header = unpack('<8I', raw, 0, 'Mach-O header')
    require(header[:4] == (0xFEEDFACF, 0x0100000C, 0, 6)
            and header[4:6] == ((20, 1744) if original else (19, 1592))
            and header[6:] == (34603141, 0), 'Wrong original arm64 dylib header')
    end = 32 + header[5]
    cursor, commands, segments, sections = 32, [], [], []
    for _ in range(header[4]):
        code, size = unpack('<2I', raw, cursor, 'load-command prefix')
        require(size >= 8 and size % 8 == 0 and cursor + size <= end,
                'Invalid original load-command extent')
        command = {'code': code, 'offset': cursor, 'raw': read(raw, cursor, size, 'load command')}
        if code == SEGMENT:
            values = unpack('<II16s4Q4I', command['raw'], 0, 'segment command')
            _, _, segment_name, vmaddr, vmsize, fileoff, filesize, maximum, initial, count, flags = values
            segment_name = name(segment_name)
            require(size == 72 + count * 80 and filesize <= vmsize
                    and fileoff == vmaddr and fileoff % 16384 == 0,
                    'Unexpected segment layout or section extent')
            read(raw, fileoff, filesize, 'segment payload')
            segment = {'name': segment_name, 'vmaddr': vmaddr, 'vmsize': vmsize,
                       'fileoff': fileoff, 'filesize': filesize, 'maxprot': maximum,
                       'initprot': initial, 'flags': flags, 'sections': [], 'command': command}
            prior_end = fileoff
            for index in range(count):
                section_raw = read(command['raw'], 72 + index * 80, 80, 'section command')
                s = unpack('<16s16s2Q8I', section_raw, 0, 'section fields')
                section_name, owner = name(s[0]), name(s[1])
                address, length, offset, alignment, relocation, relocations, section_flags = s[2:9]
                require(owner == segment_name and vmaddr <= address <= vmaddr + vmsize
                        and length <= vmaddr + vmsize - address and alignment <= 16
                        and relocation == relocations == 0, 'Unreviewed section address or relocation')
                zero_fill = section_flags & 0xFF in {1, 0xC, 0x12}
                if zero_fill:
                    require(offset == 0, 'Zero-fill section unexpectedly stores file bytes')
                else:
                    require(end <= offset and fileoff <= offset and prior_end <= offset
                            and length <= fileoff + filesize - offset
                            and address == vmaddr + offset - fileoff,
                            'Overlapping or moved runtime section')
                    read(raw, offset, length, 'section payload')
                    prior_end = offset + length
                section = {'name': section_name, 'segment': segment_name,
                           'address': address, 'bytes': length, 'offset': offset,
                           'zero_fill': zero_fill, 'raw': section_raw}
                segment['sections'].append(section)
                sections.append(section)
            command['segment'] = segment_name
            segments.append(segment)
        commands.append(command)
        cursor += size
    require(cursor == end, 'Load commands do not fill their declared extent')
    expected_commands = ORIGINAL_COMMANDS if original else ORIGINAL_COMMANDS[:3] + ORIGINAL_COMMANDS[4:]
    require(tuple(c['code'] for c in commands) == expected_commands,
            'Unexpected command membership/order or pre-existing signature')
    expected_segments = RUNTIME_SEGMENTS + (('__LLVM', '__LINKEDIT') if original else ('__LINKEDIT',))
    require(tuple(s['name'] for s in segments) == expected_segments, 'Unexpected segment membership/order')
    cursor = 0
    for segment in segments:
        require(segment['fileoff'] == cursor, 'Gap/overlap between original file segments')
        cursor += segment['filesize']
    require(cursor == len(raw), 'Unaccounted file tail')
    platform = next(c for c in commands if c['code'] == 0x32)
    require(unpack('<6I', platform['raw'], 0, 'build-version command') ==
            (0x32, 32, 2, 14 << 16, (16 << 16) | (2 << 8), 1),
            'Unreviewed device minimum/platform/toolchain')
    encryption = next(c for c in commands if c['code'] == 0x2C)
    require(unpack('<6I', encryption['raw'], 0, 'encryption command') ==
            (0x2C, 24, 16384, 212992, 0, 0), 'Unexpected protected/encrypted runtime extent')
    return {'header': header, 'end': end, 'commands': commands, 'segments': segments,
            'sections': sections, 'by_segment': {s['name']: s for s in segments}}


def command(info, code):
    matches = [c for c in info['commands'] if c['code'] == code]
    require(len(matches) == 1, 'Ambiguous required link-edit command')
    return matches[0]


def tables(raw, info):
    result = []
    linkedit = info['by_segment']['__LINKEDIT']
    start, end = linkedit['fileoff'], linkedit['fileoff'] + linkedit['filesize']

    def add(label, offset, length):
        require((length == 0 and offset == 0) or start <= offset <= end,
                'Table points outside original LINKEDIT')
        require(length <= end - offset if offset else length == 0, 'Link-edit table escapes LINKEDIT')
        result.append({'name': label, 'offset': offset, 'bytes': length,
                       'raw': read(raw, offset, length, label)})

    for code, label in ((CHAINED_FIXUPS, 'chained_fixups'), (EXPORTS_TRIE, 'exports_trie'),
                        (FUNCTION_STARTS, 'function_starts'), (DATA_IN_CODE, 'data_in_code')):
        c = command(info, code)
        require(len(c['raw']) == 16, 'Unexpected link-edit data-command size')
        offset, length = unpack('<2I', c['raw'], 8, label)
        add(label, offset, length)
    c = command(info, SYMTAB)
    require(len(c['raw']) == 24, 'Unexpected symbol-table command size')
    symbol_offset, symbols, string_offset, strings = unpack('<4I', c['raw'], 8, 'symbol-table fields')
    add('symbols', symbol_offset, symbols * 16)
    add('strings', string_offset, strings)
    c = command(info, DYSYMTAB)
    require(len(c['raw']) == 80, 'Unexpected dynamic-symbol-table command size')
    for field, label, width in ((32, 'table_of_contents', 8), (40, 'modules', 56),
                               (48, 'external_references', 4), (56, 'indirect_symbols', 4),
                               (64, 'external_relocations', 8), (72, 'local_relocations', 8)):
        offset, count = unpack('<2I', c['raw'], field, label)
        add(label, offset, count * width)
    cursor = start
    for item in sorted((r for r in result if r['bytes']), key=lambda r: r['offset']):
        require(item['offset'] == cursor, 'Unaccounted or overlapping LINKEDIT bytes')
        cursor += item['bytes']
    require(cursor == end, 'Unaccounted LINKEDIT suffix')
    by_name = {r['name']: r for r in result}
    string_bytes = by_name['strings']['raw']
    runtime_section_count = sum(s['segment'] in RUNTIME_SEGMENTS for s in info['sections'])
    for index in range(symbols):
        string_index, kind, section, description, value = unpack(
            '<IBBHQ', by_name['symbols']['raw'], index * 16, 'nlist_64 entry')
        require(string_index < len(string_bytes) and string_bytes.find(b'\0', string_index) >= 0,
                'Unbounded original symbol name')
        if not kind & 0xE0 and kind & 0xE == 0xE:
            require(1 <= section <= runtime_section_count,
                    'Runtime symbol refers to removed LLVM or metadata section')
    return by_name


def chained_fixups(raw, info, payload):
    require(len(payload) == 3424, 'Unexpected original chained-fixups payload size')
    header = unpack('<7I', payload, 0, 'chained-fixups header')
    require(header == (0, 32, 104, 812, 177, 1, 0), 'Unreviewed chained-fixups table format')
    _, starts, imports, symbols, count, _, _ = header
    segment_count, = unpack('<I', payload, starts, 'starts-in-image segment count')
    require(segment_count == len(info['segments']), 'Fixups do not match actual segment membership')
    offsets = unpack('<' + 'I' * segment_count, payload, starts + 4, 'segment-info offsets')
    expected = (0, 24, 48, 0, 0) if segment_count == 5 else (0, 24, 48, 0)
    require(offsets == expected and not any(payload[28:starts])
            and not any(payload[starts + 4 + 4 * segment_count:56]),
            'Changed chained-start ownership or unused starts padding')
    require(imports + count * 4 == symbols, 'Import table has a gap or overlap')
    for index in range(count):
        value, = unpack('<I', payload, imports + index * 4, 'chained import')
        ordinal, name_offset = value & 0xFF, value >> 9
        require(ordinal in {0, 1, 2, 3, 4, 0xFD, 0xFE, 0xFF}
                and name_offset < len(payload) - symbols
                and payload.find(b'\0', symbols + name_offset) >= 0,
                'Invalid original import ordinal or symbol name')
    pools, pointers = {}, []
    ranges = [(s['vmaddr'], s['vmaddr'] + s['vmsize']) for s in info['segments']
              if s['name'] in RUNTIME_SEGMENTS]
    for segment, relative in zip(info['segments'], offsets):
        if relative == 0:
            continue
        position = starts + relative
        size, page_size, pointer_format, segment_offset, maximum, pages = unpack(
            '<IHHQIH', payload, position, 'starts-in-segment')
        require(size == 24 and page_size == 16384 and pointer_format == 2
                and maximum == 0 and pages == 1 and segment['filesize'] == page_size
                and segment_offset == segment['vmaddr'] and segment['name'] in {'__DATA_CONST', '__DATA'},
                'Changed original runtime chained-start record')
        page_start, = unpack('<H', payload, position + 22, 'chain page start')
        require(page_start == 0, 'Unreviewed multiple or moved fixup-chain start')
        pools[segment['name']] = read(payload, position, size, 'complete starts-in-segment')
        cursor, visited = segment['fileoff'] + page_start, set()
        while True:
            require(cursor % 4 == 0 and cursor not in visited and len(visited) < page_size // 4
                    and segment['fileoff'] <= cursor and cursor + 8 <= segment['fileoff'] + page_size,
                    'Cyclic or escaping original fixup chain')
            visited.add(cursor)
            value, = unpack('<Q', raw, cursor, 'runtime chained pointer')
            bind, following = value >> 63, (value >> 51) & 0xFFF
            if bind:
                require((value >> 32) & ((1 << 19) - 1) == 0 and value & 0xFFFFFF < count,
                        'Invalid chained bind reserved bits/import index')
                target = {'import_index': value & 0xFFFFFF, 'addend_byte': (value >> 24) & 0xFF}
            else:
                require((value >> 44) & 0x7F == 0, 'Invalid chained rebase reserved bits')
                address = (value & ((1 << 36) - 1)) | (((value >> 36) & 0xFF) << 56)
                require(any(start <= address < end for start, end in ranges),
                        'Rebase refers to removed LLVM, moved LINKEDIT, or an unknown image region')
                target = {'runtime_address': address}
            pointers.append({'segment': segment['name'], 'offset': cursor - segment['fileoff'],
                             'word': value, 'bind': bool(bind), **target})
            if following == 0:
                break
            cursor += following * 4
    require(set(pools) == {'__DATA_CONST', '__DATA'}, 'Missing original runtime fixup pool')
    return {'pools': pools, 'pointers': pointers, 'imports': payload[imports:], 'segment_count': segment_count}


def verify(before, after):
    """Return a bounded preservation receipt, or refuse any unexplained change."""
    old, new = parse(before, original=True), parse(after, original=False)
    llvm, old_link = old['by_segment']['__LLVM'], old['by_segment']['__LINKEDIT']
    new_link = new['by_segment']['__LINKEDIT']
    removed = llvm['filesize']
    require(llvm['fileoff'] == 262144 and removed == llvm['vmsize'] == 671744
            and llvm['flags'] == 4 and llvm['maxprot'] == llvm['initprot'] == 3
            and len(llvm['sections']) == 1 and llvm['sections'][0]['name'] == '__bundle'
            and llvm['sections'][0]['bytes'] == 665730 and not llvm['sections'][0]['zero_fill']
            and llvm['command']['raw'][:8] == struct.pack('<2I', SEGMENT, 152),
            'Removal is not the exact isolated original LLVM segment')
    require(old_link['fileoff'] == llvm['fileoff'] + removed
            and new_link['fileoff'] == llvm['fileoff'] and len(before) - len(after) == removed,
            'Unexpected file contraction or LINKEDIT placement')
    expected_header = list(old['header'])
    expected_header[4] -= 1
    expected_header[5] -= len(llvm['command']['raw'])
    require(tuple(expected_header) == new['header'], 'Header changed outside removed-command accounting')
    retained = [c for c in old['commands'] if c.get('segment') != '__LLVM']
    changed_fields = []
    for previous, current in zip(retained, new['commands']):
        expected = bytearray(previous['raw'])
        fields = []
        if previous.get('segment') == '__LINKEDIT':
            fields = [(24, '<Q'), (40, '<Q')]
        elif previous['code'] in DATA_COMMANDS:
            fields = [(8, '<I')]
        elif previous['code'] == SYMTAB:
            fields = [(8, '<I'), (16, '<I')]
        elif previous['code'] == DYSYMTAB:
            fields = [(offset, '<I') for offset in (32, 40, 48, 56, 64, 72)]
        for offset, format_ in fields:
            value, = unpack(format_, expected, offset, 'relocated field')
            if value:
                require(old_link['fileoff'] <= value <= len(before), 'Relocation escapes original LINKEDIT')
                struct.pack_into(format_, expected, offset, value - removed)
                changed_fields.append({'command': previous['code'], 'field_offset': offset,
                                       'before': value, 'after': value - removed})
        require(bytes(expected) == current['raw'], 'Changed load command outside exact LINKEDIT offsets')
    require(not any(after[new['end']:old['end']]), 'Vacated command padding contains new data')
    require(before[old['end']:llvm['fileoff']] == after[old['end']:llvm['fileoff']],
            'Runtime code/data or retained header/segment padding changed')
    old_tables, new_tables = tables(before, old), tables(after, new)
    require(set(old_tables) == set(new_tables), 'Changed link-edit table membership')
    table_proofs = {}
    for label, previous in old_tables.items():
        current = new_tables[label]
        require(current['bytes'] == previous['bytes']
                and current['offset'] == (previous['offset'] - removed if previous['offset'] else 0),
                'Changed link-edit table count/extent: ' + label)
        if label != 'chained_fixups':
            require(previous['raw'] == current['raw'], 'Changed original table bytes: ' + label)
        table_proofs[label] = {'before_offset': previous['offset'], 'after_offset': current['offset'],
                               'before': record(previous['raw']), 'after': record(current['raw'])}
    old_fixups = chained_fixups(before, old, old_tables['chained_fixups']['raw'])
    new_fixups = chained_fixups(after, new, new_tables['chained_fixups']['raw'])
    require(old_fixups['pools'] == new_fixups['pools']
            and old_fixups['pointers'] == new_fixups['pointers']
            and old_fixups['imports'] == new_fixups['imports'],
            'Chained runtime starts, targets, imports, or strings changed')
    expected_link = bytearray(before[old_link['fileoff']:])
    fixup_relative = old_tables['chained_fixups']['offset'] - old_link['fileoff']
    starts_offset, = unpack('<I', old_tables['chained_fixups']['raw'], 4, 'starts offset')
    struct.pack_into('<I', expected_link, fixup_relative + starts_offset, new_fixups['segment_count'])
    require(bytes(expected_link) == after[new_link['fileoff']:],
            'Relocated LINKEDIT changed outside removal of its empty LLVM segment index')
    # Exact observed artifact identity is an additional constraint after every
    # semantic check above; it is never a substitute for payload preservation.
    require(digest(before) == BEFORE_SHA256 and digest(after) == AFTER_SHA256,
            'Bytes differ from the exact authenticated original/Apple observation')
    pointers = old_fixups['pointers']
    runtime = []
    for section in old['sections']:
        if section['segment'] in RUNTIME_SEGMENTS:
            runtime.append({key: section[key] for key in ('segment', 'name', 'address', 'offset', 'bytes', 'zero_fill')})
    return {'schema': 'otzaria.exact-libssh2-device-bitcode-preservation/1',
            'status': 'EXACT_LLVM_REMOVAL_RUNTIME_AND_LINKEDIT_PRESERVED_UNSEALED',
            'before': record(before), 'after': record(after), 'removed_segment': '__LLVM',
            'removed_segment_bytes': removed, 'removed_load_command_bytes': 152,
            'retained_runtime_and_padding': record(before[old['end']:llvm['fileoff']]),
            'runtime_sections': runtime, 'relocated_fields': changed_fields, 'tables': table_proofs,
            'chained_fixups': {'segment_count_before': old_fixups['segment_count'],
                'segment_count_after': new_fixups['segment_count'],
                'only_changed_linkedit_byte_offset': fixup_relative + starts_offset,
                'bind_pointers': sum(p['bind'] for p in pointers),
                'rebase_pointers': sum(not p['bind'] for p in pointers),
                'all_rebase_targets_in_retained_runtime': True,
                'runtime_pointer_words_and_targets_unchanged': True},
            'signing_executed': False, 'sdk_qualified': False, 'app_store_accepted': False}
