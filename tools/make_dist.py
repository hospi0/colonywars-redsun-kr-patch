# -*- coding: utf-8 -*-
r"""콜로니 워즈: 레드 선(USA) 배포 묶음 (2026-12-16, 벤전스 tools/make_dist.py 를 옮김 — 트랙 1개)
  dist/<NAME>/ : bin xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949) → zip
  검증: 원본 bin → xdelta 적용 → md5 = 빌드 = F: 설치본. readme «패치md5» = 결과 bin md5(xdelta 파일 md5 아님 — 기계 확인)
  python tools/make_dist.py v<버전>   · 버전은 하스피에게 물어서 정함 · readme 본문 = tools/dist_readme.txt
"""
import hashlib, os, re, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

assert len(sys.argv) == 2 and re.fullmatch(r'v\d+(\.\d+)+', sys.argv[1]), '버전을 주세요: python tools/make_dist.py v<버전>'
VER = sys.argv[1]
XDELTA = r'C:\claude\utils\xdelta.exe'
DISCS = ['Colony Wars - Red Sun (USA)']
SRC_T = r'C:\claude\roms\ps\{0}\{0}.bin'                     # 원본(읽기만)
OUT_T = os.path.join(ROOT, 'work', 'build', '{0}.bin')           # build_disc.py --write 결과
INS_T = r'F:\hospi\roms\ps roms\{0}\{0}.bin'
NAME = 'ColonyWarsRedSun_KR_' + VER
TITLE = '콜로니 워즈: 레드 선 (플레이스테이션 북미판) 한글 패치 ' + VER


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


README = open(os.path.join(HERE, 'dist_readme.txt'), encoding='utf-8').read()
BAT = r"""set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kbin}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] "{bin}" 을 이 폴더에 넣어 주세요 - readme 참고.
"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    info = []
    for k, disc in enumerate(DISCS, 1):
        SRC, OUT, INSTALLED = (t.format(disc) for t in (SRC_T, OUT_T, INS_T))
        b = os.path.basename(SRC)
        patch = NAME + '_Track01.xdelta'; pp = os.path.join(d, patch)
        subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
        chk = os.path.join(d, '_check.bin')
        subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
        o, want, got = md5(SRC), md5(OUT), md5(chk)
        os.remove(chk)
        assert got == want, ('패치 적용 결과가 빌드와 다름', disc, got, want)
        assert md5(INSTALLED) == want, ('F: 설치본과 빌드가 다름', INSTALLED)
        print('디스크 %d 원본md5 %s → 패치md5 %s · %s %d B' % (k, o, want, patch, os.path.getsize(pp)), flush=True)
        info.append((b, patch, o, want, md5(pp)))
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    (b1, p1, o1, d1, x1), = info
    readme = README.format(title=TITLE, line='=' * 60, name=NAME, bin1=b1, o1=o1, d1=d1)
    for _, _, _, want, xm in info:
        assert ('패치md5 : ' + want) in readme and xm.upper() not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    bat = '@echo off\nchcp 949 >nul\n' + ''.join(BAT.format(bin=b, patch=p, kbin=b[:-4] + ' [KR].bin') for b, p, *_ in info) + 'pause\n'
    for p in re.findall(r'[^"\\~]+\.(?:xdelta|exe)', bat): assert os.path.exists(os.path.join(d, re.sub(r'^dp0', '', p))), ('bat 이 가리키는 파일 없음', p)
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(bat.replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-56s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
