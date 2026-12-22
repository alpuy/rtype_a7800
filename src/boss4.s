; The boss of level 4 is three groups of sprites that hardly ever do more than go to a side, each one on its own. Its objects
; are kept from one picture to the next one, as in src/bosses.s, but each group has its own displacement. The pieces of the
; drawings of each group are together (tool/gfx.py): the low byte of the address of an object tells its group. Same place and
; same entries as src/bosses.s, in bank A of level 4.
.setcpu "6502"
.include "boss4.inc"
p=$da
ka=$ce                          ; summary of shapes, colours, heights and columns that are seen
kb=$cf
end=$d3
h=$d0                           ; X of the three groups (3)
dx_=$e1                         ; how much they have moved (3)
zn=$e0
FIRST=$ac                       ; drawings of the boss
LAST=$bd
SLOT=18*3                       ; bytes of the pieces of a group
first=$1fc8                     ; 2 x 19: bytes of the list before the boss
size=$7fc0                      ; 2 x 19: bytes of the boss
keya=$7fe6
keyb=$7fe8
lasth=$7fea                     ; 3 x 2
.macro column row,c,g
        .local v,n
        lda g040f+row
        and #8<<c
        cmp #1
        lda g03ec+row+7*c
        ror
        sec
        sbc #12
.ifnblank g
        sta h+g
.endif
        cmp #160
        bcc v
        cmp #244                ; carry clear: out of the screen
        bcc n
v:      sec
n:      rol kb
.endmacro
.segment "CODE"
        jmp keep
        jmp sizes

; carry set = done; otherwise it must be drawn
keep:   jsr cols
        ldx #6
        lda kb
        and #$7f
        sta kb
@r:     asl
        adc g0398,x
.repeat 5,c
        adc g03a6+7*c,x
        adc g03c9+7*c,x
        rol
.endrepeat
        sta ka
        adc kb
        sta kb
        lda ka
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
        jsr moved
        jsr base
@z:     lda size,y
        beq @n
        sty zn
        clc
        adc first,y
        sta end
        lda dx_
        ora dx_+1
        ora dx_+2
        beq @e
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        lda first,y
        tay
        stx h
@m:     ldx #0
        lda (p),y
        cmp #SLOT
        bcc @g
        inx
        cmp #2*SLOT
        bcc @g
        inx
@g:     iny
        iny
        iny
        clc
        lda (p),y
        adc dx_,x
        sta (p),y
        iny
        cpy end
        bcc @m
        ldx h
@e:     lda end
        sta zcur,x
        ldy zn
@n:     dey
        dex
        bpl @z
        sec
        rts

@no:    jsr moved
        lda ka
        ldx back
        sta keya,x
        lda kb
        sta keyb,x
        ldy #34                 ; only with these drawings
@v:     lda g03a6,y
        cmp #$7a
        beq @ok
        cmp #FIRST
        bcc @not
        cmp #LAST+1
        bcs @not
@ok:    dey
        bpl @v
        lda #1
        bne @o
@not:   lda #0
@o:     sta bosson,x
        jmp begin

moved:  ldx back
        beq @0
        ldx #3
@0:     ldy #0
@l:     lda h,y
        sec
        sbc lasth,x
        sta dx_,y
        lda h,y
        sta lasth,x
        inx
        iny
        cpy #3
        bne @l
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
.segment "P3"
begin:  jsr base
@f:     lda zcur,x
        sta first,y
        dey
        dex
        bpl @f
        clc
        rts
.segment "LOW"
cols:   column 1,0,0
        column 1,1
        column 1,2
        column 1,3,1
        column 1,4
        column 3,1,2
        column 3,2
        rts
