# -*- coding: utf-8 -*-
r"""레드 선 비행(GAME)·적재 화면 한글 훅 (2026-12-16 밤) — 상주 영역 0x80010000~0x80017FFF(모든 스테이트에서 0, 실행 파일 적재 주소를 0x80010000 으로 당겨 실음)
  ① 부팅 때 변환표(s16 0x8004DCB8) 0x80~0x9F → 224, 0xA0~0xFF → 225 (0x800213AC 호출 감쌈)
  ② 글자 기록 주소를 고르는 세 자리(실행 파일 렌더러 0x8002EA90 · GAME 0x800C7DDC·0x800C8050)에서 한글 뒤 바이트면 캐시 칸을 가리키는 임시 기록으로
  ③ 캐시: 12×12 칸 252개 — 화면 높이 240 이면 A 띠 y 240~251(x 0~511), 480(적재 화면)이면 y 480~491, B 띠 y 496~507(x 256~511) 공용. 팔레트 4벌 = A 띠 아래 줄(y+12) x 0~63
     변형(225 기록의 w·h 로 표시, build_font.VARK) 0·1 = 12px(갈무리11) · 2·3 = 8px(갈무리7), 잉크 색 = 변형별 팔레트 1번
     화면 높이가 바뀌거나 글꼴이 다시 읽히면(0x80032930, 임무마다) 캐시 비움
  python tools/build_game.py → work/build/GAME_OVL.2 · RES.bin(상주)"""
