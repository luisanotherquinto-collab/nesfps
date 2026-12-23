; ==== deathmatch de pantalla dividida: dos vistas de 88 lineas, un control por jugador.
; Los renglones "%take archivo inicio | fin" traen rutinas del motor de un jugador tal como estan alla.
; Filas de la pantalla: 0-10 jugador 1, 11 separador, 12-22 jugador 2, 23-29 barra
.zp b8, bA, nmif, frame, phase, exreq, paldirty, mask, own, prio, pl, oth, drw, over
.zp t0, t1, t2, t3, p0 2, p1 3, pc, cnt, band, oamrdy, sb 4, ofx, ofy, ohi, nbx, nby, ocl, wsh, fgx, fgy, fcell 2, nxl, nxh, nyl, nyh, steps, blocked, scrx
; --- lo de cada jugador: se copia aqui cuando le toca su turno (28 bytes, en este orden)
.zp pad, padp, padn, angl, angh, vel, wl, cb, vgx, vgy, ngx, ngy, cell 2, ncell 2, xl, xh, yl, yh, cool, gunfr, bob, gunx, sk0, sk1, sk2, sk3
; --- lo que se ve de los dos a la vez
.zp padr 2, pg 2, scr 2, scrB, mskA, mskB, colr 2, colnt 2, ncol 2, flp 2, hpa 2, fra 2, dea 2, hua 2, rsp 2, fac 2, stp 2, fgn 2, wnt 2
.bss palbuf 32, ct0 28, ct1 28
NTB = $6000
EXB = $6300
CDEP = $6600
MAGIC = $67F0
CTX = pad
; ---- arranque
%take eng.s reset: |  lda #$FF\n sta phase
 lda #$FF
 sta phase
 ldx #15
@p: lda PALS,x
 sta palbuf,x
 lda SPALS,x
 sta palbuf+16,x
 dex
 bpl @p
 lda #$5A
 sta rng
 lda #$0F
 sta $4015
 lda #$08
 sta $4001
 sta $4005
 lda #$FF
 ldx #3
@sh: sta shown,x
 dex
 bpl @sh
 lda #2
 sta $5104
 lda #$44
 sta $5105
 lda #0
 sta pl
@each: lda pl
 sta own
 eor #1
 sta oth
 ldx #27
 lda #0
@z: sta CTX,x
 dex
 bpl @z
 ldx pl
 lda #100
 sta hpa,x
 txa
 jsr place
 jsr build
 lda cb
 sta wl
 lda ncell
 sta cell
 lda ncell+1
 sta cell+1
 lda ngx
 sta vgx
 lda ngy
 sta vgy
 lda angl
 ldx pl
 sta scr,x
 jsr share
 lda #0
 jsr both
 lda #4
 jsr both
 lda #$80+B_EXC
 sta $5115
 lda own
 bne @e1
 jsr $A000
 jmp @e
@e1: jsr EXC1
@e: jsr swapout
 inc pl
 lda pl
 cmp #2
 bne @each
 lda #$23                ; barra y separador en las dos paginas
 jsr bars
 lda #$27
 jsr bars
 ldx #0
@h: lda HUDEX,x
 sta $5EE0,x
 inx
 cpx #224
 bne @h
 lda #63
 ldx #31
@s: sta $5D60,x
 dex
 bpl @s
 lda #1
 sta $5104
 sta paldirty
 lda #$18
 sta mask
 sta mskA
 sta mskB
 lda scr+1
 sta scrB
 lda #$A0
 sta $2000
 lda #2
 sta mreq
 cli
; ---- vuelta principal
main: jsr waitn
 jsr readpads
 lda over
 beq @play
 inc over                 ; termino: los dos quietos; start empieza otra
 bne @w
 dec over
@w: lda over
 cmp #90
 bcc main
 lda padr
 ora padr+1
 and #$10
 beq main
 lda #$53
 sta MAGIC
 lda #$4C
 sta MAGIC+1
 sei
 jmp reset
@play: lda #0
 sta drw
 lda oamrdy
 bne @nd
 inc drw
 jsr clearoam
@nd: lda frame             ; se turnan quien va primero
 and #1
 sta pl
 jsr player
 lda pl
 eor #1
 sta pl
 jsr player
 lda drw
 beq @nr
 lda #1
 sta oamrdy
@nr: jsr hud
 jmp main

swapin: ldx #27
 lda pl
 bne @b
