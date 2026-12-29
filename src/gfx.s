; ================================================================
; CD//e - double hi-res graphics, auxiliary memory, cover printing
; 65C02. Everything that reads auxiliary memory with RAMRD on lives in
; the language card ("LC"), because RAMRD also switches the memory the
; program itself runs in ($0200-$BFFF).
;
; Auxiliary memory:
;   $0800-$17FF  cover, 64 x 64, one GIF colour number per dot
;   $1800-$1FFF  RGB 4:4:4 -> double hi-res colour, two per byte
;   $2000-$3FFF  screen
;   $4000-$8D57  12 positions of the disc, 75 rows of 11 aux + 11 main
;   $8E00-$BDFF  LZW tables (suffix, prefix low, prefix high)
;   $BE00-$BFFF  GIF colour -> two double hi-res colours, even/odd rows
;   language card: copy of the empty screen (16 KB)
; ================================================================
        .setcpu "65C02"
        .importzp ptr1, ptr2, ptr3, tmp1, tmp2, tmp3, tmp4
        .export _gfx_on, _gfx_off, _scr_clear
        .export _tx_clear, _tx_put, _tx_blit
        .export _tx_cell, _tx_sh, _tx_dbl, _tx_inv, _bl_col, _bl_y, _bl_n
        .export _ln_put, _ln_eor, _ln_buf, _ln_y0, _ln_y1, _ln_c0, _ln_c1
        .export _disc_blit, _aux_put, _aux_get, _am_src, _am_dst, _am_n
        .export _stash, _pr_begin, _pr_row, _dith_row, _lz_tab, _nl
        .export _lz_put, _lz_walk, _lz_cur, _lz_clr, _lz_first, _lz_stk
        .export _fwid

RAMRDM  = $C002
RAMRDX  = $C003
RAMWRTM = $C004
RAMWRTX = $C005
ALTZPM  = $C008
ALTZPX  = $C009
PAGE1   = $C054                 ; with 80STORE: main half of the screen
PAGE2   = $C055                 ;               auxiliary half

NF      = 12
NR      = 75
DY      = 27                    ; first row of the disc

zs      = $D0                   ; source
zd      = $D2                   ; destination
zu      = $D4                   ; u, 8.8
zv      = $D6
zux     = $D8
zvx     = $DA
zp1     = $DC
zt      = $DE
za      = $E0
zb      = $E1
zc      = $E2
ze      = $E3
zx      = $E4
zr      = $E5
zf      = $E6
zy      = $E7

        .bss
_tx_cell: .res 1
_tx_sh:   .res 1
_tx_dbl:  .res 1
_tx_inv:  .res 1
_bl_col:  .res 1
_bl_y:    .res 1
_bl_n:    .res 1
_ln_y0:   .res 1
_ln_y1:   .res 1
_ln_c0:   .res 1
_ln_c1:   .res 1
_am_src:  .res 2
_am_dst:  .res 2
_am_n:    .res 2
_lz_cur:  .res 2
_lz_clr:  .res 2
_lz_first: .res 1
txr:      .res 1
pr_ul:    .res NF
pr_uh:    .res NF
pr_vl:    .res NF
pr_vh:    .res NF
mk:       .res 24               ; mask of the row being printed
TXW     = 84
        .segment "LOWBSS"
