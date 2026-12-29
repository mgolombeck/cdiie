; ================================================================
; Pictures packed by tools/pack.py. _unpack(pages): file is open; every
; 256 bytes go to _uflush() in _lz_stk, the file comes through _nb
; ================================================================
        .setcpu "65C02"
        .export _unpack
        .import _uflush, _ufill, _lz_stk, _nb
        .bss
pages:  .res 1
ri:     .res 1
wi:     .res 1
.ifdef GS
        .segment "LC"
.else
        .segment "OVPAN"
.endif
_unpack:
        sta pages
        stz ri
        stz wi
@l:     jsr gb
        cmp #$80
        bcs @run
        tax
        inx
@c:     jsr gb
        jsr pb
        dex
        bne @c
        bra @n
@run:   and #$7F
        tax
        inx
        jsr gb
@r:     jsr pb
        dex
        bne @r
@n:     lda pages
        bne @l
        rts
gb:     ldy ri
        bne @g
        phx
        jsr _ufill
        plx
        ldy #0
@g:     inc ri
        lda _nb,y
        rts
pb:     ldy wi
        sta _lz_stk,y
        inc wi
        bne @r
        pha
        phx
        jsr _uflush
        plx
        pla
        dec pages
@r:     rts
