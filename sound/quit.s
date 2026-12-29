        .setcpu "65C02"
        .export _quit
_quit:  lda #0                  ; clock of the sound chip off, then back to ProDOS
        jsr $BF00
        .byte $65
        .word p
p:      .byte 4,0
        .word 0
        .byte 0
        .word 0
