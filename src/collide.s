; Enemies against the ship, the Force, the bits and the characters of the screen (shots and walls): the loop of $17FB of the
; original, that was a quarter of the time of a game step with many enemies. The rest of that routine ($19F6-$1C26: what
; happens to them) is the original code, and comes back to NEXT.
.setcpu "6502"
.include "collide.inc"
sh=$1cf6                        ; X of the ship / 2
fh=sh+1                         ; and of the Force
sl=sh+2                         ; Y of the ship - 3
b1=sh+3                         ; upper bit and lower bit
b2=sh+4
fl=sh+5                         ; Force
any=sh+6                        ; there is Force or bits
col=sh+7
shx=$e8                         ; variables of the original: $25/$26, $27/$28, $2B, $2C, $32
fx=$ea
shy=$ee
fy=$ef
force=$f5
xl=$82
xh=$91
ey=$a0
shape=$af
colour=$be
d2=$d2
slot=$cd
; is Y in the range (lo, lo+high]?
.macro inrow lo,high,out
        lda ey,x
        clc
        sbc lo
        cmp #high
        bcs out
.endmacro
.macro incol left,width,what,out
        lda xh,x
        cmp #1
        lda xl,x
        ror
        sec
        sbc #left
        cmp what
        bcs out
        adc #width
        cmp what
        bcc out
.endmacro
.segment "CODE"
        jmp all
        jsr setup               ; NEXT: the original has changed something
        jmp next
        ldy g02c6,x             ; CHARS: the original has made a green ball (level 4)
        jmp chars
        jsr setup               ; RESUME: something has been picked up
        jmp noship
all:    lda g0236
        bne out
        jsr setup
        ldx #14
loop:   lda g044c,x
        cmp #1
        beq one
next:   dex
        bpl loop
out:    rts
one:    stx slot
        lda g0596,x
        cmp #2
        bne @n2
        jsr G2498
        ldx slot
@n2:    lda any
        beq @s
        lda colour,x
        cmp #$81
        beq @s
        lda shape,x
        cmp #$5e
        bcs @k
        cmp #$5b
        bcs @s
        cmp #$4a
        beq @s
@k:     lda force
        beq @b1
        inrow fl,$1e,@b1
        incol $0a,$14,fh,@b1
        bcs @hit
@s:     jmp ship
@b1:    lda g3079
        beq ship
        inrow b1,$19,@b2
        jsr bitcol
        bcs @hit
@b2:    lda g307a
        beq ship
        inrow b2,$19,ship
        jsr bitcol
        bcc ship
@hit:   jmp G1A30
ship:   inrow sl,$1c,noship
        incol 9,$11,sh,noship
        jsr G1B61
        jmp G1A74
nx:     jmp next
noship: lda colour,x
        bpl @c
        ldy g046a,x             ; end of the flash
        lda g7c4a,y
        sta colour,x
@c:     lda shape,x
        cmp #$5e
        bcs @go
        cmp #$5b
        bcs nx
        cmp #$4a
        beq nx
@go:    lda xh,x
        beq @z
        lda #$20
@z:     sta col
        lda ey,x
        sec
        sbc #$32
        lsr
        lsr
        lsr
        cmp #$19
        bcs off
        sta g02d5,x
        tay
        lda G2F72,y
        sta g02a8,x
        sta d2
        lda G2F72+25,y
        sta g02b7,x
        sta d2+1
        lda xl,x
        lsr
        lsr
        lsr
        clc
        adc col
        sbc #2                  ; (carry clear)
        bmi off
        cmp #$25
        bcs off
        sta g02c6,x
        tay
        lda colour,x
        cmp #$12
        bne chars
        jmp G1980
chars:  lda (d2),y
        cmp #$cc
        bcs @h0
        iny
        lda (d2),y
        cmp #$cc
        bcs @h0
        tya
        adc #39
        tay
        lda (d2),y
        cmp #$cc
        bcs @h1
        iny
        lda (d2),y
        cmp #$cc
        bcs @h1
        tya
        adc #39
        tay
        lda (d2),y
        cmp #$cc
        bcs @h2
        iny
        lda (d2),y
        cmp #$cc
        bcs @h2
@n:     jmp next
@h2:    jsr up
@h1:    jsr up
@h0:    jmp G19F6
off:    lda col
        sta g02c6,x
        jmp next
up:     pha                     ; the address of the row where it is
        tya
        sec
        sbc #40
        tay
        lda d2
        clc
        adc #40
        sta d2
        bcc @u
        inc d2+1
@u:     pla
        rts
bitcol: incol 8,$0e,sh,@o        ; carry set: it touches
        rts
@o:     clc
        rts
setup:  lda shx+1
        cmp #1
        lda shx
        ror
        sta sh
        lda fx+1
        cmp #1
        lda fx
        ror
        sta fh
        lda shy
        sec
        sbc #3
        sta sl
        sbc #$10
        sta b1
        clc
        adc #$20
        sta b2
        lda fy
        sec
        sbc #$13
        sta fl
        lda force
        ora g3079
        sta any
        rts
.segment "DATA"
        .byte 0
