; ================================================================
; CD sound test for the Apple IIgs: fast data from the 5380, and the Ensoniq
; Called from C in emulation mode with interrupts off; works in native mode.
; ================================================================
        .p816
        .smart
        .export _xfer, _pd_on, _pd_off, _dma_go, _dma_end, _xf_off, _xf_cnt, _xf_way
        .export _snd_init, _snd_go, _snd_off, _snd_poll, _feed, _fd_off
        .export _queued, _gaps, _clk, _tail, _stereo, _fine, _bige, _speed
        .export _tick, _ticks, _peek
        .import _sc_slot
BUF     = $8000                 ; six sectors of 2352 bytes
HALF    = 16384                 ; half a ring in the sound memory, samples
GC      = $C03C                 ; sound GLU: control, data, address
GD      = $C03D
GA      = $C03E

        .bss
_xf_off: .res 2                 ; where in BUF, how many bytes
_xf_cnt: .res 2
_xf_way: .res 1                 ; 0 handshake, 1 pseudo-DMA
xfe:     .res 2
wt:      .res 2
_queued: .res 2                 ; samples per side in the sound memory, not played yet
_gaps:   .res 2
_clk:    .res 2                 ; sound chip clock: 49.8 ms
_tail:   .res 1                 ; 1 = the end is coming, no gaps are counted
_stereo: .res 1
_fine:   .res 1
_bige:   .res 1                 ; samples come high byte first
_fd_off: .res 2
wpos:    .res 2                 ; 0-32767: next sample goes here
vol:     .res 1
seg:     .res 2
src:     .res 2
ys:      .res 2
osc:     .res 1                 ; 0/1: this half is playing
cks:     .res 1                 ; the same for the clock
_ticks:  .res 2
vbl:     .res 1
z       = $F0                   ; two bytes

        .code
.macro NAT
        php
        sei
        clc
        xce
        rep #$10
        sep #$20
        .a8
        .i16
.endmacro
.macro EMU
        sec
        xce
        plp
        .a8
        .i8
.endmacro
        .a8
        .i8
_peek:  rts
_tick:  lda $C019
        eor vbl
        bpl @r
        eor vbl
        sta vbl
        bpl @r
        inc _ticks
        bne @r
        inc _ticks+1
@r:     rts

; ---- SCSI ----
; D := $C080 + slot. The registers of the 5380 are then on the direct page
.macro DSLOT
        rep #$20
        .a16
        lda _sc_slot
        and #$00FF
        clc
        adc #$C080
        tcd
        sep #$20
        .a8
.endmacro
.macro DZERO
        rep #$20
        .a16
        lda #0
        tcd
        sep #$20
        .a8
.endmacro

; the 5380 answers the drive by itself, pseudo-DMA of the High-Speed card on
_pd_on:
        NAT
        DSLOT
        lda #$01
        sta $03
        lda #$02
        sta $02
        lda #$01
        sta $0C
        lda #0
        sta $07                 ; start: initiator receive
        DZERO
        EMU
        rts
_pd_off:
        NAT
        DSLOT
        stz $02
        stz $0C
        lda $07
        stz $01
        DZERO
        EMU
        rts

; _xf_cnt bytes (a multiple of 4) to BUF+_xf_off. 1 = all there, 0 = the drive
; stopped earlier or does not answer
_xfer:  NAT
        rep #$20
        .a16
        lda _xf_off
        tax
        clc
        adc _xf_cnt
        sta xfe
        stz wt
        lda _ticks
        sta wt0
        sep #$20
        .a8
        lda _xf_way
        pha
        DSLOT
        pla
        beq *+5
        jmp xpd
        lda #$01
        sta $03
; handshake, every byte by hand
xb:     lda $04
        and #$3C
        cmp #$24                ; REQ, data in
        bne xbw
        lda $00
        sta BUF,x
        lda #$10
        sta $01
xh:     lda $04
        and #$20
        bne xhw
    stz $01
        inx
        cpx xfe
        bne xb
xgood:  DZERO
        EMU
        lda #1
        ldx #0
        rts
        .i16
xhw:    jsr wait
        bcc xh
        stz $01
        bra pbad
