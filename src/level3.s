; Level 3: the giant ship. It is a drawing of 79x23 characters that goes up, down and to the sides following two lists of
; movements ($3702 in the original). Goes in bank A of the level; its data are written by tool/ship.py after the code.
.setcpu "6502"
.include "level3.inc"
p=$da
q=$dc
r=$de
t0=$e0
t1=$e1
t2=$e2
t3=$e3
s0=$ce
s1=$cf
s2=$d0
s3=$d1
row=$d2
left=v3ad6+14                   ; column and row of the board at the corner of the screen
top=v3ad6+15
kleft=v3ad6+16                  ; the same for the lists of each buffer
ktop=v3ad6+18
HEIGHT=23
FIRSTROW=9                      ; the ship on the board (its column is already added in the runs)
.import __DATA_LOAD__
rlo=__DATA_LOAD__               ; runs of each row: number, (column, width + 32 x group, place in the strips)
rhi=rlo+HEIGHT
chars=rhi+HEIGHT                ; character in each place of the strips
xspeed=$8080                    ; movements: pictures per pixel, pixels, direction (0, 1, $80 = stop)
xlen=xspeed+24                  ; (in columns 128-175 of the character pages, which are free)
xdir=xspeed+$100
yspeed=xdir+24
ylen=xspeed+$200
ydir=ylen+24

.segment "CODE"
        jmp view
        jmp scroll

; ---- the lists of the back buffer
        lda chw                 ; the ship is never damaged: no changes of the map
        sta chr0
        sta chr0+1
        lda v020b
        and #7
        tax
        ldy #0
        lda back
        beq @b
        ldy #$80
@b:     lda #14                 ; blank lines: the whole picture goes up or down
        sta DLL0,y
        txa
        sta DLL0+3,y
        eor #$87
        sta DLL0+63,y
        txa
        clc
        adc #21
        sta YADJ
        jsr posn                ; a column that comes back by the left has been removed when it was out
        ldx back
        cmp bpos,x
        beq @same
        lda v020c
        lsr
        cmp #1
        beq @go
@same:
        lda left
        cmp kleft,x
        bne @go
        lda top
        cmp ktop,x
        bne @go
        rts                     ; only the fine position may have changed: the engine does it
@go:    lda left
        sta kleft,x
        lda top
        sta ktop,x
        jsr posn
        ldx back
        sta bpos,x
        lda v020c
        lsr
        sta s3
        lda #18
        sta row
@row:   ldx row
        lda l0lo,x
        sta p
        lda back
        beq @b0
        lda #$0c
@b0:    clc
        adc l0hi,x
        sta p+1
        lda #0
        sta s1
        jsr shiprow
        bcs @end
@run:   lda (q),y
        iny
        sec
        sbc left
        sta t0
        lda (q),y
        iny
        sta t1
        lda (q),y
        iny
        sta t2
        sty s0
        lda t1
        lsr
        lsr
        and #$18
        ora #$40
        sta t3                  ; page
        lda t1
        and #31
        sta t1
        lda t0
        bpl @in
        clc                     ; what is out by the left, but for one column
        adc #1
        bpl @in2
        clc
        adc t1
        beq @next
        bmi @next
        sta t1                  ; width left
        lda t2                  ; + (-1 - column)
        clc
        sbc t0
        sta t2
        lda #$ff
        sta t0
@in2:   lda t0
@in:    bmi @ok
        cmp #40
        bcs @end
        adc t1
        cmp #41
        bcc @ok
        lda #40
        sbc t0
        sta t1
@ok:    ldy s1
        lda t2
        sta (p),y
        iny
        lda #32
        sec
        sbc t1
        sta (p),y
        iny
        lda t3
        sta (p),y
        iny
        lda t0
        asl
        asl
        clc
        adc s3
        sta (p),y
        iny
        sty s1
@next:  ldy s0
        dec s2
        bne @run
@end:   lda row
        ldx back
        beq @z
        clc
        adc #ROWS
@z:     tax
        lda s1
        sta zend,x
        dec row
        bmi @x
        jmp @row
@x:     rts

; q = runs of the ship in the row `row` of the screen, s2 = how many, y = 1; carry = none
shiprow:
        lda top
        clc
        adc row
        sec
        sbc #FIRSTROW
        cmp #HEIGHT
        bcs @x
        tax
        lda rlo,x
        sta q
        lda rhi,x
        sta q+1
        ldy #0
        lda (q),y
        iny
        sta s2
        cmp #1
        lda #0
        rol
        eor #1
        lsr
@x:     rts

; ---- the start of the level, or of a life
view:   lda #0
        ldx #ROWS*2-1
@z:     sta zend,x
        dex
        bpl @z
        sta cam
        sta bpend
        sta bpend+1
        sta back
        sta scrolled
        sta hasc
        sta chw
        sta v3ad7
        sta v3ad8
        sta v3ad9
        sta left
        lda #10
        sta top
        ldx #1
        stx v3adc
        stx v3add
        stx v3ade
        stx v3ae0
        stx v3ae1
        stx v3ae2
        ldx #$ff
        stx kleft
        stx kleft+1

