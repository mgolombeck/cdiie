; ================================================================
; CD//e - ProDOS, clock, keyboard, SmartPort (FujiNet), 6551 (modem), /RAM
; ================================================================
        .setcpu "65C02"
        .export _tit
        .import _titles, _t0, _tl
        .export _tick, _ticks, _mli, _mli_cmd, _mli_pb, _key, _vblwait
        .export _io_rd, _io_wr, _io_slot
        .export _sp_call, _sp_disp, _sp_cmd, _sp_list, _sp_cnt
        .export _ac_rx, _ac_buf, _ac_max, _ac_slot
        .export _ram_off, _ram_on, _quit
        .export _w_blk_in, _w_blk_out, _w_ptr, _w_n

        .bss
_ticks:  .res 2                 ; counts vertical blankings (1/50 or 1/60 s)
vbl:     .res 1
_mli_cmd: .res 1
_mli_pb: .res 2
_io_slot: .res 1                ; slot * 16
_sp_disp: .res 2
_sp_cmd: .res 1
_sp_list: .res 2
_sp_cnt: .res 2
_ac_buf: .res 2
_ac_max: .res 2
_ac_slot: .res 1
_w_ptr:  .res 2
_w_n:    .res 2
ramvec:  .res 2
ramdev:  .res 1
ramcnt:  .res 1

zp      = $F0
zn      = $F2
zi      = $F4

        .segment "LC"
; the name of title A: _titles + (A - t0) * tl
_tit:   sec
        sbc _t0
        tax
        inx
        lda #<_titles
        ldy #>_titles
        bra @n
@l:     clc
        adc _tl
        bcc @n
        iny
@n:     dex
        bne @l
        phy
        plx
        rts
; The IIe has no clock. Every waiting loop calls this; it sees the edges
; of the vertical blanking signal. A, X, Y are lost.
_tick:  lda $C019
        eor vbl
        bpl @r
        eor vbl                 ; = the new state
        sta vbl
        bpl @r
        inc _ticks
        bne @r
        inc _ticks+1
@r:     rts
; until the next one starts
_vblwait:
        lda _ticks
        pha
@l:     jsr _tick
        pla
        pha
        cmp _ticks
        beq @l
        pla
        rts

_key:   lda $C000
        bpl @n
        sta $C010
        and #$7F
        ldx #0
        rts
@n:     lda #0
        tax
        rts

        .code
; ProDOS call: _mli_cmd, _mli_pb. Returns the error code
_mli:   lda _mli_cmd
        sta @c
        lda _mli_pb
        sta @c+1
        lda _mli_pb+1
        sta @c+2
        jsr $BF00
@c:     .byte 0
        .word 0
        ldx #0
        cmp #0
        rts

; I/O registers of a card, always with a plain absolute address: indexed
; writes may read the register first, and a read of a data port (W5100,
; CoGS, 6551) moves it on.
        .export _io_reg
        .bss
_io_reg: .res 1
        .code
; register A (0..15) of the card at _io_slot
_io_rd: ora _io_slot
        ora #$80
        sta @l+1
@l:     lda $C080
        ldx #0
        rts
; value A to register _io_reg
_io_wr: pha
        lda _io_reg
        ora _io_slot
        ora #$80
        sta @l+1
        pla
@l:     sta $C080
        rts

; W5100: _w_n bytes between _w_ptr and the data port ($C0n7, address counts)
wset:   lda _w_ptr
        sta zp
        lda _w_ptr+1
        sta zp+1
        lda _io_slot
        ora #$87
        sta wi+1
        sta wo+1
        ldy #0
        ldx _w_n
        beq *+5
        inc _w_n+1
        rts
_w_blk_in:
        jsr wset
        lda _w_n+1
        beq wk_r
wi:     lda $C087
        sta (zp),y
        iny
        bne *+4
        inc zp+1
        dex
        bne wi
        dec _w_n+1
        bne wi
wk_r:     rts
_w_blk_out:
        jsr wset
        lda _w_n+1
        beq wx_r
wx_l:     lda (zp),y
wo:     sta $C087
        iny
        bne *+4
        inc zp+1
        dex
        bne wx_l
        dec _w_n+1
        bne wx_l
wx_r:     rts

