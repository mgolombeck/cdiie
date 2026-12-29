; ================================================================
; CD//e - SCSI driver for the NCR 5380 on Apple's two SCSI cards
;   Apple II SCSI Card (Rev. C) and Apple II High-Speed SCSI Card
; Both have the 5380 at $C080+slot*16. Every byte is handed over with
; REQ/ACK by the program: no DMA, no pseudo-DMA, no card firmware, so the
; DIP switches and accelerators do not matter.
; One initiator, no arbitration, no IDENTIFY message (LUN 0 in the CDB).
; ================================================================
        .setcpu "65C02"
        .export _scsi_cmd, _scsi_probe, _scsi_bus_reset
        .export _sc_slot, _sc_id, _sc_cdb, _sc_len, _sc_buf, _sc_max, _sc_cnt, _sc_stat, _sc_own, _sc_hs
        .import _tick, _peek

R_DATA  = $C080                 ; R: bus, W: output data
R_ICR   = $C081                 ; 7 RST 4 ACK 3 BSY 2 SEL 1 ATN 0 data bus
R_MODE  = $C082
R_TCR   = $C083
R_BUS   = $C084                 ; 7 RST 6 BSY 5 REQ 4 MSG 3 C/D 2 I/O 1 SEL
R_PAR   = $C087                 ; read: clears parity error and interrupt

zb      = $E8
zt      = $EA                   ; time out, 24 bits
zph     = $ED

        .bss
_sc_slot: .res 1                ; slot * 16
_sc_id:   .res 1
_sc_own:  .res 1                ; the card's own bit
_sc_hs:   .res 1                ; 0 Rev. C, 1 High-Speed, 2 other card with a 5380 (3 RamFAST: cd.c)
_sc_cdb:  .res 12
_sc_len:  .res 1
_sc_buf:  .res 2
_sc_max:  .res 2
_sc_cnt:  .res 2
_sc_stat: .res 1
hsc:      .res 1
cdbi:     .res 1

        .segment "LC"
bits:   .byte 1,2,4,8,16,32,64,128

        .segment "LC"
; a 5380 at slot*16 = A? Returns 1 or 0. Sets _sc_slot, _sc_hs, _sc_own.
; _sc_hs = 2 before the call: only the eight registers of the chip are touched
_scsi_probe:
        sta _sc_slot
        tax
        stz R_ICR,x
        lda #$10                ; the mode register can be read back
        sta R_MODE,x
        lda R_MODE,x
        cmp #$10
        bne @no
        stz R_MODE,x
        lda R_MODE,x
        bne @no
        lda #$05
        sta R_TCR,x
        lda R_TCR,x
        and #$0F
        cmp #$05
        bne @no
        stz R_TCR,x
        lda _sc_hs
        cmp #2
        beq @seven
        stz _sc_hs              ; High-Speed: $C0n9 is a register of the DMA address
        ldy R_DATA+9,x
        lda #$5A
        sta R_DATA+9,x
        lda R_DATA+9,x
        cmp #$5A
        bne @rc
        lda #$A5
        sta R_DATA+9,x
        lda R_DATA+9,x
        cmp #$A5
        bne @rc
        tya
        sta R_DATA+9,x
        inc _sc_hs
        lda R_DATA+$E,x         ; switches 2-4: own number, inverted
        eor #$FF
        lsr
        lsr
        lsr
        lsr
        lsr
        tay
        lda bits,y
        bra @own
@rc:    lda R_DATA+9,x          ; Rev. C: one bit
        tay
        beq @seven
        dec a
        sta zb
        tya
        and zb
        bne @seven              ; more than one: not to be trusted
        tya
        bra @own
@seven: lda #$80
@own:   sta _sc_own
        lda #1
        ldx #0
        rts
@no:    stz R_MODE,x
        lda #0
        tax
        rts

_scsi_bus_reset:
        ldx _sc_slot
        lda #$80
        sta R_ICR,x
        ldy #0
@d:     dey
        bne @d
        stz R_ICR,x
        lda R_PAR,x
        rts

