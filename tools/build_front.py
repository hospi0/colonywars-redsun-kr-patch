# -*- coding: utf-8 -*-
r"""레드 선 FRONT_OVL(메뉴) 한글 훅 (2026-12-16 밤) — docs §3·§4 설계
  ① 글자→번호 0x8009E0B4: 0x80~0x9F → 224(폭 0), 0xA0~0xFF → 225(한글 폭) — 폭·줄 나누기 코드는 그대로
  ② 문장 객체(글자마다 24B 스프라이트: +0xC u·v·clut, +0x14 tpage, +0x16 번호, +0x17 = 우리가 원래 바이트 보관)
     문자열 넣기 0x8009D0B4 · 한 글자 덧붙이기 0x8009CEE0 · 글꼴 바꾸기 0x8009CDEC 를 감싸 225번 스프라이트의 u·v·clut·tpage 를 고정 글자판 자리로
  ③ 직접 그리기 0x8009E3B4: 225번이면 임시 기록(10B)을 만들어 그 주소로
  ④ 메뉴 초기화(0x800A1894 변환표 만들기)에서 글자판(640×28)·팔레트 4벌 LoadImage
  실행 파일 속 FRONT 사본(0x8008D278~)에도 같은 결과를 넣음
  python tools/build_front.py → work/build/FRONT_OVL.2 · SLUS_008.66"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import hook, glyph, kenc
from hook import hi, lo, j_word, asm, OVL_BASE, LOADIMAGE
TABLE, FONTP = 0x800BA420, 0x800BA824
CONV, INS, APP, FONTSET, DDRAW_AT, INIT_AT, TBUILD = 0x8009E0B4, 0x8009D0B4, 0x8009CEE0, 0x8009CDEC, 0x8009E508, 0x800A1894, 0x8009DEFC
K_LEAD, K_KO = 224, 225
SRC = os.path.join(R, 'work', 'rsc', '0413_FRONT_OVL.2')
def build():
    ovl = bytearray(open(SRC, 'rb').read()); n0 = len(ovl); t = hook.Tail(OVL_BASE + len(ovl)); reg = []
    word = lambda a: struct.unpack_from('<I', ovl, a - OVL_BASE)[0]
    def put(a, b): ovl[a - OVL_BASE:a - OVL_BASE + len(b)] = b
    hA, hB, cl, H = glyph.menu_sheet(); assert len(kenc.load()) <= 4 * glyph.PER_PLANE
    t.data('SHEET', hA.astype('<u2').tobytes()); t.data('SHEETB', hB.astype('<u2').tobytes()); t.data('CLUT', cl.astype('<u2').tobytes())
    t.data('RS', struct.pack('<4h', 0, glyph.SY, 512, glyph.STRIP)); t.data('RSB', struct.pack('<4h', 256, glyph.BY, 256, glyph.STRIP)); t.data('RC', struct.pack('<4h', 0, glyph.CY, 64, 1)); t.data('TR', bytes(12))
    # --- GPOS: a0 = 앞 바이트, a1 = 뒤 바이트 → v0 = u | v<<8 | clut<<16 (스프라이트 +0xC 워드), v1 = tpage. at·t8·t9 씀
    # --- GPOS: a0 = 앞 바이트, a1 = 뒤 바이트 → v0 = u | v<<8 | clut<<16 (스프라이트 +0xC 워드), v1 = tpage. at·t8·t9 씀 (배치는 glyph.pos)
    t.code('GPOS', f"""
    addiu $t8,$a0,-0x80
    sll $t9,$t8,5
    sll $t8,$t8,6
    addu $t8,$t8,$t9
    addiu $t9,$a1,-0xa0
    addu $t8,$t8,$t9
    addiu $t9,$zero,{glyph.PER_PLANE}
    divu $zero,$t8,$t9
    mflo $v1
    mfhi $t8
    ori $v1,$v1,{glyph.CY << 6}
    sll $v1,$v1,16
    sltiu $at,$t8,{glyph.NA_}
    bnez $at,gp_a
    addiu $t9,$zero,{glyph.NCOL}
    addiu $t8,$t8,-{glyph.NA_}
    divu $zero,$t8,$t9
    mflo $t8
    mfhi $t9
    addiu $t8,$t8,4
    j gp_x
    ori $v1,$v1,{(glyph.BY - 256) << 8}
