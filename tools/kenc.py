# -*- coding: utf-8 -*-
r"""레드 선 글자 코드 (2026-12-16 밤): 한글 = 2바이트(앞 0x80~0x9F, 뒤 0xA0~0xFF), 번호 n → (0x80 + n//96, 0xA0 + n%96), data/charmap.tsv 고정(새 글자는 뒤에 붙음)
  영숫자·부호는 원래 글꼴 그대로(1바이트). 원문 글엔 0x80 이상 바이트가 없음(12-16 확인)
  python tools/kenc.py update"""
import os, sys, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CM = os.path.join(R, 'data', 'charmap.tsv')
def code(n): return bytes([0x80 + n // 96, 0xA0 + n % 96])
def load():
    if not os.path.exists(CM): return {}
    L = [l.rstrip('\n').split('\t')[1] for l in open(CM, encoding='utf-8') if not l.startswith('#')]; return {c: i for i, c in enumerate(L)}
def is_ko(c): return '가' <= c <= '힣'
def rd(k):
    D = {}
    f = os.path.join(R, 'data', 'tr', k + '.tsv')
    if os.path.exists(f):
        for l in open(f, encoding='utf-8'):
            if '\t' in l and l[0] != '#': a, b = l.rstrip('\n').split('\t', 1); D[a] = b
    return D
def chars():
    S = set()
    for f in glob.glob(os.path.join(R, 'data', 'tr', '*.tsv')) + glob.glob(os.path.join(R, 'data', 'sub', '*_ko.t*')):
        S |= {c for c in open(f, encoding='utf-8').read() if is_ko(c)}
    return S
def update():
    M = load(); n0 = len(M)
    for c in sorted(chars()):
        if c not in M: M[c] = len(M)
    assert len(M) <= 32 * 96
    with open(CM, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# 번호\t글자\t코드\n'); [f.write(f'{i}\t{c}\t{code(i).hex()}\n') for c, i in sorted(M.items(), key=lambda x: x[1])]
    print('글자', len(M), '(새로', len(M) - n0, ')')
def enc(s, M=None):
    M = M or load(); out = bytearray()
    for c in s:
        if is_ko(c): out += code(M[c])
        elif ord(c) < 0x80: out.append(ord(c))
        else: raise ValueError(f'인코딩 불가 {c!r} in {s[:40]}')
    return bytes(out)
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); update()