; one command. Returns 0 good, 1 status not good (_sc_stat), 2 nobody
; there, 3 stopped in the middle
_scsi_cmd:
        php
        sei
        stz _sc_cnt
        stz _sc_cnt+1
        stz cdbi
        lda #$FF
        sta _sc_stat
        ldx _sc_slot
        lda _sc_hs
        beq @rc
        dec a
        bne @sel
        lda R_DATA+$C,x         ; High-Speed: pseudo-DMA off, remember the setting
        and #$2B
        sta hsc
        stz R_DATA+$C,x
        bra @sel
@rc:    sta R_DATA+$D,x         ; Rev. C: no IIgs block mode
@sel:   stz R_ICR,x
        stz R_MODE,x
        stz R_TCR,x
        stz R_BUS,x             ; (write: no selection interrupts)
        lda R_PAR,x
        jsr tm0                 ; the bus must be free
@fr:    lda R_BUS,x
        and #$42
        beq @free
        jsr tm
        bcc @fr
        jmp @none
@free:  ldy _sc_id
        lda bits,y
        ora _sc_own
        sta R_DATA,x
        lda #$01
        sta R_ICR,x
        nop
        lda #$05                ; SEL
        sta R_ICR,x
        nop
        nop
        ldy #0                  ; 250 ms and more at 1 MHz; longer than needed is harmless
        lda #110
        sta zb
@bw:    lda R_BUS,x
        and #$40
        bne @got
        iny
        bne @bw
        dec zb
        bne @bw
        stz R_ICR,x
        jmp @none
@got:   lda #$01
        sta R_ICR,x
        stz R_ICR,x
        jsr tm0
; --- phases ---
@ph:    lda R_BUS,x
        bit #$20
        bne @req
        and #$40                ; BSY gone: finished
        bne *+5
        jmp @end
        jsr tm
        bcc @ph
        jmp @hung
@req:   lda R_BUS,x             ; (stable once REQ is up)
        and #$1C
        sta zph
        lsr
        lsr
        sta R_TCR,x
        lda zph
        cmp #$04
        beq @din
        cmp #$08
        beq @cmd
        cmp #$0C
        beq @st
        cmp #$1C
        beq @mi
        lda #0                  ; data out, message out: nothing to say
        cmp zph
        bne @nop
        bra @wr
@nop:   lda #$08                ; NO OPERATION
        bra @wr
@cmd:   ldy cdbi
        lda #0
        cpy _sc_len
        bcs @wr
        lda _sc_cdb,y
        iny
        sty cdbi
@wr:    sta R_DATA,x
        lda #$01
        sta R_ICR,x
        lda #$11
        sta R_ICR,x
        jsr reqlo
        lda #$01
        sta R_ICR,x
        stz R_ICR,x
        bcs @hung
        jsr tm0
        jmp @ph
@st:    jsr rdb
        bcs @hung
        sta _sc_stat
        jmp @ph
@mi:    jsr rdb
        bcs @hung
        jmp @ph
@din:
.ifdef STREAM                   ; the sound test takes the data itself (da.s)
        jmp @hold
@take:
.endif
        lda _sc_buf
        sta zb
        lda _sc_buf+1
        sta zb+1
@d:     jsr rdb
        bcs @hung
        ldy _sc_cnt+1           ; room?
        cpy _sc_max+1
        bcc @k
        bne @dn
        ldy _sc_cnt
        cpy _sc_max
        bcs @dn
@k:     sta (zb)
        inc zb
        bne *+4
        inc zb+1
        inc _sc_cnt
        bne @dn
        inc _sc_cnt+1
@dn:    jsr tm0
@dw:    lda R_BUS,x
        bit #$20
        bne @d2
        and #$40
        beq @end
        jsr tm
        bcc @dw
        bra @hung
@d2:    lda R_BUS,x
        and #$1C
        cmp #$04
        beq @d
        jmp @ph
@end:   lda _sc_stat
        and #$3E
        beq @r
        lda #1
        cpx #0
        bra @r
@none:  lda #2
        bra @r
@hung:  jsr _scsi_bus_reset
        lda #3
@r:     pha
        ldx _sc_slot
        stz R_ICR,x
        stz R_TCR,x
        lda _sc_hs
        dec a
        bne @r2
        lda hsc
        sta R_DATA+$C,x
