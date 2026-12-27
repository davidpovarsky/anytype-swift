"""Lossless Swift spans. Interpolation bodies re-enter the code scanner."""
import re

SPECIAL = re.compile(r'//|/\*|/(?=\S)|#*(?:"""|")|#+/|[()]')
BLOCK = re.compile(r'/\*|\*/')


def scan(source):
    """Yield (kind, start, end), excluding delimiters from literal spans."""
    def code(i, nested=False):
        start = i
        depth = 0
        while match := SPECIAL.search(source, i):
            token = match[0]
            a, i = match.span()
            if token == '/':
                # A slash after an expression is division. At an expression start,
                # protect the whole regex, even if it contains quotes or comment markers.
                if not re.search(r'(?:^|[=({\[,!:;]|\breturn)\s*$', source[max(0,a-80):a]):
                    continue
                regex = re.compile(r'(?:\\[^\n]|[^/\\\n])+/').match(source, i)
                if not regex:
                    continue
                yield 'code', start, a
                yield 'literal', a, regex.end()
                start = i = regex.end()
                continue
            if token == '(':
                depth += 1
                continue
            if token == ')':
                if nested and not depth:
                    yield 'code', start, i
                    return i
                depth -= 1
                continue
            yield 'code', start, a
            if token == '//':
                i = source.find('\n', i)
                if i < 0:
                    i = len(source)
                yield 'comment', a, i
            elif token == '/*':
                level = 1
                while level:
                    m = BLOCK.search(source, i)
                    if not m:
                        raise ValueError('unclosed comment')
                    level += 1 if m[0] == '/*' else -1
                    i = m.end()
                yield 'comment', a, i
            else:
                yield 'delimiter', a, i
                end = token[::-1]
                escape = '\\' + '#' * token.count('#')
                special = re.compile(re.escape(end) + '|' + re.escape(escape))
                start = i
                while True:
                    m = special.search(source, i)
                    if not m:
                        raise ValueError(f'unclosed {token} at {a}')
                    i = m.end()
                    if m[0] == end:
                        yield 'literal', start, m.start()
                        yield 'delimiter', m.start(), i
                        break
                    if source.startswith('(', i):
                        yield 'literal', start, m.start()
                        yield 'delimiter', m.start(), i + 1
                        i = yield from code(i + 1, True)
                        start = i
                    else:
                        i += 1
            start = i
        if nested:
            raise ValueError('unclosed interpolation')
        yield 'code', start, len(source)
    yield from code(0)


def masked(source, spans):
    def piece(kind, a, b):
        if kind == 'code':
            return source[a:b]
        if kind == 'delimiter' and source[b-1] == '(':
            return ' ' * (b-a-1) + '('
        if '\n' not in source[a:b]:
            return ' ' * (b-a)
        return re.sub(r'[^\n]', ' ', source[a:b])
    return ''.join(piece(*span) for span in spans)


# Resolve the graph across files before visiting any stored members. A positive
# match is conservative even if several modules declare the same short name.
DECL = re.compile(r'\b(struct|class|actor|enum|protocol|extension)\s+(?!(?:var|func|let|subscript)\b)(`?[\w.]+`?)([^{};]*)\{')
ALIAS = re.compile(r'\btypealias\s+(\w+)(?:<[^{};=]*>)?\s*=\s*([^\n;{}]+(?:\s*&\s*\n[^\n;{}]+)*)')
SERIAL = {'Encodable', 'Decodable', 'Codable'}
SYSTEM = {'AppIntent', 'AppEntity', 'AppEnum', 'Widget', 'AppShortcutsProvider'}
KNOWN = set("""Sendable Equatable Hashable Comparable ObservableObject Identifiable View
CaseIterable SwiftUI NSObject NSObjectProtocol AnyObject Error LocalizedError CustomNSError
CustomStringConvertible CustomDebugStringConvertible RawRepresentable XCTestCase
NSTextStorageDelegate UICollectionViewDelegate UICollectionViewDropDelegate UIGestureRecognizerDelegate
UIViewControllerRepresentable UIViewController UIView Observable OptionSet CodingKey String Int UInt""".split())


def names(header, alias=False):
    header = re.split(r'\bwhere\b', header)[0]
    while '<' in header:
        simplified = re.sub(r'<[^<>]*>', '', header)
        if simplified == header:
            return {'<unresolved>'}
        header = simplified
    if not alias:
        header = header.partition(':')[2]
    return {name.split('.')[-1] for name in re.findall(r'[\w.]+', header)
            if name not in ('unchecked', 'preconcurrency', 'any', 'some', 'retroactive')}