@a: lda ct0,x
 sta CTX,x
 dex
 bpl @a
 rts
@b: lda ct1,x
 sta CTX,x
 dex
 bpl @b
 rts
swapout: ldx #27
 lda pl
 bne @b
@a: lda CTX,x
 sta ct0,x
 dex
 bpl @a
 rts
@b: lda CTX,x
 sta ct1,x
 dex
 bpl @b
 rts

; posicion del jugador pl, para que el otro lo vea
share: ldx pl
 lda xl
 sta exl,x
 lda xh
 sta exh,x
 lda yl
 sta eyl,x
 lda yh
 sta eyh,x
 lda angl
 sta t0
 lda angh
 lsr a
 ror t0
 lsr a
 ror t0
 lsr t0
 lda t0
 sta fac,x
 rts

; ---- turno de un jugador
player: jsr swapin
 lda pl
 eor #1
 sta oth
 ldx pl
 lda flp,x                ; la vista nueva ya esta en pantalla
 beq @nf
 lda #0
 sta flp,x
 lda cb
 sta wl
 lda ncell
 sta cell
 lda ncell+1
 sta cell+1
 lda ngx
 sta vgx
 lda ngy
 sta vgy
@nf: lda pad
 sta padp
 lda padr,x
 sta pad
 eor padp
 and pad
 sta padn
 lda hua,x
 beq @nh
 dec hua,x
@nh: lda fgn,x
 beq @ng
 dec fgn,x
@ng: lda cool
 beq @nc
 dec cool
@nc: lda gunfr
 beq @nx
 dec gunfr
@nx: lda dea,x
 beq @alive
 lda #0
 sta pad
 lda rsp,x
 beq @resp
 dec rsp,x
 jmp @see
@resp: lda phase
 cmp #$FF
 bne @see
 jsr respawn
 jmp @see
@alive: jsr turn
 jsr column
@see: jsr prep
 ldx oth
 stx ex
 jsr project
 ldx pl
 lda dea,x
 bne @nofire
 jsr fire
@nofire: lda drw
 beq @nd
 jsr view
@nd: ldx pl
 lda angl
 sta scr,x
 lda dea,x                ; caminar, si la otra vista no esta subiendo
 bne @done
 lda #0
 sta wnt,x
 lda pad
 and #$0C
 bne @want
 lda pad
 and #$40
 beq @still
 lda pad
 and #3
 beq @still
@want: inc wnt,x
 inc stp,x
 lda phase
 cmp #$FF
 bne @done
 cpx prio
 beq @go
 ldy oth
 lda wnt,y
 bne @done
@go: jsr walk
 jmp @done
@still: lda #0
 sta stp,x
@done: ldx pl
 ldy #$18                 ; rojo al recibir un golpe y al morir
 lda hua,x
 beq @m1
 ldy #$38
@m1: lda dea,x
 beq @m2
 ldy #$38
@m2: txa
 bne @mb
 sty mskA
 beq @ms
@mb: sty mskB
@ms: jsr share
 jmp swapout

; altura y distancias desde donde se va a ver el siguiente cuadro
prep: lda cell
 sta dc
 lda cell+1
 sta dc+1
 lda vgx
 sta dgx
 lda vgy
 sta dgy
 lda phase
 cmp #3
 bne @v
 lda own
 cmp pl
 bne @v
 lda ncell
 sta dc
 lda ncell+1
 sta dc+1
 lda ngx
 sta dgx
 lda ngy
 sta dgy
@v: lda dc
 clc
 adc #<HGT
 sta p3
 lda dc+1
 adc #>HGT
 sta p3+1
 ldy #0
 lda (p3),y
 sta phz
 ldx pl                   ; mis pies
 lda cell
 clc
 adc #<HGT
 sta p3
 lda cell+1
 adc #>HGT
 sta p3+1
 lda (p3),y
 sta ehz,x
 lda dc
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
 rts

; aparece en el punto A: posicion, angulo y celda
place: tax
 lda SPX,x
 sta xh
 sta nxh
 sta ofx
 lda SPY,x
 sta yh
 sta nyh
 sta ofy
 lda SPA,x
 sta angl
 lda SPB,x
 sta angh
 lda #0
 sta xl
 sta yl
 sta nxl
 sta nyl
 sta vel
 jsr find
 lda fcell
 sta ncell
 lda fcell+1
 sta ncell+1
 lda fgx
 sta ngx
 lda fgy
 sta ngy
 rts
