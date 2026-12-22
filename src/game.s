; R-Type for Atari 7800 - engine of the playable version ($F040-$FFFF, fixed bank).
; The rest of the program is the original code, moved by tool/gamecode.py.
.setcpu "6502"
.include "game.inc"             ; addresses of the original variables (written by tool/rtype7800.py)
BACKGRND=$20
MSTAT=$28
DPPH=$2C
DPPL=$30
CHBASE=$34
OFFSET=$38
CTRL=$3C
INPTCTRL=$01
SWCHA=$280
SWCHB=$282
CTLSWB=$283
TIM1T=$294
CTRLV=$40               ; DMA on, 160A
ROWS=19
ZLEN=160                ; bytes of the list of one zone
LISTS=$6800             ; 2 x 19 x ZLEN
MAXB=80                 ; background: 20 runs
MAXZ=ZLEN-6
; bank C: map (19 bytes per column) and level data; bank D: strips and runs
CMAP=$8000
CIMG=$A800              ; RAM image
CATT=$AB00
CHDR=$AC00              ; +0 24 colours, +24 sprite palettes, +40 glyph palettes, +56 end column, +58 restore table, +60 image length
                        ; +62 panel colours (24), +$60 panel lists
DRUN=$A000
ANIMATE=$AF00           ; changes the characters (tool/charanim.py)
ANIMST=$BFD0
pheld=$1ff1
bosson=$1ff2             ; per buffer: its boss can be kept (src/bosses.s)
BKEEP=$BED0
BSPRITE=$BE30            ; src/sprites.s
l0lo=$8380              ; addresses of the lists of the zones (in bank A, columns 128-184 of a page of characters)
l0hi=$8393
l1hi=$83a6
EXTRA=$1f20              ; jump to bank A, or RTS
SCROLLV=$1f25            ; jumps that level 3 changes
VIEWV=$1f28
BEFOREV=$1f2b
YADJ=$1f2e               ; Y of the first line for the sprites
anim=$1f00               ; its variables; +0 = steps done
FIRSTLIVES=3
MUSREQ=$1f50             ; src/sound.s
FXREQ=$1f51
JTIME=$1f7c              ; time left of a jingle
SNDBANK=11
PLAY=$A000
SCREENS=$A400            ; src/screens.s
MKDLL=$A003

; ---- scratch zero page (used by the original only inside one routine)
p=$da
q=$dc
r=$de
t0=$e0
t1=$e1
t2=$e2
t3=$e3
t4=$e4
t5=$e5
s0=$ce
s1=$cf
s2=$d0
s3=$d1
s4=$d2
s5=$d3

; ---- RAM
DLL0=$1b00
DLL1=$1b80
V=$1c00
bank=V
vsync=V+1
ready=V+2
shown=V+3
back=V+4
nmiA=V+5
level=V+6
owed=V+7
want=V+8                ; the NMI has to read a column
cam=V+9                 ; column at the left border (low byte)
drops=V+10
over=V+12               ; game over
flash=V+13
bitn=V+14
bitf=V+15
intro=V+16
mapp=V+18
runp=V+20
bpos=V+22               ; per buffer
bpend=V+24
qn=V+26
delta=V+27
newpos=V+28
ticks=V+29
cur=V+30
mcol=V+31
rcol=V+33
wsave=V+35
scrolled=V+37
steps=V+38               ; game steps (read by the tests)
regpal=V+$28            ; 24
spal=V+$40              ; 16
gpal=V+$50              ; 16
panpal=V+$60            ; 24
zcur=V+$80              ; 19
colbuf=V+$94            ; 19
px=V+$a8                ; 15: X of each sprite in the last picture
pc=V+$b8                ; 15: pictures that it has moved with the ground (up to 4)
fd=V+$c8                ; what the ground has moved since then
pf=V+$c9
zend=$1e10              ; 2 x 19
zlo=$1e38
zhi=$1e4c
qrow=$1e60
qlo=$1e74
qhi=$1e88
qpw=$1e9c
kx=$1eb0
ky=$1eb1
kshape=$1eb2
kpal=$1eb3
zone=$1eb4
off=$1eb5
cnt=$1eb6
cnt2=$1eb7
hasc=$1eb8
PANLIST=$2680
; cells of the background that changed: NCH of them, for both buffers
NCH=16
chw=$1ec0               ; next position to write
chr0=$1ec1              ; next one to apply, per buffer
chrow=$1ec4
chcol=$1ed4             ; column of the map (low byte)
chnew=$1ee4             ; 0 = remove, 1 = add
rel=$1ef4
wdt=$1ef5

