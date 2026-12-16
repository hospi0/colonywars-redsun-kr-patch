# -*- coding: utf-8 -*-
r"""레드 선 글 조립 (2026-12-16 밤): 번역(data/tr) → 자원 바이트 {work/rsc 파일 이름: 새 바이트}
  12(FRONT·GAME = ui, MESSAGES = msg) · 13(임무 무전 = msg) · 14(브리핑 줄 = brf) · SHIPDESC_TXT(desc 묶음) · 6(임무 대본 newname = name) · 8(글꼴: 224·225 덧붙임)
  UPGRADES_TXT 는 화면에 안 나와 원문 유지(docs §4). 영문 원작·가변폭 글꼴이라 부호 뒤 공백은 시리즈(1편·벤전스)처럼 그대로 둠"""
import os, re, sys, glob, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import extract as E, kenc, build_font
RS = os.path.join(R, 'work', 'rsc')
def enc(t, M): return kenc.enc(t.replace('{LF}', '\n').replace('{TAB}', '\t'), M)
def build():
    M = kenc.load(); out = {}; used = {}; tr = {k: kenc.rd(k) for k in ('ui', 'msg', 'brf', 'desc', 'name')}
    def T(k, en):
        en = en.replace('\t', '{TAB}')
        if en in tr[k]: used.setdefault(k, set()).add(en); return tr[k][en]
    for f in sorted(glob.glob(RS + '/*.12')):
        b = open(f, 'rb').read(); L, tail = E.t12(b); k = 'msg' if 'MESS' in f else 'ui'; N = []
        for i, s in L:
            t = T(k, s.decode('latin1').replace('\n', '{LF}')); N.append((i, enc(t, M) if t is not None else s))
        nb = E.p12(N, tail)
        if nb != b: out[os.path.basename(f)] = nb
    for f in sorted(glob.glob(RS + '/*.13')):
        b = open(f, 'rb').read(); L, tail = E.t13(b, 72); N = b''
        for h, s in L:
            t = T('msg', s.decode('latin1').replace('\n', '{LF}')); s2 = enc(t, M) if t is not None else s; N += h + s2 + b'\0' * (4 - len(s2) % 4)
        nb = b[:72] + N + tail
        if nb != b: out[os.path.basename(f)] = nb
    for f in sorted(glob.glob(RS + '/*.14')):
        b = open(f, 'rb').read(); P = E.brf_lines(b); N = b''
        for p in P:
            if p in (b'\n', b'\r\n'): N += p; continue
            z = len(p) - len(p.rstrip(b'\0')); t = T('brf', p.decode('latin1').replace('\x00', ''))
            N += (enc(t, M) + b'\0' * z) if t is not None else p
        if N != b: out[os.path.basename(f)] = N
    for f in sorted(glob.glob(RS + '/*SHIPDESC_TXT.2')):
        s = open(f, 'rb').read().decode('latin1'); parts = re.split(r'((?:\r\n){2,})', s); N = ''
        for p in parts:
            if re.fullmatch(r'(?:\r\n){2,}', p): N += p; continue
            core = p.strip('\r\n\0\x1a'); a = p[:len(p) - len(p.lstrip('\r\n\0\x1a'))]; z = p[len(p.rstrip('\r\n\0\x1a')):]
            t = T('desc', core.replace('\r\n', '{LF}'))
            N += a + (t.replace('{LF}', '\r\n') if t is not None else core) + z
        nb = kenc.enc(N, M) if N != s else s.encode('latin1')
        if nb != s.encode('latin1'): out[os.path.basename(f)] = nb
    for f in sorted(glob.glob(RS + '/*.6')):
        b = open(f, 'rb').read()
        def rp(m):
            t = T('name', m.group(2).decode('latin1')); return m.group(1) + (enc(t, M) if t is not None else m.group(2)) + m.group(3)
        nb = re.sub(rb'(?m)^(newname[ \t]+)([^\r\n]*?)([ \t]*\r?)$', rp, b)
        if nb != b: out[os.path.basename(f)] = nb
    for f in sorted(glob.glob(RS + '/*.8')):
        nm = os.path.basename(f); out[nm] = build_font.patch(open(f, 'rb').read(), nm.split('_', 1)[1][:-2])
    for n in list(out):
        if n.rsplit('.', 1)[1] in ('14', '6', '2'): b = out[n].rstrip(b'\0'); out[n] = b + b'\0' * (-len(b) % 4)
        assert len(out[n]) % 4 == 0, n
    return out, used
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); O, U = build(); from collections import Counter
    c = Counter(n.rsplit('.', 1)[1] for n in O); print('바뀐 자원', len(O), dict(c))
    for k in ('ui', 'msg', 'brf', 'desc', 'name'):
        tm = kenc.rd(k); print(k, '번역', len(tm), '쓰임', len(U.get(k, ())), '안 쓰인 번역 예', [x for x in tm if x not in U.get(k, ())][:3])
