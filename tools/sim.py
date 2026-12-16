# -*- coding: utf-8 -*-
r"""레드 선 훅 흉내 (2026-12-16 밤, 벤전스 tools/sim.py 를 고쳐 씀): 스테이트 램에 원래/새 오버레이를 얹어 함수를 돌리고 GPU 목록을 그려 봄
  새 코드는 «램이 원본과 같은 워드»에만 덮어 실행 중 바뀐 변수는 살림"""
import os, sys, struct
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
from unicorn import *; from unicorn.mips_const import *
import hook
P = lambda a: a & 0x1FFFFF; END = 0x80000F00
rd = lambda *p: open(os.path.join(R, *p), 'rb').read()
class Sim:
    def __init__(s, state, orig=None, new=None, base=hook.OVL_BASE):
        s.ram = bytearray(rd('work', 'state', state, 'ram.bin')); s.vram = np.frombuffer(rd('work', 'state', state, 'vram.bin'), '<u2').reshape(512, 1024).copy()
        if new:
            o = rd(*orig); n = rd(*new); b = P(base)
            for i in range(0, len(o), 4):
                if s.ram[b + i:b + i + 4] == o[i:i + 4] or o[i:i + 4] != n[i:i + 4]: s.ram[b + i:b + i + 4] = n[i:i + 4]
            s.ram[b + len(o):b + len(n)] = n[len(o):]
        s.log = []; s.boot()
    def boot(s):
        mu = s.mu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN); mu.mem_map(0, 0x200000); mu.mem_write(0, bytes(s.ram)); mu.mem_map(0x1F800000, 0x1000); s.skip = set()
        def h(uc, a, sz, _):
            a |= 0x80000000
            if a == END: uc.emu_stop(); return
            if a == hook.LOADIMAGE:
                x, y, w, hh = struct.unpack('<4h', uc.mem_read(P(uc.reg_read(UC_MIPS_REG_A0)), 8)); s.log.append((x, y, w, hh)); s.vram[y:y + hh, x:x + w] = np.frombuffer(bytes(uc.mem_read(P(uc.reg_read(UC_MIPS_REG_A1)), w * hh * 2)), '<u2').reshape(hh, w)
            if a & 0x1FFFFF == 0xA0:                                          # BIOS A 문자열 함수(벤전스 sim 에서)
                g = uc.reg_read; f = g(UC_MIPS_REG_T1); a0, a1, a2 = g(UC_MIPS_REG_A0), g(UC_MIPS_REG_A1), g(UC_MIPS_REG_A2)
                cs = lambda q: bytes(uc.mem_read(P(q), 600)).split(b'\0')[0]; v = a0
                if f == 0x1B: v = len(cs(a0))
                elif f == 0x19: uc.mem_write(P(a0), cs(a1) + b'\0')
                elif f == 0x15: uc.mem_write(P(a0) + len(cs(a0)), cs(a1) + b'\0')
                elif f == 0x1A: d_ = bytes(uc.mem_read(P(a1), a2)); z_ = d_.find(b'\0'); d_ = d_ if z_ < 0 else d_[:z_] + b'\0' * (a2 - z_); uc.mem_write(P(a0), d_)
                elif f == 0x2A: uc.mem_write(P(a0), bytes(uc.mem_read(P(a1), a2)))
                elif f in (0x1E, 0x1C): i = cs(a0).find(bytes([a1 & 255])); v = a0 + i if i >= 0 else 0
                elif f == 0x17: v = 0 if cs(a0) == cs(a1) else 1
                elif f == 0x18: v = 0 if cs(a0)[:a2] == cs(a1)[:a2] else 1
                elif f == 0x24: i = cs(a0).find(cs(a1)); v = a0 + i if i >= 0 else 0
                else: raise SystemExit('BIOS A %x' % f)
                uc.reg_write(UC_MIPS_REG_V0, v & 0xFFFFFFFF); uc.reg_write(UC_MIPS_REG_PC, g(UC_MIPS_REG_RA)); return
            if a & 0x1FFFFF in (0xB0, 0xC0): raise SystemExit('BIOS 호출 %x' % uc.reg_read(UC_MIPS_REG_T1))
            if a == hook.LOADIMAGE or a in s.skip: uc.reg_write(UC_MIPS_REG_PC, uc.reg_read(UC_MIPS_REG_RA))
        mu.hook_add(UC_HOOK_CODE, h)
    def w(s, a, v): s.mu.mem_write(P(a), struct.pack('<I', v & 0xFFFFFFFF))
    def r(s, a): return struct.unpack('<I', s.mu.mem_read(P(a), 4))[0]
    def wb(s, a, b): s.mu.mem_write(P(a), bytes(b))
    def rb(s, a, n): return bytes(s.mu.mem_read(P(a), n))
    def call(s, fn, *a, sp=0x801F0000, n=3000000):
        for i, v in enumerate(a[4:]): s.w(sp + 0x10 + 4 * i, v)
        regs = [UC_MIPS_REG_S0 + i for i in range(8)] + [UC_MIPS_REG_FP]; [s.mu.reg_write(q, 0x7770000 + i) for i, q in enumerate(regs)]
        for q, v in zip((UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3), a): s.mu.reg_write(q, v & 0xFFFFFFFF)
        s.mu.reg_write(UC_MIPS_REG_SP, sp); s.mu.reg_write(UC_MIPS_REG_RA, END); s.mu.emu_start(fn, END, count=n)
        assert s.mu.reg_read(UC_MIPS_REG_PC) & 0x1FFFFFFF == END & 0x1FFFFFFF, '끝까지 못 돎 ' + hex(s.mu.reg_read(UC_MIPS_REG_PC))
        assert s.mu.reg_read(UC_MIPS_REG_SP) == sp and [s.mu.reg_read(q) for q in regs] == [0x7770000 + i for i in range(len(regs))], '레지스터 보존'
        return s.mu.reg_read(UC_MIPS_REG_V0)
    def prims(s, start):
        m = bytes(s.mu.mem_read(0, 0x200000)); w = lambda a: struct.unpack_from('<I', m, a)[0]; a = P(start); out = []
        while a != 0xFFFFFF and len(out) < 20000:
            t = w(a & 0x1FFFFF); n = t >> 24
            if n: out.append([w((a & 0x1FFFFF) + 4 + 4 * i) for i in range(n)])
            a = t & 0xFFFFFF
        return out
    def render(s, pr, size, tp=0, fb=None):
        W, H = size; fb = np.zeros((H, W, 3), int) if fb is None else fb; v = s.vram; c5 = lambda c: np.array([c & 31, c >> 5 & 31, c >> 10 & 31])
        sx = lambda x: (x & 0x7FF) - ((x & 0x400) << 1)
        for q in pr:
            i = 0
            while i < len(q):
                op = q[i] >> 24
                if op == 0xE1: tp = q[i] & 0x1FF; i += 1
                elif op in (0x64, 0x65, 0x66, 0x67, 0x2C, 0x2D, 0x2E, 0x2F) and (op < 0x60 and i + 9 <= len(q) or op >= 0x60 and i + 4 <= len(q)):
                    if op >= 0x60: x, y, u, vv, cl, w, h, t_ = sx(q[i + 1]), sx(q[i + 1] >> 16), q[i + 2] & 255, q[i + 2] >> 8 & 255, q[i + 2] >> 16, q[i + 3] & 0xFFFF, q[i + 3] >> 16, tp; i0 = i; i += 4
                    else:
                        xs = [sx(q[i + k]) for k in (1, 3, 5, 7)]; ys = [sx(q[i + k] >> 16) for k in (1, 3, 5, 7)]; x, y = min(xs), min(ys); w, h = max(xs) - x, max(ys) - y; u, vv, cl, t_ = q[i + 2] & 255, q[i + 2] >> 8 & 255, q[i + 2] >> 16, q[i + 4] >> 16; i0 = i; i += 9
                    if t_ >> 7 & 3 or w > 256 or h > 256: continue
                    tint = np.array([q[i0] & 255, q[i0] >> 8 & 255, q[i0] >> 16 & 255])
                    for r in range(h):
                        for k in range(w):
                            X, Y = x + k, y + r
                            if 0 <= X < W and 0 <= Y < H:
                                t = int(v[(t_ >> 4 & 1) * 256 + (vv + r & 255), ((t_ & 15) * 64 + (u + k) // 4) & 1023]) >> 4 * ((u + k) & 3) & 15; c = int(v[cl >> 6 & 511, (cl & 63) * 16 + t])
                                if c: fb[Y, X] = np.clip(c5(c) * (tint if not op & 1 else 128) // 128, 0, 31)
                else: i += 1
        return fb
def font_ram(s, fp, name):
    """램 글꼴(10B 기록)에 224·225 를 덧붙인 사본을 빈 램에 만들고 주소를 돌려줌 (흉내 전용 — 실제는 .8 파일을 고쳐 0x80032940 이 만듦)"""
    import build_font as F
    n = s.r(fp); R_ = [s.rb(fp + 4 + 10 * i, 10) for i in range(n)]; r0 = R_[0]; tp, cl, u, v, w, h, g, y = struct.unpack('<2H6B', r0)
    var, wk, hk, gk, yk = F.ko(name, y, h); R_ += [r0[:4] + bytes(6)] * (224 - n); R_ += [r0[:4] + bytes(6), r0[:4] + bytes([u, v, wk, hk, gk, yk])]
    s.fbuf = getattr(s, 'fbuf', 0x801D8000); a = s.fbuf; s.wb(a, struct.pack('<I', len(R_)) + b''.join(R_)); s.fbuf += 4 + 10 * len(R_) + 4 & ~3; return a
