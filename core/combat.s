; ==== creatures, gun and status bar. Entities 0-5 creatures, 6 = fire bolt
; state: 0 none 1 asleep 2 hunting 3 about to spit 4 hurt 5 falling 6 dead 7 bolt
.zp p3 2, dc 2, dgx, dgy, m0, m1, m2, m3, mf, sh, ex, mrl, mrh, my, md, mbase, mc, mn, msx, sy
.zp oamp, ostep, ocnt, hp, ammo, kills, live, cool, gunfr, hurt, flash, dead, pcur, respt, rng, best, slot, hq, hqa, bob
.zp gunx, bxl, bxh, byl, byh, wave, phz
.bss exl 7, exh 7, eyl 7, eyh 7, est 7, ehp 7, etm 7, ecd 7, ebl 7, ebd 7, erl 7, erh 7, ed 7, ea 7, ehz 7, pick 7, shown 3, hqt 12
initgame: lda #100
 sta hp
 lda #50
 sta ammo
 lda #$FF
 sta pcur
 sta shown
 sta shown+1
 sta shown+2
 lda #$5A
 sta rng
 lda #$0F
 sta $4015
 lda #$08
 sta $4001
 sta $4005
spawn: lda wave          ; six creatures a wave, nearest to the start first
 asl a
 adc wave
 asl a
 adc #5
 sta t3
 ldx #5
@l: ldy t3
 lda SPX,y
 sta exh,x
 lda SPY,y
 sta eyh,x
 lda SPZ,y
 sta ehz,x
 dec t3
 lda #0
 sta exl,x
 sta eyl,x
 sta ebl,x
 sta ebd,x
 lda #1
 sta est,x
 lda EHP,x
 sta ehp,x
 lda #30
 sta ecd,x
 dex
 bpl @l
 lda #6
 sta live
 lda #200
 sta respt
 inc wave
 lda wave
 cmp #NWAVE
 bcc @r
 lda #0
 sta wave
@r: rts
rand: lda rng
 asl a
 bcc @n
 eor #$1D
@n: sta rng
 eor frame
 rts

tick: lda cell          ; the view that will be on screen after the next vblank
 sta dc
 lda cell+1
 sta dc+1
 lda vgx
 sta dgx
 lda vgy
 sta dgy
 lda phase
 cmp #5
 bne @v
 lda ncell
 sta dc
 lda ncell+1
 sta dc+1
 lda ngx
 sta dgx
 lda ngy
 sta dgy
@v: lda dc              ; floor height we look from
 clc
 adc #<HGT
 sta p3
 lda dc+1
 adc #>HGT
 sta p3+1
 ldy #0
 lda (p3),y
 sta phz
 lda dc              ; its wall distances: 128 bytes per position
 and #63
 lsr a
 ora #$A0
 sta p3+1
 lda #0
 ror a
 sta p3
 lda dc
 asl a
 rol dc+1
 asl a
 rol dc+1
 lda dc+1
 clc
 adc #B_DEP
 sta bA
 ora #$80
 sta $5115
 ldx cool
 beq @t1
 dec cool
@t1: ldx gunfr
 beq @t2
 dec gunfr
@t2: ldx hurt
 beq @t3
 dec hurt
@t3: ldx flash
 beq @t4
 dec flash
@t4: jsr fire
 ldx #6
@e: lda est,x
 beq @en
 stx ex
 jsr project
 ldx ex
 jsr think
 ldx ex
@en: dex
 bpl @e
 lda live
 bne @nr
 lda frame
 and #1
 bne @nr
 dec respt
 bne @nr
 jsr spawn
 lda hp
 clc
 adc #25
 cmp #100
 bcc @hh
 lda #100
@hh: sta hp
@nr: lda oamrdy
 bne @nd
 jsr draw
 lda #1
 sta oamrdy
@nd: jsr hud
 ldy #3              ; palette: dead, hurt, muzzle flash, normal
 lda dead
 bne @p
 ldy #1
 lda hurt
 bne @p
 iny
 lda flash
 bne @p
 ldy #0
@p: cpy pcur
 beq @r
 sty pcur
 tya
 asl a
 asl a
 asl a
 asl a
 tax
 ldy #0
@pl: lda PALS,x
 sta palbuf,y
 inx
 iny
 cpy #16
 bne @pl
 lda #1
 sta paldirty
@r: rts