xbw:    jsr wait
        bcs pbad
        lda $04
        and #$60
        cmp #$60                ; REQ, but another phase?
        bne xbn
        lda $04
        and #$1C
        cmp #$04
        bne pbad
xbn:    cmp #0                  ; BSY gone?
        beq pbad
        bra xb
; pseudo-DMA: the card gives the byte as soon as DRQ is there
xpd:
.repeat 4, K
        .ident(.sprintf("pd%d",K)):
        bit $05
        bvc pw
        lda $06
        sta BUF,x
        inx
.endrepeat
        cpx xfe
        bne pd0
pgood:  DZERO
        EMU
        lda #1
        ldx #0
        rts
        .a8
        .i16
pw:     bit $05                 ; (any of the four: X tells which byte is next)
        bvs pr
        lda $05
        and #$08                ; other phase: the drive has finished
        beq pbad
        jsr wait
        bcc pw
pbad:   DZERO
        EMU
        lda #0
        tax
        rts
        .a8
        .i16
pr:     lda $06                 ; one byte, then until X is a multiple of 4 again
        sta BUF,x
        inx
        txa
        and #3
        bne pw
        cpx xfe
        bne pd0
        bra pgood
; waiting for the drive: keeps the sound going. C=1 after about 10 seconds or more
wait:   ldy wt
        iny
        sty wt
        beq @to
        tya
        and #$3F
        bne @ok
        phx
        phd
        DZERO
        jsr poll
        sep #$10
        .i8
        jsr _tick
        rep #$10
        .i16
        rep #$20
        .a16
        lda _ticks
        sec
        sbc wt0
        cmp #600
        sep #$20
        .a8
        pld
        plx
        rts
@to:    
@ok:    clc
        rts
        .bss
wt0:    .res 2
        .export _wt0
_wt0    = wt0
        .code

; true DMA: _xf_cnt bytes to BUF+_xf_off by the card itself, to the end of the
; data phase. _dma_go starts it, the processor may go on working. _dma_end waits
; for the end: 1 = all there
_dma_go:
        NAT
        rep #$20
        .a16
        stz wt
        lda _ticks
        sta wt0
        sep #$20
        .a8
        lda #0
        sta $C037               ; bank for DMA
        rep #$20
        .a16
        lda _xf_off
        clc
        adc #BUF
        sta xfe
        lda #0
        sec
        sbc _xf_cnt
        tax
        lda xfe
        tay
        sep #$20
        .a8
        phx
        phy
        DSLOT
        pla
        sta $08
        pla
        sta $09
        pla
        sta $0A                 ; count, negative
        pla
        sta $0B
        lda #$01
        sta $03
        lda #$02
        sta $0C
        sta $02
        lda #0
        sta $07
        DZERO
        EMU
        rts
_dma_end:
        NAT
        DSLOT
@l:     lda $0A
        ora $0B
        beq @ok
        lda $05
        and #$08
        beq @no
        jsr wait
        bcc @l
@no:    lda $0A                 ; (it may have finished between the two looks)
        ora $0B
        beq @ok
        ldy #0
        bra @x
@ok:    ldy #1
@x:     stz $02
        stz $0C
        lda $07
        stz $01
        DZERO
        tya
        EMU
        ldx #0
        cmp #0
        rts

; ---- Ensoniq ----
; register X := A (native, 8 bit A, 16 bit X)
        .a8
        .i16
wreg:   pha
@b:     lda GC
        bmi @b
        lda vol
        sta GC
        txa
        sta GA
        pla
        sta GD
        rts
; register X (native, 8 bit A, 16 bit X)
rreg:   lda GC
        bmi rreg
        lda vol
        sta GC
        txa
        sta GA
        lda GD                  ; (the first one is old)
@b:     lda GC
        bmi @b
        lda GD
        rts
; Which oscillator of a pair is halted? They take turns, so a change means that
; half a ring (0/1) or a tick of the clock (4/5) is over. No interrupts are used:
; reading register $E0 clears them, and with the GLU's delay one can get lost
poll:   phx
        ldx #$A4
        jsr rreg
        and #1
        cmp cks
        beq @nc
        sta cks
        rep #$20
        .a16
        inc _clk
        sep #$20
        .a8