.segment "CODE"
; entry points used by the original code
        jmp gameover
        jmp sound
        jmp music
        jmp bosscol
        jmp destroy
        jmp create
        jmp forcerow
reset:  sei
        cld
        lda #SNDBANK
        sta $8000
        jmp SCREENS             ; title; it goes on at newgame
newgame:                        ; (src/screens.s has set the stack)
        jsr dmaoff
        lda #0
        sta over
        ldx level
        jsr firstimage
        lda #FIRSTLIVES
        sta g281d
        lda #0
        sta g0310
startlevel:
        jsr dmaoff
        ldx #$ff
        txs
        jsr loadlevel
        jsr G14FF
restart:                        ; (the variables of the level are ready)
        jsr dmaoff
        ldx #3                  ; strips: the characters that change start again
        jsr setbank
        lda #0
        sta p
        sta q
        lda #$80
        sta p+1
        lda #$40
        sta q+1
        ldx #32
        jsr copypages
        jsr bank2_
        ldx #47
@st:    lda ANIMST,x
        sta anim,x
        dex
        bpl @st
        lda steps
        sta anim
        jsr bank0_
        jsr G1425
        lda g281d
        jsr G0CD5
        jsr VIEWV
        lda #0
        sta owed
        sta want
        jsr sndb
        jsr MKDLL
        lda bank
        sta $8000
        jsr drawsw                ; both buffers
        jsr drawsw
        lda #3                  ; music of the level
        jsr music
        jsr dmaon

main:   lda vsync
        cmp ticks
        beq main
        sec                     ; pictures since the last turn: 5 game steps every 6 of them (50 Hz)
        sbc ticks
        cmp #5                  ; (more than 4 are lost)
        bcc @a
        lda #4
@a:     tax
        lda vsync
        sta ticks
        lda owed
        clc
@b:     adc #5
        dex
        bne @b
        sta owed
        cmp #6
        bcc main
@c:     lda owed
        cmp #6
        bcc @d
        sbc #6
        sta owed
        jsr tick
        lda over
        beq @k
        jsr dmaoff
        jsr sndb
        jmp SCREENS+3
@k:     lda g0232
        beq @c
        lda g0233
        beq @end                ; 0233 = 0: ship destroyed or level finished
        dec intro
        bne @c
        lda #0
        sta g0232
        beq @c
@d:     lda ready               ; the last picture is not on screen yet
        bne @d
        jsr drawsw
        lda #1
        sta ready
        jmp main
@end:   lda #20
        sta intro
        lda g0310
        beq @again
        lda #2
        jsr jingle
        ldx g0200               ; next level
        cpx #8
        bcc @n
        jsr dmaoff
        jsr sndb
        jmp SCREENS+6           ; the end
@n:     stx level
        lda #0
        sta g0232
        jmp startlevel
@again: jsr dmaoff              ; the original starts at the checkpoint when it has been passed
        ldx g0200
        lda g0202
        cmp #$9a
        bne @cp
        lda g0201
        cmp G0B64,x
        bcs @cp
        jsr G14FF
        jmp restart
@cp:
        jsr G14FF
        ldx g0200
        lda G0B64,x
        sta g0201
        lda #$9a
        sta g0202
        lda L7AD4
        sta $7a
        lda L7AD4+1
        sta $7b
        jmp restart

drawsw: jsr draw
swapb:  lda back
        eor #1
        sta back
        rts

dmaoff: lda #$7f
        sta CTRL
        lda #0
        sta ready
        rts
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
        lda #CTRLV
        sta CTRL
        rts

gameover:
        lda #1
        sta over
sound:  clc                     ; the player (src/sound.s) sees the request in the next picture
        adc #1
        sta FXREQ
        rts
music:  clc
        adc #1
        sta MUSREQ
        rts
jingle: jsr music               ; tune A for 8 seconds; the player keeps the time, and moves the ship if the level is finished
        lda #1
        sta JTIME
@a:     jsr drawsw
        inc ready
@c:     lda ready
        bne @c
        lda JTIME
        bne @a
        rts

; ---- banks. Level L uses the banks 4L (A), 4L+1 (B), 4L+2 (C), 4L+3 (D)
sndb:   lda #SNDBANK
        sta $8000
        rts
bank2_: ldx #2
        .byte $2c               ; (skips the next instruction)
