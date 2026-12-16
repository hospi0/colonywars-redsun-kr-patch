# -*- coding: utf-8 -*-
r"""번호|한글 → data/tr/<종류>.tsv (2026-12-16). 번호 = data/src/<종류>.tsv 줄 순서(0부터). 토큰(%s %i %d %r %A… | ~) 수 검사
  python tools/tr_put.py ui work/trin/ui.txt …   ·  python tools/tr_put.py left msg  → 남은 원문"""
import sys, os, re
sys.stdout.reconfigure(encoding='utf-8'); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def src(k): return [l.rstrip('\n').split('\t')[0] for l in open(os.path.join(R, 'data', 'src', k + '.tsv'), encoding='utf-8')][1:]
def rd(k):
    f = os.path.join(R, 'data', 'tr', k + '.tsv'); D = {}
    if os.path.exists(f):
        for l in open(f, encoding='utf-8'):
            if l[0] != '#' and '\t' in l: a, b = l.rstrip('\n').split('\t', 1); D[a] = b
    return D
if __name__ == '__main__':
    if sys.argv[1] == 'left': k = sys.argv[2]; D = rd(k); [print(f'{i}|{s}') for i, s in enumerate(src(k)) if s not in D]; sys.exit()
    k = sys.argv[1]; S = src(k); D = rd(k); bad = 0
    for f in sys.argv[2:]:
        for l in open(f, encoding='utf-8'):
            if '|' not in l: continue
            i, ko = l.rstrip('\n').split('|', 1); en = S[int(i)]
            for t in (r'%[a-zA-Z]', r'\|', '~', r'[\[\]]') if k != 'ui' else (r'%[a-zA-Z]', r'\|', '~'):
                if len(re.findall(t, en)) != len(re.findall(t, ko)): print('토큰', i, t, en[:70], '→', ko[:70]); bad += 1
            x = [c for c in ko if not ('가' <= c <= '힣' or ' ' <= c <= '~' or c == '\t')]
            if x: print('글자', i, x); bad += 1
            D[en] = ko
    if bad: raise SystemExit('고칠 것 %d' % bad)
    open(os.path.join(R, 'data', 'tr', k + '.tsv'), 'w', encoding='utf-8', newline='\n').write('# 원문\t한글\n' + ''.join(f'{s}\t{D[s]}\n' for s in S if s in D)); print(k, len(D), '/', len(S))
