; Title, game over and ending: text of 40 columns in 320A mode and eight ships that cross the screen, as in the ending of the
; C64. In bank 11, after the player of the music; the texts and drawings are made by tool/screens.py. There are no interrupts here.
.setcpu "6502"
.include "screens.inc"
BACKGRND=$20
MSTAT=$28
DPPH=$2C
DPPL=$30
CHBASE=$34
OFFSET=$38
CTRL=$3C
INPTCTRL=$01
SWCHA=$280
SWCHB=$282
CTLSWB=$283
TIM1T=$294
GFX=$b0                         ; page: 64 characters, the ship, the logo
SHIP=64
ZONES=25
TOP=28                          ; line of the first row
DLLA=$1b00
DLLB=$1b80
LIST=$6800                      ; 2 x 25 x 32 bytes
TEXT=$7000                      ; copy of the texts
FLAG=$1ff0                      ; $A5 while one of these screens is shown (for the tests)
p=$da                           ; (the player uses it)
q=$ce
r=$d0
z=$d2
fine=$d3
first=$d4                       ; first row on the screen (2 bytes)
rows=$d6                        ; table of rows
acc=$d8
buf=$dc
kind=$dd                        ; 0 = title, 1 = game over, 2 = ending
held=$de
cnt=$df
off=$e0
hi=$e1
time=$e2                        ; 2 bytes, in 1/50 s
slow=$e4
frames=$e5
zc=$40                          ; bytes in each list
xlo=$60                         ; ships
xhi=$68
.import __DATA_LOAD__
last=__DATA_LOAD__              ; row at the top when the ending finishes
rtablo=last+1                   ; rows of each screen
rtabhi=last+5
startx=last+9                   ; ships
shipy=startx+8
speed=startx+16
shipc=startx+24
colours=startx+32
rowlo=colours+32                ; bytes of the list of each different row
rowhi=rowlo+64
textlo=__DATA_LOAD__-2          ; where the texts are
.segment "CODE"
        jmp cold
        jmp over
        jmp ending
cold:   lda #7
        sta INPTCTRL
        lda #$7f
        sta CTRL
        ldx #$ff
        txs
        lda #0
        sta OFFSET
        sta BACKGRND
        ldx #$40
@z:     sta $00,x
        inx
        bne @z
        tax
@r:     sta $1800,x
        sta $1900,x
        sta $1a00,x
        sta $1b00,x
        sta $1c00,x
        sta $1d00,x
        sta $1e00,x
        sta $1f00,x
        sta $2200,x
        sta $2300,x
        sta $2400,x
        sta $2500,x
        sta $2600,x
        sta $2700,x
        sta $6600,x
        inx
        bne @r
        lda #$14                ; two button joystick
        sta CTLSWB
        lda #0
        sta SWCHB
        sta TIM1T
sel=$73f1                       ; the choice is being changed
title:  lda #$7f
        sta CTRL
        ldx #$ff
        txs
        ldx #0
        stx level
        jsr show
        jsr chosen
@l:     jsr frame
        jsr choose
        jsr button
        bcc @l
        lda #0
        sta FLAG
        sta level
        lda #$7f
        sta CTRL
        jmp newgame

over:   lda #2                  ; tune 1
        sta MUSREQ
        ldx #1
        jsr show
@l:     jsr frame
        lda time+1
        beq @l
        jsr button
        bcs title
        lda time+1
        cmp #2
        bcc @l
        bcs title

ending: lda #8                  ; its tune is the one of "level 9"
        sta level
        lda #4
        sta MUSREQ
        ldx #2
        jsr show
@l:     jsr frame
        lda time+1
        beq @l
        jsr button
        bcs @x
        lda first
        cmp last
        bne @l
@x:     lda #$ff                ; silence
        sta MUSREQ
        jsr frame
        jsr frame
        jmp title