bank1_: ldx #1
        .byte $2c
bank0_: ldx #0
setbank:                        ; X = 0-3
        lda level
        asl
        asl
        stx t0
        ora t0
        cmp #31                 ; bank D of level 8 shares bank 10
        bne @k
        lda #10
@k:     sta bank
        sta $8000
        rts

firstimage:                     ; X = level: all the variables of the original
        jsr bank2_
        lda #<$1800
        sta q
        lda #>$1800
        sta q+1
        lda #<CIMG
        sta p
        lda #>CIMG
        sta p+1
        ldx #3
        jmp copypages

copypages:                      ; X pages from p to q
        ldy #0
@l:     lda (p),y
        sta (q),y
        iny
        bne @l
        inc p+1
        inc q+1
        dex
        bne @l
        rts

loadlevel:
        lda level
        sta g0200
        lda WEAPON+1            ; the weapon stays between levels
        sta wsave
        lda WEAPON+2
        sta wsave+1
        jsr bank2_
        ldx CHDR+60
@i:     lda CIMG+LEVELVARS-$1800-1,x
        sta LEVELVARS-1,x
        dex
        bne @i
        lda wsave
        sta WEAPON+1
        lda wsave+1
        sta WEAPON+2
        ldx #0
@a:     lda CATT,x
        sta $6700,x
        inx
        bne @a
@h:     lda CHDR,x
        sta regpal,x
        inx
        cpx #56
        bne @h
        ldx #23
@h2:    lda CHDR+62,x
        sta panpal,x
        dex
        bpl @h2
        lda CHDR+56
        sta g36a9
        lda CHDR+57
        sta g36aa
        lda CHDR+58
        sta RESTORE
        lda CHDR+59
        sta RESTORE+1
        ldx #0
@p:     lda CHDR+$60,x          ; panel lists
        sta PANLIST,x
        lda CIMG+$600,x         ; panel characters
        sta $6600,x
        inx
        cpx #240
        bne @p
        jmp bank0_

; ---- screen and run lists for the position $0201/$0202 (DMA is off)
setview:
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

posn:   lda cam                 ; 4*cam - fine
        asl
        asl
        sta t0
        lda g020c
        lsr
        sta t1
        lda t0
        sec
        sbc t1
        rts

animate:
        lda bank
        pha
        jsr bank2_
        jsr ANIMATE
popbank:
        pla
        sta bank
        sta $8000
        rts

readmap:                        ; next 19 characters -> colbuf
        lda bank
        pha
        jsr bank2_
        lda mapp
        sta p
        lda mapp+1
        sta p+1
        ldy #ROWS-1
@l:     lda (p),y
        sta colbuf,y
        dey
        bpl @l
        lda mapp
        clc
        adc #ROWS
        sta mapp
        bcc @c
        inc mapp+1
@c:     inc mcol
        bne @d
        inc mcol+1
@d:     jmp popbank

readruns:                       ; runs that start in the next column -> queue
        lda bank
        pha
        ldx #3
        jsr setbank
        lda runp
        sta p
        lda runp+1
        sta p+1
        ldy #0
        lda (p),y
        sta qn
        tax
        beq @e
@l:     dex
        iny
        lda (p),y
        sta qrow,x
        iny
        lda (p),y
        sta qlo,x
        iny
        lda (p),y
        sta qhi,x
        iny
        lda (p),y
        sta qpw,x
        txa
        bne @l
@e:     iny
        tya
        clc
        adc runp
        sta runp
        bcc @c
        inc runp+1
@c:     pla
        sta bank
        sta $8000
        inc rcol
        bne @d
        inc rcol+1
@d:     rts

storecol:                       ; X = screen column
        lda #0
        sta q
        lda #$60
        sta q+1
        txa
        tay
        ldx #0
@l:     lda colbuf,x
        sta (q),y
        lda q
        clc
        adc #40
        sta q
        bcc @c
        inc q+1
@c:     inx
        cpx #ROWS
        bne @l
        rts

shift:  ldx #0                  ; screen one column to the left
@l:
.repeat 10,i
        lda $6001+i*40,x
        sta $6000+i*40,x
.endrepeat
        inx
        cpx #39
        bne @l
        ldx #0
@m:
.repeat 9,i
        lda $6191+i*40,x
        sta $6190+i*40,x
.endrepeat
        inx
        cpx #39
        bne @m
        rts

