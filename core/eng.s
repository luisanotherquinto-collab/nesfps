; SLAGHEART - free-roaming engine. $6000 = view being built, $8000 = slice library, $A000 = position lists or streaming code
.zp b8, bA, nmif, frame, phase, page, exreq, scrx, colready, colnt, paldirty, mask
.zp pad, padp, padn, t0, t1, t2, t3, p0 2, p1 3, angl, angh, vel, velx, pc, cnt, wl, cb, ncol
.zp band, oamrdy, sb 4, vgx, vgy, ngx, ngy, fgx, fgy, fcell 2
.zp xl, xh, yl, yh, nxl, nxh, nyl, nyh, cell 2, ncell 2, dxl, dxh, dyl, dyh, steps, blocked
.zp ofx, ofy, ohi, nbx, nby, ocl, wsh
.bss palbuf 32
NTB = $6000
EXB = $6300
CDEP = $6600
CNT = $6620
CEX = $6640
reset:
 sei
 cld
 ldx #$FF
 txs
 inx
 stx $2000
 stx $2001
 stx $4010
 lda #$40
 sta $4017
@v1: bit $2002
 bpl @v1
 txa
@clr: sta $00,x
 sta $100,x
 sta $200,x
 sta $300,x
 sta $400,x
 sta $500,x
 sta $600,x
 sta $700,x
 inx
 bne @clr
 lda #$F8
@oa: sta $200,x
 inx
 bne @oa
@v2: bit $2002
 bpl @v2
 lda #3
 sta $5100
 sta $5101
 lda #2
 sta $5102
 lda #1
 sta $5103
 lda #0
 sta $5113
 sta $5200
 sta $5204
 sta $5130
 lda #$80+B_DAT
 sta $5116
 lda #$80+B_MAIN
 sta $5117
 jsr titles
 lda #$FF
 sta phase
 lda #STARTX
 sta xh
 lda #STARTY
 sta yh
 lda #<STARTA
 sta angl
 lda #>STARTA
 sta angh
 ldx #15
@p: lda PALS,x
 sta palbuf,x
 lda SPALS,x
 sta palbuf+16,x
 dex
 bpl @p
 lda xh
 sta nxh
 sta ofx
 lda yh
 sta nyh
 sta ofy
 lda #0
 sta nxl
 sta nyl
 jsr find
 lda fcell
 sta ncell
 sta cell
 lda fcell+1
 sta ncell+1
 sta cell+1
 lda fgx
 sta vgx
 lda fgy
 sta vgy
 jsr build
 jsr initgame
 lda #2          ; first picture goes up with the screen off
 sta $5104
 lda #$44
 sta $5105
 lda #0
 jsr both
 lda #4
 jsr both
 lda #$80+B_EXC
 sta $5115
 jsr $A000
 ldx #0
@h: lda HUDEX,x
 sta $5EC0,x
 inx
 bne @h
 lda #1
 sta $5104
 lda cb
 sta wl
 lda #1
 sta paldirty
 lda #$18        ; background and sprites, left 8 pixels hidden
 sta mask
 lda angl
 sta scrx
 lda #$A0
 sta $2000
 lda #2
 sta mreq
 cli
main: jsr waitn
 jsr readpad
 lda dead
 beq @alive
 jsr tick
 lda padn
 and #$90
 beq main
 lda #$53
 sta AGAIN
 lda #$4C
 sta AGAIN+1
 jmp reset
@alive: jsr turn
 jsr column
 jsr tick
 lda phase
 cmp #$FF
 bne main
 jsr walk
 jmp main

both: ora #$20
 sta $2006
 lda #0
 sta $2006
 lda #$80+B_NTC
 sta $5115
 jsr NTC0
 jsr NTC1
 jsr NTC2
 jsr NTC3
 jsr NTC4
 ldx #0
@h: lda HUDNT,x
 sta $2007
 inx
 bne @h
 rts

waitn: lda #0
 sta nmif
@w: lda nmif
 beq @w
 rts
