# -*- coding: utf-8 -*-
r"""레드 선 글 추출 (2026-12-16) → data/src/*.tsv (id·원문·메모). 줄바꿈 = {LF}, 왕복 검사 포함
  ui = 종류 12(FRONT·GAME·MESSAGES) · msg = 13 · brf = 14(꼬리표 사이 문단) · name = 6 의 newname · ship/upg = 설명 글"""
import os, re, sys, glob, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RS = os.path.join(R, 'work', 'rsc')
def t12(b):
    n = struct.unpack_from('<I', b, 0)[0]; p = 4; out = []
    for _ in range(n): i = struct.unpack_from('<I', b, p)[0]; e = b.index(b'\0', p + 4); out.append((i, b[p + 4:e])); p = e + 1 + (-(e + 1) % 4)
    return out, b[p:]
def p12(L, tail): return struct.pack('<I', len(L)) + b''.join(struct.pack('<I', i) + s + b'\0' * (4 - len(s) % 4) for i, s in L) + tail
def t13(b, hd):
    p = hd; out = []
    while p + 8 < len(b): e = b.index(b'\0', p + 8); out.append((b[p:p + 8], b[p + 8:e])); p = e + 1 + (-(e + 1) % 4)
    return out, b[p:]
TAGV = ('title', 'reward', 'alive', 'bounty', 'start', 'end', 'rating', 'objectives', 'destination', 'bonus', 'killed', 'object', 'noship')
def brf_lines(b): return re.split(rb'(\r\n|\n)', b)
def collect():
    """→ {종류: [(원문, 메모)]} 고유 문장(나온 순서)"""
    out = {}; add = lambda k, t, m: out.setdefault(k, {}).setdefault(t, m) if re.search(r'[A-Za-z]{2}', t) else None
    for f in sorted(glob.glob(RS + '/*.12')):
        for i, s in t12(open(f, 'rb').read())[0]: add('ui' if 'MESS' not in f else 'msg', s.decode('latin1').replace('\n', '{LF}'), f'{os.path.basename(f)[5:]}:{i:08x}')
    for f in sorted(glob.glob(RS + '/*.13')):
        for h, s in t13(open(f, 'rb').read(), 72)[0]: add('msg', s.decode('latin1').replace('\n', '{LF}'), os.path.basename(f)[5:])
    for f in sorted(glob.glob(RS + '/*.6')):
        for m in re.finditer(rb'(?m)^newname[ \t]+([^\r\n]*?)[ \t]*\r?$', open(f, 'rb').read()): add('name', m.group(1).decode('latin1'), os.path.basename(f)[5:])
    for f in sorted(glob.glob(RS + '/*DESC_TXT.2')) + sorted(glob.glob(RS + '/*GRADES_TXT.2')):
        for g in re.split(r'(?:\r\n){2,}', open(f, 'rb').read().decode('latin1')): add('desc', g.strip('\r\n\0\x1a').replace('\r\n', '{LF}'), os.path.basename(f)[5:])
    for f in sorted(glob.glob(RS + '/*.14')):
        for l in brf_lines(open(f, 'rb').read()): add('brf' if f.endswith('.14') else 'desc', l.decode('latin1').replace('\x00', ''), os.path.basename(f)[5:]) if l not in (b'\n', b'\r\n') else None
    return out
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); O = collect(); os.makedirs(os.path.join(R, 'data', 'src'), exist_ok=True)
    for f in sorted(glob.glob(RS + '/*.12')): b = open(f, 'rb').read(); assert p12(*t12(b)) == b
    for f in sorted(glob.glob(RS + '/*.13')): b = open(f, 'rb').read(); L, t = t13(b, 72); assert b[72:] == b''.join(h + s + b'\0' * (4 - len(s) % 4) for h, s in L) + t
    for k, D in O.items(): open(os.path.join(R, 'data', 'src', k + '.tsv'), 'w', encoding='utf-8', newline='\n').write('# 원문\t메모\n' + ''.join(f'{t}\t{m}\n'.replace(t, t.replace('\t', '{TAB}'), 1) for t, m in D.items())); print(k, len(D), sum(len(t.split()) for t in D), '낱말')