; ---- game step
tick:   jsr input
        ldx #0
        lda g024e
        bne @paused
        jsr setbank
        jsr SCROLLV
        lda g024c
        bne @boss
        jsr G17FB
        jmp @c
@boss:  jsr G5902
@c:     lda $24+$C3
        and #7
        sta $24+$C3
        jsr G32CD
        jsr G33A5
        lda g0232
        bne @nos
        jsr bank1_
        jsr G3D74
        jsr bank0_
@nos:   jsr PLAYER
        lda over
        bne @x
        jsr LEVELRT
        jsr G4FA8
        lda g024c
        beq @nb
        jsr G57CF
@nb:    jsr G116C               ; blinks and cannot be destroyed at the start
        inc steps
        bne @st
        inc steps+1
@st:    dec bitn
        bpl @x
        lda #5
        sta bitn
        ldx bitf
        inx
        txa
        and #7
        sta bitf
@x:     rts
@paused:
        rts

input:  lda SWCHA
        lsr
        lsr
        lsr
        lsr
        and #15                 ; same order as the C64: up, down, left, right
        tax
        lda $09                 ; left button (fire)
        ora $08                 ; the right one also counts below
        bmi @two
        lda $0c                 ; one button joystick
        bmi @no
        bpl @f
@two:   lda $09
        bpl @no
@f:     txa
        jmp @s
@no:    txa
        ora #$10
@s:     sta JOYS
        ldx #$ff
        lda $08
        bmi @k
        lda SWCHB
        and #2
        bne @kk
@k:     ldx #$ef                ; SPACE: launch or call the Force
@kk:    stx KEYS
        lda SWCHB               ; PAUSE of the console
        and #8
        cmp pheld
        beq @kx
        sta pheld
        tax
        bne @kx
        lda g024e
        eor #1
        sta g024e
@kx:    rts

; the original moves one pixel every second picture and copies the screen every 8 pixels
scroll: dec g36a8
        bne @x
        lda #2
        sta g36a8
        lda g0221
        beq @x
        lda g020c
        bne @f
        lda hasc                ; the column must have been read
        bne @col
        inc g36a8
        rts
@f:     dec g020c
@x:     rts
@col:   lda #7
        sta g020c
        jsr shift
        ldx #38
        jsr storecol
        inc cam
        lda #1
        sta bpend
        sta bpend+1
        lda #0
        sta hasc
        inc g0201
        bne @n
        inc g0202
@n:     lda g0202
        cmp g36aa
        bne @y
        lda g0201
        cmp g36a9
        bne @y
        lda #0
        sta g0221
@y:     ; what the original does at the same time
        dec g4eaf
        ldx #5
@h:     dec g4c61,x
        dex
        bpl @h
        ldx #9
@b:     lda g02e5,x
        beq @bb
        sec
        lda g0348,x
        sbc #4
        sta g0348,x
@bb:    dex
        bpl @b
        rts

; the original replaces a character of the map: X = new one, Y = column, $48 = row (keeps X, Y goes to $0229 before)
destroy:
        jsr G1FF1
        txa                     ; the character of the map again: nothing to do
        bne chx
        stx t4
        ldy g0229
        lda #0
        jsr change
        ldx t4
chx:    rts
; X = row of the Force; the original reads outside its table when it is over the first one
forcerow:
        lda $2c+$c3
        sec
        sbc #$32
        bcs @k
        lda #0
@k:     cmp #ROWS*8
        bcc @l
        lda #ROWS*8-1
@l:     lsr
        lsr
        lsr
        tax
        rts
; a green ball at ($E2),y (level 4)
create: sta ($e4),y
        stx t4
        lda $e2
        sta $48
        lda $e3
        sta $49
        lda #1
        jsr change
        ldx t4
        rts
change: ldx chw
        sta chnew,x
        tya
        clc
        adc cam
        sta chcol,x
        lda $49
        and #3
        asl
        asl
        asl
        asl
        asl
        sta t0
        lda $48
        lsr
        lsr
        lsr
        ora t0
        tax
        lda rowtab,x
        ldx chw
        sta chrow,x
        inx
        txa
        and #NCH-1
        sta chw
        rts

; apply them to the back buffer
changes:
        ldx back
        lda chr0,x
        cmp chw
        bne ch_go
        rts
ch_go:    tay
        clc
        adc #1
        and #NCH-1
        sta chr0,x
        sty cur
        ldx chrow,y
        cpx #ROWS
        bcs cha
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        lda chcol,y
        asl
        asl
        sec
        sbc newpos
        sta t3                  ; X of the cell
        lda zcur,x
        sta t0
        lda chnew,y
        sta t4
        ldy #0