readpad: lda pad
 sta padp
 ldx #1
 stx $4016
 dex
 stx $4016
 ldx #8
@l: lda $4016
 and #3
 cmp #1
 rol t1
 dex
 bne @l
 lda t1
 sta pad
 eor padp
 and pad
 sta padn
 rts

; ---- turning: speeds up to 5 px a frame, B held = strafe instead
turn: lda pad
 and #$40
 bne @slow
 lda pad
 and #1
 beq @nr
 lda vel
 bmi @z
 cmp #5
 bcs @go
 inc vel
 bne @go
@nr: lda pad
 and #2
 beq @slow
 lda vel
 beq @dn
 bpl @z
 cmp #$FC
 bcc @go
@dn: dec vel
 jmp @go
@z: lda #0
 sta vel
 beq @go
@slow: lda vel
 beq @go
 bmi @up
 dec vel
 jmp @go
@up: inc vel
@go: ldx #0
 lda vel
 bpl @p
 dex
@p: clc
 adc angl
 sta angl
 txa
 adc angh
 and #3
 sta angh
 lda angl
 sta scrx
 rts

; pan column of angle A(high) t0(low): (angle >> 3) + 1
pcol: lsr a
 ror t0
 lsr a
 ror t0
 lsr t0
 inc t0
 lda t0
 and #127
 rts

; ---- bring one missing column in from the side, per frame
column: lda colready
 bne @r
 lda angl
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
COLCOPY
 lda pc
 and #31
 sta ncol
 lda #1
 sta colready
@r: rts

; list of position X:A -> p0, bank at $A000
posptr: sta t0
 stx t1
 and #31
 ora #$A0
 sta p0+1
 lda #0
 sta p0
 lda t0
 lsr t1
 ror a
 lsr t1
 ror a
 lsr a
 lsr a
 lsr a
 clc
 adc #B_POS
 sta bA
 ora #$80
 sta $5115
 rts
; slice of pan column pc -> its bank at $8000, X = index
slice: ldy pc
 lda (p0),y
 tax
 tya
 ora #$80
 tay
 lda (p0),y
 sta b8
 ora #$80
 sta $5114
 rts

; ---- assemble the 32 columns for `cell`, facing where we will be when it appears
build: lda vel
 asl a
 sta t2
 asl a
 clc
 adc t2          ; 6 frames ahead
 ldx #0
 cmp #0
 bpl @p
 dex
@p: clc
 adc angl
 sta t0
 txa
 adc angh
 and #3
 jsr pcol
 sta cb
 sta pc
 lda ncell
 ldx ncell+1
 jsr posptr
 lda #32
 sta cnt
@l: jsr slice
 lda pc
 and #31
 tay
VIEWCOPY
 lda SDEP,x
 sta CDEP,y
 inc pc
 lda pc
 and #127
 sta pc
 dec cnt
 beq @e
 jmp @l
@e: rts

; ---- walking: one grid step per new view, sliding along walls
walk: lda #0
 sta blocked
 lda angl
 sta t0
 lda angh
 jsr pcol
 sec
 sbc #1
 and #127
 tax
 lda pad
 and #8
 bne @mv
 txa
 clc
 adc #64
 and #127
 tax
 lda pad
 and #4
 bne @mv
 lda pad
 and #$40
 beq @r
 txa             ; X is facing + half a turn
 sec
 sbc #32
 and #127
 tax
 lda pad
 and #1
 bne @mv
 txa
 clc
 adc #64
 and #127
 tax
 lda pad
 and #2
 bne @mv
@r: rts
@mv: lda vgx         ; the cell we stand in: find checks its walls
 sta ofx
 lda vgy
 sta ofy
 lda DXL,x
 clc
 adc xl
 sta nxl
 lda DXH,x
 adc xh
 sta nxh
 lda DYL,x
 clc
 adc yl
 sta nyl
 lda DYH,x
 adc yh
 sta nyh
 jsr find
 bcs @ok
 inc blocked
 lda nyl         ; slide along x
 sta t2
 lda nyh
 sta t3
 lda yl
 sta nyl
 lda yh
 sta nyh
 jsr find
 bcs @ok
 lda t2          ; slide along y
 sta nyl
 lda t3
 sta nyh
 lda xl
 sta nxl
 lda xh
 sta nxh
 jsr find
 bcs @ok
 rts
