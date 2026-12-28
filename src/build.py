#!/usr/bin/env python3
"""Tworzy index.html (pl), en.html i uk.html z src/index.html oraz src/lang.json.

Teksty tłumaczymy w kodzie, przed wydaniem, więc nazwy wpisane w aplikacji nigdy się nie zmieniają.
Brakujące tłumaczenie przerywa budowanie. `python3 src/build.py --lista` wypisuje wszystkie teksty.
"""
import json, os, re, sys

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SRC)


def chunks(js, base):
    """Zwraca (start, koniec, rodzaj) dla napisów '...' i "..." oraz stałych części szablonów `...`."""
    out, stack, i, n, prev = [], [], 0, len(js), ''
    # stack: 't' = w szablonie, liczba = głębokość klamer w ${...}
    def template(i):
        s = i
        while js[i] != '`' and js[i:i + 2] != '${':
            i += 2 if js[i] == '\\' else 1
        out.append((base + s, base + i, 'html'))
        return i
    while i < n:
        c = js[i]
        if js.startswith('//', i) and prev != ':':
            i = js.find('\n', i)
            if i < 0: break
        elif js.startswith('/*', i):
            i = js.index('*/', i) + 2
        elif c in '\'"':
            s = i = i + 1
            while js[i] != c:
                i += 2 if js[i] == '\\' else 1
            out.append((base + s, base + i, 'str')); i += 1; prev = c
        elif c == '`':
            i = template(i + 1)
            if js[i] == '`': i += 1; prev = '`'
            else: stack.append(0); i += 2; prev = '{'
        elif c == '/' and prev in '(,=:[!&|?{};>':
            i += 1; cls = False
            while js[i] != '/' or cls:
                if js[i] == '\\': i += 1
                elif js[i] == '[': cls = True
                elif js[i] == ']': cls = False
                i += 1
            i += 1; prev = '/'
        elif c == '{' and stack:
            stack[-1] += 1; i += 1; prev = c
        elif c == '}' and stack:
            if stack[-1]: stack[-1] -= 1; i += 1; prev = c
            else:
                i = template(i + 1)
                if js[i] == '`': stack.pop(); i += 1; prev = '`'
                else: i += 2; prev = '{'
        else:
            if not c.isspace(): prev = c
            i += 1
    return out


def texts(src):
    """Pojedyncze teksty do tłumaczenia: (start, koniec) bez otaczających spacji i znaczników."""
    found = []
    def add(a, b):
        t = src[a:b]; l = len(t) - len(t.lstrip()); r = len(t.rstrip())
        if r > l and re.search(r'[^\W\d_]', t): found.append((a + l, a + r))
    def html(a, b):
        t = src[a:b]
        # początek może leżeć wewnątrz znacznika przerwanego przez ${...}
        g, l = t.find('>'), t.find('<')
        inside = src[:a].rfind('<') > src[:a].rfind('>') if g >= 0 and (l < 0 or g < l) else False
        p = g + 1 if inside else 0
        for m in re.finditer(r'(?:aria-label|placeholder|alt)="([^"]*)', t):
            add(a + m.start(1), a + m.end(1))
        for m in re.finditer(r'<[^>]*>?|[^<]+', t[p:]):
            if m[0][0] != '<' and '="' not in m[0]: add(a + p + m.start(), a + p + m.end())
    pos = 0
    for m in re.finditer(r'<script>(.*?)</script>', src, re.S):
        for a, b, kind in chunks(m[1], m.start(1)):
            if kind == 'html' or '<' in src[a:b] or '="' in src[a:b]: html(a, b)
            else: add(a, b)
    body = src.index('<body>')
    html(body, src.index('<script>', body))
    t = src.index('<title>') + 7
    add(t, src.index('</title>'))
    return sorted(set(found))


def looks_like_text(t):
    if re.search(r'[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ„…]', t): return True
    if re.search(r'[=;{}#$<>/\\]|^[a-z-]+$|^\W|\d(px|%)', t): return False
    return bool(re.match(r'[A-Z][a-z]+', t) or re.search(r'[a-z]{2,} [a-z]{2,}', t))


def main():
    src = open(os.path.join(SRC, 'index.html'), encoding='utf-8').read()
    spots = texts(src)
    if '--lista' in sys.argv:
        for t in dict.fromkeys(src[a:b] for a, b in spots):
            if looks_like_text(t): print(json.dumps(t, ensure_ascii=False))
        return
    d = json.load(open(os.path.join(SRC, 'lang.json'), encoding='utf-8'))
    missing = [t for t in dict.fromkeys(src[a:b] for a, b in spots) if looks_like_text(t) and t not in d['teksty'] and t not in d['bez_zmian']]
    if missing: sys.exit('Brak tłumaczeń:\n' + '\n'.join(missing))
    # Pozycje startowe trafiają do każdego pliku we wszystkich językach.
    lib = json.dumps(json.load(open(os.path.join(SRC, 'biblioteka-startowa.json'), encoding='utf-8')), ensure_ascii=False, separators=(',', ':'))
    # Kopia zapasowa przyjmuje w identyfikatorach tylko litery, cyfry i _.
    if re.search(r'"id":"(?!\w+")', lib): sys.exit('Zły identyfikator w bibliotece startowej')
    mark = '/*BIBLIOTEKA*/[]'
    if src.count(mark) != 1: sys.exit('Brak miejsca na bibliotekę startową')
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(src.replace(mark, lib))
    for n, lang in enumerate(('en', 'uk')):
        s, used = src, set()
        for a, b in reversed(spots):
            t = src[a:b]
            if t in d['teksty']:
                v = d['teksty'][t][n]; used.add(t)
                if re.search(r"(?<!\\)['`\"]", v): sys.exit('Cudzysłów prosty w tłumaczeniu: ' + v)
                s = s[:a] + v + s[b:]
        for a, b in d['kod'][lang]:
            if s.count(a) < 1: sys.exit(f'{lang}: nie ma w kodzie: {a}')
            s = s.replace(a, b)
        unused = set(d['teksty']) - used
        if unused: print('Nieużywane:', unused)
        open(os.path.join(OUT, lang + '.html'), 'w', encoding='utf-8').write(s.replace(mark, lib))
    print('Gotowe: index.html, en.html, uk.html;', len(d['teksty']), 'tekstów')


if __name__ == '__main__':
    main()