respawn: jsr rand
@m: cmp #NSP
 bcc @in
 sbc #NSP
 bcs @m
@in: sta t3
 lda #NSP
 sta t2
@t: ldx t3                ; que no caiga junto al otro
 ldy oth
 lda SPX,x
 sec
 sbc exh,y
 bcs @a
 eor #$FF
 adc #1
@a: cmp #6
 bcs @ok
 lda SPY,x
 sec
 sbc eyh,y
 bcs @b
 eor #$FF
 adc #1
@b: cmp #6
 bcs @ok
 inc t3
 lda t3
 cmp #NSP
 bcc @c
 lda #0
 sta t3
@c: dec t2
 bne @t
@ok: lda t3
 jsr place
 jsr build
 ldx pl
 stx own
 lda #0
 sta phase
 sta dea,x
 sta hua,x
 sta cool
 lda #100
 sta hpa,x
 rts

readpads: ldx #1
 stx $4016
 dex
 stx $4016
 ldx #8
@l: lda $4016
 and #3
 cmp #1
 rol t1
 lda $4017
 and #3
 cmp #1
 rol t2
 dex
 bne @l
 lda t1
 sta padr
 lda t2
 sta padr+1
 rts

; ---- subir la vista entera del jugador own a la pagina A
both: ldy own
 beq @o
 ora #1
@o: ora #$20
 sta $2006
 lda own
 beq @l
 lda #$80
@l: sta $2006
 lda #$80+B_NTC
 sta $5115
 jsr NTC0
 jsr NTC1
 jmp NTC2
bars: sta t0
 and #$FC
 ora #1
 sta $2006
 lda #$60
 sta $2006
 lda #SEPT
 ldx #32
@s: sta $2007
 dex
 bne @s
 lda t0
 and #$FC
 ora #2
 sta $2006
 lda #$E0
 sta $2006
@h: lda HUDNT,x
 sta $2007
 inx
 cpx #224
 bne @h
 rts

%take eng.s waitn: | ; ---- turning
%take eng.s turn: | ; ---- bring one
; ---- columna nueva por la orilla: una por cuadro y por jugador
column: ldx pl
 lda colr,x
 bne @r
 lda phase
 cmp #3
 bne @k
 lda own
 cmp pl
 beq @r
@k: lda angl
 sta t0
 lda angh
 jsr pcol
 sec
 sbc wl
 and #127
 beq @r
 cmp #64
 bcs @left
 lda wl
 clc
 adc #32
 and #127
 sta pc
 inc wl
 jmp @go
@left: dec wl
 lda wl
 and #127
 sta pc
@go: lda wl
 and #127
 sta wl
 lda cell
 ldx cell+1
 jsr posptr
 jsr slice
 lda pl
 bne @b
COLCOPY0
 jmp @e
@b:
COLCOPY1
@e: ldx pl
 lda pc
 and #31
 sta ncol,x
 lda #1
 sta colr,x
@r: rts
%take eng.s ; list of position X:A | ; ---- interrupts

; ---- escopeta: pega si el otro esta en la mira y sin pared de por medio
fire: lda cool
 bne @r
 lda pad
 and #$80
 beq @r
 lda #26
 sta cool
 lda #5
 sta gunfr
 ldx pl
 lda #8
 sta fgn,x
 lda #0
 jsr sound
 ldx oth
 lda dea,x
 bne @r
 lda erh,x
 bne @r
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
 bcs @r
 jsr sees
 bcc @r
 lda ed,x                 ; de cerca 60, a media distancia 34, lejos 20
 ldy #60
 cmp #24
 bcc @h
 ldy #34
 cmp #56
 bcc @h
 ldy #20
@h: sty t0
 lda #14
 sta hua,x
 lda hpa,x
 sec
 sbc t0
 beq @kill
 bcc @kill
 sta hpa,x
 lda #3
 jmp sound
@kill: lda #0
 sta hpa,x
 lda #1
 sta dea,x
 lda #130
 sta rsp,x
 ldy pl
 lda fra,y
 clc
 adc #1
 sta fra,y
 cmp #FRAGS
 bcc @s
 lda #1
 sta over
 lda #3
 sta mreq
 iny
 sty msg
 rts
@s: lda #5
 jmp sound