@ok: lda nxl
 sta xl
 lda nxh
 sta xh
 lda nyl
 sta yl
 lda nyh
 sta yh
 lda fcell
 cmp cell
 bne @new
 lda fcell+1
 cmp cell+1
 beq @same
@new: lda fcell
 sta ncell
 lda fcell+1
 sta ncell+1
 lda fgx
 sta ngx
 lda fgy
 sta ngy
 jsr build
 inc steps
 lda #0
 sta phase
@same: rts

; ---- grid. 32 x 32 blocks of 8 x 8 cells: $8000 block map, $8400 cell low bytes, $9200 cell high bytes
; high byte = walls << 4 (1 +x, 2 +y, 4 -x, 8 -y) | 4 when it has jumps | position index >> 8, $FF = nothing there
; cell X,A(y) -> fcell, A = raw high byte, C set when it exists. Bank B_GRD must be at $8000
cellat: sta t0
 and #$F8
 sta p1
 lda #0
 asl p1
 rol a
 asl p1
 rol a
 ora #$80
 sta p1+1
 txa
 lsr a
 lsr a
 lsr a
 tay
 lda (p1),y
 beq @no
 sec
 sbc #1
 sta p1
 lda #0
 lsr p1
 ror a
 lsr p1
 ror a
 sta p1+2
 lda p1
 clc
 adc #$84
 sta p1+1
 lda t0
 and #7
 asl a
 asl a
 asl a
 ora p1+2
 sta p1
 txa
 and #7
 tay
 lda (p1),y
 sta fcell
 lda p1+1
 clc
 adc #$0E
 sta p1+1
 lda (p1),y
 cmp #$FF
 beq @no
 pha
 and #3
 sta fcell+1
 pla
 sec
 rts
@no: clc
 rts

; nx,ny (rounded) reached from cell ofx,ofy -> fgx,fgy,fcell; C set when you can go there
find: lda #$80+B_GRD
 sta $5114
 lda nxl
 asl a
 lda nxh
 adc #0
 sta fgx
 lda nyl
 asl a
 lda nyh
 adc #0
 sta fgy
 ldx ofx
 lda ofy
 jsr cellat
 bcc @no
 sta ohi
 lda fcell
 sta ocl
 ldy #0               ; wall bits this step has to cross
 lda fgx
 sec
 sbc ofx
 beq @x0
 ldy #$10
 cmp #$80            ; -1 is 255 even at column 0
 bcc @x0
 ldy #$40
@x0: sty nbx
 ldy #0
 lda fgy
 sec
 sbc ofy
 beq @y0
 ldy #$20
 cmp #$80
 bcc @y0
 ldy #$80
@y0: sty nby
 tya
 beq @one
 lda nbx
 beq @one
 and ohi              ; diagonal: round either corner
 bne @b
 ldx fgx
 lda ofy
 jsr cellat
 bcc @b
 and nby
 beq @land
@b: lda ohi
 and nby
 bne @no
 ldx ofx
 lda fgy
 jsr cellat
 bcc @no
 and nbx
 bne @no
 beq @land
@one: lda nbx
 ora nby
 beq @land
 sta wsh
 and ohi
 bne @warp
@land: ldx fgx
 lda fgy
 jmp cellat
@no: clc
 rts
@warp: lda ohi        ; a wall here may be a stair to the floor above, a lift or a teleporter
 and #4
 beq @no
 ldy #NWARP