; X = screen
show:   stx kind
        lda #$7f
        sta CTRL
        lda #$a5
        sta FLAG
        lda rtablo,x
        sta rows
        lda rtabhi,x
        sta rows+1
        lda #0
        sta fine
        sta first
        sta first+1
        sta time
        sta time+1
        sta buf
        sta frames
        sta acc
        lda #1
        sta held
        lda #3
        sta slow
        jsr MKDLL               ; (for the routine in RAM of the player)
        lda textlo
        sta p
        lda textlo+1
        sta p+1
        lda #0
        sta q
        lda #>TEXT
        sta q+1
        ldx #7
        ldy #0
@t:     lda (p),y
        sta (q),y
        iny
        bne @t
        inc p+1
        inc q+1
        dex
        bne @t
        ldx #7
@s:     lda startx,x
        sta xlo,x
        lda #0
        sta xhi,x
        dex
        bpl @s
        ldx #0                  ; list of lists of the two buffers
        ldy #0
@d:     lda dllt,x
        sta DLLA,x
        sta DLLB,x
        inx
        cpx #6
        bne @d
@m:     lda #$27
        sta DLLA,x
        sta DLLB,x
        inx
        lda listhi,y
        sta DLLA,x
        clc
        adc #4
        sta DLLB,x
        inx
        lda listlo,y
        sta DLLA,x
        sta DLLB,x
        inx
        iny
        cpy #ZONES
        bne @m
        ldy #0
@e:     lda dllt,y
        sta DLLA,x
        sta DLLB,x
        inx
        iny
        cpy #6
        bne @e
        lda #0
        sta BLKLIST
        ldx #31                 ; colours: only the third one of each palette is used
@c:     lda colours,x
        sta $20,x
        dex
        bne @c
        lda kind
        bne @g
        lda #$84                ; the lower part of the logo
        sta $3e
@g:     lda #GFX
        sta CHBASE
        jsr build
        lda buf
        pha
        jsr vbl
        pla
        jsr point
        lda #$43                ; DMA, 320A
        sta CTRL
        rts

; one or two players: joystick up or down, or SELECT
choose: lda SWCHB
        and #2
        beq @p
        lda SWCHA
        and #$30
        cmp #$30
        bne @p
        lda #0
        sta sel
        rts
@p:     lda sel
        bne chosen
        inc sel
        lda players
        eor #1
        sta players
chosen: ldx #0
        lda players
        beq @a
        ldx #3
@a:     lda rtablo,x
        sta rows
        lda rtabhi,x
        sta rows+1
        rts

vbl:    bit MSTAT
        bmi vbl
@v:     bit MSTAT
        bpl @v
        rts
point:  tax                     ; A = buffer
        beq @a
        lda #<DLLB
        bne @b
@a:     lda #<DLLA
@b:     sta DPPL
        lda #>DLLA
        sta DPPH
        rts

; the picture that is ready, music and the next one
frame:  jsr vbl
        lda buf
        jsr point
        jsr PLAY
        inc frames
        lda kind
        bne @nb
        lda frames              ; the invitation blinks
        and #$1f
        lsr
        tax
        lda blink,x
        sta $3a
@nb:
        lda acc
        clc
        adc #213
        sta acc
        bcc @n
        jsr step
@n:     lda buf
        eor #1
        sta buf
; every zone of the buffer
build:  lda buf
        beq @a
        lda #$80
@a:     tax
        lda #7                  ; the first zone loses its top lines
        sec
        sbc fine
        ora #$20
        sta DLLA+6,x
        lda first
        sta cnt                 ; row (less than 256)
        ldx #0
@z:     stx z
        lda listlo,x
        sta p
        lda buf
        asl
        asl
        clc
        adc listhi,x
        sta p+1
        ldy cnt
        lda (rows),y            ; number of the row
        tax
        lda rowlo,x
        sta q
        lda rowhi,x
        sta q+1
        ldy #0
        lda (q),y
        sta r                   ; bytes
        inc q
        bne @c0
        inc q+1
