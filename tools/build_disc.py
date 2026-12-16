# -*- coding: utf-8 -*-
r"""레드 선 디스크 빌드 (2026-12-16 밤, 벤전스 build_disc 를 고쳐 씀) — 원본 트랙(읽기만) → work/build/<이름>.bin
  GAME.RSC = 원본 + 글(build_text) + FRONT_OVL·GAME_OVL(build_code) — 종류 0 덩어리 속 사본도 같은 바이트면 바꿈
  배치: GAME.RSC 는 제자리(바로 뒤 실행 파일 자리까지 늘림), 실행 파일(상주 영역 때문에 커짐)은 데이터 끝으로 옮김. 게임은 \GAME.RSC;1 이름으로 찾음
  python tools/build_disc.py          → 미리보기(메모리 안 조립·검산만)
  python tools/build_disc.py --write  → work/build/ 에 이미지(★하스피 허락 받고)"""
import os, sys, struct, hashlib, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import cdecc, disc, rsc, build_text, build_code
SEC = 2352; RS = os.path.join(R, 'work', 'rsc')
def make():
    orig = open(os.path.join(R, 'work', 'disc0', 'GAME.RSC'), 'rb').read(); assert rsc.build(orig, {}) == orig, '무변경 재조립 ≠ 원본'
    byname, _ = build_text.build(); f, g, exe, t, tf = build_code.build(); pad = lambda b: b + b'\0' * (-len(b) % 4)
    byname['0413_FRONT_OVL.2'] = pad(f); byname['0421_GAME_OVL.2'] = pad(g)
    E = rsc.entries(orig); new = {}; swap = {}
    for n, b in byname.items():
        i = int(n.split('_', 1)[0]); o, a, s = E[i]; old = orig[o:o + s]; assert open(os.path.join(RS, n), 'rb').read() == old, n
        new[i] = b; swap.setdefault(old, b); assert swap[old] == b, ('같은 원본에 다른 새 바이트', n)
    nb = 0
    for t_, nm, k, i in rsc.names(orig):
        if t_ != 0: continue
        o, a, s = E[i]; L, tail = rsc.bundle(orig[o:o + s]); L2 = [(x, tg, swap.get(d, d)) for x, tg, d in L]
        if L2 != L: new[i] = rsc.pack(L2, tail); nb += sum(1 for p, q in zip(L, L2) if p[2] != q[2])
    out = rsc.build(orig, new)
    for i, (o, a, s) in enumerate(rsc.entries(out)): assert out[o:o + s] == pad(new.get(i, orig[E[i][0]:E[i][0] + E[i][2]])), ('검산 실패', i)
    return orig, out, exe, len(byname), nb