; ---- the characters on the live screen: the shots and the ship of the player hit them
copy:   lda #0
        sta p
        sta row
        lda #$60
        sta p+1
@row:   ldy #38
        lda #0
@z:     sta (p),y
        dey
        bpl @z
        jsr shiprow
        bcs @end
@run:   lda (q),y
        iny
        sec
        sbc left
        sta t0
        lda (q),y
        iny
        sta t1
        lsr
        lsr
        lsr
        lsr
        lsr
        sta t3
        lda (q),y
        iny
        sty s0
        clc
        adc #<chars
        sta r
        lda t3
        adc #>chars
        sta r+1
        lda r                   ; r = place - column: Y is the column of the screen
        sec
        sbc t0
        sta r
        ldy t0
        bmi @neg
        bcs @s0                 ; (borrow of the low byte)
        dec r+1
@s0:    cpy #39
        bcs @end
        bcc @s1                 ; (always)
@neg:   ldy #0
        lda r+1
        sbc #$ff
        sta r+1
@s1:    lda t1
        and #31
        clc
        adc t0
        beq @next
        bmi @next
        cmp #39
        bcc @l
        lda #39
@l:     sta t2
@c:     lda (r),y
        sta (p),y
        iny
        cpy t2
        bne @c
@next:  ldy s0
        dec s2
        bne @run
@end:   lda p
        clc
        adc #40
        sta p
        bcc @n
        inc p+1
@n:     inc row
        lda row
        cmp #ROWS
        beq @x
        jmp @row
@x:     rts

; ---- one step of the two lists of movements
scroll: lda v3ad7
        cmp #$19
        bne @go
        rts
@go:    dec v3add
        bne @v0
        dec v3ade
        bne @mv
        ldx v3ad7
        bne @a
        lda #$10
        sta v3ad6
        lda #$27                ; the clock of the enemies
        sta v0201
        lda #$9a
        sta v0202
@a:     lda xspeed,x
        sta v3adc
        sta v3add
        lda xlen,x
        sta v3ade
        lda xdir,x
        sta v3adf
        inc v3ad7
@v0:    jmp @vert
@mv:    lda v3adc
        sta v3add
        lda v3adf
        bmi @v0
        bne @l
        jsr eright
        inc v020c
        lda v020c
        cmp #8
        bcc @vert
        lda #0
        sta v020c
        dec left
        lda #4
        bne @sx
@l:     jsr eleft
        dec v020c
        bpl @vert
        lda #7
        sta v020c
        inc left
        lda #<-4
@sx:    sta t0                  ; bullets
        ldx #9
@bx:    lda v02e5,x
        beq @bn
        lda v0348,x
        clc
        adc t0
        sta v0348,x
@bn:    dex
        bpl @bx
        inc v3ad9
@vert:  dec v3ae1
        bne @clock
        dec v3ae2
        bne @mvy
        ldx v3ad8
        lda yspeed,x
        sta v3ae0
        sta v3ae1
        lda ylen,x
        sta v3ae2
        lda ydir,x
        sta v3ae3
        inc v3ad8
        bne @clock
@mvy:   lda v3ae0
        sta v3ae1
        lda v3ae3
        bmi @clock
        bne @u
        lda #1
        jsr evert
        inc v020b
        lda v020b
        cmp #8
        bcc @clock
        lda #0
        sta v020b
        dec top
        lda #8
        bne @sy
@u:     lda #$ff
        jsr evert
        dec v020b
        bpl @clock
        lda #7
        sta v020b
        inc top
        lda #<-8
@sy:    sta t0
        ldx #9
@by:    lda v02e5,x
        beq @bm
        lda v0352,x
        clc
        adc t0
        sta v0352,x
@bm:    dex
        bpl @by
        inc v3ad9
@clock: dec v3ad6
        bne @k
        lda #$10
        sta v3ad6
        inc v0201
        bne @k
        inc v0202
@k:     lda v3ad9
        beq @x
        lda #0
        sta v3ad9
        jmp copy
@x:     rts

; ---- the enemies go with the ship
eright: ldx #14
@l:     lda $91,x
        beq @i
        lda $82,x
        cmp #$80
        bcc @i
        lda #0
        sta v044c,x
        beq @n
@i:     inc $82,x
        bne @n
        lda bit9,x
        sta $91,x
@n:     dex
        bpl @l
        rts
eleft:  ldx #14
@l:     lda $91,x
        bne @i
        lda $82,x
        bne @i
        sta v044c,x
        beq @n
@i:     dec $82,x
        lda $82,x
        cmp #$ff
        bne @n
        lda #0
        sta $91,x
@n:     dex
        bpl @l
        rts
evert:  sta t0
        ldx #14
@l:     lda v044c,x
        beq @n
        lda $af,x
        cmp #$80
        bcc @n
        lda $a0,x
        clc
        adc t0
        sta $a0,x
        bne @n
        sta v044c,x
@n:     dex
        bpl @l
        rts
bit9:   .byte 8,16,32,64,128,8,16,32,64,128,8,16,32,64,128
.segment "DATA"
        .byte 0
