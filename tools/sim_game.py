# -*- coding: utf-8 -*-
r"""비행 훅 흉내 (2026-12-16 밤): 인게임 스테이트에 상주 코드·실행 파일 패치·새 GAME 을 얹고, 글꼴 사본(224·225)으로 실행 파일 렌더러·GAME 렌더러를 돌려 work/sim_game.png"""
import sys, os, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import *; import kenc, build_code as BC, build_game as BG; from PIL import Image
sys.stdout.reconfigure(encoding='utf-8'); M = kenc.load(); ui = kenc.rd('ui'); msg = kenc.rd('msg')
f, g, x, t, tf = BC.build(); open(os.path.join(R, 'work', 'build', 'GAME_OVL.2'), 'wb').write(g); open(os.path.join(R, 'work', 'build', 'FRONT_OVL.2'), 'wb').write(f)      # 흉내는 디스크 파일을 읽으므로 항상 새로 씀(12-16 밤 옛 파일로 헛돎)
s = Sim('인게임', ('work', 'rsc', '0421_GAME_OVL.2'), ('work', 'build', 'GAME_OVL.2'))
oe = open(hook.EXE, 'rb').read()[0x800:]; ne = x[0x800 + BG.RSIZE:]
for i in range(0, 0x8D278 - 0x18000, 4):
    if oe[i:i + 4] != ne[i:i + 4]: s.wb(0x80018000 + i, ne[i:i + 4]); print('실행 파일 패치', hex(0x80018000 + i))
s.wb(BG.RBASE, t.b)
s.call(t.C['FT']); assert [struct.unpack('<h', s.rb(BG.TBL16 + 2 * c, 2))[0] for c in (0x41, 0x80, 0xA0, 0xFF)][1:] == [224, 225, 225]
FS = {n: font_ram(s, a, n) for n, a in (('GMOD14', 0x801B3548), ('GMOD16', 0x801657AC), ('PAUSEB', 0x80166738), ('ICKL', 0x80166BC4), ('COLG', 0x80167050))}
ctx = s.r(0x80069E5C); OT, PB = 0x801E6000, 0x801C0000; s.w(ctx + 0x78, OT); s.w(ctx + 0x84, PB); s.w(ctx + 0x88, PB + 0x18000); s.w(OT, 0xFFFFFF)
STR = 0x801E5000
def put(tx): s.wb(STR, kenc.enc(tx, M) + b'\0'); return STR
y = 20
for nm, tx in (('GMOD14', msg['Pirates inbound - give me a hand here'] if 'Pirates inbound - give me a hand here' in msg else '해적 접근 중 - 도와줘'), ('GMOD14', '레이더에 녹색 Radar 123'), ('GMOD16', '임무 완료 - 점프 게이트 열림'), ('PAUSEB', '일시 정지 PAUSE'), ('COLG', '레이저 기절 미사일 LASER'), ('ICKL', '접근 중 X64')):
    s.w(0x8004DEB8, FS[nm]); s.w(0x8004DEBC, 0); s.call(0x8002E80C, put(tx), 20, y); print(nm, tx, '폭', s.call(0x8002E6AC, put(tx))); y += 18
s.w(0x8004DEB8, FS['GMOD14']); s.call(0x800C7D1C, put('GAME 그리기 1 한글'), 20, y); y += 18; s.call(0x800C7FA4, put('GAME 그리기 2 한글'), 20, y); y += 18
print('올림', len(s.log), s.log[:3])
fb = s.render(s.prims(OT), (512, 240)); Image.fromarray((fb * 8).astype('u1')).resize((1024, 480), Image.NEAREST).save(os.path.join(R, 'work', 'sim_game.png')); print('저장 work/sim_game.png')
