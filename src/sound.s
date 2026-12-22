; Player of the music and effects packed by tool/pokey.py. The code is in the second half of bank 11; the data, wherever
; there was room: a routine in RAM reads them. Called from the NMI in every picture.
.setcpu "6502"
p=$da                           ; saved by the NMI
level=$1c06
POKEY=$0450
DLL0=$1b00
DLL1=$1b80
PANLIST=$2680
ROWS=19
zlo=$1e38
l0hi=$1cd0
l1hi=$1ce3
ZLEN=160
LISTS=$6800
BLKLIST=$1ffe                   ; always 0
S=$1f50
musreq=S                        ; tune+1, or $FF = silence
fxreq=S+1                       ; effect+1
acc=S+2
vlo=S+3                         ; 4 voices: 3 of the music and the effect
vhi=S+7                         ; 0 = off
vbank=S+11
vwait=S+15
vref=S+19                       ; records left of a repeated part
vrlo=S+23
vrhi=S+27
vctl=S+31
vnlo=S+35
vnhi=S+39
fly=S+43                        ; the ship goes to the middle: the level is finished
jtime=S+44                      ; time left of tunes 1 and 2, in 1/25 s
half=S+45
SHIP=$1dd0                      ; x, y of the sprites
.import __DATA_LOAD__
TUNES=__DATA_LOAD__             ; 3 voices: bank, address
FXTAB=TUNES+9*12                ; bank, address
HERE=11
fetch=$1f80                     ; code
rec=fetch+fcode_end-fcode       ; 3 bytes read by it

.segment "CODE"
        jmp sound
        jmp mkdll
fcode:  sta $8000               ; copied to RAM: 3 bytes from (p) of bank A
        ldy #2
@l:     lda (p),y
        sta a:fetch+fcode_end-fcode,y
        dey
        bpl @l
        lda #HERE
        sta $8000
        rts
fcode_end:
; the lists of lists of the two buffers (moved here from the engine, for room)
mkdll:  ldx #fcode_end-fcode-1
@f:     lda fcode,x
        sta fetch,x
        dex
        bpl @f
        ldx #ROWS-1
@z:     lda llo,x               ; the same in both buffers
        sta zlo,x
        lda lhi,x
        sta l0hi,x
        clc
        adc #$0c
        sta l1hi,x
        dex
        bpl @z
        ldy #0
        ldx #15
        jsr blankz
        ldx #4
        jsr blankz
        ldx #0
@m:     lda #$27                ; 8 lines, holey DMA
        jsr both
        lda lhi,x
        sta DLL0,y
        clc
        adc #$0c
        sta DLL1,y
        iny
        lda llo,x
        sta DLL0,y
        lda llo,x
        sta DLL1,y
        iny
        inx
        cpx #ROWS
        bne @m
        ldx #$82
        jsr blankz
        ldx #0
@p:     lda #7
        jsr both
        lda PANLIST+6,x
        jsr both
        lda PANLIST,x
        jsr both
        inx
        cpx #6
        bne @p
        ldx #$87
        jsr blankz
        ldx #15
        jsr blankz
        ldx #15
        jsr blankz
        rts
blankz: txa
        jsr both
        lda #>BLKLIST
        jsr both
        lda #<BLKLIST
both:   sta DLL0,y
        sta DLL1,y
        iny
        rts

llo:    .repeat ROWS,i
        .byte <(LISTS+i*ZLEN)
        .endrepeat
lhi:    .repeat ROWS,i
        .byte >(LISTS+i*ZLEN)
        .endrepeat

sound:  lda fxreq
        beq @m
        sta p
        asl
        adc p
        tay
        lda FXTAB-3,y
        sta vbank+3
        lda FXTAB-2,y
        sta vlo+3
        lda FXTAB-1,y
        sta vhi+3
        lda #0
        sta fxreq
        sta vwait+3
        sta vref+3
        sta vctl+3