@nc:    lda _tail
        cmp #2
        beq @r                  ; not playing
        ldx #$A0
        jsr rreg
        and #1
        cmp osc
        beq @r
        pha
        rep #$20
        .a16
        lda _queued
        sec
        sbc #HALF
        bcs *+5
        lda #0
        sta _queued
        cmp #HALF-294           ; (less than a sector may be missing: it comes at once)
        bcs @p
        lda _tail
        and #$00FF
        bne @p
        inc _gaps               ; the next half was not ready: go on after it
        lda #HALF
        sta _queued
        lda osc                 ; (the one that has just finished)
        and #$0001
        beq *+5
        lda #HALF
        sta wpos
@p:     sep #$20
        .a8
        pla
        sta osc
@r:     plx
        rts

_snd_poll:
        NAT
        jsr poll
        EMU
        rts

; all quiet, sound memory to the middle, clock on
_snd_init:
        NAT
        lda $E100CA             ; volume from the control panel
        and #$0F
        bne *+4
        lda #8
        sta vol
        ldx #$A0                ; halt all 32
@h:     lda #1
        jsr wreg
        inx
        cpx #$C0
        bne @h
        ldx #$E1                ; 32 oscillators: 26320 samples a second each
        lda #62
        jsr wreg
        lda vol
        ora #$60
        sta GC
        stz GA
        stz GA+1
        ldx #0
        ldy #0
@m:     bit GC
        bmi @m
        lda #$80
        sta GD
        iny
        bne @m
        ldx #tabc
        jsr table
        rep #$20
        .a16
        stz _clk
        stz wpos
        stz _queued
        stz _gaps
        sep #$20
        .a8
        stz cks
        lda #2
        sta _tail
        jsr poll
        EMU
        rts
; register, value, ... to $FF
        .a8
        .i16
table:  lda a:0,x
        cmp #$FF
        beq @r
        xba
        lda #0
        xba
        phx
        lda a:1,x
        pha
        lda a:0,x
        rep #$20
        .a16
        and #$00FF
        tax
        sep #$20
        .a8
        pla
        jsr wreg
        plx
        inx
        inx
        bra table
@r:     rts
F       = 429                   ; 22054 Hz; 100: 49.8 ms a round
tabc:   .byte $04,100, $24,0, $44,0, $84,0, $C4,0, $05,100, $25,0, $45,0, $85,0, $C5,0, $A5,$07, $A4,$06, $FF
; two pairs, each the two halves of a ring, taking turns (swap). Left on
; channel 1, right on channel 0. Mono: both pairs play the first ring
tabs:   .byte $00,<F,$20,>F,$40,255,$80,$00,$C0,$36
        .byte $01,<F,$21,>F,$41,255,$81,$40,$C1,$36
        .byte $02,<F,$22,>F,$42,255,$82,$80,$C2,$36
        .byte $03,<F,$23,>F,$43,255,$83,$C0,$C3,$36, $FF
tabm:   .byte $82,$00,$83,$40,$FF
tabg:   .byte $A1,$17,$A3,$07,$A0,$16,$A2,$06,$FF
tabo:   .byte $A0,1,$A1,1,$A2,1,$A3,1,$FF
_snd_go:
        NAT
        ldx #tabs
        jsr table
        lda _stereo
        bne @s
        ldx #tabm
        jsr table
@s:     jsr poll
        ldx #tabg
        jsr table
        stz osc
        stz _tail
        EMU
        rts
_snd_off:
        NAT
        lda #2
        sta _tail
        ldx #tabo
        jsr table
        rep #$20
        .a16
        stz wpos
        stz _queued
        sep #$20
        .a8
        EMU
        rts

; ---- one sector (588 pictures of 4 bytes) to 294 samples per side ----
; A sample 0 would stop the oscillator
.macro OUT
        .local n, b
        bne n
        inc a
n:
b:      bit GC
        bmi b
        sta GD
.endmacro
.macro FAST O                   ; every other sample, high byte
        lda BUF+O,x
        eor #$80
        OUT
