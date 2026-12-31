CD//gs  -  audio CD player for the Apple IIgs, super hi-res Version 1.0.10, 31 Dec 2026
==================================================================================
Screen design: Daniel (8 Bit Shack). Engine: from GS/OS95 and CD//e.
License: GPL v3 (ProDOS and the fonts belong to their owners).
The complete manual: CDIIGS_User_Manual_v1.0.10.pdf

NEEDS
  Apple IIgs (ROM 01 or 03) with three free banks of memory: 512K free are enough
  SCSI card and drive: see the manual. The slot of the
    card must be set to "Your Card" in the Control Panel.
  AppleSqueezer and other accelerators: the program does not use DMA.
  Sound comes from the headphone or line output of the drive.
  Optional, for titles and covers: Uthernet II, CoGS, FujiNet, or a WiFi modem on
    the modem port (found by itself), the printer port (choose slot 1 under "Modem
    slot") or a Super Serial Card. Hardware handshake (RTS/CTS) must be on.
  No drive? Press D for a demonstration.

START
  Boot CDIIGS_800K.po, or copy ALL files of the disk to a folder of your hard disk
  and start CD.SYSTEM there (from ProDOS 8, or from the Finder: the IIgs then goes
  to ProDOS 8). Everything is loaded at the start; the disk is only needed to save
  titles and covers (folder CDDB).

DIFFERENCES TO CD//e
  Daniel's super hi-res picture, 16 positions of the disc instead of 12, covers in
  colours chosen for each picture, track list and settings in 640 mode.
  The mouse of the IIgs works at once; the pointer appears when it is moved.

KEYS, JOYSTICK, NETWORK, COVERS
  Press ? for the keys. Everything else is in the manual.

UPDATING
  On a hard disk replace ALL files except CD.CONF (settings) and the folder CDDB
  (saved titles and covers). The help (?) shows the version at the top right.

GOOD TO KNOW
  The big cover (C) is coarse at first, then the fine picture comes line by line.
  With a CoGS card it comes in four parts.
  "Disc ... not in the database": neither title server knows this CD.
  "Title servers do not answer: 403, 503": they refused; press I later to try again.
  Drive log (V): with an AppleCD 300 one "$47 PLAY 05 24 00 REFUSED", followed by
  "$48 PLAY TITLE", is normal. The player then uses the command the drive knows.

TESTED ON REAL HARDWARE
  High-Speed SCSI Card, AppleCD 300 and Uthernet II; CoGS in an Apple IIgs; drive
  MATSHITA CR-8005. Everything else has run in an emulator only, so reports are very welcome.

PLEASE REPORT
  ROM version, memory, SCSI card, drive, accelerator, and the exact text above the bar.

NETWORK
  Without DHCP (GSSquared emulator) the Uthernet II helps itself after a few
  seconds. Modem slot and modem speed only matter for a WiFi modem.
