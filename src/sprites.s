; Sprites of the C64 -> objects of MARIA, in bank B of every level. A sprite has three chunks of 8, 8 and 5 lines; the sprites
; that have the same Y (each row of five of a boss) are written together, zone by zone.
.setcpu "6502"
.include "sprites.inc"
p=$da
t0=$e0
num=$ce                         ; sprites in the row, less one
add=$cf
col=$d0
kind=$d1
pal=$d2
bx=$1fa0                        ; for each one: X, palette and width, 3 chunks
bw=bx+5
cl=bx+10
ch=bx+25
.segment "CODE"
; the 35 sprites of a boss
        lda #6
        sta cnt
@r:     ldx cnt
        lda g0398,x
        sta ky
        lda #$ff
        sta num
        ldy #4
@c:     sty col
        lda m7,y
        clc
        adc cnt
        tax
        lda g03a6,x
        sta kind
        lda g03c9,x
        sta pal
        lda g03ec,x
        sta t0
        ldx cnt
        lda g040f,x
        and bits+3,y
        cmp #1
        lda t0
        ror
        jsr collect
        ldy col
        dey
        bpl @c
        jsr emit
        dec cnt
        bpl @r
        rts
m7:     .byte 0,7,14,21,28

emit:   lda num
        bmi @x
        lda ky
        sec
        sbc YADJ
        bcs @go
@x:     rts
@go:    tax
        and #7
        sta off
        txa
        lsr
        lsr
        lsr
        sec
        sbc #3
        sta zone
        jsr setz
        bcs @1
        lda off
        sta add
        clc
        jsr e0
        jsr endz
@1:     inc zone
        jsr setz
        bcs @2
        jsr high
        beq @1b
        jsr e0
@1b:    lda off
        sta add
        clc
        jsr e1
        jsr endz
@2:     inc zone
        jsr setz
        bcs @3
        jsr high
        beq @2b
        jsr e1
@2b:    lda off
        sta add
        clc
        jsr e2
        jsr endz
@3:     lda off                 ; the last chunk has 5 lines
        cmp #4
        bcc out
        inc zone
        jsr setz
        bcs out
        jsr high
        jsr e2
endz:   ldx zone
        tya
        sta zcur,x
out:    rts

; add + carry = off - 8; X = 0: nothing to do
high:   ldx off
        beq @n
        txa
        sec
        sbc #9
        sta add
        sec
        ldx #1
        rts
@n:     rts

; p, Y = list of the zone; carry = out of the screen
setz:   ldx zone
        cpx #ROWS
        bcs @x
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        ldy zcur,x
        cpy #MAXZ-39            ; room for ten objects
@x:     rts

.macro chunk k
        .local l,n
        ldx num
l:      lda ch+5*k,x
        beq n
        lda cl+5*k,x
        sta (p),y
        iny
        lda bw,x
        sta (p),y
        iny
        lda ch+5*k,x
        adc add                 ; (the carry never changes here)
        sta (p),y
        iny
        lda bx,x
        sta (p),y
        iny
n:      dex
        bpl l
        rts
.endmacro
e0:     chunk 0
e1:     chunk 1
e2:     chunk 2

; one more sprite of the row
collect:
        sec
        sbc #12
        cmp #160
        bcc @in
        cmp #244
        bcc @x
@in:    sta t0
        lda kind
        sec
        sbc #$40
        cmp #192
        bcs @x
        tay
        lda pal
        and #15
        tax
        lda spal,x
        ora #32-3
        inc num
        ldx num
        sta bw,x
        lda t0
        sta bx,x
        lda SHAPES,y
        sta cl,x
        lda SHAPES+192,y
        sta cl+5,x
        lda SHAPES+384,y
        sta cl+10,x
        lda SHAPES+576,y
        sta ch,x
        lda SHAPES+768,y
        sta ch+5,x
        lda SHAPES+960,y
        sta ch+10,x
@x:     rts
.segment "DATA"
        .byte 0
