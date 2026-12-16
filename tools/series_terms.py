# -*- coding: utf-8 -*-
r"""시리즈 용어 대조 (2026-12-16): 1편·벤전스·레드 선 번역표에서 같은 영어가 어떻게 옮겨졌는지 나란히 보기
  python tools/series_terms.py same        → 원문이 같은데(대소문자·부호 무시) 번역이 다른 줄
  python tools/series_terms.py 낱말 …      → 그 낱말이 든 번역 예(작품별 최대 6개)"""
import sys, os, re, glob
sys.stdout.reconfigure(encoding='utf-8'); P = 'C:/claude/project/'
def load(d):
    D = {}
    for f in sorted(glob.glob(P + d + '/data/tr/*.tsv')):
        for l in open(f, encoding='utf-8'):
            c = l.rstrip('\n').split('\t')
            if l[0] == '#' or len(c) < 2: continue
            en = [x for x in c if re.search('[A-Za-z]{2}', x) and not re.search('[가-힣]', x)]; ko = [x for x in c if re.search('[가-힣]', x)]
            if en and ko: D.setdefault(max(en, key=len), (ko[-1], os.path.basename(f)))
    return D
S = {'1편': load('colonywars-kr-patch'), '2편': load('colonywars-vengeance-kr-patch'), '3편': load('colonywars-redsun-kr-patch')}
if __name__ == '__main__':
    print({k: len(v) for k, v in S.items()})
    if sys.argv[1] == 'same':
        N = lambda s: re.sub(r'[^a-z0-9%]', '', s.lower()); Q = lambda s: re.sub(r'[\s.,!?:\-~…]', '', s); G = {}
        for k, D in S.items():
            for en, (ko, f) in D.items(): G.setdefault(N(en), {}).setdefault(k, (en, ko))
        n = 0
        for g, v in sorted(G.items()):
            if '3편' in v and len(v) > 1:
                n += 1
                if len({Q(x[1]) for x in v.values()}) > 1: print(v['3편'][0][:60], '|', ' | '.join(f'{k} {x[1][:60]}' for k, x in v.items()))
        print('같은 원문', n)
    else:
        for w in sys.argv[1:]:
            print('##', w)
            for k, D in S.items():
                H = [(e, v[0]) for e, v in D.items() if re.search(r'\b' + w, e, re.I)]; H.sort(key=lambda x: len(x[0]))
                for e, ko in H[:6]: print('  ', k, e[:80], '→', ko[:80])