import os, sys, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import hook, glyph, kenc, build_font as BF
from hook import hi, lo, j_word, asm, LOADIMAGE
RBASE, RSIZE, GBASE = 0x80010000, 0x8000, 0x8008D278
TBL16, TBUILD, TB_AT, SCRH = 0x8004DCB8, 0x8002E488, 0x800213AC, 0x8004DEF0
FL_AT = 0x80032930
CLR = 0x8007FA3C
SITES = [('E', 'exe', 0x8002EA90, 's2', 's6'), ('G1', 'game', 0x800C7DDC, 's1', 's3'), ('G2', 'game', 0x800C8050, 's1', 's3')]
NS, NA, RING = 252, 168, 32
SRC = os.path.join(R, 'work', 'rsc', '0421_GAME_OVL.2')
REGS = ['at', 'v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7', 't8', 't9']
def resident(magic):
    t = hook.Tail(RBASE); NK = len(kenc.load()); NK4 = NK + (-NK % 4)
    g12, W12, H12, S12 = glyph.packed('menu'); g8, W8, H8, S8 = glyph.packed('hud'); assert S12 == 16 and S8 == 7 and H12 <= 12 and W12 <= 12
    t.data('G12', g12); t.data('G8', g8); t.data('SLOTOF', b'\xff' * (4 * NK4)); t.data('CODEOF', b'\xff' * (2 * NS + (-2 * NS % 4)))
    for n in ('RR', 'MODE', 'BUFI'): t.data(n, bytes(4))
    t.data('VARH', bytes(next((v for (w_, h_), v in BF.VARK.items() if (w_ & 15) << 4 | h_ & 15 == k), 0xFF) for k in range(256)))
    t.data('RECT', bytes(8)); t.data('RCL', bytes(8)); t.data('TR', bytes(12))
    t.data('CLUTS', b''.join(struct.pack('<16H', 0, BF.INK[v], *[0] * 14) for v in range(4))); t.data('BUF', bytes(72 * RING))
    V = t.V
    t.code('FT', f"""
    addiu $sp,$sp,-0x18
    sw $ra,0x10($sp)
    jal {hex(TBUILD)}
    nop
    lui $t0,{hi(TBL16 + 0x100)}
    addiu $t0,$t0,{lo(TBL16 + 0x100)}
    addiu $t1,$zero,224
    addiu $t2,$zero,32
ft1:
    sh $t1,0($t0)
    addiu $t2,$t2,-1
    bnez $t2,ft1
    addiu $t0,$t0,2
    addiu $t1,$zero,225
    addiu $t2,$zero,96
ft2:
    sh $t1,0($t0)
    addiu $t2,$t2,-1
    bnez $t2,ft2
    addiu $t0,$t0,2
    lw $ra,0x10($sp)
    nop
    jr $ra
    addiu $sp,$sp,0x18
    """)
    # 글꼴이 다시 읽힘 → 다음 한글에서 캐시 비움 (0x80032930 lui t9,0x8005 / addiu v1,t9,0x804 → jal FL / lui t9,0x8005)
    t.code('FL', f"""
    lui $at,{hi(V['MODE'])}
    sw $zero,{lo(V['MODE'])}($at)
    jr $ra
    addiu $v1,$t9,0x804
    """)
    # POS: a0 = 칸 → v0 = VRAM x(halfword), v1 = y. at·t8·t9
    t.code('POS', f"""
    sltiu $at,$a0,{NA}
    beqz $at,ps_b
    addiu $t9,$zero,{glyph.NCOL}
    divu $zero,$a0,$t9
    mflo $t8
    mfhi $t9
    lui $at,{hi(V['MODE'])}
    lw $v1,{lo(V['MODE'])}($at)
    j ps_x
    nop
ps_b:
    addiu $t8,$a0,-{NA}
    divu $zero,$t8,$t9
    mflo $t8
    mfhi $t9
    addiu $t8,$t8,4
    addiu $v1,$zero,496
ps_x:
    sll $v0,$t8,6
    sll $at,$t9,1
    addu $at,$at,$t9
    jr $ra
    addu $v0,$v0,$at
    """)
    t.code('FLUSH', f"""
    addiu $sp,$sp,-0x18
    sw $ra,0x14($sp)
    lui $t0,{hi(V['MODE'])}
    sw $a0,{lo(V['MODE'])}($t0)
    lui $t0,{hi(V['RR'])}
    sw $zero,{lo(V['RR'])}($t0)
    addiu $t3,$zero,-1
    lui $t0,{hi(V['SLOTOF'])}
    addiu $t0,$t0,{lo(V['SLOTOF'])}
    addiu $t1,$t0,{4 * NK4 + 2 * NS + (-2 * NS % 4)}
fl_1:
    sw $t3,0($t0)
    addiu $t0,$t0,4
    bne $t0,$t1,fl_1
    nop
    lui $t0,{hi(V['RCL'])}
    addiu $t0,$t0,{lo(V['RCL'])}
    addiu $t1,$a0,12
    sh $zero,0($t0)
    sh $t1,2($t0)
    addiu $t1,$zero,64
    sh $t1,4($t0)
    addiu $t1,$zero,1
    sh $t1,6($t0)
    move $a0,$t0
    lui $a1,{hi(V['CLUTS'])}
    jal {hex(LOADIMAGE)}
    addiu $a1,$a1,{lo(V['CLUTS'])}
    lw $ra,0x14($sp)
    nop
    jr $ra
    addiu $sp,$sp,0x18
    """)
    assert V['CODEOF'] == V['SLOTOF'] + 4 * NK4
    # UPLOAD: a0 = 칸, a1 = 변형, a2 = 글자 번호 → 12×12(4비트, 잉크 1) 그려 LoadImage
    t.code('UPLOAD', f"""
    addiu $sp,$sp,-0x28
    sw $ra,0x24($sp)
    sw $s0,0x20($sp)
    sw $a0,0x18($sp)
    lui $t3,{hi(V['BUFI'])}
    lw $t4,{lo(V['BUFI'])}($t3)
    nop
    addiu $t5,$t4,1
    andi $t5,$t5,{RING - 1}
    sw $t5,{lo(V['BUFI'])}($t3)
    addiu $t5,$zero,72
    multu $t4,$t5
    mflo $t5
    lui $s0,{hi(V['BUF'])}
    addiu $s0,$s0,{lo(V['BUF'])}
    addu $s0,$s0,$t5
    move $t7,$s0
    addiu $t8,$zero,18
up_z:
    sw $zero,0($t7)
    addiu $t8,$t8,-1
    bnez $t8,up_z
    addiu $t7,$t7,4
    srl $t0,$a1,1
    bnez $t0,up_8
    nop
    lui $t1,{hi(V['G12'])}
    addiu $t1,$t1,{lo(V['G12'])}
    sll $t2,$a2,4
    addu $t1,$t1,$t2
    addiu $t2,$zero,{W12}
    j up_k
    addiu $t3,$zero,{H12}
up_8:
    lui $t1,{hi(V['G8'])}
    addiu $t1,$t1,{lo(V['G8'])}
    sll $t2,$a2,3
    subu $t2,$t2,$a2
    addu $t1,$t1,$t2
    addiu $t2,$zero,{W8}
    addiu $t3,$zero,{H8}
up_k:
    move $t7,$s0
    move $t9,$zero
up_r:
    move $t4,$t7
    move $t5,$t2
    move $t6,$zero
up_p:
    bnez $t9,up_h
    nop
    lbu $t8,0($t1)
    addiu $t1,$t1,1
    addiu $t9,$zero,8
up_h:
    andi $v0,$t8,1
    srl $t8,$t8,1
    addiu $t9,$t9,-1
    beqz $v0,up_n
    nop
    lbu $v0,0($t4)
    addiu $v1,$zero,1
    sllv $v1,$v1,$t6
    or $v0,$v0,$v1
    sb $v0,0($t4)
up_n:
    beqz $t6,up_4
    addiu $t5,$t5,-1
    addiu $t4,$t4,1
    j up_c
    move $t6,$zero
up_4:
    addiu $t6,$zero,4
up_c:
    bnez $t5,up_p
    nop
    addiu $t3,$t3,-1
    bnez $t3,up_r
    addiu $t7,$t7,6
    lw $a0,0x18($sp)
    jal {hex(t.C['POS'])}
    nop
    lui $a0,{hi(V['RECT'])}
    addiu $a0,$a0,{lo(V['RECT'])}
    sh $v0,0($a0)
    sh $v1,2($a0)
    addiu $t0,$zero,3
    sh $t0,4($a0)
    addiu $t0,$zero,12
    sh $t0,6($a0)
    jal {hex(LOADIMAGE)}
    move $a1,$s0
    lw $ra,0x24($sp)
    lw $s0,0x20($sp)
    jr $ra
    addiu $sp,$sp,0x28
    """)
    # GETREC: a0 = 글자 포인터, a1 = 기록 → v0 = 쓸 기록(한글 뒤 바이트면 임시 기록)
    t.code('GETREC', f"""
    addiu $sp,$sp,-0x30
    sw $ra,0x2c($sp)
    sw $s0,0x28($sp)
    sw $s1,0x24($sp)
    sw $s2,0x20($sp)
    sw $s3,0x1c($sp)
    move $s3,$a1
    lbu $t0,0($a0)
    nop
    sltiu $at,$t0,0xa0
    bnez $at,gr_r
    nop
    lbu $t1,-1($a0)
    nop
    sltiu $at,$t1,0x80
    bnez $at,gr_r
    sltiu $at,$t1,0xa0
    beqz $at,gr_r
    addiu $t1,$t1,-0x80
    sll $t2,$t1,5
    sll $t1,$t1,6
    addu $t1,$t1,$t2
    addiu $t0,$t0,-0xa0
    addu $s0,$t1,$t0
    sltiu $at,$s0,{NK}
    beqz $at,gr_r
    nop
    lbu $t0,7($s3)
    lbu $t1,6($s3)
    andi $t0,$t0,15
    andi $t1,$t1,15
    sll $t1,$t1,4
    or $t0,$t0,$t1
    lui $at,{hi(V['VARH'])}
    addu $at,$at,$t0
    lbu $s1,{lo(V['VARH'])}($at)
    nop
    sltiu $at,$s1,4
    beqz $at,gr_r
    nop
    lui $t0,{hi(SCRH)}
    lw $t0,{lo(SCRH)}($t0)
    addiu $t1,$zero,240
    sltiu $at,$t0,300
    bnez $at,gr_m
    nop
    addiu $t1,$zero,480
gr_m:
    lui $t2,{hi(V['MODE'])}
    lw $t3,{lo(V['MODE'])}($t2)
    nop
    beq $t3,$t1,gr_k
    nop
    jal {hex(t.C['FLUSH'])}
    move $a0,$t1
gr_k:
    addiu $t0,$zero,{NK4}
    multu $s1,$t0
    mflo $t0
    addu $s2,$t0,$s0
    lui $t0,{hi(V['SLOTOF'])}
    addiu $t0,$t0,{lo(V['SLOTOF'])}
    addu $t0,$t0,$s2
    lbu $t1,0($t0)
    nop
    sltiu $at,$t1,0xff
    bnez $at,gr_h
    nop
    lui $t2,{hi(V['RR'])}
    lw $t1,{lo(V['RR'])}($t2)
    nop
    addiu $t3,$t1,1
    sltiu $at,$t3,{NS}
    bnez $at,gr_1
    nop
    move $t3,$zero
gr_1:
    sw $t3,{lo(V['RR'])}($t2)
    lui $t4,{hi(V['CODEOF'])}
    addiu $t4,$t4,{lo(V['CODEOF'])}
    sll $t5,$t1,1
    addu $t4,$t4,$t5
    lhu $t5,0($t4)
    nop
    sltiu $at,$t5,{4 * NK4}
    beqz $at,gr_2
    nop
    lui $t6,{hi(V['SLOTOF'])}
    addiu $t6,$t6,{lo(V['SLOTOF'])}
    addu $t6,$t6,$t5
    addiu $t7,$zero,0xff
    sb $t7,0($t6)
gr_2:
    sh $s2,0($t4)
    sb $t1,0($t0)
    sw $t1,0x10($sp)
    move $a0,$t1
    move $a1,$s1
    jal {hex(t.C['UPLOAD'])}
    move $a2,$s0
    lw $t1,0x10($sp)
gr_h:
    jal {hex(t.C['POS'])}
    move $a0,$t1
    lui $t0,{hi(V['TR'])}
    addiu $t0,$t0,{lo(V['TR'])}
    lhu $at,6($s3)
    nop
    sh $at,6($t0)
    lhu $at,8($s3)
    nop
    sh $at,8($t0)
    lhu $t2,0($s3)
    nop
    andi $t2,$t2,0x1e0
    srl $t3,$v0,6
    or $t2,$t2,$t3
    sltiu $at,$v1,256
    bnez $at,gr_3
    nop
    ori $t2,$t2,0x10
gr_3:
    sh $t2,0($t0)
    andi $t3,$v0,63
    sll $t3,$t3,2
    sb $t3,4($t0)
    sb $v1,5($t0)
    lui $t4,{hi(V['MODE'])}
    lw $t4,{lo(V['MODE'])}($t4)
    nop
    addiu $t4,$t4,12
    sll $t4,$t4,6
    or $t4,$t4,$s1
    sh $t4,2($t0)
    move $s3,$t0
gr_r:
    move $v0,$s3
    lw $ra,0x2c($sp)
    lw $s0,0x28($sp)
    lw $s1,0x24($sp)
    lw $s2,0x20($sp)
    lw $s3,0x1c($sp)
    jr $ra
    addiu $sp,$sp,0x30
    """)
    # ClearImage(0x8007FA3C) 감싸기: 메뉴가 떠 있고(FRONT 꼬리 표식 'KOSH') 지운 사각형이 글자판(x<640, y+h>480)에 닿으면 FRONT 의 REUP 으로 다시 올림
    #   메뉴 전환 0x8009089C·오버레이 적재 0x8002D228 등이 (0,0,640|512,512) 를 지워 글자판이 사라졌음(12-16 둘째 실기)
    s_ = t.here(); t.b += asm('addiu $sp,$sp,-0x28\nsw $s3,0x1c($sp)', s_) + j_word(2, CLR + 8) + bytes(4); t.C['S_CLR'] = s_
    t.code('CLRW', f"""
    addiu $sp,$sp,-0x20
    sw $ra,0x1c($sp)
    jal {hex(s_)}
    sw $a0,0x18($sp)
    sw $v0,0x14($sp)
    lui $t0,{hi(magic)}
    lw $t1,{lo(magic)}($t0)
    lui $t2,0x4853
    ori $t2,$t2,0x4f4b
    bne $t1,$t2,cw_o
    lw $a0,0x18($sp)
    nop
    lh $t3,0($a0)
    lh $t4,2($a0)
    lh $t5,6($a0)
    slti $at,$t3,640
    beqz $at,cw_o
    addu $t4,$t4,$t5
    slti $at,$t4,481
    bnez $at,cw_o
    nop
    lui $t0,{hi(magic)}
    lw $t9,{lo(magic + 4)}($t0)
    nop
    jalr $t9
    nop
cw_o:
    lw $ra,0x1c($sp)
    lw $v0,0x14($sp)
    jr $ra
    addiu $sp,$sp,0x20
    """)
    return t