ch_l:     cpy t0
        bcs ch_end
        iny
        lda (p),y
        and #31
        eor #31
        clc
        adc #1
        sta wdt
        iny
        iny
        lda t3
        sec
        sbc (p),y
        lsr
        lsr
        cmp wdt
        bcc ch_in
        lda t4                  ; to add: before the first run that is more to the right
        beq ch_nx
        lda (p),y
        clc
        adc #92
        sta t1
        lda t3
        clc
        adc #92
        cmp t1
        bcc ch_ins
ch_nx:    iny
        bne ch_l
ch_end:   lda t4
        bne ch_put
cha:    jmp changes
ch_ins:   dey
        dey
        dey
ch_put:   jsr gap
        bcs cha
        lda #$c0
        sta (p),y
        iny
        lda gpal+13
        ora #31
        sta (p),y
        iny
        lda #$80
        sta (p),y
        iny
        lda t3
        sta (p),y
        jmp changes
ch_in:    sta rel                 ; cell REL of this run
        lda t4
        bne cha                 ; already covered
        dey
        dey
        dey
        lda wdt
        cmp #1
        beq ch_one
        lda rel
        bne ch_mid
        lda (p),y               ; the first one
        clc
        adc #1
        sta (p),y
        iny
        lda (p),y
        adc #1
        sta (p),y
        iny
        iny
        lda (p),y
        clc
        adc #4
        sta (p),y
        jmp changes
ch_one:   lda #$c1                ; empty character
        sta (p),y
        iny
        iny
        lda #$80
        sta (p),y
        jmp changes
ch_mid:   clc
        adc #1
        cmp wdt
        beq ch_last
        jsr gap                 ; two parts; both start as copies of the run
        bcs ch_last
        iny                     ; left: REL wide
        lda (p),y
        and #$e0
        sta t1
        lda #32
        sec
        sbc rel
        ora t1
        sta (p),y
        iny
        iny
        iny                     ; right: from REL+1
        lda (p),y
        clc
        adc rel
        adc #1
        sta (p),y
        iny
        lda (p),y
        clc
        adc rel
        adc #1
        sta (p),y
        iny
        iny
        lda rel
        clc
        adc #1
        asl
        asl
        adc (p),y
        sta (p),y
        jmp changes
ch_last:  iny                     ; the last one
        lda (p),y
        clc
        adc #1
        sta (p),y
        jmp changes

; repeat the entry at Y (the rest moves 4 bytes). Carry set: no room
gap:    lda t0
        cmp #MAXB+8
        bcs @x
        sty t1
        lda p
        clc
        adc #4
        sta q
        lda p+1
        adc #0
        sta q+1
        ldy t0
        beq @k
@c:     dey
        lda (p),y
        sta (q),y
        cpy t1
        beq @k
        bcs @c
@k:     ldy t1
        ldx cur
        lda chrow,x
        tax
        lda t0
        clc
        adc #4
        sta zcur,x
        ldy back
        beq @b0
        sta zend+ROWS,x
        bne @ok
@b0:    sta zend,x
@ok:    ldy t1
        clc
@x:     rts

bosscol:                        ; colours of the boss after a hit
        lda L7ACB
        sta p
        lda L7ACB+1
        sta p+1
        ldy #$22
@l:     lda (p),y
        sta g03c9,y
        dey
        bpl @l
        rts

; ============================================================ picture
; every zone of the back buffer: background runs (kept from picture to picture), characters, sprites, end mark
draw:   jsr BEFOREV
        lda g020c
        jsr posn
        sta newpos
        jsr advance
        ldx back
        lda bpend,x
        beq @np
        lda #0
        sta bpend,x
        jsr append
        lda bpend
        ora bpend+1
        bne @np
        lda #1
        sta want
@np:    ldy back
        ldx #ROWS-1
        lda back
        beq @b0
@b1:    lda l0lo,x
        sta zlo,x
        lda l1hi,x
        sta zhi,x
        lda zend+ROWS,x
        sta zcur,x
        dex
        bpl @b1
        bmi @go
@b0:    lda l0lo,x
        sta zlo,x
        lda l0hi,x
        sta zhi,x
        lda zend,x
        sta zcur,x
        dex
        bpl @b0
@go:    jsr changes
        jsr boss
        jsr cells
        jsr actors
        ldx #ROWS-1
