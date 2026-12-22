; Small routines used while a picture is drawn. They go in bank A, in the columns that the pages of characters leave free.
.setcpu "6502"
.include "parts.inc"
q=$dc
s1=$cf
s2=$d0
s3=$d1
s4=$d2
s5=$d3
.segment "P0"
options:                        ; the two bits over and under the ship
        lda g3079
        beq @2
        lda bitf
        clc
        adc #$40+184
        sta kshape
        lda SHD00+3
        sta ky
        jsr @p
@2:     lda g307a
        beq @x
        ldx bitf
        lda bitrev,x
        sta kshape
        lda SHD00+3
        clc
        adc #32
        sta ky
@p:     lda SHD10
        and #2
        cmp #1
        lda SHD00+2
        jmp sprite
@x:     rts
.segment "P1"
explosion:                      ; slot X: 2447 wide, 244D high
        lda g2435,x
        sta s2
        lda g243b,x
        sta s3
        lda g244d,x
        sta s5
@r:     lda s2
        sta q
        ldy g2441,x
        lda g2447,x
        sta s4
@c:     lda s3
        cpy #40
        bcs @n
        sty s1
        jsr cell
        ldy s1
@n:     iny
        dec s4
        bne @c
        jmp @t
.segment "P2"
@t:     lda s2
        clc
        adc #40
        sta s2
        bcc @d
        inc s3
@d:     lda s3
        cmp #$63
        bcs @x
        dec s5
        beq @x
        jmp @r
@x:     rts
bitrev: .byte $40+184+4,$40+184+3,$40+184+2,$40+184+1,$40+184+0,$40+184+7,$40+184+6,$40+184+5
.segment "P3"
; joystick and fire. In the turn of the second player both ports are read, so one joystick is enough
stick:  lda SWCHA
        lsr
        lsr
        lsr
        lsr
        sta JOYS                ; same order as the C64: up, down, left, right
        ldx g2819
        beq @1
        lda SWCHA
        and JOYS
        sta JOYS
@1:     txa
        asl
        tay
        lda $09,y               ; left button
        bmi @x
        lda $08,y               ; right button: not this one
        bmi @n
        lda $0c,x               ; one button joystick
        bpl @x
@n:     dex
        bpl @1
        lda JOYS
        ora #$10
        sta JOYS
@x:     rts