@r: rts
%take combat.s ; sound A: | ; ---- drawing
%take combat.s rand: | tick:
%take combat.s ; ---- entity X -> screen x | ; ---- thinking

; ---- dibujar
clearoam: lda #B_SPR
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
 lda #4
 sta ostep
 lda #64
 sta ocnt
 rts
; lo que ve el jugador pl: arma, mira y el otro
view: lda #B_SPR
 sta b8
 ora #$80
 sta $5114
 ldy pl
 lda voffs,y
 sta voff
 tya
 asl a
 sta slot
 lda #0
 sta mrh
 sta md
 ldx dea,y
 bne @other               ; muerto: sin arma
 ldy slot
 lda slotb+1,y
 sta mbase
 ldx #0
 lda gunfr
 beq @g
 inx
@g: lda GUNB,x
 sta sb+1,y
 lda GUNL,x
 sta p1
 lda GUNH,x
 sta p1+1
 lda pad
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
 lda #128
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
 lda gunfr
 beq @other
 lda gunx
 sta mrl
 lda #128
 sta my
 lda FLL
 sta p1
 lda FLH
 sta p1+1
 jsr meta
@other: ldx oth
 lda erl,x                ; fuera de la pantalla?
 clc
 adc #64
 lda erh,x
 adc #0
 and #3
 beq @on
 cmp #1
 bne @r
 lda erl,x
 bpl @on
 cmp #192
 bcc @r
@on: lda erl,x
 sta mrl
 lda erh,x
 sta mrh
 ldy ed,x
 sty md
 lda FOOT,y
 sta my
 lda SIZET,y
 sta t2
 lda dea,x
 beq @up
 lda rsp,x
 ldy #18
 cmp #112
 bcs @fr
 iny
 bne @fr
@up: ldy #17
 lda hua,x
 cmp #6
 bcs @fr
 lda ea,x                 ; 0 = me mira, y sigue hacia mi derecha
 sec
 sbc fac,x
 clc
 adc #56                  ; -16 de la columna, +64 media vuelta, +8 redondeo
 lsr a
 lsr a
 lsr a
 lsr a
 and #7
 tay
 lda fgn,x
 beq @wk
 cpy #0
 bne @wk
 ldy #16
 bne @fr
@wk: lda stp,x
 and #8
 beq @fr
 tya
 clc
 adc #8
 tay
@fr: tya                  ; 0-9 en la primera mitad de las hojas, 10-19 en la segunda
 ldy t2
 cmp #10
 bcc @lo
 clc
 adc #40
@lo: clc
 adc mul10,y
 jmp body
@r: rts
body:
%take combat.s @go: pha | stf: .byte
mul10: .byte 0,10,20,30,40
slotb: .byte 0,128,1,129
voffs: .byte 216,56
.zp voff, msg
%take combat.s ; columns of sprites at | ; ---- status bar
%take combat.s hud: lda hq | ; --fin--
; en la barra: WINNER y LOSER en vez de PLAYER 1 y PLAYER 2
nmimsg: ldy #0
 lda msg
 cmp #1
 beq @a
 ldy #16
@a: lda #0
 sta msg
 lda #$23
 jsr @pg
 tya
 sec
 sbc #16
 tay
 lda #$27
@pg: pha
 sta $2006
 lda #$84
 sta $2006
 ldx #8
@b: lda MSGT,y
 sta $2007
 iny
 dex
 bne @b
 pla
 sta $2006
 lda #$94
 sta $2006
 ldx #8
@c: lda MSGT,y
 sta $2007
 iny
 dex
 bne @c
 rts

; ---- interrupciones: franjas de graficos de cada vista, separador y barra
irq: pha
 txa
 pha
 tya
 pha
 lda $5204
 ldx band
 ldy bzone,x
 beq @low
 ldx #10                  ; el cambio cae justo al terminar de dibujar la linea
@wt: dex
 bne @wt
 nop
 sty $5130
 ldx band
 lda bnext,x
 sta $5203
 inc band
 jmp @x
@low: cpx #2
 bne @bar
 sty $5130
 lda pg+1
 beq @p0
 lda #$55
@p0: sta $5105
 lda $2002
 lda scrB
 sta $2005
 sty $2005
 lda maskB
 sta $2001
 lda bnext+2
 sta $5203
 inc band
 jmp @x
@bar: lda $2002
 lda #0
 sta $2005
 sta $2005
 lda #$18
 sta $2001