@w: dey
 cpy #255
 beq @no
 lda WPL,y
 cmp ocl
 bne @w
 lda ohi
 and #3
 ora wsh
 cmp WPH,y
 bne @w
 lda WPX,y
 clc
 adc nxh
 sta nxh
 lda WPY,y
 clc
 adc nyh
 sta nyh
 lda fgx
 clc
 adc WPX,y
 sta fgx
 lda fgy
 clc
 adc WPY,y
 sta fgy
 jmp @land

; ---- interrupts
irq: pha
 txa
 pha
 tya
 pha
 lda $5204
 ldx band
 cpx #2
 bcs @low
 ldy #10             ; the new graphics zone must land just after the line has been drawn
@wt: dey
 bne @wt
 lda bzone,x
 sta $5130
 lda bnext,x
 sta $5203
 inc band
 jmp @x
@low: lda $2002
 lda #0
 sta $2005
 sta $2005
 lda oamrdy          ; sprite banks change here, where no sprites are on screen
 cmp #1
 bne @nb
 sta $5130
 lda sb
 sta $5120
 ora #1
 sta $5121
 lda sb+1
 sta $5122
 ora #1
 sta $5123
 lda sb+2
 sta $5124
 ora #1
 sta $5125
 lda sb+3
 sta $5126
 ora #1
 sta $5127
 lda #0
 sta $5130
 lda #2
 sta oamrdy
@nb: lda exreq
 beq @c
 lda #0
 sta exreq
 sta colready
 lda #$80+B_EXC
 sta $5115
 jsr $A000
 lda bA
 ora #$80
 sta $5115
 jmp @x
@c: lda colready
 cmp #1
 bne @x
 ldy ncol
EXCOL
 lda #2
 sta colready
 lda #1
 sta colnt
@x: pla
 tay
 pla
 tax
 pla
 rti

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
@nod:
 lda $2002
 lda #$44
 sta $5105
 ldx phase
 cpx #5
 bcs @nostr
 lda #$A0
 sta $2000
 lda #$80+B_NTC
 sta $5115
 lda page
 eor #4
 ora nthi,x
 sta $2006
 lda ntlo,x
 sta $2006
 jsr chunk
 lda bA
 ora #$80
 sta $5115
 inc phase
 lda phase
 cmp #5
 bne @col
 lda #1
 sta exreq
 bne @col
@nostr: bne @idle
 lda #$FF        ; phase 5: show the new view
 sta phase
 lda page
 eor #4
 sta page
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
 lda #0
 sta colnt
 sta colready
@idle: lda paldirty
 bne @dopal
 lda colnt
 bne @col
 lda hq
 beq @tail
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
@pl: lda palbuf,x
 sta $2007
 inx
 cpx #32
 bne @pl
@col: lda colnt
 beq @tail
 lda #$A4
 sta $2000
 lda page
 ora #$20
 sta $2006
 lda ncol
 sta $2006
NTCOL
 lda #0
 sta colnt
 sta colready
@tail: lda mask
 sta $2001
 lda #0
 ldx page
 beq @p0
 lda #$55
@p0: sta $5105
 lda #0
 sta $2006
 sta $2006
 lda scrx
 sta $2005
 lda #0
 sta $2005
 lda #$A0
 sta $2000
 lda #0
 sta band
 sta $5130
 lda #SPLIT1
 sta $5203
 lda #$80
 sta $5204
nmiend: inc frame
 lda #1
 sta nmif
 lda #$80+B_MUS
 sta $5115
 jsr $A000
musend: lda bA
 ora #$80
 sta $5115
 pla
 tay
 pla
 tax
 pla
 rti
chunk: lda chlo,x
 sta p2
 lda chhi,x
 sta p2+1
 jmp (p2)
.zp p2 2
bzone: .byte 2,3
bnext: .byte SPLIT2,176
nthi: .byte $20,$20,$21,$21,$22
ntlo: .byte 0,141,$1A,$A7,$34
chlo: .byte <NTC0,<NTC1,<NTC2,<NTC3,<NTC4
chhi: .byte >NTC0,>NTC1,>NTC2,>NTC3,>NTC4
