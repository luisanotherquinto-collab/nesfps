; music player, called once a frame at the end of the picture interrupt; lives with its data in bank B_MUS at $A000
mplay: ldx mreq
 beq @go
 lda SNGL-1,x
 sta mop
 lda SNGH-1,x
 sta mop+1
 lda SNGT-1,x
 sta mspd
 ldx #0
 stx mreq
 inx
 stx mtick
 stx mon
 lda #31
 sta mrow
 lda #3
 sta $5015
 lda #$0F
 sta $4015
 lda #$08
 sta $4001
 sta $4005
 ldx #5
@i: lda #0
 sta mnote,x
 lda #$FF
 sta mhi,x
 dex
 bpl @i
@go: lda mon
 bne @on
 rts
@on: dec mtick
 bne @snd
 lda mspd
 sta mtick
 ldy mrow
 iny
 cpy #32
 bcc @row
@ord: ldy #0
 lda (mop),y
 cmp #$FE
 bcc @ok
 bne @loop
 sty mon
 ldx #5
@q: lda #0
 sta mnote,x
 dex
 bpl @q
 bmi @snd
@loop: iny
 lda (mop),y
 tax
 iny
 lda (mop),y
 sta mop+1
 stx mop
 jmp @ord
@ok: ldx #0
@o: lda (mop),y
 stx mt
 tax
 lda PATL,x
 sta mq
 lda PATH,x
 ldx mt
 sta mph,x
 lda mq
 sta mpl,x
 iny
 inx
 cpx #6
 bne @o
 ldx #0
@o2: lda (mop),y
 sta minst,x
 iny
 inx
 cpx #6
 bne @o2
 lda mop
 clc
 adc #12
 sta mop
 bcc @nc
 inc mop+1
@nc: ldy #0
@row: sty mrow
 ldx #5
@n: lda mpl,x
 sta mq
 lda mph,x
 sta mq+1
 ldy mrow
 lda (mq),y
 beq @nx
 cmp #1
 bne @new
 lda #0
 sta mnote,x
 beq @nx
@new: sta mnote,x
 cpx #3
 bne @ni
 tay
 lda DRI,y
 sta minst,x
@ni: lda #0
 sta mage,x
@nx: dex
 bpl @n
@snd: ldx #5
@c: lda mnote,x
 bne @play
 lda #$30             ; silence
 cpx #2
 bne @s1
 lda #$80
@s1: sta mv
 jmp @vol
@play: lda minst,x     ; 32 bytes an instrument: volume, then arpeggio 512 bytes on, then pitch
 lsr a
 lsr a
 lsr a
 clc
 adc #>ENV
 sta mq+1
 lda minst,x
 asl a
 asl a
 asl a
 asl a
 asl a
 sta mq
 ldy mage,x
 lda (mq),y
 sta mv
 inc mq+1
 inc mq+1
 lda (mq),y
 sta mt
 inc mq+1
 inc mq+1
 lda (mq),y
 sta mdt
 iny
 cpy #32
 bcc @a
 ldy #17
@a: tya
 sta mage,x
 cpx #3
 bne @tone
 lda mdt
 sta mlo
 lda #$08
 sta mhx
 bne @vol
@tone: lda mt
 clc
 adc mnote,x
 tay
 lda #0
 sta mt
 lda mdt
 bpl @pos
 dec mt
@pos: clc
 adc PERL,y
 sta mlo
 lda PERH,y
 adc mt
 sta mhx
 cpx #2
 bne @vol
 lda #$FF
 sta mv
@vol: cpx #4
 bcs @ext
 lda sfxt,x          ; a sound effect has this channel for now
 beq @own
 dec sfxt,x
 lda #$FF
 sta mhi,x
 bne @next
@own: txa
 asl a
 asl a
 tay
 lda mv
 sta $4000,y
 lda mnote,x
 beq @next
 cpx #0
 bne @lo
 lda #$08
 sta $4001
@lo: lda mlo
 sta $4002,y
 lda mhx
 cmp mhi,x
 beq @next
 sta mhi,x
 sta $4003,y
@next: dex
 bmi @end
 jmp @c
@end: rts
@ext: txa
 sbc #4
 asl a
 asl a
 tay
 lda mv
 sta $5000,y
 lda mnote,x
 beq @next
 lda mlo
 sta $5002,y
 lda mhx
 cmp mhi,x
 beq @next
 sta mhi,x
 sta $5003,y
 jmp @next
