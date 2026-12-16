# -*- coding: utf-8 -*-
r"""무전 음성 GAMEXA.PAK → 클립 wav (2026-12-16, 벤전스 vo_dump 옮김)
  목차 GAME.RSC 의 GAMEXA_INF(0422): 'STDT' + u32 수(508) + 24B(시작 섹터, 마지막 섹터, ?, 채널, 섹터 수 n, 길이 1/300초)
  교차 간격 = (마지막−시작)/(n−1): 32 = 모노 18.9k 음성(502개) · 16 = 스테레오 음악(6개, 건너뜀)
  python tools/vo_dump.py → work/voice/NNN.wav + work/voice/list.tsv"""
import os, sys, struct, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); sys.path.insert(0, HERE)
import disc
FF = r'C:\claude\utils\ps1\ffmpeg.exe'
def main():
    p = disc.bin_path(0); F = {n: (l, s) for n, l, s in disc.files(p)}; f = open(p, 'rb'); l, s = F['/GAMEXA.PAK']
    b = open(os.path.join(R, 'work', 'rsc', '0422_GAMEXA_INF.2'), 'rb').read(); n_ = struct.unpack_from('<I', b, 4)[0]
    od = os.path.join(R, 'work', 'voice'); os.makedirs(od, exist_ok=True); rows = []; q = os.path.join(tempfile.mkdtemp(), 'c.str')
    for i in range(n_):
        st, en, x, ch, n, t = struct.unpack_from('<6I', b, 8 + 24 * i); step = (en - st) // (n - 1) if n > 1 else 0
        rows.append((i, st, step, ch, n, round(t / 300, 2)))
        if step == 16: continue
        secs = []
        for k in range(n): f.seek((l + st + k * step) * 2352); secs.append(f.read(2352))
        assert {x_[17] for x_ in secs} == {ch}, (i, {x_[17] for x_ in secs}, ch)
        open(q, 'wb').write(b''.join(x_[:17] + b'\0' + x_[18:21] + b'\0' + x_[22:] for x_ in secs))
        subprocess.run([FF, '-v', 'error', '-y', '-f', 'psxstr', '-i', q, os.path.join(od, f'{i:03d}.wav')], check=True)
    open(os.path.join(od, 'list.tsv'), 'w').write('# 번호\t시작\t간격\t채널\t섹터\t초\n' + '\n'.join('\t'.join(map(str, r)) for r in rows)); print('클립', len(rows), '음성', sum(r[2] != 16 for r in rows))
if __name__ == '__main__': main()