; SmartPort call. Returns the error; _sp_cnt = bytes moved
_sp_call:
        lda _sp_disp
        sta @j+1
        lda _sp_disp+1
        sta @j+2
        lda _sp_cmd
        sta @c
        lda _sp_list
        sta @c+1
        lda _sp_list+1
        sta @c+2
        php
        sei
@j:     jsr $C70D
@c:     .byte 0
        .word 0
        stx _sp_cnt
        sty _sp_cnt+1
        bcs @e
        lda #0
        bra @x
@e:     cmp #0
        bne @x
        lda #$27
@x:     plp
        bit $CFFF               ; the card's ROM window is free again
        ldx #0
        cmp #0
        rts

; 6551: receive to _ac_buf until it is quiet for a moment, at most _ac_max
; bytes. RTS is on while there is room and off before returning, and what
; is still on its way is taken too (32 bytes are kept free for that).
_ac_rx:
.ifdef GS
        lda _ac_scc
        beq *+5
        jmp scc_rx
.endif
        lda _ac_buf
        sta zp
        lda _ac_buf+1
        sta zp+1
        stz zn
        stz zn+1
        stz zi
        php
        sei
        ldx _ac_slot
        lda #$0B                ; DTR on, RTS on, no interrupts
        sta $C08A,x
        lda _ac_max
        sec
        sbc #32
        sta _w_n
        lda _ac_max+1
        sbc #0
        sta _w_n+1
        ldy #0
@w:     lda $C089,x
        and #$08
        bne @g
        iny
        bne @w
        inc zi                  ; about 40 ms without a byte
        lda zi
        cmp #14
        bcc @w
        lda _ticks              ; the clock stood still meanwhile
        clc
        adc #3
        sta _ticks
        bcc @off
        inc _ticks+1
        bra @off
@g:     lda $C088,x
        sta (zp)
        inc zp
        bne *+4
        inc zp+1
        inc zn
        bne *+4
        inc zn+1
        stz zi
        ldy #0
        lda zn
        cmp _w_n
        lda zn+1
        sbc _w_n+1
        bcc @w
@off:   lda #$03                ; RTS off
        sta $C08A,x
        lda #30
        sta zi
        ldy #0
@t:     lda $C089,x
        and #$08
        beq @t1
        lda zn+1                ; still room?
        cmp _ac_max+1
        bcc @s
        lda zn
        cmp _ac_max
        bcs @drop
@s:     lda $C088,x
        sta (zp)
        inc zp
        bne *+4
        inc zp+1
        inc zn
        bne *+4
        inc zn+1
        bra @t2
@drop:  lda $C088,x
@t2:    ldy #0
@t1:    iny
        bne @t
        stz zi
        plp
        lda zn
        ldx zn+1
        rts

; ---------- /RAM uses the memory this program needs ----------
; taken out of the ProDOS device list, put back (empty) at the end
_ram_off:
        stz ramdev
        lda $BF98
        and #$30
        cmp #$30
        bne @r                  ; not 128 KB
        lda $BF26               ; slot 3, drive 2
        cmp $BF10
        bne @y
        lda $BF27
        cmp $BF11
        beq @r                  ; no device
@y:     ldx $BF31
@f:     lda $BF32,x
        and #$F0
        cmp #$B0
        beq @g
        dex
        bpl @f
        rts
@g:     lda $BF32,x
        sta ramdev
        lda $BF26
        sta ramvec
        lda $BF27
        sta ramvec+1
@m:     lda $BF33,x
        sta $BF32,x
        inx
        cpx $BF31
        bcc @m
        beq @m
        dec $BF31
        lda $BF10
        sta $BF26
        lda $BF11
        sta $BF27
        lda #1
        ldx #0
        rts
@r:     lda #0
        tax
        rts
_ram_on:
        lda ramdev
        beq @r
        inc $BF31
        ldx $BF31
        sta $BF32,x
        lda ramvec
        sta $BF26
        sta @j+1
        lda ramvec+1
        sta $BF27
        sta @j+2
        php
        sei
        lda #3                  ; FORMAT
        sta $42
        lda #$B0
        sta $43
        stz $44
        lda #$20
        sta $45
        stz $46
        stz $47
        bit $C08B               ; ProDOS itself
        bit $C08B
@j:     jsr $FF00
        bit $C080
        plp
@r:     rts

_quit:  jsr $BF00
        .byte $65
        .word @p
@p:     .byte 4,0
        .word 0
        .byte 0
        .word 0