gp_a:
    divu $zero,$t8,$t9
    mflo $t8
    mfhi $t9
    ori $v1,$v1,{(glyph.SY - 256) << 8}
gp_x:
    sll $v0,$t9,3
    sll $t9,$t9,2
    addu $v0,$v0,$t9
    or $v0,$v1,$v0
    jr $ra
    ori $v1,$t8,0x30
    """)
    assert glyph.CW == 12
    # --- FIXONE: a0 = 문장 객체, a1 = 스프라이트 번호 → 225번이면 앞 스프라이트 +0x17(앞 바이트)과 내 +0x17(뒤 바이트)로 자리 채움
    t.code('FIXONE', f"""
    lw $t0,8($a0)
    sll $t1,$a1,1
    addu $t1,$t1,$a1
    sll $t1,$t1,3
    beqz $a1,fo_r
    addu $t0,$t0,$t1
    lbu $t1,0x16($t0)
    addiu $t2,$zero,{K_KO}
    bne $t1,$t2,fo_r
    nop
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    sw $a0,0x18($sp)
    sw $a1,0x14($sp)
    sw $t0,0x10($sp)
    lbu $a0,-1($t0)
    lbu $a1,0x17($t0)
    sltiu $at,$a0,0x80
    bnez $at,fo_x
    sltiu $at,$a0,0xa0
    beqz $at,fo_x
    sltiu $at,$a1,0xa0
    bnez $at,fo_x
    nop
    jal {hex(t.C['GPOS'])}
    nop
    lw $t0,0x10($sp)
    nop
    sw $v0,0xc($t0)
    sh $v1,0x14($t0)
fo_x:
    lw $ra,0x1c($sp)
    lw $a0,0x18($sp)
    lw $a1,0x14($sp)
    addiu $sp,$sp,0x20
fo_r:
    jr $ra
    nop
    """)
    t.code('FIXALL', f"""
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    sw $s0,0x18($sp)
    sw $s1,0x14($sp)
    sw $s2,0x10($sp)
    move $s0,$a0
    lw $s2,0xc($a0)
    move $s1,$zero
fa_l:
    slt $at,$s1,$s2
    beqz $at,fa_e
    nop
    move $a0,$s0
    jal {hex(t.C['FIXONE'])}
    move $a1,$s1
    j fa_l
    addiu $s1,$s1,1
fa_e:
    lw $ra,0x1c($sp)
    lw $s0,0x18($sp)
    lw $s1,0x14($sp)
    lw $s2,0x10($sp)
    jr $ra
    addiu $sp,$sp,0x20
    """)
    # 문자열 넣기 뒤: 문자열을 다시 훑어 스프라이트가 생긴 글자마다 +0x17 = 원래 바이트
    t.code('P_INS', f"""
    beqz $a1,pi_d
    nop
    lw $t0,8($a0)
    lw $t1,0xc($a0)
    move $t2,$zero
    lui $t3,{hi(TABLE)}
    addiu $t3,$t3,{lo(TABLE)}
pi_l:
    lbu $t4,0($a1)
    addiu $a1,$a1,1
    beqz $t4,pi_d
    sll $t5,$t4,2
    addu $t5,$t5,$t3
    lw $t5,0($t5)
    nop
    bltz $t5,pi_l
    slt $at,$t2,$t1
    beqz $at,pi_d
    nop
    sb $t4,0x17($t0)
    addiu $t0,$t0,0x18
    j pi_l
    addiu $t2,$t2,1
pi_d:
    j {hex(t.C['FIXALL'])}
    nop
    """)
    t.code('P_APP', f"""
    beqz $v0,pa_r
    andi $a1,$a1,0xff
    lui $t3,{hi(TABLE)}
    addiu $t3,$t3,{lo(TABLE)}
    sll $t5,$a1,2
    addu $t5,$t5,$t3
    lw $t5,0($t5)
    lw $t1,0xc($a0)
    bltz $t5,pa_r
    addiu $t1,$t1,-1
    bltz $t1,pa_r
    lw $t0,8($a0)
    sll $t2,$t1,1
    addu $t2,$t2,$t1
    sll $t2,$t2,3
    addu $t0,$t0,$t2
    sb $a1,0x17($t0)
    j {hex(t.C['FIXONE'])}
    move $a1,$t1
