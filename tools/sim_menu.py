# -*- coding: utf-8 -*-
r"""메뉴 훅 흉내 (2026-12-16 밤): 메인메뉴 스테이트에 새 FRONT 를 얹고 — 초기화(글자판 올리기) → 문장 객체 넣기·덧붙이기·글꼴 바꾸기·직접 그리기 → GPU 목록을 그려 work/sim_menu.png
  ※ 스테이트에선 FRONT 꼬리 자리에 이미 다른 힙 덩어리가 있어, 글꼴 사본·객체·버퍼·OT 는 모두 0x801E0000 위 빈 램에 따로 만듦"""
import sys, os, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import *; import kenc, build_front as B; from PIL import Image
sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); ui = kenc.rd('ui')
import build_code as BC; _f, _g, _x, _t, T = BC.build(); open(os.path.join(R, 'work', 'build', 'FRONT_OVL.2'), 'wb').write(_f)      # 흉내는 디스크 파일을 읽으므로 항상 새로 씀
s = Sim('메인메뉴', ('work', 'rsc', '0413_FRONT_OVL.2'), ('work', 'build', 'FRONT_OVL.2'))
F0 = font_ram(s, 0x800F4CDC, 'FMOD16'); F1 = font_ram(s, 0x801B6E34, 'FMOD14')
s.call(T.C['INIT']); print('올림', s.log); assert [s.r(B.TABLE + 4 * c) for c in (0x41, 0x80, 0x9F, 0xA0, 0xFF)] == [0, 224, 224, 225, 225]
ctx = s.r(0x80069E5C); OT, PB = 0x801E6000, 0x801C0000; s.w(ctx + 0x78, OT); s.w(ctx + 0x84, PB); s.w(ctx + 0x88, PB + 0x18000); s.w(OT, 0xFFFFFF)
def obj(a, font, x, y, rgb=(0x80, 0x80, 0x80)):
    s.wb(a, bytes(0x40)); s.wb(a, bytes(rgb)); s.w(a + 4, font); s.w(a + 8, a + 0x100); s.w(a + 0x14, 120); s.mu.mem_write(P(a + 0x1C), struct.pack('<hhh', x, y, 0)); return a
STR = 0x801E5000
def put(t): s.wb(STR, kenc.enc(t, M) + b'\0'); return STR
y = 40; objs = []
for i, en in enumerate(['COLONY WARS RED SUN', 'Logon', 'Training Missions', 'Options', 'Restart Game', 'Credits', 'Confirm', 'Go Back', 'Escort Duty', 'Rating:', 'Kills', 'Credits:']):
    ko = ui.get(en, en); o = obj(0x801E0800 + 0x1000 * (i % 10), F0 if i % 2 else F1, 40 if i < 9 else 340, y); s.call(B.INS, o, put(ko + ' / ' + en)); s.call(0x8009CC24, o); y += 22; print(en, '→', ko, '스프라이트', s.r(o + 0xC), '폭', struct.unpack('<h', s.rb(o + 0x22, 2))[0])
# 덧붙이기 + 글꼴 바꾸기
o = obj(0x801EA800, F1, 40, y + 10); 
for c in kenc.enc('한 글자 넣기 ABC', M): s.call(B.APP, o, c, 0x00C0C0)
s.call(0x8009CC24, o); o2 = obj(0x801EB800, F1, 40, y + 34); s.call(B.INS, o2, put('글꼴 바꾸기 Font')); s.call(B.FONTSET, o2, F0); s.call(0x8009CC24, o2)
# 직접 그리기
s.w(B.FONTP, F0); s.w(B.FONTP + 4, 0); s.call(0x8009E3B4, put('직접 그리기 Direct 가나다'), 40, y + 60, 0x40C0C0, 0)
fb = s.render(s.prims(OT), (640, 480)); im = Image.fromarray((fb * 8).astype('u1')).resize((1280, 960), Image.NEAREST); im.save(os.path.join(R, 'work', 'sim_menu.png')); print('저장 work/sim_menu.png')