; the C stack grows down from $BF00, whatever HIMEM says
        .export _stackinit
        .importzp sp
_stackinit:
        stz sp
        lda #$BF
        sta sp+1
        rts

.ifndef GS
; ---------- mouse: firmware of the AppleMouse card ----------
; A = offset of the entry ($12 SetMouse ... $19 InitMouse), _ms_a = its A.
; The monitor ROM is switched in for the call
        .export _ms_call, _ms_page, _ms_a, _jread, _jx, _jy
        .bss
_ms_page: .res 1                ; $Cn, 0 = no mouse
_ms_a:   .res 1
_jx:     .res 1
_jy:     .res 1
        .code
_ms_call:
        sta @e+1
        lda _ms_page
        sta @e+2
        sta @j+2
        tax
        asl
        asl
        asl
        asl
        tay
@e:     lda $C412
        sta @j+1
        php
        sei
        bit $C082
        lda _ms_a
@j:     jsr $C400
        bit $C080
        plp
        bit $CFFF
        rts

.else
        .export _ms_page, _jread, _jx, _jy
        .bss
_ms_page: .res 1
_jx:     .res 1
_jy:     .res 1
.endif
; ---------- joystick: 0..77, middle about 38, 90 = not connected ----------
        .segment "LC"
_jread: stz _jx
        stz _jy
        php
        sei
.ifdef GS
        lda $C036               ; the loop is counted for 1 MHz
        pha
        and #$7F
        sta $C036
.endif
        lda $C070
        ldy #90
@l:     lda $C064
        asl
        lda _jx
        adc #0
        sta _jx
        lda $C065
        asl
        lda _jy
        adc #0
        sta _jy
        dey
        bne @l
.ifdef GS
        pla
        sta $C036
.endif
        plp
        rts

.ifndef GS
        .code
; ---------- pointer: 8 dots, doubled, 11 rows, with what is under it ----------
        .export _pshow, _phide, _pvis, _px, _py
        .import dbll, rowlo, rowhi
PH      = 11
        .segment "LOWBSS"
psave:  .res PH*4
        .bss
_pvis:  .res 1
_px:    .res 2                  ; 0..558
_py:    .res 1                  ; 0..191
pcell:  .res 1
psh:    .res 1
pyy:    .res 1
pv:     .res 4                  ; picture
pm:     .res 4                  ; mask
prow:   .res 1
pidx:   .res 1
        .rodata
pmask:  .byte $03,$07,$0F,$1F,$3F,$7F,$FF,$FF,$3F,$73,$70
ppic:   .byte $00,$02,$06,$0E,$1E,$3E,$7E,$1E,$12,$20,$00
        .code
_pshow: lda _pvis
        beq *+3
        rts
        inc _pvis
        lda _px
        sta zp
        lda _px+1
        sta zp+1
        ldx #0                  ; cell and dot in it
@d:     lda zp+1
        bne @s
        lda zp
        cmp #7
        bcc @e
@s:     lda zp
        sec
        sbc #7
        sta zp
        bcs *+4
        dec zp+1
        inx
        bra @d
@e:     sta psh
        stx pcell
        lda _py
        sta pyy
        stz prow
        stz pidx
@r:     ldx prow
        lda pmask,x
        ldy #0
        jsr widen
        ldx prow
        lda ppic,x
        ldy #3
        jsr widen
        stz pm+3
        stz pv+3
        ldx #0                  ; four cells
@c:     jsr padr
        bcs @cn
        ldy pidx
        lda (zp)
        sta psave,y
        lda pm,x                ; seven bits of the mask
        and #$7F
        eor #$7F
        and (zp)
        sta zn
        lda pv,x
        and #$7F
        ora zn
        sta (zp)
@cn:    bit $C054
        jsr next7
        inc pidx
        inx
        cpx #4
        bne @c
        inc prow
        lda prow
        cmp #PH
        bne @r
        rts
; A -> 16 dots, shifted by psh, in pm (Y=0) or pv (Y=3)
widen:  pha
        and #15
        tax
        lda dbll,x
        sta zi
        pla
        lsr
        lsr
        lsr
        lsr
        tax
        lda dbll,x
        sta zi+1
        stz zn
        ldx psh
        beq @o
@s:     asl zi
        rol zi+1
        rol zn
        dex
        bne @s
