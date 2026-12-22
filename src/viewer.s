; R-Type for Atari 7800 - milestone 1: MARIA background engine.
; Real maps, characters, status panel and ship; none of the game logic yet.
; Every level is one 16 KB bank:  $8000 chars (8 pages) / $8800 map (19 x 512) / $AE00 header / $B000 runs
.setcpu "6502"
BACKGRND=$20
WSYNC=$24
MSTAT=$28
DPPH=$2C
DPPL=$30
CHBASE=$34
OFFSET=$38
CTRL=$3C
INPTCTRL=$01
SWCHA=$280
SWCHB=$282
NLEV=7
ROWS=19
HDR=$AE00               ; +0 row table lo, +19 row table hi, +38 24 colours, +62 last column (2)
SHIPG=$C000             ; ship chunks: SHIPG, SHIPG+3, SHIPG+6
PANDL=$D000             ; panel display lists: 6 rows, lo table at +0, hi at +6, palettes at +12
CTRLV=$40               ; DMA on, 160A
DLSZ=100
.zeropage
.org $40
bank:   .res 1
vsync:  .res 1          ; set by the NMI
ready:  .res 1          ; list to show
shown:  .res 1
back:   .res 1          ; $00 / $80
scol:   .res 2
fine:   .res 1          ; 0-3 pixels
shx:    .res 1
shy:    .res 1
row:    .res 1
rp:     .res 2          ; run pointer
dl:     .res 2
src:    .res 2          ; map pointer
cols:   .res 1          ; columns already emitted
wid:    .res 1
xpos:   .res 1
pal:    .res 1
tmp:    .res 1
keys:   .res 1
okeys:  .res 1
tick:   .res 1
drops:  .res 2          ; frames where the picture was not ready in time (read by the tests)
force:  .res 1
delta:  .res 1
step:   .res 1
idx:    .res 1
first:  .res 1
hid:    .res ROWS       ; hidden columns of the first run
rlo:    .res ROWS
rhi:    .res ROWS
nmiA:   .res 1
.reloc
DLL0=$1800
DLL1=$1880
DLEN=$1900              ; list length per row
LISTS=$4000             ; 2 x 19 x DLSZ
BLK=$1A00
; per row, +$80 for the second buffer
FREM=$5100              ; visible columns left in the first run
LREM=$5120              ; columns of the last run still off screen
FDRAW=$5140             ; first / last run is drawn (0 = blank run)
LDRAW=$5160
BLEN=$5200              ; length of the background part of the list
BPOS=$5220              ; position the buffer was drawn at
BSC=$5221

.segment "CODE"
reset:
        sei
        cld
        lda #7
        sta INPTCTRL
        lda #$7f
        sta CTRL        ; DMA off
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
        inx
        bne @r
        lda #60
        sta shx
        lda #60
        sta shy
        jsr mkdll
        lda #$80
        sta back
        jsr level
        bit MSTAT       ; wait for a vertical blank, then start DMA
@v0:    bit MSTAT
        bmi @v0
@v1:    bit MSTAT
        bpl @v1
        lda #>DLL0
        sta DPPH
        lda #<DLL0
        sta DPPL
        lda #CTRLV
        sta CTRL
main:   lda vsync
@w:     cmp vsync
        beq @w
        jsr input
        jsr scroll
        jsr draw
        lda back
        eor #$80
        sta back
        lda #1
        sta ready
        jmp main

; --- level start: A = nothing, bank already set
level:  lda bank
        sta $8000
        lda #0
        sta scol
        sta scol+1
        sta fine
        ldx #ROWS-1
@l:     lda HDR,x
        sta rlo,x
        lda HDR+ROWS,x
        sta rhi,x
        lda #0
        sta hid,x
        dex
        bpl @l
        jmp draw2

input:  ldx keys
        stx okeys
        lda SWCHA
        lsr
        lsr
        lsr
        lsr
        sta keys        ; RLDU, 0 = pressed
        lda SWCHB
        and #2
        asl
        asl
        asl
        asl
        ora keys
        sta keys        ; bit 5 = SELECT
        lda keys
        lsr
        bcs @nu
        lda shy
        cmp #8
        bcc @nu
        dec shy
        dec shy
@nu:    lda keys
        and #2
        bne @nd
        lda shy
        cmp #ROWS*8-26
        bcs @nd
        inc shy
        inc shy
@nd:    lda keys
        and #4
        bne @nl
        lda shx
        cmp #4
        bcc @nl
        dec shx
@nl:    lda keys
        and #8
        bne @nr
        lda shx
        cmp #146
        bcs @nr
        inc shx
@nr:    lda keys
        and #$20
        bne inpx
        lda okeys
        and #$20
        beq inpx
next:   ldx bank
        inx
        cpx #NLEV
        bcc @b
        ldx #0
@b:     stx bank
        jmp level
inpx:   rts

scroll: inc tick
        lda $0c         ; button: fast scroll
        bpl @go
        lda tick
        lsr
        bcs @x
@go:    lda fine
        clc
        adc #1
        and #3
        sta fine
        bne @x
        inc scol
        bne @c
        inc scol+1
