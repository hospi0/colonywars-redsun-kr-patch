# -*- coding: utf-8 -*-
r"""글꼴 자료(.8) 에 번호 224(한글 앞 바이트: 폭 0)·225(한글 뒤 바이트: 한글 칸) 기록을 덧붙임 (2026-12-16 밤)
  .8 = u32 개수 + 12B(u32 그림 id, u, v, w, h, 간격, y, 0, 0) — 96자 글꼴은 224까지 폭 0 기록으로 채움
  225 의 그림 id 는 0번 기록 것(변환 0x80032940 이 찾을 수 있게). tpage·clut·u·v 는 훅이 글자마다 바꿔 넣음
  225 의 h = 비행 캐시 «변형» 표시(11 = 12px 회색 · 12 = 12px 금색(제목) · 7 = 8px 흰색(COLG) · 8 = 8px 단색(ICKL·WTEX)) — 남는 줄은 빈 줄. 메뉴는 안 씀
  y = 대문자(0번 'A') 윗줄 + (대문자 높이 − 한글 높이 + 1)//2"""
import struct
VAR = {'FMOD14': 0, 'FMOD16': 0, 'GMOD14': 0, 'GMOD16': 0, 'TITLEB': 1, 'PAUSEB': 1, 'COLG': 2, 'WTEX': 3, 'ICKL': 3}
DIM = {0: (12, 12), 1: (11, 12), 2: (8, 8), 3: (7, 8)}                       # (w, h) — 12px = 갈무리11 칸 11×11 + 1 · 8px = 갈무리7 칸 7×7 + 1
GH = {0: 11, 1: 11, 2: 7, 3: 7}                                               # 실제 글자 줄 수(칸 맨 아래 1줄은 빈 줄)
VARK = {(12, 12): 0, (11, 12): 1, (8, 8): 2, (7, 8): 3}                       # ★변형 = (w, h) — h 는 빈 줄까지(GAME 사각 다각형이 v+h−1 까지만 그려 마지막 줄이 빠짐, 12-16 일시정지 «아랫줄 잘림») · 폭 1 줄인 변형은 간격 +1 · u·v 바이트는 글꼴 변환(0x80032940)이 그림 위치를 더해 못 씀
GAP = {'FMOD16': 1, 'GMOD16': 1}
INK = {0: 0xF39C, 1: 0xB120, 2: 0xFFFF, 3: 0xE6F6}                           # 변형별 잉크 색 = 원래 글꼴 팔레트의 가장 밝은 색(인게임 스테이트 VRAM 0x69A3·0x69E3·0x6A24·0x6A23)
def recs(d): n = struct.unpack_from('<I', d)[0]; return [d[4 + 12 * i:16 + 12 * i] for i in range(n)]
def ko(name, y, h):
    v = VAR[name]; w, hk = DIM[v]; return v, w, hk, GAP.get(name, 0) + (w in (11, 7)), max(0, y + (h - GH[v] + 1) // 2)
def patch(d, name):
    R = recs(d); assert len(R) in (96, 224), len(R); r0 = R[0]; i0 = r0[:4]; _, u, v_, w, h, g, y = struct.unpack_from('<I6B', r0)
    blank = i0 + bytes(8); R += [blank] * (224 - len(R)); var, wk, hk, gk, yk = ko(name, y, h)
    R += [blank, i0 + bytes([0, 0, wk, hk, gk, yk, 0, 0])]
    return struct.pack('<I', len(R)) + b''.join(R)