_ln_buf:  .res 80
_nl:      .res 98               ; colours of one row
pk:       .res 60               ; packed cells
txb:      .res TXW               ; row 8; rows 0-7 are in the text page, unused in graphics
TXR     = $0400                 ; (128 apart: the cards' bytes from $x78 on stay)
_lz_stk = $0200                 ; the keyboard buffer of BASIC, free here
        .bss

        .export dbll, rowlo, rowhi
        .rodata
        .include "../build/font.inc"
dbll:   .byte $00,$03,$0C,$0F,$30,$33,$3C,$3F,$C0,$C3,$CC,$CF,$F0,$F3,$FC,$FF
rwl:    .repeat 8, I
        .byte <TXR+(I&1)*128
        .endrepeat
        .byte <txb
rwh:    .repeat 8, I
        .byte >TXR+(I>>1)
        .endrepeat
        .byte >txb

        .code
; ---------- mode ----------
_gfx_on:
        sta $C001               ; 80STORE on
        bit $C057               ; hi-res: now PAGE2 reaches the auxiliary half
        jsr _scr_clear          ; both halves, while there is still text
        sta $C00D               ; 80 columns
        sta $C05E               ; AN3 off: double resolution
        bit $C052               ; full screen
        bit PAGE1
        bit $C050               ; graphics
        rts
_gfx_off:
        bit PAGE1
        bit $C051
        bit $C056
        sta $C05F
        sta $C00C
        sta $C000               ; 80STORE off
        rts

_scr_clear:
        lda #$20
        sta zd+1
        stz zd
        ldx #32
        ldy #0
@p:     bit PAGE2
        lda #0
@a:     sta (zd),y
        iny
        bne @a
        bit PAGE1
@m:     sta (zd),y
        iny
        bne @m
        inc zd+1
        dex
        bne @p
        rts

; ---------- text ----------
; the line is built in txb and then put on the screen in one go
_tx_clear:
        ldx #8
@w:     lda rwl,x
        sta zd
        lda rwh,x
        sta zd+1
        lda #0
        ldy _bl_n               ; (a letter may reach over the end)
        iny
        iny
@l:     sta (zd),y
        dey
        bpl @l
        dex
        bpl @w
        stz _tx_cell
        stz _tx_sh
        rts

        .segment "LC"
; character A (Latin-1) at _tx_cell/_tx_sh
_tx_put:
        cmp #$C0
        bcs @hi
        cmp #$80
        bcs @q
        sec
        sbc #32
        bcs @g
@q:     lda #'?'-32
        bra @g
@hi:    sbc #$60
@g:     tax
        lda _tx_cell
        cmp #TXW-3
        bcc *+3
        rts
        stz zs+1                ; font + 9 * index
        txa
        asl
        rol zs+1
        asl
        rol zs+1
        asl
        rol zs+1
        sta zs
        txa
        clc
        adc zs
        sta zs
        bcc *+4
        inc zs+1
        clc
        lda zs
        adc #<_font
        sta zs
        lda zs+1
        adc #>_font
        sta zs+1
        lda _fwid,x
        ldy _tx_dbl
        beq *+6
        inc a                   ; wide letters keep to the grid of four dots:
        and #$FE                ; their strokes stay white
        asl
        pha
        ldx #8
@row:   txa
        tay
        lda rwl,x
        clc
        adc _tx_cell
        sta zd
        lda rwh,x
        adc #0
        sta zd+1
        lda (zs),y
        beq @nx
        stz zb
        stz zc
        sta za
        ldy _tx_dbl
        beq @sh
        pha
        lsr
        lsr
        lsr
        lsr
        tay
        lda dbll,y
        sta zb
        pla
        and #15
        tay
        lda dbll,y
        sta za
@sh:    ldy _tx_sh
        beq @o
@s:     asl za
        rol zb
        rol zc
        dey
        bne @s
@o:     lda za
        and #$7F
        ora (zd)
        sta (zd)
        ldy #1
        asl za
        rol zb
        rol zc
        lda zb
        and #$7F
        ora (zd),y
        sta (zd),y
        iny
        asl za
        rol zb
        rol zc
        lda zc
        and #$7F
        ora (zd),y
        sta (zd),y
        iny
        asl za
        rol zb
        rol zc
        lda #0
        rol
        ora (zd),y
        sta (zd),y
@nx:    dex
        bpl @row
        pla
        clc
        adc _tx_sh
        ldx _tx_cell
@m:     cmp #7
        bcc @e
        sbc #7
        inx
        bra @m
@e:     sta _tx_sh
        stx _tx_cell
        rts

        .code
; the first _bl_n cells of txb to column _bl_col (0..79), row _bl_y
_tx_blit:
        ldx #8
        stx txr
@r:     ldx txr
        cpx #8                  ; row 8 is in txb already, the others are copied there:
        beq @have               ; PAGE2 switches the text page, too
        lda rwl,x
        sta zd
        lda rwh,x
        sta zd+1
        ldy _bl_n
        dey
@cp:    lda (zd),y
        sta txb,y
        dey
        bpl @cp
@have:  txa
        clc
        adc _bl_y
        tay
        lda _bl_col             ; auxiliary half: even columns
        inc a
        lsr
        clc
        adc rowlo,y
        sta zd
        lda rowhi,y
        sta zd+1
        lda _bl_col
        and #1
        tax                     ; first cell of the text that goes there
        bit PAGE2
        jsr @half
        ldx txr
        txa
        clc
        adc _bl_y
        tay
        lda _bl_col
        lsr
        clc
        adc rowlo,y
        sta zd
        lda _bl_col
        and #1
        eor #1
        tax
        bit PAGE1
        jsr @half
        dec txr
        bpl @r
        rts
@half:  ldy #0
@c:     cpx _bl_n
        bcs @e
@l1:    lda txb,x
        eor _tx_inv
        sta (zd),y
        iny
        inx
        inx
        bra @c
@e:     rts

; ---------- one line of 80 cells to rows _ln_y0.._ln_y1, cells _ln_c0.._ln_c1 ----------
_ln_eor:
        lda #$51                ; EOR (zd),Y
        bra ln_go
_ln_put:
        lda #$80                ; BRA over the operand: nothing
ln_go:  sta lnop1
        sta lnop2
        ldx #zd
        cmp #$51
        beq *+4
        ldx #0                  ; BRA *+2
        stx lnop1+1
        stx lnop2+1
        ldx _ln_y0
lnx_r:     lda rowlo,x
        sta zd
        lda rowhi,x
        sta zd+1
        phx
        lda _ln_c1
        lsr
        tay                     ; column of the last cell
        lda _ln_c0
        lsr
        sta za
        bit PAGE2
lnx_a:     tya
        asl
        cmp _ln_c0
        bcc lnx_an
        tax
        lda _ln_buf,x
lnop1:  eor (zd),y
        sta (zd),y
lnx_an:    dey
        bmi lnx_ad
        cpy za
        bcs lnx_a
lnx_ad:    bit PAGE1
        lda _ln_c1
        lsr
        tay
lnx_m:     tya
        sec
        rol
        cmp _ln_c1
        beq lnx_mo
        bcs lnx_mn
lnx_mo:    tax
        lda _ln_buf,x
lnop2:  eor (zd),y
        sta (zd),y
lnx_mn:    dey
        bmi lnx_md
        cpy za
        bcs lnx_m
lnx_md:    plx
        cpx _ln_y1
        beq lnx_e
        inx
        bra lnx_r
lnx_e:     rts

; ---------- empty screen <-> language card of the auxiliary memory ----------
; A = 0 save, 1 restore. While ALTZP is on, zero page and stack are the
; other ones: only registers and absolute addresses in this loop.
_stash: php
        sei
        sta stdir
        stz sthalf
@h:     bit PAGE1
        lda sthalf
        beq *+5
        bit PAGE2
        stz stpg
@p:     lda stpg                ; half 0: $D000-$EFFF, half 1: $F000-$FFFF, then bank 1 $D000
        ldx sthalf
        beq @b2
        clc
        adc #$20
        cmp #$30
        bcc @b2
        sbc #$30
        sta $C009
        bit $C08B
        bit $C08B
        bra @b1
@b2:    sta $C009
        bit $C083
        bit $C083
@b1:    clc
        adc #$D0
        ldx stdir
        bne @rs
        sta @sd+2
        lda stpg
        clc
        adc #$20
        sta @ss+2
        bra @go
@rs:    sta @ss+2
        lda stpg
        clc
        adc #$20
        sta @sd+2
@go:    ldy #0
@ss:    lda $2000,y
@sd:    sta $D000,y
        iny
        bne @ss
        sta $C008
        bit $C080               ; the program's own card: bank 2, read only
        inc stpg
        lda stpg
        cmp #$20
        bne @p
        inc sthalf
        lda sthalf
        cmp #2
        bne @h
        bit PAGE1
        plp
        rts
        .bss
stdir:  .res 1
sthalf: .res 1
stpg:   .res 1

        .segment "LC"
        .include "../build/rot.inc"

; ---------- copy _am_n bytes, main -> auxiliary and back ----------
_aux_put:
        jsr amset
        php
        sei
        sta RAMWRTX
        bra amgo
_aux_get:
        jsr amset
        php
        sei
        sta RAMRDX
amgo:   ldy #0
        ldx zp1+1
        beq @r
@p:     lda (zs),y
        sta (zd),y
        iny
        bne @p
        inc zs+1
        inc zd+1
        dex
        bne @p
@r:     cpy zp1
        beq @e
        lda (zs),y
        sta (zd),y
        iny
        bra @r
@e:     sta RAMWRTM
        sta RAMRDM
        plp
        rts
amset:  lda _am_src
        sta zs
        lda _am_src+1
        sta zs+1
        lda _am_dst
        sta zd
        lda _am_dst+1
        sta zd+1
        lda _am_n
        sta zp1
        lda _am_n+1
        sta zp1+1
        rts

; frame number -> address in zs
fradr:  tax
        lda frl,x
        sta zs
        lda frh,x
        sta zs+1
        rts
frl:    .repeat NF, I
        .byte <($4000+I*NR*22)
        .endrepeat
frh:    .repeat NF, I
        .byte >($4000+I*NR*22)
        .endrepeat

; ---------- the disc in position A ----------
_disc_blit:
        jsr fradr
        php
        sei
        sta RAMRDX
        ldx #0
@r:     lda rowlo+DY,x
        clc
        adc #3
        sta zd
        lda rowhi+DY,x
        sta zd+1
        bit PAGE2
        ldy #10
        .repeat 11, I
        lda (zs),y
        sta (zd),y
        .if I < 10
        dey
        .endif
        .endrepeat
        bit PAGE1
        dec zd                  ; main cells start one column further left
        lda zs
        clc
        adc #11
        sta zs
        bcc *+4
        inc zs+1
        ldy #10
        .repeat 11, I
        lda (zs),y
        sta (zd),y
        .if I < 10
        dey
        .endif
        .endrepeat
        lda zs
        clc
        adc #11
        sta zs
        bcc *+4
        inc zs+1
        inx
        cpx #NR
        beq @e
        jmp @r
@e:     sta RAMRDM
        plp
        rts

; ---------- the cover on the disc ----------
; vlo/vhi: row of the cover -> address
vlo:    .repeat 64, I
        .byte <(I*64)
        .endrepeat
vhi:    .repeat 64, I
        .byte >($0800+I*64)
        .endrepeat

_pr_begin:
        ldx #NF-1
@l:     lda rt_u0l,x
        sta pr_ul,x
        lda rt_u0h,x
        sta pr_uh,x
        lda rt_v0l,x
        sta pr_vl,x
        lda rt_v0h,x
        sta pr_vh,x
        dex
        bpl @l
        rts

; row A (0..74) of all 12 positions
_pr_row:
        sta zr
        tax
        ; the mask: 15 where the cover is printed
        ldy #41
@mk:    lda #0
        sta zt
        tya
        cmp sp_a,x
        bcc @m0
        lda sp_b,x
        sta za
        cpy za
        beq *+4
        bcs @m0
        tya
        cmp sp_c,x
        bcc @m1
        lda sp_d,x
        sta za
        cpy za
        beq @m0
        bcc @m0
@m1:    lda #15
        sta zt
@m0:    lda zt
        sta _nl,y
        dey
        bpl @mk
        ldx #6
        jsr pack
        ldx #23
@mc:    lda pk,x
        sta mk,x
        dex
        bpl @mc
        stz zf
@f:     ldx zf
        lda pr_ul,x
        sta zu
        lda pr_uh,x
        sta zu+1
        lda pr_vl,x
        sta zv
        lda pr_vh,x
        sta zv+1
        lda rt_uxl,x
        sta zux
        lda rt_uxh,x
        sta zux+1
        lda rt_vxl,x
        sta zvx
        lda rt_vxh,x
        sta zvx+1
        clc                     ; the next row starts here
        lda zu
        adc rt_uyl,x
        sta pr_ul,x
        lda zu+1
        adc rt_uyh,x
        sta pr_uh,x
        clc
        lda zv
        adc rt_vyl,x
        sta pr_vl,x
        lda zv+1
        adc rt_vyh,x
        sta pr_vh,x
        stz zt
        lda zr
        and #1
        eor #1                  ; the screen row is zr + 27
        ora #$BE
        sta zt+1
        ldx zr
        lda sp_b,x
        sta zb
        lda sp_a,x
        sta za
        php
        sei
        sta RAMRDX
        ldx #0
@x:     cpx za
        bcc @sk
        lda zv+1
        and #63
        tay
        lda zu+1
        and #63
        ora vlo,y
        sta zp1
        lda vhi,y
        sta zp1+1
        lda (zp1)
        tay
        txa
        lsr
        lda (zt),y
        bcc @lo
        lsr
        lsr
        lsr
        lsr
@lo:    and #15
        sta _nl,x
@sk:    clc
        lda zu
        adc zux
        sta zu
        lda zu+1
        adc zux+1
        sta zu+1
        clc
        lda zv
        adc zvx
        sta zv
        lda zv+1
        adc zvx+1
        sta zv+1
        cpx zb
        inx
        bcc @x
        sta RAMRDM
        plp
        ldx #6
        jsr pack
        ; into the stored position: 11 cells aux (6,8..), 11 cells main (5,7..)
        lda zf
        jsr fradr
        ldx zr
        beq @a1
@a:     lda zs
        clc
        adc #22
        sta zs
        bcc *+4
        inc zs+1
        dex
        bne @a
@a1:    php
        sei
        ldx #2                  ; pk starts with cell 4
        ldy #0
@w:     lda mk,x
        eor #$7F
        sta RAMRDX
        and (zs),y
        sta RAMRDM
        sta za
        lda pk,x
        and mk,x
        ora za
        sta RAMWRTX
        sta (zs),y
        sta RAMWRTM
        iny
        inx
        inx
        cpx #24                 ; even cells end at 24, odd ones at 23
        beq @odd
        cpx #23
        bne @w
        bra @wd
@odd:   ldx #1
        bra @w
@wd:    plp
        inc zf
        lda zf
        cmp #NF
        beq *+5
        jmp @f
        rts

; X groups of 7 colours in _nl -> 4 cells each in pk
pack:   stx zc
        stz zx
        stz zy
@g:     ldx zx
        lda _nl+1,x             ; colours 0,1
        asl
        asl
        asl
        asl
        ora _nl,x
        sta za
        lda _nl+3,x
        asl
        asl
        asl
        asl
        ora _nl+2,x
        sta zb
        lda _nl+5,x
        asl
        asl
        asl
        asl
        ora _nl+4,x
        sta ze
        ldy zy
        lda za
        and #$7F
        sta pk,y
        asl za
        lda zb
        rol                     ; bit 7 of za is the lowest bit
        and #$7F
        sta pk+1,y
        lda ze                  ; bits 14..20: zb 7,6 and ze 0..4
        asl zb
        rol
        asl zb
        rol
        and #$7F
        sta pk+2,y
        lda _nl+6,x             ; bits 21..27: ze 5..7 and the last colour
        asl ze
        rol
        asl ze
        rol
        asl ze
        rol
        and #$7F
        sta pk+3,y
        txa
        clc
        adc #7
        sta zx
        tya
        clc
        adc #4
        sta zy
        dec zc
        bne @g
        rts

; ---------- one row of the big cover ----------
; _nl = 98 GIF colours, A = screen row; cells 12..67
_dith_row:
        sta zr
        and #1
        ora #$BE
        sta zt+1
        stz zt
        php
        sei
        ldx #97
        sta RAMRDX
@l:     sta RAMRDM
        ldy _nl,x
        sta RAMRDX
        txa
        lsr
        lda (zt),y
        bcc @lo
        lsr
        lsr
        lsr
        lsr
@lo:    and #15
        sta RAMRDM
        sta _nl,x
        dex
        bpl @l
        plp
        ldx #14
        jsr pack
        ldy zr
        lda rowlo,y
        clc
        adc #6
        sta zd
        lda rowhi,y
        sta zd+1
        ldx #54
        ldy #27
        bit PAGE2
@a:     lda pk,x
        sta (zd),y
        dex
        dex
        dey
        bpl @a
        bit PAGE1
        ldx #55
        ldy #27
@m:     lda pk,x
        sta (zd),y
        dex
        dex
        dey
        bpl @m
        rts

; ---------- _qr/_qg/_qb (0..15) -> double hi-res colour ----------
        .export _rgbq, _qr, _qg, _qb
        .bss
_qr:    .res 1
_qg:    .res 1
_qb:    .res 1
        .segment "LC"
_rgbq:  lda _qg                 ; index = r:g:b / 2 = r*128 + g*8 + b/2
        asl
        asl
        asl
        sta zp1
        lda _qr
        lsr
        php
        clc
        adc #$18
        sta zp1+1
        lda _qb
        lsr
        ora zp1
        plp
        bcc *+4
        ora #$80
        sta zp1
        lda _qb
        lsr
        php
        php
        sei
        sta RAMRDX
        lda (zp1)
        sta RAMRDM
        plp
        plp
        bcc @lo
        lsr
        lsr
        lsr
        lsr
@lo:    and #15
        ldx #0
        rts

; ---------- LZW tables ----------
LZS     = $8E00                 ; suffix, prefix low, prefix high: 4 KB each
; new entry A/X = number: suffix _lz_first, prefix _lz_cur
_lz_put:
        sta zp1
        txa
        clc
        adc #>LZS
        sta zp1+1
        lda _lz_first
        ldx _lz_cur
        ldy _lz_cur+1
        php
        sei
        sta RAMWRTX
        sta (zp1)
        lda zp1+1
        adc #$10                ; (carry is clear)
        sta zp1+1
        txa
        sta (zp1)
        lda zp1+1
        adc #$10
        sta zp1+1
        tya
        sta (zp1)
        sta RAMWRTM
        plp
        rts
; the string of code _lz_cur, last byte first, below _lz_stk+A; returns the
; index of its first byte. _lz_first = that byte
_lz_walk:
        tax
        lda _lz_cur
        sta zp1
        lda _lz_cur+1
        sta zp1+1
        lda _lz_clr
        sta za
        lda _lz_clr+1
        sta zb
        php
        sei
@l:     lda zp1+1
        bne @t
        lda zb                  ; (a clear code is 4..256)
        bne @lit
        lda zp1
        cmp za
        bcc @lit
@t:     lda zp1+1
        clc
        adc #>LZS
        sta zp1+1
        sta RAMRDX
        lda (zp1)
        dex
        sta _lz_stk,x
        lda zp1+1
        adc #$10
        sta zp1+1
        lda (zp1)
        tay
        lda zp1+1
        adc #$10
        sta zp1+1
        lda (zp1)
        sta zp1+1
        sty zp1
        sta RAMRDM
        cpx #2
        bcs @l
@lit:   lda zp1
        dex
        sta _lz_stk,x
        sta _lz_first
        plp
        txa
        ldx #0
        rts
_lz_tab = LZS