def site_stub(t, nm, rec, sp_, B):
    assert not (struct.unpack('<I', B)[0] >> 21 & 31 == 29), 'B 가 sp 를 씀'
    sv = '\n'.join(f'sw ${r},{4 * i}($sp)' for i, r in enumerate(REGS)); ld = '\n'.join(f'lw ${r},{4 * i}($sp)' for i, r in enumerate(REGS))
    enc_b = struct.unpack('<I', B)[0]
    return t.code('H_' + nm, f"""
    addiu $sp,$sp,-0x50
    sw $ra,0x4c($sp)
    {sv}
    move $a0,${sp_}
    jal {hex(t.C['GETREC'])}
    move $a1,${rec}
    move ${rec},$v0
    {ld}
    lw $ra,0x4c($sp)
    .word {hex(enc_b)}
    jr $ra
    addiu $sp,$sp,0x50
    """)
def build(magic):
    t = resident(magic); exe = bytearray(open(hook.EXE, 'rb').read()); game = bytearray(open(SRC, 'rb').read())
    def word(buf, base, a): return struct.unpack_from('<I', buf, a - base)[0]
    def put(buf, base, a, b): buf[a - base:a - base + len(b)] = b
    EB = hook.EXE_BASE - 0x800
    for nm, where, a, rec, sp_ in SITES:
        buf, base = (exe, EB) if where == 'exe' else (game, GBASE)
        A, B = word(buf, base, a), word(buf, base, a + 4); R_ = {'s1': 17, 's2': 18}[rec]
        assert A & 0xFC0007FF == 0x00000021 and A >> 11 & 31 == R_, (nm, hex(A))
        s = site_stub(t, nm, rec, sp_, struct.pack('<I', B)); put(buf, base, a, j_word(3, s) + struct.pack('<I', A))
    assert word(exe, EB, TB_AT) == struct.unpack('<I', j_word(3, TBUILD))[0]; put(exe, EB, TB_AT, j_word(3, t.C['FT']))
    assert word(exe, EB, CLR) == 0x27BDFFD8 and word(exe, EB, CLR + 4) == 0xAFB3001C; put(exe, EB, CLR, j_word(2, t.C['CLRW']) + bytes(4))
    assert word(exe, EB, FL_AT) == 0x3C198005 and word(exe, EB, FL_AT + 4) == 0x27230804; put(exe, EB, FL_AT, j_word(3, t.C['FL']) + struct.pack('<I', 0x3C198005))
    hook.no_branch_into(bytes(exe[0x800:]), hook.EXE_BASE, [(a, a + 8) for nm, w, a, _, _ in SITES if w == 'exe'] + [(FL_AT, FL_AT + 8), (CLR, CLR + 8)])
    hook.no_branch_into(bytes(game), GBASE, [(a, a + 8) for nm, w, a, _, _ in SITES if w == 'game'])
    assert len(t.b) <= RSIZE, ('상주 넘침', len(t.b))
    return t, bytes(exe), bytes(game)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); import build_front; _f, _tf, _n = build_front.build(); t, e, g = build(_tf.V['MAGIC']); print('상주', len(t.b), '/', RSIZE, {k: hex(v) for k, v in t.C.items()})