pa_r:
    jr $ra
    nop
    """)
    for nm, fn, post in (('INS', INS, 'P_INS'), ('APP', APP, 'P_APP'), ('FNT', FONTSET, 'FIXALL')):
        w0, w1 = word(fn), word(fn + 4); assert not any(w >> 26 in (1, 2, 3, 4, 5, 6, 7) or (w >> 26 == 0 and w & 0x3F in (8, 9)) for w in (w0, w1)), nm
        s = t.here(); t.b += struct.pack('<2I', w0, w1) + j_word(2, fn + 8) + bytes(4); t.C['S_' + nm] = s
        wr = t.code('W_' + nm, f"""
    addiu $sp,$sp,-0x28
    sw $ra,0x24($sp)
    sw $a0,0x18($sp)
    jal {hex(s)}
    sw $a1,0x1c($sp)
    sw $v0,0x14($sp)
    lw $a0,0x18($sp)
    lw $a1,0x1c($sp)
    jal {hex(t.C[post])}
    nop
    lw $ra,0x24($sp)
    lw $v0,0x14($sp)
    jr $ra
    addiu $sp,$sp,0x28
    """); put(fn, j_word(2, wr) + bytes(4)); reg.append((fn, fn + 8))
    # 변환 함수 입구
    assert word(CONV) == 0x308400FF and word(CONV + 4) == 0x288200D7
    c = t.code('CONV', f"""
    sltiu $at,$a0,0x80
    beqz $at,cv_k
    nop
    j {hex(CONV + 8)}
    slti $v0,$a0,0xd7
cv_k:
    sltiu $at,$a0,0xa0
    addiu $v0,$zero,{K_KO}
    jr $ra
    subu $v0,$v0,$at
    """); put(CONV, j_word(2, c) + struct.pack('<I', 0x308400FF)); reg.append((CONV, CONV + 8))
    # 직접 그리기: 0x8009E508 addu s1,v1,v0 / lh s2,0(s1) → jal DD / addu s1,v1,v0
    assert word(DDRAW_AT) == 0x00628821 and word(DDRAW_AT + 4) == 0x86320000
    dd = t.code('DD', f"""
    addiu $sp,$sp,-0x30
    sw $ra,0x2c($sp)
    sw $t1,0x28($sp)
    sw $a0,0x24($sp)
    sw $a1,0x20($sp)
    sw $t0,0x1c($sp)
    lbu $a1,0($s3)
    nop
    sltiu $at,$a1,0xa0
    bnez $at,dd_n
    nop
    lbu $a0,-1($s3)
    nop
    sltiu $at,$a0,0x80
    bnez $at,dd_n
    sltiu $at,$a0,0xa0
    beqz $at,dd_n
    nop
    jal {hex(t.C['GPOS'])}
    nop
    lui $t0,{hi(t.V['TR'])}
    addiu $t0,$t0,{lo(t.V['TR'])}
    lhu $at,6($s1)
    nop
    sh $at,6($t0)
    lhu $at,8($s1)
    nop
    sh $at,8($t0)
    sh $v1,0($t0)
    srl $at,$v0,16
    sh $at,2($t0)
    sb $v0,4($t0)
    srl $at,$v0,8
    sb $at,5($t0)
    move $s1,$t0
