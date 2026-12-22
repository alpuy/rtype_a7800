; Screen and lists of the start of a level or of a checkpoint. It is done with the picture off, so it can be in the
; bank of the sound; the routines that read other banks are in the fixed one and come back to this.
.setcpu "6502"
.include "init.inc"
ROWS=19
CMAP=$8000
CTRLV=$40
.segment "CODE"
        jmp view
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

.segment "DATA"
        .byte 0