@o:     lda zi
        cpy #0
        bne @p
        sta pm
        lda zi+1
        sta pm+1
        lda zn
        sta pm+2
        rts
@p:     sta pv
        lda zi+1
        sta pv+1
        lda zn
        sta pv+2
        rts
; one bit to the left: the next cell is then in the next byte
next7:  asl pm
        rol pm+1
        rol pm+2
        rol pm+3
        asl pv
        rol pv+1
        rol pv+2
        rol pv+3
        rts
; address of cell pcell+X in row pyy+prow -> zp, half selected. C=1: off the screen
padr:   lda pyy
        clc
        adc prow
        bcs @no
        cmp #192
        bcs @no
        tay
        txa
        clc
        adc pcell
        cmp #80
        bcs @no
        lsr
        bcs @m
        bit $C055
@m:     clc
        adc rowlo,y
        sta zp
        lda rowhi,y
        sta zp+1
        clc
@no:    rts
_phide: lda _pvis
        beq @x
        stz _pvis
        stz prow
        stz pidx
@r:     ldx #0
@c:     jsr padr
        bcs @cn
        ldy pidx
        lda psave,y
        sta (zp)
@cn:    bit $C054
        inc pidx
        inx
        cpx #4
        bne @c
        inc prow
        lda prow
        cmp #PH
        bne @r
@x:     rts
.else

; ---------- the built-in serial ports: SCC 8530, _ac_scc = 2 modem, 1 printer ----------
; (registers and settings as in GS/OS95)
        .export _ac_scc, _scc_init, _scc_put, _scc_rts
        .bss
_ac_scc: .res 1
        .code
scx:    ldx #0                  ; channel B: $C038/$C03A, A: $C039/$C03B
        lda _ac_scc
        and #1
        beq *+3
        inx
        rts
.macro  wreg r, v
        lda #r
        sta $C038,x
        lda #v
        sta $C038,x
.endmacro
scb:    .byte 10,4,0            ; 9600, 19200, 57600
_scc_init:
        tay
        jsr scx
        lda $C038,x             ; register pointer back to 0
        wreg 4,$44
        wreg 3,$C0
        wreg 5,$E2
        wreg 11,$50
        lda #12
        sta $C038,x
        lda scb,y
        sta $C038,x
        wreg 13,0
        wreg 14,0
        wreg 14,1
        wreg 3,$C1
        wreg 5,$EA
        wreg 15,0
        wreg 1,0
        rts
_scc_rts:
        jsr scx
        wreg 5,$EA              ; DTR, RTS on
        rts
_scc_put:
        pha
        jsr scx
        ldy _ticks
@w:     lda $C038,x
        and #4
        bne @g
        phy
        phx
        jsr _tick
        plx
        ply
        tya
        eor _ticks              ; at most about 1 s
        and #64
        beq @w
@g:     pla
        sta $C03A,x
        rts
; as _ac_rx: everything until it is quiet for about 40 ms
scc_rx: lda _ac_buf
        sta zp
        lda _ac_buf+1
        sta zp+1
        stz zn
        stz zn+1
        jsr _scc_rts
        php
        sei
        lda _ac_max
        sec
        sbc #32
        sta _w_n
        lda _ac_max+1
        sbc #0
        sta _w_n+1
@q:     lda _ticks
        sta zi
@w:     lda $C038,x
        lsr
        bcs @g
        phx
        jsr _tick
        plx
        lda _ticks
        sec
        sbc zi
        cmp #4
        bcc @w
        bra @off
@g:     jsr @take
        lda zn
        cmp _w_n
        lda zn+1
        sbc _w_n+1
        bcc @q
@off:   wreg 5,$E8              ; RTS off, then what is still on its way
        lda _ticks
        sta zi
@t:     lda $C038,x
        lsr
        bcc @t1
        lda zn+1
        cmp _ac_max+1
        bcc @s
        lda zn
        cmp _ac_max
        bcs @drop
@s:     jsr @take
        bra @t2
@drop:  lda $C03A,x
@t2:    lda _ticks
        sta zi
@t1:    phx
        jsr _tick
        plx
        lda _ticks
        sec
        sbc zi
        cmp #3
        bcc @t
        plp
        lda zn
        ldx zn+1
        rts
@take:  lda $C03A,x
        sta (zp)
        inc zp
        bne *+4
        inc zp+1
        inc zn
        bne *+4
        inc zn+1
        rts
.endif