class Conformances:
    def __init__(self):
        self.edges = {}

    def add(self, code):
        for match in DECL.finditer(code):
            name = match[2].strip('`').split('.')[-1]
            self.edges.setdefault(name, set()).update(names(match[3]))
        for match in ALIAS.finditer(code):
            self.edges.setdefault(match[1], set()).update(names(match[2], True))

    def resolve(self, owner):
        seen = set()
        active = set()
        unresolved = set()

        def visit(name):
            if name in active:
                unresolved.add('cycle through ' + name)
            if name in seen:
                return
            seen.add(name)
            if name != owner and name in KNOWN | SERIAL | SYSTEM:
                return
            if name not in self.edges:
                unresolved.add(name)
                return
            active.add(name)
            for base in self.edges[name]:
                visit(base)
            active.remove(name)

        visit(owner)
        return seen & SERIAL, seen & SYSTEM, unresolved



MEMBER = re.compile(DECL.pattern + r'|[{}]|\b(case|let|var)\s+')
SYMBOL = re.compile(r'\s*`?(\w+)`?')


def members(code, start, enum_case):
    # Split only at a top-level comma. Parentheses in a payload type and
    # generics in stored properties can themselves contain commas.
    while match := SYMBOL.match(code, start):
        yield match[1], match.end(), False
        depth = 0
        for token in re.compile(r'[][(){}<>,;\n]').finditer(code, match.end()):
            end = token.end()
            ch = token[0]
            if ch in '({[<':
                depth += 1
            elif ch in ')}]>':
                if not depth:
                    return
                depth -= 1
            elif depth == 0:
                if ch == '\n' and enum_case and code[match.end():end].isspace() and re.compile(r'\s*\(').match(code, end):
                    continue
                if ch != ',':
                    return
                start = end
                break
            if enum_case and depth == 1 and ch in '(,':
                label = re.compile(r'\s*`?(\w+)`?(?:\s+`?\w+`?)?\s*:').match(code, end)
                if label:
                    yield label[1], label.end(), True
        else:
            return


def computed(source, spans, graph=None, errors=None, code=None):
    if code is None:
        code = masked(source, spans)
    if graph is None:
        graph = Conformances()
        graph.add(code)
    stack = []
    for match in MEMBER.finditer(code):
        kind, name, _, keyword = match.groups()
        if name:
            owner = name.strip('`').split('.')[-1]
            stack.append((owner, kind == 'enum'))
            if 'pinkha' in owner.lower() and graph.resolve(owner)[1]:
                yield owner, 'system type', owner, owner
        elif match[0] == '{':
            stack.append(None)
        elif match[0] == '}':
            if stack:
                stack.pop()
        elif stack and stack[-1]:
            owner, enum = stack[-1]
            case = keyword == 'case'
            if case and not enum:
                continue
            if not case and re.search(r'\b(?:static|class)\s*$', code[max(0,match.start()-32):match.start()]):
                continue
            for symbol, end, associated in members(code, match.end(), case):
                if 'pinkha' not in symbol.lower():
                    continue
                if not case:
                    serial, _, unknown = graph.resolve(owner)
                    if not serial:
                        if not unknown:
                            continue
                        if errors is not None:
                            errors.append(f'unresolved conformance {owner}.{symbol}: {sorted(unknown)}')
                value = symbol
                if case and (raw := re.match(r'\s*=\s*#*"([^"\n]*)"', source[end:])):
                    value = raw[1]
                yield owner, 'associated label' if associated else keyword, symbol, value
    for m in re.finditer(r'@objc\s*\(\s*(\w+)\s*\)', code):
        if 'pinkha' in m[1].lower():
            yield m[1], 'objc', m[1], m[1]


# Mask strings and comments before following calls. Keep outer calls while nested
# expressions close, including multiline arguments and collection literals.
PUNCT = re.compile(r'[()\[\]{},:]')
CALLEE = re.compile(r'\s*([\w.]+)')
LABEL = re.compile(r'\s*(\w+)\s*$')


def sites(source, spans, code=None):
    if code is None:
        code = masked(source, spans)
    frames = []
    pos = 0
    for kind, a, b in spans:
        if kind != 'literal' or 'pinkha' not in source[a:b].lower():
            continue
        for m in PUNCT.finditer(code, pos, a):
            token = m[0]
            if token in '([{':
                name = CALLEE.match(code[max(0, m.start()-120):m.start()][::-1])
                frames.append([name[1][::-1] if name else '', token, '', m.end(), 0])
            elif token in ')]}':
                if frames:
                    frames.pop()
            elif frames:
                frame = frames[-1]
                if token == ',':
                    frame[2:5] = '', m.end(), frame[4]+1
                elif label := LABEL.match(code, frame[3], m.start()):
                    frame[2] = label[1]
        pos = a
        yield a, [tuple(frame) for frame in frames]
