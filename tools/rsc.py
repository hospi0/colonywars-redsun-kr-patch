# -*- coding: utf-8 -*-
r"""레드 선 GAME.RSC (2026-12-16 해석): u32 위치표 자리 + (이름 표 위치, 개수)×16(종류 0~15) + 이름 표(이름 16B + u32 종류<<24|번호) + 위치표
  python tools/rsc.py list | dump <폴더>"""
import struct, sys, os
def names(b):
    out = []
    for t in range(16):
        o, n = struct.unpack_from('<2I', b, 4 + 8 * t)
        for k in range(n): nm, i = b[o + 20 * k:o + 20 * k + 16].split(b'\0')[0].decode('latin1'), struct.unpack_from('<I', b, o + 20 * k + 16)[0]; out.append((t, nm, i >> 24, i & 0xFFFFFF))
    return out
if __name__ == '__main__':
    b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work', 'disc0', 'GAME.RSC'), 'rb').read(); T = struct.unpack_from('<I', b, 0)[0]
    print(hex(T), [hex(x) for x in struct.unpack_from('<24I', b, T)]); N = names(b); print(len(N), [n for n in N if n[0] != n[2]][:5], max(n[3] for n in N))
    for t in range(16): L = [n for n in N if n[0] == t]; print(t, len(L), [(x[1], x[3]) for x in L[:5]])
EXT = {0: 'T0', 2: 'FILE', 4: 'TMD', 5: 'SPR', 6: 'T6', 8: 'T8', 9: 'T9', 10: 'TPG', 11: 'T11', 12: 'TXT12', 13: 'T13', 14: 'T14', 15: 'T15'}
def entries(b):
    T = struct.unpack_from('<I', b, 0)[0]; n = struct.unpack_from('<I', b, T)[0]; E = [struct.unpack_from('<2I', b, T + 4 + 8 * i) for i in range(n)]
    return [(o, a, (E[i + 1][0] if i + 1 < n else len(b)) - o) for i, (o, a) in enumerate(E)]
def build(b, new):
    """new = {번호: 새 바이트} → 새 묶음(위치 표만 고침, 4바이트 맞춤)"""
    T = struct.unpack_from('<I', b, 0)[0]; E = entries(b); out = bytearray(b[:E[0][0]])
    for i, (o, a, s) in enumerate(E):
        struct.pack_into('<I', out, T + 4 + 8 * i, len(out)); d = new.get(i, b[o:o + s]); out += d + b'\0' * (-len(d) % 4)
    return bytes(out)
def bundle(d):
    """종류 0 덩어리: u32 n + 번호×n + 조각×n(4글자 꼬리표 + u32 크기 + 자료) → [(번호, 꼬리표, 자료)]"""
    n = struct.unpack_from('<I', d, 0)[0]; ids = struct.unpack_from('<%dI' % n, d, 4); p = 4 + 4 * n; out = []
    for x in ids: tag, s = d[p:p + 4], struct.unpack_from('<I', d, p + 4)[0]; out.append((x, tag, d[p + 8:p + 8 + s])); p += 8 + s
    return out, d[p:]
def pack(L, tail=b''):
    return struct.pack('<I', len(L)) + b''.join(struct.pack('<I', x) for x, _, _ in L) + b''.join(t + struct.pack('<I', len(d)) + d for _, t, d in L) + tail
