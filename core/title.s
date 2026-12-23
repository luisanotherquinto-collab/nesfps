; ==== title screen, and the music player's variables
.zp mreq, mop 2, mq 2, mspd, mtick, mon, mrow, mt, mv, mdt, mlo, mhx, mnote 6, mhi 6, mpl 6, mph 6, minst 6, mage 6, sfxt 4
.zp ontitle, tfade, p4 2
AGAIN = $67F0                  ; cartridge RAM: set when a dead player restarts, so the title is skipped
titles: lda AGAIN
 cmp #$53
 bne @show
 lda AGAIN+1
 cmp #$4C
 bne @show
 lda #0
 sta AGAIN
 rts
@show: lda #0
 sta $2001
 sta $5105
 lda #2
 sta $5104
 lda #$80+B_TIT
 sta $5115
 lda #B_TIT
 sta bA
 lda #$20
 sta $2006
 lda #0
 sta $2006
 tay
 sta p4
 lda #$A0
 sta p4+1
 ldx #4
@n: lda (p4),y
 sta $2007
 iny
 bne @n
 inc p4+1
 dex
 bne @n
 ldx #0
@e: lda $A400,x
 sta $5C00,x
 lda $A500,x
 sta $5D00,x
 lda $A600,x
 sta $5E00,x
 lda $A700,x
 sta $5F00,x
 inx
 bne @e
 lda #1
 sta $5104
 sta $5130
 lda #T_SPRB
 ldx #7
@b: sta $5120,x
 dex
 bpl @b
 jsr tpal
 lda #$5A
 sta rng
 ldx #0                ; sparks
@s: txa
 lsr a
 clc
 adc #110
 sta $200,x
 lda #0
 sta $201,x
 sta $202,x
 jsr rand
 and #127
 clc
 adc #64
 sta $203,x
 inx
 inx
 inx
 inx
 cpx #112
 bne @s
 lda #$1E
 sta mask
 lda #1
 sta ontitle
 sta mreq
 lda #$0F
 sta $4015
@v: bit $2002
 bpl @v
 lda #$A0
 sta $2000
@l: jsr waitn
 jsr readpad
 jsr sparks
 lda frame             ; the fire flickers and the metal glows
 lsr a
 lsr a
 pha
 and #7
 tax
 lda TFIRE,x
 sta palbuf+3
 pla
 lsr a
 and #7
 tax
 lda TMID,x
 sta palbuf+14
 lda THOT,x
 sta palbuf+15
 lda padn
 and #$90
 beq @l
 lda #0                ; start: a shot, a flash, and the lights go down
 sta mon
 sta $5015
 lda #$08
 sta $4015
 lda #0
 jsr sound
 ldx #31
 lda #$30
@w: sta palbuf,x
 dex
 bne @w
 lda #$0F
 sta palbuf+16        ; the backdrop stays black
 jsr waitn
 jsr waitn
 jsr waitn
 jsr tpal
 lda #5
 sta tfade
@f: ldy #6
@g: jsr waitn
 jsr sparks
 dec p4
 lda p4
 and #7
 bne @g
 ldx #31
@d: lda palbuf,x
 sec
 sbc #$10
 bcs @k
 lda #$0F
@k: sta palbuf,x
 dex
 bpl @d
 dec tfade
 bne @f
 lda #0
 sta $2000
 sta $2001
 sta $5130
 sta mask
 sta ontitle
 sta $4015
 tax
 lda #$F8
@o: sta $200,x
 inx
 bne @o
 rts

tpal: ldx #31
@p: lda $A7C0,x
 sta palbuf,x
 dex
 bpl @p
 rts

sparks: ldx #0
@s: txa                 ; three speeds
 and #12
 cmp #8
 bcs @slow
 dec $200,x
 cmp #4
 bne @m
 dec $200,x
 bne @m
@slow: lda frame
 and #1
 beq @m
 dec $200,x
@m: txa                 ; swaying
 asl a
 adc frame
 and #24
 bne @r
 inc $203,x
@r: cmp #16
 bne @t
 dec $203,x
@t: lda $200,x
 ldy #0
 cmp #164
 bcs @a
 ldy #2
 cmp #134
 bcs @a
 ldy #4
 cmp #100
 bcs @a
 jsr rand
 and #127
 clc
 adc #64
 sta $203,x
 lda rng
 and #15
 clc
 adc #176
 sta $200,x
 ldy #0
@a: tya
 sta $201,x
 inx
 inx
 inx
 inx
 cpx #112
 bne @s
 rts
nmititle: lda #0
 sta $2003
 lda #2
 sta $4014
 lda $2002
 lda #$3F
 sta $2006
 lda #0
 sta $2006
 tax
@p: lda palbuf,x
 sta $2007
 inx
 cpx #32
 bne @p
 ldy #0                ; PRESS START blinks: same tiles or the blank one
 lda frame
 and #32
 bne @off
 ldy #TXT
@off: lda #$23
 sta $2006
 lda #TPOS
 sta $2006
 jsr @row
 lda #$23
 sta $2006
 lda #TPOS+32
 sta $2006
 jsr @row
 lda mask
 sta $2001
 lda #0
 sta $2006
 sta $2006
 sta $2005
 sta $2005
 lda #$A0
 sta $2000
 jmp nmiend
@row: ldx #TLEN
@r: sty $2007
 cpy #0
 beq @z
 iny
@z: dex
 bne @r
 rts