@r2:    pla
        ldx #0
        plp
        cmp #0
        rts

.ifdef STREAM
@hold:  lda _sc_hold
        bne *+5
        jmp @take
        stz _sc_hold
        plp                     ; in the middle of the data: 4
        lda #4
        ldx #0
        rts
sc_ph   = @ph
; go on after a _scsi_cmd that returned 4: the rest of the data (thrown away), status
_scsi_rest:
        php
        sei
        ldx _sc_slot
        stz _sc_max
        stz _sc_max+1
        jsr tm0
        jmp sc_ph
; stop the command: ATTENTION, then ABORT. After 4 seconds the bus is reset
_scsi_abort:
        ldx _sc_slot
        lda #$02
        sta R_ICR,x
        lda _ticks
        sta ab0
        lda _ticks+1
        sta ab0+1
@a:     phx
        jsr _tick
        plx
        lda _ticks
        sec
        sbc ab0
        cmp #240
        bcs @br
        lda R_BUS,x
        bit #$40
        beq @ax                 ; the drive has gone
        bit #$20
        beq @a
        and #$1C
        sta zph
        lsr
        lsr
        sta R_TCR,x
        lda zph
        cmp #$18
        beq @ab
        and #$04
        beq @ao
        lda R_DATA,x            ; still data: take it
        lda #$12
        sta R_ICR,x
        jsr reqlo
        lda #$02
        sta R_ICR,x
        bcc @a
@br:    jsr _scsi_bus_reset
        bra @ax
@ao:    lda #0
        sta R_DATA,x
        lda #$03
        sta R_ICR,x
        lda #$13
        sta R_ICR,x
        jsr reqlo
        lda #$02
        sta R_ICR,x
        bra @a
@ab:    lda #$06                ; ABORT
        sta R_DATA,x
        lda #$01                ; (ATTENTION off before the last byte)
        sta R_ICR,x
        lda #$11
        sta R_ICR,x
        jsr reqlo
        stz R_ICR,x
@aw:    phx
        jsr _tick
        plx
        lda _ticks
        sec
        sbc ab0
        cmp #240
        bcs @br
        lda R_BUS,x
        and #$40
        bne @aw
@ax:    stz R_ICR,x
        stz R_TCR,x
        lda _sc_hs
        dec a
        bne *+8
        lda hsc
        sta R_DATA+$C,x
        rts
        .export _scsi_rest, _scsi_abort, _sc_hold
        .bss
_sc_hold: .res 1
ab0:    .res 2
        .segment "LC"
.endif

; a byte from the bus, handshake included
rdb:    lda R_DATA,x
        pha
        lda #$10
        sta R_ICR,x
        jsr reqlo
        stz R_ICR,x
        pla
        rts
; wait until REQ goes away. C=1: it does not
reqlo:  ldy #0
@l:     lda R_BUS,x
        and #$20
        beq @ok
        iny
        bne @l
        jsr tm0
@s:     lda R_BUS,x
        and #$20
        beq @ok
        jsr tm
        bcc @s
        rts
@ok:    clc
        rts

; time out: about 25 s at 1 MHz (a CD drive may have to spin up first)
.ifdef GS                       ; the IIgs is faster, with an accelerator even more: by the clock
        .import _ticks
tm0:    lda _ticks
        sta zt+1
        lda _ticks+1
        sta zt+2
        rts
tm:     inc zt
        lda zt
        and #63
        bne @n
        phx
        phy
        jsr _tick
        jsr _peek
        ply
        plx
        lda _ticks
        sec
        sbc zt+1
        lda _ticks+1
        sbc zt+2
        cmp #>1536
        rts
@n:     clc
        rts
.else
tm0:    stz zt
        stz zt+1
        lda #4
        sta zt+2
        rts
tm:     inc zt
        lda zt
        and #63
        beq *+4
        clc
        rts
        phx
        phy
        jsr _tick               ; keeps the clock going
        jsr _peek               ; and sees a click
        ply
        plx
        lda zt
        bne @n
        inc zt+1
        bne @n
        inc zt+2
        lda zt+2
        cmp #15
        bcc @n
        rts
@n:     clc
        rts
.endif