@e:     lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        ldy zcur,x
        iny
        lda #0
        sta (p),y
        dex
        bpl @e
        rts

; background of the back buffer to position newpos; runs that have left are removed
advance:
        ldx back
        lda newpos
        sec
        sbc bpos,x
        bne @go
        rts
@go:    sta delta
        lda newpos
        sta bpos,x
        ldx #ROWS-1
        stx cur
@zone:  ldx cur
        lda back
        beq @b0
        lda l0lo,x
        sta p
        lda l1hi,x
        sta p+1
        lda zend+ROWS,x
        jmp @s
@b0:    lda l0lo,x
        sta p
        lda l0hi,x
        sta p+1
        lda zend,x
@s:     beq @next
        sta t0
        ldy #3
@m:     lda (p),y
        sec
        sbc delta
        sta (p),y
        iny
        iny
        iny
        iny
        cpy t0
        bcc @m
@chk:   ldy #3                  ; first run out of the screen?
        lda (p),y
        cmp #164
        bcc @next
        sta t1
        ldy #1
        lda (p),y
        and #31
        eor #31
        clc
        adc #1                  ; width
        asl
        asl
        clc
        adc t1
        bcc @rem
        bne @next
@rem:   lda p
        clc
        adc #4
        sta q
        lda p+1
        adc #0
        sta q+1
        lda t0
        sec
        sbc #4
        sta t0
        beq @cut
        ldy #0
@c:     lda (q),y
        sta (p),y
        iny
        cpy t0
        bcc @c
@cut:   ldx cur
        lda back
        beq @z0
        lda t0
        sta zend+ROWS,x
        bne @chk
        beq @next
@z0:    lda t0
        sta zend,x
        bne @chk
@next:  dec cur
        bmi @fin
        jmp @zone
@fin:   rts

; the runs of the queue start in column rcol-1
append: ldx rcol
        dex
        txa
        asl
        asl
        sec
        sbc newpos
        sta t1
        ldx qn
        beq @x
@l:     dex
        stx cur
        ldy qrow,x
        lda back
        beq @b0
        lda l0lo,y
        sta p
        lda l1hi,y
        sta p+1
        lda zend+ROWS,y
        jmp @s
@b0:    lda l0lo,y
        sta p
        lda l0hi,y
        sta p+1
        lda zend,y
@s:     cmp #MAXB
        bcs @n
        sty t0
        tay
        lda qlo,x
        sta (p),y
        iny
        lda qpw,x
        sta (p),y
        iny
        lda qhi,x
        sta (p),y
        iny
        lda t1
        sta (p),y
        iny
        tya
        ldy t0
        ldx back
        beq @z0
        sta zend+ROWS,y
        bne @n
@z0:    sta zend,y
@n:     ldx cur
        bne @l
@x:     rts

; ---- characters that the game draws over the background: shots, bullets, explosions
; t2 = X of column 0
cells:  lda g020c
        lsr
        sta t2
        ldx #3
@a:     lda g3ed5,x
        beq @a1
        lda g3ed9,x
        sta q
        lda g3edd,x
        ldy g3ee1,x
        jsr cell
@a1:    lda g40aa,x
        beq @a2
        lda g40ae,x
        sta q
        lda g40b2,x
        ldy g40b6,x
        jsr cell
@a2:    dex
        bpl @a
        ldx #1
@b:     lda g1fd8,x
        beq @b1
        lda g1fda,x
        sta q
        lda g1fdc,x
        ldy g1fde,x
        jsr cell
@b1:    lda g4791,x
        beq @b2
        lda g4793,x
        sta q
        lda g4795,x
        ldy g4797,x
        jsr cell
@b2:    dex
        bpl @b
        ldx #5
@c:     lda g4c4f,x
        beq @c1
        lda g4c55,x
        sta q
        lda g4c5b,x
        ldy g4c61,x
        jsr cell
@c1:    lda g242f,x
        beq @c2
        jsr explosion
@c2:    dex
        bpl @c
        ldx #9
@d:     lda g02e5,x
        beq @d1
        lda g0366,x
        cmp #$d3
        beq @d1
        lda g037a,x
        sta q
        lda g0384,x
        ldy g038e,x
        jsr cell
@d1:    dex
        bpl @d
        lda g0223               ; beam
        beq @e1
        ldx g428c
        ldy g428d
@e:     lda $44
        sta q
        lda $45
        sty s4
        jsr cell
        ldy s4
        dey
        bmi @e1
        dex
        bpl @e
