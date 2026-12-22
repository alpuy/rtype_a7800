; Sprites of the C64 -> objects of MARIA, in bank B of every level. A sprite has three chunks of 8, 8 and 5 lines; the sprites
; that have the same Y (each row of five of a boss) are written together, zone by zone.
.setcpu "6502"
.include "sprites.inc"
p=$da
t0=$e0
num=$ce                         ; sprites in the row, less one
add=$cf
col=$d0
msb=$d1
pal=$d2
bx=$1fa0                        ; for each one: X, palette and width, 3 chunks
bw=bx+5
cl=bx+10
WIDE=$e0                        ; first drawing of a row (tool/gfx.py)
ch=bx+25
.macro spr c
        .local skip,next
        ldy g03a6+7*c,x
        cpy #$7a                ; an empty one
        beq skip
        lda g03c9+7*c,x
        sta pal
        asl msb
        lda g03ec+7*c,x
        ror
        jsr collect
        jmp next
skip:   asl msb
next:
.endmacro
.segment "CODE"
; the 35 sprites of a boss
        lda #6
        sta cnt
row:    ldx cnt
        lda g0398,x
        sta ky
        jsr wide
        bcc @balls
        jmp done
@balls:
        lda g040f,x
        sta msb
        lda #$ff
        sta num
        spr 4                   ; (bit 7 of $040F is the ninth bit of the X of the last column)
        spr 3
        spr 2
        spr 1
        spr 0
done:   jsr emit
        dec cnt
        bmi @end
        jmp row
@end:   rts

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

; one more sprite of the row: A = X / 2, Y = drawing, X = place in the tables of the boss (kept)
collect:
        sec
        sbc #12
        cmp #160
        bcc @in
        cmp #244
        bcc colx
@in:    cpy #$40
        bcc colx
        sta t0
        stx col
        lda pal
        and #15
        tax
        lda spal,x
        ora #32-3
        jmp join
new:    inc num
        ldx num
        sta bw,x
        lda t0
        sta bx,x
        jmp copy
colx:   rts
.segment "P0"               ; columns that the pages of characters leave free
copy:
        lda SHAPES-$40,y
        sta cl,x
        lda SHAPES+192-$40,y
        sta cl+5,x
        lda SHAPES+384-$40,y
        sta cl+10,x
        lda SHAPES+576-$40,y
        sta ch,x
        lda SHAPES+768-$40,y
        sta ch+5,x
        lda SHAPES+960-$40,y
        sta ch+10,x
        ldx col
        rts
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

.segment "P1"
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


.segment "P2"
; is it the piece at the left of the last one? Then both are one object. A = palette and width. If the first chunks are
; side by side, the others are too (tool/gfx.py)
join:   sta pal
        ldx num
        bmi @new
        eor bw,x
        and #$e0
        bne @new
        lda bx,x
        sec
        sbc t0
        cmp #12
        bne @new
        lda SHAPES+576-$40,y
        beq @new
        cmp ch,x
        bne @new
        lda SHAPES-$40,y
        adc #2                  ; + carry
        cmp cl,x
        bne @new
        lda bw,x
        sbc #3
        sta bw,x
        lda t0
        sta bx,x
        jmp copy
@new:   lda pal
        jmp new
.segment "P3"
; boss of level 5: a row of five balls is one drawing. Carry clear: draw the balls one by one
wide:   lda level
        cmp #4
        bne @no
        cpx #4
        bcs @no
        lda #0                  ; are they all balls ($B2 or $B3)?
.repeat 5,c
        clc
        adc g03a6+7*c,x
.endrepeat
        sec
        sbc #$7a                ; 5 x $B2
        cmp #6
        bcs @no
        cmp #3                  ; how many are $B3: the drawing of the majority
        txa
        rol
        adc #WIDE
        tay
        jmp wide2
@no:    clc
        rts
widths: .byte 32-10,32-13,32-14,32-12
.segment "P4"
wide2:  lda g040f,x
        and #8
        cmp #1
        lda g03ec,x
        ror
        sec
        sbc #12
        cmp #160
        bcc @in
        cmp #200
        bcc @out                ; all of it by the right
        cmp #244
        bcs @in
        rts                     ; (carry clear)
@out:   lda #$ff
        sta num
        sec
        rts
@in:    sta bx
        lda g03c9,x
        and #15
        stx col
        tax
        lda spal,x
        ldx col
        ora widths,x
        sta bw
        ldx #0
        stx num
        sec
        jmp copy                ; (keeps the carry)
