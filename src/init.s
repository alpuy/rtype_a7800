; Screen and lists of the start of a level or of a checkpoint. It is done with the picture off, so it can be in the
; bank of the sound; the routines that read other banks are in the fixed one and come back to this.
.setcpu "6502"
.include "init.inc"
ROWS=19
p=$da
CMAP=$8000
CTRLV=$40
owner=$73f0                     ; whose variables are in use: 0, 1; other values = a new game
other=$73e0                     ; the variables of the other player
.segment "CODE"
        jmp view
        jmp dmaon
        jmp newlevel
        jmp finished
        jmp sync
dmaon:  bit MSTAT
@v0:    bit MSTAT
        bmi @v0
@v1:    bit MSTAT
        bpl @v1
        lda #>DLL0
        sta DPPH
        lda #<DLL0
        sta DPPL
        lda #0
        sta shown
        sta nmiA
        sta ready
        lda #1
        sta back
        lda #20
        sta intro
        lda vsync
        sta ticks
        lda #CTRLV
        sta CTRL
        rts

view:
        lda #<CMAP
        sta mapp
        lda #>CMAP
        sta mapp+1
        lda #<DRUN
        sta runp
        lda #>DRUN
        sta runp+1
        lda #0
        ldx #3
@v:     sta mcol,x              ; and rcol
        dex
        bpl @v
        sta cam
        sta bpend
        sta bpend+1
        ldx #ROWS*2-1
@z:     sta zend,x
        dex
        bpl @z
        jsr posn
        sta bpos
        sta bpos+1
        ; run stream: columns 0..39 at the start, then one by one
        ldx #40
@r:     stx cnt
        jsr readruns
        jsr queue2
        ldx cnt
        dex
        bne @r
        ; map: 39 columns
        ldx #0
@m:     stx cnt
        jsr readmap
        jsr storecol
        ldx cnt
        inx
        cpx #39
        bne @m
        ; advance until column $0201-$9A00 is the next one
        lda g0201
        sta kx
        lda g0202
        sec
        sbc #$9a
        sta ky
@adv:   lda mcol
        cmp kx
        bne @go
        lda mcol+1
        cmp ky
        beq @done
@go:    jsr readmap
        jsr readruns
        jsr shift
        ldx #38
        jsr storecol
        inc cam
        jsr posn
        sta newpos
        lda #0
        sta back
        jsr advance
        lda #1
        sta back
        jsr advance
        jsr queue2
        jmp @adv
@done:  lda #0
        sta back
        sta scrolled
        sta hasc
        sta chw
        sta chr0
        sta chr0+1
        ; next column ready in the buffers
        jsr readmap
        jsr readruns
        lda #1
        sta hasc
        rts

queue2: lda #0
        sta back
        jsr posn
        sta newpos
        jsr append
        lda #1
        sta back
        jmp append

; ---- two players, as in the original ($0978, $26E5): when one dies the other one goes on, and both have to finish a level
newlevel:
        lda owner
        cmp #2
        bcc @old
        lda players
        sta g2820
        beq scores-1
        lda g281d
        sta g281e
        ldx #15                 ; both start with the same
@s:     jsr point
        sta other,x
        dex
        bpl @s
        inx
        stx g2819
        stx owner
@old:   lda g2820
        beq scores-1
        lda g0201               ; the other one starts here too
        sta other+OPOS
        lda g0202
        sta other+OPOS+1
        lda #0
        sta g281f
        ldx g281d               ; the one that has no lives counts as finished
        beq @1
        sta g281b
        ldx g281e
        beq scores
@1:     sta g281a
        jmp scores
        rts
scores: ldx #5
@d:     lda g338b,x
        clc
        adc #1
        sta gcf9d,x
        lda g3391,x
        clc
        adc #1
        sta gcfb9,x
        dex
        bpl @d
        ldx #3                  ; the names: only the one of the player blinks
@n:     lda name,x
        sta gcf99,x
        lda name+4,x
        sta gcfb5,x
        dex
        bpl @n
        rts

; a level has been finished: carry set = the other one has to play it
finished:
        lda g2820
        beq @next
        inc g281f
        lda g2819
        bne @2
        inc g281a
        lda g281b
        bne @next
        lda g281e
        beq @next
        inc g2819
        bne @sw
@2:     inc g281b
        lda g281a
        bne @next
        lda g281d
        beq @next
        dec g2819
@sw:    dec g0200
        jsr sync
        sec
        rts
@next:  jsr sync
        clc
        rts

; the variables of the player whose turn it is
sync:   lda g2820
        beq @x
        lda g2819
        cmp owner
        beq @x
        sta owner
        ldx #15
@s:     jsr point
        pha
        lda other,x
        sta (p),y
        pla
        sta other,x
        dex
        bpl @s
        jmp scores
@x:     rts
point:  lda varlo,x
        sta p
        lda varhi,x
        sta p+1
        ldy #0
        lda (p),y
        rts
.define VARS g0024,g0032,g0033,g1ff0,g3b99,g3b9a,g3079,g307a,g2fc2,g2fc3,g2fc4,g2fc5,g2fc6,g2fc7,g0201,g0202
OPOS=14                         ; g0201
varlo:  .lobytes VARS
varhi:  .hibytes VARS
name:   .byte $0b,$0d,$0e,$0f,$0c,$0d,$0e,$0f

.segment "DATA"
        .byte 0
