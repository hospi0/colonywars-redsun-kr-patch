# -*- coding: utf-8 -*-
r"""코드 묶음 빌드 (2026-12-16 밤): 메뉴(build_front) + 비행(build_game) → work/build/{FRONT_OVL.2, GAME_OVL.2, SLUS_008.66}
  실행 파일 = 머리 + 상주 0x80010000(0x8000) + 원래 본문(비행 패치) — 0x8008D278~ 의 FRONT 사본은 새 FRONT 로 바꾸고 꼬리까지 늘림"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import hook, build_front as BFR, build_game as BG
def build():
    front, tf, n0 = BFR.build(); t, exe, game = BG.build(tf.V['MAGIC'])
    o = 0x800 + hook.OVL_BASE - hook.EXE_BASE; orig = open(BFR.SRC, 'rb').read(); assert exe[o + 1:o + len(orig)] == orig[1:]
    body = exe[0x800:o] + exe[o:o + 1] + front[1:]; body += b'\0' * (-len(body) % 0x800)
    res = bytes(t.b) + b'\0' * (BG.RSIZE - len(t.b)); hdr = bytearray(exe[:0x800]); struct.pack_into('<2I', hdr, 0x18, BG.RBASE, len(res) + len(body))
    return front, game, bytes(hdr) + res + body, t, tf
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); f, g, x, t, tf = build(); B = os.path.join(R, 'work', 'build'); os.makedirs(B, exist_ok=True)
    for n, d in (('FRONT_OVL.2', f), ('GAME_OVL.2', g), ('SLUS_008.66', x), ('RES.bin', bytes(t.b))): open(os.path.join(B, n), 'wb').write(d)
    print('FRONT', len(f), 'GAME', len(g), '실행 파일', len(x), '상주', len(t.b))