; ---- entity X -> screen x (erl/erh), distance / 8 units (ed), pan column (ea)
project: lda #0
 sta mf
 sta sh
 lda exl,x
 sta m0
 lda exh,x
 sec
 sbc dgx
 sta m1
 bpl @xp
 lda #1
 sta mf
 lda #0
 sec
 sbc m0
 sta m0
 lda #0
 sbc m1
 sta m1
@xp: lda #0
 sec
 sbc eyl,x
 sta m2
 lda dgy
 sbc eyh,x
 sta m3
 bpl @yp
 lda mf
 ora #2
 sta mf
 lda #0
 sec
 sbc m2
 sta m2
 lda #0
 sbc m3
 sta m3
@yp: lda m1
 ora m3
 beq @nm
 lsr m1
 ror m0
 lsr m3
 ror m2
 inc sh
 bne @yp
@nm: lda m2
 cmp m0
 bcc @ns
 ldy m0
 sta m0
 sty m2
 lda mf
 ora #4
 sta mf
@ns: lda m0
 bne @dv
 ldy #0
 beq @rd
@dv: lda m2
 cmp m0
 bcc @d8
 ldy #255
 bne @rd
@d8: ldy #8
@dl: asl a
 bcs @ds
 cmp m0
 bcc @dn
@ds: sbc m0
 sec
@dn: rol m3
 dey
 bne @dl
 ldy m3
@rd: lda HYP,y
 sta t0
 lda m0
 sta t1
 lda ATAN,y
 sta m2
 lda #0
 sta m3
 ldx #8
 lsr t0
@ml: bcc @m1
 clc
 adc t1
@m1: ror a
 ror t0
 dex
 bne @ml
 clc
 adc m0              ; distance, 9 bits, then >> (5 - sh): units of 1/8 cell
 sta t0
 lda #0
 rol a
 sta t1
 lda #5
 sec
 sbc sh
 bcc @farmax
 beq @sd
 tay
@sl: lsr t1
 ror t0
 dey
 bne @sl
 lda t1
 beq @sd
@farmax: lda #255
 sta t0
@sd: ldx ex
 lda t0
 sta ed,x
 lda mf              ; octant -> 0..1023 clockwise
 and #4
 beq @o1
 lda #0
 sec
 sbc m2
 sta m2
 lda #1
 sbc m3
 sta m3
@o1: lda mf
 and #1
 beq @o2
 lda #0
 sec
 sbc m2
 sta m2
 lda #2
 sbc m3
 sta m3
@o2: lda mf
 and #2
 beq @o3
 lda #0
 sec
 sbc m2
 sta m2
 lda #0
 sbc m3
 sta m3
@o3: lda m2            ; panorama pixel = angle + 128
 clc
 adc #128
 sta m2
 sta t0
 lda m3
 adc #0
 and #3
 sta m3
 lsr a
 ror t0
 lsr a
 ror t0
 lsr t0
 lda t0
 sta ea,x
 lda m2
 sec
 sbc angl
 sta erl,x
 lda m3
 sbc angh
 and #3
 sta erh,x
 rts
; C set when nothing stands between you and entity X
sees: ldy ea,x
 lda (p3),y
 cmp ed,x
 rts

; ---- thinking
think: ldy est,x
 lda thl,y
 sta p2
 lda thh,y
 sta p2+1
 jmp (p2)
thl: .byte <thr,<thsleep,<thhunt,<thspit,<thpain,<thfall,<thr,<thbolt
thh: .byte >thr,>thsleep,>thhunt,>thspit,>thpain,>thfall,>thr,>thbolt
thr: rts
thsleep: lda ed,x
 cmp #80
 bcs thr
 jsr sees
 bcc thr
 lda #2
 sta est,x
 lda #1
 jmp sound
thhunt: txa
 eor frame
 and #1
 bne thr
 lda ecd,x
 beq @rdy
 dec ecd,x
 jmp @mv
@rdy: jsr sees
 bcc @mv
 lda ed,x
 cmp ERNG,x
 bcs @mv
 lda est+6           ; one bolt in the air at a time
 bne @mv
 lda #3
 sta est,x
 lda #24
 sta etm,x
 rts
@mv: lda ed,x
 cmp #7
 bcc thr
 lda ebl,x
 beq @st
 dec ebl,x
 bne @go
@st: lda #0
 sta ebd,x
@go: lda ea,x
 clc
 adc #48             ; back towards the player (the column is 16 to the right of the angle)
 adc ebd,x
 and #127
 tay
 jsr step
 bcs @ok
 lda ebd,x           ; stuck: go round one side, then the other
 cmp #32
 beq @o
 lda #32
 bne @s
