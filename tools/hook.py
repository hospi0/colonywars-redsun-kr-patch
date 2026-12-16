# -*- coding: utf-8 -*-
r"""레드 선 훅 공용 도우미 (2026-12-16 밤, 벤전스 tools/hook.py 에서 가져옴): 어셈블·로드 지연 검사·꼬리(Tail)·구간 분기 검사·PsyQ 함수 이름 검사"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
from keystone import Ks, KS_ARCH_MIPS, KS_MODE_MIPS32, KS_MODE_LITTLE_ENDIAN
ks = Ks(KS_ARCH_MIPS, KS_MODE_MIPS32 + KS_MODE_LITTLE_ENDIAN)
OVL_BASE, EXE_BASE = 0x8008D278, 0x80018000
LOADIMAGE, SETDRAWMODE, ADDPRIM = 0x8007FAD0, 0x800803FC, 0x800820A0
EXE = os.path.join(R, 'work', 'disc0', 'SLUS_008.66')
def lib_name(a):
    """PsyQ GPU 함수가 스스로 찍는 이름 문자열 — LoadImage·StoreImage 는 코드 모양이 같다(벤전스 «글이 안 뜬다» 원인)"""
    b = open(EXE, 'rb').read()[0x800:]; W = struct.unpack_from('<12I', b, a - EXE_BASE); u = next(w & 0xFFFF for w in W if w >> 16 == 0x3C04); l = next(w & 0xFFFF for w in W if w >> 16 == 0x2484)
    p = (u << 16) + ((l ^ 0x8000) - 0x8000) - EXE_BASE; return b[p:b.index(b'\0', p)].decode('latin1')
assert lib_name(LOADIMAGE) == 'LoadImage', lib_name(LOADIMAGE)
def asm(src, addr):
    """keystone 기호 jal 은 쓰지 말 것(심슨 교훈) — 여기선 jal 대상은 항상 숫자 주소로 넣는다"""
    enc, _ = ks.asm('.set noreorder\n.set noat\n' + src, addr); check_load_delay(bytes(enc), addr); return bytes(enc)
def j_word(op, tgt): return struct.pack('<I', (op << 26) | ((tgt >> 2) & 0x3FFFFFF))
hi = lambda v: (v + 0x8000) >> 16 & 0xFFFF
lo = lambda v: ((v & 0xFFFF) ^ 0x8000) - 0x8000
def check_load_delay(code, addr):
    """R3000: 읽기 명령 바로 다음 명령이 그 레지스터를 쓰면 옛 값 — 흉내(unicorn)는 못 잡으므로 여기서 막음"""
    W = struct.unpack('<%dI' % (len(code) // 4), code)
    for i in range(len(W) - 1):
        w = W[i]; op = w >> 26
        if op in (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26):
            rt = w >> 16 & 31; v = W[i + 1]; o2 = v >> 26; rs, r2 = v >> 21 & 31, v >> 16 & 31
            use = {rs, r2} if o2 == 0 or o2 in (4, 5) or 0x28 <= o2 <= 0x2E else set() if o2 in (2, 3, 0xF) else {rs}
            if rt and rt in use: raise SystemExit(f'로드 지연 {hex(addr + 4 * i)} {hex(w)} {hex(v)}')
class Tail:
    def __init__(s, base): s.base = base; s.b = bytearray(); s.C = {}; s.V = {}
    def here(s): return s.base + len(s.b)
    def align(s, n=4): s.b.extend(b'\0' * (-s.here() % n))
    def data(s, name, d, al=4): s.align(al); s.V[name] = s.here(); s.b.extend(d); return s.V[name]
    def code(s, name, src): s.align(4); s.C[name] = s.here(); s.b.extend(asm(src, s.here())); return s.C[name]
def no_branch_into(code, base, regions):
    """덮어쓴 구간(시작, 끝) 안으로 들어오는 분기가 없고, 구간 시작이 지연 슬롯이 아닌지"""
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN); md.skipdata = True
    for ins in md.disasm(code, base):
        if ins.mnemonic.startswith('b') or ins.mnemonic in ('j', 'jal'):
            try: x = int(ins.op_str.split(',')[-1].strip(), 16)
            except ValueError: continue
            for a, z in regions:
                if a < x < z and not a <= ins.address < z: raise SystemExit(f'구간 안으로 들어오는 분기 {hex(ins.address)} → {hex(x)}')
    for a, z in regions:
        w = struct.unpack_from('<I', code, a - 4 - base)[0]; op = w >> 26
        if op in (1, 2, 3, 4, 5, 6, 7) or (op == 0 and (w & 0x3F) in (8, 9)): raise SystemExit(f'{hex(a)} 구간 시작이 지연 슬롯')