@m:     ldy musreq
        beq @t
        lda #0
        sta musreq
        ldx #2
@z:     sta vhi,x
        sta vwait,x
        sta vref,x
        sta vctl,x
        dex
        bpl @z
        lda #$50                ; channels 1+2 joined, at 1.79 MHz
        sta POKEY+8
        lda #3
        sta POKEY+15
        dey
        lda #0
        sta fly
        cpy #1
        beq @g
        cpy #2
        bne @f
        sty fly
@g:     lda #200
@f:     sta jtime
        cpy #3
        bcc @i
        bne @t                  ; $FF
        tya
        clc
        adc level
        tay
@i:     sty p                   ; x 9
        tya
        asl
        asl
        asl
        adc p
        tay
        ldx #0
@v:     lda TUNES,y
        sta vbank,x
        lda TUNES+1,y
        sta vlo,x
        lda TUNES+2,y
        sta vhi,x
        iny
        iny
        iny
        inx
        cpx #3
        bcc @v
@t:     lda acc                 ; 50 Hz
        clc
        adc #213
        sta acc
        bcs @go
        rts
@go:    lda half
        eor #1
        sta half
        beq @h
        lda jtime
        beq @h
        dec jtime
@h:     lda fly
        beq @s
        lda #$64
        cmp SHIP+3
        beq @y
        bcs @d
        dec SHIP+3
        dec SHIP+5
        bne @y
@d:     inc SHIP+3
        inc SHIP+5
@y:     lda SHIP+2
        cmp #$a0
        bcs @s
        inc SHIP+2
        inc SHIP+4
@s:     ldx #3
voice:  lda vhi,x
        beq @next
        ldy vwait,x
        beq @go
        dec vwait,x
@next:  dex
        bpl voice
        jmp out
@go:    sta p+1
        lda vlo,x
        sta p
read:   lda vbank,x
        jsr fetch
        ldy #1
        lda rec
        cmp #$40
        bcs @ctl
        sta vwait,x
        bcc done
@ctl:   cmp #$80
        beq @pitch
        bcs vjump
        pha
        and #$1f                ; bit 4 = noise: distortion 8, otherwise 10
        eor #$10
        cmp #$10
        bcc @n
        ora #$20
        and #$2f
@n:     ora #$80
        sta vctl,x
        pla
        and #$20
        beq done
@pitch: lda rec,y
        iny
        sta vnlo,x
        txa
        bne done
        lda rec,y
        iny
        sta vnhi
done:   lda vref,x
        beq @adv
        dec vref,x
        bne @adv
        lda vrlo,x              ; back from the repeated part
        sta vlo,x
        lda vrhi,x
        sta vhi,x
        bne voice_next
@adv:   tya
        clc
        adc p
        sta vlo,x
        lda p+1
        adc #0
        sta vhi,x
        bne voice_next
vjump:  cmp #$e0
        bcs vfar
        cmp #$c0
        bcs vend
        and #$3f
        sta vref,x
        lda p
        adc #3                  ; (carry clear)
        sta vrlo,x
        lda p+1
        adc #0
        sta vrhi,x
        bne vgo                 ; (always)
vfar:   and #$1f                ; it goes on in another bank
        sta vbank,x
vgo:    lda rec+1
        sta p
        lda rec+2
        sta p+1
        jmp read
vend:   lda #0
        sta vhi,x
        sta vctl,x
voice_next:
        dex
        bmi out
        jmp voice
out:    lda vnlo
        sta POKEY
        lda vnhi
        sta POKEY+2
        lda vctl
        sta POKEY+3
        lda vnlo+1
        sta POKEY+4
        lda vctl+1
        sta POKEY+5
        ldx #3
        lda vhi+3
        bne @fx
        dex
@fx:    lda vnlo,x
        sta POKEY+6
        lda vctl,x
        sta POKEY+7
        rts
.segment "DATA"
        .byte 0