@o: lda #96
@s: sta ebd,x
 lda #30
 sta ebl,x
@ok: rts
thspit: dec etm,x
 bne @r
 jsr rand
 and #63
 ora #32
 sta ecd,x
 lda #2
 sta est,x
 lda ed,x
 cmp #9
 bcs @far
 lda #12
 jmp damage
@far: lda ERNG,x        ; biters have nothing to throw
 cmp #20
 bcc @r
 lda ehz,x
 sta ehz+6
 lda exl,x
 sta exl+6
 lda exh,x
 sta exh+6
 lda eyl,x
 sta eyl+6
 lda eyh,x
 sta eyh+6
 lda ea,x
 clc
 adc #48
 and #127
 sta ebd+6
 lda #7
 sta est+6
 lda #100
 sta etm+6
 lda #2
 jmp sound
@r: rts
thpain: dec etm,x
 bne @r
 lda #2
 sta est,x
@r: rts
thfall: dec etm,x
 bne @r
 lda #6
 sta est,x
@r: rts
thbolt: lda ed,x
 cmp #4
 bcs @fly
 lda #0
 sta est,x
 lda #9
 jmp damage
@fly: dec etm,x
 beq @gone
 ldy ebd,x
 jsr aimstep
 jsr find
 ldx ex
 bcc @gone
 jmp keep
@gone: lda #0
 sta est,x
 rts

; nx,ny = entity X moved one step along direction Y
aimstep: lda exl,x
 sta bxl
 asl a
 lda exh,x
 sta bxh
 adc #0
 sta ofx
 lda eyl,x
 sta byl
 asl a
 lda eyh,x
 sta byh
 adc #0
 sta ofy
 lda #0
 sta t0
 lda DX8,y
 bpl @p
 dec t0
@p: clc
 adc bxl
 sta nxl
 lda t0
 adc bxh
 sta nxh
 lda #0
 sta t0
 lda DY8,y
 bpl @q
 dec t0
@q: clc
 adc byl
 sta nyl
 lda t0
 adc byh
 sta nyh
 rts
; walk one step, sliding along walls; C clear when stuck
step: jsr aimstep
 jsr find
 bcs @ok
 lda nyl
 sta t2
 lda nyh
 sta t3
 lda byl
 sta nyl
 lda byh
 sta nyh
 jsr find
 bcs @ok
 lda t2
 sta nyl
 lda t3
 sta nyh
 lda bxl
 sta nxl
 lda bxh
 sta nxh
 jsr find
 bcs @ok
 ldx ex
 clc
 rts
@ok: ldx ex
keep: lda nxl
 sta exl,x
 lda nxh
 sta exh,x
 lda nyl
 sta eyl,x
 lda nyh
 sta eyh,x
 lda fcell             ; and the floor under it
 clc
 adc #<HGT
 sta p1
 lda fcell+1
 adc #>HGT
 sta p1+1
 ldy #0
 lda (p1),y
 sta ehz,x
 sec
 rts

damage: sta t0
 lda dead
 bne @r
 lda #12
 sta hurt
 lda hp
 sec
 sbc t0
 beq @d
 bcs @k
@d: lda #1
 sta dead
 lda #3
 sta mreq
 lda #0
@k: sta hp
 lda #3
 jmp sound
@r: rts

; ---- gun
fire: lda cool
 bne @r
 lda pad
 and #$80
 beq @r
 lda ammo
 beq @r
 dec ammo
 lda #26
 sta cool
 lda #5
 sta gunfr
 lda #3
 sta flash
 lda #0
 jsr sound
 lda #255
 sta best
 sta slot
 ldx #5
@l: lda est,x
 beq @n
 cmp #5
 bcs @n
 lda erh,x
 bne @n
 ldy ed,x
 lda SIZET,y
 tay
 lda erl,x
 sec
 sbc #128
 bpl @a
 eor #$FF
 clc
 adc #1
@a: cmp HALFW,y
 bcs @n
 jsr sees
 bcc @n
 lda ed,x
 cmp best
 bcs @n
 sta best
 stx slot
@n: dex
 bpl @l
 ldx slot
 bmi @r
 lda #3
 ldy best
 cpy #24
 bcs @w
 lda #6
@w: sta t0
 lda ehp,x
 sec
 sbc t0
 beq @kill
 bcc @kill
 sta ehp,x
 lda #4
 sta est,x
 lda #14
 sta etm,x
 lda #4
 jmp sound
