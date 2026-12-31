; ================================================================
; CD//gs - super hi-res graphics, memory, cover printing. 65816.
; The program itself runs in emulation mode (C, cc65); the routines here
; switch to native mode for the time they work, with interrupts off.
;
; Three banks from the Memory Manager:
;   A  $0000 16 positions of the disc (Daniel's)    $C000 overlays NET, PANEL
;   B  $0000 the same with the cover                $C000 cover 80 x 80, $D900 other overlays
;   C  $0000 picture, $8000 chosen buttons, $8C00 full bar, $9600 fonts, $C300 LZW tables
; ================================================================
        .setcpu "65816"
        .export _gs_mem, _gs_free, _gfx_on, _gfx_off, _bnk
        .export _aux_put, _aux_get, _am_src, _am_dst, _am_n, _am_bk
        .export _rect, _rc_sb, _rc_src, _rc_ss, _rc_dst, _rc_w, _rc_h, _scr_restore
        .export _tx_h, _tx_off, _tx_clear, _tx_put, _tx_blit, _tx_x, _tx_y, _tx_w, _tx_p, _tx_font, _tx_col, _gwid
        .export _cell, _cl_c, _cl_l, _cl_inv, _fill, _fl_y0, _fl_y1
        .export _pal_put, _scb_set, _pr_begin, _pr_row, _dith_row, _nl
        .export _qmap, _qr, _qg, _qb, _pr, _pg_, _pb, _gr, _gg, _gb_, _remap, _dapal
        .export fnt
        .export _lz_put, _lz_walk, _lz_cur, _lz_clr, _lz_first, _lz_stk
        .export _pshow, _phide, _pvis, _px, _py
        .import _tick

        .include "../build/gs/rotgs.inc.h"
COV     = $C000                 ; bank B
LZS     = $C300                 ; bank C
SHR     = $E1
SCR     = $2000

zs      = $D0                   ; long pointers
zd      = $D3
ze      = $D6
zu      = $D9
zv      = $DB
zux     = $DD
zvx     = $DF
za      = $E1
zb      = $E2
zn      = $E3
zt      = $E5
zx      = $E7
zc      = $E9
zw      = $EB
zy      = $ED

.macro  native                  ; interrupts off, 16 bits
        php
        sei
        clc
        xce
        rep #$30
        .a16
        .i16
.endmacro
.macro  emul
        sec
        xce
        .a8
        .i8
        plp
.endmacro

        .bss
_bnk:   .res 3                  ; the banks A, B, C
hnd:    .res 12
uid:    .res 2
own:    .res 1
_am_src: .res 2
_am_dst: .res 2
_am_n:  .res 2
_am_bk: .res 1                  ; 0 A, 1 B, 2 C
_rc_sb: .res 1                  ; bank of the source
_rc_src: .res 2
_rc_ss: .res 2                  ; bytes from row to row in the source
_rc_dst: .res 2
_rc_w:  .res 2
_rc_h:  .res 2
_tx_x:  .res 2
_tx_y:  .res 1
_tx_w:  .res 2                  ; width of the field in dots
_tx_p:  .res 2                  ; pen
_tx_font: .res 1
_tx_col: .res 1
_tx_h:  .res 1                  ; rows of the field
_tx_off: .res 2                 ; where the letters begin in it: row * 160
colh:   .res 1
_cl_c:  .res 1
_cl_l:  .res 1
_cl_inv: .res 1
_fl_y0: .res 1
_fl_y1: .res 1
s29:    .res 1
s34:    .res 1
_lz_cur: .res 2
_lz_clr: .res 2
_lz_first: .res 1
        .segment "LOWBSS"
_nl:    .res 216
        .bss
tbuf:   .res 17*160
_qr:    .res 1
_qg:    .res 1
_qb:    .res 1
_pr:    .res 16                 ; palette being matched
_pg_:   .res 16
_pb:    .res 16
_gr:    .res 256                ; colours of the GIF
_gg:    .res 256
_gb_:   .res 256
_dapal: .res 32                 ; Daniel's palette
map:    .res 1024               ; GIF colour -> dot: rows 0/1, left (high nibble) / right
rmap:   .res 256                ; Daniel's colours of two dots -> the new palette
        .segment "LOWBSS"
sqt:    .res 512
        .bss
pu:     .res 2*NF
pv:     .res 2*NF
_lz_stk = $0200

        .rodata
        .include "../build/gs/rotgs.inc"
covrow: .repeat 81, I
        .word COV+I*80
        .endrepeat
rowt:   .repeat 200, I
        .word SCR+I*160
        .endrepeat

        .code
; ---------- memory ----------
; three whole banks. Returns 1 or 0
_gs_mem:
        native
        stz own
        pea 0
        ldx #$0202              ; MMStartUp
        jsl $E10000
        pla
        bcc @id
        pea 0                   ; started without an identity: get one
        pea $1000
        ldx #$2003              ; GetNewID, application
        jsl $E10000
        pla
        bcc @id
        jmp @no
@id:    sta uid
        ldx #0
@h:     phx
        pea 0
        pea 0
        pea 1                   ; $010000 bytes
        pea 0
        lda uid
        pha
        pea $C01C               ; locked, fixed, one bank, no special memory, page
        pea 0
        pea 0
        ldx #$0902              ; NewHandle
        jsl $E10000
        pla
        ply                     ; (ply/pla keep the carry)
        plx
        bcc *+5
        jmp @no
        sta hnd,x
        sta zs
        tya
        sta hnd+2,x
        sta zs+2                ; (uses zs+2 and zs+3)
        phy
        ldy #2
        lda [zs],y              ; the address: bank
        ply
        phx
        pha
        txa
        lsr
        lsr
        tax
        pla
        sep #$20
        .a8
        sta _bnk,x
        inc own
        rep #$20
        .a16
        plx
        inx
        inx
        inx
        inx
        cpx #12
        bcc @h
        ; squares / 16
        ldx #0
@q:     txa
        lsr
        sta zs
        stz zd
        ldy #8
@m:     asl zd
        lda zs
        asl
        sta zs
        bit #$0100
        beq @m0
        txa
        lsr
        clc
        adc zd
        sta zd
@m0:    dey
        bne @m
        lda zd
        lsr
        lsr
        lsr
        lsr
        sta sqt,x
        inx
        inx
        cpx #512
        bcc @q
        emul
        lda #1
        ldx #0
        rts
        .a16
        .i16
@no:    emul
        jsr _gs_free
        lda #0
        tax
        rts
_gs_free:
        lda own
        beq @r
        dec own
        lda own
        asl
        asl
        native
        and #$00FF
        tax
        lda hnd+2,x
        pha
        lda hnd,x
        pha
        ldx #$1002              ; DisposeHandle
        jsl $E10000
        emul
        bra _gs_free
@r:     rts

; ---------- mode ----------
_gfx_on:
        lda $C029
        sta s29
        lda $C034
        sta s34
        and #$F0
        sta $C034
        lda #$41                ; first the memory in order (bit 6), then the picture,
        sta $C029               ; then show it: written before, it would be scrambled
        jsr _scr_restore
        lda #$C1
        sta $C029
        rts
_gfx_off:
        lda s29
        and #$7F
        ora #$01
        sta $C029
        lda s34
        sta $C034
        rts

; ---------- blocks ----------
; zs+2:zs -> zd+2:zd, zn bytes
blk:    lda zs+2
        sta @m+2
        lda zd+2
        sta @m+1
        phb
        native
        ldx zs
        ldy zd
        lda zn
        beq @e
        dec a
@m:     .byte $54,0,0           ; MVN
@e:     emul
        plb
        rts
; main memory _am_src -> _am_bk:_am_dst and back
_aux_put:
        ldx _am_bk
        lda _bnk,x
        sta zd+2
        stz zs+2
        bra fgo
_aux_get:
        ldx _am_bk
        lda _bnk,x
        sta zs+2
        stz zd+2
fgo:    ldx #1
@l:     lda _am_src,x
        sta zs,x
        lda _am_dst,x
        sta zd,x
        lda _am_n,x
        sta zn,x
        dex
        bpl @l
        jmp blk

; _rc_h rows of _rc_w bytes from _rc_sb:_rc_src to the screen
_rect:  lda _rc_sb
        sta @m+2
        phb
        native
        lda _rc_w
        beq @x
        dec a
        sta zw
        lda _rc_ss
        sec
        sbc _rc_w
        sta zu
        lda #160
        sec
        sbc _rc_w
        sta zv
        lda _rc_h
        and #$00FF
        sta zc
        ldx _rc_src
        ldy _rc_dst
@r:     lda zw
@m:     .byte $54,SHR,0
        txa
        clc
        adc zu
        tax
        tya
        clc
        adc zv
        tay
        dec zc
        bne @r
@x:     emul
        plb
        rts
; Daniel's picture with its palette and line table
_scr_restore:
        lda _bnk+2
        sta zs+2
        lda #SHR
        sta zd+2
        stz zs
        stz zs+1
        stz zd
        lda #>SCR
        sta zd+1
        stz zn
        lda #$80
        sta zn+1
        jmp blk
; palette A (0-15) from _am_src
_pal_put:
        asl
        asl
        asl
        asl
        asl                     ; * 32; carry: 8 and up
        sta zd
        lda #$9E
        adc #0
        sta zd+1
        lda #SHR
        sta zd+2
        lda _am_src
        sta zs
        lda _am_src+1
        sta zs+1
        stz zs+2
        lda #32
        sta zn
        stz zn+1
        jmp blk
; lines _fl_y0.._fl_y1 get the control byte A
_scb_set:
        ldx _fl_y0
        phb
        pha
        lda #SHR
        pha
        plb
        pla
        native
        pha
        txa
        and #$00FF
        tax
        pla
        sep #$20
        .a8
@l:     sta $9D00,x
        inx
        pha
        txa
        dec a
        cmp f:_fl_y1
        pla
        bcc @l
        rep #$20
        .a16
        emul
        plb
        rts

        .segment "LC"
; ---------- text, 320 dots, any width ----------
_tx_clear:
        native
        ldx #17*160-2
@l:     stz tbuf,x
        dex
        dex
        bpl @l
        stz _tx_p
        emul
        lda _tx_col
        asl
        asl
        asl
        asl
        sta colh
        rts
; character A -> index
idx:    cmp #$C0
        bcs @h
        cmp #$80
        bcs @q
        sec
        sbc #32
        bcs @r
@q:     lda #'?'-32
@r:     rts
@h:     sbc #$60
        rts
; width of the character A in the font _tx_font
_gwid:  jsr idx
        sta zt
        stz zt+1
        jsr fbase
        ldy zt
        lda [zs],y
        ldx #0
        rts
; zs = widths of the font
fbase:  lda _tx_font
        asl
        tax
        lda fnt,x
        sta zs
        lda fnt+1,x
        sta zs+1
        lda _bnk+2
        sta zs+2
        rts
_tx_put:
        jsr idx
        sta zt
        stz zt+1
        jsr fbase
        native
        txa
        and #$00FF
        tax
        lda fnh,x
        sta zc                  ; rows
        ldy zt
        lda [zs],y
        and #$00FF
        sta zw
        clc
        adc _tx_p
        cmp _tx_w
        bcc @ok
        beq @ok
        jmp @out
@ok:    lda zt                  ; glyph = 160 + index * rows * 2
        asl
        sta zt
        lda #160
        ldx zc
@mu:    clc
        adc zt
        dex
        bne @mu
        tay
        lda _tx_off
        sta zy                  ; offset of the row in tbuf
@row:   lda [zs],y
        sta zb                  ; (uses zb and zn)
        iny
        iny
        phy
        lda _tx_p
        and #1
        sta zx
        lda _tx_p
        lsr
        clc
        adc zy
        tax
@px:    lda zb
        beq @nr
        asl zb
        bcc @no
        sep #$20
        .a8
        lda zx
        bne @odd
        lda tbuf,x
        ora colh
        bra @st
@odd:   lda tbuf,x
        ora _tx_col
@st:    sta tbuf,x
        rep #$20
        .a16
@no:    lda zx
        eor #1
        sta zx
        bne @px
        inx
        bra @px
@nr:    ply
        lda zy
        clc
        adc #160
        sta zy
        dec zc
        bne @row
        lda _tx_p
        clc
        adc zw
        sta _tx_p
@out:   emul
        rts
; the field to the screen at _tx_x (even), _tx_y
_tx_blit:
        lda _tx_h
        sta _rc_h
        stz _rc_h+1
        lda #160
        sta _rc_ss
        stz _rc_ss+1
        lda #<tbuf
        sta _rc_src
        lda #>tbuf
        sta _rc_src+1
        stz _rc_sb
        native
        lda _tx_w
        lsr
        sta _rc_w
        lda _tx_y
        and #$00FF
        asl
        tax
        lda _tx_x
        lsr
        clc
        adc rowt,x
        sta _rc_dst
        emul
        jmp _rect

        .segment "LC"
; ---------- panels: 640 dots, 80 x 24 characters ----------
; four colours: 0 ground, 1 bar, 2 grey, 3 white
exp4:   .byte $00,$03,$0C,$0F,$30,$33,$3C,$3F,$C0,$C3,$CC,$CF,$F0,$F3,$FC,$FF
_cell:  jsr idx
        sta zt
        stz zt+1
        lda _bnk+2
        sta zs+2
        lda #SHR
        sta zd+2
        native
        lda zt
        asl
        asl
        asl
        asl
        clc
        adc fnt+4
        clc
        adc #161                ; the high byte of the first row
        sta zs
        lda _cl_l
        and #$00FF
        asl
        asl
        asl
        clc
        adc #4
        asl
        tax
        lda _cl_c
        and #$00FF
        asl
        clc
        adc rowt,x
        sta zd
        ldx _cl_inv-1           ; 1, 3: one more row at the top, so that the letters do not touch the edge
        lda _cl_inv
        lsr
        bcc @z
        lda zd
        sbc #160
        sta zd
        lda #0
        cpx #$0200
        bcc @y
        lda #$5555
@y:     sta [zd]
        lda zd
        clc
        adc #160
        sta zd
@z:     lda #8
        sta zc
        sep #$20
        .a8
@r:     lda [zs]                ; upright strokes two dots wide, but a gap stays a gap
        asl
        eor #$FF
        sta zc+1
        lda [zs]
        lsr
        and zc+1
        ora [zs]
        sta zc+1
        lsr
        lsr
        lsr
        lsr
        jsr one
        sta [zd]
        lda zc+1
        and #15
        jsr one
        ldy #1
        sta [zd],y
        rep #$20
        .a16
        inc zs
        inc zs
        lda zd
        clc
        adc #160
        sta zd
        sep #$20
        .a8
        dec zc
        bne @r
        rep #$20
        .a16
        emul
        rts
        .a8
        .i16
one:    pha                     ; A = 0..15 -> four dots
        lda #0
        xba
        pla
        tax
        lda exp4,x
        ldx _cl_inv-1           ; (only its high byte counts)
        cpx #$0200
        bcc @n
        ora #$55                ; the bar behind it
@n:     rts
        .i8
; lines _fl_y0.._fl_y1 filled with the byte A
_fill:  sta zt
        sta zt+1
        phb
        lda #SHR
        pha
        plb
        native
        lda f:_fl_y0
        and #$00FF
        sta zc
@r:     lda zc
        asl
        tax
        lda f:rowt,x
        tax
        ldy #80
        lda zt
@l:     sta a:0,x
        inx
        inx
        dey
        bne @l
        inc zc
        lda f:_fl_y1
        and #$00FF
        cmp zc
        bcs @r
        emul
        plb
        rts

; ---------- the cover ----------
; best of the 16 colours for _qr/_qg/_qb: 2 * r + 4 * g + b. zn = first colour to use
near:   .a16
        .i16
        lda #$FFFF
        sta zw
        ldx #15
@c:     lda _qr
        and #$00FF
        sta zu
        lda _pr,x
        and #$00FF
        sec
        sbc zu
        bpl @p1
        eor #$FFFF
        inc a
@p1:    asl
        tay
        lda sqt,y
        asl
        sta zt
        lda _qg
        and #$00FF
        sta zu
        lda _pg_,x
        and #$00FF
        sec
        sbc zu
        bpl @p2
        eor #$FFFF
        inc a
@p2:    asl
        tay
        lda sqt,y
        asl
        asl
        clc
        adc zt
        cmp zw
        bcs @n
        sta zt
        lda _qb
        and #$00FF
        sta zu
        lda _pb,x
        and #$00FF
        sec
        sbc zu
        bpl @p3
        eor #$FFFF
        inc a
@p3:    asl
        tay
        lda sqt,y
        clc
        adc zt
        cmp zw
        bcs @n
        sta zw
        stx zy
@n:     dex
        bpl @c
        lda zy
        rts
; dot in the 2 x 2 pattern: row 0 left, right, row 1 left, right
dof:    .word .loword(-18),6,18,.loword(-6)
; GIF colour A: its four dots to map. Called for one colour, so that the clock goes on
_qmap:  sta zx
        stz zx+1
        native
        ldx zx
        lda _gr,x
        and #$00FF
        sta zs
        lda _gg,x
        and #$00FF
        sta zd
        lda _gb_,x
        and #$00FF
        sta ze
        stz zc
@d:     ldx zc
        lda zs
        jsr clip
        sep #$20
        .a8
        sta _qr
        rep #$20
        .a16
        lda zd
        jsr clip
        sep #$20
        .a8
        sta _qg
        rep #$20
        .a16
        lda ze
        jsr clip
        sep #$20
        .a8
        sta _qb
        rep #$20
        .a16
        jsr near
        sta zt
        lda zc                  ; 0,2,4,6 -> table
        bit #2
        bne @o
        asl zt
        asl zt
        asl zt
        asl zt
@o:     xba
        lsr                     ; * 128: 256 bytes for each dot
        clc
        adc zx
        tax
        sep #$20
        .a8
        lda zt
        sta map,x
        rep #$20
        .a16
        inc zc
        inc zc
        lda zc
        cmp #8
        bcc @d
        emul
        rts
        .a16
        .i16
clip:   clc
        adc dof,x
        bpl *+5
        lda #0
        cmp #256
        bcc @r
        lda #255
@r:     rts
        .a8
        .i8
; Daniel's palette at _am_src: his colours in the new palette, for the edge and the hub
_remap: ldx _am_src
        stx zs
        ldx _am_src+1
        stx zs+1
        stz zs+2
        native
        stz zc
@l:     ldy zc
        lda [zs],y
        sta zd
        and #$000F
        jsr x17
        sta _qb                 ; (writes one byte more, set next)
        lda zd
        lsr
        lsr
        lsr
        lsr
        pha
        and #$000F
        jsr x17
        sep #$20
        .a8
        sta _qg
        rep #$20
        .a16
        pla
        lsr
        lsr
        lsr
        lsr
        and #$000F
        jsr x17
        sep #$20
        .a8
        sta _qr
        rep #$20
        .a16
        jsr near
        ldy zc
        sep #$20
        .a8
        pha
        tyx
        sta pu,x                ; (free until the printing starts)
        pla
        rep #$20
        .a16
        inc zc
        inc zc
        lda zc
        cmp #32
        bcc @l
        ldx #255
@t:     txa
        and #15
        asl
        tay
        lda pu,y
        and #15
        sta zt
        txa
        lsr
        lsr
        lsr
        and #$001E
        tay
        lda pu,y
        and #15
        asl
        asl
        asl
        asl
        ora zt
        sep #$20
        .a8
        sta rmap,x
        rep #$20
        .a16
        dex
        bpl @t
        emul
        rts
        .a16
        .i16
x17:    sta zt
        asl
        asl
        asl
        asl
        ora zt
        rts
        .a8
        .i8

        .code
_pr_begin:
        native
        ldx #2*NF-2
@l:     lda rt_u0,x
        sta pu,x
        lda rt_v0,x
        sta pv,x
        dex
        dex
        bpl @l
        emul
        rts
; one dot: colour of the cover at zu, zv; then a step to the right
.macro  dot tab
        lda zv+1
        and #$00FF
        asl
        tax
        lda covrow,x
        sta zt
        lda zu+1
        and #$00FF
        clc
        adc zt
        tay
        lda [ze],y
        and #$00FF
        tax
        lda zu
        clc
        adc zux
        sta zu
        lda zv
        clc
        adc zvx
        sta zv
        lda tab,x
.endmacro
; row A (0..NR-1) of all positions
_pr_row:
        tax
        lda sp_a,x
        sta za
        lda sp_b,x
        sta zb
        phx
        lda sp_c,x
        sta @c1+1
        lda sp_d,x
        inc a
        sta @c2+1
        stz @c1+2
        stz @c2+2
        lda _bnk
        sta zs+2
        lda _bnk+1
        sta zd+2
        sta ze+2
        stz ze
        stz ze+1
        pla
        sta zt
        stz zt+1
        native
        lda zt                  ; * 40
        asl
        asl
        adc zt
        asl
        asl
        asl
        sta zs
        sta zd
        lda zt
        and #1
        sta zy
        stz zc
@f:     ldx zc
        lda pu,x
        sta zu
        clc
        adc rt_uy,x
        sta pu,x
        lda pv,x
        sta zv
        clc
        adc rt_vy,x
        sta pv,x
        lda rt_ux,x
        sta zux
        lda rt_vx,x
        sta zvx
        ldy #0
@b:     sty zx
        tya
        sep #$20
        .a8
        cmp za
        rep #$20
        .a16
        bcc @oldj
        sep #$20
        .a8
        cmp zb
        rep #$20
        .a16
        beq @in
        bcs @oldj
@in:
@c1:    cpy #0
        bcc @new
@c2:    cpy #0
        bcs @new
@oldj:  jmp @old
@new:   lda zy
        beq *+5
        jmp @r1
        dot map
        and #$00F0
        sta zw
        dot map+256
        jmp @mk
@r1:    dot map+512
        and #$00F0
        sta zw
        dot map+768
@mk:    and #$000F
        ora zw
        ldy zx
        sep #$20
        .a8
        sta [zd],y
        rep #$20
        .a16
        bra @nx
@old:   lda [zs],y
        and #$00FF
        tax
        sep #$20
        .a8
        lda rmap,x
        sta [zd],y
        rep #$20
        .a16
        lda zu
        clc
        adc zux
        clc
        adc zux
        sta zu
        lda zv
        clc
        adc zvx
        clc
        adc zvx
        sta zv
@nx:    ldy zx
        iny
        cpy #40
        bcs @fe
        jmp @b
@fe:    lda zs
        clc
        adc #FSIZE
        sta zs
        sta zd
        inc zc
        inc zc
        lda zc
        cmp #2*NF
        bcs @e
        jmp @f
@e:     emul
        rts

; _nl = 216 GIF colours to screen row A, dots 52..267
_dith_row:
        sta zt
        stz zt+1
        lda #SHR
        sta zd+2
        native
        lda zt
        and #1
        sta zy
        lda zt
        asl
        tax
        lda rowt,x
        clc
        adc #26
        sta zd
        ldy #0
@l:     tya
        asl
        tax
        lda _nl+1,x
        and #$00FF
        sta zt
        lda _nl,x
        and #$00FF
        tax
        lda zy
        bne @o
        lda map,x
        ldx zt
        and #$00F0
        sta zw
        lda map+256,x
        bra @m
@o:     lda map+512,x
        ldx zt
        and #$00F0
        sta zw
        lda map+768,x
@m:     and #$000F
        ora zw
        sep #$20
        .a8
        sta [zd],y
        rep #$20
        .a16
        iny
        cpy #108
        bcc @l
        emul
        rts

        .segment "LC"
; ---------- LZW tables: suffix, prefix low, prefix high, 4 KB each ----------
_lz_put:
        sta zs
        txa
        clc
        adc #>LZS
        sta zs+1
        lda _bnk+2
        sta zs+2
        lda _lz_first
        sta [zs]
        lda zs+1
        clc
        adc #$10
        sta zs+1
        lda _lz_cur
        sta [zs]
        lda zs+1
        clc
        adc #$10
        sta zs+1
        lda _lz_cur+1
        sta [zs]
        rts
_lz_walk:
        tax
        lda _lz_cur
        sta zs
        lda _lz_cur+1
        sta zs+1
        lda _bnk+2
        sta zs+2
@l:     lda zs+1
        cmp _lz_clr+1
        bcc @lit
        bne @t
        lda zs
        cmp _lz_clr
        bcc @lit
@t:     lda zs+1
        clc
        adc #>LZS
        sta zs+1
        lda [zs]
        dex
        sta _lz_stk,x
        lda zs+1
        clc
        adc #$10
        sta zs+1
        lda [zs]
        tay
        lda zs+1
        clc
        adc #$10
        sta zs+1
        lda [zs]
        sta zs+1
        sty zs
        cpx #2
        bcs @l
@lit:   lda zs
        dex
        sta _lz_stk,x
        sta _lz_first
        txa
        ldx #0
        rts

; ---------- pointer: 8 x 11 dots, right in both modes ----------
PH      = 11
        .bss
_pvis:  .res 1
_px:    .res 2                  ; 0..319
_py:    .res 1                  ; 0..199
        .segment "LOWBSS"
psave:  .res PH*5
        .bss
prow:   .res 1
pidx:   .res 1
pm:     .res 5
pv_:    .res 5
        .rodata
pmask:  .byte $C0,$E0,$F0,$F8,$FC,$FE,$FF,$FF,$FC,$CE,$0E
ppic:   .byte $00,$40,$60,$70,$78,$7C,$7E,$78,$48,$04,$00
        .code
paddr:  lda _px+1               ; zd = place on the screen
        lsr
        lda _px
        ror
        sta zx
        lda _py
        clc
        adc prow
        cmp #200
        bcs @r                  ; C=1: below the edge
        stz zt+1
        asl
        rol zt+1
        clc
        adc #<rowt
        sta zt
        lda zt+1
        adc #>rowt
        sta zt+1
        lda (zt)
        clc
        adc zx
        sta zd
        ldy #1
        lda (zt),y
        adc #0
        sta zd+1
        lda #SHR
        sta zd+2
        clc
@r:     rts
_pshow: lda _pvis
        beq *+3
        rts
        inc _pvis
        stz prow
        stz pidx
@r:     jsr paddr
        bcc *+3
        rts
        ldx prow
        lda pmask,x
        ldx #0
        jsr wid
        ldx prow
        lda ppic,x
        ldx #5
        jsr wid
        ldx #0
@b:     txa                     ; not beyond the right edge
        clc
        adc zx
        bcs @n
        cmp #160
        bcs @n
        txa
        tay
        lda [zd],y
        phx
        ldx pidx
        sta psave,x
        plx
        and pm,x
        ora pv_,x
        sta [zd],y
@n:     inc pidx
        inx
        cpx #5
        bne @b
        inc prow
        lda prow
        cmp #PH
        bne @r
        rts
; eight dots A, shifted by one if the pointer is at an odd place: mask (X=0, inverted) or picture (X=5)
wid:    sta za
        stz zb
        lda _px
        lsr
        bcc @e
        lsr za
        ror zb
@e:     ldy #5
@l:     lda #0
        asl zb
        rol za
        bcc *+4
        ora #$F0
        asl zb
        rol za
        bcc *+4
        ora #$0F
        cpx #5
        bcs @p
        eor #$FF
@p:     sta pm,x
        inx
        dey
        bne @l
        rts
_phide: lda _pvis
        beq @x
        stz _pvis
        stz prow
        stz pidx
@r:     jsr paddr
        bcs @x
        ldy #0
@b:     tya
        clc
        adc zx
        bcs @n
        cmp #160
        bcs @n
        ldx pidx
        lda psave,x
        sta [zd],y
@n:     inc pidx
        iny
        cpy #5
        bne @b
        inc prow
        lda prow
        cmp #PH
        bne @r
@x:     rts
