; A boss is 35 sprites, about 200 objects. Most times it is the same as in the last picture of this buffer, or all of it has
; moved to a side: then its objects are kept and only their X changes. In bank A of the levels with a boss.
.setcpu "6502"
.include "bosses.inc"
p=$da
ka=$ce                          ; summary of shapes, colours and relative positions
kb=$cf
h0=$d0                          ; X of the first sprite
mask=$d1
dx_=$d2
end=$d3
zn=$e0
first=$1fc8                     ; 2 x 19: bytes of the list before the boss
size=$7fc0                      ; 2 x 19: bytes of the boss
keya=$7fe6
keyb=$7fe8
lasth=$7fea
.segment "CODE"
        jmp keep
        jmp sizes

; carry set = done; otherwise it must be drawn
keep:   lda g040f
        and #8
        cmp #1
        lda g03ec
        ror
        sec
        sbc #12
        sta h0
        ldx #6
        lda #0
@y:     asl
        adc g0398,x
        sta ka
        sta kb
        dex
        bpl @y
        ldx #31                 ; X of the rows 3 and 0: all of it moves together, but some columns come in or go out
        lda #$80
        sta mask
@col:   ldy #3
@c:     lda g040f,y
        and mask
        cmp #1
        lda g03ec,x
        ror
        sec
        sbc #12
        cmp #160
        bcc @in
        cmp #244
        bcs @in
        lda #$7f                ; out of the screen
        bne @k
@in:    sec
        sbc h0
@k:     adc ka
        sta ka
        adc kb
        sta kb
        dex
        dex
        dex
        dey
        dey
        dey
        bpl @c
        dex
        lsr mask
        lda mask
        cmp #4
        bne @col
        ldx #6                  ; drawings and colours
@r:     lda ka
.repeat 5,c
        adc g03a6+7*c,x
        adc g03c9+7*c,x
        rol
.endrepeat
        sta ka
        adc kb
        sta kb
        dex
        bpl @r
        ldx back
        lda bosson,x
        beq @no
        lda keya,x
        cmp ka
        bne @no
        lda keyb,x
        cmp kb
        bne @no
        jsr base
@s:     lda zcur,x
        cmp first,y
        bne @no
        dey
        dex
        bpl @s
        ldx back
        lda h0
        tay
        sec
        sbc lasth,x
        sta dx_
        tya
        sta lasth,x
        jsr base
@z:     lda size,y
        beq @n
        sty zn
        clc
        adc first,y
        sta end
        lda dx_
        beq @e
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        lda first,y
        clc
        adc #3
        tay
@m:     lda (p),y
        clc
        adc dx_
        sta (p),y
        iny
        iny
        iny
        iny
        cpy end
        bcc @m
@e:     lda end
        sta zcur,x
        ldy zn
@n:     dey
        dex
        bpl @z
        sec
        rts
@no:    ldx back
        lda ka
        sta keya,x
        lda kb
        sta keyb,x
        lda h0
        sta lasth,x
        lda #1
        sta bosson,x
        jsr base
@f:     lda zcur,x
        sta first,y
        dey
        dex
        bpl @f
        clc
        rts
.segment "P2"               ; columns that the pages of characters leave free
sizes:
; after drawing it: size in each zone
        jsr base
@l:     lda zcur,x
        sec
        sbc first,y
        sta size,y
        dey
        dex
        bpl @l
        rts

base:   ldy #18
        lda back
        beq @a
        ldy #37
@a:     ldx #18
        rts