@c:     lda scol
        cmp HDR+62
        lda scol+1
        sbc HDR+63
        bcs next
        ; one column less in the first run of every row
        ldx #ROWS-1
@l:     inc hid,x
        lda rlo,x
        sta rp
        lda rhi,x
        sta rp+1
        ldy #0
        lda (rp),y
        and #31
        eor #31
        clc
        adc #1          ; 32 - low bits = width
        cmp hid,x
        bne @n
        lda #0
        sta hid,x
        inc rlo,x
        bne @n
        inc rhi,x
@n:     dex
        bpl @l
@x:     rts

draw2:  lda #1          ; both buffers after a level change
        sta force
        jsr draw
        lda back
        eor #$80
        sta back
        lda #1
        sta force
        jsr draw
        lda back
        eor #$80
        sta back
        rts

; --- bring the 19 lists of the back buffer up to date.
; A buffer is two pictures old: at most 2 pixels and one column behind.
; Fine scroll only moves the runs; a new column patches the first and the last run;
; a row is rebuilt only when a run enters or leaves the window.
draw:   lda scol
        asl
        asl
        ora fine
        ldy back
        sta tmp
        sec
        sbc BPOS,y
        sta delta
        lda tmp
        sta BPOS,y
        lda scol
        sec
        sbc BSC,y
        sta step
        lda scol
        sta BSC,y
        ldx #0
@row:   stx row
        lda back
        bmi @b1
        lda l0lo,x
        ldy l0hi,x
        bne @set
@b1:    lda l1lo,x
        ldy l1hi,x
@set:   sta dl
        sty dl+1
        lda force
        bne @full
        txa
        ora back
        tax
        lda step
        beq @move
        dec FREM,x
        beq @full
        dec LREM,x
        bmi @full
        lda FDRAW,x
        beq @last
        clc             ; first run: starts one column later
        ldy #0
        lda (dl),y
        adc #1
        sta (dl),y
        ldy #2
        lda (dl),y
        adc #0
        sta (dl),y
        iny
        lda (dl),y
        adc #1
        sta (dl),y
        iny
        lda (dl),y
        adc #4          ; the carry is lost on purpose: positions are modulo 256
        sta (dl),y
@last:  lda LDRAW,x
        beq @move
        ldy BLEN,x      ; last run: one column more
        dey
        dey
        lda (dl),y
        sec
        sbc #1
        sta (dl),y
@move:  ldy BLEN,x
        beq @done
        lda delta
        beq @done
        dey
@mv:    lda (dl),y
        sec
        sbc delta
        sta (dl),y
        dey
        dey
        dey
        dey
        dey
        bpl @mv
@done:  ldy BLEN,x
        ldx row
        tya
        sta DLEN,x
@next:  inx
        cpx #ROWS
        beq @fin
        jmp @row
@fin:   lda #0
        sta force
        jmp ship
@full:  jsr rebuild
        jmp @next

rebuild:
        ldx row
        lda rlo,x
        sta rp
        lda rhi,x
        sta rp+1
        lda scol
        sta src
        txa
        asl
        adc #$88
        adc scol+1
        sta src+1
        lda #0
        sec
        sbc fine
        sta xpos
        lda hid,x
        sta tmp         ; columns hidden in the first run
        txa
        ora back
        sta idx
        lda #$ff
        sta first
        lda #0
        sta cols
        tay             ; Y = offset in the list
@run:   ldx #0
        lda (rp,x)
        sta pal
        inc rp
        bne @i
        inc rp+1
@i:     ldx idx
        and #31
        eor #31
        sec
        adc #0          ; width of the run
        bit first
        bpl @i2
        sec
        sbc tmp
        sta FREM,x
@i2:    sta wid
        clc
        adc cols
        cmp #42
        bcc @fit
        sbc #41
        sta LREM,x      ; columns still to come
        lda #41
        sec
        sbc cols
        sta wid
        lda #41
        bne @ok
@fit:   pha
        lda #0
        sta LREM,x
        pla
@ok:    sta cols
        lda pal
        cmp #$e0        ; palette 7 = nothing to draw
        lda #0
        adc #0
        eor #1          ; 1 = drawn
        sta LDRAW,x
        bit first
        bpl @i3
        sta FDRAW,x
        ldx #0
        stx first
@i3:    cmp #0
        beq @skip
        lda src
        sta (dl),y
        iny
        lda #$60        ; indirect, write mode 0
        sta (dl),y
        iny
        lda src+1
        sta (dl),y
        iny
        lda wid
        eor #31
        clc
        adc #1
        and #31
        sta tmp
        lda pal
        and #$e0
        ora tmp
        sta (dl),y
        iny
        lda xpos
        sta (dl),y
        iny
@skip:  lda wid
        clc
        adc src
        sta src
        bcc @s
        inc src+1
@s:     lda wid
        asl
        asl
        adc xpos
        sta xpos
        lda cols
        cmp #41
        bcs @end
        jmp @run
@end:   ldx idx
        tya
        sta BLEN,x
        ldx row
        sta DLEN,x
        rts