%take eng.s  lda oamrdy          ; sprite | @nb: lda exreq
@nb: lda exreq
 beq @c
 lda #0
 sta exreq
 ldx own
 sta colr,x
 lda #$80+B_EXC
 sta $5115
 txa
 bne @x1
 jsr $A000
 jmp @xd
@x1: jsr EXC1
@xd: lda bA
 ora #$80
 sta $5115
@c: lda colr
 cmp #1
 bne @c1
 ldy ncol
EXCOL0
 lda #2
 sta colr
 lda #1
 sta colnt
@c1: lda colr+1
 cmp #1
 bne @x
 ldy ncol+1
EXCOL1
 lda #2
 sta colr+1
 lda #1
 sta colnt+1
@x: pla
 tay
 pla
 tax
 pla
 rti
.zp maskB

nmi: pha
 txa
 pha
 tya
 pha
 lda ontitle
 beq @game
 jmp nmititle
@game: lda oamrdy
 cmp #2
 bne @nod
 lda #0
 sta $2003
 lda #2
 sta $4014
 lda #0
 sta oamrdy
@nod: lda $2002
 lda #$44
 sta $5105
 lda #$A0
 sta $2000
 ldy own
 ldx phase
 cpx #3
 bcs @nostr
 lda #$80+B_NTC
 sta $5115
 lda pg,y
 eor #4
 cpy #1
 bcc @o0
 inx
 inx
 inx
@o0: ora nthi,x
 sta $2006
 lda ntlo,x
 sta $2006
 ldx phase
 jsr chunk
 lda bA
 ora #$80
 sta $5115
 inc phase
 lda phase
 cmp #3
 bne @col
 lda #1
 sta exreq
 bne @col
@nostr: bne @idle
 lda pg,y                 ; fase 3: se muestra la vista nueva
 eor #4
 sta pg,y
 lda #1
 sta flp,y
 lda #0
 sta colr,y
 sta colnt,y
 tya
 eor #1
 sta prio
 lda #$FF
 sta phase
@idle: lda paldirty
 bne @dopal
 lda msg
 beq @nm
 jsr nmimsg
 jmp @tail
@nm: lda hq
 beq @col
 jsr nmihud
 jmp @tail
@dopal:
 lda #0
 sta paldirty
 lda #$3F
 sta $2006
 lda #0
 sta $2006
 tax
@plt: lda palbuf,x
 sta $2007
 inx
 cpx #32
 bne @plt
@col: lda #$A4
 sta $2000
 lda colnt
 beq @k1
 lda pg
 ora #$20
 sta $2006
 lda ncol
 sta $2006
NTCOL0
 lda #0
 sta colnt
 sta colr
@k1: lda colnt+1
 beq @tail
 lda pg+1
 ora #$21
 sta $2006
 lda ncol+1
 ora #$80
 sta $2006
NTCOL1
 lda #0
 sta colnt+1
 sta colr+1
@tail: lda mskA
 sta $2001
 lda #0
 ldx pg
 beq @p0
 lda #$55
@p0: sta $5105
 lda #0
 sta $2006
 sta $2006
 lda scr
 sta $2005
 lda #0
 sta $2005
 lda #$A0
 sta $2000
 lda scr+1
 sta scrB
 lda mskB
 sta maskB
 lda #0
 sta band
 sta $5130
 lda bnext+5
 sta $5203
 lda #$80
 sta $5204
%take eng.s nmiend: inc | chunk: lda
chunk: lda chlo,x
 sta p2
 lda chhi,x
 sta p2+1
 jmp (p2)
.zp p2 2
bzone: .byte 2,3,0,2,3,0
bnext: .byte SPLIT2,88,96+SPLIT1,96+SPLIT2,184,SPLIT1
nthi: .byte $20,$20,$20,$21,$21,$22
ntlo: .byte 0,118,236,$80,246,108
chlo: .byte <NTC0,<NTC1,<NTC2
chhi: .byte >NTC0,>NTC1,>NTC2
; variables del combate que piden las rutinas traidas
.zp p3 2, dc 2, dgx, dgy, m0, m1, m2, m3, mf, sh, ex, mrl, mrh, my, md, mbase, mc, mn, msx, sy, oamp, ostep, ocnt, rng, slot, hq, hqa, phz
.bss exl 2, exh 2, eyl 2, eyh 2, erl 2, erh 2, ed 2, ea 2, ehz 2, shown 4, hqt 12