@e1:    lda g4eac               ; wave: 3 rows of 4
        beq @f1
        lda #3
        sta s5
        lda g4ead
        sta s2
        lda g4eae
        sta s3
@f:     ldy g4eaf
        iny
        iny
        iny
        iny
        ldx #8
@g:     cpy #40
        bcs @g1
        lda s2
        sta q
        lda s3
        sta q+1
        lda (q),y
        cmp #$e6
        bcc @g1
        cmp #$ee
        bcs @g1
        lda q+1
        sty s4
        jsr cell
        ldy s4
@g1:    dey
        dex
        bpl @g
        lda s2
        clc
        adc #40
        sta s2
        bcc @g2
        inc s3
@g2:    dec s5
        bne @f
@f1:    rts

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
        lda s2
        clc
        adc #40
        sta s2
        bcc @d
        inc s3
@d:     lda s3
        cmp #$63
        bcs @x
        dec s5
        bne @r
@x:     rts

; one character: q (low), A = row address, Y = column. Keeps X
cell:   sta q+1
        cmp #$60                ; not a screen address
        bcc @x
        cmp #$63
        bcs @x
        lda (q),y
        cmp #$c5
        bcc @x
        cmp #$d3
        beq @x
        sta t3
        stx s0
        lda q+1
        clc
        adc #3
        sta r+1
        lda q
        sta r
        lda (r),y
        and #15
        tax
        lda t3
        cmp #$f1
        bcc @nc
        ldx #7
@nc:    lda gpal,x
        ora #31
        sta t4
        tya
        asl
        asl
        clc
        adc t2
        sta t5
        lda q+1                 ; row = offset / 40
        and #3
        asl
        asl
        asl
        asl
        asl
        sta t0
        lda q
        lsr
        lsr
        lsr
        ora t0
        tax
        lda rowtab,x
        tax
        cpx #ROWS
        bcs @y
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        ldy zcur,x
        cpy #MAXZ
        bcs @y
        lda t3
        sta (p),y
        iny
        lda t4
        sta (p),y
        iny
        lda #$80
        sta (p),y
        iny
        lda t5
        sta (p),y
        iny
        tya
        sta zcur,x
@y:     ldx s0
@x:     rts

; ---- sprites
boss:   lda g024c
        bne @a
        sta bosson
        sta bosson+1
        rts
@a:     lda level               ; the parts of the bosses of levels 4 and 5 move on their own: always drawn
        sec
        sbc #3
        cmp #2
        bcc @d
        jsr BKEEP
        bcs @x
@d:
        jsr bank1_
        jsr BSPRITE
        jsr bank0_
        jmp BKEEP+3             ; (in levels 4 and 5 it is not used)
@x:     rts

actors: lda g024c
        beq @en
        jsr EXTRA               ; other parts of the boss (tool/charanim.py)
@en:    lda g020c
        tay
        sec
        sbc pf
        sta fd
        sty pf
        ldx #14
@e:     lda g044c,x
        beq @n
        stx cnt
        ldy $a0,x
        sty ky
        lda $af,x
        sta kshape
        lda $be,x
        sta kpal
        ; a pixel here is two of the C64: a sprite fixed to the ground has to change at the same time as it,
        ; and the others when their own X does
        lda $82,x
        sec
        sbc px,x
        tay
        ora fd
        beq @q                  ; nothing has moved
        tya
        sec
        sbc fd
        and #7
        beq @g
        lda #0
        beq @c
@g:     lda pc,x
        cmp #4
        bcs @q
        adc #1
@c:     sta pc,x
@q:     lda $82,x
        sta px,x
        ldy pc,x
        cpy #4
        bcc @b
        eor g020c
        lsr
        lda px,x
        adc #0
        bcs @h                  ; it was 255: bit 8
@b:     tay
        lda $91,x
        cmp #1
        tya
@h:     jsr sprite
        ldx cnt
@n:     dex
        bpl @e
        ; ship and Force: $D000..; sprite 0 is the first one
        lda #2
        sta cnt
@s:     ldx cnt
        lda SHD15
        and bits,x
        beq @sn
        lda SPTR,x
        sta kshape
        lda SHD27,x
        sta kpal
        txa
        asl
        tay
        lda SHD00+1,y
        sta ky
        lda SHD10
        and bits,x
        cmp #1
        lda SHD00,y
        jsr sprite
        lda cnt
        cmp #1
        bne @sn
        jsr options