; --- ship: three 8 line chunks over up to four rows
ship:   lda shy
        lsr
        lsr
        lsr
        sta row
        lda shy
        and #7
        clc
        adc #>SHIPG
        sta pal         ; page of the chunk, shifted down
        sec
        sbc #8
        sta wid         ; the same chunk seen from the next row
        ldx row
        lda #<SHIPG
        ldy pal
        jsr put
        lda #<SHIPG+3
        ldy pal
        inc row
        ldx row
        jsr put
        lda #<SHIPG
        ldy wid
        ldx row
        jsr put
        inc row
        ldx row
        lda #<SHIPG+6
        ldy pal
        jsr put
        lda #<SHIPG+3
        ldy wid
        ldx row
        jsr put
        inc row
        ldx row
        lda #<SHIPG+6
        ldy wid
        jsr put
; --- end marks
        ldx #ROWS-1
@e:     lda back
        bmi @e1
        lda l0lo,x
        ldy l0hi,x
        bne @es
@e1:    lda l1lo,x
        ldy l1hi,x
@es:    sta dl
        sty dl+1
        ldy DLEN,x
        iny
        lda #0
        sta (dl),y
        dex
        bpl @e
        rts

; add a 3 byte object: A = address lo, Y = address hi, X = row
put:    cpx #ROWS
        bcs @x
        sta tmp
        sty cols
        lda back
        bmi @b1
        lda l0lo,x
        ldy l0hi,x
        bne @s
@b1:    lda l1lo,x
        ldy l1hi,x
@s:     sta dl
        sty dl+1
        ldy DLEN,x
        lda tmp
        sta (dl),y
        iny
        lda #$e0|(32-3)
        sta (dl),y
        iny
        lda cols
        sta (dl),y
        iny
        lda shx
        sta (dl),y
        iny
        tya
        sta DLEN,x
@x:     rts

; --- display list lists: 21 blank lines, 19 rows (DLI after the last), 2 blank, 6 panel rows, blanks
mkdll:  ldy #0
        ldx #0
@a:     lda #15         ; 16 blank lines
        jsr both
        lda #>BLK
        jsr both
        lda #<BLK
        jsr both
        lda #4          ; 5 blank lines
        jsr both
        lda #>BLK
        jsr both
        lda #<BLK
        jsr both
@m:     lda #$27        ; 8 lines, holey DMA
        jsr both        ; the NMI bit of the zone after the map is set below
        lda l0hi,x
        sta DLL0,y
        lda l1hi,x
        sta DLL1,y
        iny
        lda l0lo,x
        sta DLL0,y
        lda l1lo,x
        sta DLL1,y
        iny
        inx
        cpx #ROWS
        bne @m
        lda #$82        ; 3 blank lines; NMI: panel colours
        jsr both
        lda #>BLK
        jsr both
        lda #<BLK
        jsr both
        ldx #0
@p:     lda #7
        jsr both
        lda PANDL+6,x
        jsr both
        lda PANDL,x
        jsr both
        inx
        cpx #6
        bne @p
        lda #$87        ; NMI: frame finished
        jsr both
        lda #>BLK
        jsr both
        lda #<BLK
        jsr both
        ldx #2
@q:     lda #15
        jsr both
        lda #>BLK
        jsr both
        lda #<BLK
        jsr both
        dex
        bne @q
        rts
both:   sta DLL0,y
        sta DLL1,y
        iny
        rts

; --- NMI: phase from the beam position is not readable, so a flag alternates
nmi:    pha
        txa
        pha
        lda nmiA
        eor #1
        sta nmiA
        beq @end
        ; panel: colours and characters
        ldx #23
@c:     lda PANDL+12,x
        sta tmpcol
        lda regs,x
        jsr setcol
        dex
        bpl @c
        lda #$D8
        sta CHBASE
        pla
        tax
        pla
        rti
@end:   lda ready
        beq @late
        lda shown
        eor #$80
        sta shown
        lda #0
        sta ready
        beq @k
@late:  inc drops
        bne @k
        inc drops+1
@k:     lda shown       ; the list that was just completed
        clc
        adc #<DLL0
        sta DPPL
        lda #>DLL0
        sta DPPH
        ldx #23
@d:     lda HDR+38,x
        sta tmpcol
        lda regs,x
        jsr setcol
        dex
        bpl @d
        lda #$80
        sta CHBASE
        inc vsync
        pla
        tax
        pla
        rti
irq:    rti
tmpcol=$1A80
setcol: stx tmpcol+1
        tax
        lda tmpcol
        sta $00,x
        ldx tmpcol+1
        rts
regs:   .repeat 8,p
        .byte $21+p*4,$22+p*4,$23+p*4
        .endrepeat
l0lo:   .repeat ROWS,i
        .byte <(LISTS+i*DLSZ)
        .endrepeat
l0hi:   .repeat ROWS,i
        .byte >(LISTS+i*DLSZ)
        .endrepeat
l1lo:   .repeat ROWS,i
        .byte <(LISTS+$800+i*DLSZ)
        .endrepeat
l1hi:   .repeat ROWS,i
        .byte >(LISTS+$800+i*DLSZ)
        .endrepeat
.segment "VEC"
        .word nmi,reset,irq
