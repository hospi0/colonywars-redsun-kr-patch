# -*- coding: utf-8 -*-
r"""레드 선 글자 그림 (2026-12-16 밤) — 시리즈 확정 글꼴(1편·벤전스): 메뉴 갈무리11(12) · 무전 갈무리9(10) 가로 1px 굵게 · HUD 갈무리7(8), 안티 없음
  메뉴 «고정 글자판»: VRAM x 0~511·y 480~507 = 14줄 띠 2개 × tpage 8장 × 칸 21개(12 폭) = 336칸, 비트 겹 4개 → 1,344자
  팔레트 4벌 = y 508, x 0·16·32·48 (겹 k 의 팔레트는 비트 k 가 켜진 색만 잉크)
  글자 번호 n(kenc) → 겹 n//420, 칸 n%420 → 띠 c//210, tpage (c%210)//21, 열 c%21"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools')); import kenc
FD = r'C:\claude\utils\font\Galmuri-v2.40.3' + '\\'
SETS = {'radio': (FD + 'Galmuri9.ttf', 10, True, 11), 'hud': (FD + 'Galmuri7.ttf', 8, False, 8), 'menu': (FD + 'Galmuri11.ttf', 12, False, 12)}
SX, SY, STRIP, CW, NCOL, NTP, CLUT_Y = 0, 480, 14, 12, 21, 8, 508          # ★NTP 10→8(x 0~511): 적재 화면은 x 512~639·y 480~ 에 그림을 올림(12-16 셋째 실기 «목적지» 깨짐)
INK = 0xF39C                                        # 원래 메뉴 글꼴 팔레트(0x3C3C) 의 가장 밝은 색 — 문장 색으로 곱해짐
def draw(c, kind):
    path, size, bold, adv = SETS[kind]; F = ImageFont.truetype(path, size); im = Image.new('1', (32, 32)); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((4, 4), c, 1, font=F)
    a = np.array(im); g = a.copy()
    if bold: g[:, 1:-1] |= a[:, :-2] & ~a[:, 2:]
    return g
def menu_glyphs():
    """[n] = 칸 그림(H×12 불리언), H, 위 여백 y0(32칸 안 첫 줄)"""
    M = kenc.load(); L = sorted(M, key=M.get); G = [draw(c, 'menu') for c in L]
    rows = np.nonzero(np.any(G, 0).any(1))[0]; cols = np.nonzero(np.any(G, 0).any(0))[0]; y0, y1 = rows[0], rows[-1]; x0 = 4
    assert cols[-1] - x0 + 1 <= CW, cols[-1]; H = y1 - y0 + 1; assert H <= STRIP, H
    return [g[y0:y1 + 1, x0:x0 + CW] for g in G], H
# ★배치(12-16 셋째 실기): 적재 화면은 x 512~639·y 480~ 와 x 0~255·y 496~511 에 그림을 올림 → 그 스테이트에서 빈 곳만 씀
#   A 띠 = y 480~493 · x 0~511(tpage 0~7, 168칸) · B 띠 = y 496~509 · x 256~511(tpage 4~7, 84칸) · 팔레트 = y 494 x 0~63 → 252칸 × 겹 4 = 1,008자
NA_, NB_, BY, CY = 8 * NCOL, 4 * NCOL, 496, 494
PER_PLANE = NA_ + NB_
def pos(n):
    """→ (겹, VRAM x(halfword), y, u, v, tpage 번호)"""
    p, c = divmod(n, PER_PLANE); assert p < 4
    if c < NA_: ti, col = divmod(c, NCOL); y = SY
    else: ti, col = divmod(c - NA_, NCOL); ti += 4; y = BY
    return p, ti * 64 + col * 3, y, col * CW, y - 256, ti
def menu_sheet():
    """(A 띠 14×512 halfword, B 띠 14×256, 팔레트 64, H)"""
    G, H = menu_glyphs(); A = np.zeros((STRIP, 8 * 256), np.uint8); B = np.zeros((STRIP, 4 * 256), np.uint8)
    for n, g in enumerate(G):
        p, x, y, u, v, ti = pos(n); buf, x0 = (A, 0) if y == SY else (B, 256); X = (x - x0) * 4; buf[:H, X:X + CW] |= (g.astype(np.uint8) << p)
    hw = lambda px: (px[:, 0::4].astype(np.uint16) | px[:, 1::4].astype(np.uint16) << 4 | px[:, 2::4].astype(np.uint16) << 8 | px[:, 3::4].astype(np.uint16) << 12)
    cl = np.array([[INK if i >> k & 1 else 0 for i in range(16)] for k in range(4)], np.uint16).ravel()
    return hw(A), hw(B), cl, H
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); A, B, cl, H = menu_sheet(); print('메뉴 글자판', A.shape, B.shape, 'H', H, '글자', len(kenc.load()), '/', 4 * PER_PLANE)
def packed(kind):
    """비행 캐시용 글자 그림: 글자마다 W×H 비트를 줄 순서로(아래 비트 = 왼쪽), 바이트 맞춤 → (data, W, H, stride)"""
    M = kenc.load(); L = sorted(M, key=M.get); G = [draw(c, kind) for c in L]
    rows = np.nonzero(np.any(G, 0).any(1))[0]; cols = np.nonzero(np.any(G, 0).any(0))[0]; y0, y1 = rows[0], rows[-1]; W = cols[-1] - 4 + 1; H = y1 - y0 + 1; assert W <= 12 and H <= 12, (kind, W, H)
    st = (W * H + 7) // 8; out = bytearray()
    for g in G: b = g[y0:y1 + 1, 4:4 + W].ravel(); out += sum(1 << i for i, p in enumerate(b) if p).to_bytes(st, 'little')
    return bytes(out), int(W), int(H), st