.endmacro
.macro FINE O                   ; mean of two
        rep #$20
        .a16
        lda BUF+O,x
        eor #$8000
        lsr
        sta z
        lda BUF+4+O,x
        eor #$8000
        lsr
        adc z
        xba
        sep #$20
        .a8
        cmp #0
        OUT
.endmacro
.macro MONO O
        lda BUF+O,x
        eor #$80
        sta z
        lda BUF+2+O,x
        eor #$80
        clc
        adc z
        ror
        cmp #0
        OUT
.endmacro
.macro MFINE O
        rep #$20
        .a16
        lda BUF+O,x
        eor #$8000
        lsr
        lsr
        sta z
.repeat 3, J
        lda BUF+2+J*2+O,x
        eor #$8000
        lsr
        lsr
        clc
        adc z
        sta z
.endrepeat
        xba
        sep #$20
        .a8
        cmp #0
        OUT
.endmacro
; Y samples (even) from X on
.macro RUN M
        .local m, t, e
m:      cpy #14
        bcs *+5
        jmp t
.repeat 14, K
        M K*8
.endrepeat
        rep #$20
        .a16
        txa
        clc
        adc #112
        tax
        tya
        sec
        sbc #14
        tay
        sep #$20
        .a8
        jmp m
t:      cpy #0
        bne *+5
        jmp e
        M 0
        M 8
        rep #$20
        .a16
        txa
        clc
        adc #16
        tax
        sep #$20
        .a8
        dey
        dey
        jmp t
e:      rts
.endmacro
        .a8
        .i16
rfast:  RUN FAST
rfine:  RUN FINE
rmono:  RUN MONO
rmfin:  RUN MFINE

; address in the sound memory := A (16 bit)
        .a16
        .i16
sadr:   tay
        sep #$20
        .a8
@b:     lda GC
        bmi @b
        lda vol
        ora #$60
        sta GC
        sty GA                  ; both bytes
        rts
; seg samples from src on
part:   rep #$20
        .a16
        lda wpos
        jsr sadr
        ldx src
        ldy seg
        lda _stereo
        bne @s
        lda _fine
        bne @mf
        jsr rmono
        bra @r
@mf:    jsr rmfin
        bra @r
@s:     jsr @one
        rep #$20
        .a16
        lda wpos
        ora #$8000
        jsr sadr
        rep #$20
        .a16
        lda src
        inc a
        inc a
        tax
        ldy seg
        sep #$20
        .a8
        jsr @one
@r:     rep #$20
        .a16
        lda seg
        asl
        asl
        asl
        clc
        adc src
        sta src
        lda wpos
        clc
        adc seg
        and #$7FFF
        sta wpos
        lda _queued
        clc
        adc seg
        sta _queued
        sep #$20
        .a8
        rts
@one:   lda _fine
        beq *+5
        jmp rfine
        jmp rfast

; the sector at BUF+_fd_off to the sound memory (there must be room for 294)
_feed:  NAT
        rep #$20
        .a16
        lda _bige
        ora _fine
        and #$0001
        eor #$0001              ; fast, low byte first: begin with the high byte
        clc
        adc _fd_off
        sta src
        lda #32768
        sec
        sbc wpos
        cmp #294
        bcc *+5
        lda #294
        sta seg
        pha
        sep #$20
        .a8
        jsr part
        rep #$20
        .a16
        pla
        eor #$FFFF
        sec
        adc #294
        beq @d
        sta seg
        sep #$20
        .a8
        jsr part
@d:     sep #$20
        .a8
        jsr poll
        EMU
        rts

; how fast is the computer? Loops of 1287 cycles during 4 clocks (0.199 s)
_speed: NAT
        rep #$20
        .a16
        ldy #0
        lda _clk
        sta ys
        clc
        adc #4
        sta seg
        sep #$20
        .a8
@l:     ldx #255
@d:     dex
        bne @d
        iny
        phy
        jsr poll
        ply
        ldx _clk
        cpx seg
        bne @l
        rep #$20
        .a16
        tya
        sta ys
        sep #$20
        .a8
        EMU
        lda ys
        ldx ys+1
        rts