@kill: lda #5
 sta est,x
 lda #30
 sta etm,x
 inc kills
 dec live
 lda ammo
 clc
 adc #5
 cmp #99
 bcc @am
 lda #99
@am: sta ammo
 lda #5
 jmp sound
@r: rts

; sound A: 0 shot 1 wake 2 spit 3 you are hit 4 creature hurt 5 creature dies
sound: stx t0
 tax
 lda SNV,x
 bmi @p
 ldy #20             ; the music leaves this channel alone meanwhile
 sty sfxt+3
 sta $400C
 lda SNP,x
 sta $400E
 lda #$08
 sta $400F
 bne @x
@p: ldy #24
 sty sfxt
 sta $4000
 lda SNS,x
 sta $4001
 lda SNP,x
 sta $4002
 lda SNH,x
 sta $4003
@x: ldx t0
 rts
SNV: .byte $02,$84,$03,$81,$82,$86
SNP: .byte $0B,$C0,$05,$F0,$90,$40
SNS: .byte 0,$9B,0,$A3,$93,$A2
SNH: .byte 0,$0A,0,$09,$09,$0A

; ---- drawing
draw: lda #B_SPR
 sta b8
 ora #$80
 sta $5114
 lda #$F8
 ldx #0
@c: sta $200,x
 sta $240,x
 sta $280,x
 sta $2C0,x
 inx
 inx
 inx
 inx
 cpx #64
 bne @c
 lda #0
 sta oamp
 sta mrh
 sta md
 lda #4
 sta ostep
 lda #64
 sta ocnt
 lda #129
 sta mbase
 ldx #0
 lda gunfr
 beq @g
 inx
@g: lda GUNB,x
 sta sb+3
 lda GUNL,x
 sta p1
 lda GUNH,x
 sta p1+1
 lda pad             ; the gun sways while you walk
 and #$0C
 beq @still
 inc bob
@still: lda bob
 lsr a
 lsr a
 and #7
 tay
 lda BOBX,y
 sta mrl
 sta gunx
 lda #176
 sta my
 jsr meta
 lda #124
 sta mrl
 lda #76
 sta my
 ldx #0
 lda gunfr
 beq @cg
 inx
@cg: lda CRL,x
 sta p1
 lda CRH,x
 sta p1+1
 jsr meta
 lda frame           ; every other frame fill from the far end, so crowded lines flicker evenly
 and #1
 beq @ev
 lda #252
 sta oamp
 sta ostep
@ev: ldx #6
 lda #0
@z: sta pick,x
 dex
 bpl @z
 sta slot
@s: ldy #255           ; nearest one not drawn yet
 lda #255
 sta best
 ldx #6
@f: lda est,x
 beq @fn
 lda pick,x
 bne @fn
 lda erl,x
 clc
 adc #64
 lda erh,x
 adc #0
 and #3
 beq @on
 cmp #1
 bne @fn
 lda erl,x
 bpl @on
 cmp #192
 bcc @fn
@on: lda ed,x
 cmp best
 bcs @fn
 sta best
 txa
 tay
@fn: dex
 bpl @f
 cpy #255
 beq @fl
 tya
 tax
 lda #1
 sta pick,x
 jsr one
 inc slot
 lda ocnt
 beq @r
 lda slot
 cmp #3
 bne @s
@fl: lda gunfr         ; muzzle flash last: it gives way to creatures, not the other way round
 beq @r
 lda frame
 and #1
 bne @r
 lda gunx
 sta mrl
 lda #0
 sta mrh
 sta md
 lda #129
 sta mbase
 lda #176
 sta my
 lda FLL
 sta p1
 lda FLH
 sta p1+1
 jmp meta
@r: rts

one: lda erl,x
 sta mrl
 lda erh,x
 sta mrh
 ldy ed,x
 sty md
 lda FOOT,y
 sta my
 lda SIZET,y
 sta t2
 lda est,x
 cmp #7
 bne @cr
 lda BOLTY,y
 sta my
 lda #100           ; Fireball / bolt sheets 100..104 (5 scales)
 clc
 adc t2
 bne @go
@cr: tay
 lda stf,y
 bpl @fr
 cpy #2
 bne @oth
 txa
 asl a
 asl a
 asl a
 clc
 adc frame
 lsr a
 lsr a
 lsr a
 and #3
 bpl @fr
@oth: lda etm,x
 cpy #3
 bne @fall
 cmp #9
 lda #5
 bcc @fr
 lda #4
 bne @fr