@sn:    dec cnt
        bpl @s
        rts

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
bitrev: .byte $40+184+4,$40+184+3,$40+184+2,$40+184+1,$40+184+0,$40+184+7,$40+184+6,$40+184+5

bits:   .byte 1,2,4,8,16,32,64,128

; A + carry = X of the C64, ky, kshape, kpal (colour). It has three chunks of 8, 8 and 5 lines, in up to four zones
c0=$ce                          ; low bytes, pages
h0=$d1
t6=t2                           ; offset in the next zone (t1 = in this one)
.macro zone_ out
        cpx #ROWS
        bcs out
        lda zlo,x
        sta p
        lda zhi,x
        sta p+1
        ldy zcur,x
        cpy #MAXZ-4
        bcs out
.endmacro
.macro object k,o
        .local n
        lda h0+k
        beq n
        lda c0+k
        sta (p),y
        iny
        lda t4
        sta (p),y
        iny
        lda h0+k
        clc
        adc o
        sta (p),y
        iny
        lda t5
        sta (p),y
        iny
n:
.endmacro
sprite: ror
        sec
        sbc #12
        cmp #160
        bcc @in
        cmp #244
        bcc @x
@in:    sta t5
        ldy kshape
        cpy #$40
        bcc @x
        lda ky
        sec
        sbc YADJ
        bcs @y
@x:     rts
@y:     sta t0
        and #7
        sta t1
        sbc #8                  ; (carry set)
        sta t6
        lda SHAPES-$40,y
        sta c0
        lda SHAPES+192-$40,y
        sta c0+1
        lda SHAPES+384-$40,y
        sta c0+2
        lda SHAPES+576-$40,y
        sta h0
        lda SHAPES+768-$40,y
        sta h0+1
        lda SHAPES+960-$40,y
        sta h0+2
        lda kpal
        and #15
        tay
        lda spal,y
        ora #32-3
        sta t4
        lda t0
        lsr
        lsr
        lsr
        sec
        sbc #3
        tax
        zone_ z1
        object 0,t1
        tya
        sta zcur,x
z1:     inx
        zone_ z2
        lda t1
        beq :+
        object 0,t6
:       object 1,t1
        tya
        sta zcur,x
z2:     inx
        zone_ z3
        lda t1
        beq :+
        object 1,t6
:       object 2,t1
        tya
        sta zcur,x
z3:     lda t1                  ; the last chunk has 5 lines
        cmp #4
        bcc spx
        inx
        zone_ spx
        object 2,t6
        tya
        sta zcur,x
spx:    rts

; ---- display list lists: 21 blank lines, 19 zones, 2 blank lines (NMI), 6 rows of the panel, NMI, blank
setpal: ldy #0
@l:     lda regpal,x
        sta $21,y
        lda regpal+1,x
        sta $22,y
        lda regpal+2,x
        sta $23,y
        inx
        inx
        inx
        iny
        iny
        iny
        iny
        cpy #32
        bne @l
        rts

nmi:    pha
        txa
        pha
        tya
        pha
        lda nmiA
        eor #1
        sta nmiA
        beq @end
        lda #$80
        sta CHBASE
        ldx #panpal-regpal
        jsr setpal
        jmp @x
@end:   lda ready
        beq @late
        lda shown
        eor #1
        sta shown
        lda #0
        sta ready
        beq @k
@late:  inc drops
        bne @k
        inc drops+1
@k:     lda shown
        beq @s0
        lda #<DLL1
        bne @s
@s0:    lda #<DLL0
@s:     sta DPPL
        lda #>DLL0
        sta DPPH
        ldx #0
        jsr setpal
        inc vsync
        lda p                   ; banks C and D can only be read here, while MARIA is idle
        pha
        lda p+1
        pha
        lda t0
        pha
        lda want
        beq @nw
        jsr readmap
        jsr readruns
        lda #0
        sta want
        inc hasc
        bne @na                 ; the characters can wait for the next picture
@nw:    lda steps
        cmp anim
        beq @na
        inc anim
        jsr animate
@na:    jsr sndb
        jsr PLAY
        lda bank
        sta $8000
        pla
        sta t0
        pla
        sta p+1
        pla
        sta p
@x:     pla
        tay
        pla
        tax
        pla
irq:    rti

rowtab: .repeat 96,i
        .byte i/5
        .endrepeat
.segment "VEC"
        .word nmi,reset,irq