dd_n:
    lh $s2,0($s1)
    lw $ra,0x2c($sp)
    lw $t1,0x28($sp)
    lw $a0,0x24($sp)
    lw $a1,0x20($sp)
    lw $t0,0x1c($sp)
    jr $ra
    addiu $sp,$sp,0x30
    """); put(DDRAW_AT, j_word(3, dd) + struct.pack('<I', 0x00628821)); reg.append((DDRAW_AT, DDRAW_AT + 8))
    # 초기화: 변환표 만들기 + 글자판·팔레트 올리기
    assert word(INIT_AT) == struct.unpack('<I', j_word(3, TBUILD))[0]
    reup = t.code('REUP', f"""
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    lui $a0,{hi(t.V['RS'])}
    addiu $a0,$a0,{lo(t.V['RS'])}
    lui $a1,{hi(t.V['SHEET'])}
    jal {hex(LOADIMAGE)}
    addiu $a1,$a1,{lo(t.V['SHEET'])}
    lui $a0,{hi(t.V['RSB'])}
    addiu $a0,$a0,{lo(t.V['RSB'])}
    lui $a1,{hi(t.V['SHEETB'])}
    jal {hex(LOADIMAGE)}
    addiu $a1,$a1,{lo(t.V['SHEETB'])}
    lui $a0,{hi(t.V['RC'])}
    addiu $a0,$a0,{lo(t.V['RC'])}
    lui $a1,{hi(t.V['CLUT'])}
    jal {hex(LOADIMAGE)}
    addiu $a1,$a1,{lo(t.V['CLUT'])}
    lw $ra,0x1c($sp)
    nop
    jr $ra
    addiu $sp,$sp,0x20
    """)
    t.data('MAGIC', b'KOSH' + struct.pack('<I', reup))          # 상주 ClearImage 감싸기가 «메뉴가 떠 있나»를 이 표식으로 봄(12-16 둘째 실기)
    ini = t.code('INIT', f"""
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    jal {hex(TBUILD)}
    nop
    jal {hex(reup)}
    nop
    lw $ra,0x1c($sp)
    nop
    jr $ra
    addiu $sp,$sp,0x20
    """); put(INIT_AT, j_word(3, ini))
    # ★메뉴 그리기 환경이 640×512 + 배경 지우기(isbg)라 매 프레임 y 480~511 의 글자판을 지움(12-16 첫 실기 «한글 전부 안 보임») → 높이 480 으로
    for a in (0x800A1768, 0x800A27D0): assert word(a) == 0x24030200, hex(a); put(a, struct.pack('<I', 0x240301E0))
    # ★브리핑 줄 나누기 0x800910AC: 줄을 끊은 뒤 끊은 자리 글자(원래는 공백)를 무조건 건너뜀 → «[엠피렛 창고]입니다» 에서 «입» 앞 바이트가 버려짐(12-16 넷째 실기)
    #   → 끊은 자리가 공백·탭·CR·LF·NUL 이거나 빈 줄(진행 보장)일 때만 원래대로 건너뜀
    SK = 0x80091454; assert [word(SK + 4 * i) for i in range(5)] == [0x92440001, 0x2403000D, 0x14830002, 0x26530001, 0x26530002], [hex(word(SK + 4 * i)) for i in range(5)]
    sk = t.code('SKIP', """
    lbu $a0,0($s2)
    beq $s2,$s3,sk_o
    addiu $at,$zero,0x20
    beq $a0,$at,sk_o
    addiu $at,$zero,9
    beq $a0,$at,sk_o
    addiu $at,$zero,0xd
    beq $a0,$at,sk_o
    addiu $at,$zero,0xa
    beq $a0,$at,sk_o
    nop
    beqz $a0,sk_o
    nop
    jr $ra
    move $s3,$s2
sk_o:
    lbu $a0,1($s2)
    addiu $v1,$zero,0xd
    bne $a0,$v1,sk_e
    addiu $s3,$s2,1
    addiu $s3,$s2,2
sk_e:
    jr $ra
    nop
    """); put(SK, j_word(3, sk) + bytes(4) + j_word(2, SK + 0x14) + bytes(8)); reg.append((SK, SK + 0x14))
    hook.no_branch_into(bytes(ovl[:n0]), OVL_BASE, reg)
    t.align(4); out = bytes(ovl) + bytes(t.b)
    return out, t, n0
def build_exe(front):
    e = bytearray(open(hook.EXE, 'rb').read()); o = 0x800 + hook.OVL_BASE - hook.EXE_BASE; orig = open(SRC, 'rb').read()
    assert e[o + 1:o + len(orig)] == orig[1:], 'exe 속 FRONT 사본이 다름'
    new = e[:o] + bytes(e[o:o + 1]) + front[1:]; new += b'\0' * (-len(new) % 0x800); struct.pack_into('<I', new, 0x1C, len(new) - 0x800); return bytes(new)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); f, t, n0 = build(); os.makedirs(os.path.join(R, 'work', 'build'), exist_ok=True)
    open(os.path.join(R, 'work', 'build', 'FRONT_OVL.2'), 'wb').write(f); x = build_exe(f); open(os.path.join(R, 'work', 'build', 'SLUS_008.66'), 'wb').write(x)
    print('FRONT', n0, '→', len(f), '(+%d)' % (len(f) - n0), '꼬리 끝', hex(OVL_BASE + len(f)), '코드', {k: hex(v) for k, v in t.C.items()}, '실행 파일', len(x))