@fall: cmp #16
 lda #8
 bcc @fr
 lda #7
@fr: ldy t2
 clc
 adc mul10,y
 cpx #4             ; entities 0-3 first kind (sheets 0-49), 4-5 second kind (50-99)
 bcc @go
 clc
 adc #50
@go: pha
 lda ehz,x              ; stairs and ledges: feet move by height / distance
 sec
 sbc phz
 beq @lv
 ldy #0
 bcs @hi
 eor #$FF
 adc #1
 iny
@hi: sty t3
 sta t0
 ldy md
 lda FKZ,y
 sta t1
 lda #0
 ldy #8
 lsr t0
@m: bcc @m1
 clc
 adc t1
@m1: ror a
 ror t0
 dey
 bne @m
 lsr a
 ror t0
 lsr a
 ror t0
 lsr a
 ror t0
 tay
 beq @s
 lda #255
 sta t0
@s: lda t3
 bne @dn
 lda my
 sec
 sbc t0
 bcs @st
 lda #0
 beq @st
@dn: lda my
 clc
 adc t0
 bcs @cl
 cmp #215
 bcc @st
@cl: lda #215
@st: sta my
 lda t0                ; way above or below the picture: skip it
 cmp #250
 bcc @lv
 pla
 rts
@lv: pla
 tay
 lda MONL,y
 sta p1
 lda MONH,y
 sta p1+1
 tya
 asl a
 ldy slot
 sta sb,y
 lda slotb,y
 sta mbase
 jmp meta
stf: .byte 0,0,255,255,6,255,9
mul10: .byte 0,10,20,30,40
slotb: .byte 0,128,1

; columns of sprites at mrl/mrh (centre) and my (feet); each column hidden when a wall is nearer than md
meta: lda ocnt
 beq @r
 ldy #0
 lda (p1),y
 sta mc
 beq @r
 iny
@c: ldx #0
 lda (p1),y
 bpl @p
 dex
@p: clc
 adc mrl
 sta msx
 txa
 adc mrh
 and #3
 sta t1
 iny
 lda (p1),y
 sta mn
 iny
 lda t1
 bne @skip
 lda msx
 cmp #249
 bcs @skip
 adc angl
 sta t0
 lda angh
 adc #0
 lsr a
 ror t0
 lsr a
 ror t0
 lsr t0
 sty sy
 ldy t0
 lda (p3),y
 ldy sy
 cmp md
 bcc @skip
@s: lda (p1),y
 clc
 adc my
 cmp #161
 bcs @sn
 ldx oamp
 sta $200,x
 iny
 lda (p1),y
 clc
 adc mbase
 sta $201,x
 iny
 lda (p1),y
 sta $202,x
 iny
 lda msx
 sta $203,x
 txa
 clc
 adc ostep
 sta oamp
 dec ocnt
 beq @r
 dec mn
 bne @s
 beq @nc
@sn: iny
 iny
 iny
 dec mn
 bne @s
 beq @nc
@skip: tya
 ldx mn
 clc
 adc mul3,x
 tay
@nc: dec mc
 bne @c
@r: rts
mul3: .byte 0,3,6,9,12,15,18,21,24,27

; ---- status bar: one changed number at a time
hud: lda hq
 bne @r
 ldx #2
@l: lda hp,x
 cmp shown,x
 bne @go
 dex
 bpl @l
@r: rts
@go: sta shown,x
 ldy HUDX,x
 sty hqa
 ldy #0
 sty t1
@h: cmp #100
 bcc @t
 sbc #100
 inc t1
 bne @h
@t: cmp #10
 bcc @u
 sbc #10
 iny
 bne @t
@u: sta t3
 sty t2
 ldx #0
 ldy #0
@d: lda t1,x
 asl a
 asl a
 clc
 adc #200
 sta hqt,y
 adc #1
 sta hqt+1,y
 adc #1
 sta hqt+6,y
 adc #1
 sta hqt+7,y
 iny
 iny
 inx
 cpx #3
 bne @d
 lda #1
 sta hq
 rts
nmihud: lda #0
 sta hq
 lda #$23
 jsr @pg
 lda #$27
@pg: sta $2006
 pha
 lda hqa
 sta $2006
 ldx #0
@a: lda hqt,x
 sta $2007
 inx
 cpx #6
 bne @a
 pla
 sta $2006
 lda hqa
 ora #$20
 sta $2006
@b: lda hqt,x
 sta $2007
 inx
 cpx #12
 bne @b
 rts