@c0:    cpy r
        beq @ce
@c:     lda (q),y
        sta (p),y
        iny
        cpy r
        bne @c
        lda kind                ; in the ending they appear and vanish little by little
        cmp #2
        bne @ce
        ldx z
        lda shade,x
        ldy #3
@f:     cpy r
        bcs @fe
        ora (p),y
        sta (p),y
        lda shade,x
        iny
        iny
        iny
        iny
        iny
        bne @f
@fe:    ldy r
@ce:    ldx z
        sty zc,x
        inc cnt
        inx
        cpx #ZONES
        bne @z
        ; the ships
        ldx #7
@s:     stx cnt
        lda xhi,x
        beq @in
        lda xlo,x
        cmp #<344
        bcs @sn
@in:    lda xhi,x
        lsr
        lda xlo,x
        ror
        sec
        sbc #12
        sta r                   ; X
        lda shipy,x
        clc
        adc fine
        pha
        and #7
        sta off
        lda shipc,x
        sta r+1
        pla
        lsr
        lsr
        lsr
        tax
        lda #SHIP
        jsr chunk
        lda #SHIP+3
        jsr chunk
        lda #SHIP+6
        jsr chunk
@sn:    ldx cnt
        dex
        bpl @s
        ldx #ZONES-1            ; end marks
@e:     lda listlo,x
        sta p
        lda buf
        asl
        asl
        clc
        adc listhi,x
        sta p+1
        ldy zc,x
        iny
        lda #0
        sta (p),y
        dex
        bpl @e
        rts

; A = column of the chunk, X = zone: there and in the next one, which is left in X
chunk:  sta q
        lda off
        ora #GFX
        sta hi
        jsr @o
        inx
        lda off
        beq @x
        clc
        adc #GFX-8
        sta hi
@o:     cpx #ZONES
        bcs @x
        lda listlo,x
        sta p
        lda buf
        asl
        asl
        clc
        adc listhi,x
        sta p+1
        ldy zc,x
        cpy #27
        bcs @x
        lda q
        sta (p),y
        iny
        lda r+1
        sta (p),y
        iny
        lda hi
        sta (p),y
        iny
        lda r
        sta (p),y
        iny
        sty zc,x
@x:     rts

; 1/50 s
step:   inc time
        bne @a
        inc time+1
@a:     ldx #7
@s:     lda xlo,x
        clc
        adc speed,x
        sta xlo,x
        bcc @n
        lda xhi,x
        eor #1
        sta xhi,x
@n:     dex
        bpl @s
        lda kind
        cmp #2
        bne @x
        dec slow
        bne @x
        lda #3
        sta slow
        inc fine
        lda fine
        cmp #8
        bne @x
        lda #0
        sta fine
        lda first
        cmp last
        beq @x
        inc first
@x:     rts

; carry = pressed now and not before
button: lda $08
        ora $09
        bmi @p
        lda $0c
        bpl @p
        lda SWCHB               ; RESET and SELECT too
        and #3
        cmp #3
        bne @p
        lda #0
        sta held
        clc
        rts
@p:     lda held
        bne @no
        inc held
        sec
        rts
@no:    clc
        rts

dllt:   .byte 15,>BLKLIST,<BLKLIST,TOP-17,>BLKLIST,<BLKLIST
listlo: .repeat ZONES,i
        .byte <(LIST+32*i)
        .endrepeat
listhi: .repeat ZONES,i
        .byte >(LIST+32*i)
        .endrepeat
shade:  .byte $e0,$c0
        .res ZONES-4,$00
        .byte $c0,$e0
blink:  .byte $0f,$0f,$0f,$0f,$0f,$0f,$0f,$0f,$0d,$0a,$07,$04,$04,$07,$0a,$0d
        .word 0                 ; address of the texts (textlo)
.segment "DATA"
        .byte 0