def write_image(src, dst, files, new, order):
    """new = {이름: 바이트}. order = 끝으로 옮길 파일. 나머지는 제자리(늘면 다음 파일 시작 전까지)"""
    img = bytearray(open(src, 'rb').read()); nsec = len(img) // SEC
    last_end = max(l + (s + 2047) // 2048 for n, (l, s) in files.items()); post = img[last_end * SEC:]; img = img[:last_end * SEC]; cur = last_end; place = {}
    def put(l, b):
        for k in range(0, len(b), 2048):
            p = (l + k // 2048) * SEC; sec = bytearray(img[p:p + SEC]); ch = b[k:k + 2048]; sec[24:24 + 2048] = ch + b'\0' * (2048 - len(ch)); cdecc.fix_any(sec, l + k // 2048); img[p:p + SEC] = sec
    for n, b in new.items():
        if n in order: continue
        l, s = files[n]; place[n] = l; put(l, b)
    for n in order:
        b = new[n]; place[n] = cur; ns = (len(b) + 2047) // 2048
        for k in range(ns):
            sec = bytearray(SEC); sec[1:11] = b'\xff' * 10; sub = bytes([0, 0, 0x89 if k == ns - 1 else 0x08, 0]); sec[16:20] = sub; sec[20:24] = sub
            ch = b[k * 2048:k * 2048 + 2048]; sec[24:24 + len(ch)] = ch; cdecc.set_header(sec, cur + k); cdecc.fix_sector(sec); img += sec
        cur += ns
    grow = cur - last_end
    for k in range(len(post) // SEC): sec = bytearray(post[k * SEC:(k + 1) * SEC]); cdecc.fix_any(sec, cur + k); img += sec
    def fix_rec(name, lba, size):
        pvd = 16 * SEC + 24; dl = struct.unpack_from('<I', img, pvd + 158)[0]; dsz = struct.unpack_from('<I', img, pvd + 166)[0]; part = name.strip('/')
        for sn in range((dsz + 2047) // 2048):
            base = (dl + sn) * SEC + 24; j = 0
            while j < 2048:
                L = img[base + j]
                if L == 0: break
                if bytes(img[base + j + 33:base + j + 33 + img[base + j + 32]]).decode('latin1').split(';')[0] == part:
                    p = base + j; struct.pack_into('<I', img, p + 2, lba); struct.pack_into('>I', img, p + 6, lba); struct.pack_into('<I', img, p + 10, size); struct.pack_into('>I', img, p + 14, size)
                    sec = bytearray(img[(dl + sn) * SEC:(dl + sn + 1) * SEC]); cdecc.fix_any(sec); img[(dl + sn) * SEC:(dl + sn + 1) * SEC] = sec; return
                j += L
        raise SystemExit('디렉터리에 없음 ' + name)
    for n, b in new.items(): fix_rec(n, place[n], len(b))
    if grow:
        p = 16 * SEC + 24; v = struct.unpack_from('<I', img, p + 80)[0] + grow; struct.pack_into('<I', img, p + 80, v); struct.pack_into('>I', img, p + 84, v)
        sec = bytearray(img[16 * SEC:17 * SEC]); cdecc.fix_any(sec); img[16 * SEC:17 * SEC] = sec
    open(dst, 'wb').write(img); print('옮김', {n: place[n] for n in order}, '늘어난 섹터', grow)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); WRITE = '--write' in sys.argv
    src = disc.bin_path(0); files = {nm: (l, s) for nm, l, s in disc.files(src)}; orig, new_rsc, exe, nres, nb = make(); assert disc.read('/GAME.RSC', src) == orig
    l, s = files['/GAME.RSC']; nx = files['/SLUS_008.66'][0]; assert nx == l + (s + 2047) // 2048; room = files['/BLANK.BIN'][0] - l
    print('GAME.RSC', s, '→', len(new_rsc), '(+%d)' % (len(new_rsc) - s), '섹터', (len(new_rsc) + 2047) // 2048, '/ 자리', room, '· 실행 파일', files['/SLUS_008.66'][1], '→', len(exe), '· 바뀐 자원', nres, '덩어리 속 조각', nb)
    assert (len(new_rsc) + 2047) // 2048 <= room, 'GAME.RSC 가 실행 파일 자리까지 넘침'
    if WRITE:
        fin = os.path.join(R, 'work', 'build', disc.NAMES[0] + '.bin'); dst = fin + '.part'
        if os.path.exists(fin): os.remove(fin)
        NEW = {'/GAME.RSC': new_rsc, '/SLUS_008.66': exe}; write_image(src, dst, files, NEW, ['/SLUS_008.66'])
        for nm, b in NEW.items(): assert disc.read(nm, dst) == b, nm
        import mv_sub                                                                # 자막 구운 동영상 → 원래 자리(같은 섹터 수)
        want = sorted(x.split('/')[1] for x in mv_sub.load()); mv = mv_sub.put_movies(dst, 0, files); assert sorted(x[0] for x in mv) == want, set(want) ^ {x[0] for x in mv}
        f = open(dst, 'rb')
        for nm, l, cnt in mv:
            kr = open(os.path.join(mv_sub.OUT, 'disc0', nm + '.str'), 'rb').read(); f.seek(l * SEC); raw = f.read(cnt * SEC); k = len(kr) // SEC
            assert all(raw[i * SEC + 16:i * SEC + 2072] == kr[i * SEC + 16:i * SEC + 2072] for i in range(k - 1)) and raw[-SEC + 18] & 0x80, nm
        f.close(); print('동영상 자막', len(mv), '편')
        for nm, l, s in disc.files(src):
            if nm in NEW or s > 40 << 20 or nm.endswith('.STX'): continue
            a = disc.sec(open(src, 'rb'), l, min(2000, (s + 2047) // 2048)); l2 = {x: y for x, y, _ in disc.files(dst)}[nm]; assert disc.sec(open(dst, 'rb'), l2, min(2000, (s + 2047) // 2048)) == a, nm
        import gc; gc.collect(); os.replace(dst, fin); print('→', fin, os.path.getsize(fin), 'md5', hashlib.md5(open(fin, 'rb').read()).hexdigest())
