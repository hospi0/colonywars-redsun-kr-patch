# -*- coding: utf-8 -*-
"""무전 음성 받아쓰기 ↔ 무전·화면 글 대조 (레드 선 2026-12-16, 벤전스 vo_match 옮김) → work/voice/no_text.txt (화면 글이 없는 음성 후보)"""
import json, re, os, sys, difflib; sys.stdout.reconfigure(encoding='utf-8'); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open(R + '/work/voice/asr.json', encoding='utf-8')); N = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower().replace('-', ' ')).split()
T = [l.split('\t')[0] for l in open(R + '/data/src/msg.tsv', encoding='utf-8') if l[0] != '#'] + [l.split('\t')[0] for l in open(R + '/data/src/ui.tsv', encoding='utf-8') if l[0] != '#']
W = [(t, N(t)) for t in T]; out = []; hit = {}
for k in sorted(A, key=int):
    s = ' '.join(x[2] for x in A[k]['seg']); w = N(s); best = (0, '')
    if not w: out.append((k, A[k]['dur'], 0, '', '')); continue
    for t, v in W:
        c = sum(b.size for b in difflib.SequenceMatcher(None, w, v, autojunk=False).get_matching_blocks()) / max(1, len(w)); best = max(best, (c, t))
    if best[0] >= .6: hit[k] = best[1]
    else: out.append((k, A[k]['dur'], round(best[0], 2), s, best[1][:60]))
print('음성', len(A), '글 있음', len(hit), '글 없음 후보', len(out))
open(R + '/work/voice/no_text.txt', 'w', encoding='utf-8').write('\n'.join('\t'.join(map(str, o)) for o in out))
for o in out: print(o)
